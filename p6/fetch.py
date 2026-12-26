import json, re, html, subprocess, concurrent.futures as cf, os, random
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
pick=json.load(open('/tmp/pick.json'))
def get(ch):
    from urllib.parse import quote
    url="https://www.zdic.net/hans/"+quote(ch)
    for _ in range(3):
        p=subprocess.run(["curl","-sL","-m","18","-A",UA,url],capture_output=True)
        if p.returncode==0 and p.stdout: return p.stdout.decode('utf-8','ignore')
    return ""
def clean(seg):
    t=re.sub('<[^>]+>',' ',seg)
    t=html.unescape(t)
    return re.sub(r'\s+',' ',t).strip()
def parse(ch):
    s=get(ch)
    out={'ch':ch,'ok':bool(s)}
    i=s.find('id="swjz"')
    if i>0:
        seg=s[i:i+2600]
        txt=clean(seg)
        # 去掉开头重复字与标题
        m=re.search(r'【(卷[^】]+)】\s*·\s*【([^】]+)】', txt)
        if m:
            out['juan']=m.group(1); out['bu']=m.group(2)
            body=txt[m.end():]
        else:
            body=txt
        for stop in ('说文解字注','反馈','音韵方言','相关词语'):
            k=body.find(stop)
            if k>0: body=body[:k]
        body=body.strip()
        body=re.sub(r'^'+ch+r'\s*说文解字\s*','',body).strip()
        out['swjz']=body[:160]
    j=s.find('id="kxzd"')
    if j>0:
        seg=clean(s[j:j+1500])
        out['kangxi']=seg[:200]
    m=re.search(r'<span class="pinyin">([^<]+)</span>', s)
    out['py']=m.group(1).strip() if m else ''
    return out
res=[]
with cf.ThreadPoolExecutor(max_workers=4) as ex:
    for r in ex.map(parse, pick):
        res.append(r); print(r['ch'], r.get('juan',''), r.get('bu',''), (r.get('swjz') or '')[:40], flush=True)
json.dump(res, open('work/p6/zd6.json','w'), ensure_ascii=False, indent=1)
print('done', len(res), 'with swjz', sum(1 for r in res if r.get('swjz')))
