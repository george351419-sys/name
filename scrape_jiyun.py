# -*- coding: utf-8 -*-
import json,re,time,urllib.request,urllib.parse,os
from concurrent.futures import ThreadPoolExecutor
rows=json.load(open('yy_rows.json'))
todo=[r[0] for r in rows if r[8]=='待核']
cache='jy_cache.json'
D=json.load(open(cache)) if os.path.exists(cache) else {}
UA={'User-Agent':'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
def strip_tags(h):
    h=re.sub(r'<script.*?</script>','',h,flags=re.S)
    h=re.sub(r'<span[^>]*style="display:inline-block[^>]*>.*?</span>','',h,flags=re.S)  # 缺字图
    h=re.sub(r'<[^>]+>','',h)
    return h.replace('&nbsp;',' ')
PAT=re.compile(r'【集韻】([^【]{0,60}?)([\u4e00-\u9fff]{1,2})切')
def one(ch):
    if ch in D: return
    url='https://www.zdic.net/hans/'+urllib.parse.quote(ch)
    try:
        req=urllib.request.Request(url,headers=UA)
        h=urllib.request.urlopen(req,timeout=20).read().decode('utf-8','ignore')
    except Exception as e:
        D[ch]={'err':str(e)[:40]}; return
    t=strip_tags(h)
    m=PAT.search(t)
    if m: D[ch]={'fq':m.group(2),'ctx':m.group(0)[:40]}
    else:
        D[ch]={'fq':None}
    time.sleep(0.15)
with ThreadPoolExecutor(max_workers=4) as ex:
    for i,_ in enumerate(ex.map(one,todo),1):
        if i%100==0:
            json.dump(D,open(cache,'w'),ensure_ascii=False); print('done',i,flush=True)
json.dump(D,open(cache,'w'),ensure_ascii=False)
ok=sum(1 for v in D.values() if v.get('fq'))
print('总',len(todo),'缓存',len(D),'命中反切',ok)
