# -*- coding: utf-8 -*-
import json,re,time,urllib.request,urllib.parse,os
from concurrent.futures import ThreadPoolExecutor
rows=json.load(open('yy_rows.json'))
todo=[r[0] for r in rows if r[8]=='待核']
UA={'User-Agent':'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
def clean(h):
    h=re.sub(r'<script.*?</script>','',h,flags=re.S)
    h=re.sub(r'<span[^>]*style="display:inline-block[^>]*>.*?</span>','',h,flags=re.S)
    h=re.sub(r'<[^>]+>','',h)
    return h.replace('&nbsp;',' ').replace('\n','')
# 集韻组: 【集韻】 后可能紧跟多个共享反切的韵书标签
PAT=re.compile(r'【集韻】((?:【[^】]{1,4}】)*)\s*([\u4e00-\u9fff]{1,2})切')
PAT2=re.compile(r'【集韻】((?:【[^】]{1,4}】)*)\s*音([\u4e00-\u9fff])')
D={}
def one(ch):
    url='https://www.zdic.net/hans/'+urllib.parse.quote(ch)
    try:
        req=urllib.request.Request(url,headers=UA)
        h=urllib.request.urlopen(req,timeout=20).read().decode('utf-8','ignore')
    except Exception as e:
        D[ch]={'err':str(e)[:40]}; return
    t=clean(h)
    rec={}
    m=PAT.search(t)
    if m: rec['fq']=m.group(2); rec['shared']=m.group(1); rec['ctx']=m.group(0)
    else:
        m2=PAT2.search(t)
        if m2: rec['zhiyin']=m2.group(2); rec['ctx']=m2.group(0)
    if not rec:
        i=t.find('【集韻】')
        rec['ctx']=t[i:i+50] if i>=0 else None
    D[ch]=rec
    time.sleep(0.12)
with ThreadPoolExecutor(max_workers=5) as ex:
    for i,_ in enumerate(ex.map(one,todo),1):
        if i%150==0:
            json.dump(D,open('jy_cache2.json','w'),ensure_ascii=False); print('done',i,flush=True)
json.dump(D,open('jy_cache2.json','w'),ensure_ascii=False)
print('总',len(todo),'有fq',sum(1 for v in D.values() if v.get('fq')),'直音',sum(1 for v in D.values() if v.get('zhiyin')),'无',sum(1 for v in D.values() if not v.get('fq') and not v.get('zhiyin')))
