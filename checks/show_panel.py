# SPDX-License-Identifier: GPL-2.0-or-later
"""Make a local, self-contained reflection chart from the measured direction fields."""

import json
import sys
from pathlib import Path

import numpy as np

optimized = "--optimized" in sys.argv
out = Path(__file__).resolve().parents[1] / ("out/surface-optimizer" if optimized else "out/panel-study")
maps = np.load(out / "reflections.npz")
data = json.loads((out / "results.json").read_text())
fields = {k: maps[k][:, :, :2].round(6).tolist() for k in maps}
page = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Huracán EVO · Bonnet surface study</title>
<style>
*{box-sizing:border-box} body{margin:0;background:#10171e;color:#ebf0f5;font:16px/1.48 system-ui}
main{max-width:1220px;margin:auto;padding:30px 34px 42px}h1{font-size:clamp(29px,3vw,42px);letter-spacing:-.04em;line-height:1.16;margin:4px 0 10px}
small,thead,.note{color:#a5b6c7}small{font-weight:650;letter-spacing:.125em;font-size:12px}
p{margin:6px 0 14px}header{border-top:3px solid #ec863b;padding-top:14px}
header p{max-width:900px;color:#c8d5e0}button,select{font:inherit;background:#202f3d;color:#edf2f8;padding:8px 13px;border:1px solid #546576;border-radius:6px}
button{cursor:pointer}button[aria-pressed=true]{background:#ffae65;border-color:#ffae65;color:#151b21}
nav,section,.control,.heads{display:flex;gap:12px;align-items:center;flex-wrap:wrap}nav{margin:20px 0 16px}
.control{margin-left:auto} input{accent-color:#ffae65;cursor:pointer}output{width:45px;font-variant-numeric:tabular-nums}
section{gap:22px;align-items:start}article{flex:1;min-width:280px}.heads{justify-content:space-between;margin:0 0 9px;gap:4px}
.heads>span{color:#b4c6d6;font-size:14px}select{max-width:100%}canvas{display:block;width:100%;aspect-ratio:91/64;background:#202c3b;border-radius:5px}
h2{font-size:21px;letter-spacing:-.025em;margin:0}.line{display:flex;align-items:center;justify-content:space-between;margin-top:22px;gap:10px;flex-wrap:wrap}
table{width:100%;border-collapse:collapse;margin:12px 0 14px;font-variant-numeric:tabular-nums}
td,th{text-align:right;border-bottom:1px solid #394753;padding:9px 12px}th:first-child,td:first-child{text-align:left}
th{font-size:14px;font-weight:550}td:first-child{color:#cad5dd}.note{font-size:14px;margin-top:10px}
#detail{font-size:17px;margin:10px 0}a{color:#8bd4ce}footer{margin-top:22px;border-top:1px solid #42505d;padding-top:16px}em{color:#ffbd82;font-style:normal}
@media(max-width:820px){main{padding:20px 16px}.control{margin-left:0}section{display:grid;grid-template-columns:100%}td,th{padding:9px 3px;font-size:13px}}
</style><main>
<header><small>BLENDERCLI &nbsp; / &nbsp; SURFACE MEASUREMENTS</small><h1>Huracán EVO bonnet</h1>
<p>Turn the virtual strip lights to see where the reflected lines bend. The plots cover the same part of the left half of the bonnet. The nose is to the right. The central crown runs along the bottom.</p></header>
<nav>__BUTTONS__
<label class="control">Strip angle<input id="angle" type="range" min="0" max="180" value="14"><output></output></label></nav>
<section>
<article><div class="heads"><select id="a" aria-label="Left surface"></select><span></span></div>
<canvas width="728" height="512" aria-label="Left reflection field"></canvas></article>
<article><div class="heads"><select id="b" aria-label="Right surface"></select><span></span></div>
<canvas width="728" height="512" aria-label="Right reflection field"></canvas></article>
</section>
<p class="note">Each view uses the same observer and parallel bands on a distant environment. Maps use an 80 mm fit at 5 mm spacing. A wavering line can reveal a ripple or a deliberate crease.</p>
<div class="line"><h2>How quickly the curvature changes</h2><label>Measurement window &nbsp;
<select id="win"><option value="60">60 mm</option><option value="80" selected>80 mm</option><option value="100">100 mm</option><option value="80_dense">80 mm · double density</option></select></label></div>
<table><thead><tr><th>Section</th><th id="first"></th><th id="second"></th><th>Change</th></tr></thead><tbody></tbody></table>
<p id="detail"></p>
<p class="note">Values are the arc-length weighted RMS of dκ/ds in m⁻². Smaller values indicate steadier curvature at this scale. The two regions have different design goals. Retain sharp features where the reference calls for them.</p>
<footer>__FOOTER__</footer>
</main>
<script>
const maps=__MAPS__, data=__DATA__, $=s=>document.querySelector(s)
const names=__NAMES__
const controls=[$('#a'),$('#b')], slider=$('#angle')
for (const s of controls)for(const [k,v] of Object.entries(names))s.add(new Option(v,k))
const presets=__PRESETS__
function plot(canvas,k){
 const m=maps[k], h=m.length-1,w=m[0].length-1
 const angle=slider.value*Math.PI/180,ca=Math.cos(angle),sa=Math.sin(angle)
 const v=m.map(row=>row.map(([x,y])=>ca*x+sa*y))
 const c=canvas.getContext('2d'),W=canvas.width,H=canvas.height,img=c.createImageData(W,H)
 for(let j=0;j<H;j++){
   const y=h*(1-(j+.5)/H),a=Math.floor(y),b=y-a
   for(let i=0;i<W;i++){
     const x=w*(i+.5)/W,l=Math.floor(x),r=x-l
     let z=((1-r)*v[a][l]+r*v[a][l+1])*(1-b)+b*((1-r)*v[a+1][l]+r*v[a+1][l+1])
     let t=Math.min(1,Math.max(0,(Math.cos(z*94.248)-.12)*4+.5))
     let n=(j*W+i)*4
     img.data[n]=28+216*t;img.data[n+1]=47+199*t;img.data[n+2]=63+179*t;img.data[n+3]=255
   }
 }
 c.putImageData(img,0,0)
}
function draw(){
 $('output').value=slider.value+'°'
 document.querySelectorAll('canvas').forEach((c,i)=>plot(c,controls[i].value))
}
function update(){
 const [a,b]=controls.map(x=>x.value),win=$('#win').value
 document.querySelectorAll('button').forEach((btn,i)=>btn.setAttribute('aria-pressed',presets[i].join()===[a,b].join()))
 controls.forEach(s=>s.nextElementSibling.textContent=['original','fleet'].includes(s.value)?'As modelled':'8 mm lift')
 $('#first').textContent=names[a];$('#second').textContent=names[b]
 let rows=''
 for(const [key,section] of [['crown','Crown'],['ridge','Ridge']])for(const axis of ['u','v']){
   const [p,q]=[a,b].map(k=>data[k][key][win][axis].variation_rms)
   let d=100*(q/p-1)
   rows+='<tr><td>'+section+(axis==='u'?' · lengthwise':' · across')+'</td><td>'+p.toFixed(2)+'</td><td>'+q.toFixed(2)+'</td><td>'+(d>0?'+':'')+d.toFixed(1)+'%</td></tr>'
 }
 $('tbody').innerHTML=rows
 $('#detail').textContent=a==='original'&&b==='fleet'?'The fleet ridge turns more gradually across the panel. The broad crown shows more variation in that same direction.':a===b?'Both plots use the same surface.':'The percentages compare the right surface with the left. Switch windows to check which effects persist at another scale.'
 draw()
}
function preset(i){controls.forEach((s,j)=>s.value=presets[i][j]);update()}
document.querySelectorAll('button').forEach((btn,i)=>btn.onclick=()=>preset(i))
document.querySelectorAll('select').forEach(s=>s.onchange=update)
slider.oninput=draw
preset(0)
</script></html>"""
if optimized:
    report = json.loads((out / "validation.json").read_text(encoding="utf8"))
    scores = report["held_out_crown_reflection_rms"]
    names = {
        "fleet": "Unedited",
        "edit320": "Landmark fit",
        "optimized": "Optimised",
        "protected": "Creases locked",
    }
    presets = [["edit320", "protected"], ["optimized", "protected"], ["fleet", "protected"]]
    buttons = ["Compare edits", "Lock the creases", "See the lift"]
    footer = f"""<h2>Independent reflection check</h2>
    <p>With a third observer and a fixed stripe direction, the RMS of the reflected stripe coordinate’s
    second derivatives on the crown changed from <em>{scores["edit320"]:.2f}</em> for the landmark fit
    to <em>{scores["protected"]:.2f} m⁻²</em> with the crease locks. The same metric on the unedited
    bonnet is {scores["fleet"]:.2f} m⁻². Turning the dial above changes the plot only.</p>
    <p>All edits lift the same vertex 8 mm within 320 mm. The saved car retains all {report["rim"]} rim
    and {report["creases"]} crease vertices. The independent trim and network tests use separate fixtures.</p>
    <a href="Huracan-optimized.blend">Editable car</a> &nbsp; · &nbsp; <a href="validation.json">Validation</a>
    &nbsp; · &nbsp; <a href="results.json">Raw measurements</a>
    <p><a href="bonnet.png"><img style="width:100%;margin-top:14px" src="bonnet.png"
    alt="Cycles render of the orange car with the protected bonnet edit"></a></p>"""
else:
    names = {
        "original": "Original",
        "fleet": "Fleet",
        "edit230": "Fit · 230 mm",
        "edit320": "Fit · 320 mm",
        "disk230": "Disk · 230 mm",
        "disk320": "Disk · 320 mm",
    }
    presets = [["original", "fleet"], ["edit230", "edit320"], ["edit320", "disk320"]]
    buttons = ["Original vs fleet", "Change the radius", "Compare methods"]
    footer = """<p>The 8 mm lifts are controlled experiments on the fleet mesh. Both radii leave the 478 boundary vertices fixed.
    The disk trial approximates a flat clamped plate with a single handle. CityDriveTest uses the unmodified fleet bonnet.</p>
    <a href="results.json">Raw results</a> &nbsp; · &nbsp; <a href="../cars/huracan/bonnet-open.png">Open bonnet render</a>
    &nbsp; · &nbsp; <a href="../cars/huracan/huracan.blend">Editable model</a>"""

for key, value in (("NAMES", names), ("PRESETS", presets), ("MAPS", fields), ("DATA", data)):
    page = page.replace(f"__{key}__", json.dumps(value, separators=(",", ":")))
page = page.replace("__FOOTER__", footer).replace(
    "__BUTTONS__", "".join(f"<button>{s}</button>" for s in buttons)
)
(out / "index.html").write_text(page, encoding="utf8")
