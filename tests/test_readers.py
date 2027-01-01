"""Deterministic tests for the stand-alone read-only comparison helpers."""
import subprocess
from unittest import TestCase

from libipro import presentation


class LocalReaders(TestCase):
    def run_js(self, code):
        script = (presentation.MODEL + "\nconst a=require('node:assert/strict'), m=review97;\n"
                  + "const left=[['Артикул','Количество','Нетто, кг'],['001',1,'10.200'],['AB-7','1000','1,01']];\n"
                  + code)
        test = subprocess.run(['node', '-'], input=script, text=True,
                              capture_output=True, timeout=10)
        self.assertEqual(test.returncode, 0, test.stderr[:480])

    def test_off_until_explicitly_enabled(self):
        self.run_js("""
        const blank={watch:false,packing:false,case:false,client:false,json:false}
        for(const x of [null,'','null','1','[]','{}','[true]','false','undefined'])
          a.deepEqual(m.switches(x),blank)
        for(const key of Object.keys(blank)){
         const selected={...blank,[key]:true}
         a.deepEqual(m.switches(JSON.stringify(selected)),selected)
         for(const value of [1,'true',null,[],{},undefined])
           a.deepEqual(m.switches(JSON.stringify({...selected,[key]:value})),blank)
         a.deepEqual(m.switches(JSON.stringify({...selected,unknown:true})),blank)
        }
        """)

    def test_exact_kopecks_and_no_initialization_from_invalid_strings(self):
        self.run_js(r"""
        for(const value of ['','-1','+1','0','.1','1,0.00','1,001','1.001','1 00,00',
                            '1000 000','1e3','0x1','Infinity','1.','10000000000000','1e309'])
          a.throws(()=>m.variant(1n,value))
        a.equal(m.variant(2n,'0,01',true),1n)
        a.equal(m.variant(1n,'0,01',true),0n)
        a.throws(()=>m.variant(1n,'0,02',true))
        a.throws(()=>m.variant(1,'1,00',false))
        a.throws(()=>m.variant(1n,'0,01','yes'))
        a.equal(m.scalar('8\u202f005\u00a0001,07',2),800500107n)
        a.equal(m.format(800500107n,2),'8\u00a0005\u00a0001,07')
        a.equal(m.format(-1n,2),'−0,01')
        a.equal(m.format(0n,2),'0,00')
        a.equal(m.format(2450000n,6,0),'2,45')
        a.equal(m.format(5000000n,6,0),'5')
        a.equal(m.format(100000n),'100\u00a0000')
        """)

    def test_variants_are_independent(self):
        self.run_js("""
        const cents=611781367n
        a.equal(m.variant(cents,'200,26'),611801393n)
        a.equal(m.variant(cents,'0,01',true),611781366n)
        a.equal(m.variant(cents,'200,26'),611801393n)
        a.equal(cents,611781367n)
        """)

    def test_compare_by_sku_without_editing_inputs(self):
        self.run_js("""
        const right=[['qty','Net weight (kg)','SKU','label'],
                     ['1 000','1.010000','AB-7','x'],[1,'10,2','001','y']]
        const before=JSON.stringify([left,right])
        a.deepEqual(m.compare(left,right),
                    {issues:[],common:2,massCount:2,invoice:2,packing:2})
        a.equal(JSON.stringify([left,right]),before)
        const partial=m.compare(left,right.map(x=>[x[0],x[2]]))
        a.equal(partial.massCount,0)
        a.equal(partial.common,2)
        a.equal(m.compare(left,right.map(x=>[x[0],x[2],x[0]==='qty'?'Брутто, кг':10])).massCount,0)
        """)

    def test_differences_are_per_field(self):
        self.run_js("""
        const right=[left[0],['1',1,'10.2'],['AB-7','999','1,000001']]
        a.deepEqual(m.compare(left,right),{
          issues:[['001','Нет в упаковочном листе'],
                  ['AB-7','Количество, шт.','1\\u00a0000','999'],
                  ['AB-7','Нетто, кг','1,01','1,000001'],
                  ['1','Нет в инвойсе']],common:1,massCount:1,invoice:2,packing:2})
        a.equal(m.compare([['sku','qty'],['А',1]],[['sku','qty'],['A',1]]).common,0)
        a.equal(m.compare([['sku','qty'],['N',1]],[['sku','qty'],['n',1]]).common,0)
        """)

    def test_unclear_columns_or_duplicates_abort_the_comparison(self):
        self.run_js(r"""
        const h=left[0]
        for(const invalid of [null, [h], [], [h,['x',1,2,3]], [['SKU','Qty','qty'],['x','1','2']],
            [['SKU','Цена'],['a','5']], [h,['x',1,1],[' x ',1,1]],[h,['x','1.5',2]],
            [h,['x',0,2]],[h,['x',1,'10.0000021']],[h,['x',1,0]],[h,['x',1,'неясно']],
            [h,['x','+5','']],[h,['x','3 кг','']],[h,['x','1 23','']]])
          a.throws(()=>m.compare(left,invalid))
        for(const sku of ['','  ','=1','@A','+1','x'.repeat(161),'A\u200bB','A\u202eB','A\nB'])
          a.throws(()=>m.compare(left,[h,[sku,1,'']]))
        """)

    def test_full_table_and_limit(self):
        self.run_js("""
        const input=Array.from({length:500},(_,i)=>['A'+i,1+i,'0.000001'])
        const reverse=[left[0],...input.slice().reverse()]
        const pass=m.compare([left[0],...input],reverse)
        a.equal(pass.massCount,500)
        a.equal(pass.issues.length,0)
        a.throws(()=>m.compare(reverse,[...reverse,['extra',100,10]]))
        """)

    def test_per_code_changes_and_missing_code(self):
        self.run_js("""
        const last={rate:'a',foot:'f',nt:'n',ad:'d',fee:'g'}
        const saved=[{code:'0000000001',history:[{...last,fee:'q'},last]}]
        const check=(snap,set=new Set())=>m.changes(saved,()=>snap,set)[0].changed
        const original=JSON.stringify(saved)
        a.deepEqual(check({...last}),[])
        a.deepEqual(check({...last,ad:'x',foot:'x'}),['foot','ad'])
        a.deepEqual(check(null),['code'])
        a.deepEqual(check(last,new Set(['0000000001'])),['publication'])
        a.equal(JSON.stringify(saved),original)
        """)

    def test_catalogue_is_public_data_only(self):
        self.run_js("""
        const db={'0000000002':{name:'б',tax:7,rate:99,customer:'not for export'},
                  '0000000001':{name:'а',note:'not for export'},private:'not for export'}
        const date='2025-11-05'
        const data=m.catalogue(db,{day:date,count:2})
        a.equal(data.archive,true)
        a.equal(data.date,date)
        a.equal(data.kind,'reference-only')
        a.deepEqual(data.entries,[{code:'0000000001',name:'а'},{code:'0000000002',name:'б'}])
        a.ok(!JSON.stringify(data).includes('not for export'))
        for(const count of [0,1,3,undefined, '2'])a.throws(()=>m.catalogue(db,{day:date,count}))
        a.throws(()=>m.catalogue(db,{day:'',count:2}))
        a.throws(()=>m.catalogue({'0000000002':{}},{day:date,count:1}))
        """)

    def test_readers_do_not_send_information(self):
        source = presentation.EXTRA + presentation.MODEL
        for term in ('https:', 'http:', 'tg:', 'fetch(', 'WebSocket', 'sendBeacon', 'XMLHttpRequest',
                     '.innerHTML', '.insertAdjacentHTML', 'document.write(', 'window.open(',
                     'navigator.share(', 'postMessage(', '.submit(', '.setItem(', 'sessionStorage',
                     'writeWatch58(', 'persistList58('):
            self.assertNotIn(term, source)
        self.assertEqual(source.count("write58("), 1)
        self.assertIn("write58('localStorage',key97,raw)", source)

    def test_payment_readers_do_not_bypass_result_checks(self):
        source = presentation.EXTRA
        for check in ('verifyResult58()', 'day!==official.date', 'day>today()', 'DayRates34.bank(day)',
                      'day===today()&&!currentDay()', 'tariffHold13(p.code,day)', '3912398500',
                      'sameResult(copy)', 'if(!current()){close();return}', 'if(!live())return',
                      'input.date!==day', 'input.effective>day'):
            self.assertIn(check, source)
        pdf = source.split('async function clientPDF(', 1)[1]
        for forbidden in ('own.', 'active.', 'row.', 'q.', 'document.', 'localStorage', 'invoiceCopy('):
            self.assertNotIn(forbidden, pdf)
        self.assertEqual(source.count("dl("), 2)
