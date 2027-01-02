"""Local checks only. Synthetic events have no standing as GitHub evidence."""
from libipro.core import *
from libipro import hosted as h, dailylog, distribute
from tests.test_cloud import Work, DAY, AT, HEAD
from unittest.mock import patch
from libipro import ledger

T0='2026-12-27T03:05:11+00:00'
T1='2026-12-27T03:14:15+00:00'
T2='2026-12-27T03:15:16+00:00'
V1=dict(head=HEAD,release=7,codes=5,date=DAY)
V0=dict(head=sha(b'old'),release=6,codes=5,date='2026-12-26')
V2=dict(head=sha(b'older'),release=8,codes=4,date='2026-12-23')
ENV=dict(GITHUB_ACTIONS='true',GITHUB_SERVER_URL='https://github.com',
    RUNNER_ENVIRONMENT='github-hosted',RUNNER_OS='Linux',GITHUB_REPOSITORY=h.OWNER,
    GITHUB_REF='refs/heads/main',GITHUB_REF_TYPE='branch',
    GITHUB_WORKFLOW_REF=h.OWNER+'/'+h.PATH+'@refs/heads/main',IMPORTPRO_VISIBILITY='public',
    GITHUB_RUN_ID='123',GITHUB_RUN_ATTEMPT='1',GITHUB_EVENT_NAME='schedule',
    GITHUB_SHA='1'*40,GITHUB_WORKFLOW_SHA='1'*40,REQUEST='update')

class Case(Work):
    def setUp(self):
        super().setUp()
        self.home=self.home.resolve()
        self.base=self.home
        self.home=self.base/'state'
        self.manifest=self.home/'public/manifest.json'
        self.log=self.home/'joblog.json'
        self.site=self.base/'site'
        self.pins=patch.object(h,'workflow_digest',return_value=sha(b'test stub'))
        self.pins.start();self.addCleanup(self.pins.stop)
        self.env=ENV.copy()
        self.stamp()
        # Drive both the instant and the Moscow calendar from the same fixture.
        # Keep the real stale-day rule active in reflect() and cover it below.
        clock_day=patch.object(dailylog,'today',side_effect=lambda:dailylog.at_day(self.clock.return_value))
        clock_day.start()
        self.addCleanup(clock_day.stop)
    def prepare(self,op='update',old=V0,new=V1,state='published',prior=None,publish=True):
        if op!='update':self.env.update(GITHUB_EVENT_NAME='workflow_dispatch')
        self.env.update(REQUEST=op)
        put(self.manifest,old)
        past=prior or []
        if past:put(self.log,past)
        self.started=h.start(self.base,self.env,T0)
        new=dict(new,previous=old['head'])if old!=new else dict(new)
        # Give the test site real references and files, including the independent
        # journal layers. A manifest alone must not count as a complete download.
        body={sha(x):x for x in (b'approved',b'old',b'older')}[new['head']]
        path=new['date']+'-'+new['head']+'.json.gz'
        full,body_gz=ledger.bundle('snapshots/'+path,body,'full')
        changes,changes_gz=ledger.bundle('diff/'+path,raw([]),'changes')
        item=dict(asOf=new['date'],id=new['head'],parent=None,codes=new['codes'],
                  changes=0,full=full,diff=changes,fx=new['date'])
        item['chain']=ledger.chain_id(item)
        new.update(versions=[item],sha256=new['head'],schema=SCHEMA,diff=changes,changes=0)
        put(self.manifest,new)
        if op=='update':
            self.run_checks(failed=['tariff'] if state=='error'else[],alert=['trade'] if state=='review'else[],tariff_count=new['codes'])
            report=dailylog.reflect(self.home,new['head'],state)
        else:report=None
        self.row=dict(state=state,id=new['head'],at=T1,action=op,active=new['head'],exported=publish,
                      healthOnly=bool(op=='update'and old==new and publish))
        put(self.log,(past+[self.row])[-180:])
        if publish:
            put(self.site/'data'/full['path'],body_gz)
            put(self.site/'data'/changes['path'],changes_gz)
            if report:
                for ref in [report['trace'],*report['layers'].values()]:
                    put(self.site/'data'/ref['path'],(self.home/ref['path']).read_bytes())
            put(self.site/'index.html',b'example')
            put(self.site/'data/manifest.json',dict(new,sync=report) if report else new)
            put(self.site/'data/changelog.md',b'entry')
            self.pin=distribute.seal_files(self.site)['sha256']
        return self
    def finish(self):
        return h.finish(self.base,self.env,self.started,T2)
    def check(self,**opts):return self.prepare(**opts).finish()[-1]['cloud']
    def read(self,k,limit,tag):return (self.site/k).read_bytes()

class Receipt(Case):
    def test_dispatch_and_calendar_hold_are_explicit(self):
        c=self.check()
        self.assertNotIn('Переход года',h.print_receipt({'cloud':c}))
        updated=dict(c,checked=dict(c['checked'],date='2027-01-01'),event='workflow_dispatch')
        msg=h.print_receipt({'cloud':updated})
        self.assertIn('Переход года',msg)
        self.assertIn('по отдельному запросу',msg)
        self.assertNotIn('вручную',msg)

    def test_all_sources_one_run(self):
        c=self.check()
        self.assertEqual((c['before'],c['after']),(h.point(V0),h.point(V1)))
        self.assertEqual((c['run'],c['attempt'],c['event'],c['site']),(123,1,'schedule',self.pin))
        self.assertEqual(c['checked']['counts'],dict(ok=15,error=0,review=0))
        self.assertTrue(c['changed'] and c['full'])
        self.assertEqual(c['checked']['trace'],dailylog.last_report(self.home)['trace']['sha256'])
        self.assertIn('/actions/runs/123',h.print_receipt({'cloud':c}))
    def test_moscow_day_changes_at_2100_utc(self):
        self.clock.return_value=DAY+'T20:59:59+00:00'
        self.assertEqual(dailylog.today(),DAY)
        self.clock.return_value=DAY+'T21:00:00+00:00'
        self.assertEqual(dailylog.today(),shift(DAY))
    def test_yesterdays_result_is_not_fresh(self):
        with patch.object(dailylog,'today',return_value=shift(DAY)):
            self.prepare()
        self.assertEqual(dailylog.last_report(self.home)['status'],'review')
        self.assertRaises(Refuse,self.finish)
    def test_no_change(self):
        c=self.check(old=V1,state='unchanged')
        self.assertTrue(c['full']and not c['changed'])
    def test_failure_holds_financial_version(self):
        c=self.check(old=V1,state='error')
        self.assertEqual((c['changed'],c['full'],c['checked']['counts']['error']),(False,False,1))
    def test_review_not_counted_as_success(self):
        c=self.check(old=V1,state='review')
        self.assertEqual((c['changed'],c['full'],c['checked']['counts']['review']),(False,False,1))
    def test_redeploy_is_never_a_refresh(self):
        c=self.check(op='redeploy',old=V1,state='unchanged')
        self.assertEqual((c['event'],c['full'],c['checked'],c['changed']),('workflow_dispatch',False,None,False))
    def test_manual_update_not_labeled_scheduled(self):
        self.env.update(GITHUB_EVENT_NAME='workflow_dispatch')
        self.assertEqual(self.check()['event'],'workflow_dispatch')
    def test_rollback_goes_back_in_date_not_release(self):
        c=self.check(op='rollback',state='rollback',old=V1,new=V2)
        self.assertTrue(c['changed']and not c['full']and not c['checked'])
    def test_review_without_publication(self):
        c=self.check(op='review',old=V1,state='review',publish=False)
        self.assertIsNone(c['site'])
    def test_retention(self):
        original=[dict(active=V0['head'],i=n)for n in range(180)]
        history=self.prepare(prior=original).finish()
        self.assertEqual(history[:-1],original[1:])
    def test_private_details_excluded(self):
        self.env['API_NOTE']='not public'
        self.assertNotIn(self.env['API_NOTE'],text(self.check()))
    def test_duplicate_attempt(self):
        put(self.log,self.prepare().finish())
        self.assertRaises(Refuse,h.start,self.base,self.env,T2)
        self.env['GITHUB_RUN_ATTEMPT']='2'
        self.assertEqual(h.start(self.base,self.env,T2)['attempt'],2)
    def test_source_day_changed(self):
        self.prepare()
        self.started['start']='2026-12-26T20:59:59+00:00'
        self.assertRaises(Refuse,self.finish)
    def test_attempt_changed(self):
        self.prepare()
        self.env.update(GITHUB_RUN_ATTEMPT='2')
        self.assertRaises(Refuse,self.finish)
    def test_report_belongs_to_previous_launch(self):
        self.prepare(old=V1,state='error')
        self.started['start']='2026-12-27T03:13:59+00:00'
        self.assertRaises(Refuse,self.finish)
    def test_changed_site(self):
        self.prepare();put(self.site/'index.html',b'wrong')
        self.assertRaises(Refuse,self.finish)
    def test_resealed_wrong_manifest(self):
        self.prepare();put(self.site/'data/manifest.json',dict(V1,sync=None))
        distribute.seal_files(self.site)
        self.assertRaises(Refuse,self.finish)
    def test_no_ledger_append(self):
        self.prepare();put(self.log,[])
        self.assertRaises(Refuse,self.finish)
    def test_previous_entry_edited(self):
        self.prepare(prior=[dict(active=V0['head'])]);put(self.log,[{'edit':1},self.row])
        self.assertRaises(Refuse,self.finish)
    def test_wrong_parent(self):
        self.prepare();put(self.manifest,dict(V1,previous='b'*64))
        self.assertRaises(Refuse,self.finish)
    def test_no_files(self):
        self.prepare(publish=False)
        self.assertRaises(Refuse,self.finish)
    def test_missing_source_record(self):
        self.prepare();(self.home/'health.json').unlink()
        self.assertRaises(Refuse,self.finish)
    def test_same_as_template(self):
        with patch.object(h,'PATH','active-copy.txt'):
            put(self.base/h.TEMPLATE,'name: example\n');put(self.base/h.PATH,'name: example\r\n')
            # Use the real verifier in a temporary directory outside any repository.
            self.pins.stop()
            self.assertEqual(h.workflow_digest(self.base),sha(b'name: example'))
            put(self.base/h.PATH,'different')
            self.assertRaises(Refuse,h.workflow_digest,self.base)
    def test_no_scheduled_rollback(self):
        self.assertRaises(Refuse,h.start,self.base,dict(ENV,REQUEST='rollback'),T0)
    def test_reversed_clock(self):
        self.prepare()
        self.assertRaises(Refuse,h.finish,self.base,self.env,self.started,T0)
    def test_no_staged_snapshot(self):
        self.assertRaises(Refuse,h.point,dict(V1,simulation=True))
    def test_source_cannot_claim_rollback(self):
        self.assertRaises(Refuse,h.compare,h.point(V1),h.point(V2),'update','rollback',None,T0,T2)
    def test_review_cannot_be_substituted(self):
        self.assertRaises(Refuse,h.compare,h.point(V0),h.point(V1),'update','review',None,T0,T2)
    def test_old_release(self):
        self.assertRaises(Refuse,h.compare,h.point(V1),h.point(V2),'update','published',None,T0,T2)
    def test_no_increment(self):
        self.assertRaises(Refuse,h.compare,h.point(V0),h.point(dict(V1,release=6)),'update','published',None,T0,T2)
    def test_deployment_only_after_prepare(self):
        cfg=(ROOT/h.TEMPLATE).read_text()
        for a,b in [('hosted begin','libipro.operator'),('hosted record','git add -- state'),
                    ('uses: actions/deploy-pages@','hosted readback')]:
            self.assertLess(cfg.index(a),cfg.index(b))
        self.assertIn('needs.prepare.outputs.site_sha',cfg)
        self.assertIn('persist-credentials: false',cfg)
        self.assertIn("github.repository == '"+h.OWNER+"'",cfg)



class LinkedFiles(Case):
    def setUp(self):
        super().setUp()
        self.prepare()
        self.public=self.site/'data/manifest.json'
        self.m=read(self.public)
        self.sync=self.m['sync']
    def altered(self):
        self.pin=distribute.seal_files(self.site)['sha256']
        self.assertRaises(Refuse,h.web_read,self.pin,self.read,'123-1')
    def replace(self):
        put(self.public,self.m)
        self.altered()
    def loss(self,p):
        (self.site/'data'/p['path']).unlink()
        self.altered()
        self.assertRaises(Refuse,self.finish)
    def test_missing_full(self):self.loss(self.m['versions'][0]['full'])
    def test_missing_changes(self):self.loss(self.m['diff'])
    def test_missing_source_trace(self):self.loss(self.sync['trace'])
    def test_wrong_snapshot_resealed(self):
        put(self.site/'data'/self.m['versions'][0]['full']['path'],b'unrelated')
        self.altered()
        self.assertRaises(Refuse,self.finish)
    def test_exchange_replaced(self):
        put(self.site/'data'/self.sync['layers']['exchange']['path'],b'unrelated')
        self.altered()
        self.assertRaises(Refuse,self.finish)
    def test_orphan_document(self):
        put(self.site/'data/supplements'/('checks-'+'e'*64+'.json.gz'),b'old')
        self.altered()
        self.assertRaises(Refuse,self.finish)
    def test_no_history(self):
        del self.m['versions']
        self.replace()
    def test_broken_chain(self):
        self.m['versions'][0]['chain']='0'*64
        self.replace()
    def test_repeated_snapshot(self):
        self.m['versions'].append(self.m['versions'][0])
        self.replace()
    def test_changed_date(self):
        self.m['date']='2026-12-20'
        self.replace()
    def test_unbound_diff(self):
        self.m['diff']=self.m['versions'][0]['full']
        self.replace()
    def test_missing_history_anchor(self):
        item=self.m['versions'][0]
        del item['full']
        item['chain']=ledger.chain_id(item)
        self.replace()
    def test_ignored_active_version(self):
        self.m['sha256']='8'*64
        self.replace()
    def test_receipt_after_decision(self):
        put(self.log,[dict(self.row,at=T0)])
        self.assertRaises(Refuse,self.finish)
    def test_missing_job_summary_refs(self):
        c=self.finish()[-1]
        msg=h.print_receipt(c,self.sync)
        self.assertIn('Курсы Банка России',msg)
        self.assertIn('Нетарифные ограничения',msg)
        self.assertIn('Проверка источников за '+DAY,msg)
        self.assertNotIn('://docs.eaeunion.org',msg)
        self.assertNotIn('://eec.eaeunion.org',msg)
    def test_summary_stops_on_another_stamp(self):
        c=self.finish()[-1]
        self.sync['attempt']=4
        self.assertRaises(Refuse,h.print_receipt,c,self.sync)
def absent_detail(name):
    def check(self):self.loss(self.sync['layers'][name])
    return check
for item in dailylog.LAYERS.values():
    setattr(LinkedFiles,'test_missing_'+item,absent_detail(item))

class ReadBack(Case):
    def test_hashes_and_normal_page(self):
        self.prepare()
        got=[]
        def audit(k,n,t):
            got.append((k,t))
            return self.read(k,n,t)
        r=h.web_read(self.pin,audit,'123-1')
        self.assertEqual(r['files'],11);self.assertEqual(r['active'],h.point(V1))
        self.assertIn(('index.html',''),got);self.assertIn(('data/manifest.json',''),got)
        self.assertEqual(got[0],(h.CHECK,'123-1'));self.assertEqual(got[-1],(h.CHECK,'123-1-1'))
    def test_check_each_default_url_once_between_matching_inventories(self):
        self.prepare()
        paths=[]
        def fetch(key,limit,tag):
            if not tag:paths.append(key)
            return self.read(key,limit,tag)
        h.web_read(self.pin,fetch,'123-1')
        expected=h.remote_map((self.site/h.CHECK).read_bytes(),self.pin)
        self.assertEqual(paths[0],h.CHECK)
        self.assertEqual(paths[-1],h.CHECK)
        self.assertCountEqual(paths[1:-1],expected.keys())
        for path in expected:
            with self.subTest(path=path):
                def stale(key,limit,tag):
                    return b'from previous release' if not tag and key==path else self.read(key,limit,tag)
                self.assertRaises(Refuse,h.web_read,self.pin,stale,'123-1')
    def test_default_inventory_cannot_change_before_or_after_assets(self):
        self.prepare()
        for stale_at in (1,2):
            calls=[]
            def switched(key,limit,tag):
                if key==h.CHECK and not tag:
                    calls.append(key)
                    if len(calls)==stale_at:return b'other edition'
                return self.read(key,limit,tag)
            self.assertRaises(Refuse,h.web_read,self.pin,switched,'123-1')
    def test_truncated_transfer_rechecks_the_entire_release(self):
        self.prepare()
        waits=[];calls=[]
        def truncated(key,limit,tag):
            if key==h.CHECK:calls.append(tag)
            if not tag and key.startswith('data/snapshots/') and not waits:
                raise h.IncompleteRead(b'fragment',17)
            return self.read(key,limit,tag)
        result=h.retries(self.pin,123,truncated,waits.append)
        self.assertEqual(result['readAttempt'],2)
        self.assertEqual(waits,[10])
        self.assertIn('123-2',calls)
        self.assertEqual(calls[-1],'123-2-1')
    def test_wrong_plain_index(self):
        self.prepare()
        def stale(k,n,t):return b'older'if not t and k=='index.html'else self.read(k,n,t)
        self.assertRaises(Refuse,h.web_read,self.pin,stale,'123-1')
    def test_wrong_plain_manifest(self):
        self.prepare()
        def stale(k,n,t):return b'older'if not t and k.startswith('data/')else self.read(k,n,t)
        self.assertRaises(Refuse,h.web_read,self.pin,stale,'123-1')
    def test_switched_during_read(self):
        self.prepare()
        def swap(k,n,t):return b'newer'if t=='123-1-1'else self.read(k,n,t)
        self.assertRaises(Refuse,h.web_read,self.pin,swap,'123-1')
    def test_backoff(self):
        self.prepare()
        def delayed(k,n,t):
            if t in ('123-1','123-2'):raise TimeoutError()
            return self.read(k,n,t)
        waits=[]
        self.assertEqual(h.retries(self.pin,123,delayed,waits.append)['readAttempt'],3)
        self.assertEqual(waits,[10,25])
    def test_give_up(self):
        self.prepare();elapsed=[]
        self.assertRaises(Refuse,h.retries,'0'*64,123,self.read,elapsed.append)
        self.assertEqual(elapsed,[10,25,50,90])
    def test_hash_injection_rejected(self):
        self.assertRaises(Refuse,h.retries,'0'*64+'\nmore',123,self.read)
    def test_external_path_rejected(self):
        self.assertRaises(Refuse,h.public_file,'https://invalid.example/',5,'123-1')
    def test_missing_core_files(self):
        b=b'0'*64+b'  index.html\n'
        self.assertRaises(Refuse,h.remote_map,b,sha(b))
    def test_unlisted_path(self):
        b=b'0'*64+b'  ../example\n'
        self.assertRaises(Refuse,h.remote_map,b,sha(b))
    def test_duplicate(self):
        b=(b'0'*64+b'  index.html\n')*2
        self.assertRaises(Refuse,h.remote_map,b,sha(b))
    def test_no_site_files(self):
        self.prepare()
        def unavailable(k,n,t):raise ConnectionError('temporary')
        self.assertRaises(Refuse,h.retries,self.pin,123,unavailable,lambda n:None)
    def test_mixed_case_bad_hash(self):
        self.assertRaises(Refuse,h.ident,'AB'*32)

def fault(field,bad):
    def run(self):self.assertRaises(Refuse,h.verified_runner,{**ENV,field:bad})
    return run
for key,value in dict(GITHUB_ACTIONS='false',GITHUB_SERVER_URL='http://example.invalid',
    RUNNER_ENVIRONMENT='self-hosted',RUNNER_OS='Windows',GITHUB_REPOSITORY='other/project',
    GITHUB_REF='refs/heads/other',GITHUB_REF_TYPE='tag',GITHUB_WORKFLOW_REF='unrelated',
    IMPORTPRO_VISIBILITY='private',GITHUB_RUN_ID='0',GITHUB_RUN_ATTEMPT='-1',GITHUB_EVENT_NAME='dynamic',
    GITHUB_SHA='b'*40,GITHUB_WORKFLOW_SHA='wrong').items():
    setattr(Receipt,'test_wrong_'+key.lower(),fault(key,value))


class RollingReferences(Case):
    def chain(self):
        # 62 test releases span the February leap day. Only the last 60
        # are exported. The selected release can be older than the last row.
        records=[]; parent=None
        for n in range(62):
            d=shift('2024-01-27',n)
            value=raw(dict(asOf=d,amount=n))
            head=sha(value)
            path=d+'-'+head+'.json.gz'
            f,_=ledger.bundle('snapshots/'+path,value,'full')
            changes,_=ledger.bundle('diff/'+path,raw([]),'changes')
            r=dict(asOf=d,id=head,parent=parent,codes=2,changes=0,full=f,diff=changes,fx=d)
            if parent:r['delta']=ledger.bundle('deltas/'+path,raw([n]),'delta')[0]
            records.append(r)
            parent=head
        a=ledger.public_history(records)
        files={'data/'+x['path']:x['sha256'] for rec in a for k,x in rec.items() if k in ('full','diff','delta')}
        return a,files
    def test_sixty_release_window(self):
        a,f=self.chain()
        self.assertEqual(len(a),60)
        self.assertFalse(a[0].get('delta'))
        self.assertGreater(len(f),120)
        self.assertEqual(set(h.verify_data_files(ledger.manifest(a),f)),set(f))
    def test_recovered_historical_pointer(self):
        a,f=self.chain()
        entry=next(v for v in a if v['asOf']=='2024-02-29')
        m=ledger.manifest(a,entry['id'],seq=63)
        self.assertEqual(set(h.verify_data_files(m,f)),set(f))
    def test_gap_in_delta(self):
        a,f=self.chain()
        del f['data/'+a[1]['delta']['path']]
        self.assertRaises(Refuse,h.verify_data_files,ledger.manifest(a),f)
    def test_unrelated_parent(self):
        a,f=self.chain()
        a[2]['parent']=a[0]['id']
        a[2]['chain']=ledger.chain_id(a[2])
        self.assertRaises(Refuse,h.verify_data_files,ledger.manifest(a),f)
    def test_inconsistent_file_length(self):
        self.prepare()
        m=read(self.site/'data/manifest.json')
        r=m['versions'][0]
        r['full']['bytes']+=1
        r['chain']=ledger.chain_id(r)
        put(self.site/'data/manifest.json',m)
        pin=distribute.seal_files(self.site)['sha256']
        self.assertRaises(Refuse,h.web_read,pin,self.read,'123-1')
    def test_missing_layer_and_honest_report(self):
        self.prepare(old=V1,state='error')
        row=self.finish()[-1]
        msg=h.print_receipt(row,dailylog.last_report(self.home))
        self.assertIn('задержка · нет ответа',msg)
        self.assertIn('Новая расчётная база не подтверждена',msg)
        self.assertLess(msg.index('| Тариф и коды'),msg.index('| Курсы Банка России'))
        self.assertNotIn('private raw response',msg)
    def test_review_first(self):
        self.prepare(old=V1,state='review')
        msg=h.print_receipt(self.finish()[-1],dailylog.last_report(self.home))
        self.assertIn('нужна проверка · сверить изменения',msg)
        self.assertLess(msg.index('| Решения о защите рынка'),msg.index('| Тариф и коды'))
    def test_deploy_only_no_day(self):
        self.prepare(op='redeploy',old=V1,state='unchanged')
        self.assertNotIn('Проверка источников за',h.print_receipt(self.finish()[-1],None))
