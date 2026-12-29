"""Public data recovery and rejection cases. All requests here are simulated in memory."""
import socket, ssl
from unittest import TestCase
from unittest.mock import patch
from copy import deepcopy
from libipro.core import *
from libipro import observer as o, standby as a, crosscheck as x, dailylog, hosted, distribute, daily
from tests.test_cloud import Work, AT, DAY, HEAD
from tests.test_hosted import Case, V1, T1

def sample(k):
    if k=='laws':
        s=''.join(f'<div><a href="https://www.pnp.ru/law/download/{num}/">PDF</a><div class="title">'
                  f'<a href="https://www.pnp.ru/law/2026/12/16/federalnyy-zakon-{num}-fz.html">'
                  f'№ {num}-ФЗ «Демонстрационный пример»</a></div><p class="data">16.12.2026</p></div>'
                  for num in range(410,400,-1))
    elif k in ('decrees','orders'):
        what,f=('Постановление','11')if k=='decrees'else('Распоряжение','43')
        s=f'<input name="TYPE_ID_4[]" value="{f}" checked>'
        for n in range(12):
            s+=f'<div><a class="document_title" href="/ru/document?id_4={100+n}-name">{what} Правительства РФ от 01.10.2026 № {n+1}</a><span class="date">Опубликовано: 03.10.2026</span></div>'
    else:
        title,sections=(('Акцизы',['Плательщики акцизов','Ставки акциза','Уплата акциза'])if k=='excise'else
                         ('Налог на добавленную стоимость',['Налогообложение НДС','Вычеты','Льготы']))
        s='<form><h1>'+title+'</h1><div class="page-content__center">'
        s+=''.join('<h2>'+item+'</h2>'for item in sections+['Сроки','Вопросы'])
        s+='<script>no secret</script><input type="hidden" value="anything">'
        s+='<p>Ввоз '+('Проверяемая часть. '*305)+'</p></div></form>'
    return ('<!doctype html><html><body>'+s+'</body></html>').encode()
noop=lambda *_:None
def fetch(u,*args):
    k=next(k for k,(_,url)in a.SOURCES.items() if url==u)
    return sample(k)

class Panels(TestCase):
    def observe(self,earlier=None,pull=fetch):
        with patch.object(o,'now',return_value=AT):return o.observations(DAY,earlier,pull,noop)
    def test_all_sections(self):
        r=self.observe()
        self.assertEqual([v['rows']for v in r.values()],[10,5,5,12,12])
        self.assertTrue(all(v['state']=='first'for v in r.values()))
    def test_second_day_unchanged(self):
        r=self.observe(self.observe())
        self.assertTrue(all(v['state']=='same' for v in r.values()))
    def test_only_real_text_changes(self):
        def edit(u,*z):return fetch(u).replace(b'anything',b'changed').replace(b'no secret',b'new value')
        p=self.observe();q=self.observe(p,edit)
        self.assertEqual(q['vat']['state'],'same')
        self.assertNotEqual(q['vat']['raw'],p['vat']['raw'])
    def test_changed_heading(self):
        def edit(u,*z):return fetch(u).replace('Сроки'.encode(),'Даты'.encode())
        q=self.observe(self.observe(),edit)
        self.assertEqual({k for k,v in q.items()if v['state']=='changed'},{'vat','excise'})
    def test_temporary_error_one_retry(self):
        events=[]
        def pull(u,*z):
            events.append(u)
            if 'pnp.ru'in u and events.count(u)==1:raise TimeoutError('private user text')
            return fetch(u)
        r=self.observe(pull=pull)
        self.assertEqual(len(events),6);self.assertEqual(r['laws']['state'],'first')
    def test_no_retry_on_tls_error(self):
        events=[]
        def pull(u,*z):
            events.append(u)
            if 'pnp.ru'in u:raise ssl.SSLCertVerificationError('private user text')
            return fetch(u)
        r=self.observe(pull=pull)
        self.assertEqual(len(events),5)
        self.assertEqual(r['laws']['fault'],'tls');self.assertIsNone(r['laws']['rows'])
        self.assertNotIn('private',text(r))
    def test_unavailable_observers(self):
        def fail(*_):raise socket.gaierror()
        r=self.observe(pull=fail)
        self.assertTrue(all(v['state']=='noData'and v['rows']is None and not v['content']for v in r.values()))
    def test_law_not_an_official_card(self):
        self.assertRaises(Refuse,o.parse,'laws',sample('laws').replace(b'www.pnp.ru',b'example.org'),DAY)
    def test_duplicate_number(self):
        self.assertRaises(Refuse,o.parse,'laws',sample('laws').replace(b'410',b'409'),DAY)
    def test_name_and_link_disagree(self):
        self.assertRaises(Refuse,o.parse,'laws',sample('laws').replace(b'410-fz',b'411-fz'),DAY)
    def test_no_forward_dates(self):
        self.assertRaises(Refuse,o.parse,'laws',sample('laws').replace(b'2026/',b'2027/'),DAY)
    def test_empty_or_fault_pages(self):
        for k in a.SOURCES:
            for s in (b'',b'<html>Unavailable, try later after some time.</html>'):
                with self.subTest(k=k):self.assertRaises(Refuse,o.parse,k,s,DAY)
    def test_different_ministry_document(self):
        self.assertRaises(Refuse,o.parse,'decrees',sample('orders'),DAY)
    def test_minfin_select_and_old_checkboxes_give_same_facts(self):
        for k in ('orders','decrees'):
            self.assertEqual(o.parse(k,self.menu(k),DAY),o.parse(k,sample(k),DAY))

    @staticmethod
    def menu(k):
        number='11' if k=='decrees' else '43'
        html='<select name="TYPE_ID_4[]" multiple>'
        for i,v,t in [('11','43','Распоряжение'),('30','11','Постановление')]:
            which=' selected="selected"' if v==number else ''
            html+=f'<option data-id="{i}" value="{v}"{which}>{t} Правительства Российской Федерации</option>'
        src=sample(k).decode()
        return (src[:src.index('<input')]+html+'</select>'+src[src.index('<div>'):]).encode()

    def test_no_ambiguous_or_disabled_minfin_selection(self):
        buf=self.menu('decrees')
        for a,b in [(b' selected="selected"',b''),(b'<select ',b'<select disabled '),
                    (b' selected=',b' disabled selected='),(b'value="43"',b'value="43" selected'),
                    (b'value="43"',b'value="11"'),(b'name="TYPE_ID_4[]"',b'name="OTHER"'),
                    (b'</select>',b'</select><select name="TYPE_ID_4[]"></select>'),
                    (b'</select>',b'</select><input name="TYPE_ID_4[]" value="11" checked>')]:
            with self.subTest(change=b):
                self.assertRaises(Refuse,o.parse,'decrees',buf.replace(a,b),DAY)

    def test_minfin_data_id_not_the_filter_value(self):
        buf=self.menu('orders')
        self.assertRaises(Refuse,o.parse,'decrees',buf,DAY)
        self.assertRaises(Refuse,o.parse,'orders',buf.replace(b'value="43"',b'value="110"'),DAY)

    def test_minfin_label_and_each_row_must_follow_selection(self):
        buf=self.menu('orders')
        orig='Распоряжение'.encode()
        other='Постановление'.encode()
        self.assertRaises(Refuse,o.parse,'orders',buf.replace(orig,other,1),DAY)
        i=buf.index(b'</select>')
        self.assertRaises(Refuse,o.parse,'orders',buf[:i]+buf[i:].replace(orig,other,1),DAY)
        self.assertRaises(Refuse,o.parse,'orders',buf[:i]+sample('decrees')[sample('decrees').index(b'<div>'):],DAY)

    def test_minfin_unknown_widget_or_missing_values(self):
        p=sample('orders')
        for v in (b'disabled checked',b'type="hidden" checked',b''):
            self.assertRaises(Refuse,o.parse,'orders',p.replace(b'checked',v),DAY)
    def test_filter_was_removed(self):
        self.assertRaises(Refuse,o.parse,'orders',sample('orders').replace(b' checked',b''),DAY)
    def test_wrong_subject(self):
        self.assertRaises(Refuse,o.parse,'excise',sample('vat'),DAY)
    def test_no_text(self):
        self.assertRaises(Refuse,o.parse,'vat',sample('vat').replace('Проверяемая часть. '.encode(),b''),DAY)
    def test_too_long(self):
        self.assertRaises(Refuse,o.parse,'vat',b'a'*(o.MAX+1),DAY)
    def test_official_fixed_scope(self):
        self.assertEqual({urllib.parse.urlsplit(u).hostname for _,u in a.SOURCES.values()},
                         {'www.pnp.ru','www.nalog.gov.ru','minfin.gov.ru'})
        self.assertNotIn('www.pnp.ru',ORIGINS)
    def test_historical_month_boundary(self):
        self.assertEqual(o.sources.national_window('2027-01-01'),('2026-10-01','2026-07-01'))
    def test_reporting_only_last_verified_observation(self):
        u=self.observe()
        row=dict(archive={},sources=u,format=a.VERSION,report=HEAD)
        history=[dict(action='update',reserve=row,cloud={'checked':{'stamp':HEAD}})]
        self.assertEqual(len(o.previous_sources(history,dict(started=AT))),5)
        history[0]['cloud']['checked']['stamp']='a'*64
        self.assertFalse(o.previous_sources(history,dict(started=AT)))

class Reprobe(Work):
    def setUp(self):
        super().setUp();self.stamp()
        self.run_checks(failed=a.PRIMARY,alert=('trade',))
        self.r=dailylog.last_report(self.home)
        self.docs=read(ROOT/'data/embedded.json.gz')['documents']
        self.calls=[]
    def unavailable(self,u,*x):
        self.calls.append(u);raise TimeoutError('secret error')
    def retry(self,fn=None,attempt=3):
        with patch.object(o,'now',return_value=AT):
            return o.recheck(self.r,self.docs,attempt,fetch=fn or self.unavailable,pause=noop)
    def test_all_failed_domains_only(self):
        z=self.retry()
        self.assertEqual(set(z['outcomes']),set(a.PRIMARY))
        self.assertEqual(len(self.calls),4)
        self.assertEqual(set(z['outcomes'].values()),{'timeout'})
        self.assertNotIn('secret',text(z))
    def test_one_recovered(self):
        def recv(u,*z):
            if 'customs.gov.ru'in u:return b'responding'
            return self.unavailable(u)
        self.assertEqual(self.retry(recv)['outcomes']['classification'],'response')
    def test_no_duplicate_attempt(self):
        self.assertIsNone(self.retry(attempt=2))
    def test_do_not_mask_format_failure(self):
        self.r['steps']['tax']['reason']='format'
        self.assertIsNone(self.retry())
    def test_unrelated_failure_needs_full_scan(self):
        self.run_checks(failed=('tariff',))
        self.r=dailylog.last_report(self.home)
        self.assertIsNone(self.retry())
    def test_partial_success_requires_full_scan(self):
        self.r['steps']['classification']['seen']=1
        self.assertIsNone(self.retry())
    def test_no_false_receipts(self):
        r=raw(self.r);self.retry()
        self.assertEqual(r,raw(dailylog.last_report(self.home)))
    def test_same_day_previous_run_does_not_count(self):
        with patch.object(o,'today',return_value=DAY):
            self.assertFalse(o.later(self.home,T1,DAY,3,[],self.docs))
    def test_schedule_recheck_honors_hour(self):
        self.assertEqual(daily.GAP,3600)
    def test_tls_retries_the_complete_scan(self):
        v=self.retry()
        v['outcomes']['tax']='tls'
        probes=[]
        with patch.object(o,'today',return_value=DAY),patch.object(o,'recheck',return_value=v):
            self.assertFalse(o.later(self.home,AT,DAY,3,probes,self.docs))
            self.assertEqual(probes,[v])
    def test_no_recheck_if_one_needed_source_returns(self):
        v=self.retry()
        v['outcomes']['gov']='response'
        with patch.object(o,'today',return_value=DAY),patch.object(o,'recheck',return_value=v):
            self.assertFalse(o.later(self.home,AT,DAY,3,[],self.docs))
    def test_long_outage_skips_repeated_downloads(self):
        v=self.retry()
        with patch.object(o,'today',return_value=DAY),patch.object(o,'recheck',return_value=v):
            self.assertTrue(o.later(self.home,AT,DAY,3,[],self.docs))
    def test_one_missing_archive_link(self):
        self.assertRaises(Refuse,o.primary_urls,DAY,{})

class Site(Case):
    def setUp(self):
        super().setUp();self.prepare(old=V1,new=V1,state='error')
        self.report=dailylog.last_report(self.home)
        with patch.object(o,'now',return_value=AT):
            self.data=dict(format=a.VERSION,head=self.report['head'],report=digest(self.report),day=DAY,
                officialRelease=False,probes=[],primary={},weekly=None,levels={k:'primary'for k in a.PRIMARY},taxBackup={'index':None,'files':{},'fault':None},comparison=None,archive=o.archive_note(x.reference()),
                sources=o.observations(DAY,fetch=fetch,pause=noop))
        self.include()
    def include(self):
        self.row['reserve']=self.data
        put(self.log,[self.row]);put(self.site/'reserve.json',self.data)
        self.pin=distribute.seal_files(self.site)['sha256']
    def test_good_reserve_does_not_upgrade_failed_primary(self):
        z=self.finish()[-1]
        self.assertEqual(z['state'],'error')
        self.assertFalse(z['cloud']['changed'] or z['cloud']['full'])
        self.assertIn('Парламентская газета',a.summary(self.data,self.report))
    def test_readback(self):
        self.assertEqual(hosted.web_read(self.pin,self.read,'audit')['site'],self.pin)
    def test_ordinary_link_must_match(self):
        def stale(k,n,t):
            if k=='reserve.json'and not t:return b'cached'
            return self.read(k,n,t)
        self.assertRaises(Refuse,hosted.web_read,self.pin,stale,'audit')
    def test_reseal_wrong_report(self):
        self.data['report']='0'*64;self.include()
        self.assertRaises(Refuse,hosted.web_read,self.pin,self.read,'audit')
    def test_reseal_private_input(self):
        self.data['sources']['vat']['unsafe']='x';self.include()
        self.assertRaises(Refuse,self.finish)
    def test_reseal_promoted(self):
        self.data['officialRelease']=True;self.include()
        self.assertRaises(Refuse,self.finish)
    def test_archive_counts_bound(self):
        self.data['archive']['pdf']=33;self.include()
        self.assertRaises(Refuse,self.finish)
    def test_direct_evidence_not_fabricated(self):
        self.data['comparison']={'fingerprint':'b'*64,'rows':1,'codes':1,'distinct':1,'month':'2026-11',
                                 'held':0,'equal':True,'missingBasis':0};self.include()
        self.assertRaises(Refuse,self.finish)
    def test_no_raw_labels(self):
        self.data['primary']['tax']='timeout';self.include()
        self.assertRaises(Refuse,self.finish)
    def test_zero_not_valid(self):
        src=self.data['sources']['laws'];src['rows']=0;self.include()
        self.assertRaises(Refuse,self.finish)
    def test_future_date(self):
        self.data['sources']['vat']['at']='2026-12-29T12:30:00+00:00';self.include()
        self.assertRaises(Refuse,self.finish)
    def test_no_lost_attachment(self):
        (self.site/'reserve.json').unlink()
        distribute.seal_files(self.site)
        self.assertRaises(Refuse,self.finish)
    def test_no_different_copy(self):
        obj=deepcopy(self.data)
        obj['sources']['vat']['content']='a'*64
        put(self.site/'reserve.json',obj)
        distribute.seal_files(self.site)
        self.assertRaises(Refuse,self.finish)

    def test_wrong_change_state_without_earlier_receipt(self):
        self.data['sources']['vat']['state']='same'
        self.include()
        self.assertRaises(Refuse,self.finish)
    def test_claim_change_on_first_run(self):
        self.data['sources']['vat']['state']='changed';self.include()
        self.assertRaises(Refuse,self.finish)
    def test_recheck_attempt_in_future(self):
        self.data['probes']=[dict(attempt=3,at=AT,outcomes={'gov':'timeout'})]
        self.include()
        self.assertRaises(Refuse,self.finish)
    def test_unrelated_outage(self):
        self.data['probes']=[dict(attempt=3,at=AT,outcomes={'gov':'timeout'})]
        self.row['attempt']=3
        self.include()
        self.assertRaises(Refuse,self.finish)
    def test_misdated_new_observation(self):
        self.data['probes']=[dict(attempt=2,at=T1,outcomes={'gov':'response'})]
        self.row['attempt']=2
        self.include()
        self.assertRaises(Refuse,self.finish)
    def test_apparent_disagreement_still_needs_its_documents(self):
        self.data['comparison']={'fingerprint':'b'*64,'rows':1,'codes':1,'distinct':1,'month':'2026-11',
                                 'held':0,'equal':False,'missingBasis':0}
        self.include()
        self.assertRaises(Refuse,self.finish)

class EndToEnd(Work):
    """Exercise the production retry path, with an isolated journal and no external calls."""
    def setUp(self):
        super().setUp();self.stamp()
        self.docs=read(ROOT/'data/embedded.json.gz')['documents']
        self.calls=[]
        from unittest.mock import Mock
        self.scans=[];self.delays=[];self.probes=[];self.n=1
        self.st=Mock(home=self.home,test=False)
        self.st.current.return_value=dict(head=HEAD)
        self.st.active.return_value={'documents':self.docs}
        self.st.event.side_effect=lambda d:d
        self.st.examine.return_value=[dict(date=DAY)]
        self.st.publish.return_value=dict(state='unchanged',id=HEAD)
        self.bot=Mock()
        self.bot.send.return_value='не подключено'
    unavailable=Reprobe.unavailable
    def play(self,hits=None,completed=()):
        hits=hits or {}
        def collect(st,when,attempt):
            self.scans.append(attempt)
            if attempt in completed:
                self.run_checks(at=clock())
                p=dailylog.last_report(self.home)
                put(self.home/'health.json',dict(p,attempt=attempt))
                return 'candidate'
            self.run_checks(failed=a.PRIMARY,alert=('trade',),at=clock())
            p=dailylog.last_report(self.home)
            put(self.home/'health.json',dict(p,attempt=attempt))
            raise ConnectionError('Источник не ответил')
        def clock():
            return (dt.datetime.fromisoformat(AT)+dt.timedelta(hours=self.n-1)).isoformat()
        def wait(n):
            self.delays.append(n);self.n+=1;self.clock.return_value=clock()
        real=o.recheck
        def retry(p,docs,n):
            def get(u,*args):
                if n in hits and 'customs.gov.ru'in u:
                    if isinstance(hits[n],Exception):raise hits[n]
                    return hits[n]
                return self.unavailable(u)
            return real(p,docs,n,fetch=get,pause=noop)
        with patch.object(o,'recheck',side_effect=retry),patch.object(o,'today',return_value=DAY), \
             patch.object(o,'now',side_effect=clock),patch.object(daily,'now',side_effect=clock), \
             patch.object(daily,'today',return_value=DAY),patch.object(daily,'collect',side_effect=collect), \
             patch.object(dailylog,'today',return_value=DAY):
            return daily.job(self.st,bot=self.bot,sleeper=wait,probes=self.probes)
    def test_hours_are_real_intervals_in_contract(self):
        result=self.play()
        self.assertEqual(self.scans,[1])
        self.assertEqual(self.delays,[3600]*3)
        self.assertEqual([p['attempt']for p in self.probes],[2,3,4])
        self.assertEqual(len(self.calls),12)
        self.assertEqual((result['state'],result['attempt']),('error',4))
        self.assertEqual(self.bot.send.call_count,2)
        self.st.publish.assert_not_called()
        j=dailylog.last_report(self.home)
        self.assertEqual((j['attempt'],j['status']),(1,'error'))
        self.assertEqual(j['steps']['tariff']['checked'],AT)
    def test_last_response_restores_full_scan(self):
        out=self.play({4:b'connected'},(4,))
        self.assertEqual(self.delays,[3600]*3)
        self.assertEqual(self.scans,[1,4])
        self.assertEqual(out['state'],'unchanged')
        self.st.publish.assert_called_once_with('candidate')
        self.assertEqual(dailylog.last_report(self.home)['attempt'],4)
    def test_immediate_recovery_stops_retries(self):
        out=self.play({2:b'connected'},(2,))
        self.assertEqual(self.scans,[1,2])
        self.assertEqual(self.delays,[3600])
        self.assertEqual(len(self.probes),1)
        self.assertEqual(out['state'],'unchanged')
    def test_response_alone_never_publishes(self):
        out=self.play({2:b'no valid answer',4:b'document'})
        self.assertEqual(self.scans,[1,2,4])
        self.assertEqual(out['state'],'error')
        self.st.publish.assert_not_called()
    def test_unverified_redirect_reenters_main_validation(self):
        out=self.play({3:ssl.SSLError('TLS handshake')})
        self.assertEqual(self.scans,[1,3])
        self.assertEqual(out['state'],'error')
        self.st.publish.assert_not_called()
    def test_partial_response_not_a_new_authorization(self):
        out=self.play({2:b''})
        self.assertEqual(self.probes[0]['outcomes']['classification'],'format')
        self.assertEqual(self.scans,[1,2])
        self.assertEqual(out['state'],'error')
        self.st.publish.assert_not_called()
