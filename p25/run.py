import re,json,time,urllib.parse,subprocess,os
from concurrent.futures import ThreadPoolExecutor
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
d=json.load(open('work/merge3.json'));A=d['A']
rows=[a for a in A if a[2]=='A']
if not any(r[0]=='赏' for r in rows): rows.append(['赏','赏赐','A','金','财货归金'])
def clean(h,sec,n=4000):
    m=re.search(r'id="%s"[^>]*>(.{0,%d})'%(sec,n),h,re.S)
    if not m: return ""
    s=re.sub(r'<script.*?</script>|<svg.*?</svg>','',m.group(1),flags=re.S)
    t=re.sub(r'<[^>]+>','|',s); t=re.sub(r'\|+','|',t).replace('&nbsp;',' ').replace('&amp;','&')
    return t
def one(r):
    ch=r[0]; u="https://www.zdic.net/hans/"+urllib.parse.quote(ch); h=""
    for i in range(4):
        p=subprocess.run(["curl","-sL","-m","35","-A",UA,u],capture_output=True,text=True)
        if p.returncode==0 and len(p.stdout)>5000: h=p.stdout;break
        time.sleep(2+i)
    sw=clean(h,'swjz'); kx=clean(h,'kxzd')
    hd="";juan="";bu="";text=""
    m=re.search(r'说文解字·【(卷[^】]+)】·【([^】]+)】\|([^|]{0,400})',sw or "")
    if m: juan,bu,text=m.group(1),m.group(2),m.group(3).strip()
    m2=re.search(r'参考「\|?([^|」]{1,4})',sw or "")
    if m2: hd=m2.group(1)
    flag = "新附" if "新附" in (text or "") else ("说文" if text else "未收")
    kxq=re.search(r'【[^】]*字部】[^|]*\|([^|]{0,300})',kx or "")
    return dict(char=ch,yi=r[1],val=r[3],note=r[4],head=hd,juan=juan,bu=bu,
                swjz=text[:300],flag=flag,swjz_raw=(sw or "")[:600],
                kx=(kxq.group(1).strip()[:200] if kxq else ""),kx_raw=(kx or "")[:400])
out=[]
with ThreadPoolExecutor(max_workers=3) as ex:
    for i,res in enumerate(ex.map(one,rows)):
        out.append(res)
        if i%25==0: print(i,res['char'],res['flag'],res['juan'],res['bu'],flush=True)
        time.sleep(0.4)
json.dump(out,open('work/p25/swjz_275.json','w'),ensure_ascii=False,indent=1)
ok=sum(1 for r in out if len(r['swjz'])>=4 and r['bu'])
print("TOTAL",len(out),"OK",ok,"未收",sum(1 for r in out if r['flag']=='未收'))
