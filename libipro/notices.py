"""Opt-in Telegram adapter. Public API only. No token, chat or raw reply is logged."""
from __future__ import annotations
from .core import *
from .release import announce
import urllib.request, re
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):raise Refuse('Перенаправление Telegram запрещено')
def _post(method,body):
    token=os.environ.get('TELEGRAM_BOT_TOKEN','')
    require(re.fullmatch(r'[0-9]{5,16}:[\w-]{25,96}',token,re.ASCII),'Нужен корректный секрет Telegram')
    require(method in ('sendMessage','getUpdates','answerCallbackQuery'),'Неизвестный метод')
    try:
        # Never pass the secret to a shell, a GET form, an HTTP redirect or an error message.
        request=urllib.request.Request('https://api.telegram.org/bot'+token+'/'+method,raw(body),{'Content-Type':'application/json'},method='POST')
        with urllib.request.build_opener(NoRedirect()).open(request,timeout=22)as rsp:
            d=decode(rsp.read(500000))
            if d.get('ok')and 'result'in d:return d['result']
    except Exception:pass
    raise Refuse('Telegram не подтвердил операцию. Проверьте конфигурацию и доступность.')
class Messenger:
    def __init__(self,env=None,post=None):
        env=os.environ if env is None else env
        self.chat=env.get('TELEGRAM_CHAT_ID','')
        self.reviewer=env.get('TELEGRAM_APPROVER_ID','')
        self.enabled=bool(env.get('TELEGRAM_BOT_TOKEN'))and bool(re.fullmatch(r'-?[1-9]\d{0,16}',self.chat))
        self.can_approve=self.enabled and bool(re.fullmatch(r'[1-9]\d{0,16}',self.reviewer))
        self.post=post or _post
    def send(self,d,prefix=''):
        if not self.enabled:return 'не настроено'
        body={'chat_id':self.chat,'text':(prefix+announce(d))[:3650],'allow_paid_broadcast':False,
              'link_preview_options':{'is_disabled':True}}
        if d['state']=='review' and self.can_approve:
            ref=d['request'][:40]
            body['reply_markup']={'inline_keyboard':[[{'text':l,'callback_data':'ip27/'+k+'/'+ref}
                for k,l in [('ok','Подтвердить выпуск'),('no','Оставить прежнюю')]]]}
        try:
            r=self.post('sendMessage',body)
            return 'принято Telegram'if isinstance(r,dict)and r.get('message_id')else'нет квитанции'
        except Exception:return 'ошибка уведомления'
    def read(self,review,offset=0):
        """Dedicated bot, callback only. Clicks from other users, chats and releases cannot approve."""
        if not self.can_approve:return None,offset
        rows=self.post('getUpdates',{'allowed_updates':['callback_query'],'timeout':0,'limit':100,'offset':offset})
        require(isinstance(rows,list),'Некорректный ответ Telegram')
        decisions=set()
        for row in rows:
            n=row.get('update_id')
            if type(n)is not int or n<offset:continue
            offset=n+1
            q=row.get('callback_query')or{};origin=q.get('from')or{};msg=q.get('message')or{}
            if str(origin.get('id'))!=self.reviewer or origin.get('is_bot') is not False:continue
            if str((msg.get('chat')or{}).get('id'))!=self.chat or not q.get('id'):continue
            m=re.fullmatch(r'ip27/(ok|no)/([0-9a-f]{40})',q.get('data')or '')
            if not m or m[2]!=review['request'][:40]:continue
            decisions.add(m[1])
            try:self.post('answerCallbackQuery',{'callback_query_id':q['id'],'text':'Ответ получен. Перед выпуском повторим проверку.'})
            except Exception:pass
        # A refusal always wins if opposite choices arrive together.
        return ('no'if 'no'in decisions else 'ok'if 'ok'in decisions else None),offset

