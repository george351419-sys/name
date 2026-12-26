import json
W=[]
W.append({"sheet_name":"01 θ计算","range":"B5:C14","cells":[
 [{"value":627},{"value":"剔除 6 个第三源弃权字（V3.1：饷归金）"}],
 [{"value":275},{"value":"角音·牙，五行木；疑母归入"}],
 [{"value":95},{"value":"宫音·喉，声母表 h→土（备选木）"}],
 [{"value":225},{"value":"商音·齿：精清從心邪＋莊初崇生俟章昌船書禅＋日（含饷、献、碱）"}],
 [{"value":32},{"value":"主读音定 primary，另一读进 secondary"}],
 [{"value":6},{"value":"云/以/影/來，音韵路 abstain"}],
 [{"value":"62.2%"},{"value":"单源木土火／(单源木土火＋单源金)，分母 595"}],
 [{"value":"54.3%"},{"value":"同口径，jieba 单字词频加权"}],
 [{"value":"64.1%"},{"value":"多源 32 字全算非金，分母 627"}],
 [{"value":"57.8%"},{"value":"同上，加权口径"}]]})
W.append({"sheet_name":"00 结论","range":"A6:F7","cells":[
 [{"value":"按字数（等权）"},{"value":"43.9%"},{"value":"15.2%"},{"value":"35.9%"},{"value":"5.1%"},{"value":"62.2% ／ 64.1%"}],
 [{"value":"按取名用字频次"},{"value":"39.5%"},{"value":"10.7%"},{"value":"42.2%"},{"value":"7.2%"},{"value":"54.3% ／ 57.8%"}]]})
W.append({"sheet_name":"00 结论","range":"A8","cells":[[{"value":"分母 627 字／加权 3,353,287；6 个第三源已剔除。严格只算单源木土火（分母 595），上界把 32 个中古兼两部位的字全算非金。单源字只落三值，火仅出现在多源里（5 字）。V3.1 变更：饷由弃权转金、献碱由木改正为金"}]]})
W.append({"sheet_name":"00 结论","range":"A13:E14","cells":[
 [{"value":"V3.1 严格（36 字归位，多源另计）"},{"value":0.6218},{"value":0.5434},{"value":"-2.1% ／ -2.9%"},{"value":"分母 595；差异来自把兼两部位的字移出分子，及饷/献/碱改判"}],
 [{"value":"V3.1 上界（多源全算非金）"},{"value":0.6411},{"value":0.5777},{"value":"-0.2% ／ +0.6%"},{"value":"分母 627，与 V1 可比"}]]})
W.append({"sheet_name":"00 结论","range":"B18:C19","cells":[
 [{"value":0.6411},{"value":0.5777}],
 [{"value":0.561},{"value":0.605}]]})
W.append({"sheet_name":"00 结论","range":"A20","cells":[[{"value":"按字覆盖（627 字全标）"}]]})
open('w_theta.json','w').write(json.dumps(W,ensure_ascii=False))
print('ok',len(W))
