 // --- Slow light: a charge that slows light near it, and the light it can still hold ------------------------------
 const slowData=/*SLOW*/;
 const slow=(()=>{
  const TAU=2*Math.PI,D=slowData,LIGHTS=[["round",1],["through",1],["through",2],["through",3],["through",4],["through",5]],clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
  let pick=0,phase=0,yaw=-.5,pitch=.95,part="shape";
  const rule=()=>$("SlowRule").value,align=()=>$("SlowAlign").value,dial=()=>+$("SlowDial").value,m=()=>D.dials[dial()],rows=(k=pick)=>D.runs[`${rule()}/${align()}/${LIGHTS[k].join("/")}`];
  const F=(p,law)=>law==="share"?(p<1e-4?1:Math.atanh(p)/p):1/(1-p*p),along=(p,law)=>law==="share"?1/(1-p*p):(1+p*p)/(1-p*p)**2;
  const speeds=(p,law=rule().split("/")[0],k=m())=>{const M=along(p,law)**k;return [Math.sqrt(F(p,law)/M),Math.sqrt(along(p,law)/M)]};
  const step=D.reach/(D.lined.length-1),between=(a,r)=>{const q=Math.min(r/step,a.length-1.001),i=Math.floor(q);return a[i]+(q-i)*(a[i+1]-a[i])};
  // The light's push on the pairs on the sheet through the charge: out from the charge, round it, and up. A crest goes round once in `crests` turns of the light.
  function push(row,r,a){
   const [kind,l]=LIGHTS[pick],s=row[2],w=between(s,r);if(kind==="round")return [0,0,w*Math.cos(a-phase)];
   const e=step/2,slope=(between(s,r+e)-between(s,Math.max(0,r-e)))/(e+Math.min(r,e)),near=w/Math.max(r,step/2);
   return [l*(l+1)*near*Math.cos(l*a-phase),-l*(near+slope)*Math.sin(l*a-phase),0]
  }
  const dots=[];for(let k=1;k<=13;k++){const r=.043*k,n=Math.round(6+5.2*k);for(let i=0;i<n;i++)dots.push([r,TAU*(i+(k%2)/2)/n])}
  const glow=document.createElement("canvas");glow.width=glow.height=72;
  function stage(){
   const row=rows()[dial()],[g,W,H]=fit($("SlowStage")),back=g.createLinearGradient(0,0,0,H);back.addColorStop(0,"#050f1a");back.addColorStop(1,"#0b2033");g.fillStyle=back;g.fillRect(0,0,W,H);
   const S=.47*Math.min(W,H*1.35)/D.reach,cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch),see=(x,y,z)=>{const X=x*cy-y*sy,Y=x*sy+y*cy;return [W/2+S*X,H/2-S*(Y*sp+z*cp)]};
   const l=LIGHTS[pick][1],top=row?Math.max(...dots.flatMap(([r])=>[Math.hypot(...push(row,r,phase/l)),Math.hypot(...push(row,r,(phase+TAU/4)/l))])):1;
   if(row){
    const q=glow.getContext("2d"),px=q.createImageData(72,72);
    for(let j=0;j<72;j++)for(let i=0;i<72;i++){const x=(i+.5)/36-1,y=(j+.5)/36-1,r=Math.hypot(x,y)*D.reach;if(r>=D.reach)continue;const v=Math.min(1,Math.hypot(...push(row,r,Math.atan2(y,x)))/top)*Math.min(1,(D.reach-r)/.06),o=4*(72*j+i);px.data[o]=255;px.data[o+1]=150+80*v;px.data[o+2]=50+70*v*v;px.data[o+3]=215*v}
    q.putImageData(px,0,0);const o=see(-D.reach,-D.reach,0),a=see(D.reach,-D.reach,0),b=see(-D.reach,D.reach,0);g.save();g.globalCompositeOperation="lighter";g.transform((a[0]-o[0])/72,(a[1]-o[1])/72,(b[0]-o[0])/72,(b[1]-o[1])/72,o[0],o[1]);g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(glow,0,0);g.restore()}
   line(g,Array.from({length:91},(_,i)=>see(D.reach*Math.cos(TAU*i/90),D.reach*Math.sin(TAU*i/90),0)),"#ffffff30",1);
   g.lineCap="round";g.lineWidth=2;
   for(const [r,a] of dots){
    const p=+align()*between(D.lined,r),d=row?push(row,r,a).map(v=>.75*v/top):[0,0,0],c=Math.cos(a),s=Math.sin(a),v=[-p+d[0],d[1],d[2]],x=r*c,y=r*s,k=.036,e=see(x,y,0),size=Math.hypot(...v);
    for(const [w,color] of [[1,"#ff8f7d"],[-1,"#7fc4ff"]]){const q=see(x+w*k*(v[0]*c-v[1]*s),y+w*k*(v[0]*s+v[1]*c),w*k*v[2]);g.globalAlpha=clamp(.25+.75*size,0,1);g.strokeStyle=color;g.beginPath();g.moveTo(...e);g.lineTo(...q);g.stroke()}}
   g.globalAlpha=1;g.lineCap="butt";const [x,y]=see(0,0,0);g.fillStyle="#3d7dd8";g.beginPath();g.arc(x,y,11,0,7);g.fill();g.strokeStyle="#fff";g.beginPath();g.moveTo(x-5,y);g.lineTo(x+5,y);g.stroke();
   g.fillStyle="#bcd1df";g.font="11px system-ui,sans-serif";g.textAlign="left";line(g,[[16,H-18],[16+.25*S,H-18]],"#bcd1df",2);g.fillText("¼ λ₀",22+.25*S,H-14);
   if(!row){g.font="13px system-ui,sans-serif";g.textAlign="center";g.fillText("This light gets away, so there is nothing to show.",W/2,26)}
  }
  function charts(){
   const law=rule().split("/")[0],r=Array.from({length:61},(_,i)=>D.reach*i/60),v=r.map(x=>speeds(+align()*between(D.lined,x))),most=Math.max(...v.map(q=>q[1])),top=[2,3,4,8,16].find(q=>q>=most)||Math.ceil(most);
   const [g,W,H]=fit($("SlowSpeed")),a=axes(g,W,H,{x0:0,x1:D.reach,y0:0,y1:top*1.03,yt:Array.from({length:5},(_,i)=>top*i/4),yf:q=>num(q,q*4%4?q*2%2?2:1:0)+" c",xt:[0,.2,.4,.6],xf:q=>num(q,1),xl:"Distance from the charge, λ₀"});
   line(g,[[a.x(0),a.y(1)],[a.x(D.reach),a.y(1)]],css("--sub"),1.4,[5,4]);[0,1].forEach(i=>line(g,r.map((x,k)=>[a.x(x),a.y(v[k][i])]),css(i?"--amber":"--sea"),2.6));
   const fast=most,slowest=Math.min(...v.map(q=>q[0])),lag=Math.min(...v.map(q=>q[1])),k=m();
   $("SlowSpeedSay").textContent=k<1?`Near the charge some long waves go at up to ${num(fast,fast<1.1?3:2)} c, faster than light does far away.`+(slowest<.9995?` Those with their field across the pairs slow to ${num(slowest,slowest>.99?3:2)} c in places.`:""):`No long wave beats light speed now. Where the pairs are most lined up they go at ${num(slowest,2)} c to ${lag>.995?"1":num(lag,2)} c.`;
   const [h,w,t]=fit($("SlowRate")),hi=Math.max(2.6,...LIGHTS.flatMap((_,i)=>rows(i).map(q=>q?q[0]:0))),y1=Math.ceil(hi*2)/2,b=axes(h,w,t,{x0:0,x1:2,y0:2,y1,yt:Array.from({length:5},(_,i)=>2+(y1-2)*i/4),yf:q=>num(q,1),xt:[0,.5,1,1.5,2],xf:q=>num(q,1),xl:"How far the magnetic constant rises"});
   line(h,[[b.x(0),b.y(D.ceiling)],[b.x(2),b.y(D.ceiling)]],css("--lilac"),2,[5,4]);
   const path=i=>rows(i).flatMap((q,j)=>q?[[b.x(D.dials[j]),b.y(q[0])]]:[]);
   h.globalAlpha=.5;LIGHTS.forEach((_,i)=>{if(i!==pick)line(h,path(i),css("--sub"),1.4)});h.globalAlpha=1;line(h,path(pick),css("--sea"),2.8);
   const now=rows()[dial()];line(h,[[b.x(m()),b.y(2)],[b.x(m()),b.y(y1)]],css("--line"),1);if(now){h.fillStyle=css("--ink");h.beginPath();h.arc(b.x(m()),b.y(now[0]),4.5,0,7);h.fill()}
  }
  function read(){
   const row=rows()[dial()],k=m(),[kind,l]=LIGHTS[pick],near=row&&row[0]<D.ceiling+.02?4:2,words=k===0?"not at all":k===1?"1, just enough":num(k,1);
   $("SlowDialOut").textContent=words;$("SlowDial").setAttribute("aria-valuetext",words);$("SlowHeld").textContent=row?"Yes":"No";
   $("SlowSay").textContent=(k===0?"This is the rule we have used so far. ":k===1?"The magnetic constant now rises just enough that no long wave beats light speed. ":"")+
    (row?`This light turns ${num(row[0],near)} times in each T₀. Waves far away can turn at most ${num(D.ceiling,near)} times, so none can carry it off. Half of the pairs’ swinging is within ${num(row[1],2)} λ₀ of the charge.`+(kind==="round"?" The pairs swing up and down along the shells round the charge.":` The pairs swing to and from the charge as well as round it, with ${l===1?"one crest":l+" crests"} going round.`):"Its rate has come down to the ceiling, as nearly as we can tell. Waves far away can turn as fast, so they carry it off.");
   [...$("SlowLight").children].forEach((b,i)=>{const on=!!rows(i)[dial()];b.setAttribute("aria-pressed",String(i===pick));b.style.opacity=on||i===pick?1:.5;b.title=on?"The charge holds this light":"The charge can’t hold this light"});
   const n=LIGHTS.filter((_,i)=>rows(i)[dial()]).length;$("SlowCount").textContent=`At this setting the charge holds ${n===6?"all six":n?["","one","two","three","four","five"][n]+" of the six":"none of the six"} kinds we tried. Among these, more crests need more slowing to shake off.`
  }
  function draw(){if(part==="runs"){lasting.draw();return}stage();charts()}
  function turnTo(p){pause();part=p;press("SlowPart",b=>b.dataset.k===p);$("SlowShape").hidden=p!=="shape";$("SlowRuns").hidden=p!=="runs";if(p==="runs")lasting.choose();else change()}
  function change(){read();draw()}
  function setup(){
   for(const b of $("SlowPart").children)b.onclick=()=>{turnTo(b.dataset.k);history.replaceState(null,"","#ball/slow"+(part==="runs"?"/lasts":""))};press("SlowPart",b=>b.dataset.k===part);lasting.setup();
   for(const id of ["SlowDial","SlowAlign","SlowRule"])$(id).oninput=change;for(const b of $("SlowLight").children)b.onclick=()=>{pick=+b.dataset.k;change()};
   const c=$("SlowStage");let from=null;c.onpointerdown=e=>{from=[e.clientX,e.clientY,yaw,pitch];c.setPointerCapture(e.pointerId)};c.onpointermove=e=>{if(!from)return;yaw=from[2]+(e.clientX-from[0])*.008;pitch=clamp(from[3]+(e.clientY-from[1])*.006,.05,1.57);if(!playing)draw()};c.onpointerup=c.onpointercancel=()=>{from=null};
   c.onkeydown=e=>{const d={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,.1],ArrowDown:[0,-.1]}[e.key];if(!d)return;e.preventDefault();yaw+=d[0];pitch=clamp(pitch+d[1],.05,1.57);draw()};
   for(const [law,label] of [["share","share"],["rotor","rotor"],["barrier","barrier"]])for(const beta of ["1","0"])fill("SlowRows",[`${label}, β = ${beta}`,...LIGHTS.map(q=>{const v=D.limits[`${law}/${beta}/${q.join("/")}`];return v===null?"over 4":num(v,2)})]);
   read()
  }
  function show(to){if(to==="lasts"||to==="moving"){turnTo("runs");lasting.show(to);return}turnTo("shape");const i=LIGHTS.findIndex(q=>q.join("")===to);if(i>=0){pick=i;if(!rows()[dial()]||dial()===0)$("SlowDial").value=10}change()}
  return {draw,tick(dt){if(part==="runs")return lasting.tick(dt);phase=(phase+dt*2.4)%(TAU*60);draw();return true},start(){if(part==="runs")lasting.start()},setup,show}
 })();
