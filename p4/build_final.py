import json,re,io,csv,collections
d=json.load(open('sheets/csv-get-04_字表底座3500-full-f7f798dff247a36fc2d6e3fdfc37e71c.json'))
rows=list(csv.reader(io.StringIO(d['csv'])))
base={i+1:(rows[3+i][0],rows[3+i][1]) for i in range(3500)}
rec={}
for p,(ch,py) in base.items(): rec[p]=dict(pos=p,ch=ch,py=py,yi='',val='无定向',gr='D',cite='',src='')
a1=json.load(open('work/labels_a500_v2.json')); a2=json.load(open('work/labels_a2_500.json'))
a3=json.load(open('work/labels_a3_1000.json')); a4=json.load(open('work/p4/a4_1000.json'))
r5=json.load(open('work/rul5.json')); A5={int(k):v for k,v in json.load(open('work/merge5.json'))['A'].items()}
MAIN5={int(k):v for k,v in r5['main'].items()}
def norm(v):
    return '无定向' if v in('弃权','','None',None) else v
for i,r in enumerate(a1):
    rec[1+i].update(yi=r[2],val=norm(r[3]),gr=r[4],cite=r[6],src='批1')
for i,r in enumerate(a2):
    rec[501+i].update(yi=r[2],val=norm(r[3]),gr=r[4],cite=r[6],src='批2')
for i,r in enumerate(a3):
    rec[1001+i].update(yi=r[1],val=norm(r[3]),gr=r[2],cite=r[4],src='批3')
for r in a4:
    rec[r['pos']].update(yi=r['yi'],val=r['val'],gr=r['gr'],cite=r['cite'],src='批4')
for p in range(3001,3501):
    x=A5[p]; rec[p].update(yi=x['yi'],val=MAIN5[p],gr=x['gr'],cite=x['cite'],src='批5')
# —— 第4批 39 条裁决（含 P30 后续裁定覆盖）
RUL4={2011:'金',2035:'金',2072:'水',2123:'木',2138:'水',2170:'金',2181:'水',2191:'金',2194:'木',2217:'水',
2221:'木',2233:'金',2279:'金',2322:'水',2326:'金',2484:'木',2485:'火',2498:'金',2499:'金',2552:'金',
2567:'土',2579:'木',2614:'金',2692:'土',2743:'金',2747:'金',2748:'金',2752:'金',2766:'木',2800:'土',
2822:'水',2835:'土',2905:'土',2912:'金',2968:'金',2975:'金',
2113:'金',2715:'火',2987:'无定向'}   # 汞绛炭 按 V2.0 P30 定稿
for p,v in RUL4.items():
    rec[p]['val']=v; rec[p]['src']='批4+裁决'
# —— 第5批 P31 建议（待批）
for p,v,note in [(3434,'土','P28凡矿石（P31待批）'),(3348,'土','P28凡矿石（P31待批）'),(3147,'无定向','P6不兜底（P31待批）'),(3238,'无定向','P6不兜底（P31待批）')]:
    rec[p]['val']=v; rec[p]['cite']=rec[p]['cite']+'·'+note
# —— 浦 回溯（与汀渚同型）
rec[3065]['val']='土'; rec[3065]['cite']=rec[3065]['cite']+'·回溯：与汀/渚同型，岸陆本体属土'
# —— 言/声 窄口径（P18 只管号令/法度/刑名）
KEEP=('号令','法度','刑名','律','禁令','禁','罚','罪','狱','讼','判','审','察','督','戒','规','契','券','度量','职司','政令','诏','敕','警','辟','谏','刑')
TRIG=('言','言语','从言','言部','声','P3③','P18','号呼','呼喊','诵读','文辞')
flip=[];keep=[]
for p in range(1,3501):
    r=rec[p]
    if r['val']!='金': continue
    txt=r['cite']+' '+r['yi']
    if not any(k in txt for k in TRIG): continue
    if any(k in txt for k in KEEP): keep.append(p)
    else: flip.append(p)
print('言/声类金',len(flip)+len(keep),'保留',len(keep),'改无定向',len(flip))
print('保留例',[(rec[p]['ch'],rec[p]['yi'][:8]) for p in keep][:20])
print('改判例',[(rec[p]['ch'],rec[p]['yi'][:8],rec[p]['cite'][:16]) for p in flip][:60])
json.dump(flip,open('work/p4/flip5.json','w'))
json.dump({str(p):rec[p] for p in rec},open('work/final_raw.json','w'),ensure_ascii=False)

# ===== 人工裁定例外 =====
EXC_KEEP={2319:'金部金聲，金属本体属金',3199:'鏗为钟声，金器本体属金',2535:'辛为天干，味辛金刚属金（P7/P26原文直言金）',
3324:'讼＝争讼，属诉讼刑名',1910:'诰＝上告下，号令',2001:'谕＝上告下，号令'}
EXC_OTHER={201:('土','口为形躯（P8），不因「言」取金'),527:('土','嘴本义口／鸟喙，形躯（P8)'),
132:('木','较本义车耳，车为木体（P15）；比较义为引申'),256:('无定向','声为音，非号令；音律归属未立项（P20 红线不给备值）'),
998:('火','歌为咏歌，行礼作乐属火（P16）'),759:('火','唱为领唱，乐属火（P16）')}
cnt=collections.Counter()
for p in flip:
    if p in EXC_KEEP:
        rec[p]['cite']=rec[p]['cite']+'·窄口径保留：'+EXC_KEEP[p]; cnt['保金']+=1
    elif p in EXC_OTHER:
        v,why=EXC_OTHER[p]; rec[p]['val']=v; rec[p]['cite']=rec[p]['cite']+'·窄口径改判：'+why; cnt['改其他']+=1
    else:
        rec[p]['val']='无定向'; rec[p]['cite']=rec[p]['cite']+'·窄口径改无定向（P18 只管号令/法度/刑名）'; cnt['改无定向']+=1
print(cnt)
c=collections.Counter(r['val'] for r in rec.values()); print(c, '有值', sum(v for k,v in c.items() if k not in('无定向','缺据')))
for p,v in [(3065,'浦')]: pass
json.dump({str(p):rec[p] for p in rec},open('work/final_raw.json','w'),ensure_ascii=False)
