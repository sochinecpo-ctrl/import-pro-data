"""Parallel first reads of the four mandatory Russian sections in a single live scan.

Worker scopes have separate receipts. They share the per-host budget, pacing,
circuit breaker, URL locks and verified cache of the original Download object.
The owner alone records, compares and applies results. No partial release.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import copy
from time import monotonic
from urllib.parse import urlsplit

from .core import official, require
from .fetch import Download
from . import sources
from .observer import primary_urls, FAILURE_TYPES
from .standby import PRIMARY

# Wall budgets cover multiple documents and the required second reading
# of changing lists. A single transport keeps its shorter socket timeout.
LIMIT = dict(classification=210, tax=120, gov=480, documents=90)
BAD = 'Не удалось разделить подтверждения по источникам РФ'


def publications(client, day, key):
    require(key in ('tax','gov'), BAD)
    gov, tax = sources.national_window(day)
    batch = sources.steady_publications(client, tax if key=='tax' else gov, day, key)
    require(batch, 'Не получен раздел опубликованных документов')
    return batch


class Opening:
    """Bind exactly one set of entry points to exactly one scan."""
    def __init__(self, job):
        client = job.client
        require(type(client) is Download and not client.custom and client.until is not None
                and client.transport == client._open and client.only_host is None
                and not client.events and not client.seen, BAD)
        self.job = job
        self.urls = primary_urls(job.date, job.docs)
        require(tuple(self.urls)==PRIMARY and len(set(self.urls.values()))==len(PRIMARY), BAD)
        self.parent = client
        self.day = job.date
        self.earliest = max(job.prior.get('classification',{}).get('sources',{}), default=None)
        self.items = {}
        self.clients = {}
        self.consumed = set()
        self.finished = {}
        self.tasks = {}
        self.pool = None

    def __enter__(self):
        require(self.pool is None and not self.tasks, BAD)
        pool = ThreadPoolExecutor(max_workers=len(PRIMARY), thread_name_prefix='rf-source')
        self.pool = pool
        self.started = monotonic()
        try:
            for k in PRIMARY:
                child = copy.copy(self.parent)
                child.events = []
                child.sessions = None
                child.transport = child._open   # bound to this reader's shorter deadline
                child.until = min(self.parent.until, monotonic()+LIMIT[k])
                child.only_host = FAILURE_TYPES[k]
                self.clients[k] = child
                self.tasks[k] = pool.submit(self._fetch, k, child)
        except BaseException:
            pool.shutdown(wait=True,cancel_futures=True)
            self.pool = None
            raise
        return self

    def __exit__(self, *args):
        self.pool.shutdown(wait=True,cancel_futures=True)
        self.pool = None
        if args[0] is None:
            require(self.consumed == set(PRIMARY) and set(self.finished)==set(PRIMARY), BAD)
            elapsed = max(self.finished.values()) - self.started
            print(f'Первичные запросы РФ · {elapsed:.1f} с с учётом параллельной работы. '
                  'Подтверждение документов и ставок проверяется отдельно.',flush=True)

    def _fetch(self, key, client):
        try:
            client.reserve(self.urls[key])
            if key=='classification':
                value = sources.refs_fts(client,asof=self.day,earliest=self.earliest)
            elif key=='documents':
                # Do not flood an unavailable portal with all the PDFs. The
                # actual batch follows both title checks, as in the serial scan.
                value = client.get(self.urls[key])
            else:
                value = publications(client,self.day,key)
            client.reserve(self.urls[key])
            return value
        finally:
            self.finished[key] = monotonic()

    def consume(self, key):
        job = self.job
        require(self.pool is not None and key in PRIMARY and key not in self.consumed
                and job.client is self.parent and job.date == self.day, BAD)
        if key=='documents':
            require({'tax','gov'} <= self.consumed, BAD)
        self.consumed.add(key)
        try:
            data = self.tasks[key].result()
        finally:
            proof = self.clients[key].events
            require(all(urlsplit(official(x['url'])).netloc == FAILURE_TYPES[key] for x in proof)
                    and (not proof or proof[0]['url']==self.urls[key]), BAD)
            self.parent.events.extend(proof)
        require(proof and self.finished[key] < self.clients[key].until, BAD)
        if key=='classification':
            job.accept_fts(*data)
            return job.stats['fts']['cases'],None
        if key=='documents':
            require(data.url==self.urls[key]==primary_urls(self.day,job.docs)[key], BAD)
            job.domestic_files(self.items)
            return job.stats['domestic']['documents'],None
        self.items[key] = data
        job.domestic_titles({key:data})
        return len(data),None

    def failed_at(self, key, events, fallback):
        # Only failures while opening the section can move the retry clock
        # earlier. A later parse, review or batch error never does.
        ended = self.finished.get(key)
        if (ended is not None and 0 <= ended <= fallback and len(events)==1 and
                events[0].get('error') and events[0].get('url') == self.urls[key]):
            return ended
        return fallback
