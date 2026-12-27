"""Small explicitly synthetic screens for mechanics, never a legal source."""
from libipro.core import *
from libipro.model import rule,document
from libipro.ledger import wire
def tiny(when='2026-12-21',value='5%'):
    p=document('Контрольный образец','https://eec.eaeunion.org/comission/department/catr/ett/',received=when+'T10:00:00+03:00',checked=when,sha256='1'*64)
    k='1234567890'
    return wire({'schema':SCHEMA,'edition':'a'*64,'destination':'RU','asOf':when,'documents':{'test':p},
        'items':{k:{'name':'Только для испытаний','rates':[rule('duty',[k],['*'],value,['test'],scope='observation')]}},
        'measures':{},'notes':{},'fx':{'date':when,'effective':when,'USD':80,'EUR':90,'CNY':12},
        'coverage':{'amountDates':[when],'tariffOnly':True},'sourceIndex':{'alerts':{}},'classification':{}})

