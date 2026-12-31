# -*- coding: utf-8 -*-
import io

p = 'web/index.html'
s = io.open(p, encoding='utf-8').read()
s = s.replace('171 条改动，点开看', '172 条改动，点开看')

anchor = '    <b>171. 计算内核改成随站点同源发出（pyhost/），冷缓存访客不再卡在「准备计算内核」。</b>'
i = s.index(anchor)
j = s.index('</span><br>', i) + len('</span><br>')

body = """<b>172. 首访从 100 秒压到 8 秒：找到的是「选错源」，不是「13MB 太大」；顺手抓出四处「页面写着 A、代码算着 B」。</b><span class="mini" style="color:#8b95a6"><b>① 上一轮判断错在哪</b>：P180 以为慢是因为 13MB 从 Pages 下来，于是把首选源换成 jsDelivr 镜像——结果 jsDelivr 对 gh 的 <code>.zip</code>／<code>.whl</code> 会<b>301 到 raw.githubusercontent.com</b>，而那条路在浏览器里 <code>python_stdlib.zip</code> 直接 <code>ERR_FAILED</code>、<code>tzdata.whl</code> 拖 54—135 秒。<b>② 分流器从来没生效过</b>：那版 <code>BASES</code> 里没放 <code>SELF_CDN</code>，<code>hit</code> 永远是 undefined、一路 <code>return orig</code>；加上 pyodide 会把 <b>Request 对象</b>传进 fetch、<code>input.url</code> 取到空串，「按 URL 前缀判断」这条路整体失效。现在改成<b>按文件名判断</b>，与 URL 形态无关。<b>③ 真凶其实是 wasm</b>：逐文件量（ResourceTiming）——stdlib 43ms、tzdata 29ms、py_src 22ms，而 <code>pyodide.asm.wasm</code> 从 jsDelivr 传了 <b>51.5 秒</b>。所以「哪个源快」不能写死，得当场量：站内／本站镜像／npmmirror／jsDelivr／bootcdn／fastly 六源并行取 wasm 头 512KB，2.5 秒定胜负，赢的做 indexURL、其余兜底；zip／whl 固定站内（只有它们会被 301）。<b>实测</b>：改前 100.1／104.6／115.6／136.8 秒，改后 <b>8.0 秒</b>（选中 npmmirror）、<b>8.4 秒</b>（选中站内），都是 49 行、与本地逐行一致。<b>④ 顺手修四处口径错漏</b>：卦象表还留着<b>小凶 0.35／凶 0.15</b>（P176 只改了 81 数理那张）→ 0.4／0.2；拆分层「害＝小凶」还写 <b>0.3</b> → 0.4；<b>X 层份数与能量层正好反着</b>（天格 1 份、财帛宫／配偶／事业宫 0.5 份）→ 按 24 点表统一成整份 1／半份 0.5；X 分说明里「核心点 2 份」是 P147 的残留 → 逐项列出。<b>⑤ 新增两条自检</b>：吉凶折分「只有一把尺子」、两层份数「逐点对比」——以后谁单独改一处立刻红。<b>真话边界</b>：测速只代表那一刻的网络，选到镜像也可能随后变慢；首次仍可能几十秒（13MB＋无缓存），缓存后才是 1 秒级；X 层份数动了，<b>X 分与推荐带会变</b>，这是口径统一不是调参，历史分享码里的数不跟着重算。</span><br>
"""
s = s[:j] + '\n' + body + s[j:]
io.open(p, 'w', encoding='utf-8').write(s)
print('inserted')
