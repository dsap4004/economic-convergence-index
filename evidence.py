"""Provider observations for each independent channel. No scoring anchors here."""
import csv
import gzip
import json
import time
import urllib.request
from datetime import datetime, timezone, date, timedelta
from pathlib import Path
from urllib.parse import urlencode


from ingest import digest, fetch, save, now
from model import valid

CFG=json.loads(Path("config/evidence.json").read_text())
DB=Path("data/evidence")
DAY=timedelta(days=1)
UTC=timezone.utc
START=date(2024,7,23)


def stamp(ms):
    return datetime.fromtimestamp(ms/1000,UTC).date()


def epoch(d):
    return int(datetime.fromisoformat(str(d)).replace(tzinfo=UTC).timestamp())*1000


def positive(n):
    x=valid(float(n))
    if x==0:
        raise ValueError("zero price or stock")
    return x


def load():
    series,manifests={},{}
    for file in sorted(DB.glob("*.gz")):
        obj=json.loads(gzip.decompress(file.read_bytes()))
        rows=obj.pop("rows")
        if digest(json.dumps(rows,sort_keys=True).encode())!=obj["checksum"]:
            raise ValueError("invalid vintage "+file.name)
        series.setdefault(obj["name"],{}).update(rows)
        manifests.setdefault(obj["name"],[]).append(obj)
    return series,manifests


def commit(name,old,rows,requests):
    if not rows or (old and min(rows)>=min(old) and max(rows)<max(old)):
        raise ValueError("empty or older response")
    for day in rows:
        date.fromisoformat(day)
    if any(min(rows)<=d<=max(rows) and d not in rows for d in old):
        raise ValueError("incomplete revision")
    diff={d:r for d,r in rows.items() if old.get(d)!=r}
    if not diff:
        return
    at=now()
    obj=dict(name=name,at=at,first=min(diff),last=max(diff),requests=requests,
             rows=diff,checksum=digest(json.dumps(diff,sort_keys=True).encode()))
    DB.mkdir(parents=True,exist_ok=True)
    save(DB/(at[:19].replace(':','')+'-'+name+'.json.gz'),
         gzip.compress(json.dumps(obj,sort_keys=True).encode(),mtime=0))


def deposits(get,start,end):
    url=CFG["deposits"]+"&cosd="+str(start)
    rows=csv.DictReader(get(url).decode("utf-8-sig").splitlines())
    result={}
    for row in rows:
        day=date.fromisoformat(row["observation_date"])
        if day.weekday()!=2 or str(day) in result:
            raise ValueError("expected one Wednesday stock")
        if start<=day<=end and row["DPSACBW027SBOG"] not in ("","."):
            result[str(day)]=positive(row["DPSACBW027SBOG"])
    return result


def prices(get,start,end):
    rows={}
    while start<=end:
        last=min(end,start+DAY*299)
        url=CFG["prices"]+"?"+urlencode(dict(assets="btc,eth,usdc",metrics="PriceUSD",
            start_time=str(start),end_time=str(last),page_size=1000,frequency="1d"))
        for row in json.loads(get(url))["data"]:
            day=row["time"][:10]
            name=row["asset"].upper()
            if not str(start)<=day<=str(last) or name in rows.setdefault(day,{}):
                raise ValueError("price date")
            rows[day][name]=positive(row["PriceUSD"])
        start=last+DAY
    if any(set(r)!={"BTC","ETH","USDC"} for r in rows.values()):
        raise ValueError("incomplete prices")
    return rows


def funding(get,start,end,asset):
    # Fetch backwards in hourly pages. Keep the final quote of each UTC day only.
    url=CFG["funding"].format(asset=asset)
    before=epoch(end+DAY)-1
    result={}
    for page in range(60):
        if page:
            time.sleep(2.1)
        rows=json.loads(get(url+"?"+urlencode(dict(start=epoch(start),end=before,limit=250))))
        if not rows:
            break
        for r in rows:
            d=str(stamp(r[0]))
            if not epoch(start)<=r[0]<=before or valid(r[8])>valid(r[7]):
                raise ValueError("invalid funding stock")
            if d not in result or result[d][0]<r[0]:
                result[d]=[r[0],r[7],r[8]]
        before=min(r[0] for r in rows)-1
        if before<epoch(start) or len(rows)<250:
            break
    return {d:r for d,r in result.items() if r[0]-epoch(d)>=23*3600000}


def decode(log,tx):
    c=CFG["compound"]
    asset=c["contracts"][log["address"].lower()]
    action=c["events"][log["topics"][0].lower()]
    words=log["data"][2:]
    if len(words)!=192 or log.get("removed") or tx["hash"]!=log["transactionHash"] or tx["blockHash"]!=log["blockHash"]:
        raise ValueError("inconsistent receipt")
    sender="0x"+words[24:64]
    amount=int(words[64:128],16)
    shares=int(words[128:],16)
    method=tx["input"][:10]
    selectors=["0xdb006a75","0x852a12e3"] if action=="withdraw" else ["0x1249c58b" if asset=="ETH" else "0xa0712d68"]
    direct=(tx.get("to") or "").lower()==log["address"].lower() and tx["from"].lower()==sender.lower() and method in selectors
    if direct:
        arg=int(tx["value"],16) if method=="0x1249c58b" else int(tx["input"][10:74],16)
        if arg!=(shares if method=="0xdb006a75" else amount):
            raise ValueError("position delta mismatch")
    return dict(tx=tx["hash"],log=int(log["logIndex"],16),block=int(log["blockNumber"],16),
                asset=asset,action=action,amount=str(amount),shares=str(shares),method=method,
                direct=direct and shares>0 and amount>0)


def compound(endpoint,old,end):
    c=CFG["compound"]
    def rpc(method,params):
        payload=json.dumps(dict(jsonrpc="2.0",id=1,method=method,params=params)).encode()
        request=urllib.request.Request(endpoint,data=payload,headers={"Content-Type":"application/json"})
        time.sleep(.16)
        with urllib.request.urlopen(request,timeout=25) as r:
            obj=json.load(r)
        if not obj.get("result") and obj.get("result")!=[]:
            raise ValueError(str(obj.get("error","missing result"))[:130])
        return obj["result"]
    def block(n):
        return rpc("eth_getBlockByNumber",[hex(n) if isinstance(n,int) else n,False])
    top=block("finalized")
    n=int(top["number"],16)
    target=epoch(end+DAY)//1000
    if int(top["timestamp"],16)<target:
        raise ValueError("not finalized")
    n-=(int(top["timestamp"],16)-target)//12
    for _ in range(12):
        ts=int(block(n)["timestamp"],16)
        if target<=ts<target+12:
            break
        if ts>=target and int(block(n-1)["timestamp"],16)<target:
            break
        n+=(target-ts+11)//12
    else:
        raise ValueError("missing boundary")
    # Fixed final 3600 blocks of each sampled day, well within one UTC date.
    start=n-3600
    if int(block(start)["timestamp"],16)<target-86400:
        raise ValueError("block date")
    params=dict(address=list(c["contracts"]),topics=[list(c["events"])],fromBlock=hex(start),toBlock=hex(n-1))
    logs=rpc("eth_getLogs",[params])
    if len(logs)>=1000:
        raise ValueError("possible truncation")
    events={}
    for log in logs:
        key=log["transactionHash"],log["logIndex"]
        if key in events or not start<=int(log["blockNumber"],16)<n:
            raise ValueError("duplicate or misplaced event")
        tx=rpc("eth_getTransactionByHash",[key[0]])
        events[key]=decode(log,tx)
    if not events:
        raise ValueError("no event evidence")
    return {str(end):dict(first=start,last=n-1,logsHash=digest(json.dumps(logs,sort_keys=True).encode()),events=list(events.values()))}


def refresh():
    series,manifests=load()
    end=datetime.now(UTC).date()-DAY
    adapters={"deposits":deposits,"prices":prices}
    for ticker in CFG["funds"]:
        adapters[ticker]=lambda g,s,e,t=ticker:fund(g,s,e,t)
    for asset in ("BTC","ETH"):
        adapters[asset]=lambda g,s,e,a=asset:funding(g,s,e,a)
    adapters["compound"]=None
    errors={}
    for name,adapter in adapters.items():
        old=series.get(name,{})
        initial=date(2017,1,1) if name=="deposits" else START
        start=max(initial,date.fromisoformat(max(old))-DAY*7) if old else initial
        if name in ("BTC","ETH") and not old:
            start=max(initial,end-90*DAY)
        requests=[]
        def get(url):
            body=fetch(url)
            requests.append(dict(url=url,sha256=digest(body)))
            return body
        try:
            if name=="compound":
                pending=[end-DAY*i for i in range(30) if str(end-DAY*i) not in old][:7]
                if not pending:
                    continue
                for url in CFG["compound"]["rpc"]:
                    try:
                        rows={}
                        for day in pending:
                            try:
                                rows.update(compound(url,old,day))
                            except ValueError as exc:
                                if str(exc)!="no event evidence":
                                    raise
                                print("No event evidence",day)
                        if not rows:
                            raise ValueError("No events in sampled periods")
                        requests.append(dict(url=url))
                        break
                    except (OSError,ValueError,KeyError) as exc:
                        print("RPC",url,str(exc)[:100])
                else:
                    raise ValueError("No verified event window")
            else:
                rows=adapter(get,start,end)
            commit(name,old,rows,requests)
            print("Validated",name,len(rows),min(rows),max(rows))
            if name in ("BTC","ETH") and old and min(old)>str(initial):
                stop=date.fromisoformat(min(old))-DAY
                requests=[]
                past=adapter(get,max(initial,stop-89*DAY),stop)
                if past:
                    commit(name,old,past,requests)
                    print("Extended",name,min(past),max(past))
        except Exception as exc:
            errors[name]=str(exc)[:180]
            print("::warning::",name,errors[name])
    DB.mkdir(parents=True,exist_ok=True)
    save(DB/"health.json",json.dumps(dict(at=now(),errors=errors)).encode())


def fund(get,start,end,symbol):
    import re
    url=CFG["fund_url"].format(id=CFG["funds"][symbol].split('/')[0])
    text=get(url).decode("utf-8-sig")
    sheet=text.split('ss:Name="Historical">')[1].split('</ss:Worksheet>')[0]
    rows=re.findall(r'<ss:Row\b.*?</ss:Row>',sheet,re.S)
    def values(row):
        return re.findall(r'<ss:Data[^>]*>(.*?)</ss:Data>',row,re.S)
    if values(rows[0])!=["As Of","NAV per Share","Ex-Dividends","Shares Outstanding"]:
        raise ValueError("fund schema")
    result={}
    for row in rows[1:]:
        vals=values(row)
        if not vals:
            continue
        d=datetime.strptime(vals[0],"%b %d, %Y").date()
        if d<start or d>end:
            continue
        if str(d) in result:
            raise ValueError("duplicate fund date")
        if vals[3] in ("--","0","-"):
            continue
        result[str(d)]=[positive(vals[1].replace(",","")),positive(vals[3].replace(",",""))]
    if len(result)<2:
        raise ValueError("no fund history")
    return result


if __name__=="__main__":
    refresh()
