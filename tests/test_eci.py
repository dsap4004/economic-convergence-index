import copy
import json
from datetime import date,timedelta
from pathlib import Path
import unittest
from unittest.mock import patch
import tempfile

import model as m
import ingest as i
import eci


class Research(unittest.TestCase):
    def test_formulas(self):
        self.assertAlmostEqual(m.geometric(55,21),1155**.5)
        self.assertEqual(m.geometric(0,50),0)
        self.assertIsNone(m.geometric(0,None))
        for args in [(0,0),(2,1),(-1,2)]:
            self.assertRaises(ValueError,m.share,*args)

    def test_scenarios(self):
        anchors={k:dict(limits=[0,100],approved=True) for k in m.WEIGHTS}
        self.assertEqual(sum(m.WEIGHTS.values()),100)
        for value in [100,0,40,15]:
            inputs=dict.fromkeys(m.WEIGHTS,value)
            self.assertAlmostEqual(m.score(inputs,anchors)['total'],value)
        self.assertEqual(m.score({'integrity':40},anchors)['lower'],6)
        del inputs['internal']
        s=m.score(inputs,anchors)
        self.assertAlmostEqual(s['upper']-s['lower'],12)
        self.assertIsNone(s['total'])
        anchors['cycle']=dict(limits=[100,0],approved=False)
        self.assertEqual(m.score({'cycle':120},anchors,True)['lower'],0)
        self.assertEqual(m.score({'cycle':20},anchors,True)['lower'],4)
        self.assertEqual(m.score({'cycle':20},anchors)['coverage'],0)
        r=m.stocks(80,{'BTC':5,'ALT':15},{'BTC':0,'ALT':5})
        self.assertEqual(r['legacy'],20)
        self.assertEqual(r['BTC']['c'],0)
        self.assertGreater(r['ALT']['c'],80)

    def test_window(self):
        end=date(2025,1,1)
        flows={str(end-timedelta(days=n)):[55,100,21,100] for n in range(365)}
        self.assertAlmostEqual(m.cycle(flows,end)['cycle'],1155**.5)
        flows.pop(str(end))
        self.assertIsNone(m.cycle(flows,end))

    def test_events(self):
        e=dict(chain=1,tx='test',log=1,group=1,action='stake',direction='deploy',native='ETH',
               settlement='ETH',execution='ETH',linked=True,usd=5)
        events=[e,e,dict(e,log=2),dict(e,log=3,group=2,native='USD',direction='release'),
                dict(e,log=4,group=3,linked=False),dict(e,log=5,action='bridge'),
                dict(e,log=6,action='wrapped collateral'),dict(e,log=7,action='exchange transfer')]
        s=m.classify(events,'ETH')
        self.assertEqual(s['internal'],50)
        self.assertAlmostEqual(s['coverage'],200/3)
        self.assertEqual(s['directions']['release']['internal'],0)
        self.assertIsNone(eci.sample()['internal'])

    def test_sources(self):
        data,meta,books=i.load()
        self.assertEqual(books['2026-09-30']['inputs'][0],4900000000)
        self.assertGreater(data['eth']['2017-01-01'][1],0)
        for a in i.ASSETS:
            self.assertGreaterEqual(len(data[a]),3430)
        self.assertEqual(i.load(),(data,meta,books))
        out=eci.calculate()
        self.assertEqual(out['series']['2026-05-23']['btc_TxCnt'],data['btc']['2026-05-23'][1])
        self.assertTrue(out['coverage']['2026']['partial'] if max(data['btc'])<'2026-12-31' else True)
        if Path('site/snapshot.json').exists():
            self.assertEqual(json.loads(Path('site/snapshot.json').read_text()),out)

    def test_revisions(self):
        row=dict(asset='ltc',time='2017-01-01',TxCnt='5',FeeTotNtv='0',IssTotNtv='1',SplyCur='10')
        end=date(2017,1,1)
        self.assertRaises(ValueError,i.parse,'ltc',[row,row],str(end))
        series={'2017-01-01':[10,4,0,1]}
        before=copy.deepcopy(series)
        with tempfile.TemporaryDirectory() as tmp,patch.object(i,'RAW',Path(tmp)):
            for bad in [[],[dict(row,TxCnt=None)]]:
                with self.assertRaises((TypeError,ValueError)):
                    i.update_network('ltc',series,end,lambda _:json.dumps(dict(data=bad)).encode())
                self.assertEqual(series,before)
            for _ in range(2):
                i.update_network('ltc',series,end,lambda _:json.dumps(dict(data=[row])).encode())
            self.assertEqual(len(list(Path(tmp).iterdir())),1)
            self.assertEqual(series[str(end)][1],5)

    def test_failure(self):
        with patch.object(i,'save') as save:
            i.refresh(lambda url: (_ for _ in ()).throw(OSError('offline')))
            save.assert_called_once()
            self.assertTrue(all(json.loads(save.call_args.args[1])['errors'].values()))

    def test_filing_units(self):
        heading=" (in thousands, except units): September 30, 2026 Units Cost Basis Fair Value "
        report=("Crypto assets held for investment"+heading+"Bitcoin 17,954 1,258,890 1,500,848 Ethereum 152,649 346,292 409,997 "
                +"Short-term borrowings"+heading+"Bitcoin 835 66,471 69,734 Ethereum 71,542 174,060 192,014 "
                +"Excludes cash and cash equivalents not measured and recorded at fair value of 4.9 billion")
        row=i.read_report(report,"2026-09-30")
        self.assertEqual(i.filing(row)['inputs'],[4900000000,1500848000,409997000,69734000,192014000])
        self.assertRaises(ValueError,i.read_report,report.replace('thousands','millions'),"2026-09-30")

    def test_recovery(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(i,'RAW',Path(tmp)):
            s={'2017-01-01':[1,1,0,0]}
            end=date(2017,1,1)
            def fail(url):
                raise OSError("provider unavailable")
            self.assertRaises(OSError,i.update_network,'ltc',s,end,fail)
            self.assertEqual(s['2017-01-01'][0],1)
            def response(url):
                return b'{"data":[{"asset":"ltc","time":"2017-01-01","SplyCur":"2","TxCnt":"1","FeeTotNtv":"0","IssTotNtv":"0"}]}'
            i.update_network('ltc',s,end,response)
            self.assertEqual(s['2017-01-01'][0],2)

    def test_schedule(self):
        workflow=Path('.github/workflows/refresh.yml').read_text()
        for token in ['workflow_dispatch','37 9 * * *','deploy-pages','git push','python eci.py refresh','browser.cjs']:
            self.assertIn(token,workflow)
        self.assertLess(workflow.index('unittest'),workflow.index('git push'))
