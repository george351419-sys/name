import re,json,time,urllib.parse,subprocess
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
def get(ch):
    u="https://www.zdic.net/hans/"+urllib.parse.quote(ch)
    for i in range(4):
        p=subprocess.run(["curl","-sL","-m","35","-A",UA,u],capture_output=True,text=True)
        if p.returncode==0 and len(p.stdout)>5000: return p.stdout
        time.sleep(2)
    return ""
def txtof(x):
    x=re.sub(r'<script.*?</script>|<svg.*?</svg>','',x,flags=re.S)
    return re.sub(r'\s+','',re.sub(r'<[^>]+>','',x).replace('&nbsp;',' '))
def sec(h,idn):
    m=re.search(r'id="%s"[^>]*>(.*?)(?:</section>|$)'%idn,h,re.S)
    return txtof(m.group(1)) if m else ""
chars=['钢','胸','罚','泪','肩','纹','锌','饼','评','濂','肚']
trad={'钢':'鋼','胸':'胷','罚':'罰','泪':'淚','肩':'肩','纹':'紋','锌':'鋅','饼':'餠','评':'評','濂':'濂','肚':'肚'}
out={}
for c in chars:
    for t in [trad[c],c]:
        h=get(t)
        if not h: continue
        kx=sec(h,'kxzd')
        if len(kx)>80:
            out[c]=dict(tried=t,kx=kx[:1500]); print("==",c,"<=",t); print(kx[:600]); break
        time.sleep(0.5)
json.dump(out,open('work/p25/kx11.json','w'),ensure_ascii=False,indent=1)
