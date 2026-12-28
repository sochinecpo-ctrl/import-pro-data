"""The publisher may silently truncate a long date range at 500 records."""
import datetime as dt
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlsplit,parse_qs
from libipro import sources as s
from libipro.core import Refuse


class Partition:
    def __init__(self,data,change=None):
        self.rows=data
        self.calls=[]
        self.change=change

    def get(self,url):
        self.calls.append(url)
        return type("Result",(),{"read":lambda _self:url})()

    def at(self,url,n):
        q={k:v[0] for k,v in parse_qs(urlsplit(url).query).items()}
        assert q['page_number']==str(n) and q['page_size']=='100'
        a,b=q['date_published_from'],q['date_published_to']
        selection=sorted(((v['published'],k,v)for k,v in self.rows.items() if a<v['published']<=b),reverse=True)
        effective=selection[:500]
        page={k:v for _,k,v in effective[100*(n-1):100*n]}
        result=(len(effective),page)
        return self.change(a,b,n,*result) if self.change else result

    def run(self,a,b):
        with patch.object(s,'eec_page',self.at):
            return s.bulletin(self,a,b)


def items(start,count,unique_dates=150):
    first=dt.date.fromisoformat(start)
    return {str(k):dict(name='Дело '+str(k),published=(first+dt.timedelta(days=k%unique_dates)).isoformat())for k in range(count)}


class Coverage(TestCase):
    def test_truncated_year_keeps_the_oldest_document(self):
        data=items('2026-01-12',711,345)
        source=Partition(data)
        self.assertEqual(source.run('2025-12-31','2026-12-28'),data)
        self.assertEqual(len(source.calls),5+12)
        self.assertEqual(len(set(source.calls)),17)

    def test_short_normal_window_one_request(self):
        client=Partition(items('2026-12-01',98,28))
        self.assertEqual(len(client.run('2026-11-30','2026-12-28')),98)
        self.assertEqual(len(client.calls),1)

    def test_overflow_in_one_month(self):
        data=items('2026-12-01',710,28)
        self.assertEqual(Partition(data).run('2026-11-30','2026-12-28'),data)

    def test_exact_threshold_needs_independent_coverage(self):
        data=items('2026-04-01',500,2)
        source=Partition(data)
        self.assertEqual(source.run('2026-03-31','2026-04-02'),data)
        self.assertGreater(len(source.calls),5)

    def test_even_a_day_needs_headroom(self):
        for size in (500,501,780):
            with self.subTest(size=size),self.assertRaisesRegex(Refuse,'предельный'):
                Partition(items('2026-12-01',size,1)).run('2026-12-01','2026-12-01')

    def test_single_leap_day(self):
        src=Partition(items('2024-02-29',143,1))
        self.assertEqual(len(src.run('2024-02-29','2024-02-29')),143)
        self.assertIn('date_published_from=2024-02-28',src.calls[0])

    def test_month_year_and_leap_boundaries(self):
        for date in ['2023-02-28','2024-02-29','2025-12-31','2026-12-31','2099-12-31','2100-02-28']:
            left=dt.date.fromisoformat(date)
            data=items((left-dt.timedelta(days=12)).isoformat(),601,64)
            requested={k:v for k,v in data.items()if v['published']>date}
            with self.subTest(date=date):
                self.assertEqual(Partition(data).run(date,(left+dt.timedelta(days=51)).isoformat()),requested)

    def test_gap_between_months_is_allowed_when_verified(self):
        rows=items('2026-01-02',25)
        rows['202']={'published':'2026-03-01'}
        self.assertEqual(Partition(rows).run('2025-12-31','2026-03-01'),rows)

    def test_unexplained_empty_period_is_held(self):
        with self.assertRaises(Refuse):Partition({}).run('2026-01-01','2026-03-02')

    def test_deletion_in_an_uncapped_month(self):
        def lost(a,b,n,num,data):
            if a=='2026-01-31':return 0,{}
            return num,data
        with self.assertRaisesRegex(Refuse,'расходится'):
            Partition(items('2026-01-01',50,50),lost).run('2025-12-31','2026-02-28')

    def test_metadata_cannot_change_between_reads(self):
        def edit(a,b,n,num,data):
            if b=='2026-03-31' and n==1:
                k=next(iter(data))
                data[k]={**data[k],'name':'Другой заголовок'}
            return num,data
        with self.assertRaisesRegex(Refuse,'расходится'):
            Partition(items('2026-01-01',750,90),edit).run('2025-12-31','2026-12-28')

    def test_repeated_id_in_different_months(self):
        def repeat(a,b,n,num,data):
            if a=='2026-01-31' and b=='2026-02-28':
                data['0']=data.pop(next(iter(data)))
            return num,data
        with self.assertRaisesRegex(Refuse,'Повтор'):
            Partition(items('2026-01-01',58,58),repeat).run('2025-12-31','2026-02-28')

    def test_repeated_id_between_pages(self):
        def repeat(a,b,n,num,data):
            if n==2:data['149']=data.pop(next(iter(data)))
            return num,data
        with self.assertRaises(Refuse):
            Partition(items('2026-01-01',150,1),repeat).run('2025-12-31','2026-01-02')

    def test_shifted_page(self):
        def short(a,b,n,num,data):
            if n==1:data.pop(next(iter(data)))
            return num,data
        with self.assertRaises(Refuse):
            Partition(items('2026-01-01',110,5),short).run('2025-12-31','2026-01-31')

    def test_other_total(self):
        def bigger(a,b,n,num,data):
            return num+int(n==2),data
        with self.assertRaises(Refuse):
            Partition(items('2026-01-01',110,5),bigger).run('2025-12-31','2026-01-31')

    def test_injection_before_or_after(self):
        for date in ['2026-03-01','2026-03-03']:
            with self.subTest(date=date),self.assertRaises(Refuse):
                Partition(items('2026-03-02',1),lambda *args:(1,{'1':{'published':date}})).run('2026-03-01','2026-03-02')

    def test_reject_invalid_input_before_download(self):
        for a,b in [('2026-01-01','2025-11-30'),('0001-01-01','0001-01-01'),('2026-02-30','2026-02-28')]:
            client=Partition({})
            with self.subTest(a=a,b=b),self.assertRaises(ValueError):client.run(a,b)
            self.assertEqual(client.calls,[])

    def test_bound_number_of_requests(self):
        client=Partition(items('2025-01-01',11,10))
        with self.assertRaises(Refuse):client.run('2024-12-31','2041-01-01')
        self.assertLessEqual(len(client.calls),50)
