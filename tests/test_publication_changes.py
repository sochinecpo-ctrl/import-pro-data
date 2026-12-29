"""A date or a link is not authority to change a payment."""
import copy
import tempfile
import types
import unittest
from pathlib import Path
from libipro import advisories as a,sitebadge
from libipro.core import Refuse,digest,sha

class PublicationChanges(unittest.TestCase):
    def test_no_trade_keywords(self):
        for title in ('Решение Совета ЕЭК № 8','Решение Коллегии ЕЭК № 172'):
            for subject in ('О внесении изменений в Решение Коллегии',
                            'О внесении изменения в приложение № 2', 'О признании утратившим силу Решения',
                            'О продлении срока действия Решения', 'О приостановлении действия Решения'):
                with self.subTest(subject=subject,title=title):
                    self.assertTrue(a.amendment(dict(title=title,name=subject)))

    def test_code_and_origin(self):
        for doc in ('Протокол о внесении изменений в Договор о Таможенном кодексе',
                    'Об изменениях в Соглашение о зоне свободной\u00a0торговли',
                    'О переговорах по соглашению о свободной торговле'):
            self.assertTrue(a.amendment(dict(title='Решение ВЕЭС № 7',name=doc)))

    def test_not_any_title(self):
        self.assertFalse(a.amendment(dict(title='Распоряжение Коллегии ЕЭК № 193',
                                          name='О внесении изменений в состав рабочей группы')))
        self.assertFalse(a.amendment(dict(title='Решение ВЕЭС № 19',
                                          name='О внесении изменений в некоторые решения')))

    def test_baseline_remains_readable(self):
        self.assertEqual(set(a.keys_for({'pairs':{}})),{'11066','11142','11136','tech'})
        self.assertEqual(set(a.keys_for({'pairs':{'11147':['eec']}})),
                         {'11066','11142','11136','tech','11147'})

    def test_no_identity_by_number(self):
        self.assertFalse(a.select({}, {k:dict(name=v[0],url=a.CARDS[k][0]) for k,v in a.MORE.items()}))
        self.assertEqual(a.projection(['eec-11147'],{'eec-11148':'11148'}),dict(count=1,pairs={}))

    def test_use_exact_card(self):
        for k in a.MORE:
            u,file,fields,data=a.CARDS[k]
            self.assertTrue(u.startswith(a.DOCS+'/documents/') and u.endswith('/'+k+'/'))
            self.assertTrue(file.startswith(a.DOCS+'/upload/') and file.endswith('.pdf'))
            self.assertIsNone(a.REFERENCE[k][1])
            self.assertEqual(len({a.REFERENCE[k][0],fields,data}),3)
        self.assertEqual(len(set(r[3]for r in a.CARDS.values())),len(a.CARDS))

    def test_do_not_follow_word_files_or_extra_links(self):
        from unittest.mock import patch
        k='11147'
        url,pdf,_,data=a.CARDS[k]
        with patch.dict(a.CARDS,{k:(url,pdf,digest({}),data)}):
            def page(hrefs):return ('<html>'+''.join('<a href="'+h+'">link</a>'for h in hrefs)+'</html>').encode()
            self.assertRaises(Refuse,a.card,k,page([pdf]))
            self.assertRaises(Refuse,a.card,k,page([pdf,a.ALSO[k],a.ALSO['11148']]))
            self.assertRaises(Refuse,a.card,k,page([pdf+'?id=4',a.ALSO[k]]))
            calls=[]
            def fetch(u,s,m):
                calls.append(u)
                return page([pdf,a.ALSO[k]]) if u==url else b'%PDF wrong edition'
            self.assertRaises(Refuse,a.compare,k,fetch,lambda _:None)
            self.assertEqual(calls,[url,pdf])

    def test_tamper(self):
        at='2026-12-29T19:30:00+00:00'
        log={'day':at[:10],'steps':{'trade':dict(state='review',checked=at,evidence=sha(b'proof'))}}
        before=copy.deepcopy(log)
        references={'eec-'+k:k for k in a.MORE}
        job=types.SimpleNamespace(trade_alerts=list(references),trade_references=references)
        with tempfile.TemporaryDirectory() as home:
            a.remember(Path(home),job,log)
            def unavailable(*_):raise TimeoutError
            record=a.observe(home,log,unavailable,lambda _:None,lambda:at)
            self.assertEqual(record['group']['count'],len(references))
            self.assertEqual(set(record['results']),set(a.LABELS))
            self.assertEqual({r['state'] for r in record['results'].values()},{'noData'})
            self.assertFalse(record['applied'])
            a.validate(home,log,record)
            for k in a.MORE:
                fake=copy.deepcopy(record)
                del fake['results'][k]
                self.assertRaises(Refuse,a.check,fake,log)
                del fake['group']['pairs'][k]
                fake['group']['count']-=1
                self.assertRaises(Refuse,a.validate,home,log,fake)
            self.assertEqual(log,before)

    def test_fixed_links_in_site(self):
        from libipro.core import raw
        self.assertIn(b'...record.more',sitebadge.display_source())
        self.assertFalse(a.captions({'results':{'tech':{}}}))
        extra=a.captions({'results':dict.fromkeys(a.MORE,'https://example.invalid/')})
        self.assertEqual(set(extra),set(a.MORE))
        self.assertNotIn(b'example.invalid',raw(extra))
        self.assertLess(len(raw(extra)),2200)
        for k,(_,text,link) in a.MORE.items():
            self.assertEqual(extra[k],[text,a.CARDS[k][0],link])
            self.assertNotIn(a.CARDS[k][1].encode(),raw(extra))
        for v in a.ALSO.values():self.assertNotIn(v.encode(),raw(extra))
