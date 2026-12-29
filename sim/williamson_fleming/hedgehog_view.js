// --- Can a charge in real space be nothing but the way that the pairs point? ---
const hogData=/*HEDGEHOG*/;
const hogs=(()=>{
 const D=hogData,{World,TAU}=HedgehogWorld,{sin,cos,sqrt,min,max,abs,ceil,floor,round,hypot,PI}=Math,clamp=(v,a,b)=>max(a,min(b,v));
 const PLUS="#ffaa6e",MINUS="#aae8ff",GOLD="#ffe08a",LILAC="#c9adff",UNIT=D.set.m,SPOT=[0,9,0],FASTEST=.42,RING=6,LEAN=.62,LOOK=.45;
 // How fast we show each, in the solver's units of time per second, and how big its world is
 const QUICK={lead:14,meet:14,apart:14,throw:14,beams:7,bare:1.8},SIZES={lead:[40,34,26],throw:[56,29,29],beams:[60,28,28],bare:[44,32,32]};
 let kind="lead",s=null,seed=1,settling=0,owed=0,trace=[],told=0,most=0,quick=0,rest=0,over=false,hand=null,aim=null,grip=null,look=null,meddled=false,yaw=LOOK,tilt=LEAN,wheels=null,turned=0,job=0,busy=false,goal=null,drawn=null;
 const put=(k,t)=>{const e=$("Hog"+k);if(e.textContent!==t)e.textContent=t},value=k=>$("Hog"+k).value,sign=()=>+value("Sign"),apart=()=>+value("Apart"),strong=()=>+value("Strong")/10,speed=()=>+value("Speed")/100;
 const signed=(v,d=1)=>(v<-.5*10**-d?"−":"")+num(abs(v),d),percent=v=>`${num(100*v,0)}%`,count=q=>s.charges.filter(c=>c.q===q).length,size=v=>hypot(...v),gap=(a,b)=>hypot(...a.map((v,i)=>v-b[i]));

 // --- What goes on ----------------------------------------------------------------------------------
 function begin(){
  ++seed;++job;trace=[];owed=told=most=quick=rest=turned=0;hand=aim=grip=null;over=meddled=false;wheels=goal=null;settling=28;busy=false;
  s=new World({size:SIZES[kind]??[max(40,2*ceil(apart()/2+13)),28,28],wheels:kind!=="bare"});
  if(kind==="lead")s.fill([{q:sign(),x:[0,0,0]}],seed);
  else if(kind==="meet"||kind==="apart")s.fill([{q:1,x:[-apart()/2,0,0]},{q:kind==="meet"?-1:1,x:[apart()/2,0,0]}],seed);
  else if(kind==="throw"){s.fill([{q:sign(),x:[-19,0,0]}],seed);wheels=ring()}
  else if(kind==="bare"){s.fan(apart());settling=0}
  else{s.light(strong(),-15,1,{wide:8});if(value("Beams")==="2")s.light(strong(),15,-1,{wide:8});s.shake(.02,seed);settling=0}
  if(settling){s.drag=.3;s.hands=s.charges.map(c=>[...c.x])}where()
 }
 /** They have settled. Now it begins. */
 function loose(){settling=s.drag=0;s.time=0;s.hands=[];for(const c of s.charges)c.v=[0,0,0];if(kind==="lead"||kind==="throw")hand=s.charges[0]}
 /** Wheels in a square ring round the way of the charge, four grid edges to each wheel that we draw */
 function ring(){
  const [nx,ny,nz]=s.size,i=round(s.half[0]),m=(ny-1)/2,out=[],side=(at,a,w)=>{for(let k=-RING;k<RING;k+=4){const edges=[],x=[0,0,0];for(let j=k;j<k+4;j++){const [y,z]=at(j);edges.push((i*ny+y+m)*nz+z+m);const mid=[0,y,z];mid[a]+=.5;for(const c of [1,2])x[c]+=mid[c]/4}out.push({edges,a,w,x,angle:0})}};
  side(k=>[k,-RING],1,1);side(k=>[RING,k],2,1);side(k=>[k,RING],1,-1);side(k=>[-RING,k],2,-1);return out
 }
 /** Where each charge is just now. The solver looks only now and then. */
 function where(){for(const c of s.charges){const g=c.x.map((v,a)=>v+c.v[a]*(s.count%4)*s.dt);c.at=g;if(kind==="beams"||kind==="bare")continue;const m=s.middle(g);if(gap(m,g)<1.5)c.at=m}}
 function lead(){
  if(!s.charges.includes(hand)||kind==="throw"&&!aim&&s.time>22){hand=null;s.hands=[];return}
  // The hand keeps close to the charge, so that it doesn't slip away: before it to speed it up, and behind it to slow it down
  const c=hand,to=aim??[(floor(s.time/52)&1?-1:1)*9,0],d=[to[0]-c.at[0],to[1]-c.at[1]],l=hypot(...d),v=min(FASTEST,.1*l)/max(l,1e-9),want=kind==="throw"&&!aim?[speed()*min(1,s.time/18),0]:[d[0]*v,d[1]*v],e=want.map((o,a)=>4*(o-c.v[a])),k=min(1,1.3/max(1e-9,hypot(...e)));s.hands=[[c.at[0]+k*e[0],c.at[1]+k*e[1],0]]
 }
 function step(){
  if(settling>0){s.step();settling-=s.dt;where();if(settling<=0)loose();return}
  if(hand)lead();s.step();where();
  if(wheels)for(const q of wheels){let w=0;for(const i of q.edges)w+=q.w*s.turning(i,q.a);q.angle+=w*s.dt;turned+=w*s.dt/TAU}
  for(const c of s.charges)quick=max(quick,size(c.v));const n=count(1);most=max(most,n);
  if(s.time-told>=(kind==="bare"?.3:.69)){
   told=s.time;const [a,b]=s.charges;trace.push([s.time*UNIT,...kind==="lead"?[size(s.field(SPOT))*81,a?81/gap(a.at,SPOT)**2:0]:kind==="throw"?[turned,says()]:kind==="beams"?[n,-count(-1)]:[b?gap(a.at,b.at)*UNIT:0]]);if(trace.length>2400)trace.splice(0,600)
  }
  const [a]=s.charges;if(kind==="throw"?!a||a.at[0]>21:kind==="beams"?!a&&s.time>44:!a){rest+=s.dt;if(rest>({throw:6,beams:24,bare:8}[kind]??16))over=true}
 }
 /** How often the ring's wheels should have turned by now, all together: by how much more of the sky the ring fills, as seen from the charge */
 function says(){const [a]=s.charges;if(!a)return trace.at(-1)?.[2]??0;const f=x=>4*Math.atan(RING*RING/(abs(x)*sqrt(x*x+2*RING*RING)+1e-9)),g=x=>x<0?f(x):2*TAU-f(x),v=size(a.v);return a.q*(g(a.at[0]/sqrt(1-min(.9,v*v)))-g(-19))/TAU}
 /** Go on by dt. If the machine can't keep up, let it take longer. */
 function forward(dt,most=22){owed+=dt;const t=performance.now();while(owed>=s.dt||settling>0){if(performance.now()-t>most){owed=min(owed,s.dt);return}const was=settling>0;step();if(!was)owed-=s.dt}}
 function tick(dt){if(!s||over)begin();++job;busy=false;goal=null;const n=s.count;forward(clamp(dt,0,.05)*QUICK[kind]*+value("Pace"));if(s.count!==n||look)draw();return !over}
 /** Work ahead a little at a time, so that the page doesn't stop: until all is settled, and then until `goal` says that it is enough. If the view is hidden, wait until it is drawn again. */
 function ahead(){const mine=++job,on=()=>settling>0||goal&&!goal();busy=true;const go=()=>{if(mine!==job)return;if(root.hidden||$("View_hedgehog").hidden){busy=false;return}const t=performance.now();while(on()&&performance.now()-t<30)step();if(on())setTimeout(go,0);else{goal=null;busy=false;draw()}};setTimeout(go,0)}

 // --- The picture ------------------------------------------------------------------------------------
 const write=(g,t,x,y,c="#cfe0ea",px=12,side="center")=>{g.font=`600 ${px}px system-ui,sans-serif`;g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.85)";g.strokeText(t,x,y);g.fillStyle=c;g.fillText(t,x,y)};
 const sphere=n=>Array.from({length:n},(_,i)=>{const z=1-(2*i+1)/n,r=sqrt(1-z*z),a=i*PI*(3-sqrt(5));return [r*cos(a),r*sin(a),z]}),SEEDS={26:sphere(26),14:sphere(14)};
 /** Field lines, followed from each charge through the field that there is just now. A line that ends at a plus was already drawn from there. */
 function lines(w){
  const out=[],lim=w.half.map(h=>h-2.5),E=[0,0,0],light=w===s&&kind==="beams",n=light?14:26;
  for(const c of w.charges)for(const d of SEEDS[n]){
   const at=c.at??c.x,p=at.map((v,a)=>v+1.8*d[a]),path=[...at,...p];let met=false;
   for(let i=0;i<(light?22:80);i++){
    w.field(p,E);let l=size(E);if(l<2e-4)break;const h=.5*c.q/l,m=p.map((v,a)=>v+h*E[a]);w.field(m,E);l=size(E);if(l<2e-4)break;for(let a=0;a<3;a++)p[a]+=c.q*E[a]/l;path.push(...p);
    if(p.some((v,a)=>abs(v)>lim[a]))break;const other=w.charges.find(o=>o.q!==c.q&&gap(o.at??o.x,p)<1.9);if(other){met=true;path.push(...(other.at??other.x));break}
   }if(!(met&&c.q<0))out.push({q:c.q,met,path})
  }return out
 }
 const tint=document.createElement("canvas");
 /** Colours for the magnetic field through the plane z = 0: how fast the wheels turn that stand on it */
 function glow(g,w,full){
  const [nx,ny,nz]=w.size,odd=nz&1,z=floor((nz-1)/2);tint.width=nx;tint.height=ny;const t=tint.getContext("2d"),q=t.createImageData(nx,ny),d=q.data;
  for(let y=0;y<ny;y++)for(let x=0;x<nx;x++){const i=(x*ny+y)*nz+z,v=odd?(w.turning(i,2)+w.turning(i-1,2))/2:w.turning(i,2),o=4*(y*nx+x),k=1-1/(1+(v/full)**2),edge=clamp(min(x,y,nx-1-x,ny-1-y)/5,0,1);d[o]=v>0?255:70;d[o+1]=v>0?150:140;d[o+2]=v>0?60:255;d[o+3]=225*edge*k**.75}
  t.putImageData(q,0,0);g.imageSmoothingEnabled=true;g.drawImage(tint,-nx/2,-ny/2)
 }
 function ball(g,x,y,r,q){
  const c=g.createRadialGradient(x-r*.35,y-r*.4,r*.1,x,y,r);for(const [k,v] of q>0?[[0,"#ffb09a"],[.55,"#d9482f"],[1,"#7d2214"]]:[[0,"#a9ccff"],[.55,"#3a74cf"],[1,"#183a77"]])c.addColorStop(k,v);
  g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,TAU);g.fill();g.strokeStyle="#fff";g.lineWidth=max(1.8,r*.2);g.lineCap="butt";g.beginPath();g.moveTo(x-r*.5,y);g.lineTo(x+r*.5,y);if(q>0){g.moveTo(x,y-r*.5);g.lineTo(x,y+r*.5)}g.stroke()
 }
 /** The world w in a box of W by H pixels, seen from the side at an angle. `show` is all, lines, pairs or turning. */
 function scene(g,W,H,w,{show="all",turn=yaw,lean=tilt,ring=null,many=null}={}){
  const [nx,ny,nz]=w.size,a=cos(turn),b=sin(turn),c=cos(lean),d=sin(lean),bare=!w.wheels,light=!w.charges.length||w===s&&kind==="beams",wide=(nx-6)*cos(LOOK)+(ny-8)*sin(LOOK),high=((nx-6)*sin(LOOK)+(ny-8)*cos(LOOK))*sin(LEAN)+(nz-15)*cos(LEAN),k=min(W/wide,H/high),cx=W/2,cy=H/2;
  const at=([x,y,z])=>{const q=a*y-b*x;return [cx+(a*x+b*y)*k,cy-(z*c+q*d)*k,z*d-q*c]};
  // The plane that the charges are in, with the glow on it
  g.save();g.transform(k*a,k*d*b,k*b,-k*d*a,cx,cy);const X=nx/2-3,Y=ny/2-3;g.fillStyle="rgba(120,170,205,.055)";g.fillRect(-X,-Y,2*X,2*Y);if(!bare&&show!=="lines"&&show!=="pairs")glow(g,w,light?.35:.022);
  g.strokeStyle="rgba(150,195,225,.11)";g.lineWidth=1/k;g.beginPath();for(let x=-floor(X/4)*4;x<=X;x+=4){g.moveTo(x,-Y);g.lineTo(x,Y)}for(let y=-floor(Y/4)*4;y<=Y;y+=4){g.moveTo(-X,y);g.lineTo(X,y)}g.stroke();g.restore();
  const items=[],places=w.charges.map(q=>({q:q.q,p:at(q.at??q.x)}));
  // Field lines in ten shades: five depths, behind the charge that they come from or before it
  const sheets=new Map(),far=(nx+ny)/4;
  if(!bare&&show!=="pairs"&&show!=="turning")for(const {q,met,path} of lines(w)){
   const n=path.length/3;let from=at(path);const z0=from[2],point=i=>at([path[3*i],path[3*i+1],path[3*i+2]]);
   for(let i=1,p=n>1?point(1):null;i<n;i++){
    const next=i+1<n?point(i+1):null,to=next?[(p[0]+next[0])/2,(p[1]+next[1])/2]:p,fade=met?1:clamp((n-i)/5,.15,1),l=clamp(floor((p[2]/far+1)*2.5*fade),0,4),f=met?i/n:0,hue=met?(f<.33?0:f<.67?1:2):q>0?0:2,key=(p[2]>z0?100:0)+10*hue+l;
    if(!sheets.has(key))sheets.set(key,new Path2D());const s=sheets.get(key);s.moveTo(from[0],from[1]);s.quadraticCurveTo(p[0],p[1],to[0],to[1]);from=to;p=next
   }}
  const strokes=front=>{g.lineCap="butt";for(const [key,path] of sheets){if((key>=100)!==front)continue;const l=key%10,h=floor(key%100/10);g.strokeStyle=["rgba(255,186,130,","rgba(226,220,214,","rgba(150,215,255,"][h]+(.16+.17*l)+")";g.lineWidth=.8+.28*l;g.stroke(path)}};strokes(false);
  const dumbbell=(x,n,l,f)=>{const p=at(x),q=at(x.map((v,i)=>v+l*n[i])),m=at(x.map((v,i)=>v-l*n[i]));items.push([p[2],()=>{g.globalAlpha=f;g.lineCap="round";for(const [e,color] of q[2]>m[2]?[[m,MINUS],[q,PLUS]]:[[q,PLUS],[m,MINUS]]){g.strokeStyle=g.fillStyle=color;g.lineWidth=max(1.1,.2*k);g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(e[0],e[1]);g.stroke();g.beginPath();g.arc(e[0],e[1],max(1.3,.29*k),0,TAU);g.fill()}g.globalAlpha=1}])};
  if(show==="all"||show==="pairs"){
   const step=many??(W<480?5:4),deep=show==="pairs"&&!light?floor((nz/2-4)/step):0,weak=light?.12:.004,E=[0,0,0],half=w.half;
   for(let i=-floor((X-1)/step);i<=(X-1)/step;i++)for(let j=-floor((Y-1)/step);j<=(Y-1)/step;j++)for(let l=-deep;l<=deep;l++){
    const x=[i*step,j*step,l*step],o=3*((round(x[0]+half[0])*ny+round(x[1]+half[1]))*nz+round(x[2]+half[2])),p=[w.p[o],w.p[o+1],w.p[o+2]],agree=min(1,size(p));if(places.length&&w.charges.some(q=>gap(q.at??q.x,x)<2.1))continue;
    let n=p,f=1;if(!bare){w.field(x,E);n=E;f=clamp(size(E)/weak,0,1)}const m=size(n);if(m<1e-9||f<.06)continue;dumbbell(x,n.map(v=>v/m),.33*step*agree*(.35+.65*f),(deep?.8:.95)*(.25+.75*f))
   }}
  if(ring)for(const q of ring){
   // A wheel stands across its axis. It turns as the four on the grid do together.
   const t=[0,0,0];t[q.a]=q.w;const u=[1,0,0],v=[0,t[2],-t[1]],r=1.5,rim=(f,m)=>at(q.x.map((o,i)=>o+m*(cos(f)*u[i]+sin(f)*v[i])));
   items.push([at(q.x)[2],()=>{
    const lit=clamp(abs(q.angle-(q.was??q.angle))*14,0,1);q.was=q.angle;g.beginPath();for(let i=0;i<40;i++){const p=rim(q.angle+(floor(i/4)+[0,.2,.5,.7][i%4])*TAU/10,i%4>1?r*1.2:r*.96);if(i)g.lineTo(p[0],p[1]);else g.moveTo(p[0],p[1])}g.closePath();g.fillStyle=`rgba(${74+90*lit},${60+60*lit},${120+100*lit},.88)`;g.fill();g.strokeStyle=LILAC;g.lineWidth=1.2;g.stroke();
    const o=at(q.x);for(let i=0;i<4;i++){const p=rim(q.angle+i*TAU/4,r*.8);g.strokeStyle=i?"rgba(225,212,255,.5)":GOLD;g.lineWidth=i?1.1:max(2,.3*k);g.beginPath();g.moveTo(o[0],o[1]);g.lineTo(p[0],p[1]);g.stroke()}}])}
  const r=clamp(1.15*k,7,17);for(const {q,p} of places)items.push([p[2],()=>ball(g,p[0],p[1],r,q)]);items.sort((p,q)=>p[0]-q[0]);for(const [,f] of items)f();strokes(true);
  return {at,k,r,cx,cy,a,b,d}
 }
 function draw(){
  if(!s)first();if(!playing&&(settling>0||goal)&&!busy)ahead();const [g,W,H]=fit($("HogStage")),q=g.createRadialGradient(W/2,H*.45,10,W/2,H*.5,W*.7);q.addColorStop(0,"#0f2940");q.addColorStop(1,"#050d18");g.fillStyle=q;g.fillRect(0,0,W,H);
  drawn=scene(g,W,H,s,{show:value("Show"),ring:wheels});const {at,r}=drawn,small=W<480;
  if(kind==="lead"){const p=at(SPOT);g.strokeStyle=GOLD;g.lineWidth=2;for(const d of [r*.8,r*1.35]){g.beginPath();g.arc(p[0],p[1],d,0,TAU);g.stroke()}}
  if(hand&&aim){const p=at(hand.at),t=at([...aim,0]);g.strokeStyle="rgba(255,224,138,.85)";g.lineWidth=2;g.beginPath();g.arc(p[0],p[1],r*1.6,0,TAU);g.stroke();if(hypot(p[0]-t[0],p[1]-t[1])>r*1.6){g.setLineDash([4,5]);g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(t[0],t[1]);g.stroke();g.setLineDash([])}}
  if(settling>0)write(g,"The pairs settle down round the charge"+(s.charges.length>1?"s …":" …"),W/2,24,"#9fc0d2",small?12:14);
  words()
 }

 // --- What it says ------------------------------------------------------------------------------
 const letGo=()=>{if(!hand)return;hand=aim=grip=null;s.hands=[];if(!playing)draw()},grab=c=>{hand=c;if(kind!=="lead")meddled=true};
 function words(){
  const [a,b]=s.charges,two=a&&b,dist=two?num(gap(a.at,b.at)*UNIT,1):"",lost=s.gone.length>0,E=kind==="lead"?size(s.field(SPOT))*81:0,going=a?size(a.v):0;
  const [top,left,ls,right,rs]={
   lead:["How fast the charge goes, and how strong the field is at the gold ring",percent(going),"of light speed",num(E,2),"next to 1 if it rests in the middle"],
   throw:["How fast the charge goes, and how far the wheels of the ring have turned",percent(going),"of light speed",signed(turned,2),"turns, all of them together"],
   meet:["How far apart they are, and how fast they go",two?dist:"gone",two?"from middle to middle":lost?"over the edge":"both of them",percent(two?going:quick),two?"of light speed":"of light speed, at the most"],
   apart:["How far apart they are, and how fast they go",two?dist:"gone",two?"from middle to middle":"over the edge",percent(two?going:quick),two?"of light speed":"of light speed, at the most"],
   bare:["How far apart they are, and how long it has taken",two?dist:"gone",two?"from middle to middle":"both of them",num((two?s.time:s.time-rest)*UNIT,1),"units of time"],
   beams:["How many charges there are",String(count(-1)),"minus",String(count(1)),"plus"]
  }[kind];
  put("Top",top);put("Left",left);put("LeftSay",ls);put("Right",right);put("RightSay",rs);put("Say",settling>0?"First we let the pairs and the wheels come to rest.":say(a,b));graph()
 }
 function say(a,b){
  if(meddled)return "You took a hand in it, and now it goes another way. Press Start again to see it go by itself.";
  if(kind==="lead")return !a?"The charge has slipped away.":aim?"You lead the charge. The field goes along, but the news of it takes time to get out. So the lines bend, and the bends run off at light speed.":hand?"We lead the charge to and fro. Each time it starts or stops, a bend runs out along the lines at light speed. That is light.":"You let go, and it goes on by itself.";
  if(kind==="throw")return !a||a.at[0]>21?`It has gone through. The wheels of the ring made ${signed(turned,2)} turns, all together. A charge that came from very far off and went very far away would make it two.`:hand?"First we lead the charge until it is fast enough.":abs(a.at[0])<4?"Now it goes through the ring, and the wheels turn fastest.":a.at[0]<0?"We have let go. It goes on by itself, and little slows it down.":a.at[0]<11?"It is through. The wheels still turn the same way round, but less and less.":"It is through, and the wheels hardly turn any more.";
  if((kind==="meet"||kind==="apart")&&s.gone.length)return kind==="apart"?"They have gone their ways.":"One has gone over the edge.";
  if(kind==="meet")return a&&b?gap(a.at,b.at)>.65*apart()?"Pairs point away from the plus and towards the minus. The further apart the two are, the less they pull.":"The nearer they get, the harder they pull.":"They have met, and both are gone. All pairs can agree again, and what the two held runs off in waves.";
  if(kind==="apart")return "Two alike push each other apart. Their lines keep out of each other’s way.";
  if(kind==="bare")return a&&b?"There are no wheels here, so each pair wants to point as its neighbours do. The pairs between the two flip over, and the charges rush together. We show it eight times as slowly as the others.":"Gone already. With wheels it takes many times as long.";
  const n=count(1),m=count(-1);if(value("Beams")==="1")return n||m?"One beam has made charges by itself.":s.time<34?"One beam on its own. With this shape it leaves no charge, however strong you make it here.":"It has gone through, and there is no charge.";
  if(n||m)return `Where the beams cross, the field is so strong that the small shaking grows, and the pairs lose touch. That leaves ${n} plus and ${m} minus just now.`;
  if(most&&s.time<26)return "The beams are still going through each other. Charges come up, meet and go again.";return s.time<16&&!most?"Two beams of light on their way. In them, the field swings to and fro, and the glow shows the magnetic part.":most?`They have met again, and only waves are left. ${most===1?"For a while there was a plus and a minus":`For a while there were ${most} plus, and about as many minus`}.`:s.time<34?"The beams go through each other.":"The beams have gone through each other, and there is no charge. They weren’t strong enough."
 }
 function graph(){
  const [g,W,H]=fit($("HogLine")),t=trace.at(-1)?.[0]??0;let S,key;
  const band=(rows,o)=>{const x1=o.x1??max(o.wide??20,ceil(t/10)*10),x0=max(0,x1-(o.most??1e9));S=axes(g,W,H,{x0,x1,xt:[0,.25,.5,.75,1].map(f=>x0+f*(x1-x0)),xf:v=>num(v,x1<8?1:0),xl:"Time",...o});for(const [i,c,d,w] of rows)line(g,trace.filter(p=>p[0]>=x0).map(p=>[S.x(p[0]),S.y(clamp(p[i],o.y0,o.y1))]),css(c),w??2.2,d)};
  if(kind==="lead"){const y=max(2,ceil(max(0,...trace.slice(-130).flatMap(p=>[p[1],p[2]]))));band([[2,"--sub",[4,4],1.4],[1,"--sea",[]]],{y0:0,y1:y,yt:[0,y/2,y],yf:v=>num(v,1),most:80,wide:80});key=[["--sea","field at the gold ring"],["--sub","dashed: if news took no time"]]}
  else if(kind==="throw"){const h=sign()>0;band([...meddled?[]:[[2,"--sub",[4,4],1.4]],[1,"--lilac",[]]],{y0:h?0:-2,y1:h?2:0,yt:h?[0,1,2]:[-2,-1,0],yf:v=>signed(v,0),wide:60});key=[["--lilac","turns that the ring’s wheels have made, all together"],...meddled?[]:[["--sub","dashed: what the magnetic field of a charge says"]]]}
  else if(kind==="beams"){const y=max(2,most,...trace.map(p=>max(p[1],-p[2])));band([[1,"--amber",[]],[2,"--sea",[]]],{y0:-y,y1:y,yt:[-y,0,y],yf:v=>num(abs(v),0),wide:30});key=[["--amber","plus, upwards"],["--sea","minus, downwards"]]}
  else{const y=max(ceil(apart()*UNIT),...trace.map(p=>ceil(p[1])));band([[1,"--sea",[]]],{y0:0,y1:y,yt:[0,y/2,y],yf:v=>num(v,y%2?1:0),...kind==="bare"?{x1:max(4,ceil(t))}:{}});key=[["--sea","how far apart they are"]]}
  const html=key.map(([c,t])=>`<span><i style="background:var(${c})"></i>${t}</span>`).join("");if($("HogKey").innerHTML!==html)$("HogKey").innerHTML=html;
  $("HogLine").setAttribute("aria-label",`${$("HogTop").textContent}: ${$("HogLeft").textContent} ${$("HogLeftSay").textContent}, ${$("HogRight").textContent} ${$("HogRightSay").textContent}.`)
 }

 // --- Controls ------------------------------------------------------------------------------------
 const ROWS={Sign:["lead","throw"],Apart:["meet","apart","bare"],Speed:["throw"],Strong:["beams"],Beams:["beams"]};
 function controls(){
  kind=value("Kind");for(const [k,on] of Object.entries(ROWS))$("Hog"+k+"Row").hidden=!on.includes(kind);
  // Without wheels there is nothing that we could draw as field lines or wheels
  for(const o of $("HogShow").options)o.disabled=kind==="bare"&&["lines","turning"].includes(o.value);if($("HogShow").selectedOptions[0].disabled)$("HogShow").value="all";
  const out=(k,t)=>{put(k+"Out",t);$("Hog"+k).setAttribute("aria-valuetext",t)};out("Apart",num(apart()*UNIT,0));out("Strong",num(strong(),1));out("Speed",`${num(100*speed(),0)}% of light speed`)
 }
 /** For those who don't want things to move: go on to where there is something to see */
 const still=()=>{const t={lead:20,meet:apart()*1.2,apart:14,throw:130,beams:value("Beams")==="1"?18:24,bare:2.1}[kind];return ()=>s.time>=t||kind==="throw"&&s.charges[0]?.at[0]>0};
 function first(){controls();begin();goal=calm()?still():null;ahead()}
 const restart=()=>{first();draw()},run=()=>{first();if(calm()&&playing)pause();draw();if(!playing&&!calm())toggle()};
 function see(q){yaw=LOOK;tilt=LEAN;for(const [k,v] of Object.entries({Show:"all",Sign:1,Apart:16,Strong:7,Beams:2,Speed:40,Pace:1,...q}))$("Hog"+k).value=String(v);run()}
 const looks={lead:()=>see({Kind:"lead"}),meet:()=>see({Kind:"meet"}),apart:()=>see({Kind:"apart",Apart:10}),throw:()=>see({Kind:"throw"}),minus:()=>see({Kind:"throw",Sign:-1}),beams:()=>see({Kind:"beams"}),alone:()=>see({Kind:"beams",Beams:1,Strong:8}),bare:()=>see({Kind:"bare"})};
 function setup(){
  for(const k of ["Kind","Sign","Beams"])$("Hog"+k).onchange=restart;for(const k of ["Apart","Strong","Speed"])$("Hog"+k).oninput=restart;$("HogShow").onchange=()=>{if(!playing)draw()};
  $("HogAgain").onclick=run;for(const k of Object.keys(looks))$("Hog"+k[0].toUpperCase()+k.slice(1)+"Show").onclick=looks[k];
  const c=$("HogStage"),spot=e=>{const b=c.getBoundingClientRect();return [e.clientX-b.left,e.clientY-b.top]},reach=()=>[s.half[0]-6.5,s.half[1]-6.5];
  /** The place in the plane that a point of the picture shows */
  const place=e=>{const [X,Y]=spot(e),{k,cx,cy,a,b,d}=drawn,p=(X-cx)/k,q=(cy-Y)/k/d,r=reach();return [clamp(a*p-b*q,-r[0],r[0]),clamp(b*p+a*q,-r[1],r[1])]};
  /** The charge nearest to a point of the picture, if one is near enough to take hold of */
  const take=e=>{if(!s||!drawn||settling>0||kind==="bare"||kind==="beams")return null;const [X,Y]=spot(e);return s.charges.map(q=>{const p=drawn.at(q.at);return [hypot(p[0]-X,p[1]-Y),q]}).filter(([d])=>d<max(30,3*drawn.r)).sort((p,q)=>p[0]-q[0])[0]?.[1]??null};
  c.addEventListener("touchstart",e=>{if(take(e.touches[0]))e.preventDefault()},{passive:false});
  c.onpointerdown=e=>{const q=take(e);c.setPointerCapture(e.pointerId);if(q){tilt=max(tilt,.3);grab(q);grip=e.pointerId;aim=place(e);if(!playing)toggle()}else look=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};
  c.onpointermove=e=>{if(grip===e.pointerId)aim=place(e);else if(look?.[0]===e.pointerId){yaw=look[3]-(e.clientX-look[1])*.008;tilt=clamp(look[4]+(e.clientY-look[2])*.006,.12,PI/2);if(!playing)draw()}else if(e.pointerType==="mouse")c.style.cursor=take(e)?"grab":"move"};
  c.onpointerup=c.onpointercancel=c.onlostpointercapture=e=>{if(grip===e.pointerId)letGo();if(look?.[0]===e.pointerId)look=null};
  c.onkeydown=e=>{
   if(hand&&(e.key==="Escape"||aim&&["Enter"," "].includes(e.key))){e.preventDefault();if(kind!=="lead")meddled=true;letGo();return}
   const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(!d)return;e.preventDefault();
   if(e.shiftKey&&s?.charges.length&&!settling&&kind!=="bare"&&kind!=="beams"){const q=s.charges[0],r=reach();if(!hand||!aim)grab(q);const [x,y]=aim??hand.at;aim=[clamp(x+2*d[0],-r[0],r[0]),clamp(y+2*d[1],-r[1],r[1])];if(!playing)toggle();return}
   yaw-=.1*d[0];tilt=clamp(tilt-.08*d[1],.12,PI/2);if(!playing)draw()
  };controls();
  const f=(v,k=2)=>signed(v,k),H=D.held.slice(0,D.set.apart.length),L=D.held.slice(D.set.apart.length);
  H.slice(1).forEach(([,b],i)=>{const a=H[i][1],[c,e]=[L[i][1],L[i+1][1]],q=(x,y)=>(1/x-1/y)/UNIT,k=4*PI*UNIT;fill("HogPullRows",[`${D.set.apart[i]*UNIT} to ${D.set.apart[i+1]*UNIT}`,f((b[1]-a[1])/k,3),f(q(a[0],b[0]),3),f((e[1]-c[1])/k,3),f(-q(c[0],e[0]),3)])});
  D.alone.at.forEach((x,i)=>{if([1,3,5,7,9,11,13,15].includes(i))fill("HogFieldRows",[num(x,2),num(D.alone.field[i],3),num(D.alone.says[i],3)])});
  D.set.drop.forEach((d,i)=>fill("HogDropRows",[num(d*UNIT,0),num(D.drop[2*i][1]*UNIT,1),num(D.drop[2*i+1][1]*UNIT,1)]));
  D.set.rings.forEach((r,i)=>fill("HogTurnRows",[num(r*UNIT,1),...D.led.flatMap(([,q])=>[f(q[i][1]),f(q[i][2])])]));
  D.two.forEach(([e,q],i)=>fill("HogBeamRows",[num(e,2),num(D.one[i][1][0]+D.one[i][1][1],0),`${q[0]} and ${q[1]}`]));
  put("Fastest",percent(max(...D.pushed.map(p=>p[1]))));put("Faster",percent(max(...D.pushedfine.map(p=>p[1]))));put("Light",percent(D.meet.light));put("Weight",num(D.finest.energy/4/PI/D.finest.m,2))
 }
 function show(part){(looks[part]??looks.lead)()}
 return {draw,tick,start(){if(!s)first()},setup,show,scene,World}
})();
