// --- Can a ring of pairs go on turning? ---
const keepData=/*KEEP*/;
const carousel=(()=>{
 const D=keepData,{Ring}=KeepWorld,{toward,TAU}=KnotsWorld,{sin,cos,sqrt,min,max,abs,round,hypot,PI}=Math,clamp=(v,a,b)=>max(a,min(b,v)),SETTLE=150,END=80,LEAN=1.02,LOOK=.5,WAYS=[.7,.7+PI].map(t=>toward(1.65,t));
 let s=null,hold=0,rate=0,resting=0,had=1,angle=0,last=0,track=[],before=[],look=null,yaw=LOOK,tilt=LEAN,job=0,busy=false,goal=0,owed=0,loops=[],drawn=-1;
 const rested=new Map(),put=(k,t)=>{const e=$("Keep"+k);if(e.textContent!==t)e.textContent=t},value=k=>+$("Keep"+k).value,often=v=>v?num(TAU/v,0):"";

 // --- What goes on ----------------------------------------------------------------------------------
 /** Start with a ring at rest. We keep what each hold gave, as it takes a while to find. */
 function begin(){
  ++job;busy=false;owed=goal=0;drawn=-1;if(track.length>20)before=track;track=[];rate=value("Rate");const now=value("Hold");if(!s||now!==hold||resting>0){hold=now;s=new Ring({hold});resting=SETTLE}const p=rested.get(hold);if(p){s.p.set(p);resting=0;off()}
 }
 /** Set it turning */
 function off(){s.turned(rate);had=s.spin();angle=0;last=s.facing();note()}
 function note(){const a=s.facing();angle+=(a-last+3*PI)%TAU-PI;last=a;track.push([s.time,s.spin()/had,angle])}
 function step(){
  if(resting>0){s.rest(1);if(--resting===0){rested.set(hold,s.p.slice());if(rested.size>6)rested.delete(rested.keys().next().value);off()}return}
  s.swing();if(track.length<2||s.time-track.at(-1)[0]>.35)note()
 }
 const over=()=>s.time>END,wide=()=>value("Show")||9;
 function forward(dt){owed+=dt*3*value("Pace")/s.dt;const t=performance.now();while((resting>0||owed>=1)&&!over()){if(performance.now()-t>26){owed=min(owed,1);break}step();if(!resting)owed--}}
 function tick(dt){if(!s)begin();++job;busy=false;goal=0;forward(clamp(dt,0,.05));picture();return !over()}
 /** Work ahead a little at a time, so that the page doesn't stop. If the view is hidden, wait until it is drawn again. */
 function ahead(to){goal=to;const mine=++job;busy=true;const go=()=>{if(mine!==job)return;if(root.hidden||$("View_keep").hidden){busy=false;return}const t=performance.now();while((resting>0||s.time<goal)&&performance.now()-t<30)step();if(resting>0||s.time<goal)setTimeout(go,0);else{goal=0;busy=false;draw()}};setTimeout(go,0)}

 // --- The picture ------------------------------------------------------------------------------------
 let sheet=null;
 /** The pairs on a level cut through the middle of the ring: orange where they lean one way, and blue where they lean the other way */
 function waves(g,w,R){
  const n=sheet?.width??(sheet=Object.assign(document.createElement("canvas"),{width:120,height:120})).width,q=sheet.getContext("2d"),img=q.createImageData(n,n),{p,h,half,off,middle}=w,far=half[0]*h-.5,up=middle[2]/h+half[2],z=Math.floor(up),f1=up-z,f0=1-f1;
  for(let j=0;j<n;j++)for(let i=0;i<n;i++){
   const x=((i+.5)/n*2-1)*R,y=((j+.5)/n*2-1)*R,r=hypot(x,y);if(r>min(R,far))continue;const X=(x+middle[0])/h+half[0],Y=(y+middle[1])/h+half[1],a=X|0,b=Y|0,u=X-a,v=Y-b,o=3*(a*off[0]+b*off[1]+z),A=3*off[0],B=3*off[1],lean=o=>f0*p[o]+f1*p[o+3],l=(1-u)*((1-v)*lean(o)+v*lean(o+B))+u*((1-v)*lean(o+A)+v*lean(o+A+B));
   const m=4*(j*n+i),f=min(1,1.5*sqrt(abs(l)*max(1,r/3)))*min(1,(min(R,far)-r)/1.2),c=l>0?[255,158,92]:[92,176,255];for(let k=0;k<3;k++)img.data[m+k]=c[k];img.data[m+3]=round(205*f)
  }
  q.putImageData(img,0,0);g.imageSmoothingEnabled=true;g.drawImage(sheet,-R,-R,2*R,2*R)
 }
 const night=(g,W,H)=>{const q=g.createRadialGradient(W/2,H*.45,10,W/2,H*.5,W*.7);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H)};
 /** The ring from above, with the waves round it */
 function scene(g,W,H,w,{turn=yaw,tip=tilt,size=9,loops=[]}={}){knotted.scene(g,W,H,w,{turn,tip,size,loops,ways:WAYS,middle:w.middle,show:size>6?"only":"loops",floor:g=>waves(g,w,min(size*1.15,w.half[0]*w.h-.5))})}
 function picture(){
  if(!s)first();if(!playing&&goal&&!busy)ahead(goal);const [g,W,H]=fit($("KeepStage"));night(g,W,H);if(drawn!==s.time+resting){loops=WAYS.map(v=>s.loops(v,{within:3.6}));drawn=s.time+resting}
  scene(g,W,H,s,{size:wide(),loops});words()
 }
 function draw(){picture();charts()}

 // --- What it says ------------------------------------------------------------------------------
 /** How fast it turned lately */
 const pace=()=>{const b=track.at(-1),a=track.findLast(q=>q[0]<=b[0]-4);return a?(b[2]-a[2])/(b[0]-a[0]):0};
 function words(){
  const t=s.time,left=track.at(-1)?.[1]??1,w=pace(),slow=t>6&&w<.06;put("Left",resting?"–":num(100*left,0)+"%");put("LeftSay",resting?"it isn’t turning yet":"of what it had at first");put("Right",!resting&&w>.06?often(w):slow?"–":resting?"–":often(rate));put("RightSay",slow?"it hardly turns any more":"units of time");
  put("Say",resting?"First the ring comes to rest. Then we set it turning.":t<3?"The pairs near the ring turn, all at once and at the same pace. So the whole ring goes round.":
   hold===0?`The pairs far away are free to turn, so waves run out from the ring like water from a lawn sprinkler. They carry its spin away.${left<.4?" Most of it is gone.":""}`:
   rate>hold?`At first it turned faster than a pair swings by itself, so it gave off waves. ${t>14?`Now it is ${w<hold?"slower than that, and it keeps the rest":"nearly as slow as that"}.`:"They carry spin away."}`:
   `It turns more slowly than a pair swings by itself. Waves as slow as that can’t get away${t>8?", so the ring keeps nearly all of its spin":""}.`);
  graph()
 }
 function graph(){
  const [g,W,H]=fit($("KeepLine")),a=axes(g,W,H,{x0:0,x1:max(30,track.at(-1)?.[0]??0),y0:0,y1:1.1,yt:[0,.5,1],yf:v=>num(100*v,0)+"%",xt:[0,10,20,30,40,60,80].filter(v=>v<=max(30,track.at(-1)?.[0]??0)),xf:v=>num(v,0),xl:"Units of time"}),lay=(q,c,w)=>line(g,q.filter(p=>p[0]<=max(30,track.at(-1)?.[0]??0)).map(p=>[a.x(p[0]),a.y(min(1.1,p[1]))]),css(c),w);
  lay(before,"--sub",1.4);lay(track,"--sea",2.6)
 }
 /** What our long runs gave. These don't change while the picture moves. */
 function charts(){
  {const [g,W,H]=fit($("KeepRuns")),n=D.set.spun.time,a=axes(g,W,H,{x0:0,x1:n,y0:0,y1:1,yt:[0,.5,1],yf:v=>num(100*v,0)+"%",xt:[0,10,20],xf:v=>num(v,0),xl:"Units of time"});for(const [m,r] of D.set.spun.runs){const q=run(m,r).spin;line(g,q.map((v,t)=>[a.x(t),a.y(v/q[0])]),css(m?"--sea":"--amber"),1.2+1.8*r,r>.6?[]:r>.4?[7,4]:[2,3])}}
  {const [g,W,H]=fit($("KeepRates")),a=axes(g,W,H,{x0:0,x1:.7,y0:0,y1:1,yt:[0,.4,.8],yf:v=>num(v,1),xt:[0,.2,.4,.6],xf:v=>num(v,1),xl:"Its spin"});for(const [m,c] of [["0.4","--sea"],["0.8","--lilac"]]){const q=D.rest[m].filter(v=>v.rate<=+m*1.02);line(g,[[a.L,a.y(+m)],[a.right,a.y(+m)]],css(c),1.4,[6,5]);line(g,[...q.map(v=>[a.x(v.spin),a.y(v.rate)]),[a.x(D.most[m]),a.y(+m)]],css(c),2.6)}}
 }
 const run=(m,r)=>D.spun[Object.keys(D.spun).find(k=>k.split("/").every((v,i)=>+v===[m,r][i]))];

 // --- Controls ------------------------------------------------------------------------------------
 function controls(){const r=value("Rate"),m=value("Hold"),a=`once in ${often(r)} units of time`,b=m?`a pair by itself swings once in ${often(m)}`:"not at all";put("RateOut",a);put("HoldOut",b);$("KeepRate").setAttribute("aria-valuetext",a);$("KeepHold").setAttribute("aria-valuetext",b)}
 function first(){controls();begin();if(calm())ahead(24)}
 const restart=()=>{first();draw()},go=()=>{first();if(calm()&&playing)pause();draw();if(!playing&&!calm())toggle()};
 function see(q){yaw=LOOK;tilt=LEAN;for(const [k,v] of Object.entries({Show:9,Pace:1,...q}))$("Keep"+k).value=String(v);go()}
 const looks={free:()=>see({Hold:0,Rate:.6}),held:()=>see({Hold:.5,Rate:.3}),fast:()=>see({Hold:.4,Rate:.9})};
 function setup(){
  for(const k of ["Rate","Hold"]){$("Keep"+k).oninput=controls;$("Keep"+k).onchange=()=>go()}$("KeepShow").onchange=draw;$("KeepAgain").onclick=()=>go();for(const k of Object.keys(looks))$("Keep"+k[0].toUpperCase()+k.slice(1)+"Show").onclick=looks[k];
  const c=$("KeepStage");c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);look=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};
  c.onpointermove=e=>{if(look?.[0]!==e.pointerId)return;yaw=look[3]-(e.clientX-look[1])*.008;tilt=clamp(look[4]+(e.clientY-look[2])*.006,.08,PI/2);if(!playing)picture()};c.onpointerup=c.onpointercancel=c.onlostpointercapture=()=>{look=null};
  c.onkeydown=e=>{const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(!d)return;e.preventDefault();yaw-=.1*d[0];tilt=clamp(tilt-.08*d[1],.08,PI/2);picture()};controls();
  const HBAR=D.set.hbar,ends=q=>q.spin.at(-1)/q.spin[0];
  for(const [m,r] of D.set.spun.runs){const q=run(m,r),n=q.turned.length-1;fill("KeepRunRows",[m?`once in ${often(m)}`:"not at all",`once in ${often(r)}`,`once in ${often((q.turned[n]-q.turned[n-6])/6)}`,num(100*ends(q),0)+"%"])}
  for(const m of ["0.4","0.8"]){const q=D.rest[m],last=q.findLast(v=>v.rate<+m);fill("KeepRestRows",[`once in ${often(+m)}`,num(D.most[m],2),num(200*D.most[m]/HBAR,0)+"%",num(+m*last.radius,1),num(100*(1-q[0].energy/last.energy),0)+"%"])}
  put("Long",num(100*D.long.spin.at(-1)/D.long.spin[0],0)+"%");put("LongTurns",num(D.long.turned.at(-1)/TAU,1));put("LongTime",String(D.set.long.time));put("DoubleFell",String(D.double.fell));put("DoubleOnce",often(D.double.rate))
 }
 function show(part){(looks[part]??looks.held)()}
 return {draw,tick,start(){if(!s)first()},setup,show,scene,Ring}
})();
