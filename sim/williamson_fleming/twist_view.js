// --- What if a charge is a twist in the pairs? ---
const twistData=/*TWIST*/;
const larmor=(()=>{
 const D=twistData,{World,Wire,around,wrap,TAU}=TwistWorld,{sin,cos,min,max,abs,ceil,floor,round,hypot,atan2,PI}=Math,clamp=(v,a,b)=>max(a,min(b,v)),TURN=180/PI;
 const PLUS="#ffaa6e",MINUS="#aae8ff",GOLD="#ffe08a",VIEW=[96,66],SPOT=[0,22],QUICK=9,LEVELS=16,FASTEST=.85,GRAB=7,ROUND=D.set.round[1];
 let kind="lead",s=null,seed=1,trace=[],told=0,most=0,quick=0,gone=0,facing=0,hand=null,grip=null,aim=null,rest=0,over=false,pinned=true,taken=null,meddled=false;
 const put=(k,t)=>{const e=$("Twist"+k);if(e.textContent!==t)e.textContent=t},value=k=>$("Twist"+k).value,sign=()=>+value("Sign"),apart=()=>+value("Apart"),plates=()=>+value("Plates")/100,strong=()=>+value("Strong")/10,speed=()=>+value("Speed")/100,crowd=()=>+value("Crowd");
 const signed=(v,d=1)=>(v<-.5*10**-d?"−":"")+num(abs(v),d),percent=v=>`${num(100*v,0)}%`,quickness=c=>c?hypot(c.vx,c.vy):0,wire=()=>kind==="row",count=q=>s.charges.filter(c=>c.q===q).length,way=w=>abs(w)<1e-3?"none":w>0?"out ⊙":"in ⊗";
 const dice=n=>{const v=sin(n*12.9898)*43758.5453;return v-floor(v)};

 // --- What goes on ----------------------------------------------------------------------------------
 function begin(){
  ++seed;trace=[];told=most=quick=rest=gone=facing=0;hand=grip=aim=taken=null;over=meddled=false;pinned=true;
  if(wire()){s=new Wire({sign:sign(),speed:speed(),many:crowd(),seed});s.was=[s.at(...near(1)),s.at(...near(-1))];s.turned=[0,0];return}
  s=new World(kind==="beams"?{size:[120,80]}:kind==="plates"?{size:[130,80],field:[0,plates()*sign()]}:{});
  if(kind==="lead"){s.put(sign(),0,0);hand=[0,0]}
  else if(kind==="meet"||kind==="apart")s.put(1,-apart()/2,0).put(kind==="meet"?-1:1,apart()/2,0);
  else if(kind==="round")s.put(1,-apart()/2,0,0,-ROUND).put(-1,apart()/2,0,0,ROUND);
  else if(kind==="plates")s.put(sign(),-42,0);
  else if(kind==="beams"){s.light(strong(),-28);if(value("Beams")==="2")s.light(strong(),28,-1)}
  else{s.put(1,-24,11).put(-1,-20,-13).put(1,22,-9).put(-1,25,14)}
 }
 /** The two pairs next to the wire that we keep an eye on */
 const near=side=>[0,6*side];
 function forward(dt){
  if(wire()){
   // In steps short enough to see every half turn
   for(let left=dt;left>1e-9;left-=.5){s.go(min(left,.5));[1,-1].forEach((q,i)=>{const p=s.at(...near(q)),o=s.was[i];s.turned[i]+=wrap(atan2(p[1],p[0])-atan2(o[1],o[0]));s.was[i]=p})}
   if(s.time-told>=.5){told=s.time;trace.push([s.time,s.turned[0]/TAU,s.turned[1]/TAU])}if(trace.length>2400)trace.splice(0,600);return
  }
  if(hand){
   const [x,y]=aim??[15*sin(.045*s.time),0],d=hypot(x-hand[0],y-hand[1]),k=min(1,FASTEST*dt/max(d,1e-9));hand=[hand[0]+k*(x-hand[0]),hand[1]+k*(y-hand[1])];if(taken)taken.home=hand
  }
  // Those that we hold stay where they are, until you let them go
  const stay=pinned&&kind==="free";s.hands=[...hand?[hand]:[],...stay?s.charges.filter(c=>!hand||c!==taken).map(c=>c.home??=[c.x,c.y]):[]];
  s.go(dt);for(const c of s.charges)quick=max(quick,quickness(c));const n=count(1);if(n>most)most=n;
  if(kind==="round"&&s.charges.length===2){const [a,b]=s.charges,t=atan2(b.y-a.y,b.x-a.x);gone+=wrap(t-facing);facing=t}
  if(s.time-told>=.5){
   told=s.time;const [a,b]=s.charges;
   trace.push(kind==="lead"?[s.time,s.at(...SPOT)[3]*TURN,a?around(a.q,SPOT[0]-a.x,SPOT[1]-a.y,a.vx,a.vy)[2]*TURN:0]:kind==="meet"||kind==="apart"||kind==="round"?[s.time,b?hypot(a.x-b.x,a.y-b.y):0]:kind==="plates"?[s.time,quickness(a)]:[s.time,n,-count(-1)]);
   if(trace.length>1400)trace.splice(0,400)
  }
  const empty=!s.charges.length;if(kind==="beams"?s.time>70&&empty:empty&&s.time>3){rest+=dt;if(rest>30)over=true}
 }
 function tick(dt){if(!s||over)begin();forward(clamp(dt,0,.05)*QUICK*+value("Pace"));draw();return !over}

 // --- The picture ------------------------------------------------------------------------------------
 const write=(g,t,x,y,c="#cfe0ea",size=12,side="center")=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.85)";g.strokeText(t,x,y);g.fillStyle=c;g.fillText(t,x,y)};
 const hue=(a,b=1)=>`hsla(${(a/TAU*360+400)%360},75%,72%,${b})`;
 /** Lines along which all pairs stand the same way. `f` gives the angle and whether pairs agree there, on a grid of nx by ny places. */
 function lines(g,angle,fine,nx,ny,X,Y,wide){
  const D=TAU/LEVELS,paths=Array.from({length:LEVELS},()=>new Path2D());
  for(let j=0;j<ny-1;j++)for(let i=0;i<nx-1;i++){
   const A=j*nx+i,B=A+1,E=A+nx,C=E+1;if(!(fine[A]&&fine[B]&&fine[C]&&fine[E]))continue;
   const a=angle[A],b=a+wrap(angle[B]-a),e=a+wrap(angle[E]-a),c=b+wrap(angle[C]-b);if(abs(c-e-wrap(angle[C]-angle[E]))>1)continue;
   const lo=min(a,b,c,e),hi=max(a,b,c,e);
   for(let m=ceil(lo/D-.5);(m+.5)*D<hi;m++){
    const l=(m+.5)*D,p=[],cut=(u,v,x0,y0,x1,y1)=>{if((u<=l)!==(v<=l)){const f=(l-u)/(v-u);p.push(X(i+x0+f*(x1-x0)),Y(j+y0+f*(y1-y0)))}};cut(a,b,0,0,1,0);cut(b,c,1,0,1,1);cut(c,e,1,1,0,1);cut(e,a,0,1,0,0);
    const path=paths[((m%LEVELS)+LEVELS)%LEVELS];for(let q=0;q+3<p.length;q+=4){path.moveTo(p[q],p[q+1]);path.lineTo(p[q+2],p[q+3])}
   }
  }
  g.lineWidth=wide;g.lineCap="round";paths.forEach((p,m)=>{g.strokeStyle=hue((m+.5)*D,.8);g.stroke(p)})
 }
 const tint=document.createElement("canvas");
 /** Colours for how fast the pairs turn, `w`, on a grid of nx by ny places: warm for anticlockwise and blue for clockwise */
 function shade(g,w,nx,ny,x,y,wide,high,full){
  tint.width=nx;tint.height=ny;const t=tint.getContext("2d"),q=t.createImageData(nx,ny),d=q.data;
  for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const v=w[(ny-1-j)*nx+i],o=4*(j*nx+i),k=1-1/(1+(v/full)**2);d[o]=v>0?255:70;d[o+1]=v>0?150:140;d[o+2]=v>0?60:255;d[o+3]=215*k**.75}
  t.putImageData(q,0,0);g.imageSmoothingEnabled=true;g.drawImage(tint,x,y,wide,high)
 }
 function pair(g,x,y,l,c,n,b=1){
  g.globalAlpha=b;for(const [q,color] of [[-1,MINUS],[1,PLUS]]){g.strokeStyle=g.fillStyle=color;g.lineWidth=max(1.2,l*.17);g.beginPath();g.moveTo(x,y);g.lineTo(x+q*l*c,y-q*l*n);g.stroke();g.beginPath();g.arc(x+q*l*c,y-q*l*n,max(1.4,l*.24),0,TAU);g.fill()}g.globalAlpha=1
 }
 function ball(g,x,y,r,q){g.fillStyle=q>0?"#d9482f":"#3a74cf";g.strokeStyle="rgba(255,255,255,.85)";g.lineWidth=1.5;g.beginPath();g.arc(x,y,r,0,TAU);g.fill();g.stroke();g.strokeStyle="#fff";g.lineWidth=max(2,r*.24);g.lineCap="butt";g.beginPath();g.moveTo(x-r*.55,y);g.lineTo(x+r*.55,y);if(q>0){g.moveTo(x,y-r*.55);g.lineTo(x,y+r*.55)}g.stroke()}
 /** The world w, in a box of W by H pixels. `show` is all, pairs, lines or turning. */
 function scene(g,W,H,w,show="all",view=VIEW,gap=5){
  const k=min(W/view[0],H/view[1]),cx=W/2,cy=H/2,px=x=>cx+x*k,py=y=>cy-y*k,row=w instanceof Wire,halfW=W/2/k,halfH=H/2/k;
  if(row){
   if(show!=="pairs"){
    const nx=2*ceil(halfW)+1,ny=2*ceil(halfH)+1,angle=new Float32Array(nx*ny),fine=new Uint8Array(nx*ny),turn=new Float32Array(nx*ny),x0=-(nx-1)/2,y0=-(ny-1)/2+.5;
    for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const o=j*nx+i,[a,b,v]=w.at(x0+i,y0+j);angle[o]=atan2(b,a);turn[o]=v;fine[o]=1}
    if(show!=="lines")shade(g,turn,nx,ny,px(x0-.5),py(y0+ny-.5),nx*k,ny*k,.16);if(show!=="turning")lines(g,angle,fine,nx,ny,i=>px(x0+i),j=>py(y0+j),1.3)
   }
  }else if(show!=="pairs"){
   const {nx,ny,a,b,u,v,step,x0,y0}=w;
   if(show!=="lines"){const mx=nx>>1,my=ny>>1,turn=new Float32Array(mx*my);for(let j=0;j<my;j++)for(let i=0;i<mx;i++){const o=2*j*nx+2*i,r=a[o]*a[o]+b[o]*b[o];turn[j*mx+i]=(a[o]*v[o]-b[o]*u[o])/max(.25,r)}shade(g,turn,mx,my,px(x0-step/2),py(y0+(ny-.5)*step),nx*step*k,ny*step*k,.13)}
   if(show!=="turning"){const angle=new Float32Array(nx*ny),fine=new Uint8Array(nx*ny);for(let o=0;o<nx*ny;o++){angle[o]=atan2(b[o],a[o]);fine[o]=a[o]*a[o]+b[o]*b[o]>.1}lines(g,angle,fine,nx,ny,i=>px(x0+i*step),j=>py(y0+j*step),1.3)}
  }
  if(show==="all"||show==="pairs"||show==="turning"){
   const n=ceil(halfW/gap),m=ceil(halfH/(gap*.866));
   for(let j=-m;j<=m;j++)for(let i=-n;i<=n;i++){const x=(i+(j&1)/2)*gap,y=(j+(row?.5:0))*gap*.866,p=w.at(x,y),agree=row?1:p[2];if(!row&&w.charges.some(c=>hypot(c.x-x,c.y-y)<2.4))continue;pair(g,px(x),py(y),gap*.3*k*min(1,agree),p[0],p[1],.45+.55*min(1,agree))}
  }
  const r=max(5,min(13,1.5*k));if(row){g.fillStyle="rgba(150,185,205,.16)";g.fillRect(0,cy-r*1.5,W,3*r);for(const c of w.charges())for(const x of [c.x-w.long,c.x,c.x+w.long])if(abs(x)<halfW+3)ball(g,px(x),cy,r*.8,c.q)}else for(const c of w.charges)ball(g,px(c.x),py(c.y),r,c.q);
  return {px,py,k,r}
 }
 function draw(){
  if(!s)first();const [g,W,H]=fit($("TwistStage")),q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,"#050f1a");q.addColorStop(1,"#0a1c2d");g.fillStyle=q;g.fillRect(0,0,W,H);
  const small=W<480,{px,py,k,r}=scene(g,W,H,s,value("Show"),VIEW,small?7:5);
  if(kind==="lead"){g.strokeStyle=GOLD;g.lineWidth=2;for(const d of [r*.75,r*1.3]){g.beginPath();g.arc(px(SPOT[0]),py(SPOT[1]),d,0,TAU);g.stroke()}}
  if(hand&&aim){g.strokeStyle="rgba(255,224,138,.8)";g.lineWidth=2;g.beginPath();g.arc(px(hand[0]),py(hand[1]),r*1.6,0,TAU);g.stroke()}
  if(wire()){g.strokeStyle=GOLD;g.lineWidth=1.6;for(const q of [1,-1]){const [x,y]=near(q);g.beginPath();g.arc(px(x),py(y),r*1.5,0,TAU);g.stroke()}for(const q of [1,-1])write(g,`a compass: ${way(s.compass(q))}`,W-10,q>0?20:H-10,GOLD,small?11:13,"right")}
  if(kind==="plates"){
   // The plate that pushes is like the charge
   g.fillStyle="rgba(170,200,220,.35)";g.fillRect(0,0,6,H);g.fillRect(W-6,0,6,H);const [p,q]=sign()>0?["+","−"]:["−","+"],c=t=>t==="+"?PLUS:MINUS;for(const [t,x] of [[p,18],[q,W-18]]){g.fillStyle="rgba(5,15,26,.8)";g.beginPath();g.arc(x,H/2,12,0,TAU);g.fill();write(g,t,x,H/2+7,c(t),22)}
  }
  words()
 }

 // --- What it says ------------------------------------------------------------------------------
 /** Let go of the charge in hand, or take hold of one */
 const letGo=()=>{grip=hand=aim=taken=null},grab=q=>{taken=q;hand=[q.x,q.y];if(kind!=="lead"&&kind!=="free")meddled=true};
 function words(){
  put("Hold",pinned?"Let them all go":"Hold them all");
  const [a,b]=wire()?[]:s.charges,two=a&&b,lost=!wire()&&s.gone.length>0,where=lost?"over the edge":"both of them",turning=wire()?0:s.at(...SPOT)[3]*TURN;
  const [top,left,ls,right,rs]={
   lead:["How fast the charge goes, and how fast the pairs turn at the ring",percent(quickness(a)),"of light speed",`${num(abs(turning),1)}°`,`in each unit of time, ${turning<0?"clockwise":"anticlockwise"}`],
   meet:["How far apart they are, and how fast they go",two?num(hypot(a.x-b.x,a.y-b.y),1):"gone",two?"in all, from middle to middle":where,percent(two?quickness(a):quick),two?"of light speed":"of light speed, just before"],
   round:["How far apart they are, and how far round they have come",two?num(hypot(a.x-b.x,a.y-b.y),1):"gone",two?"in all, from middle to middle":where,num(abs(gone)/TAU,2),"turns round each other"],
   apart:["How far apart they are, and how fast they go",two?num(hypot(a.x-b.x,a.y-b.y),1):"gone",two?"in all, from middle to middle":"over the edge",percent(two?quickness(a):quick),two?"of light speed":"of light speed, at the most"],
   plates:["How fast the charge goes, and how far it has come",percent(a?quickness(a):quick),a?"of light speed":"of light speed, at the most",a?num(a.x+42,0):"gone",a?"units of length":"over the edge"],
   row:["Which way the pairs above the wire turn, and what a compass says",wire()?way(s.turned[0]/max(1,s.time)):"","pairs, on average so far",wire()?way(s.compass(1)):"","a compass"],
   beams:["How many charges there are",wire()?"":String(count(-1)),"minus",wire()?"":String(count(1)),"plus"],
   free:["How many charges there are",wire()?"":String(count(-1)),"minus",wire()?"":String(count(1)),"plus"]
  }[kind];
  put("Top",top);put("Left",left);put("LeftSay",ls);put("Right",right);put("RightSay",rs);put("Say",say(a,b));graph()
 }
 function say(a,b){
  if(kind==="lead"){
   if(!a)return "The charge has slipped away.";
   return hand&&aim?"You lead the charge. The news of it goes out at light speed, and the lines bend where it has got to. Those bends are light.":hand?"We lead the charge to and fro. The news of it goes out at light speed, and the lines bend where it has got to. Those bends are light.":"You let go, and it goes on by itself. Nothing slows it down."
  }
  if(meddled)return "You took a hand in it, and now it goes another way. Press Start again to see it go by itself.";
  if((kind==="meet"||kind==="round")&&s.gone.length)return "One has gone over the edge.";
  if(kind==="meet")return a&&b?hypot(a.x-b.x,a.y-b.y)>.6*apart()?"Go round one of them, and the pairs make a whole turn. Go round both, and they make none. So far away nothing shows, and in between they pull each other in.":"The nearer they get, the harder they pull.":"They have met, and both are gone. A whole turn one way and a whole turn the other undo each other. What they held runs off, nearly all of it as light.";
  if(kind==="round")return a&&b?abs(gone)<TAU/8?"They start out round each other, as if they were an atom. Light runs out from them all the while.":"The light takes away what keeps them apart, and so they spiral in.":`They fell in after ${num(abs(gone)/TAU,2)} turns. A real atom lasts. Something has to give back what the light takes, as random light does in our atom lab.`;
  if(kind==="apart")return a&&b?"Two alike push each other apart. It takes less twist if they are far from each other.":"They have gone their ways.";
  if(kind==="plates"){if(!a)return `It has reached the other side. It got to ${percent(quick)} of light speed.`;const v=quickness(a);return v<.45?`Far-off plates make the pairs turn a little from each place to the next, all over. That pushes the charge, and it speeds up.`:v<.8?"The push stays the same, but the charge gains less and less from it.":"By now it hardly gains any more. We put in no speed limit for charges, only the rule for the pairs."}
  if(kind==="row"){
   const n=abs(s.turned[0])/PI;return n<1?`Each ${sign()>0?"plus":"minus"} that goes by turns the pairs above the wire by half a turn, ${sign()>0?"anticlockwise":"clockwise"}, and those below by half a turn the other way.`:`The upper pair in a ring has made ${num(n/2,1)} whole turns ${s.turned[0]>0?"anticlockwise":"clockwise"}, and the lower one ${num(abs(s.turned[1])/TAU,1)} ${s.turned[1]>0?"anticlockwise":"clockwise"}. ${s.turned[0]*s.compass(1)>0&&s.turned[1]*s.compass(-1)>0?"A compass agrees.":"A compass doesn’t agree yet."}`
  }
  const n=count(1),m=count(-1);
  if(kind==="beams"){
   if(value("Beams")==="1")return n||m?"Even one beam has bent the pairs so hard that they lost touch.":s.time<45?"One beam on its own. With this shape it goes through and leaves no charge, however strong you make it here.":"It has gone through, and there is no charge.";
   if(n||m)return `Where the beams cross, the pairs are bent so hard that they lose touch. That leaves ${n} plus and ${m} minus${n===m?", as many of each":""}.`;
   return s.time<24&&!most?"Two beams of light on their way.":most?`They have met again, and only light is left. For a while there were ${most} or more of each.`:s.time<45?"The beams go through each other.":"The beams have gone through each other, and there is no charge. They weren’t strong enough."
  }
  return n+m?pinned?"We hold them where they are, so this is the electric field of charges at rest. Drag one about, put in more, or let them all go.":"Now they push and pull each other as they like. Drag any charge about, or put in more.":"All gone. Put in some more."
 }
 function graph(){
  const [g,W,H]=fit($("TwistLine")),t=trace.at(-1)?.[0]??0;let S,key;
  const band=(rows,o)=>{const x1=max(o.wide??40,Math.ceil(t/20)*20),x0=max(0,x1-(o.most??1e9));S=axes(g,W,H,{x0,x1,xt:[0,.25,.5,.75,1].map(f=>x0+f*(x1-x0)),xf:v=>num(v,0),xl:"Time",...o});for(const [i,c,d,w] of rows)line(g,trace.filter(p=>p[0]>=x0).map(p=>[S.x(p[0]),S.y(clamp(p[i],o.y0,o.y1))]),css(c),w??2.2,d)};
  if(kind==="lead"){const y=max(1,...trace.slice(-320).flatMap(p=>[abs(p[1]),abs(p[2])])),h=y>4?ceil(y/2)*2:ceil(y);band([[2,"--sub",[4,4],1.4],[1,"--sea",[]]],{y0:-h,y1:h,yt:[-h,0,h],yf:v=>signed(v,0)+"°",most:160,wide:160});key=[["--sea","how fast the pairs at the ring turn"],["--sub","dashed: if news took no time"]]}
  else if(kind==="meet"||kind==="apart"||kind==="round"){const y=Math.ceil(max(apart(),...trace.map(p=>p[1]))/20)*20;band([[1,"--sea",[]]],{y0:0,y1:y,yt:[0,y/2,y],yf:v=>num(v,0)});key=[["--sea","how far apart they are"]]}
  else if(kind==="plates"){band([[1,"--sea",[]]],{y0:0,y1:1.1,yt:[0,.5,1],yf:v=>percent(v),wide:60});line(g,[[S.L,S.y(1)],[S.right,S.y(1)]],css("--amber"),1.4,[5,4]);key=[["--sea","speed of the charge"],["--amber","dashed: light speed"]]}
  else if(kind==="row"){const y=max(2,ceil(max(...trace.flatMap(p=>[abs(p[1]),abs(p[2])]),abs(s.compass(1)*t/TAU))));band([[1,"--sea",[]],[2,"--lilac",[]]],{y0:-y,y1:y,yt:[-y,0,y],yf:v=>signed(v,0)});const T=S.x;for(const q of [1,-1])line(g,[[T(0),S.y(0)],[T(t),S.y(s.compass(q)*t/TAU)]],css("--amber"),1.4,[4,4]);key=[["--sea","turns made by the upper pair in a ring"],["--lilac","and by the lower one"],["--amber","dashed: what a compass says"]]}
  else{const y=max(2,most,...trace.map(p=>max(p[1],-p[2])));band([[1,"--amber",[]],[2,"--sea",[]]],{y0:-y,y1:y,yt:[-y,0,y],yf:v=>num(abs(v),0),wide:80});key=[["--amber","plus, upwards"],["--sea","minus, downwards"]]}
  const html=key.map(([c,t])=>`<span><i style="background:var(${c})"></i>${t}</span>`).join("");if($("TwistKey").innerHTML!==html)$("TwistKey").innerHTML=html;
  $("TwistLine").setAttribute("aria-label",`${$("TwistTop").textContent}: ${$("TwistLeft").textContent} ${$("TwistLeftSay").textContent}, ${$("TwistRight").textContent} ${$("TwistRightSay").textContent}.`)
 }

 // --- Controls ------------------------------------------------------------------------------------
 const ROWS={Sign:["lead","plates","row"],Apart:["meet","apart","round"],Plates:["plates"],Strong:["beams"],Beams:["beams"],Speed:["row"],Crowd:["row"],Add:["free"]};
 function controls(){
  kind=value("Kind");for(const [k,where] of Object.entries(ROWS))$("Twist"+k+"Row").hidden=!where.includes(kind);
  const out=(k,t)=>{put(k+"Out",t);$("Twist"+k).setAttribute("aria-valuetext",t)};out("Apart",num(apart(),0));out("Plates",`${num(plates()*TURN,1)}°`);out("Strong",num(strong(),1));out("Speed",`${num(100*speed(),0)}% of light speed`);out("Crowd",`${crowd()} in the length of 100`);
  $("TwistStage").style.cursor=wire()?"default":"grab"
 }
 /** For those who don't want things to move: go on to where there is something to see */
 const settle=()=>{const end={lead:58,meet:apart()*1.6,round:apart()*3,apart:30,plates:45,row:150,beams:value("Beams")==="1"?40:36,free:6}[kind];while(s.time<end)forward(.5)};
 function first(){controls();begin();if(calm())settle()}
 const restart=()=>{first();if(!playing)draw()},run=()=>{first();draw();if(!playing)toggle()};
 function look(q){for(const [k,v] of Object.entries({Show:"all",Sign:1,Apart:24,Plates:6,Strong:8,Beams:2,Speed:20,Crowd:10,Pace:1,...q}))$("Twist"+k).value=String(v);run()}
 const looks={lead:()=>look({Kind:"lead"}),meet:()=>look({Kind:"meet"}),apart:()=>look({Kind:"apart",Apart:12}),round:()=>look({Kind:"round",Apart:D.set.round[0]}),plates:()=>look({Kind:"plates"}),row:()=>look({Kind:"row"}),minus:()=>look({Kind:"row",Sign:-1}),beams:()=>look({Kind:"beams"}),alone:()=>look({Kind:"beams",Beams:1,Strong:13}),free:()=>look({Kind:"free"})};
 function add(q){
  if(!s||s.charges.length>=10)return;let best=null,far=-1;for(let i=0;i<40;i++){const x=70*(dice(seed*7+i+s.n)-.5),y=44*(dice(seed*3+i*1.7+s.n)-.5),d=min(...s.charges.map(c=>hypot(c.x-x,c.y-y)),30);if(d>far){far=d;best=[x,y]}}
  s.put(q,...best);rest=0;over=false;if(!playing)toggle()
 }
 function setup(){
  for(const k of ["Kind","Sign","Beams"])$("Twist"+k).onchange=restart;for(const k of ["Apart","Plates","Strong","Speed","Crowd"])$("Twist"+k).oninput=restart;$("TwistShow").onchange=()=>{if(!playing)draw()};
  $("TwistAgain").onclick=run;$("TwistPlus").onclick=()=>add(1);$("TwistMinus").onclick=()=>add(-1);$("TwistHold").onclick=()=>{pinned=!pinned;for(const c of s?.charges??[])delete c.home;words();if(!playing)toggle()};for(const k of Object.keys(looks))$("Twist"+k[0].toUpperCase()+k.slice(1)+"Show").onclick=looks[k];
  const c=$("TwistStage"),place=e=>{const b=c.getBoundingClientRect(),k=min(b.width/VIEW[0],b.height/VIEW[1]);return [clamp((e.clientX-b.left-b.width/2)/k,-44,44),clamp(-(e.clientY-b.top-b.height/2)/k,-29,29)]};
  /** The charge nearest to a place, if one is near enough to take hold of */
  const take=([x,y])=>wire()||!s?null:s.charges.map(c=>[hypot(c.x-x,c.y-y),c]).filter(([d])=>d<GRAB).sort((p,q)=>p[0]-q[0])[0]?.[1]??null;
  c.addEventListener("touchstart",e=>{if(take(place(e.touches[0])))e.preventDefault()},{passive:false});
  c.onpointerdown=e=>{const p=place(e),q=take(p);if(!q)return;grab(q);grip=e.pointerId;aim=p;c.setPointerCapture(e.pointerId);if(!playing)toggle()};
  c.onpointermove=e=>{if(grip===e.pointerId)aim=place(e)};c.onpointerup=c.onpointercancel=c.onlostpointercapture=e=>{if(grip===e.pointerId)letGo()};
  c.onkeydown=e=>{if(["Escape","Enter"," "].includes(e.key)&&hand){e.preventDefault();letGo();return}const d={ArrowLeft:[-4,0],ArrowRight:[4,0],ArrowUp:[0,4],ArrowDown:[0,-4]}[e.key];if(!d||wire()||!s?.charges.length)return;e.preventDefault();const q=s.charges[0];if(!hand||!aim)grab(q);const [x,y]=aim??hand;aim=[clamp(x+d[0],-44,44),clamp(y+d[1],-29,29)];if(!playing)toggle()};controls();
  D.held.slice(1).forEach(([d,e],i)=>{const [o,f]=D.held[i];fill("TwistPullRows",[`${num(o,1)} to ${num(d,1)}`,num(e-f,2),num(TAU*Math.log(d/o),2)])});
  put("Fastest",percent(max(...D.pushedfine)));put("Light",percent(D.meet.light));put("Narrow",`${D.narrow[0][0]} plus and ${D.narrow[0][1]} minus`);put("Round",num(D.round[1],2));
  D.set.side.forEach((v,i)=>fill("TwistSideRows",[v?`${num(100*v,0)}%`:"at rest",num(D.side[i]/D.side[0],2),num(1/Math.sqrt(1-v*v),2)]));
  D.set.strong.forEach((e,i)=>fill("TwistBeamRows",[num(e,1),num(D.one[i][0],0),`${D.two[i][0]} and ${D.two[i][1]}`]));
  D.set.places.forEach((y,i)=>fill("TwistTurnRows",[`${num(abs(y),0)} ${y>0?"above":"below"}`,...["plus","minus"].flatMap(k=>D.led[k][i].map(w=>signed(w*TURN,0)+"°"))]));
  for(const [k,t] of [["usual","as in the table above"],["finer","the same, on a grid twice as fine"],["shorter","shorter pulses"],["waves","shorter waves"],["narrower","narrower beams"]])fill("TwistShapeRows",[t,`${D.shapes[k][0]} and ${D.shapes[k][1]}`])
 }
 function show(part){(looks[part]??looks.lead)()}
 return {draw,tick,start(){if(!s)first()},setup,show,scene}
})();
