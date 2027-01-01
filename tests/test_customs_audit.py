"""Read-only, opt-in historical checks, using no real declaration."""
import subprocess
import unittest
from libipro import presentation, evidence


class Previous(unittest.TestCase):
    def js(self, source):
        code=presentation.MODEL+"\n const a=require('node:assert/strict'),m=review97;\n"+source
        run=subprocess.run(['node','-'],input=code,text=True,capture_output=True,timeout=15)
        self.assertEqual(run.returncode,0,run.stderr[:900])

    def test_switches_are_backwards_compatible(self):
        self.js("""
         for(let mask=0;mask<64;mask++){
          let before=Object.fromEntries(Object.keys(m.switches(null)).map((k,i)=>[k,!!(mask&1<<i)]))
          a.deepEqual(m.preferences109(JSON.stringify(before)),{...before,audit:false})
          const selected={...before,audit:!!(mask&32)}
          a.deepEqual(m.preferences109(JSON.stringify(selected)),selected)
          for(const key of Object.keys(selected))for(const value of [1,'true',null,[],{}])
           a.deepEqual(m.preferences109(JSON.stringify({...selected,[key]:value})),m.preferences109(null))
         }
        """)

    def test_unknown_or_incomplete_switches_are_off(self):
        self.js("""
         const off={...m.switches(null),audit:false}
         for(const x of ['','{','[]','null','"yes"',true,{},'{"audit":true}',JSON.stringify({...off,audit:true,surplus:true})])
          a.deepEqual(m.preferences109(x),off)
        """)

    def test_scope_uses_calendar_dates(self):
        self.js("""
         const f=m.coverage109
         a.equal(f('2023-02-27','2026-02-28'),'older')
         a.equal(f('2023-02-28','2026-02-28'),'within')
         a.equal(f('2024-02-29','2027-02-28'),'within')
         a.equal(f('2024-02-29','2027-03-01'),'older')
         a.equal(f('2025-02-28','2028-02-29'),'within')
         a.equal(f('2025-02-27','2028-02-29'),'older')
         a.equal(f('2026-12-30','2026-12-30'),'within')
         a.equal(f('2027-01-01','2026-12-30'),'future')
         a.equal(f('2026-12-31','2027-01-01'),'within')
         for(const d of ['2027-02-29','2025-04-31','2026-1-01','2026-12-31T00:00Z',null,[],false])
          for(const [a1,b] of [[d,'2026-12-31'],['2026-12-31',d]])a.equal(f(a1,b),'missing')
        """)

    root="""
      const co19={rows:[{idx:1,code:'0000000001'},{idx:2,code:'0000000002'}],flags:[]}
      const doc={kind:'ДТ',items:2,checks:7,co19,issues:[]}
      const row={found:true,held:false},known=[row,row]
    """

    def test_hold_is_independent_of_archived_presence(self):
        self.js(self.root+"""
         co19.rows[1].code='3912398500'
         for(const ref of [known,null]){
          const r=m.flags109(doc,ref)
          a.equal(r.priority,'urgent');a.equal(r.special,true);a.deepEqual(r.held,[2])
         }
        """)

    def test_distinct_missing_held_and_unknown(self):
        self.js(self.root+"""
         a.equal(m.flags109(doc,known).priority,'manual')
         const outage=m.flags109(doc,null)
         a.equal(outage.priority,'incomplete')
         a.deepEqual(outage.absent,[])
         const reply=m.flags109(doc,[{...row,found:false},{...row,held:true}])
         a.deepEqual(reply.absent,[1]);a.deepEqual(reply.held,[2])
         co19.rows[1].code=''
         a.deepEqual(m.flags109(doc,known).missing,[2])
        """)

    def test_anomaly_references_without_private_text(self):
        self.js(self.root+"""
         const extra={what:'private',delta:'-9612.79',what2:'another private value'}
         doc.issues=[0,2,1,2].map(idx=>({idx,...extra}))
         co19.flags=[{idx:1,words:[extra.what]}]
         doc.private='private'
         const saved=JSON.stringify(doc)
         const r=m.flags109(doc,known)
         a.deepEqual(r.payments,[1,2]);a.deepEqual(r.trace,[1])
         a.equal(r.summary,true);a.equal(r.issues,4);a.equal(r.priority,'urgent')
         a.doesNotMatch(JSON.stringify(r),/private|9612|000000000/)
         a.equal(saved,JSON.stringify(doc))
        """)

    def test_no_mixed_or_partial_document(self):
        self.js(self.root+"""
         for(const changes of [{kind:'КДТ'},{co19:null},{items:0},{items:1001},{checks:0},{items:1},
          {issues:[{idx:3}]},{issues:[{idx:'1'}]},{co19:{...co19,flags:[{idx:0}]}}])
          a.throws(()=>m.flags109({...doc,...changes},known))
         for(const ref of [[],[row],['x','y'],[row,{found:1,held:0}],undefined])a.throws(()=>m.flags109(doc,ref))
         co19.rows[1].idx=1
         a.throws(()=>m.flags109(doc,known))
        """)

    def test_boundaries_of_long_checklist(self):
        self.js(self.root+"""
         const n=1000
         doc.items=n
         co19.rows=Array.from({length:n},(_,i)=>({idx:i+1,code:'0000000000'}))
         co19.flags=co19.rows.slice().reverse()
         const r=m.flags109(doc,Array(n).fill(row))
         a.equal(r.priority,'documents');a.equal(r.trace.length,n)
         a.equal(r.trace[0],1);a.equal(r.trace.at(-1),n)
        """)

    def test_existing_parser_and_official_addresses_only(self):
        self.assertEqual(evidence.register()['issueHrefs']['kdt'],'https://docs.eaeunion.org/documents/251/8441/')
        code=presentation.asset('customs_audit.js',30000)
        for part in ('verifyXML18(decodeXML18(buf))','Editions27.inspect109','Editions27.compare109',
                     'if(!live()||n!==version)return',"Contract98.url('kdt'",'noreferrer'):
            self.assertIn(part,code)
        for part in ('Editions27.apply','localStorage','download=', 'postMessage','new DOMParser',
                     'new XMLHttpRequest','sendBeacon','write58(','q.goods','window.location',
                     'document.cookie','document.body','.innerHTML','doc.totals','doc.payItems19',
                     'new Image','clipboard','fetch(','data:text/'):
            self.assertNotIn(part,code)

    def test_compare_each_option_to_original_budget(self):
        self.js(r"""
        const base=611781367n, floor=550000000n
        a.deepEqual(m.variants110(base,floor,'+0,01\r\n-0,02\r\n+1\u00a0000,30\n',3),[base+1n,base-2n,base+100030n])
        a.deepEqual(m.variants110(base,floor,'-617813,67',1),[floor])
        for(let i=1;i<=100;i++){
         const s=Array.from({length:i},(_,k)=>k%2?'-'+k+'.01':'+'+k+'.02').join('\r')
         const r=m.variants110(base,floor,s,i)
         a.equal(r.length,i)
         for(let k=0;k<i;k++)a.equal(r[k],base+BigInt(k%2?-100*k-1:100*k+2))
        }
        """)

    def test_invalid_row_rejects_whole_comparison(self):
        self.js(r"""
        const f=(text,limit=100)=>m.variants110(100000n,70000n,text,limit)
        for(const text of ['-300.01','1\n','−1e2','++1','0','-1001','  ','-0.00','2,000','1.000,00','3\t4','2/3','12 00','<script>','12345678901234'])
          a.throws(()=>f('1\n'+text+'\n-1'))
        a.throws(()=>f('1\n2',1))
        a.throws(()=>f(Array(101).fill('1').join('\n')))
        for(const cap of [101,-1,'100',1.2,0])a.throws(()=>f('1',cap))
        for(const bad of [null,{},'',true,' '.repeat(3200)+'1'])a.throws(()=>f(bad))
        for(const min of [100001n,-1n,0,null])a.throws(()=>m.variants110(100000n,min,'1',1))
        """)

    def test_local_file_expiration_and_revocation(self):
        src=presentation.EXTRA
        for v in ('URL.revokeObjectURL(url)','if(seq!==stamp)return','clearTimeout(timer)',
                  'new Blob([bytes]',"type:'application/pdf'",'performance.now()>=expires',
                  'if(!current())throw Error()', 'window.removeEventListener', 'dialog.removeEventListener'):
            self.assertIn(v,src)
