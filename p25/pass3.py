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
def parse(h):
    m=re.search(r'id="swjz"[^>]*>(.*?)(?:</section>|$)',h,re.S)
    if not m: return None
    t=txtof(m.group(1))
    bu=re.search(r'【([^】]{1,6}部)】',t); juan=re.search(r'【(卷[一二三四五六七八九十卄]+)】',t)
    if not juan: juan=re.search(r'·【(卷[^】]{1,4})】',t)
    body=t
    i=body.find('部】');  body=body[i+3:] if i>0 else body
    for stop in ['说文解字注','反馈','音韵方言']:
        j=body.find(stop); body=body[:j] if j>0 else body
    body=re.sub(r'^[·】]+','',body)
    return dict(t=t,juan=juan.group(1) if juan else "",bu=bu.group(1) if bu else "",body=body[:400])
rows=json.load(open('work/p25/swjz_275.json'))
def ok(r): return bool(r['bu'] and len(re.sub(r'[^\u4e00-\u9fa5]','',r['swjz']))>=4)
tgt={r['char']:r for r in rows if not ok(r)}
print("todo",list(tgt))
cand=dict(钢='鋼',泪='淚',纹='紋',锌='鋅',鸭='鴨',评='評',濂='濂',肚='肚',肩='肩',
          继='㡭',胸='𦙄',罚='罰',饼='餠',井='丼',池='池')
for ch,r in tgt.items():
    for trych in [cand.get(ch,ch),ch]:
        h=get(trych); p=parse(h) if h else None
        if p and p['bu'] and len(re.sub(r'[^\u4e00-\u9fa5]','',p['body']))>=4:
            r.update(juan=p['juan'],bu=p['bu'],swjz=p['body'],head=(trych if trych!=ch else r['head']),
                     flag=("新附" if "新附" in p['body'] else "说文"),swjz_raw=p['t'][:1200],retried=trych)
            print("OK",ch,"<=",trych,"|",p['juan'],p['bu'],"|",p['body'][:50]); break
        time.sleep(0.5)
    else: print("STILLFAIL",ch)
json.dump(rows,open('work/p25/swjz_275.json','w'),ensure_ascii=False,indent=1)
good=[r for r in rows if ok(r)]
print("OK",len(good),"/",len(rows))
print("剩余失败",[r['char'] for r in rows if not ok(r)])
