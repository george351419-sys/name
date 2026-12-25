import re,json,time,urllib.parse,subprocess
from concurrent.futures import ThreadPoolExecutor
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
chars=json.load(open('work/sample4.json'))
def get(ch):
    u="https://www.zdic.net/hans/"+urllib.parse.quote(ch)
    for i in range(3):
        p=subprocess.run(["curl","-sL","-m","30","-A",UA,u],capture_output=True,text=True)
        if p.returncode==0 and len(p.stdout)>5000: return p.stdout
        time.sleep(2)
    return ""
def txt(x):
    x=re.sub(r'<script.*?</script>|<svg.*?</svg>','',x,flags=re.S)
    return re.sub(r'\s+','',re.sub(r'<[^>]+>','',x).replace('&nbsp;',' '))
def sec(h,idn):
    m=re.search(r'id="%s"[^>]*>(.*?)(?:</section>|$)'%idn,h,re.S)
    return txt(m.group(1)) if m else ""
def one(c):
    h=get(c['ch']); s=sec(h,'swjz'); k=sec(h,'kxzd')
    bu=re.search(r'【([^】]{1,6}部)】',s); juan=re.search(r'【(卷[^】]{1,4})】',s)
    head=re.search(r'参考「?([^」|]{1,4})',s)
    body=s
    i=body.find('部】'); body=body[i+3:] if i>0 else body
    for stop in ['说文解字注','反馈','音韵方言']:
        j=body.find(stop); body=body[:j] if j>0 else body
    body=re.sub(r'^[·】]+','',body)
    return dict(pos=c['pos'],ch=c['ch'],py=c['py'],
        juan=(juan.group(1) if juan else ''),bu=(bu.group(1) if bu else ''),
        head=(head.group(1) if head else ''),
        swjz=body[:300],typ=('新附' if '新附' in body else ('说文' if body and bu else '')),
        kx=k[:300])
out=[]
with ThreadPoolExecutor(max_workers=3) as ex:
    for i,r in enumerate(ex.map(one,chars)):
        out.append(r)
        if i%50==0: print(i,r['ch'],r['bu'],flush=True)
        time.sleep(0.3)
json.dump(out,open('work/p4/zd_1000.json','w'),ensure_ascii=False,indent=1)
print('DONE',len(out),sum(1 for r in out if r['bu']))
