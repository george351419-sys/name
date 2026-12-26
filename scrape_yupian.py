# -*- coding: utf-8 -*-
"""玉篇/類篇/說文/唐韻 补源：抓汉典康熙引文，抽【标签】X切。
输出 jy3_cache.json: {字: {ref: 参考字, pairs:[(label,上字),...], zhiyin:[(label,音)], raw: 片段}}
"""
import json,re,time,urllib.request,urllib.parse,collections,os
from concurrent.futures import ThreadPoolExecutor

UA={'User-Agent':'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
CACHE='work/jy3_cache.json'
D=json.load(open(CACHE)) if os.path.exists(CACHE) else {}

def clean(h):
    h=re.sub(r'<script.*?</script>','',h,flags=re.S)
    h=re.sub(r'<span[^>]*style="display:inline-block[^>]*>.*?</span>','',h,flags=re.S)
    h=re.sub(r'<[^>]+>','',h)
    return h.replace('&nbsp;',' ').replace('\n','')

PAIR=re.compile(r'((?:【[^】]{1,6}】\s*)+)([\u4e00-\u9fff])([\u4e00-\u9fff])切')
ZHI=re.compile(r'((?:【[^】]{1,6}】\s*)+)音([\u4e00-\u9fff])')
REF=re.compile(r'请参考「(.)」|請參考「(.)」|见「(.)」字|參「(.)」')
KF=re.compile(r'康熙字典')

def fetch(ch):
    url='https://www.zdic.net/hans/'+urllib.parse.quote(ch)
    req=urllib.request.Request(url,headers=UA)
    return urllib.request.urlopen(req,timeout=25).read().decode('utf-8','ignore')

def parse(ch):
    h=fetch(ch)
    t=clean(h)
    i=t.find('康熙字典')
    seg=t[i:i+4000] if i>=0 else t
    pairs=[]; zhi=[]
    for m in PAIR.finditer(seg):
        labels=re.findall(r'【([^】]{1,6})】',m.group(1))
        for lb in labels: pairs.append([lb,m.group(2)])
    for m in ZHI.finditer(seg):
        labels=re.findall(r'【([^】]{1,6})】',m.group(1))
        for lb in labels: zhi.append([lb,m.group(2)])
    ref=None
    m2=REF.search(seg)
    if m2: ref=next(g for g in m2.groups() if g)
    return {'pairs':pairs,'zhiyin':zhi,'ref':ref,'raw':seg[:300]}

def one(ch):
    if ch in D and D[ch].get('pairs') is not None: return
    try:
        rec=parse(ch)
    except Exception as e:
        D[ch]={'err':str(e)[:50]}; return
    if rec['ref'] and rec['ref']!=ch and not rec['pairs']:
        try:
            r2=parse(rec['ref']); r2['via']=rec['ref']; D[ch]=r2
        except Exception as e:
            rec['err']='ref:'+str(e)[:40]; D[ch]=rec
    else:
        D[ch]=rec
    time.sleep(0.1)

rows=json.load(open('yy_rows.json'))
todo=[r[0] for r in rows if r[8]=='待核']
with ThreadPoolExecutor(max_workers=6) as ex:
    for i,_ in enumerate(ex.map(one,todo),1):
        if i%50==0:
            json.dump(D,open(CACHE,'w'),ensure_ascii=False); print('done',i,flush=True)
json.dump(D,open(CACHE,'w'),ensure_ascii=False)
ok=sum(1 for k in todo if D.get(k,{}).get('pairs'))
ref=sum(1 for k in todo if D.get(k,{}).get('ref') and not D[k].get('pairs'))
print('总',len(todo),'有切',ok,'仅直音',sum(1 for k in todo if not D.get(k,{}).get('pairs') and D.get(k,{}).get('zhiyin')),'无',sum(1 for k in todo if not D.get(k,{}).get('pairs') and not D.get(k,{}).get('zhiyin')))
lab=collections.Counter(l for k in todo for l,_ in D.get(k,{}).get('pairs',[]))
print(lab.most_common(15))
