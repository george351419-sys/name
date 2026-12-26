# -*- coding: utf-8 -*-
import csv, json, collections
QY='/tmp/qy/韻書/廣韻.csv'; PY='/tmp/py/kMandarin_8105.txt'; ST='/tmp/oc/data/dictionary/STCharacters.txt'

qy=collections.defaultdict(list)
with open(QY,encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        z=(r['字頭'] or '').strip(); dw=(r['音韻地位'] or '').strip(); fq=(r['反切'] or '').strip()
        if not dw: continue
        for chx in z.replace('〈',' ').replace('〉',' ').split():
            if len(chx)==1: qy[chx].append((dw[0],fq))
st={}
for line in open(ST,encoding='utf-8'):
    if line.startswith('#') or not line.strip(): continue
    k,v=line.rstrip('\n').split('\t'); st[k]=v.split()
VAR={}
for line in open('/tmp/unihan/Unihan_Variants.txt',encoding='utf-8'):
    if line.startswith('#') or not line.strip(): continue
    cp,key,val=line.rstrip('\n').split('\t')
    if key in ('kSemanticVariant','kZVariant','kTraditionalVariant'):
        ch=chr(int(cp[2:],16))
        setattr_=VAR.setdefault(ch,[])
        for tok in val.split():
            tok=tok.split('<')[0]
            if tok.startswith('U+'): setattr_.append(chr(int(tok[2:],16)))
py={}
for line in open(PY,encoding='utf-8'):
    if line.startswith('#') or ':' not in line: continue
    cp,rest=line.split(':',1); ch=chr(int(cp.strip()[2:],16))
    p=rest.split('#')[0].strip()
    if p: py[ch]=p.split()[0]

G={'木':set('見溪羣群疑'),'土':set('影曉晓匣云以喻'),
   '金':set('精清從从心邪莊初崇生俟章昌船書书禅禪常日'),'火':set('端透定泥知徹彻澄娘孃來来'),
   '水':set('幫滂並并明非敷奉微')}
M={p:v for v,s in G.items() for p in s}
JIAO={'木':'角·牙','土':'宫·喉','金':'商·齿','火':'徵·舌','水':'羽·唇'}
DEF={'b':'水','p':'水','m':'水','f':'土','d':'火','t':'火','n':'土','l':'火','g':'木','k':'木','h':'土',
     'j':'木','q':'木','x':'木','zh':'金','ch':'金','sh':'金','r':'金','z':'金','c':'金','s':'金','y':'土','w':'土','':'土'}
def ini(p):
    p=p.strip().lower().replace('ü','v')
    for k in ('zh','ch','sh'):
        if p.startswith(k): return k
    return p[0] if p and p[0].isalpha() else ''

# 36+4 字：按 PRD V2.9.3 五组口径硬编码（五行, 证据, 置信度, source_book, 中古声母, 反切, 备注）
Z={
 # 异体 10（本字/繁体有广韵字头，靠映射补上）
 '间':('木','qieyun','high','广韵','見','古閑切','异体映射：間'),
 '剑':('木','qieyun','high','广韵','見','居欠切','异体映射：劍'),
 '棋':('木','qieyun','high','广韵','羣','渠之切','异体映射'),
 '裙':('木','qieyun','high','广韵','羣','渠云切','异体映射'),
 '胸':('土','qieyun','high','广韵','曉','許容切','异体映射'),
 '享':('土','qieyun','high','广韵','曉','許兩切','异体映射'),
 '嗅':('土','qieyun','high','广韵','曉','許救切','异体映射'),
 '夐':('土','qieyun','high','广韵','曉','休正切','异体映射'),
 '漩':('金','qieyun','high','广韵','邪','似宣切','异体映射'),
 '觑':('金','qieyun','high','广韵','清','七慮切','异体映射：覷'),
 # 字书实证 5
 '踅':('金','qieyun','high','广韵','邪','寺絕切','广韵字头实证'),
 '瞧':('金','qieyun','high','广韵','從','昨焦切','广韵字头实证'),
 '浠':('土','qieyun','high','集韵','曉','香依切','集韵字头实证'),
 '呛':('金','qieyun','high','集韵','清/崇','千羊切／锄庚切','嗆：两读同在金桶'),
 '揪':('金','qieyun','high','说文／集韵','精/從','即由切／字秋切','异体揫补字头'),
 # 后起 10
 '醛':('金','post_qieyun','mid','广韵（声符）','從','疾缘切（全）','传统形声，音全对应'),
 '芯':('金','post_qieyun','mid','广韵（声符）','心','息林切（心）','传统形声'),
 '礁':('金','post_qieyun','mid','广韵（声符）','精','即消切（焦）','传统形声'),
 '馐':('金','post_qieyun','mid','广韵（声符）','心','息流切（羞）','传统形声'),
 '螅':('金','post_qieyun','mid','广韵（声符）','心','相即切（息）','声符不跨桶、本字无反切'),
 '锌':('金','post_qieyun','low','广韵（声符）','心','息鄰切（辛）','按英语 zinc 音译造字'),
 '氢':('木','post_qieyun','low','广韵（声符）','見','古靈切（巠）','轻气意译；声符与 qīng 不同音'),
 '溴':('土','post_qieyun','low','广韵（声符）','曉','許救切（臭）','反切借自声符，与嗅同音不同源'),
 '撬':('金','post_qieyun','low','广韵（声符）','清','此芮切（毳）','须借集韵「与橇同」才连上'),
 '腺':('金','post_qieyun','low','广韵（声符）','從','疾缘切（泉）','和制汉字，链跨日语汉音'),
 # 第三源 7
 '雄':(None,'third_source','—','','云','','音韵路弃权'),'熊':(None,'third_source','—','','云','','音韵路弃权'),
 '铅':(None,'third_source','—','','以','','音韵路弃权'),'捐':(None,'third_source','—','','以','','音韵路弃权'),
 '娟':(None,'third_source','—','','影','','音韵路弃权'),'捡':(None,'third_source','—','','來','','音韵路弃权'),
 '饷':(None,'third_source','—','','書','','音韵路弃权：書母，与「金桶含正齿」冲突，待裁'),
 # 多源 4
 '献':('木','multi_source','mid','广韵','曉/疑','','主读定 primary'),
 '碱':('木','multi_source','mid','广韵','見/疑','','主读定 primary'),
 '嵌':('木','multi_source','mid','广韵','溪/清','','主读定 primary'),
 '纤':('金','multi_source','mid','广韵','心/清','','主读定 primary'),
}

rows=[]; stat=collections.Counter()
for ch,p in py.items():
    p=p.replace('ü','v'); i3=ini(p)
    hits=[]; src=None
    for cand in [ch]+st.get(ch,[])+VAR.get(ch,[]):
        if cand in qy: hits+=qy[cand]; src=cand; break
    sms=sorted({h[0] for h in hits}); fqs=sorted({h[1] for h in hits if h[1]})
    if ch in Z:
        k,ev,cf,bk,smp,fqp,note=Z[ch]
        if not sms and smp: sms=smp.split('/')
        if not fqs and fqp: fqs=fqp.split('／')
        rows.append([ch,p,i3,'/'.join(sms) or (smp or ''),'/'.join(fqs) or (fqp or ''),
                     bk or ('广韵'+('（'+src+'）' if src and src!=ch else '')),JIAO.get(k,'—') if k else '—',
                     k or '弃权',ev,cf,bk.split('（')[0] if bk else '',note])
        stat['PRD硬编码']+=1; continue
    if not hits:
        rows.append([ch,p,i3,'','','','—','待核','待核','—','','韵书未收'])
        stat['未收']+=1; continue
    ks=[]
    for s0 in sms:
        v=M.get(s0)
        if v and v not in ks: ks.append(v)
    if not ks:
        rows.append([ch,p,i3,'/'.join(sms),'/'.join(fqs),'广韵'+('（'+src+'）' if src!=ch else ''),'—','','待核','—','','声母未入表'])
        stat['声母未入表']+=1; continue
    if len(ks)==1:
        rows.append([ch,p,i3,'/'.join(sms),'/'.join(fqs),'广韵'+('（'+src+'）' if src!=ch else ''),
                     JIAO[ks[0]],ks[0],'qieyun','high','广韵','多切同值' if len(fqs)>1 else ''])
        stat['单源']+=1
    else:
        d=DEF.get(i3); prim=d if d in ks else ks[0]
        rows.append([ch,p,i3,'/'.join(sms),'/'.join(fqs),'广韵'+('（'+src+'）' if src!=ch else ''),
                     JIAO[prim],prim,'multi_source','mid','广韵','多源：'+'+'.join(ks)+'；主取'+prim])
        stat['多源']+=1
print(dict(stat),'合计',len(rows))
json.dump(rows,open('yy_rows.json','w'),ensure_ascii=False)
print('五行',dict(collections.Counter(r[7] or '空' for r in rows)))
print('证据',dict(collections.Counter(r[8] for r in rows)))
