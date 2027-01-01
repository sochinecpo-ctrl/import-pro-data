"""Read-only document checks. Never send test documents to external services."""
from pathlib import Path
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]


class LocalDocuments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.modules='\n'.join((ROOT/'libipro'/('work_'+part+'.js')).read_text('utf-8')
                              for part in ('model','extract','files','compare'))
        cls.prelude=r"""
const assert=require('node:assert/strict')
const d=dossier127
const col=(file,k,i=0)=>file.rows[i]?.fields[k]
const read=(name,rows,role)=>sources127.read({name,size:21},{assert(){},async fileRows(){return rows}},role)
"""

    def run_node(self, case):
        script="'use strict'\n"+self.modules+self.prelude+"\n;(async()=>{\n"+case+"\n})().catch(e=>{console.error(e);process.exitCode=1})"
        result=subprocess.run(['node','--no-warnings','-'],input=script,text=True,capture_output=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr[:620])

    def test_file_role_and_identifiers(self):
        self.run_node(r"""
const h=['SKU','Description','Qty','Unit','Net','Gross']
const r=['AX-11','Vase','2','PCS','11','13']
const file=await read('packing.csv',[h,r])
assert.equal(file.role,'packing')
assert.equal((await read('PACKING_002.tsv',[h,r])).role,'packing')
assert.equal((await read('unpacking.csv',[h,r])).role,'other')
assert.equal((await read('unpacking list.csv',[h,r])).role,'other')
assert.equal((await read('packing.csv',[['SKU','Amount'],['A','70']])).role,'other')
assert.equal((await read('packing.csv',[h,r],'spec')).role,'spec')
assert.equal((await read('samples.csv',[h,['AB','Invoice holder','1','PCS','1','3']])).role,'other')
assert.equal((await read('unknown.csv',[['Invoice No','SKU','Qty'],['A','A','2']])).role,'other')
assert.equal((await read('P-1.xlsx',[['装箱单'],h,r])).role,'packing')
assert.equal((await read('xy.xlsx',[['Упаковочный лист № 1'],h,r])).role,'packing')
""")

    def test_unlabelled_mass_and_unambiguous_rows(self):
        self.run_node(r"""
const f=await read('packing.csv',[['SKU','Qty','Net','Gross'],['AA','1','7','8'],['BB','2','4 Kg','5公斤']])
const g=await read('invoice.csv',[['Артикул','Кол-во','Нетто, кг','Брутто, кг'],['AA','1','7','8'],['BB','2','4','6']])
const h=await read('装箱单.xlsx',[['货号','数量','净重(千克)','毛重(千克)'],['AA','1','7','8']])
for(const k of ['net','gross']){
 assert.equal(col(f,k).v,null)
 assert.match(col(f,k).reason,/единиц|кг/)
 assert.equal(col(g,k).v,col(h,k).v)
 assert.equal(col(f,k,1).v,k==='net'?'4':'5')
}
const res=compare127.run([f,g])
assert.equal(res.find(x=>x.group==='AA'&&x.k==='net').state,'review')
assert.equal(res.find(x=>x.group==='BB'&&x.k==='gross').state,'diff')
assert.equal(res.find(x=>x.group==='BB'&&x.k==='net').state,'same')
assert.ok(f.warnings.some(w=>w.includes('кг')))
for(const term of ['Net USD','Gross, EUR','Gross weight (lb)','Gross margins','Нетто, т','净重(吨)']){
 assert.equal(d.head(term),null,term)
}
""")

    def test_localized_totals_and_order(self):
        self.run_node(r"""
for(const term of ['Итого','ИТОГО:','Всего','Grand Total','Subtotal','小计','总计：','合计']){
 const f=await read('Invoice.csv',[['SKU','Quantity','Net kg'],['AA','2','2'],[term,'2','2']])
 assert.equal(f.rows.length,1,term)
 assert.equal(col(f,'sku').raw,'AA')
 assert.ok(f.warnings.some(w=>w.includes('итог')))
}
const h=['SKU','Description','Qty','Unit','Net weight (kg)','Gross weight (kg)']
const hits=[['S1','Vacuum cleaner 1500 W','2','PCS','16','20'],['S2','Laptop','4','PCS','6','7']]
const a=await read('invoice.csv',[h,...hits])
const b=await read('packing.csv',[h,...hits.slice().reverse()])
assert.equal(compare127.run([a,b]).filter(x=>x.state==='diff').length,0)
const c=await read('packing.csv',[h,hits[1],['S1','Vacuum cleaner 1600 W','3','PCS','24','29']])
const diff=compare127.run([a,c]).filter(x=>x.state==='diff'&&x.group==='S1')
assert.deepEqual(diff.map(x=>x.k).sort(),['gross','net','quantity','title'])
for(const x of diff)assert.deepEqual(x.entries.map(e=>e.src.n),[2,3])
""")
