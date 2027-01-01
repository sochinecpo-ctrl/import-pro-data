"""Source status remains a public reference under partial failure and rollover."""
from libipro import dailylog as dl, sitebadge as sb, source_status as api, distribute
from libipro.core import raw, decode, sha, shift, Refuse, put
from tests.test_cloud import Work, HEAD, DAY
from tests.test_sitebadge import WHO


class PublicStatus(Work):
    def setUp(self):
        super().setUp()
        self.stamp()

    def manifest(self,failed=(),review=(),date=DAY):
        self.run_checks(failed,alert=review,start={})
        return dict(date=date,release=3,codes=1,head=HEAD,sync=dl.last_report(self.home))

    def html(self,who=WHO):
        return sb.OPEN+raw(dict(source=who))+sb.LOAD

    def test_each_section_appears_only_once(self):
        p=decode(api.build(WHO,raw(self.manifest())))
        self.assertEqual(sorted(dl.STEPS),sorted(k for block in p['blocks'] for k in block['sources']))
        self.assertEqual(set(p['sections']),set(dl.STEPS))
        for block in p['blocks']:
            self.assertEqual(block['confirmedFor'],DAY)
            self.assertEqual(block['pending'],[])
        self.assertEqual(p['usage'],'reference-only')

    def test_fresh_exchange_does_not_approve_unconfirmed_tariff(self):
        m=self.manifest(('classification','tax','gov','documents'),('tariff','trade'),'2026-12-21')
        r=api.build(WHO,raw(m))
        body=decode(r)
        self.assertEqual(body['sections']['fx']['confirmedFor'],DAY)
        self.assertFalse(body['sections']['fx']['reference']['archived'])
        self.assertEqual(len(body['check']['pending']),6)
        self.assertIsNone(body['sections']['tax']['confirmedFor'])
        self.assertIsNone(body['check']['confirmedFor'])
        self.assertFalse(api.report_for(r,DAY)['verified'])

    def test_no_new_day_of_approval_on_redeploy(self):
        m=raw(self.manifest())
        who=dict(WHO,event='workflow_dispatch',operation='redeploy',start=shift(DAY)+'T07:00:00+00:00')
        data=api.build(who,m)
        summary=decode(data)
        self.assertEqual(summary['check']['day'],DAY)
        self.assertEqual(summary['check']['expiresAt'],shift(DAY)+'T00:00:00+03:00')
        self.assertTrue(api.report_for(data,DAY)['verified'])
        self.assertFalse(api.report_for(data,shift(DAY))['verified'])
        self.assertFalse(api.report_for(data,shift(DAY,-1))['verified'])

    def test_cannot_mix_another_manifest_or_day(self):
        m=self.manifest()
        info=api.build(WHO,raw(m))
        m['date']='2026-12-21'
        self.assertRaises(Refuse,api.build,WHO,raw(m))
        self.assertEqual(decode(info)['check']['day'],DAY)

    def test_only_safe_fields_from_public_manifest_and_origin(self):
        m=self.manifest()
        m.update(invoice='local only',notes='do not forward')
        obj=raw(m)
        result=api.build(dict(WHO,token='blocked token'),obj)
        self.assertEqual(sha(obj),decode(result)['manifestSha256'])
        for value in (b'local only',b'blocked token',b'do not forward'):
            self.assertNotIn(value,result)

    def test_absent_report_has_no_confirmations(self):
        m=self.manifest()
        del m['sync']
        status=decode(api.build(WHO,raw(m)))
        self.assertEqual(len(status['check']['pending']),15)
        self.assertIsNone(status['check']['day'])
        self.assertIsNone(status['check']['expiresAt'])
        self.assertIsNone(status['check']['confirmedFor'])

    def test_tamper_and_swapped_run_rejected(self):
        m=raw(self.manifest(['tax']))
        status=api.build(WHO,m)
        html=self.html(sb.origin(WHO))
        api.verify(status,html,m,WHO)
        self.assertRaises(Refuse,api.verify,None,html,m)
        self.assertRaises(Refuse,api.verify,status,html,m,dict(WHO,run=123456))
        self.assertRaises(Refuse,api.verify,status,self.html(dict(WHO,run=123456)),m)
        self.assertRaises(Refuse,api.verify,status,b'<html></html>',m)
        self.assertRaises(Refuse,api.verify,status.replace(b'"error"',b'"ok"'),html,m)

    def test_publication_rejects_missing_swapped_and_linked_status(self):
        html=self.html(sb.origin(WHO))
        m=raw(self.manifest(['tax']))
        put(self.home/'data/manifest.json',m)
        self.assertRaises(Refuse,api.local,self.home,html)
        x=self.home/api.FILE
        put(x,api.build(WHO,m))
        api.local(self.home,html)
        x.rename(self.home/'other.json')
        x.symlink_to(self.home/'other.json')
        self.assertRaises(Refuse,api.local,self.home,html)

    def test_weak_lookalikes_are_never_public_assets(self):
        self.assertTrue(distribute.PUBLIC.fullmatch(api.FILE))
        for name in ('status.json.old','status.JSON','stats.json','data/status.json','state/status.json'):
            self.assertFalse(distribute.PUBLIC.fullmatch(name))
