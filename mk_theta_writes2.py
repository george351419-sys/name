import json
W=[]
W.append({"sheet_name":"00 结论","range":"B23","cells":[[{"value":"单源可判 595 字只落三值：木 46.2%（見溪群疑）、土 16.0%（曉匣影云以）、金 37.8%（精组齿头＋正齿莊初崇生俟章昌船書禅＋日）；火（舌音）不出现在单源，只在 5 个多源字里。所以「拆」＝声母表 j/q/x 行降为默认值、字表逐字承载三值，不是把 j/q/x 劈成两套声母表。V1 把曉匣并进「牙→木」会让 95 个字被写成木，与声母表 h→喉·土 矛盾；V2 已分开。"}]]})
W.append({"sheet_name":"00 结论","range":"B24","cells":[[{"value":"多源 32 字（5.1%，中古兼两个部位：土+木 18、土+金 6、木+金 2、木+火 2、火+金 2、土+木+金 1、土+火 1）：主读音对应的中古来源定 primary，另一读进 wuxing_secondary，只展示不投票。第三源 6 字（雄熊铅捐娟捡）音韵路 abstain，字义 62.5%＋字形 37.5% 归一化，复用 8.2.1 既有作废规则；饷经 D-81.3 判定归金、已移出本类。"}]]})
W.append({"sheet_name":"00 结论","range":"A30:E33","cells":[
 [{"value":"字书实证（本字或异体有韵书／字书反切的）"},{"value":6},{"value":0},{"value":1},{"value":5}],
 [{"value":"第三源（中古非尖非团）"},{"value":6},{"value":0},{"value":0},{"value":0}],
 [{"value":"多源（中古兼两部位）"},{"value":4},{"value":1},{"value":0},{"value":3}],
 [{"value":"合计 36：木 6／土 6／金 18／弃权 6；覆盖率 627／633＝99.1%"},{"value":""},{"value":""},{"value":""},{"value":""}]]})
W.append({"sheet_name":"03 36字裁定","range":"A2","cells":[[{"value":"V3.1：异体 10＋后起 10＋字书实证 6（饷·广韵式亮切升入）＋第三源 6（饷结案移出）＋多源 4＝36；献／碱按 A25 由木改正为金"}]]})
W.append({"sheet_name":"03 36字裁定","range":"C35:I35","cells":[[
 {"value":"字书实证"},{"value":"書（广韵·式亮切）"},{"value":"qieyun"},{"value":"高"},{"value":"金"},{"value":563},{"value":"升 qieyun（广韵）·D-81.3 结案归金"}]]})
W.append({"sheet_name":"03 36字裁定","range":"G36:I37","cells":[
 [{"value":"金"},{"value":3934},{"value":"A25 按本字中古来源改正（原误按 jqx 默认行落木）"}],
 [{"value":"金"},{"value":975},{"value":"A25 按本字中古来源改正（原误按 jqx 默认行落木）"}]]})
W.append({"sheet_name":"03 36字裁定","range":"A40","cells":[[{"value":"小计：异体 10（木4 土4 金2）／后起 10（木1 土1 金8）／字书实证 6（土1 金5）／第三源 6（弃权）／多源 4（木1 金3）；合计 木6 土6 金18 弃权6。后起 10 字：mid 5（醛芯礁馐螅）／low 5（氢锌溴撬腺）；待核标记已清零"}]]})
open('w_theta2.json','w').write(json.dumps(W,ensure_ascii=False))
print('ok',len(W))
