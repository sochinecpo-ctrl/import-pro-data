"""Read the EAEU catalogues in parallel with unrelated publishers.

Start after the primary RF and bank requests, before reading tariff PDFs.
Keep the order of the sequential NSI catalogue. Share the main reader's URL
locks and limits for act cards. Keep separate evidence until each result
is consumed by the main thread. Never cross scans.
"""
from concurrent.futures import ThreadPoolExecutor
import time
from urllib.parse import urlsplit
from .core import require, official
from .fetch import Download

HOST = 'nsi.eaeunion.org'


class RegistryRead:
    def __init__(self, parent, when):
        require(type(parent) is Download and not parent.custom and
                parent.until is not None, 'Для сверки ЕАЭС нужен текущий сетевой обход')
        self.parent = parent
        self.when = when
        self.child = None
        self.pool = None
        self.task = None
        self.error = None
        self.finished = None
        self.joined = False

    def __enter__(self):
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='public-nsi')
        return self

    def __exit__(self, *args):
        self.pool.shutdown(wait=True, cancel_futures=True)
        self.pool = None

    def start(self, read):
        require(self.pool is not None and self.child is None and not self.joined,
                'Повторное чтение справочника')
        base = self.parent
        # A fresh ledger, never a new allotment of time. The short-lived
        # object only holds the receipts from this publisher.
        self.child = Download(base.dir, workers=1, delay=base.delay,
                              timeout=base.timeout, retries=base.retries).one_run(failures=base.max_fail)
        self.child.until = min(self.child.until, base.until)
        self.child.only_host = HOST
        try:
            self.task = self.pool.submit(self._read, read)
        except (RuntimeError, OSError) as exc:
            self.error = exc
            self.finished = time.monotonic()

    def _read(self, read):
        from . import publisher, observer, registry_time
        try:
            if self.child.until <= time.monotonic():
                raise TimeoutError('Срок проверки истёк')
            with publisher.for_scan(self.child):
                return registry_time.around(lambda:read(self.child),self.when,observer._get)
        finally:
            self.finished = time.monotonic()

    def consume(self):
        require(self.pool is not None and not self.joined and self.child is not None,
                'Неполная проверка реестра ЕАЭС')
        self.joined = True
        if self.error is not None:
            raise self.error
        try:
            return self.task.result()
        finally:
            # Preserve failure evidence, even if the after-read timestamp
            # disagrees or the last page failed. Never import partial values.
            records = self.child.events
            require(all(urlsplit(official(r['url'])).netloc == HOST for r in records)
                    and not any(urlsplit(e['url']).netloc == HOST for e in self.parent.events),
                    'Результаты чтения справочников смешаны с другими источниками')
            self.parent.events.extend(records)


class CardRead:
    """Separate receipts for classification, one shared reader for EEC files.

    The classification table is verified before following its links. Some
    cards also occur in the trade review. Both sections must use exactly the
    same bytes and check time, even when a URL is requested concurrently.
    """
    def __init__(self, parent):
        require(type(parent) is Download and not parent.custom and parent.until is not None,
                'Для чтения решений ЕЭК нужна текущая проверка')
        self.parent = parent
        self.events = []
        self.pool = self.task = self.error = None
        self.joined = False

    def __enter__(self):
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='public-cards')
        return self

    def __exit__(self, *args):
        self.pool.shutdown(wait=True, cancel_futures=True)
        self.pool = None

    def start(self, read):
        require(self.pool is not None and self.task is None and not self.joined and self.error is None,
                'Повторное чтение карточек')
        try:
            self.task = self.pool.submit(read, self)
        except (OSError, RuntimeError) as exc:
            self.error = exc

    @staticmethod
    def _check(url):
        from .commission import TABLE
        require(url == TABLE or urlsplit(official(url)).netloc == 'docs.eaeunion.org',
                'Посторонний источник карточек ЕЭК')

    def get(self, url):
        from .fetch import MAX
        self._check(url)
        return self.parent._recorded(url, MAX, self.events)

    def batch(self, urls):
        queue = list(dict.fromkeys(urls))
        for url in queue:
            self._check(url)
        # Leave capacity for the main scan. The host limit covers both pools.
        with ThreadPoolExecutor(max_workers=max(1, self.parent.workers-1)) as pool:
            jobs = {url: pool.submit(self.get, url) for url in queue}
            return {url: task.result() for url, task in jobs.items()}

    def consume(self):
        require(self.pool is not None and not self.joined and (self.task is not None or self.error is not None),
                'Нет отдельного чтения карточек')
        self.joined = True
        if self.error is not None:
            raise self.error
        try:
            return self.task.result()
        finally:
            for event in self.events:
                self._check(event['url'])
            self.parent.events.extend(self.events)
