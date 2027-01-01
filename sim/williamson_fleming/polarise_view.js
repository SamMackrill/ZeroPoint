// --- What polarises the aether? ---
const polariseData=/*POLARISE*/;
const looseData=/*LOOSE*/;
const polar=(()=>{
 const D=polariseData,LD=looseData,S=D.set,{Still,Flat}=PolariseWorld,{min,max,abs,round,floor,hypot,sin,cos,sqrt,PI,random}=Math,clamp=(v,a,b)=>max(a,min(b,v)),TAU=2*PI,AT=Object.fromEntries(S.rows.map((k,i)=>[k,i])),LEAN=.32,LOOK=.6,WIDE=4.75;
 const el=k=>$("Polarise"+k),put=(k,v)=>{const e=el(k);if(e.textContent!==v)e.textContent=v},percent=(v,d=0)=>num(100*v,d).replace(/^−(?=0(\.0*)?$)/,"")+"%";
 const FIRMS=[.1,.13,.18,.25,.35,.5,.7,1,1.4],LIGHT=.299792458,SLOW=10;           // light goes so many pm in a zeptosecond, and we show so many zeptoseconds in a second
 let kind="minus",yaw=LOOK,tilt=LEAN,look=null;

 // --- The electron, live -------------------------------------------------------------------------------
 const usual=new Still({pull:D.still.pull,firm:D.still.firm,n:D.still.n,reach:D.still.reach,rate:D.still.rate,x:D.still.rows.flatMap((q,i)=>{const r=(i+1)*D.still.reach/D.still.n;return [q[0],q[1],q[2]*r,q[3]*r]})});
 /** One to draw, with specks and a clock of its own. If nothing holds it, we draw `like`, the last one that held. */
 const one=(still,strong=1,like=still,clock=0)=>{const is=still.report();return {still,is,strong,clock,like,here:still.held||still.settled&&is.pm<3,table:null,motes:null}};
 let now=one(usual);const card_=one(usual);
 function solve(){
  const o={pull:+el("Pull").value,firm:FIRMS[+el("Firm").value],charge:+el("Charge").value},still=o.pull===usual.pull&&o.firm===usual.firm&&o.charge===1?usual:new Still({...o,like:now.like});
  now=one(still,o.charge,still.held?still:now.like,now.clock)
 }
 /** What the picture needs, at every fortieth of a pm */
 function by(r,w=now){
  let {table}=w;if(!table){const s=w.here?w.still:w.like,q=s===w.still?w.is:s.report();table=w.table=Array.from({length:240},(_,i)=>s.at(i/40/q.unit,q.inside));table.most=max(...table.map(p=>p.much))}
  const f=min(238.99,r*40),i=f|0,b=f-i,p=table[i],q=table[i+1];return {much:(p.much*(1-b)+q.much*b)/table.most,runs:p.runs*(1-b)+q.runs*b,agree:p.agree*(1-b)+q.agree*b,inside:p.inside*(1-b)+q.inside*b}
 }
 /** Places spread evenly in a ball */
 const ball=(many,wide,up=.7548776662,round_=.5698402910)=>Array.from({length:many},(_,i)=>{const h=(i*up)%1*2-1,a=(i*round_)%1*TAU,r=((i+.5)/many)**(1/3)*wide,q=sqrt(1-h*h);return [r*q*cos(a),r*q*sin(a),r*h]});
 const CLOUD=ball(700,3.7),PAIRS=ball(300,WIDE-.1,.8191725134,.6710436067).map((x,i)=>({x,r:hypot(...x),a:[0,1,2].map(k=>[.21+.17*((i*7+k*3)%5),i*1.7+k*2.1,.13+.11*((i*5+k)%4),i*2.9+k])})),HANDS=ball(14,1.35,.6180339887,.4142135624);
 const glow=document.createElement("canvas");glow.width=glow.height=64;{const g=glow.getContext("2d"),q=g.createRadialGradient(32,32,0,32,32,32);q.addColorStop(0,"rgba(90,205,255,.9)");q.addColorStop(.5,"rgba(60,160,255,.33)");q.addColorStop(1,"rgba(40,120,255,0)");g.fillStyle=q;g.fillRect(0,0,64,64)}
 /** Specks that go round with the wave: how far out, how far up, where round, and which way (for one that only swings) */
 function sprinkle(w){const motes=w.motes=[];for(let i=0;motes.length<70&&i<4000;i++){const h=2*random()-1,r=.15+3.4*random()**.7,p=by(r,w);if(random()<p.much*r*r*1.6+.02)motes.push({r,h,a:TAU*random(),way:motes.length%2?-1:1})}}
 function forward(dt,w=now,which=kind){w.clock+=dt;if(!w.motes)sprinkle(w);for(const m of w.motes)m.a+=(which==="swing"?m.way:1)*by(m.r,w).runs*LIGHT*SLOW*dt/m.r}
 function scene(g,W,H,{plain=false,turn=yaw,lean=tilt,which=kind,count=+el("Ball").value,w=now}={}){
  if(!w.motes)sprinkle(w);const {motes,clock,strong,is}=w,k=min(W,H/.95)/2/(plain?3.5:WIDE),a=cos(turn),b=sin(turn),c=cos(lean),d=sin(lean),at=([x,y,z])=>{const q=a*y-b*x;return [W/2+(a*x+b*y)*k,H/2-(z*c+q*d)*k,z*d-q*c]};
  const back=g.createRadialGradient(W/2,H*.45,10,W/2,H/2,W*.7);back.addColorStop(0,"#0b2135");back.addColorStop(1,"#040b15");g.fillStyle=back;g.fillRect(0,0,W,H);
  const sign=which==="minus"?-1:which==="plus"?1:0,items=[],free=!w.here,turned=clock*SLOW*is.rate*LIGHT/is.unit;
  g.globalCompositeOperation="lighter";const px=k*(free?2.6:1.5);for(const x of CLOUD){const m=free?.05:by(hypot(...x),w).much;if(m<.004)continue;const p=at(free?x.map(v=>v*1.3):x);g.globalAlpha=min(1,.3*sqrt(m));g.drawImage(glow,p[0]-px/2,p[1]-px/2,px,px)}g.globalAlpha=1;g.globalCompositeOperation="source-over";
  // The pairs. Each points its own way, and the field turns it towards the way that it goes itself.
  const long=plain?.22:.17;
  for(const q of PAIRS){const p=by(q.r,w),f=free?0:sign*min(7,26*sqrt(strong)*p.inside/q.r**2),wild=1+1.5*(1-clamp(p.agree,0,1)),v=q.a.map(([w1,s,W2,s2],i)=>wild*(sin(w1*clock+s)+sin(W2*clock+s2))*.7+f*q.x[i]/q.r),n=hypot(...v)||1,mid=at(q.x),ends=[-1,1].map(e=>at(q.x.map((x,i)=>x+e*long*v[i]/n))),near=clamp(.62+mid[2]*.09,.22,1);
   items.push([mid[2],()=>{g.lineCap="round";g.lineWidth=max(1.6,.055*k)*(.7+.3*near);["118,186,255","255,128,108"].forEach((s,e)=>{g.strokeStyle=`rgba(${s},${near})`;g.beginPath();g.moveTo(mid[0],mid[1]);g.lineTo(ends[e][0],ends[e][1]);g.stroke()})}])}
  if(!free){
   for(const m of motes){const q=sqrt(1-m.h*m.h)*m.r,way=which==="swing"?m.way:1,p=by(m.r,w),tail=clamp(p.runs*1.1/m.r,.05,1.1),lit=min(1,.25+sqrt(p.much)),e=at([q*cos(m.a),q*sin(m.a),m.r*m.h]);items.push([e[2]+.05,()=>{g.strokeStyle=g.fillStyle=`rgba(255,222,130,${.9*lit*clamp(.7+.15*e[2],.3,1)})`;g.lineWidth=max(1.2,.035*k);g.beginPath();for(let i=0;i<=8;i++){const b=m.a-way*tail*(1-i/8),p=at([q*cos(b),q*sin(b),m.r*m.h]);if(i)g.lineTo(p[0],p[1]);else g.moveTo(p[0],p[1])}g.stroke();g.beginPath();g.arc(e[0],e[1],max(1.3,.04*k),0,TAU);g.fill()}])}
   // Little hands that show how the wave turns: all together, one way for an electron and the other way for its opposite
   for(const x of HANDS){const p=at(x),b=which==="swing"?PI/2+1.2*sin(turned):sign*turned,l=.17*k;items.push([p[2]+.2,()=>{g.strokeStyle="rgba(235,250,255,.95)";g.lineWidth=max(1.4,.03*k);g.globalAlpha=.35;g.beginPath();g.arc(p[0],p[1],l,0,TAU);g.stroke();g.globalAlpha=1;g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(p[0]+l*cos(b),p[1]-l*sin(b));g.stroke()}])}
   const o=at([0,0,-1.9]),e=at([0,0,2.7]),l=hypot(e[0]-o[0],e[1]-o[1])||1,u=[(e[0]-o[0])/l,(e[1]-o[1])/l],h=min(.34*k,.3*l);items.push([.1,()=>{g.strokeStyle=g.fillStyle="#fff";g.lineCap="butt";g.lineWidth=max(2.5,.07*k);g.beginPath();g.moveTo(o[0],o[1]);g.lineTo(e[0]-u[0]*h*.8,e[1]-u[1]*h*.8);g.stroke();g.beginPath();g.moveTo(e[0],e[1]);g.lineTo(e[0]-u[0]*h-u[1]*h*.42,e[1]-u[1]*h+u[0]*h*.42);g.lineTo(e[0]-u[0]*h+u[1]*h*.42,e[1]-u[1]*h-u[0]*h*.42);g.closePath();g.fill()}])
  }
  items.sort((p,q)=>p[0]-q[0]).forEach(i=>i[1]());
  if(plain)return;
  if(!free){g.setLineDash([6,5]);g.strokeStyle="rgba(80,229,211,.95)";g.lineWidth=1.8;g.beginPath();g.arc(W/2,H/2,count*k,0,TAU);g.stroke();g.setLineDash([]);const s=sign&&strong?`${percent(by(count,w).inside)} of the charge is inside`:"no charge";g.font="600 13px system-ui,sans-serif";g.textAlign="center";const wide=g.measureText(s).width,y=clamp(H/2+count*k+17,20,H-10);g.fillStyle="rgba(4,11,21,.8)";g.fillRect(W/2-wide/2-6,y-13,wide+12,19);g.fillStyle="#7ff0e0";g.fillText(s,W/2,y+1)}
  g.strokeStyle=g.fillStyle="#cfe0ea";g.lineWidth=2;g.beginPath();g.moveTo(16,20);g.lineTo(16+k,20);g.stroke();g.font="600 11px system-ui,sans-serif";g.textAlign="center";g.fillText("1 pm",16+k/2,36)
 }
 function words(){
  const {still,is,here,strong}=now,barely=here&&!still.held,tight=here&&is.least<TIGHT;let far=.2;while(far<5.9&&by(far).inside<.99)far+=.05;
  put("Left",here?num(is.pm,2)+" pm":"–");put("Right",!here?"–":kind==="swing"||!strong?"0":num(is.g,2));
  put("Say",!still.held?(barely?"With these rules it holds together, but it would weigh less if it ran free. So it may last for a while, but not for good. Make its charge weaker, or let the wave and the pairs act on each other more strongly.":"With these rules nothing holds the wave. It spreads out and is gone. Let the wave and the pairs act on each other more strongly, or let the pairs agree less firmly."):
   kind==="swing"?"This wave only swings, so it is as much an electron as a positron. The wheels feel no turn, and the pairs don’t line up. It has no charge, and it isn’t a magnet. That is what Dirac’s theory says. We haven’t made a run of it, so we don’t know whether it would last.":
   !strong?"In an aether where a wave can’t wind the wheels, it has no charge. It holds itself all the same.":
   `Everywhere in it the wave turns the same way, ${kind==="minus"?"so the pairs outside turn their plus ends towards it. That is a minus charge":"so the pairs outside turn their minus ends towards it. That is a plus charge"}. It sits in the very middle, because it is the wave. All but 1% of it lies within ${num(far,1)} pm. Further out, you could hardly tell it from a point.${kind==="plus"?" This is the electron’s mirror image. We took that from Dirac, and haven’t made a run of it.":""}${strong!==1?` With ${num(strong,1).replace(/\.0$/,"")} times an electron’s charge it pushes itself apart ${strong>1?"more, and so it is bigger":"less, and so it is a hair smaller"}.`:""}${tight?" But it is held too tightly to last. The pairs in its middle have turned over, and in our long runs all like that gave their energy away.":""}`);
  for(const [k,v] of [["Pull",num(+el("Pull").value,2)],["Firm",num(FIRMS[+el("Firm").value],2)],["Charge","× "+num(strong,1)],["Ball",num(+el("Ball").value,1)+" pm"]])put(k+"Out",v);
  for(const [k,n] of [["minus","Minus"],["plus","Plus"],["swing","Swing"]])el(n).setAttribute("aria-pressed",String(k===kind))
 }
 function graph(){
  const [g,W,H]=fit(el("Line")),a=axes(g,W,H,{x0:0,x1:5,y0:0,y1:1.05,yt:[0,.25,.5,.75,1],yf:v=>percent(v),xt:[0,1,2,3,4,5],xl:"Distance from the middle, pm"});if(!now.here)return;const xs=Array.from({length:101},(_,i)=>i/20),R=+el("Ball").value;
  g.save();g.beginPath();g.rect(a.L,a.T,a.right-a.L,a.bottom-a.T);g.clip();line(g,xs.map(r=>[a.x(r),a.y(by(r).agree)]),css("--lilac"),2);line(g,xs.map(r=>[a.x(r),a.y(by(r).inside)]),css("--sea"),3);line(g,[[a.x(R),a.T],[a.x(R),a.bottom]],css("--sub"),1.2,[5,4]);g.restore();g.fillStyle=css("--sea");g.beginPath();g.arc(a.x(R),a.y(by(R).inside),5,0,TAU);g.fill()
 }

 // --- The flat world, live -----------------------------------------------------------------------------
 const NX=150,NY=96,HOME=[NX/2,NY/2];let wheels=false,grab=null;
 const flat=new Flat({nx:NX,ny:NY});flat.minus=flat.add(-1,...HOME);flat.plus=flat.add(1,...HOME);
 const room=(W,H)=>{const k=max(W/(NX-22),H/(NY-22));return {k,x:v=>W/2+(v-HOME[0])*k,y:v=>H/2-(v-HOME[1])*k,X:p=>HOME[0]+(p-W/2)/k,Y:p=>HOME[1]-(p-H/2)/k}};
 // Where the wheels are turning, as a small picture that the browser blows up
 const GW=NX/3,GH=NY/3,lamp=Object.assign(document.createElement("canvas"),{width:GW,height:GH}).getContext("2d"),dim=lamp.createImageData(GW,GH);
 function sheet(g,W,H,{plain=false}={}){
  const {k,x,y,X,Y}=room(W,H),gap=plain?8:6,{minus:m,plus:p}=flat;g.fillStyle="#06131f";g.fillRect(0,0,W,H);
  const i0=max(4,floor(X(0)/gap)*gap),i1=min(NX-4,X(W)+gap),j0=max(4,floor(Y(H)/gap)*gap),j1=min(NY-4,Y(0)+gap);
  {const {data}=dim;for(let j=0;j<GH;j++)for(let i=0;i<GW;i++){const v=flat.at(3*i+1,NY-2-3*j)[2],n=4*(j*GW+i);data[n]=v>0?255:150;data[n+1]=v>0?190:120;data[n+2]=v>0?90:255;data[n+3]=120*clamp(abs(v)*80-.04,0,1)}lamp.putImageData(dim,0,0);g.imageSmoothingEnabled=true;g.drawImage(lamp.canvas,x(-.5),y(NY-.5),3*GW*k,3*GH*k)}
  g.lineCap="round";const r=gap*k,shown_=wheels&&!plain;
  if(shown_)for(let i=i0;i<i1;i+=gap)for(let j=j0;j<j1;j+=gap)for(const [dx,dy,c] of [[gap/2,0,0],[0,gap/2,1]]){const a=clamp(flat.at(i+dx,j+dy)[c]*60,-3,3),px=x(i+dx),py=y(j+dy),q=r*.22;g.strokeStyle=`rgba(190,215,230,${.35+.6*min(1,abs(a))})`;g.lineWidth=1.3;g.beginPath();g.arc(px,py,q,0,TAU);g.stroke();g.lineWidth=2;g.strokeStyle=abs(a)<.06?"rgba(190,215,230,.6)":a>0?"#ffe08a":"#b9a2ff";g.beginPath();g.moveTo(px,py);g.lineTo(px+q*sin(a),py-q*cos(a));g.stroke()}
  for(let i=i0;i<i1;i+=gap)for(let j=j0;j<j1;j+=gap){const v=flat.at(i,j),n=i*12.9898+j*78.233,w=n+.6*sin(now.clock*(.5+n%7*.12)+n),e=hypot(v[0],v[1]),f=min(9,120*e),ux=cos(w)+f*v[0]/(e||1),uy=sin(w)+f*v[1]/(e||1),l=hypot(ux,uy)||1,q=r*(shown_?.2:.36),cx=ux/l*q,cy=-uy/l*q,on=.38+.62*min(1,f/2);g.lineWidth=max(1.6,r*.12);for(const [s,c] of [[1,"255,128,108"],[-1,"118,186,255"]]){g.strokeStyle=`rgba(${c},${on})`;g.beginPath();g.moveTo(x(i),y(j));g.lineTo(x(i)+s*cx,y(j)+s*cy);g.stroke()}}
  const apart=hypot(m.x-p.x,m.y-p.y),R=13;
  if(!plain){g.setLineDash([6,5]);g.lineWidth=1.8;g.font="600 13px system-ui,sans-serif";g.textAlign="center";
   for(const [c,s,q] of apart>2*R?[[m,"#9fd2ff",R],[p,"#ffb3a4",R]]:[[{x:(m.x+p.x)/2,y:(m.y+p.y)/2},"#cfe0ea",R+apart/2]]){const v=flat.through(c.x,c.y,q),t=(v>.005?"+":"")+num(v,2).replace(/^−(?=0\.00$)/,""),ty=max(16,y(c.y)-q*k-8);g.strokeStyle=s;g.beginPath();g.arc(x(c.x),y(c.y),q*k,0,TAU);g.stroke();g.fillStyle="rgba(4,11,21,.8)";g.fillRect(x(c.x)-24,ty-13,48,18);g.fillStyle=s;g.fillText(t,x(c.x),ty)}
   g.setLineDash([])}
  for(const c of [p,m]){const q=max(9,3.1*k),[one,two]=c.q>0?["#ffb09a","#c23b25"]:["#a9d4ff","#1f62b5"],G=g.createRadialGradient(x(c.x)-q*.3,y(c.y)-q*.35,q*.1,x(c.x),y(c.y),q);G.addColorStop(0,one);G.addColorStop(1,two);g.globalAlpha=apart<3?.75:1;g.fillStyle=G;g.beginPath();g.arc(x(c.x),y(c.y),q,0,TAU);g.fill();g.globalAlpha=1;g.strokeStyle="#fff";g.lineWidth=max(2,q*.18);g.beginPath();g.moveTo(x(c.x)-q*.45,y(c.y));g.lineTo(x(c.x)+q*.45,y(c.y));if(c.q>0){g.moveTo(x(c.x),y(c.y)-q*.45);g.lineTo(x(c.x),y(c.y)+q*.45)}g.stroke()}
 }
 function sheetWords(){const {minus:m,plus:p}=flat,apart=hypot(m.x-p.x,m.y-p.y);put("FlatSay",apart<2?"Now they cancel. A ring round both counts nothing, and the pairs point every which way.":apart<26?"The wheels between them are wound now, and the pairs there line up from the plus to the minus. A ring round both still counts nothing.":"A ring round the minus counts −1, and one round the plus +1, wherever you drag them. Move one quickly, and you see the news of it run out: that is light.")}

 // --- The films ----------------------------------------------------------------------------------------
 const SHOWN={even:"Even",half:"Half",twist:"Twist",apart:"Apart"},reels={},unit=S.pm*D.still.energy,zs=unit/LIGHT;let film="half",t=0,running=false;
 const length=(k=film)=>D.films[k].rows.at(-1)[AT.time],old=toppleData.films.hard,oldZs=toppleData.set.compton*old.start.energy/2/old.spin/LIGHT;
 const reel=(k=film)=>reels[k]??=orbit(D.films[k],S,()=>{if(root.hidden)return;if(k===film&&!running)flow();if(!playing)render()});
 /** A film of the new one */
 function shown(g,W,H,k,u,{plain=false,turn=LOOK,lean=LEAN,near=1.12}={}){return reel(k).scene(g,W,H,u,{plain,turn,lean,near,whole:.5,ball:false,bright:5,pm:plain?0:unit})}
 function movie(){
  const [g,W,H]=fit(el("Film")),f=D.films[film],q=reel().row(t),kept=q[AT.count],spin=hypot(q[AT.jx],q[AT.jy],q[AT.jz]),fast=hypot(q[AT.vx],q[AT.vy],q[AT.vz]),done=t>=length()-1e-6;
  for(const [x,draw,name] of [[0,()=>shown(g,W/2,H,film,t),"The new one"],[W/2,()=>topples.scene(g,W/2,H,"hard",min(old.rows.at(-1)[0],old.rows[old.calm][0]+t*zs/oldZs)),"Our last one"]]){g.save();g.beginPath();g.rect(x,0,W/2,H);g.clip();g.translate(x,0);draw();g.font="600 13px system-ui,sans-serif";g.textAlign="center";g.fillStyle="#cfe0ea";g.fillText(name,W/4,H-14);g.restore()}
  g.strokeStyle="rgba(150,195,225,.35)";g.lineWidth=1;g.beginPath();g.moveTo(W/2,0);g.lineTo(W/2,H);g.stroke();
  put("Kept",percent(kept));put("KeptSay",kept>.985?"and so of its charge":"the rest has run off");put("Spin",num(spin,2));put("SeekOut",num(t*zs,0)+" zs");el("Seek").value=String(round(1000*t/length()));
  put("FilmSay",t<=S.long?`The push brings ${num(f.brings,0)} keV with it.`:film==="even"?`It goes on by itself at ${percent(fast)} of light speed. It has got shorter along the way that it goes, as Einstein says it should. It stays whole, and upright.`:
   film!=="even"&&kept>.97?`${film==="half"?"Only its upper half was pushed":"Its upper half was pushed one way and its lower half the other"}. Now some of the wave runs off.`:
   film==="half"?`Only its upper half was pushed. That has torn off ${percent(1-kept)} of the wave, and as much of its charge. What is left goes on at ${percent(fast)} of light speed, and it is still upright.`:
   film==="twist"?`Its upper half was pushed one way and its lower half the other. That has torn off ${percent(1-kept)} of the wave. What is left stays where it was, and upright.`:
   done?`This twist was too much for it. It took only ${num(f.brings,0)} keV to pull it to pieces. No real electron does that.`:"The twist has torn so much off that the rest can’t hold itself any more.");
  for(const [k,b] of Object.entries(SHOWN))el(b+"Show").setAttribute("aria-pressed",String(k===film))
 }
 const PAINT={even:"--sea",half:"--amber",twist:"--lilac"};
 function counts(){
  const [g,W,H]=fit(el("Counts")),a=axes(g,W,H,{x0:0,x1:480,y0:0,y1:1.05,yt:[0,.25,.5,.75,1],yf:v=>percent(v),xt:[0,100,200,300,400],xl:"Energy that the push brought, keV"});
  g.save();g.beginPath();g.rect(a.L,0,a.right-a.L+8,H);g.clip();for(const [w,c] of Object.entries(PAINT)){const p=[[0,1],...D.pushes.filter(q=>q.way===w).map(q=>[q.brings,q.count])].map(q=>[a.x(q[0]),a.y(q[1])]);line(g,p,css(c),2.4);g.fillStyle=css(c);for(const [x,y] of p.slice(1)){g.beginPath();g.arc(x,y,3.6,0,TAU);g.fill()}}g.restore()
 }

 // --- The rules ----------------------------------------------------------------------------------------
 const TONES=["--lilac","--sea","--amber","--blue","--sub"],firms=[...new Set(D.lines.map(q=>q.firm))],lasts=q=>q.lasts>=399&&q.left>.95;
 // In all of our long runs, an electron lasted if the pairs in its middle hadn't turned over by more than this
 const TIGHT=(min(...D.lines.filter(lasts).map(q=>q.least))+max(...D.lines.filter(q=>!lasts(q)).map(q=>q.least)))/2;
 function map(){
  const [g,W,H]=fit(el("Map")),a=axes(g,W,H,{x0:.6,x1:2.4,y0:1.9,y1:2.9,yt:[2,2.2,2.4,2.6,2.8],yf:v=>num(v,1),xt:[.8,1.2,1.6,2,2.4],xf:v=>num(v,1),xl:"Radius, pm"});
  g.fillStyle=css("--blband");g.fillRect(a.x(1.2),a.T,a.x(1.6)-a.x(1.2),a.bottom-a.T);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="center";g.fillText("Fleming",a.x(1.4),a.T+14);line(g,[[a.L,a.y(2.0023)],[a.right,a.y(2.0023)]],css("--ink"),1.6,[6,4]);g.fillStyle=css("--ink");g.textAlign="right";g.fillText("a real electron’s magnet",a.right-4,a.y(2.0023)+14);
  firms.forEach((f,i)=>{const all=D.lines.filter(q=>q.firm===f),at=q=>[a.x(q.pm),a.y(q.g)],go=all.findIndex(lasts),c=css(TONES[i]);if(go)line(g,all.slice(0,go<0?all.length:go+1).map(at),c,1.4,[3,4]);if(go>=0){line(g,all.slice(go).map(at),c,2.8);g.fillStyle=c;for(const q of all.slice(go)){g.beginPath();g.arc(...at(q),2.8,0,TAU);g.fill()}}});
  // One that only swings, or has no charge, isn’t a magnet at all, so it has no place here
  const {is,strong}=now;if(now.here&&kind!=="swing"&&strong){g.fillStyle=css("--ink");g.beginPath();g.arc(a.x(clamp(is.pm,.6,2.4)),a.y(clamp(is.g,1.9,2.9)),6,0,TAU);g.fill()}
 }
 function numbers(){
  const pm=D.lines.map(q=>q.pm),g=D.lines.map(q=>q.g),most=D.strong.filter(q=>q.pull===S.pull&&q.energy<1).at(-1).charge,free=1/D.still.energy-1,off=D.checks.map(q=>q.count),usual_=D.checks.find(q=>q.name==="usual");
  put("MapSay",`We don’t know how strongly the wave and the pairs act on each other, or how firmly pairs agree. So we tried ${D.lines.length} sets of rules, some twenty times as firm as others. Every electron that held itself was ${num(min(...pm),2)} to ${num(max(...pm),1)} pm in radius, and as a magnet it had a g of ${num(min(...g),1)} to ${num(max(...g),1)}. So its size is no matter of luck. A wave like this that weighs 511 keV can’t be made much smaller.`);
  const fell=D.lines.filter(q=>!lasts(q)),stay=D.lines.filter(lasts);
  put("MapFall",`Not all of them last. We stirred each one a little and let it go for ${num(400*zs,0)} zeptoseconds. ${stay.length} stayed as they were, and ${fell.length} lost a fifth of their energy or more by themselves (the dotted lines). Those are held the tightest. Part of their wave begins to turn the other way round, and then has an energy below zero. What it gives away runs off as waves in the pairs. Paul Dirac met the same trouble in 1930. His answer was that all places below zero are taken already, so that nothing can fall into them. We have left that out so far. The ones that lasted are ${num(min(...stay.map(q=>q.pm)),2)} to ${num(max(...stay.map(q=>q.pm)),1)} pm in radius.`);
  put("MapMore",`But look at the line for a real electron’s magnet. Only the biggest ones come near to it, and those are hardly held at all. With our usual rules it takes ${num(free*S.electron,0)} keV to set the wave free. We can’t have both a true magnet and a firm hold. And our usual one would hold with up to about ${num(most,0)} times the charge, so nothing here picks out the charge that an electron has.`);
  el("MapKey").innerHTML=firms.map((f,i)=>`<span style="color:var(${TONES[i]})">pairs agree: ${num(f,2)}</span>`).join("")+"<span>solid: it lasts</span><span>dotted: it gives its energy away</span><span>The big dot is the one above</span>";
  const half=D.pushes.filter(q=>q.way==="half").reduce((a,b)=>abs(b.brings-63)<abs(a.brings-63)?b:a);
  const pair=D.lines.find(q=>q.pull===S.pull&&q.firm===S.firm),twos=D.lines.map(q=>1-q.two);
  put("Two",`We haven’t let two of them meet yet, but we can say what would come of it. We worked out two at rest in the same hole, one with its spin up and one with it down. With our usual rules they weigh ${percent(pair.two)} of what two weigh that are far apart, and with all others we tried ${percent(1-max(...twos))} to ${percent(1-min(...twos))}. So they would sooner share a hole than part, and their charges are far too weak to stop that. And together they would be held so tightly that they wouldn’t last. Quantum theory has a rule that keeps two electrons apart if their spins point the same way. But two with opposite spins may be in one place, and real ones still don’t stick together. So this hole can’t be the whole story.`);
  const rows=[["Where its charge is","About 3 pm from the middle","In the middle","In the middle, as far as anyone can tell"],["How it got its charge","We put it in: a place that all pairs point away from","The wave winds the wheels","Nobody knows"],["Spin","½, but it can lose some of it","½. If it loses some of the wave, it loses as much of its spin","½, always"],["As a magnet (g)","About 6 with our usual rules",num(D.still.g,2),"2.002"],["How fast its wave turns, next to what its energy calls for",percent((q=>q.rate*q.spin/q.energy)(bothData.spins.at(-1))),percent(D.still.rate/D.still.energy),"100%"],["Radius","2.0 to 2.2 pm",num(D.still.pm,2)+" pm","Fleming expects 1.2 to 1.6 pm. In collisions it looks like a point"],["After an uneven push","47 keV topple it, and take a quarter of its spin or more",`${num(half.brings,0)} keV leave it upright, but tear off ${percent(1-half.count)} of it`,"Whole and upright"],["Why it has just so much","We chose it","We chose it","Nobody knows"],["Two of them close together","They melt into one",`They would share one hole. That weighs ${percent(1-pair.two)} less than two apart`,"They keep apart"]];
  el("Rows").innerHTML=rows.map(r=>`<tr><th>${r[0]}</th>${r.slice(1).map(c=>`<td>${c}</td>`).join("")}</tr>`).join("");
  put("Fine",`One pm is a millionth of a millionth of a metre, and a zeptosecond is a thousandth of a millionth of a millionth of a millionth of a second. The radius is the root of the mean square distance from the middle. All of it is for one that weighs 511 keV. The electron at the top is worked out at ${D.still.n} distances from the middle. The films are from sums with ${usual_.n}³ places, ${num(usual_.box/usual_.n*unit,2)} pm apart. We made the one with only its upper half pushed again with places closer together, in a wider box and with shorter steps in time. What is left of the wave was ${percent(min(...off),1)} to ${percent(max(...off),1)} each time. In the films we left out what its own electric field does to it, which is ${percent(D.still.field,1)} of its energy. A wave like this can also hold energies below zero. In quantum theory all those places are taken. We left that out, and that is why tightly held ones don’t last.`)
 }

 // --- Weakly bound branch ------------------------------------------------------------------------------
 let looseIdx=LD.set.firms.indexOf(LD.set.example);
 function loosePlot(){
  const [g,W,H]=fit(el("Loose")),fits=LD.fits,a=axes(g,W,H,{x0:.004,x1:.051,y0:10,y1:16,yt:[10,12,14,16],yf:v=>v+" pm",xt:[.01,.02,.03,.04,.05],xf:v=>num(v,2),xl:"Pair stiffness h (all fitted to g = 2.002319)"});
  const firstFree=fits.find(q=>q.binding<0);
  if(firstFree){g.fillStyle="rgba(255,170,84,.16)";g.fillRect(a.x(firstFree.firm),a.T,a.right-a.x(firstFree.firm),a.bottom-a.T)}
  line(g,fits.map(q=>[a.x(q.firm),a.y(q.floor)]),css("--lilac"),1.8,[5,4]);
  line(g,fits.map(q=>[a.x(q.firm),a.y(q.radius)]),css("--sea"),2.8);
  g.fillStyle=css("--sea");for(const q of fits){g.beginPath();g.arc(a.x(q.firm),a.y(q.radius),3,0,TAU);g.fill()}
  const cur=fits[looseIdx];g.fillStyle=css("--ink");g.beginPath();g.arc(a.x(cur.firm),a.y(cur.radius),6,0,TAU);g.fill()
 }
 function pulsePlot(){
  const [g,W,H]=fit(el("Pulse")),rows=LD.pulse.rows,end=LD.set.end,a=axes(g,W,H,{x0:0,x1:end,y0:13.2,y1:15.3,yt:[13.5,14,14.5,15],yf:v=>num(v,1)+" pm",xt:[0,3000,6000,9000,12000],xf:v=>v?num(v/1000,0)+"k":"0",xl:"Time (ħ/mc²)"});
  const eq=LD.fits[LD.set.firms.indexOf(LD.set.example)].radius;
  line(g,[[a.L,a.y(eq)],[a.right,a.y(eq)]],css("--sub"),1.2,[4,4]);
  line(g,rows.map(r=>[a.x(r[0]),a.y(r[1])]),css("--sea"),2.4);
  g.font="600 11px system-ui,sans-serif";g.textAlign="right";g.fillStyle=css("--sub");g.fillText("equilibrium "+num(eq,2)+" pm",a.right-4,a.y(eq)-6)
 }
 function looseWords(){
  const q=LD.fits[looseIdx],bound=q.binding>0,rows=LD.pulse.rows,minIn=min(...rows.map(r=>r[2])),maxShift=max(LD.checks[0].radius,LD.checks[1].radius);
  put("LooseFirmOut",num(q.firm,4).replace(/0+$/,"").replace(/\.$/,".0"));
  put("LooseRadius",num(q.radius,2)+" pm");
  put("LooseFloor",`floor ${num(q.floor,2)} pm · y = ${num(q.pull,3)}`);
  put("LooseBind",(q.binding>=0?"+":"")+num(q.binding,1)+" eV");
  put("LooseEcho",`echo ${percent(q.echo,1)} at 0.1 mc`);
  put("LooseSay",`Fitting only the magnetic moment (g = ${num(q.g,6)}) at h = ${num(q.firm,4).replace(/0+$/,"")} gives a cloud ${num(q.radius,2)} pm wide — right above its Cauchy–Schwarz floor of ${num(q.floor,2)} pm and about ${num(q.radius/D.still.pm,0)} times wider than our 1.21 pm lump. ${bound?`Its clock is slow by only ${num(q.clock,2)}%, but in a 0.1 mc kick it gives back just ${percent(q.echo,1)} of a point’s echo, and two opposite-spin waves still save ${num(q.shared,0)} eV by sharing one hole.`:`Here the binding energy turns negative (${num(q.binding,1)} eV): it costs less energy for the wave to escape. Only 10 of the 12 points stay bound, and none shrinks below 11 pm.`}`);
  put("PulseSay",`Starting the h = 0.01 solution at 98% of its fitted coupling and switching to 100%, the 14.2 pm cloud breathes twice between ${num(min(...rows.map(r=>r[1])),2)} and ${num(max(...rows.map(r=>r[1])),2)} pm without dispersing. At least ${percent(minIn,2)} of the charge stays inside r = 100, and halving the grid step or doubling the box shifts the trace by less than ${num(maxShift,3)} pm. This radial test cannot check sideways or uneven pushes.`)
 }
 function looseAll(){loosePlot();pulsePlot();looseWords()}

 // --- Hands on -----------------------------------------------------------------------------------------
 const visible=e=>{const r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.width>0};
 function top(){const [g,W,H]=fit(el("Stage"));scene(g,W,H)}
 /** In a film that stands still, show which way the energy runs just then */
 function flow(){const r=reel();r.again();for(let i=0;i<10;i++)r.run(t,length()/320,.05)}
 function plane(){const [g,W,H]=fit(el("Flat"));sheet(g,W,H);sheetWords()}
 function changed(){solve();words();top();graph();map()}
 function send(k,x,y){flat[k].to=[clamp(x,14,NX-14),clamp(y,14,NY-14)];if(!playing){if(calm()){flat.run(1500);plane()}else toggle()}}
 function play(k){film=k;t=0;reel().again();running=true;if(calm()){t=length();running=false;flow();movie()}else if(!playing)toggle();else movie()}
 function split(){send("minus",HOME[0]-28,HOME[1]);send("plus",HOME[0]+28,HOME[1])}
 function drags(e,q){const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(d){e.preventDefault();q(...d)}}
 function setup(){
  numbers();el("Pull").value=S.pull;el("Firm").value=FIRMS.indexOf(S.firm);
  for(const [k,n] of [["minus","Minus"],["plus","Plus"],["swing","Swing"]])el(n).onclick=()=>{kind=k;words();top();map()};
  for(const k of ["Pull","Firm","Charge"])el(k).oninput=changed;el("Ball").oninput=()=>{words();top();graph()};
  el("LooseFirm").max=String(LD.fits.length-1);el("LooseFirm").value=String(looseIdx);
  el("LooseFirm").oninput=()=>{looseIdx=+el("LooseFirm").value;looseAll()};
  el("Usual").onclick=()=>{el("Pull").value=S.pull;el("Firm").value=FIRMS.indexOf(S.firm);el("Charge").value=1;now.like=usual;changed()};
  const c=el("Stage");c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);look=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};c.onpointermove=e=>{if(look?.[0]!==e.pointerId)return;yaw=look[3]-(e.clientX-look[1])*.008;tilt=clamp(look[4]+(e.clientY-look[2])*.006,-PI/2,PI/2);if(!playing)top()};c.onpointerup=c.onpointercancel=c.onlostpointercapture=()=>{look=null};
  c.onkeydown=e=>drags(e,(x,y)=>{yaw-=.1*x;tilt=clamp(tilt-.08*y,-PI/2,PI/2);top()});
  const f=el("Flat"),where=e=>{const r=f.getBoundingClientRect(),q=room(r.width,r.height);return [q.X(e.clientX-r.left),q.Y(e.clientY-r.top)]};
  f.onpointerdown=e=>{const [x,y]=where(e),far=k=>hypot(flat[k].x-x,flat[k].y-y);f.setPointerCapture(e.pointerId);grab=[e.pointerId,far("minus")<=far("plus")?"minus":"plus"];send(grab[1],x,y)};f.onpointermove=e=>{if(grab?.[0]===e.pointerId)send(grab[1],...where(e))};f.onpointerup=f.onpointercancel=f.onlostpointercapture=()=>{grab=null};
  f.onkeydown=e=>drags(e,(x,y)=>{const m=flat.minus,[a,b]=m.to??[m.x,m.y];send("minus",a+4*x,b+4*y)});
  el("Split").onclick=split;el("Join").onclick=()=>{send("minus",...HOME);send("plus",...HOME)};el("Wheels").onclick=()=>{wheels=!wheels;el("Wheels").setAttribute("aria-pressed",String(wheels));plane()};
  for(const [k,b] of Object.entries(SHOWN))el(b+"Show").onclick=()=>play(k);el("Seek").oninput=()=>{running=false;t=+el("Seek").value/1000*length();flow();movie()}
 }
 function tick(dt){
  const d=clamp(dt,0,.05);forward(d);if(visible(el("Stage")))top();
  if(flat.time||flat.minus.to||flat.plus.to)flat.run(max(1,round(300*d)));if(visible(el("Flat")))plane();
  if(running&&reel().ready()){const q=min(length()-t,d*length()/16);t+=q;reel().run(t,q,d);if(t>=length()-1e-6)running=false}
  if(visible(el("Film")))movie();return true
 }
 function show(part){
  if(["minus","plus","swing"].includes(part)){kind=part;words();top();map()}
  else if(part==="loose"){el("Loose").scrollIntoView({block:"center"});looseAll();return}
  else if(SHOWN[part]){el("Film").scrollIntoView({block:"center"});play(part);return}
  else if(part==="wheels"){el("Flat").scrollIntoView({block:"center"});split()}
  if(!playing&&!calm())toggle()
 }
 /** The usual electron for the front page, whatever is set here. `s` is that page’s own clock. */
 let shownAt=0;function card(g,W,H,s){forward(clamp(s-shownAt,0,.1),card_,"minus");shownAt=s;scene(g,W,H,{plain:true,turn:LOOK+.1*s,lean:LEAN,which:"minus",w:card_})}
 return {data:D,card,draw(){words();top();graph();plane();movie();counts();map();looseAll()},tick,start(){},setup,show,scene,sheet,shown,flat,length}
})();
