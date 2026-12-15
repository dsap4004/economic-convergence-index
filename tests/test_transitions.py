import unittest
from datetime import date,timedelta
import transitions as t
import evidence


class Channels(unittest.TestCase):
    def test_contribution(self):
        self.assertEqual(t.contribution({'bitcoin':3,'capture':5,'integrity':10}),
                         dict(lower=8,upper=25,coverage=13,total=None))
        self.assertEqual(t.contribution(t.MIGRATION)['total'],30)

    def test_window(self):
        book={str(date(2024,1,1)+timedelta(days=i)):[10+i%2,100] for i in range(366)}
        _,windows=t.flow_windows(book)
        self.assertEqual(windows['2024-12-31']['inbound'],0)
        book['2024-12-31']=[11,98]
        self.assertEqual(t.flow_windows(book)[1]['2024-12-31']['outbound'],22)
        self.assertIsNone(t.flow_windows(book)[1]['2024-12-31']['attributed'])

    def test_real_sources(self):
        s,meta=evidence.load()
        d='2026-12-14'
        rows,annual,events=t.measure(s)
        self.assertGreater(len(s['deposits']),500)
        self.assertAlmostEqual(rows[d]['IBIT'],s['IBIT'][d][0]*s['IBIT'][d][1])
        self.assertAlmostEqual(rows[d]['ETHJoint']**2,rows[d]['ETHShare']*rows[d]['ethReserve'])
        self.assertNotIn('depositMix',rows[d])
        self.assertIn(d,annual)
        self.assertIn(d,events)
        self.assertTrue(all(x['requests'] for items in meta.values() for x in items))

    def test_direct(self):
        c=evidence.CFG['compound']
        log=dict(address=next(iter(c['contracts'])),topics=[next(iter(c['events']))],
                 data='0x'+''.join('%064x'%v for v in (1,2,3)),transactionHash='x',
                 blockHash='b',logIndex='0x1',blockNumber='0x1')
        tx={'hash':'x','blockHash':'b','from':'0x'+'0'*39+'1','to':log['address'],'input':'0x1249c58b','value':'0x2'}
        self.assertTrue(evidence.decode(log,tx)['direct'])
        tx['to']='other'
        self.assertFalse(evidence.decode(log,tx)['direct'])
