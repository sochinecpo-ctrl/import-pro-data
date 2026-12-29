"""The actual action finder, isolated from browsing, documents and money."""
import json
import subprocess
import unittest

from libipro.plain_view import utility, styles, JS, TASKS32

DRIVER = r"""
'use strict'
let ask='', loading=false, warning='', active=null, own=null, stage=0
let current='invoice', has=false, valid=false
const feedState27={cloud:{}}, still58=()=>valid, hasQuestions=()=>has
const tabs58={invoice:'Расчёт',issues:'Вопросы',product:'Товар и код',mine:'Мои поставки',more:'Ещё'},tabIcon={}
const extras58='old large cars paste oldFiles docHub24 values settings data video game help'.split(' ').map(k=>[k,'',k,''])
"""
CHECK = r"""
const first=s=>search(s)[0]?.[0]??''
const ids=()=>catalogue().map(x=>x[0])
const report={rows:ids(),groups:groups.flatMap(x=>x[1]),paths:{},empty:search('').map(x=>x[0])}
for(const text of ['сертификат','НДС','проверка марки','ТН ВЭД','загрузить excel','вставить из Excel',
                    'кУрС ваЛЮт','сверка ДТС-1','прошлые поставки','Вручную','3912 39 850 0','код тн ВЭД 85.17',
                    '0','01234567890','неизвестное выражение','<span>12345</span>'])report.paths[text]=first(text)
has=true
report.unresolved=first('')
has=false
feedState27.cloud.log={}
report.log=first('журнал проверок')
own={};active={a:{r:{}}};stage=3
report.pending=ids()
valid=true
report.ready=ids()
report.start=search('').map(x=>x[0])
report.export=first('скачать pdf')
report.edit=first('изменить расходы')
warning='hold'; report.hold=ids()
warning='';loading=true;report.busy=ids()
loading=false;ask='?';report.confirm=ids()
ask='';current='product';report.other=ids()
console.log(JSON.stringify(report))
"""

class Tasks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        script=utility('tasks.js')
        part=script[script.index('    const groups='):script.index('    const status=')]
        cls.x=json.loads(subprocess.run(['node','-'],input=DRIVER+part+CHECK,capture_output=True,
                                        timeout=10,check=True,text=True,encoding='utf-8').stdout)

    def test_actions_are_unique(self):
        for key in ('rows','groups'):
            ids=self.x[key]
            self.assertEqual(len(ids),len(set(ids)))
        self.assertFalse(set(self.x['groups'])-set(self.x['rows']))
        self.assertNotIn('cloud272',self.x['rows'])
        self.assertEqual(self.x['log'],'cloud272')
        self.assertNotIn('gotoissues',self.x['rows'])
        self.assertEqual(self.x['unresolved'],'gotoissues')

    def test_common_queries(self):
        for q,key in {'сертификат':'docHub24','проверка марки':'marksSearch23','ТН ВЭД':'gotoproduct',
                  'загрузить excel':'gotoinvoice','вставить из Excel':'paste','кУрС ваЛЮт':'settings',
                  'сверка ДТС-1':'values','Вручную':'large'}.items():
            with self.subTest(q=q):
                self.assertEqual(self.x['paths'][q],key)

    def test_codes_are_search_only(self):
        for q in ('3912 39 850 0','код тн ВЭД 85.17'):
            self.assertEqual(self.x['paths'][q],'lookup32')
        for q in ('0','01234567890','неизвестное выражение','<span>12345</span>'):
            self.assertNotEqual(self.x['paths'][q],'lookup32')

    def test_export_is_conditional(self):
        for key in ('rows','pending','empty','hold','busy','confirm','other'):
            self.assertNotIn('exports',self.x[key])
        self.assertEqual(self.x['export'],'exports')
        self.assertEqual(self.x['edit'],'editCosts')
        self.assertEqual(self.x['start'][:2],['exports','editCosts'])

    def test_pure_search_and_keyboard(self):
        js=utility('tasks.js')
        for word in ('localStorage','indexedDB','fetch(','window.open','document.cookie','eval(','calc(','sendBeacon'):
            self.assertNotIn(word,js)
        for key in ('ArrowDown','ArrowUp','Enter','Escape','e.isComposing'):
            self.assertIn(key,js)
        self.assertIn('aria-controls="actions58"',js)
        self.assertIn('aria-controls="toolHits32"',js)
        self.assertIn('role="status"',js)

    def test_reversible_hooks(self):
        insertions=''.join(new for _,new in TASKS32)
        self.assertIn(utility('tasks.js'),insertions)
        self.assertIn(styles('tasks.css'),JS)
        self.assertIn("changeQuery58(digits,true)",insertions)
        self.assertIn("formTitle.focus",insertions)
