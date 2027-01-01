// --- Inside a flash of light ---
const flashData=/*FLASH*/;
const glints=(()=>{
 const D=flashData,S=D.set,{sideways,share,pairs,wider,curve,off,Swarm,halves}=FlashWorld,{min,max,abs,round,floor,hypot,sin,cos,exp,log,log10,PI}=Math,TAU=2*PI,clamp=(v,a,b)=>max(a,min(b,v)),FAINT="#cfe0ea",GOLD="255,215,106",WARM="255,170,84",COLD="104,176,255",PM=strengthData.set.pm;
 const el=k=>$("Flash"+k),put=(k,v)=>{const e=el(k);if(e.textContent!==v)e.textContent=v},value=k=>+el(k).value,pressed=(box,k)=>[...el(box).children].forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.k===String(k))));
 const night=(g,W,H)=>{const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H)},say=(g,t,x,y,align="center",size=12,color=FAINT)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=align;g.fillStyle=color;g.fillText(t,x,y)},dot=(g,x,y,r,color)=>{g.fillStyle=color;g.beginPath();g.arc(x,y,r,0,TAU);g.fill()};
 const part=(v,d=v<.001?3:v<.1?2:0)=>num(100*v,d)+"%";

 // --- Along with the flash ---------------------------------------------------------------------------------
 // Seen from the flash, the light stands still and the aether rushes by. Lengths across are next to ħ/mc.
 const LONG=9,ACROSS=1.35,FIELD=2.3,seed=(()=>{let s=23;return ()=>(s=(s*16807)%2147483647)/2147483647})(),DUST=Array.from({length:120},()=>[2*seed()-1,TAU*seed(),2.6+3.4*seed()]);
 let way=1,yaw=.62,tilt=.26,clock=0;const swarm=new Swarm(),finest=()=>10**-value("Fine"),many=(d=finest())=>round(15*log(4/d));
 const field=(x,k)=>{const f=FIELD*exp(-((x/(.52*LONG))**2)),a=1.5*x;return k?[f*cos(a),k*f*sin(a)]:[0,f*cos(a)]};
 function fly(g,W,H,{turn=yaw,lean=tilt,of=swarm,k=way,t=clock,plain=false,small=.02,Y=H*.5}={}){
  night(g,W,H);const a=cos(turn),b=sin(turn),c=cos(lean),d=sin(lean),scale=min(W/(2*LONG*a+2*b),H/(plain?6.6:7.4)),X=W/2,at=(x,y,z)=>{const u=b*x-a*y,q=1/(1+u*c/34);return [X+(a*x+b*y)*scale*q,Y+(u*d-z*c)*scale*q,-u]},items=[];
  for(const [x,r,far] of DUST){const p=(((x*1.4*LONG-t*7)%(2.8*LONG))+4.2*LONG)%(2.8*LONG)-1.4*LONG,y=far*cos(r),z=far*sin(r),q=at(p,y,z),e=at(p+.55,y,z);line(g,[q,e],`rgba(150,185,215,${plain?.22:.3})`,1)}
  // The light's field, as a band from the middle out to its tip
  const N=150,tips=[];for(let i=0;i<=N;i++){const x=-LONG+2*LONG*i/N,[y,z]=field(x,k);tips.push([at(x,0,0),at(x,y,z)])}
  for(let i=0;i<N;i++){const [p,q]=tips[i],[r,s]=tips[i+1];items.push([(q[2]+s[2])/2,()=>{g.fillStyle=`rgba(${GOLD},.13)`;g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(q[0],q[1]);g.lineTo(s[0],s[1]);g.lineTo(r[0],r[1]);g.closePath();g.fill();line(g,[q,s],`rgba(${GOLD},${clamp(.6+.12*q[2],.25,.95)})`,2)}])}
  line(g,[at(-LONG*1.05,0,0),at(LONG*1.05,0,0)],"rgba(207,224,234,.35)",1);
  // The pairs: the path each half took, and where it is now
  for(const p of of.all){
   const x=p.x*LONG*.82,[e,q]=halves(p),fade=min(1,6*sin(PI*p.age/p.life)),r=max(small*scale,1.5);for(const [h,rgb,j] of [[e,COLD,0],[q,WARM,1]]){
    const m=at(x,h[0]*ACROSS,h[1]*ACROSS),size=clamp(r*(1+1.2*p.wide),1.5,plain?4.2:6);items.push([m[2]+.02,()=>{
     const old=[];for(let i=0;i<=10;i++){const s=halves({...p,age:max(0,p.age-.055*p.life*i)})[j];old.push(at(x,s[0]*ACROSS,s[1]*ACROSS))}for(let i=0;i<10;i++)line(g,[old[i],old[i+1]],`rgba(${rgb},${fade*(.7-.065*i)})`,plain?1.1:1.7);
     const l=g.createRadialGradient(m[0],m[1],0,m[0],m[1],3*size);l.addColorStop(0,`rgba(${rgb},${.55*fade})`);l.addColorStop(1,`rgba(${rgb},0)`);dot(g,m[0],m[1],3*size,l);dot(g,m[0],m[1],size,`rgba(${rgb},${fade})`)}])}
   const [m,n]=[at(x,e[0]*ACROSS,e[1]*ACROSS),at(x,q[0]*ACROSS,q[1]*ACROSS)];items.push([(m[2]+n[2])/2,()=>line(g,[m,n],`rgba(255,255,255,${.28*fade})`,1)])
  }
  if(!plain)for(let i=0;i<40;i+=2){const [p,q]=[i,i+1].map(j=>at(0,.5*ACROSS*cos(TAU*j/40),.5*ACROSS*sin(TAU*j/40)));items.push([(p[2]+q[2])/2,()=>line(g,[p,q],"rgba(255,255,255,.85)",1.6)])}
  items.sort((p,q)=>p[0]-q[0]).forEach(q=>q[1]());if(plain)return;
  g.fillStyle="rgba(5,14,24,.62)";g.fillRect(6,6,140,73);dot(g,17,17,4.5,`rgb(${COLD})`);say(g,"electron",27,21,"left",11);dot(g,17,34,4.5,`rgb(${WARM})`);say(g,"positron",27,38,"left",11);line(g,[[12,51],[22,51]],`rgb(${GOLD})`,3);say(g,"the light’s field",27,55,"left",11);line(g,[[12,68],[22,68]],"#fff",1.6,[3,2]);say(g,"Williamson’s loop",27,72,"left",11);
  // A measure: as wide as Williamson's loop
  const l=ACROSS*scale,x=W-14;line(g,[[x-l,H-16],[x,H-16]],FAINT,2);for(const q of [x-l,x])line(g,[[q,H-20],[q,H-12]],FAINT,2);say(g,`${num(PM,2)} pm across`,x,H-26,"right",11)
 }
 const width=v=>{const p=v*PM;return p>=.0995?num(p,2)+" pm":p>=.00995?num(p,3)+" pm":num(1000*p,1)+" fm"};
 function flyWords(){
  const d=finest(),[share,round]=wider(d);pressed("Way",way);put("FineOut",width(d));put("Part",part(share));put("Far",num(PM,2)+" pm");
  put("FlySay",(way?`This light turns to the ${way>0?"right":"left"}. In ${num(100*round,0)} of 100 of its pairs the two halves go round each other to the ${way>0?"right":"left"} as well.`+` In the rest both spins turn with the light, and these just open and close.`:`This light swings up and down. That is right and left at once, so its pairs don’t go round. They open along a line and close again, and ${num(50+100*round/PI/2,0)} of 100 open more across the swing than along it.`)+` The half that has more of the energy stays nearer to the middle. ${d>.3?"Look more finely, and you see many more.":"Each time you look twice as finely, just as many come on top."}`)
 }
 function widePlot(){
  const [g,W,H]=fit(el("Wide")),a=axes(g,W,H,{x0:-2.55,x1:.75,y0:0,y1:1.2,yt:[0,.5,1],yf:v=>v?num(100*v,0)+"%":"none",xt:[-2,-1,0].map(q=>q-log10(PM)),xf:v=>num(10**(v+log10(PM)),2)+" pm",xl:"How wide they open"}),top=sideways(.004),pts=Array.from({length:133},(_,i)=>{const q=-2.55+i*.025;return [q,sideways(10**q)/top]}),from=log10(finest());
  const seen=pts.filter(q=>q[0]>=from);g.fillStyle=css("--sea");g.globalAlpha=.28;g.beginPath();g.moveTo(a.x(seen[0][0]),a.y(0));seen.forEach(q=>g.lineTo(a.x(q[0]),a.y(q[1])));g.lineTo(a.x(seen.at(-1)[0]),a.y(0));g.fill();g.globalAlpha=1;line(g,pts.map(q=>[a.x(q[0]),a.y(q[1])]),css("--sea"),2.8);
  const x=a.x(0);line(g,[[x,a.T],[x,a.bottom]],css("--amber"),1.8,[4,4]);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="right";g.fillText("Williamson’s loop",x-6,a.T+11);g.textAlign="left";g.fillText("pairs, each step",a.L+6,a.T+11)
 }
 function flyDraw(){const [g,W,H]=fit(el("Fly"));fly(g,W,H)}
 function flyAll(){swarm.fill(many(),finest(),way);flyDraw();flyWords();widePlot()}
 function pick(k){way=+k;swarm.all=[];flyAll();go()}

 // --- What was read ----------------------------------------------------------------------------------------
 let sharp=0;const heavy=()=>value("Weigh")/1000,NAMES=["a soft hit","a sharper one","the sharpest"];
 const lines=(w=heavy())=>[0,1,2].map(k=>curve(D,k,w));
 function heldAll(){
  const w=heavy(),all=lines(w),far=off(D,all),[q,rows]=S.read.held[sharp],[g,W,H]=fit(el("Held")),top=[.85,1.15,1.75][sharp],a=axes(g,W,H,{x0:0,x1:1,y0:0,y1:top,yt:sharp===2?[0,.5,1,1.5]:[0,.25,.5,.75,1].filter(v=>v<top),yf:v=>num(v,v?v%.5?2:1:0),xt:[0,.25,.5,.75,1],xf:v=>num(100*v,0)+"%",xl:"Share of the light’s energy that the one that was hit had"}),pts=f=>S.shares.map((u,i)=>[a.x(u),a.y(f(u,i))]).filter(p=>p[1]>=a.T);
  pressed("Sharp",sharp);line(g,pts((u,i)=>all[sharp][i]/share(u)),css("--sub"),1.7,[5,4]);line(g,pts((u,i)=>all[sharp][i]),css("--sea"),2.8);
  for(const [p,r,v,s1,s2] of rows){const x=a.x((p+r)/2),e=hypot(s1,s2);line(g,[[a.x(p),a.y(v)],[a.x(r),a.y(v)]],css("--amber"),2);line(g,[[x,a.y(v-e)],[x,a.y(min(top,v+e))]],css("--amber"),2);dot(g,x,a.y(v),4,css("--amber"))}
  g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="left";g.fillText("how much was found",a.L+8,a.T+10);
  const flat=off(D,all.map(l=>l.map((v,i)=>v/share(S.shares[i])))),count=S.read.held.reduce((n,r)=>n+r[1].length,0);
  put("WeighOut",num(1000*w,0)+" MeV");put("Off",num(far,0));put("OffNote",`about ${count} is what chance does`);
  put("HeldSay",(abs(1000*w-105.7)<1.5?"This is what a real muon weighs, and the line runs through the readings.":far<D.fit[3]+1?"That fits as well as anything can.":far<D.fit[3]+9?"That is still possible, but it doesn’t fit so well.":w<.05?"Muons this light would be found more often than they were. That doesn’t fit.":w<D.fit[0]?"A bit too light. The line doesn’t fit the readings well.":"Muons this heavy would be found less often than they were. That doesn’t fit.")+` If the two shared the energy evenly, as on a row, it would be off by ${num(flat,0)}.`)
 }
 function sharePlot(){
  const [g,W,H]=fit(el("Share")),a=axes(g,W,H,{x0:0,x1:1,y0:0,y1:1.75,yt:[0,.5,1,1.5],yf:v=>num(v,1)+" ×",xt:[0,.25,.5,.75,1],xf:v=>num(100*v,0)+"%",xl:"Share of the energy that one of the two gets"}),pts=f=>Array.from({length:81},(_,i)=>[a.x(i/80),a.y(f(i/80))]);
  line(g,pts(()=>1),css("--sub"),1.7,[5,4]);line(g,pts(u=>1.5*u*u),css("--lilac"),1.6);line(g,pts(u=>1.5*(1-u)**2),css("--blue"),1.6);line(g,pts(share),css("--sea"),2.8);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="center";g.fillText("in full space",a.x(.5),a.y(.63));g.fillText("on a row",a.x(.5),a.y(1.06));g.fillStyle=css("--blue");g.textAlign="left";g.fillText("spins against the light",a.x(.09),a.y(1.52));g.fillStyle=css("--lilac");g.textAlign="right";g.fillText("spins with it",a.x(.91),a.y(1.52))
 }

 // --- How much of it is pairs ------------------------------------------------------------------------------
 const T=strengthData,LINES=[["electrons","--lilac"],["light","--blue"],["all","--sea"],["both","--amber"]],deep=(v=value("Deep"))=>v>=100?T.set.planck:exp(v/100*log(T.set.planck)),up=v=>String(v).replace(/-/,"⁻").replace(/\d/g,d=>"⁰¹²³⁴⁵⁶⁷⁸⁹"[d]);
 const length=v=>{const m=v*PM*1e-12,k=floor(log10(m)+1e-9);return abs(v/T.set.planck-1)<.01?"Planck’s length":m>=1e-13?num(m*1e12,2)+" pm":m>=1e-15?num(m*1e15,m>=1e-14?0:1)+" fm":m>=1e-18?num(m*1e18,m>=1e-17?0:1)+" am":`${num(m/10**k,0)} × 10${up(k)} m`},of=(k,d)=>d===T.set.planck?T.ends[k]*S.alpha:StrengthWorld.kinds(T,d,k)*S.alpha;
 function allAll(){
  const d=deep(),far=-log10(T.set.planck),[g,W,H]=fit(el("All")),a=axes(g,W,H,{x0:0,x1:far*1.02,y0:0,y1:1.08,yt:[0,.25,.5,.75,1],yf:v=>num(100*v,0)+"%",xt:[0,5,10],xf:v=>["0.4 pm","4 am","4 × 10⁻²³ m"][v/5],xl:"How finely you look"}),x=a.x(-log10(d)),seen=log10(1.93e5/T.set.electron*1e3);
  g.fillStyle=css("--line");g.globalAlpha=.45;g.fillRect(a.L,a.T,a.x(seen)-a.L,a.bottom-a.T);g.globalAlpha=1;g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="left";g.fillText("within reach of",a.L+6,a.y(.9));g.fillText("instruments",a.L+6,a.y(.9)+13);g.textAlign="center";g.fillText("nothing but pairs",a.x(far*.6),a.y(1)-5);line(g,[[a.L,a.y(1)],[a.right,a.y(1)]],css("--ink"),1.4,[5,4]);
  for(const [k,color] of LINES)line(g,T.lengths.map((l,i)=>[-log10(l),T.sums[k][i]*S.alpha]).filter(q=>q[0]<=far).concat([[far,T.ends[k]*S.alpha]]).map(q=>[a.x(q[0]),a.y(q[1])]),css(color),k==="all"||k==="both"?2.8:1.7);
  line(g,[[x,a.T],[x,a.bottom]],css("--sub"),1.2,[3,3]);for(const [k,color] of LINES.slice(2))dot(g,x,a.y(of(k,d)),6,css(color));
  put("DeepOut",length(d));put("Counted",part(of("all",d),of("all",d)<.1?1:0));put("Both",part(of("both",d),of("both",d)<.1?1:0));
  put("AllSay",d>.3?"So coarsely, you see hardly any pairs. The flash looks like light and nothing else.":d>1e-6?"This finely, pairs begin to show. That is about as far as instruments go. Nearly all of the flash still looks like bare light.":d>T.set.planck?"No instrument sees this finely. If the pairs go on as they began, they make up more and more of the flash.":"At the finest that makes sense, about half of a flash is pairs of a kind that was counted. With Fleming’s heavy family it would be more than four fifths. For all of it, something is still missing.")
 }

 // --- The numbers ------------------------------------------------------------------------------------------
 function numbers(){
  const link=(u,t)=>`<a href="${u}" target="_blank" rel="noopener">${t}</a>`,[best,down,upward]=D.fit.map(v=>1000*v),rows=S.read.held;
  put("Best",num(best,0)+" MeV");put("BestNote",`+${num(upward,0)} −${num(down,0)}; a free muon: 105.7`);put("Fit",`${num(best,0)} (+${num(upward,0)} −${num(down,0)}) MeV`);put("Count",num(rows.reduce((n,r)=>n+r[1].length,0),0));put("None",num(off(D,lines(0)),0));put("Real",num(D.off,0));put("Seen",part(pairs(rows[2][0]**.5/2/S.muon),1));
  el("Numbers").innerHTML=`ħ and light speed are 1. A pair in which one half has the share u of the energy, and a push k to the side, is found (u² + (1 − u)²)k² + m² times over (k² + m²)², times 1/137 and 1/2π². We counted that with Dirac’s waves too, and it agrees. The first part has the two spins against each other, and the two go round. The part with m² has both spins the same way, and there they don’t go round. What OPAL read is called F₂ over α, and it is a share u times how often it is found. The hits had ${rows.map(r=>num(r[0],r[0]%1?1:0)).join(", ")} GeV² on average, and the light was off from being free by ${num(S.read.near,2)} GeV², which makes the pairs up to 1.4 times rarer. We worked out the whole encounter for that. How far off we are is added up in squares of the errors, over all three kinds of hits. OPAL’s errors aren’t quite independent of each other, and we took them as if they were. ${link("https://arxiv.org/abs/hep-ex/9912049","Richard Nisius")} weighed the muons in light in the same way, from the first ten readings alone, and got 113 (+14 −17) MeV. What Fleming says is from <em>Goodbye Quarks</em>, chapter 15.`
 }

 // --- Hands on ---------------------------------------------------------------------------------------------
 const visible=e=>{const r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.width>0};
 const go=()=>{if(!calm()&&!playing)toggle()};
 function setup(){
  numbers();for(const b of el("Way").children)b.onclick=()=>pick(b.dataset.k);for(const b of el("Sharp").children)b.onclick=()=>{sharp=+b.dataset.k;heldAll()};
  const soon=f=>{let due=0;return ()=>{cancelAnimationFrame(due);due=requestAnimationFrame(f)}};let cut=finest();
  // If finer ones may come in, all are drawn anew, or there would be too many wide ones
  el("Fine").oninput=soon(()=>{const d=finest();swarm.all=d<cut?[]:swarm.all.filter(p=>p.wide>=d);cut=d;flyAll()});el("Weigh").oninput=soon(heldAll);el("Deep").oninput=soon(allAll);
  const s=el("Fly"),turn=(a,b)=>{yaw=clamp(a,-1.45,1.45);tilt=clamp(b,-1.2,1.2);flyDraw()};let from=null;
  s.onpointerdown=e=>{s.setPointerCapture(e.pointerId);from=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};s.onpointermove=e=>{if(from?.[0]===e.pointerId)turn(from[3]-(e.clientX-from[1])*.006,from[4]+(e.clientY-from[2])*.006)};s.onpointerup=s.onpointercancel=s.onlostpointercapture=()=>{from=null};
  s.onkeydown=e=>{const d={ArrowLeft:[1,0],ArrowRight:[-1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(d){e.preventDefault();turn(yaw+.1*d[0],tilt+.08*d[1])}};
  const wake=new IntersectionObserver(q=>{if(playing||halted||calm()||!active&&root.hidden||!q.some(e=>e.isIntersecting))return;toggle()});wake.observe(s)
 }
 function tick(dt){if(!visible(el("Fly")))return false;clock+=dt;swarm.advance(dt,finest(),way);flyDraw();return true}
 function show(part){
  const k={right:1,left:-1,straight:0}[part];if(k!==undefined){pick(k);el("Fly").scrollIntoView({block:"center"})}
  const at={seen:"Held",all:"All"}[part];if(at)el(at).scrollIntoView({block:"center"});if(part==="weigh"){el("Weigh").value=0;heldAll();el("Held").scrollIntoView({block:"center"})}
 }
 let few=null,last=0;
 function card(g,W,H,s){few??=new Swarm(5).fill(26,.12,1);few.advance(clamp(s-last,0,.1),.12,1);last=s;fly(g,W,H,{turn:.62,lean:.26,of:few,k:1,t:s,plain:true})}
 return {data:D,card,draw(){flyAll();heldAll();sharePlot();allAll()},tick,setup,show}
})();
