"""Read independent public references inside the last hourly retry interval.

This staging area contains only the three non-payment registers. No release
candidate, ordinary source receipt, user input or authentication data can enter it.
The normal website check still validates the assembled release independently.
"""
from __future__ import annotations
import math
import tempfile
import time
from contextlib import contextmanager
from . import archive_index, conformity, doc_archive, fts_guide, trois
from .core import P, Refuse, checksum, digest, now, put, read, require, sha, today

BAD='Изменился состав справочников. Публикация остановлена.'
# 590 s for TROIS, 590 s for EAC and 185 s for the FTS guide, including
# retries. During the last pause only, EAC can borrow unused TROIS seconds.
WINDOW=1500
RESERVE=90


def collect(state, site, history, operation, until, *, in_pause=False):
    shared = None
    if in_pause:
        require(operation == 'update', BAD)
        # Preserve 185 s for the guide and 135 s for validation. The absolute
        # deadline includes the entire preceding read, slow replies and retries.
        shared = min(time.monotonic() + 1180, until - 320)
    marks = trois.stage(state, site, history, operation, until)
    docs = conformity.stage(state, site, history, operation, until,
                            catalogue=archive_index.observe, shared_until=shared)
    guide = fts_guide.stage(state, site, history, operation, until)
    return dict(trois=marks, eac=docs, guide=guide)


def check(state, site, history, result, started):
    entry=dict(result,action='update',at=now())
    trois.validate_site(site,state,entry,started,history)
    conformity.validate_site(site,state,entry,started)
    fts_guide.validate_site(site,state,entry,started,history)


def cap(name, public):
    if name==trois.FILE:return trois.PACK
    if name==fts_guide.FILE:return fts_guide.PACK
    if name==conformity.META:return doc_archive.META_MAX
    if public and name in (trois.META,fts_guide.META):return 32_000
    if doc_archive.NAME.fullmatch(name):return doc_archive.MAX_BYTES
    if conformity.group(name):return conformity.PACK_MAX
    return 0


def inventory(folder, *, isolated=False, public=False):
    require(folder.is_dir() and not folder.is_symlink(), BAD)
    out={}
    for item in folder.iterdir():
        limit=cap(item.name,public)
        if not limit:
            require(not isolated and not item.name.startswith(('eac-','eac.','fts-guide.','trois.')),BAD)
            continue
        require(not item.is_symlink() and item.is_file() and 0<item.stat().st_size<=limit,BAD)
        out[item.name]=checksum(item)
    return out


def transfer(source, dest, items, *, new):
    for key, expected in items.items():
        item=source/key
        require(cap(key,new) and not item.is_symlink() and item.is_file() and
                item.stat().st_size<=cap(key,new),BAD)
        b=item.read_bytes()
        require(sha(b)==expected,BAD)
        put(dest/key,b,immutable=new)


class ReferenceWindow:
    """Single-use, within one job. The delay shrinks only by elapsed monotonic time."""
    def __init__(self, home, tmp, cutoff):
        self.home=P(home)
        self.state=P(tmp)/'registry-state'
        self.site=P(tmp)/'registry-pages'
        self.cutoff=cutoff
        self.used=False
        self.ready=False

    def during(self, date, seconds, *, clock=time.monotonic):
        begin=clock()
        if self.used or seconds<WINDOW+RESERVE or self.cutoff-begin<WINDOW+RESERVE or today()!=date:
            return seconds
        self.used=True
        try:
            self._load(date,begin+WINDOW)
        except (Refuse,OSError):
            # A failure to prepare an isolated copy must never suppress a
            # mandatory retry. Nothing from this copy enters the normal path.
            print('Не удалось проверить справочники заранее. Повторим проверку после основного обхода.',flush=True)
        elapsed=clock()-begin
        return max(0,math.ceil(seconds-elapsed)) if 0<=elapsed<float('inf') else seconds

    def _load(self, date, deadline):
        self.at=now()
        self.date=date
        self.state.mkdir()
        self.site.mkdir()
        history=self.home/'joblog.json'
        require(not history.is_symlink(),BAD)
        prior=read(history) if history.exists() else []
        self.history=digest(prior)
        self.old=inventory(self.home)
        transfer(self.home,self.state,self.old,new=False)
        require(inventory(self.state,isolated=True)==self.old,BAD)
        print('До очередной попытки сверим ТРОИС, выпуски ЕАЭС и справочники ФТС. '
              'На расчёт это не влияет.',flush=True)
        self.result=collect(self.state,self.site,prior,'update',deadline,in_pause=True)
        check(self.state,self.site,prior,self.result,self.at)
        self.after=inventory(self.state,isolated=True)
        self.web=inventory(self.site,isolated=True,public=True)
        require(self.old.keys()<=self.after.keys() and
                all(self.web.get(k)==v for k,v in self.after.items()),BAD)
        self.proof=digest([self.old,self.after,self.web,self.history,self.result,self.at,self.date])
        self.ready=True

    def install(self, dest, history):
        require(self.ready,BAD)
        self.ready=False
        dest=P(dest)
        require(self.proof==digest([self.old,self.after,self.web,self.history,self.result,self.at,self.date])
                and self.history==digest(history) and today()==self.date
                and inventory(self.home)==self.old and not inventory(dest)
                and inventory(self.state,isolated=True)==self.after
                and inventory(self.site,isolated=True,public=True)==self.web,BAD)
        check(self.state,self.site,history,self.result,self.at)
        transfer(self.site,dest,self.web,new=True)
        changes={k:v for k,v in self.after.items() if self.old.get(k)!=v}
        transfer(self.state,self.home,changes,new=False)
        require(inventory(self.home)==self.after,BAD)
        check(self.home,dest,history,self.result,self.at)
        return self.result


@contextmanager
def staging(home, enabled, cutoff):
    if not enabled:
        yield None
        return
    with tempfile.TemporaryDirectory(prefix='ipro-references-')as tmp:
        yield ReferenceWindow(home,tmp,cutoff)
