import re,html,json,urllib.request,xml.etree.ElementTree as ET
from datetime import datetime,timezone
import io,zipfile
cfg=json.load(open('config/evidence.json'))
for k,v in cfg['funds'].items():
    url=cfg['fund_url'].format(id=v.split('/')[0])
    try:
        data=urllib.request.urlopen(url,timeout=20).read()
        print(k,len(data),data[:35])
        if data.startswith(b'PK'):
            z=zipfile.ZipFile(io.BytesIO(data))
            print(z.read('xl/workbook.xml')[:950],z.read('xl/sharedStrings.xml')[:850])
        else:
            for sheet in re.split(r'<(?:ss:)?Worksheet ',data.decode(errors='replace'))[1:]:
                rows=re.findall(r'<(?:ss:)?Row\b.*?</(?:ss:)?Row>',sheet,re.S)
                print(k,sheet[:50],len(rows),[[html.unescape(x)[:45] for x in re.findall(r'<(?:ss:)?Data[^>]*>(.*?)</(?:ss:)?Data>',row,re.S)][:10] for row in rows[:2]])
    except Exception as e:
        print(k,e)
rpc=cfg['compound']
def call(method,params):
    req=urllib.request.Request(endpoint,data=json.dumps(dict(jsonrpc='2.0',id=1,method=method,params=params)).encode(),headers={'Content-Type':'application/json'})
    r=json.load(urllib.request.urlopen(req,timeout=20))
    if 'error' in r: raise ValueError(r['error'])
    return r['result']
for endpoint in ['https://eth.llamarpc.com','https://eth-mainnet.public.blastapi.io','https://eth.api.onfinality.io/public']:
  try:
    n=int(call('eth_blockNumber',[]),16)-12000
    logs=call('eth_getLogs',[dict(address=list(rpc['contracts']),topics=[list(rpc['events'])],fromBlock=hex(n),toBlock=hex(n+7199))])
    print('Compound',endpoint,n,len(logs),logs[0]['transactionHash'] if logs else None)
  except Exception as e:print('RPC',endpoint,e)
