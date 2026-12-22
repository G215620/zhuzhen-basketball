"""Offline review of the two renders sharing one playback timeline."""
import json
from pathlib import Path


def generate(out, report):
    payload = json.dumps(report, ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
    Path(out, "index.html").write_text(PAGE.replace("REPORT_JSON", payload), encoding="utf-8")


PAGE = r"""<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>逐帧 · 双机位复盘</title>
<style>
*{box-sizing:border-box}
:root{color-scheme:dark;--a:#ff8656;--b:#6cdcec;--muted:#a0aebe;--line:#29323b}
body{background:#101216;color:#eff4f8;margin:auto;padding:24px clamp(16px,4vw,56px);max-width:1400px;font:14px/1.55 "Segoe UI","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}
header,.row,nav{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
header{border-bottom:1px solid var(--line);padding-bottom:15px;margin-bottom:20px}
strong{font-size:19px;letter-spacing:2px;display:flex;align-items:center;gap:12px}
strong svg{color:var(--a);width:29px}
small,.sub,p{color:var(--muted);font-size:13px}
header small{font:12px monospace;letter-spacing:2px}
h1,h2,p{margin:0}h1{font-size:clamp(19px,2.1vw,28px);font-weight:600}h2{font-size:15px}
nav{background:#171e27;padding:4px;border-radius:9px;gap:4px}
button{color:var(--muted);border:none;border-radius:6px;padding:7px 15px;font:inherit;cursor:pointer;background:none}
button[aria-pressed=true]{background:#ff7949;color:#10161a;font-weight:600}
button:hover{filter:brightness(1.25)}
main{display:grid;grid-template-columns:minmax(0,2.6fr) minmax(300px,1fr);gap:18px;margin-top:16px}
video{width:100%;max-height:58vh;display:block;aspect-ratio:16/9;border-radius:12px;background:#020405;object-fit:contain}
aside,section{border:1px solid var(--line);border-radius:12px;background:#1a1d24;padding:19px}
aside{display:flex;flex-direction:column;justify-content:space-between;gap:14px}
#active{border:1px solid currentColor;border-radius:5px;padding:2px 8px;font-weight:bold}
table{width:100%;text-align:right;border-collapse:collapse;line-height:2.3}
th:first-child,td:first-child{text-align:left;color:var(--muted);font-weight:400}
th,td{width:32%;padding:0}th:first-child,td:first-child{width:36%}
th,td:first-child{font-size:13px}
td:not(:first-child){font-family:Consolas,monospace}
.A,th:nth-child(2),tr:nth-child(1) td:nth-child(2){color:var(--a)}
.B,th:nth-child(3),tr:nth-child(1) td:nth-child(3){color:var(--b)}
tbody tr:first-child td:not(:first-child){font-weight:bold;font-size:22px;line-height:1.8}
tbody tr{border-top:1px solid var(--line)}
.summary{display:flex;justify-content:space-between;padding-top:12px;border-top:1px solid var(--line)}
.summary div:last-child{text-align:right}.summary b{display:block;font-size:18px;white-space:nowrap}
section{margin-top:16px}
#scrub{margin:16px 0 0;position:relative;cursor:crosshair;touch-action:none}
#rail{position:relative;height:27px;border-radius:5px;overflow:hidden}
#rail span{position:absolute;text-align:center;font:bold 13px/27px monospace;color:#0c1420;background:currentColor;border-right:1px solid #121820;overflow:hidden}
#rail .A{background:var(--a)}#rail .B{background:var(--b)}
#plot{height:85px;width:100%;display:block;background:repeating-linear-gradient(0deg,#263039 0 1px,transparent 1px 40px)}
#needle{position:absolute;top:-4px;bottom:0;width:2px;background:white;box-shadow:0 0 6px #0009;pointer-events:none}
#needle:before{content:'';position:absolute;left:-4px;border:5px solid transparent;border-top:7px solid white}
#ticks{display:flex;justify-content:space-between;color:var(--muted);font:12px monospace;margin-top:6px}
#shots{display:flex;gap:8px;overflow:auto;margin-top:14px;padding:3px}
#shots button{background:#1b2530;white-space:nowrap;border:1px solid var(--line)}
#shots button[aria-current=true]{border-color:currentColor;background:#25333e}
footer{margin:17px 0;color:var(--muted);font-size:13px;line-height:1.85;overflow-wrap:anywhere}
footer b{color:#eef3f8}#error{color:#ffba84}
@media(max-width:870px){main{grid-template-columns:1fr}aside{gap:8px}section,aside{padding:13px}header small{font-size:10px}video{max-height:none}}
</style>
<header><strong><svg viewBox="0 0 64 64" fill="none" aria-hidden="true"><rect width="64" height="64" rx="17" fill="#ff6737"/><g stroke="#181712" stroke-width="3.6" stroke-linecap="round"><path d="M9 22V11h11m24 0h11v11m0 20v11H44M20 53H9V42"/><circle cx="32" cy="32" r="17.6"/><path d="M16 39l32-14M25 16l14 32M15 28q15-4 14-13m20 21q-15 4-14 13"/></g></svg>逐帧 VisionCourt</strong><small>双机位复盘 &nbsp; / &nbsp; COURT REVIEW</small></header>
<div class="row"><h1 id="title"></h1><nav aria-label="回放视图"><button data-mode="director" aria-pressed="true">自动成片</button><button data-mode="review" aria-pressed="false">双机位对照</button></nav></div>
<main>
<div><video id="video" controls playsinline preload="auto" src="director.mp4"></video><p id="error" role="alert"></p></div>
<aside>
<div class="row"><h2>当前采样</h2><span id="active">—</span></div>
<table><thead><tr><th>画面指标</th><th>机位 A</th><th>机位 B</th></tr></thead><tbody>
<tr><td>选镜评分</td><td>—</td><td>—</td></tr>
<tr><td>晃动值</td><td>—</td><td>—</td></tr>
<tr><td>人物检测数</td><td>—</td><td>—</td></tr>
<tr><td>球类检测</td><td>—</td><td>—</td></tr>
<tr><td>球迹加分</td><td>—</td><td>—</td></tr>
</tbody></table>
<div class="summary"><div><small>切镜次数</small><b id="count"></b></div><div><small>B 时间减 A 时间</small><b id="offset"></b></div></div>
<p id="reason"></p>
</aside></main>
<section>
<div class="row"><h2>剪辑时间轴 &nbsp; <small id="clock"></small></h2><div class="sub"><span class="A">━ 机位 A</span>　<span class="B">━ 机位 B</span>　评分 0–100</div></div>
<div id="scrub" role="slider" tabindex="0" aria-label="拖动或使用左右键定位回放" aria-valuemin="0">
<div id="rail"></div>
<svg id="plot" viewBox="0 0 1000 104" preserveAspectRatio="none"></svg>
<div id="needle"></div></div><div id="ticks"></div>
<div id="shots" aria-label="按镜头跳转"></div>
</section>
<footer><b>素材与测试条件　</b><span id="note"></span><br>色块表示实际选用的机位，点击时间轴可跳转。选镜评分仅用于比较画面，球类检测不能判定是否进球。人物检测数可能包含观众。</footer>
<script id="data" type="application/json">REPORT_JSON</script>
<script>
const $=id=>document.getElementById(id), R=JSON.parse($('data').textContent), v=$('video');
const D=R.duration, samples=R.samples, cuts=R.cuts, scrub=$('scrub');
const put=(id,x)=>$(id).textContent=x;
const stamp=t=>{const n=Math.round(t*100);return Math.floor(n/6000)+':'+((n%6000)/100).toFixed(2).padStart(5,'0')};
put('title',R.title);put('note',R.note);
put('count',cuts.filter((c,i)=>i>0&&cuts[i-1].pick!==c.pick).length+' 次');
put('offset',(R.sync.offset>0?'+':'')+R.sync.offset.toFixed(3)+' s');
put('reason',({'ok':'已通过音频相关性检查','manual':'使用手动指定的时间偏移','weak_or_ambiguous_match':'音频匹配较弱或存在多个候选','missing_audio_or_decode_failure':'缺少音轨或音频解码失败'})[R.sync.reason]||R.sync.reason);
scrub.setAttribute('aria-valuemax',D);
for(const c of cuts){
  let segment=document.createElement('span');
  segment.className=segment.textContent=c.pick;
  segment.style.left=100*c.start/D+'%';segment.style.width=100*(c.end-c.start)/D+'%';
  segment.title='机位 '+c.pick+'  '+stamp(c.start)+' – '+stamp(c.end);
  $('rail').append(segment);
  const jump=document.createElement('button');
  jump.className=c.pick;
  jump.textContent=c.pick+' · '+stamp(c.start);
  jump.title=segment.title;
  jump.onclick=()=>seek(c.start);
  $('shots').append(jump);
}
for(const key of ['a','b']){
  let line=document.createElementNS('http://www.w3.org/2000/svg','polyline');
  line.setAttribute('points',samples.map(s=>[s.t/D*1000,102-s[key]].join(',')).join(' '));
  line.setAttribute('fill','none');line.setAttribute('stroke','var(--'+key+')');
  line.setAttribute('stroke-width',2);line.setAttribute('vector-effect','non-scaling-stroke');
  $('plot').append(line);
}
for(let i=0;i<=4;i++){
  const label=document.createElement('span');label.textContent=(D*i/4).toFixed(1)+'s';$('ticks').append(label);
}
const rows=document.querySelectorAll('tbody tr');
function draw(t){
  $('needle').style.left=Math.min(100,100*t/D)+'%';
  scrub.setAttribute('aria-valuenow',t.toFixed(2));put('clock',stamp(t)+' / '+stamp(D));
  let lo=0,hi=samples.length;
  while(lo+1<hi){const mid=(lo+hi)>>1;if(samples[mid].t<=t)lo=mid;else hi=mid}
  const s=samples[lo];if(!s)return;
  const current=cuts.findIndex(c=>t>=c.start&&t<c.end);
  const active=current<0?cuts.length-1:current;
  const pick=cuts[active]?.pick||s.pick;
  for(const [i,button] of Array.from($('shots').children).entries()){
    button.setAttribute('aria-current',i===active);
  }
  put('active','选用 '+pick);$('active').className=pick;
  ['a','b'].forEach((key,j)=>{
    let values=[s[key].toFixed(1),s['shake_'+key]?.toFixed(2)??'—',s['people_'+key]??'—',s['ball_'+key]?'有':'—'];
    values.push(s['bonus_'+key]===undefined?'—':'+'+s['bonus_'+key]);
    values.forEach((val,i)=>rows[i].cells[j+1].textContent=val);
  });
}
let pending=null;
function seek(t){
  t=Math.max(0,Math.min(D,t));if(pending)pending.t=t;
  else if(v.readyState>0)v.currentTime=t;else pending={t,play:false};
  draw(t);
}
function scrubTo(e){const r=scrub.getBoundingClientRect();seek((e.clientX-r.left)/r.width*D)}
scrub.onpointerdown=e=>{scrub.setPointerCapture(e.pointerId);scrubTo(e)};
scrub.onpointermove=e=>{if(scrub.hasPointerCapture(e.pointerId))scrubTo(e)};
scrub.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();seek((pending?.t??v.currentTime)+(e.key==='ArrowLeft'?-.25:.25))}};
for(const btn of document.querySelectorAll('nav button')){
  btn.onclick=()=>{
    if(btn.getAttribute('aria-pressed')==='true')return;
    pending=pending||{t:v.currentTime,play:!v.paused};
    for(const b of document.querySelectorAll('nav button'))b.setAttribute('aria-pressed',b===btn);
    put('error','');v.src=btn.dataset.mode+'.mp4';v.load();
  };
}
v.onloadedmetadata=()=>{if(pending){const {t,play}=pending;pending=null;seek(t);if(play)v.play().catch(()=>{})}};
v.onerror=()=>put('error','视频加载失败，请检查同目录的 MP4 文件或换用支持 H.264 的浏览器。');
v.ontimeupdate=v.onseeked=()=>{if(!pending)draw(v.currentTime)};
draw(0);
</script></html>"""
