"""Repeat probes can explain an outage, but cannot refresh a release or a success."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch
from libipro import pulse, standby, dailylog, observer, crosscheck, federal
from libipro.core import raw, digest, Refuse
from tests.test_cloud import Work, AT, DAY, HEAD
from tests.test_observer import fetch, noop
from tests.test_sitebadge import WHO


class Contacts(Work):
    def setUp(self):
        super().setUp()
        self.stamp()
        missing = ('tax', 'gov', 'documents')
        self.run_checks(failed=missing, alert=('trade',), start={})
        log = dailylog.last_report(self.home)
        last = DAY+'T05:13:01+00:00'
        self.log = dict(log, at=last)
        self.manifest = raw(dict(date='2026-12-21', release=1, codes=5, head=HEAD, sync=self.log))
        with patch.object(observer, 'now', return_value=AT):
            extra = observer.observations(DAY, fetch=fetch, pause=noop)
        self.backup = dict(
            format=standby.VERSION, head=HEAD, report=digest(self.log), day=DAY,
            officialRelease=False, primary=dict.fromkeys(missing, 'timeout'),
            probes=[dict(attempt=3, at=DAY+'T04:12:45+00:00', outcomes=dict.fromkeys(missing, 'timeout')),
                    dict(attempt=4, at=last, outcomes=dict(tax='timeout', gov='connection', documents='dns'))],
            sources=extra, weekly=dict(unavailable=True), taxBackup=dict(index=None, fault='timeout',
                files={federal.LAW_425:dict(fault='timeout',sha256=None)}),
            comparison=None, archive=observer.archive_note(crosscheck.reference()))
        self.backup['levels'] = standby.levels(self.backup, self.log)

    def show(self):
        return pulse.render(WHO, self.manifest, raw(self.backup)).decode('utf-8')

    def section(self, k):
        return self.show().split('<li data-key="'+k+'"',1)[1].split('</details></li>',1)[0]

    def test_only_unreachable_sources_have_retry_times(self):
        before = deepcopy(self.log)
        stamp = pulse.reading_time(AT)
        for key, detail in [('tax','истекло время ожидания'), ('gov','нет соединения'),
                            ('documents','не удалось определить адрес сайта')]:
            row = self.section(key)
            self.assertIn('Общий обход · '+stamp, row)
            self.assertIn('07:12 — истекло время ожидания',row)
            self.assertIn('08:13 — '+detail,row)
            self.assertIn('Время завершения группы запросов по Москве',row)
            self.assertIn('Последняя успешная сверка — нет данных',row)
        for key in set(dailylog.STEPS) - {'tax','gov','documents'}:
            row = self.section(key)
            self.assertNotIn('07:12',row)
            self.assertNotIn('08:13',row)
            self.assertIn(stamp,row)
        self.assertIn('время по Москве',self.show())
        self.assertNotIn('время последней попытки',self.show())
        self.assertEqual(before, self.log)

    def test_technical_evidence_remains_available_under_each_source(self):
        document = self.show()
        self.assertEqual(document.count('<details class="receipt">'),len(dailylog.STEPS))
        for key, step in self.log['steps'].items():
            row = document.split('<li data-key="'+key+'"',1)[1].split('</li>',1)[0]
            self.assertLess(row.index('Последняя успешная сверка'),row.index('Технические сведения'))
            self.assertIn('aria-label="Технические сведения · '+dailylog.TITLES[key]+'"',row)
            advanced=row.split('<details class="receipt">',1)[1]
            self.assertIn('Ответов при общем обходе',advanced)
            self.assertIn('<code>'+step['evidence']+'</code>',advanced)

    def test_cannot_merge_attempts_or_omit_an_outage(self):
        original = deepcopy(self.backup)
        for change in ('response','format','tls','budget','unknown','ok','<script>','missing','extra'):
            self.backup = deepcopy(original)
            outcomes = self.backup['probes'][-1]['outcomes']
            if change == 'missing':
                del outcomes['tax']
            elif change == 'extra':
                outcomes['classification'] = 'timeout'
            else:
                outcomes['gov'] = change
            with self.subTest(change=change),self.assertRaises(Refuse):
                self.show()

    def test_no_contact_inferred_from_past_attempt_or_unchanged_state(self):
        self.backup['probes']=[dict(attempt=2,at=AT,outcomes=dict(gov='response'))]
        row=self.section('gov')
        self.assertIn('Нет ответа',row)
        self.assertNotIn('Время завершения',row)
        self.assertNotIn('08:13',row)
        page=pulse.render(WHO, self.manifest, None).decode()
        self.assertNotIn('Время завершения',page)
        self.assertNotIn('время последней попытки',page)


class Coverage(TestCase):
    def bulletin(self, archived='2026-11',scope='2026-11',stamp='2026-12-22',equal=True):
        v=dict(levels={'classification':'partial'})
        if archived:
            v['comparison']=dict(month=archived,rows=3848,codes=962,equal=equal)
        if stamp:
            v['nsiTime']=dict(updated=stamp)
        if scope:
            v['ftsScope']=dict(month=scope,newestRows=3848,files=3)
        return v

    def row(self, v):
        a={'state':'ok','reason':'','count':3856,'checked':AT,'last':AT,'seen':4,'reused':0,'evidence':'0'*64}
        return pulse.row_html('classification',a,v).replace('\xa0',' ')

    def test_scope_and_contact_are_not_one_date(self):
        html=self.row(self.bulletin())
        for part in ('Файлы сверены','Файлов ФТС — 3.', 'Разных пар «код и описание» — 3 856.', 'ноябрь 2026',
                     'Строк в нём — 3 848', '22.12.2026', 'с этим файлом ФТС',
                     'могут появиться', 'data-extra="0"'):
            self.assertIn(part,html)
        self.assertNotIn('только архив',html)
        self.assertNotIn('резерв HTTPS',html)

    def test_no_old_breakdown_if_the_fts_file_list_is_not_the_one_observed(self):
        for candidate in (None, {}, self.bulletin(scope=None)):
            row=self.row(candidate)
            self.assertIn('Записей по журналу — 3 856.',row)
            self.assertNotIn('Файлов ФТС',row)
            self.assertNotIn('Разных пар',row)
            self.assertNotIn('3 848',row)

    def test_current_check_does_not_confirm_a_newer_or_missing_fts_file(self):
        for scope in ['2026-12',None]:
            result=self.row(self.bulletin(scope=scope))
            self.assertIn('с архивом ФТС за ноябрь 2026',result)
            self.assertEqual('декабрь 2026'in result,scope is not None)
            self.assertNotIn('с этим файлом',result)

    def test_failed_primary_gets_only_a_dated_archive_comparison(self):
        out,extra=pulse.reserve(self.bulletin(equal=False),'classification','error')
        self.assertIs(extra,True)
        self.assertIn('Есть расхождения.',out)
        self.assertIn('с архивом ФТС за ноябрь 2026',out)
        self.assertIn('22.12.2026',out)
        self.assertNotIn('Последний полученный',out)
        self.assertNotIn('совпали',out)

    def test_missing_eec_stamp_is_never_invented(self):
        html=self.row(self.bulletin(stamp=None))
        self.assertNotIn('Дата обновления общего',html)
        self.assertIn('ноябрь 2026',html)
        self.assertEqual(pulse.classification_dates({},'ok'),'')
        self.assertEqual(pulse.classification_dates(self.bulletin(),'review'),'')
        self.assertNotIn('Данные совпали',self.row(self.bulletin(archived=None)))
        self.assertEqual(pulse.classification_dates(self.bulletin(archived=None),'error'),'')

    def test_tax_requires_three_independent_matches_per_copy(self):
        v=dict(taxCopies={'1':['same','same','same'],'2':['same','same'],'3':['same','same','unread'],
                          '4':['same','different','same'],'5':['unread','same','same']},
               federal=dict(gaps=['№ 451-ФЗ']),levels={'tax':'review'},
               portal=dict(tax=dict(count=13,added=4,modified=0,missing=0)))
        original=deepcopy(v)
        out,extra=pulse.reserve(v,'tax','error')
        self.assertEqual(v,original)
        self.assertIs(extra,True)
        for phrase in ('Резерв по HTTP.', '«Парламентской газетой» по HTTPS',
                       'Совпали реквизиты и файлы PDF — 1 из 5.', 'есть пропуски', 'На сумму это не влияет.'):
            self.assertIn(phrase,out)
        self.assertEqual(pulse.reserve(v,'tax','ok'),('',False))
        v['taxCopies']={}
        out,_=pulse.reserve(v,'tax','error')
        self.assertNotIn('газеты',out)
        self.assertNotIn('пропуски',out)
