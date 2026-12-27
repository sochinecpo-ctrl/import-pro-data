from unittest import TestCase
from tests.light import *
from libipro.daily import *
from libipro.pipeline import stage_candidate
from unittest.mock import patch
import tempfile
class Fake:
    def __init__(self):
        self.sent=[];self.answers=[]
        self.settings={'TELEGRAM_CHAT_ID':'-7001','TELEGRAM_APPROVER_ID':'457','TELEGRAM_BOT_TOKEN':'fixture'}
        self.bot=Messenger(self.settings,self.request)
    def request(self,method,body):
        self.sent.append([method,body])
        if method=='sendMessage':return {'message_id':10}
        if method=='getUpdates':return self.answers
        return True
    def click(self,d,op='ok',u=457,c=-7001,bot=False):
        self.answers.append({'update_id':5+len(self.answers),'callback_query':{'id':'one','message':{'chat':{'id':c}},
             'from':{'id':u,'is_bot':bot},'data':'ip27/'+op+'/'+d['request'][:40]}})
class Jobs(TestCase):
    def setUp(self):
        z=tempfile.TemporaryDirectory();self.addCleanup(z.cleanup)
        self.st=Store(z.name,testing=True)
        self.m=self.st.initialize(tiny());self.f=Fake()
        self.sleeps=[];self.calls=0;self.tries=0;self.day='2026-12-22';self.value='6%'
    def collect(self,st,d):
        self.calls+=1
        if self.calls<=self.tries:raise Refuse('Нет ответа источника')
        return stage_candidate(st.home,tiny(d,self.value),st.active(),channel='test').name
    def run_job(self,**kw):
        return job(self.st,bot=self.f.bot,task=self.collect,when=self.day,sleeper=self.sleeps.append,**kw)
    def review(self):
        self.value='11%'
        d=self.run_job()
        self.assertEqual(d['state'],'review')
        return d
    def test_normal(self):
        d=self.run_job()
        self.assertEqual((self.calls,self.sleeps,d['state'],d['telegram']),(1,[],'published','принято Telegram'))
        self.assertIs(self.f.sent[0][1]['allow_paid_broadcast'],False)
        self.assertNotIn('fixture',text(d))
    def test_retries(self):
        self.tries=3
        self.assertEqual(self.run_job()['state'],'published');self.assertEqual(self.sleeps,[3600]*3)
        self.assertEqual(len(self.f.sent),2)
    def test_outage(self):
        self.tries=4
        d=self.run_job()
        self.assertEqual((d['state'],self.calls,self.sleeps),('error',4,[3600]*3))
        self.assertEqual(self.st.current(),self.m)
        self.assertEqual(d['parent'],self.m['head'])
    def test_no_retry(self):
        self.tries=4;self.assertEqual(self.run_job(retries=0)['state'],'error')
        self.assertFalse(self.sleeps)
    def test_error_on_commit(self):
        with patch.object(self.st,'publish',side_effect=OSError):
            self.assertEqual(self.run_job()['state'],'invalid')
        self.assertEqual((self.calls,self.sleeps),(1,[]))
    def test_callback_ok(self):
        d=self.review()
        self.f.click(d)
        q=review_pending(self.st,self.f.bot,d['request'][:24])
        self.assertEqual(q['state'],'published')
        self.assertEqual(self.st.current()['head'],d['id'])
        self.assertRaises(Refuse,review_pending,self.st,self.f.bot,d['request'][:24])
    def test_callback_no(self):
        d=self.review()
        self.f.click(d,'no')
        self.assertEqual(review_pending(self.st,self.f.bot,d['request'])['state'],'blocked')
        self.assertEqual(self.st.current(),self.m)
        self.assertEqual(self.st.publish(d['key'],approved=d['request'],by='reviewer')['state'],'blocked')
    def test_refusal_wins(self):
        d=self.review();self.f.click(d,'ok');self.f.click(d,'no')
        self.assertEqual(self.f.bot.read(d)[0],'no')
    def test_wrong_user(self):
        d=self.review();self.f.click(d,u=58)
        self.assertEqual(self.f.bot.read(d),(None,6))
    def test_wrong_chat(self):
        d=self.review();self.f.click(d,c=-7002)
        self.assertIsNone(self.f.bot.read(d)[0])
    def test_wrong_bot(self):
        d=self.review();self.f.click(d,bot=True)
        self.assertIsNone(self.f.bot.read(d)[0])
    def test_wrong_candidate(self):
        d=self.review();self.f.click({'request':'f'*64})
        self.assertIsNone(self.f.bot.read(d)[0])
    def test_limit_cb(self):
        self.review()
        buttons=self.f.sent[0][1]['reply_markup']['inline_keyboard'][0]
        self.assertTrue(all(0<len(b['callback_data'].encode())<=64 for b in buttons))
    def test_expiry(self):
        self.value='11%';d=self.run_job(wait=45)
        self.assertEqual(self.sleeps,[15]*3)
        self.assertEqual((self.st.current(),d['state']),(self.m,'review'))
    def test_notify_disabled(self):
        self.f.bot=Messenger({},self.f.request)
        d=self.run_job()
        self.assertEqual((self.f.sent,d['telegram']),([],'не настроено'))
    def test_missing_reviewer(self):
        self.f.settings.pop('TELEGRAM_APPROVER_ID');self.f.bot=Messenger(self.f.settings,self.f.request)
        d=self.review()
        self.assertNotIn('reply_markup',self.f.sent[0][1]);self.assertEqual(self.st.current(),self.m)
    def test_notify_failure(self):
        self.f.bot.post=lambda *x:1/0
        d=self.run_job()
        self.assertEqual((self.calls,d['state'],d['telegram']),(1,'published','ошибка уведомления'))
    def test_illegal_channel(self):
        self.assertRaises(Refuse,job,Store(self.st.home),task=self.collect,sleeper=self.sleeps.append)
    def test_retry_limit(self):self.assertRaises(Refuse,self.run_job,retries=4)
    def test_cli_date_mismatch(self):
        self.assertRaises(Refuse,job,Store(self.st.home),when='2000-05-01',sleeper=self.sleeps.append)
    def test_no_secret(self):
        d=self.run_job()
        self.assertNotIn('fixture',str([read(p)for p in (self.st.home/'runs').glob('*')]))

