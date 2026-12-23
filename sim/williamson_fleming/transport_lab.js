// The field replay and both transport views share the same offline document.
(() => {
 const archive=/*RECORDINGS*/;
 const labels={matched56:"Matched · 56³",plain56:"Plain · 56³",matched72:"Matched · 72³",matched88:"Matched · 88³",expanded72:"Wide · 72³"};
 const base=archive.transport_matched56, options=Object.keys(labels).filter(k=>archive["transport_"+k]);
 const orbit=$("orbit"), range=$("expRange"), dataCache=new Map();
 const colors=["--sea","--amber","--blue","--lilac"];
 let page="loop", run, sample=160, paths, trajectoryId=0, animation=0, lastTick=0;
 let az=-0.46, el=0.75, pointer=null;
 let dipoles=false,plane;
 const summaries=[], chartIds=["retention","crossing","circulation","partition"];
 const count=() => run.rows.length-1;
 const rate=() => page==="long"?2:8;
 const longKey=() => $("caseChoice").value;
 const filename=() => page==="long"?"transport_"+longKey():"tracers_"+$("startChoice").value+$("traceWindow").value;
 const timeAt=i=>run.rows[i][0];
 const at=t=>Math.max(0,Math.min(count(),Math.round((t-timeAt(0))*rate())));
 const fmt=(x,n=2)=>x==null?"—":x.toFixed(n);
 const errorPoints=x=>Math.abs(x)*100<.001?"<0.001":Math.abs(x*100).toFixed(3);
 function pause(){
  cancelAnimationFrame(animation);animation=0;
  $("expPlay").textContent="▶ Play";
 }
 function tick(now){
  const dt=1000/(Number($("expSpeed").value)*(page==="long"?32:2)*rate());
  const steps=Math.floor((now-lastTick)/dt);
  if(steps>0){
   lastTick+=steps*dt;
   sample=Math.min(count(),sample+steps);render();
  }
  if(sample===count())pause();else animation=requestAnimationFrame(tick)
 }
 $("expPlay").onclick=()=>{
  if(animation){pause();return}
  if(sample===count()){sample=0;render()}
  $("expPlay").textContent="Ⅱ Pause";
  lastTick=performance.now();animation=requestAnimationFrame(tick)
 };
 document.addEventListener("visibilitychange",()=>{if(document.hidden)pause()});
 function seek(i){pause();sample=i;render()}
 range.oninput=()=>seek(Number(range.value));
 function buttons(id,fn){[...$(id).children].forEach((b,i)=>b.onclick=()=>fn(i))}
 const views=Array.from($("pages").children,b=>b.dataset.view);
 buttons("pages",i=>switchPage(views[i]));
 buttons("replayView",i=>{
  dipoles=!!i;segment("replayView",i);
  $("traceLength").hidden=dipoles;
  $("orbitAngles").lastElementChild.hidden=dipoles;
  orbit.setAttribute("aria-label",(dipoles?"Recorded dipoles on an eight by eight plane.":"Three-dimensional energy tracer paths.")+" Drag or use arrow keys to rotate.");
  az=dipoles?0:-.46;el=dipoles?Math.PI/2:.75;
  segment("orbitAngles",i);drawPaths()
 });
 $("startChoice").onchange=loadRun;
 $("caseChoice").onchange=loadRun;
 $("traceWindow").onchange=loadRun;
 $("smoothing").onchange=()=>{prepare();render()};
 $("fluxMethod").onchange=()=>{prepare();render()};
 for(const k of options)$("caseChoice").add(new Option(labels[k],k));
 function switchPage(view,runKey){
  stop();pause();doubleLoop.pause();creationLab.pause();pivotLab.pause();ballLab.pause();page=view;segment("pages",views.indexOf(view));
  $("ballLab").hidden=view!=="ball";
  $("loopLab").hidden=view!=="loop";
  $("creationLab").hidden=view!=="creation";
  $("pivotLab").hidden=view!=="pivot";
  $("fieldLab").hidden=view!=="field";
  $("experiment").hidden=view!=="tracers"&&view!=="long";
  $("neighbours").hidden=view!=="neighbours";
  if(view==="ball"){ballLab.draw(runKey);return}
  if(view==="loop"){doubleLoop.draw();return}
  if(view==="creation"){creationLab.draw();return}
  if(view==="pivot"){pivotLab.draw(runKey);return}
  if(view==="neighbours"){drawNeighbours(runKey);return}
  if(view==="field"){read();return}
  const long=view==="long";
  $("markerStage").hidden=$("startChoice").hidden=$("replayOptions").hidden=long;
  $("stability").hidden=$("caseChoice").hidden=!long;
  $("expTitle").textContent=long?"Does the vortex persist?":"Energy in motion";
  $("smoothing").value=long?"32":"4";
  sample=long?1280:160;
  loadRun()
 }
 async function loadRun(){
  pause();const id=filename(), ticket=++trajectoryId;
  run=archive[id];paths=null;plane=null;
  $("fluxMethod").hidden=!run.audit;
  $("expPhase").textContent="Williamson–Fleming · Phase "+(run.bond?"2f":"2e");
  $("auditNote").textContent=run.audit?"Over this window, two estimates of net angular transport give "+
    (run.audit.transport*1000).toFixed(3)+" from centred fields and "+(run.audit.face_transport*1000).toFixed(3)+
    " from face currents, in thousandths of a turn per T₀ weighted by retained energy. The integrated face flux differs from the measured core loss by "+
    errorPoints(run.audit.residual)+" percentage points.":"";
  const long=page==="long";
  $("expSubject").textContent="Width 0.12 · Core 0.45 · Ramp 0.93 · "+(long?run.config.box+" λ₀ box":"56³ grid · 3.36 λ₀ box");
  range.max=count();sample=Math.min(sample,count());
  $("jump").replaceChildren();
  for(const offset of (long?[0,80,160,320,640]:[0,4,20,40,80])){
   const t=(run.start||0)+offset, b=document.createElement("button");
   b.textContent=t+" T₀";b.onclick=()=>seek(at(t));$("jump").append(b)
  }
  $("expExplain").textContent=long?"Select a row to see the same diagnostics for that run. Averages affect the two directional plots.":"Select a time on any chart. Switch between energy paths and a slice of dipoles at the same time. Marker counts record survival.";
  $("expPlay").disabled=!long;
  $("tracerDetails").hidden=long;
  if(long)buildTable();
  else {
   const body=$("windRows");body.replaceChildren();
   for(const [t,[check]] of Object.entries(run.checks)){
    const tr=body.insertRow();
    for(const v of [t,check.alive,check.resolved,fmt(check.median_abs_turns,3),fmt(check.max_abs_turns,3)])tr.insertCell().textContent=v
   }
  }
  prepare();render();
  if(long)return;
  if(!dataCache.has(id)){
   const unpack=async value=>{
    const bytes=Uint8Array.from(atob(value),s=>s.charCodeAt(0));
    const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    return new Response(stream).arrayBuffer()
   };
   const [markers,sites]=await Promise.all([unpack(run.paths),unpack(run.plane.blob)]);
   if(ticket!==trajectoryId)return;
   if(markers.byteLength!==run.n*run.rows.length*3||sites.byteLength!==run.plane.side**2*run.rows.length*4)
    throw Error("Unexpected replay dimensions");
   dataCache.set(id,[new Uint8Array(markers),new Int8Array(sites)])
  }
  if(ticket===trajectoryId&&page==="tracers"){[paths,plane]=dataCache.get(id);$("expPlay").disabled=false;render()}
 }
 function buildTable(){
  const body=$("expGrid").tBodies[0];body.replaceChildren();
  for(const key of options){
   const tr=body.insertRow(), b=document.createElement("button");b.textContent=labels[key];
   if(key===longKey())tr.className="selected";
   b.onclick=()=>{$("caseChoice").value=key;loadRun()};
   tr.insertCell().append(b);
   for(const t of [80,160,320,640])tr.insertCell().textContent=pct(archive["transport_"+key].rows[t*2][1])
  }
 }
 function smooth(values,window){
  if(!window)return values;
  let sum=0;
  return values.map((v,i)=>{
   sum+=v;if(i>window)sum-=values[i-window-1];
   return sum/Math.min(window+1,i+1)
  })
 }
 function prepare(){
  const rows=run.rows,w=Number($("smoothing").value)*rate();
  const series=(label,c,values)=>({label,c,values});
  const filtered=k=>smooth(rows.map(r=>r[k]),w);
  const faces=run.audit&&$("fluxMethod").value==="faces"?run.audit.face_rates:null;
  const out=faces?smooth(faces.map(r=>r[0]),w):filtered(5);
  const inward=faces?smooth(faces.map(r=>r[1]),w):filtered(6),left=filtered(7),right=filtered(8);
  summaries.length=0;
  function plot(id,curves,max,unit,digits){
   const key=$(id+"Key");key.replaceChildren();
   for(const s of curves){
    const el=document.createElement("span");el.className="key";el.style.color="var("+colors[s.c]+")";
    s.reading=document.createElement("span");el.append(s.reading);key.append(el)
   }
   const peak=Math.max(...curves.flatMap(s=>s.values));
   summaries.push({id,curves,max:max||Math.ceil(peak*1.05*10**digits)/10**digits||1,unit,digits})
  }
  if(page==="long"){
   const comparator=longKey()==="matched56"?"plain56":"matched56";
   plot("retention",[series(labels[longKey()],0,rows.map(r=>r[1]*100)),
    series(labels[comparator],3,archive["transport_"+comparator].rows.map(r=>r[1]*100))],100,"%",2)
  }
  plot("crossing",[series("Out",1,out.map(x=>x*100)),series("In",2,inward.map(x=>x*100))],0,"%",3);
  let units="% of release energy per T₀"+(summaries.at(-1).max>1?" · square-root scale":"");
  if(run.audit){
   const net=rows.map((r,i)=>faces?faces[i][0]-faces[i][1]:r[5]-r[6]);
   let integral=0;
   for(let i=1;i<net.length;i++)integral+=(net[i]+net[i-1])*.5*(rows[i][0]-rows[i-1][0]);
   units+=" · full-window error "+errorPoints(integral-run.audit.loss)+" pts"
  }
  $("crossingUnits").textContent=units;
  plot("circulation",[series("CCW",0,left),series("CW",1,right)],0,"",4);
  plot("partition",[series("Dipoles",3,rows.map(r=>100*(r[1]-r[3]))),series("EM",2,rows.map(r=>100*r[3]))],100,"%",2);
 }
 function plotCurves(spec){
  const {id,curves,max,unit,digits}=spec;
  const [g,w,h]=canvas($(id)),l=48,r=w-20,b=h-24,top=11;
  const root=id==="crossing"&&max>1;
  const X=i=>l+(r-l)*i/count(),Y=v=>b-(b-top)*(root?Math.sqrt(Math.max(0,v/max)):v/max);
  g.font="10px "+getComputedStyle($("expTime")).fontFamily;
  g.textAlign="right";g.fillStyle=ink("--sub");g.strokeStyle=ink("--line");
  for(const k of (root?[0,.0625,.25,1]:[0,.5,1])){
   const y=Y(max*k);line(g,l,y,r,y);
   g.fillText(+(max*k).toPrecision(3)+unit,l-6,y+3)
  }
  g.textAlign="center";
  for(const t of [0,.25,.5,.75,1]){
   const i=Math.round(t*count());g.fillText(Math.round(timeAt(i))+(t===1?" T₀":""),X(i),b+17)
  }
  const x=X(sample);g.strokeStyle=ink("--sub");line(g,x,top,x,b);
  for(const s of curves){
   const value=s.values[sample],color=ink(colors[s.c]);
   s.reading.textContent=s.label+" "+fmt(value,digits)+unit;
   g.strokeStyle=color;g.lineWidth=1.8;g.fillStyle=color;
   if(id==="retention"&&s===curves[1])g.setLineDash([4,4]);
   g.beginPath();s.values.forEach((v,i)=>g.lineTo(X(i),Y(v)));g.stroke();g.setLineDash([]);
   circle(g,x,Y(value),3.5,true)
  }
 }
 for(const id of chartIds){
  const el=$(id);
  function select(e){const rect=el.getBoundingClientRect();seek(Math.max(0,Math.min(count(),Math.round((e.clientX-rect.left-48)/(rect.width-68)*count()))))}
  el.onpointerdown=e=>{el.setPointerCapture(e.pointerId);select(e)};
  el.onpointermove=e=>{if(el.hasPointerCapture(e.pointerId))select(e)}
 }
 function render(){
  if($("experiment").hidden)return;
  const [time,core,total,em]=run.rows[sample];
  range.value=sample;range.setAttribute("aria-valuetext",clock(time));$("expTime").value=clock(time);
  [...$("jump").children].forEach(b=>b.setAttribute("aria-pressed",at(parseInt(b.textContent))===sample));
  summaries.forEach(plotCurves);
  const window=page==="long"?32:4, first=Math.max(0,sample-window*rate());
  let unsigned=0,remaining=0;
  for(let i=first;i<=sample;i++){
   const row=run.rows[i];unsigned+=row[7]+row[8];remaining+=Math.abs(row[7]-row[8])
  }
  $("cancellation").textContent=unsigned>0?
   "Opposing directions cancel "+pct(1-remaining/unsigned)+" of gross circulation "+
    (sample?"over the last "+fmt(time-timeAt(first),2)+" T₀.":"at release.")+
    " This compares the two signs at each sample before averaging.":"No circulation at release.";
  if(page==="long"){
   const left=summaries[2].curves[0].values[sample],right=summaries[2].curves[1].values[sample];
   const k=Math.max(0,sample-64), delta=100*(run.rows[k][1]-core);
   $("longFinding").textContent="At "+clock(time)+", "+pct(core)+" remains in the core. "+
     (sample?"Core retention "+(delta>=0?"fell":"rose")+" by "+fmt(Math.abs(delta))+" points over the preceding "+fmt(time-timeAt(k),1)+" T₀. ":"")+
     "Net circulation "+(left-right).toFixed(4)+" turns/T₀.";
   return
  }
  $("energyNow").textContent=pct(core);
  $("outsideNow").textContent=pct(total-core);
  $("lossNow").textContent=pct(Math.max(0,1-total));
  $("emNow").textContent=$("emBar").style.width=pct(em/core);
  $("dipNow").textContent=$("dipBar").style.width=pct(1-em/core);
  drawPaths()
 }

 function drawDipoles(g,w,h,project,depth){
  const side=run.plane.side,step=Math.min(w-34,h-74)/(side*1.08);
  const centres=[];
  for(let i=0;i<side;i++)for(let j=0;j<side;j++){
   const u=(i-(side-1)/2)*step,v=(j-(side-1)/2)*step;
   centres.push([depth(u,v),u,v,4*(sample*side*side+i*side+j)])
  }
  g.save();g.lineCap="round";
  let plus=0,minus=0;
  for(const [,u,v,at] of centres.sort((a,b)=>a[0]-b[0])){
   const dx=step*.43*plane[at]/127,dy=step*.43*plane[at+1]/127,dz=step*.43*plane[at+2]/127;
   const spin=plane[at+3],color=spin>6?"#4decce":spin< -6?"#ffac6b":"#b7cadc";
   plus+=Number(spin>6);minus+=Number(spin< -6);
   const a=project(u-dx,v-dy,-dz),b=project(u+dx,v+dy,dz);
   g.fillStyle="#80a6bc";circle(g,...project(u,v,0),1.25,true);
   if(!dx&&!dy&&!dz)continue;
   g.lineWidth=Math.max(1.25,step*.073);g.strokeStyle=g.fillStyle=color;
   line(g,...a,...b);circle(g,...a,1.55,true);circle(g,...b,Math.max(2.65,step*.122),true)
  }
  g.restore();
  $("orbitCount").textContent=side+" × "+side+" cells · z = "+run.plane.z.toFixed(2)+" λ₀";
  $("transportNote").innerHTML='<b style="color:var(--sea)">● '+plus+' CCW</b> &nbsp; <b style="color:var(--amber)">● '+minus+
   ' CW</b> &nbsp; <span class="note">'+(side*side-plus-minus)+' weak</span><br>Large dots mark the positive ends. Colour tracks local spin about z.';
 }

 function drawPaths(){
  if(page!=="tracers")return;
  const [g,w,h]=canvas(orbit),x=w/2,y=h/2+4,r=Math.min(w*.44,(h-78)/2);
  if(!paths){$("orbitCount").textContent="Unpacking…";return}
  const a=Math.cos(az),b=Math.sin(az),c=Math.cos(el),d=Math.sin(el);
  const project=(u,v,z)=>[x+r*(a*u-b*v),y-r*(d*(b*u+a*v)+c*z)];
  const haze=g.createRadialGradient(x,y,0,x,y,r*1.25);
  haze.addColorStop(0,"#123852");haze.addColorStop(1,"#071527");g.fillStyle=haze;g.fillRect(0,0,w,h);
  if(dipoles){
   const screen=(u,v,z)=>[x+a*u-b*v,y-d*(b*u+a*v)-c*z];
   drawDipoles(g,w,h,screen,(u,v)=>-c*(b*u+a*v));return
  }
  g.strokeStyle="#aac7ed80";g.setLineDash([2,4]);circle(g,x,y,r);g.setLineDash([]);
  g.strokeStyle="#a4c9e32f";
  for(const z of [-.5,0,.5]){
   const R=Math.sqrt(1-z*z);g.beginPath();
   for(let k=0;k<=128;k++)g.lineTo(...project(R*Math.cos(k*Math.PI/64),R*Math.sin(k*Math.PI/64),z));
   g.stroke()
  }
  for(const axis of [[1,0,0],[0,1,0],[0,0,1]])line(g,...project(...axis.map(t=>-t)),...project(...axis));
  g.fillStyle="#b1cbdf";g.font="11px monospace";
  if(c>.1)g.fillText("+z",...project(0,0,1));
  const start=Math.max(0,sample-Number($("traceLength").value)*8);
  let alive=0;
  function offset(k,i){return 3*(k*run.n+i)}
  function point(o){return project((paths[o]-127)/127,(paths[o+1]-127)/127,(paths[o+2]-127)/127)}
  const heads=[];
  for(let i=0;i<run.n;i++){
   const end=offset(sample,i);
   if(paths[end]===255)continue;
   alive++;
   // Use the last half T0 for direction. View changes leave the z reference fixed.
   const prev=offset(Math.max(0,sample-4),i);
   const cross=(paths[prev]-127)*(paths[end+1]-127)-(paths[prev+1]-127)*(paths[end]-127);
   const color=cross>0?"#4decce":cross<0?"#ffac6b":"#d1e5ef";
   const [px,py]=point(end);
   heads.push([px,py,color]);
   g.lineWidth=1.12;g.strokeStyle=color;
   const step=Math.max(1,Math.ceil((sample-start)/96));
   g.beginPath();g.globalAlpha=.37;
   for(let k=start;k<sample;k+=step)g.lineTo(...point(offset(k,i)));
   g.lineTo(px,py);g.stroke();
  }
  g.globalAlpha=1;
  for(const [px,py,color] of heads){g.fillStyle=color;circle(g,px,py,1.85,true)}
  $("orbitCount").textContent=alive+" / "+run.n+" inside";
  $("transportNote").innerHTML='<b style="color:var(--sea)">● CCW</b> &nbsp; <b style="color:var(--amber)">● CW</b> &nbsp; <span class="note">about z</span><br>'+
     (run.n-alive)+" markers stopped. Drag the sphere to see depth. Grey marks unresolved motion.";
 }
 buttons("orbitAngles",i=>{az=[-.46,0,0][i];el=[.75,Math.PI/2,0][i];segment("orbitAngles",i);drawPaths()});
 $("traceLength").onchange=drawPaths;
 orbit.onpointerdown=e=>{pointer=[e.clientX,e.clientY,az,el];orbit.setPointerCapture(e.pointerId)};
 orbit.onlostpointercapture=()=>pointer=null;
 function rotate(a,b){az=a;el=Math.max(-Math.PI/2,Math.min(Math.PI/2,b));segment("orbitAngles",-1);drawPaths()}
 orbit.onpointermove=e=>{if(pointer)rotate(pointer[2]+(e.clientX-pointer[0])*.012,pointer[3]+(e.clientY-pointer[1])*.012)};
 orbit.onkeydown=e=>{if(e.key.startsWith("Arrow")){e.preventDefault();rotate(az+.12*((e.key==="ArrowRight")-(e.key==="ArrowLeft")),el+.12*((e.key==="ArrowDown")-(e.key==="ArrowUp")))}};
 $("expDownload").onclick=()=>{
  let header="time_T0,core_fraction,box_fraction,core_EM_fraction,rms_lambda0,outward_fraction_per_T0,inward_fraction_per_T0,ccw_turns_per_T0,cw_turns_per_T0";
  if(run.audit)header+=",face_outward_fraction_per_T0,face_inward_fraction_per_T0";
  const rows=run.rows.map((r,i)=>(run.audit?r.concat(run.audit.face_rates[i]):r).join(","));
  const url=URL.createObjectURL(new Blob([[header,...rows].join("\r\n")],{type:"text/csv"}));
  const a=document.createElement("a");a.href=url;a.download=filename()+".csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
 };
 $("bondTrace").onclick=()=>{
  $("startChoice").value=$("bondTrace").dataset.name;
  $("traceWindow").value=$("bondTrace").dataset.window;
  switchPage("tracers");
  seek(count());
  $("pages").scrollIntoView({block:"nearest"})
 };
 $("turnReplay").onclick=()=>{
  doubleLoop.compare($("turnReplay").dataset.run);
  switchPage("loop");
  $("pages").scrollIntoView({block:"start"})
 };
 $("loopInspect").hidden=false;
 $("loopInspect").onclick=()=>switchPage("neighbours",$("loopRun").value);
 $("pairOpenLoop").hidden=false;
 $("pairOpenLoop").onclick=()=>{switchPage("loop");$("pages").scrollIntoView({block:"start"})};
 $("pairOpenPivot").hidden=false;
 $("pairOpenPivot").onclick=()=>{switchPage("pivot");$("pages").scrollIntoView({block:"start"})};
 segment("replayView",0);segment("orbitAngles",0);
 function openLinkedView(){
  const view=location.hash.slice(1);
  if(view.startsWith("pivot/")){switchPage("pivot",view.slice(6));return}
  if(view.startsWith("ball/")){switchPage("ball",view.slice(5));return}
  switchPage(views.includes(view)?view:"ball")
 }
 openLinkedView();
 window.addEventListener("hashchange",openLinkedView);
 new ResizeObserver(render).observe($("experiment"));
 matchMedia("(prefers-color-scheme: dark)").addEventListener("change",render)
})();
