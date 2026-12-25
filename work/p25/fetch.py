import re,sys,json,time,urllib.parse,subprocess
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
def get(ch):
    u="https://www.zdic.net/hans/"+urllib.parse.quote(ch)
    for i in range(3):
        p=subprocess.run(["curl","-sL","-m","30","-A",UA,u],capture_output=True,text=True)
        if p.returncode==0 and len(p.stdout)>5000: return p.stdout
        time.sleep(2)
    return ""
def swjz(h):
    m=re.search(r'id="swjz"[^>]*>(.{0,4000})',h,re.S)
    if not m: return None
    s=re.sub(r'<script.*?</script>','',m.group(1),flags=re.S)
    t=re.sub(r'<[^>]+>','|',s); t=re.sub(r'\|+','|',t)
    t=t.replace('&nbsp;',' ').replace('&amp;','&')
    return t[:900]
def kxzd(h):
    m=re.search(r'id="kxzd"[^>]*>(.{0,3000})',h,re.S)
    if not m: return ""
    s=re.sub(r'<script.*?</script>','',m.group(1),flags=re.S)
    t=re.sub(r'<[^>]+>','|',s); t=re.sub(r'\|+','|',t)
    return t[:600]
for ch in sys.argv[1:]:
    h=get(ch); s=swjz(h)
    print("=====",ch,len(h)); print(s if s else "NO swjz"); 
    if s and "未收录" in s: print("  >>KX:",kxzd(h)[:200])
