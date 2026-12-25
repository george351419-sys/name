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
    t=re.sub(r'<[^>]+>','',x).replace('&nbsp;',' ').replace('&amp;','&')
    return re.sub(r'\s+','',t)
def parse(h):
    m=re.search(r'id="swjz"[^>]*>(.*?)(?:</section>|$)',h,re.S)
    if not m: return None
    seg=m.group(1); t=txtof(seg)
    juan=re.search(r'卷[^】]{1,3}',t); bu=re.search(r'【([^】]{1,6}部|一卷)】',t)
    head=re.search(r'参考「?([^」|]{1,4})',t)
    # 正文 = 部之后 → 说文解字注 之前
    body=t
    i=body.find('】'); body=body[i+1:] if i>0 else body
    for stop in ['说文解字注','反馈','音韵方言']:
        j=body.find(stop)
        if j>0: body=body[:j]
    return dict(juan=juan.group(0) if juan else "", bu=bu.group(1) if bu else "",
                head=head.group(1) if head else "", body=body[:400], full=t[:1500])
rows=json.load(open('work/p25/swjz_275.json'))
def ok(r):
    return bool(r['bu'] and len(re.sub(r'[^\u4e00-\u9fa5]','',r['swjz']))>=4)
bad=[r for r in rows if not ok(r)]
print("fixing",len(bad),[r['char'] for r in bad])
for r in bad:
    h=get(r['char']); p=parse(h) if h else None
    if not p: print("FAIL",r['char']); continue
    r.update(juan=p['juan'].replace('卷','').replace('）',''), bu=p['bu'], head=p['head'] or r['head'],
             swjz=p['body'], flag=("新附" if "新附" in p['body'] else ("说文段注本" if "说文解字注" in p['full'] and "说文解字·" not in p['full'] else "说文")), swjz_raw=p['full'])
    r['juan']=p['juan'].replace('卷','').replace('）','') if p['juan'] else ''
    print(r['char'],'|',r['juan'],r['bu'],'|',r['swjz'][:60])
    time.sleep(0.6)
json.dump(rows,open('work/p25/swjz_275.json','w'),ensure_ascii=False,indent=1)
print("OK now",sum(1 for r in rows if ok(r)))
