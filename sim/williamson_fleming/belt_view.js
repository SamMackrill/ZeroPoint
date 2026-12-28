// --- Can a ball keep turning without tearing the aether? ---
const beltData=/*BELT*/;
const belted=(()=>{
 const D=beltData,{Aether,turn,lowest,TAU}=BeltWorld,{sin,cos,min,max,abs,PI,floor,round,hypot,exp,log}=Math,clamp=(v,a,b)=>max(a,min(b,v));
 const INK={flat:"--amber",line:"--lilac",hold:"--sea"},GLOW={flat:"255,176,92",line:"196,160,255",hold:"77,218,200"},NAMES={flat:"only the ball’s way",line:"any way, lining up",hold:"any way, holding on"},PACES=D.set.speeds,WAIT=60,FREE=120,QUICK=12;
 let list=[],phase="turn",freed=false,mark=0,seed=1,traces=[],yaw=.5,tilt=.42,grip=null;
 const put=(k,s)=>{const e=$("Belt"+k);if(e.textContent!==s)e.textContent=s},value=k=>$("Belt"+k).value,pace=()=>PACES[+value("Pace")],endless=()=>+value("Goal")>12,goal=()=>endless()?Infinity:+value("Goal")/4,kinds=()=>value("Kind")==="all"?["flat","line","hold"]:[value("Kind")];
 const signed=(v,d=2)=>(v<-.5*10**-d?"−":"")+num(abs(v),d),turns=v=>`${num(v,v%1?v*2%1?2:1:0)} ${v===1?"turn":"turns"}`;

 // --- What goes on ----------------------------------------------------------------------------------
 function begin(){++seed;phase="turn";freed=false;mark=0;list=kinds().map(k=>new Aether(k,{shake:+value("Shake"),seed}));traces=list.map(()=>[[0,0]]);list.forEach(s=>{s.over=s.lost=false});$("BeltStage").classList.toggle("many",list.length>1)}
 function note(){list.forEach((s,i)=>{if(s.aside()>.5)s.over=true;if(s.kind!=="flat"&&s.strain()>1)s.lost=true;const t=traces[i],l=t.at(-1);if(abs(s.turns-l[0])>.012||abs(s.energy()-l[1])>.012)t.push([s.turns,s.energy()]);if(t.length>4000)t.splice(0,1000)})}
 function forward(dt){
  const lead=list[0];
  if(phase==="turn"){const end=TAU*goal(),w=pace(),t=min(dt,(end-lead.at)/w);for(const s of list)s.advance(t,w);
   // The last step stops just where it should
   if(end-lead.at<w*lead.dt*1.001){for(const s of list){s.step((end-s.at)/s.dt);s.owed=0}phase=value("Then")==="go"?"wait":"stay";mark=lead.time}}
  else if(phase==="wait"||phase==="stay"){for(const s of list)s.advance(dt,0);if(phase==="wait"&&lead.time>mark+WAIT)letGo();else if(phase==="stay"&&lead.time>mark+FREE)phase="done"}
  else if(phase==="free"){for(const s of list)s.advance(dt);if(lead.time>mark+FREE)phase="done"}
  note()
 }
 function letGo(){phase="free";freed=true;mark=list[0].time;for(const s of list){s.pace=0;s.from=s.turns}}
 function tick(dt){if(!list.length||phase==="done")begin();forward(clamp(dt,0,.05)*QUICK*(phase==="turn"?1:2)*+value("Speed"));draw();return phase!=="done"}

 // --- The picture ------------------------------------------------------------------------------------
 const write=(g,s,x,y,c="#cfe0ea",size=12,side="center")=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.85)";g.strokeText(s,x,y);g.fillStyle=c;g.fillText(s,x,y)};
 const PLACES=(()=>{const out=[];[[1.4,8],[2,11],[2.8,15],[3.8,20],[5,26]].forEach(([r,n],j)=>{for(let i=0;i<n;i++){const a=(i+j*.5)*TAU/n;out.push([r*cos(a),r*sin(a),0,r])}});for(const z of [1.4,2,2.8,3.8])out.push([0,0,z,z],[0,0,-z,z]);return out})();
 const THREADS=[[1,0,0],[0,1,0],[-1,0,0],[0,-1,0],[0,0,1],[0,0,-1],[.58,.58,.58],[-.58,-.58,.58],[.58,-.58,-.58],[-.58,.58,-.58]],LONG=34,OUT=5.2;
 /** A ball in its aether, with its middle at (cx, cy). k is how many pixels its radius takes. */
 function scene(g,cx,cy,k,s,show,look=yaw,lean=tilt,many=THREADS.length){
  const a=cos(look),b=sin(look),c=cos(lean),d=sin(lean),eye=([x,y,z])=>{const p=a*x+b*y,q=a*y-b*x;return [p,z*c+q*d,z*d-q*c]},at=p=>{const [x,y,z]=eye(p),m=k*18/(18-z);return [cx+x*m,cy-y*m,z]},items=[];
  const held=s.energy(),glow=g.createRadialGradient(cx,cy,k*.8,cx,cy,k*4.2);glow.addColorStop(0,`rgba(${GLOW[s.kind]},${clamp(.3*held,0,.55)})`);glow.addColorStop(1,`rgba(${GLOW[s.kind]},0)`);g.fillStyle=glow;g.fillRect(cx-k*4.2,cy-k*4.2,k*8.4,k*8.4);
  if(show!=="threads"||s.kind==="line")for(const [x,y,z,r] of PLACES){const q=s.turning(r),l=.2+.035*r,e=turn(q,[1,0,0]);items.push([at([x,y,z])[2],()=>{
   const p=at([x,y,z]),P=at([x+l*e[0],y+l*e[1],z+l*e[2]]),M=at([x-l*e[0],y-l*e[1],z-l*e[2]]),fade=clamp(.62+.09*p[2],.3,1);g.globalAlpha=fade;
   if(s.kind==="hold"){const f=turn(q,[0,1,0]),F=at([x+.62*l*f[0],y+.62*l*f[1],z+.62*l*f[2]]);g.fillStyle="rgba(235,245,250,.5)";g.beginPath();g.moveTo(...P.slice(0,2));g.lineTo(F[0],F[1]);g.lineTo(M[0],M[1]);g.fill()}
   for(const [E,color] of (P[2]>M[2]?[[M,"#aae8ff"],[P,"#ffaa6e"]]:[[P,"#ffaa6e"],[M,"#aae8ff"]])){g.strokeStyle=g.fillStyle=color;g.lineWidth=max(1.2,k*.055);g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(E[0],E[1]);g.stroke();g.beginPath();g.arc(E[0],E[1],max(1.5,k*.07),0,TAU);g.fill()}g.globalAlpha=1}])}
  if(show!=="pairs"&&s.kind!=="line")for(const t of THREADS.slice(0,many)){
   // The thread and a line that lies along its width, turned at each distance as the pairs there are
   const w=abs(t[2])>.9?[1,0,0]:[-t[1],t[0],0],m=hypot(...w),side=w.map(v=>v/m*.13);let last=null;
   for(let i=0;i<=LONG;i++){const r=exp(log(OUT)*i/LONG),q=s.turning(r),p=turn(q,t.map(v=>v*r)),v=turn(q,side.map(u=>u*(1+.12*r))),now=[at(p.map((u,j)=>u+v[j])),at(p.map((u,j)=>u-v[j]))];
    if(last){const [A,B]=last,[C,E]=now,face=(C[0]-A[0])*(B[1]-A[1])-(C[1]-A[1])*(B[0]-A[0]),far=(A[2]+E[2])/2,dim=clamp(.72+.07*far,.35,1);items.push([far,()=>{g.fillStyle=face>0?`rgba(${GLOW[s.kind]},${dim})`:`rgba(244,238,220,${dim})`;g.strokeStyle="rgba(5,15,26,.5)";g.lineWidth=.6;g.beginPath();g.moveTo(A[0],A[1]);g.lineTo(C[0],C[1]);g.lineTo(E[0],E[1]);g.lineTo(B[0],B[1]);g.closePath();g.fill();g.stroke()}])}last=now}}
  items.push([0,()=>{g.fillStyle="#24485e";g.beginPath();g.arc(cx,cy,k*1.02,0,TAU);g.fill();
   for(let i=0;i<24;i++)for(let j=0;j<9;j++){const f=(i,j)=>{const p=s.at+i*TAU/24,q=-PI/2+j*PI/9;return [cos(q)*cos(p),cos(q)*sin(p),sin(q)]},n=eye(f(i+.5,j+.5));if(n[2]<-.12)continue;const pts=[[i,j],[i+1,j],[i+1,j+1],[i,j+1]].map(([p,q])=>at(f(p,q))),l=clamp(.5+.35*n[2]+.25*n[1]-.15*n[0],.2,1.1);
    const [R,G,B]=i<2?[255,150,110]:floor(i/3)%2?[120,170,200]:[210,228,238];g.fillStyle=g.strokeStyle=`rgb(${R*l|0},${G*l|0},${B*l|0})`;g.lineWidth=.8;g.beginPath();pts.forEach(([X,Y],m)=>m?g.lineTo(X,Y):g.moveTo(X,Y));g.closePath();g.fill();g.stroke()}}]);
  items.sort((p,q)=>p[0]-q[0]);for(const [,f] of items)f()
 }
 /** What there is to see before anything is pressed */
 function first(){if(!list.length){begin();if(calm())settle()}}
 function draw(){
  first();const [g,W,H]=fit($("BeltStage")),q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,"#050f1a");q.addColorStop(1,"#0b2033");g.fillStyle=q;g.fillRect(0,0,W,H);
  const n=list.length,tall=n>1&&W<480,w=tall?W:W/n,h=tall?H/n:H,small=W<480;
  list.forEach((s,i)=>{const cx=tall?W/2:w*(i+.5),cy=tall?h*(i+.5):H/2;g.save();g.beginPath();g.rect(tall?0:w*i,tall?h*i:0,w,h);g.clip();scene(g,cx,cy+(n>1?6:0),n>1?min(w/6.6,h/7.4):min(w/10.2,h/7.4),s,value("Show"));g.restore();
   if(n>1){write(g,NAMES[s.kind],tall?8:cx,(tall?h*i:0)+18,`rgb(${GLOW[s.kind]})`,small?11:13,tall?"left":"center");write(g,`${signed(s.turns)} turns · holds ${num(s.energy(),2)}`,tall?W-8:cx,(tall?h*(i+1):H)-10,"#cfe0ea",small?10:12,tall?"right":"center");if(i){g.fillStyle="rgba(160,190,210,.25)";if(tall)g.fillRect(0,h*i,W,1);else g.fillRect(w*i,0,1,H)}}
   else write(g,{turn:"turning",wait:"held still",stay:"held still",free:"let go",done:freed?"let go":"held still"}[phase],10,20,"#9fc0d2",12,"left")});
  words()
 }

 // --- What it says ------------------------------------------------------------------------------
 function words(){
  const s=list.at(-1),e=s.energy(),t=s.turns,all=list.length>1;
  put("Top",all?"Turning alike, and how much twist is held where pairs hold on":"How far the ball has turned, and how much twist the pairs hold");put("Left",signed(t));put("LeftSay",abs(t-1)<.005?"turn":"turns");put("Right",num(e,2));put("RightSay","where one turn would wind flat pairs up to 1");
  put("Say",all?together():alone(s,t,e));graph()
 }
 const LOST="Neighbours are now turned so differently that our sum can’t follow them any more. Don’t trust what comes next.";
 /** Where the ball comes free nearest to here, and whether it has come to rest there */
 const near=s=>s.kind==="flat"?0:s.kind==="line"?round(s.turns):2*round(s.turns/2),rests=s=>abs(s.turns-near(s))<.03&&s.energy()<.06;
 function together(){
  const [f,l,h]=list,where=s=>`${signed(near(s),0)}${abs(near(s))===1?" turn":" turns"}`;
  if(l.lost||h.lost)return LOST;
  if(phase==="turn"){
   if(!l.over&&!h.over)return f.turns<.5?"All three balls turn alike. So far the pairs are wound up just the same.":h.shake?"Where pairs line up, there is an easier way by now: tip over sideways. They haven’t found it yet.":"With no shaking at all, no pairs find out that they could tip over sideways. So all three wind up alike.";
   if(!h.over)return "The pairs that line up have tipped over sideways, and that undid most of their twist. The others still wind up.";
   return `Where pairs can only turn the ball’s way, the twist never comes undone. The others tip over again and again, once for each turn where they line up, and once for every two turns where they hold on.${h.energy()>1?" Just now those are wound up tight.":""}`
  }
  if(!freed)return "Held still, so that the pairs can settle down.";
  if(list.every(rests))return `Let go, the first ball went back to where it began. The second came to rest at ${where(l)}, and the third at ${where(h)}. There the pairs are free of twist.`;
  return phase==="done"?"Let go, they haven’t all come to rest. The aether shakes the pairs too much.":"Let go. Now only the pairs turn the balls."
 }
 function alone(s,t,e){
  const per=s.kind==="flat"?Infinity:s.kind==="line"?1:2,x=t%per,was=traces[0].at(-4)?.[1]??0;
  if(s.lost)return LOST;
  if(freed){
   if(!rests(s))return phase==="done"?`It is near ${turns(abs(near(s)))}, but it doesn’t come to rest. The aether shakes the pairs too much.`:"Let go. Now only the pairs turn the ball.";
   const at=near(s),from=s.from,lost=!s.shake&&from>per/2;
   if(!at)return `It went all the way back. ${s.kind==="flat"?"Pairs that can only turn the ball’s way have to go back the way they came.":lost?"With no shaking at all, the pairs never found the shorter way on.":`After ${s.kind==="line"?"half a turn":"one turn"} or less, that is the easiest way.`}`;
   return abs(at-from)<.06?`It stays where it is, after ${turns(at)}. The pairs around it are as they were before.`:`It went ${at>from?"on by itself":"back"} to ${turns(at)}. There the pairs are free of twist.`
  }
  if(phase==="done")return `Held still after ${turns(goal())}. ${e<.03?"The pairs are as they were before, though the ball has gone round.":e<.9*t*t?"Part of the twist has come undone.":"The twist is still there."}`;
  if(phase!=="turn")return e<.03?"Held still. The pairs are free of twist.":"Held still. The pairs pull on the ball.";
  if(s.kind==="flat")return t<.5?"The pairs next to the ball turn with it, and drag their neighbours along. News of it goes out at light speed.":"These pairs can only turn as the ball does. So each turn winds them up tighter, and nothing undoes it.";
  if(s.aside()>.25)return e<was?"The pairs tip over sideways, and their twist runs out.":"The pairs have swung out sideways.";
  if(!s.shake&&t>per/2)return "With no shaking at all, the pairs never find out that they could tip over sideways. So the twist grows as if they were flat.";
  if(t<per/2)return "The pairs next to the ball turn with it, and drag their neighbours along. The further off, the less they turn.";
  if(e<.05)return "Free of twist, and the next round begins. Nothing has been torn.";
  if(x>per/2)return e<(x*x+(per-x)**2)/2?"The pairs have come round to the other side. Now turning further undoes what is left of the twist.":"By now going on is shorter than going back, if the pairs tip over sideways. They haven’t found it yet, and the twist still grows.";
  return e>x*x+.2?"The ball goes too fast for the pairs. They still hold twist from the round before.":"Here the pairs wind up again, as they did at the start."
 }
 function graph(){
  const [g,W,H]=fit($("BeltLine")),most=max(2,...traces.flat().map(p=>p[0])),x1=max(2,Math.ceil(most-1e-6)),y1=max(1.5,Math.ceil(2*min(9,max(...traces.flat().map(p=>p[1]))))/2),gap=x1>12?4:x1>6?2:1,step=y1>4?2:y1>2?1:.5,S=axes(g,W,H,{x0:0,x1,y0:0,y1,yt:Array.from({length:floor(y1/step)+1},(_,i)=>i*step),yf:v=>num(v,step<1?1:0),xt:Array.from({length:floor(x1/gap)+1},(_,i)=>i*gap),xf:v=>v,xl:"How far the ball has turned · turns"});
  g.save();g.beginPath();g.rect(S.L,S.T-2,S.right-S.L,S.bottom-S.T+4);g.clip();
  list.forEach((s,i)=>{const n=40*x1;line(g,Array.from({length:n+1},(_,j)=>{const x=j*x1/n;return [S.x(x),S.y(min(3*y1,lowest(s.kind,x)))]}),css("--sub"),1.2,[4,4]);const p=traces[i];line(g,p.map(([x,y])=>[S.x(x),S.y(min(3*y1,y))]),css(INK[s.kind]),2.4);const [x,y]=p.at(-1);g.fillStyle=css(INK[s.kind]);g.beginPath();g.arc(S.x(x),S.y(min(y1,y)),4.5,0,TAU);g.fill()});g.restore();
  const key=[...list.map(s=>`<span><i style="background:var(${INK[s.kind]})"></i>${list.length>1?NAMES[s.kind]:"the twist that the pairs hold"}</span>`),'<span><i style="background:var(--sub)"></i>dashed: the least that a smooth aether could hold</span>'].join("");if($("BeltKey").innerHTML!==key)$("BeltKey").innerHTML=key;
  $("BeltLine").setAttribute("aria-label",`How much twist the pairs hold, by how far the ball has turned. ${list.map(s=>`${NAMES[s.kind]}: ${num(s.energy(),2)} at ${signed(s.turns)} turns`).join(". ")}.`)
 }

 // --- Controls ------------------------------------------------------------------------------------
 function controls(){
  const out=(k,s)=>{put(k+"Out",s);$("Belt"+k).setAttribute("aria-valuetext",s)};out("Pace",`${num(100*pace(),0)}% of light speed`);out("Goal",endless()?"without end":turns(goal()));$("BeltThenRow").hidden=endless();$("BeltShowRow").hidden=value("Kind")==="line"
 }
 const restart=()=>{controls();begin();if(calm())settle();if(!playing)draw()};
 /** For those who don't want things to move: go on to where there is something to see */
 const settle=()=>{const end=endless()&&!freed?TAU*1.05/pace():Infinity;while(phase!=="done"&&list[0].time<end)forward(.25);if(phase==="done"&&playing)pause()};
 const run=()=>{if(calm())settle();draw();if(!playing&&phase!=="done")toggle()};
 function look({kind="hold",show="threads",many=2,then="go",quick=2,shake=.001,over=.42}={}){tilt=over;for(const [k,v] of Object.entries({Kind:kind,Show:show,Goal:many===Infinity?13:4*many,Then:then,Pace:quick,Shake:shake}))$("Belt"+k).value=String(v);controls();begin();run()}
 const looks={compare:()=>look({kind:"all",show:"both",many:Infinity,over:.85}),two:()=>look(),one:()=>look({many:1}),more:()=>look({many:1.25}),flat:()=>look({kind:"flat",many:2}),line:()=>look({kind:"line",many:1}),keep:()=>look({many:Infinity,quick:3})};
 function setup(){
  for(const k of ["Kind","Shake","Then"])$("Belt"+k).onchange=restart;$("BeltShow").onchange=()=>{controls();if(!playing)draw()};for(const k of ["Pace","Goal"])$("Belt"+k).oninput=()=>{controls();if(k==="Goal"||calm())restart()};
  $("BeltAgain").onclick=()=>{begin();run()};$("BeltFree").onclick=()=>{if(!list.length)begin();if(phase!=="free"){letGo();if(calm())settle();draw();if(!playing&&phase!=="done")toggle()}};
  for(const k of Object.keys(looks))$("Belt"+k[0].toUpperCase()+k.slice(1)+"Show").onclick=looks[k];
  const c=$("BeltStage");c.onpointerdown=e=>{grip=[e.clientX,e.clientY,yaw,tilt];c.setPointerCapture(e.pointerId)};c.onpointermove=e=>{if(!grip)return;yaw=grip[2]-(e.clientX-grip[0])*.008;tilt=clamp(grip[3]+(e.clientY-grip[1])*.006,-1.4,1.5);if(!playing)draw()};c.onpointerup=c.onpointercancel=()=>{grip=null};
  c.onkeydown=e=>{const d={ArrowLeft:[.12,0],ArrowRight:[-.12,0],ArrowUp:[0,.08],ArrowDown:[0,-.08]}[e.key];if(!d)return;e.preventDefault();yaw+=d[0];tilt=clamp(tilt+d[1],-1.4,1.5);if(!playing)draw()};controls();
  const n=D.set.seeds,ends=(k,i)=>{const q=k==="flat"?[D.free.flat[i]]:D.free[k].slice(i*n,i*n+n);return [...new Set(q.map(v=>round(v[0])))].sort().map(v=>v===0?"0":String(v)).join(" or ")};
  D.set.stops.forEach((s,i)=>fill("BeltFreeRows",[num(s,2),...["flat","line","hold"].map(k=>ends(k,i))]));const free=v=>v<.02?"free":`${num(v,2)}`;D.set.speeds.forEach((v,i)=>fill("BeltCostRows",[num(100*v,0)+"%",num(D.costs.line[i][0],2),free(D.costs.line[i][2]),num(D.costs.hold[i][0],2),free(D.costs.hold[i][2])]));
  put("Waves",`${num(100*max(...Object.values(D.costs).flat().map(([w,q])=>abs(q/w-1))),0)}%`)
 }
 function show(part){(looks[part]??looks.two)()}
 return {draw,tick,start:first,setup,show,scene}
})();
