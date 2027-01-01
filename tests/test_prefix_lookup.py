"""Numeric suggestions only. Compare every prefix to a separately built map of descendants."""
import json
import subprocess
import unittest
from libipro import efficiency
from libipro.core import ROOT, read


class NumericIndex(unittest.TestCase):
    def test_every_prefix_season_ranking_refresh_and_rollback(self):
        db = read(ROOT/'data/embedded.json.gz')
        self.assertEqual(len(db['items']),13294)
        body = """'use strict'
const assert=require('node:assert/strict')
const original="""+json.dumps(sorted(db['items']))+r"""
const tnvedLookup=Object.create(null)
let offset=0
// Include groups with only seasonal matches, mixed groups and no warnings.
// Change eligibility without rebuilding the numeric index.
function seasonWarning9(k){return (Number(k.slice(-4))+offset)%7<2?'season':''}
""" + efficiency.PREFIX + r"""
function check(codes,full=false){
 const expected=new Map()
 for(const k of Object.keys(tnvedLookup))delete tnvedLookup[k]
 for(const k of codes.slice().reverse()){
  tnvedLookup[k]={name:k}
  for(let length=1;length<=10;length++){
   const part=k.slice(0,length)
   if(!expected.has(part))expected.set(part,[])
   expected.get(part).push(k)
  }
 }
 if(full)assert.equal(expected.size,52527)
 const frozen=Prefix130.rebuild(new Set(codes.slice().reverse()))
 assert.ok(Object.isFrozen(frozen))
 assert.deepEqual(frozen,codes)
 assert.deepEqual(Prefix130.range(''),codes)
 const copy=Prefix130.range('');copy.pop()
 assert.deepEqual(Prefix130.range(''),codes)
 for(const [q,reverse] of expected){
  const original=reverse.slice().reverse()
  assert.deepEqual(Prefix130.range(q),original,q)
  for(offset=0;offset<2;offset++){
   const old=original.slice().sort((a,b)=>Number(!!seasonWarning9(a))-Number(!!seasonWarning9(b))).slice(0,12)
   assert.deepEqual(Prefix130.range(q,true),old,q)
  }
 }
 for(const bad of [null,{},1,'-',' ','01000000000','+1','1.0','000','１２','[1]','9:','00:0','09a','__proto__'])
  assert.deepEqual(Prefix130.range(bad),[])
}
check(original,true)
const small=['0100000000','0100000001','0200000002','9999999999']
check(small)
for(const invalid of [small.slice(1),[...small.slice(1),small[1]],['x',...small.slice(1)],['0100000003',...small.slice(1)],[100000000,...small.slice(1)]]){
 assert.deepEqual(Prefix130.rebuild(invalid),[])
 assert.deepEqual(Prefix130.range('0100'),[])
}
check(['0100000000','0100000002','0100000003'])
assert.deepEqual(Prefix130.range('0100'),['0100000000','0100000002','0100000003'])
assert.deepEqual(Prefix130.range('0100000001'),[])
check(small)
assert.deepEqual(Prefix130.range('0100'),['0100000000','0100000001'])
check(original,true)
"""
        subprocess.run(['node','-'], input=body.encode(), timeout=60, check=True)
