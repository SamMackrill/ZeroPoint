// --- Can one thing have a charge and an electron's spin? ---
const bothData=/*BOTH*/;
const halves=(()=>{
 const D=bothData,{World}=BothWorld,TAU=2*Math.PI,{sin,cos,sqrt,min,max,abs,round,floor,hypot,atan2,PI,tanh}=Math,clamp=(v,a,b)=>max(a,min(b,v)),LEAN=.36,LOOK=.5,E=D.set.electron,WALK=70;
 const PLUS="#ff9e5c",MINUS="#5cb0ff",GOLD="#ffd76a",LILAC="201,173,255",STATES={};
 let kind="turn",which="small",s=null,had=1,phase=0,was=0,round_=0,trace=[],told=0,job=0,busy=false,goal=0,owed=0,look=null,yaw=LOOK,tilt=LEAN,wide=2,core=1,unit=2,most=1,drawn={count:-1},specks=[],flow=null,flowed=-1,jolts=0;
 const put=(k,t)=>{const e=$("Both"+k);if(e.textContent!==t)e.textContent=t},value=k=>$("Both"+k).value,wrap=a=>a-TAU*round(a/TAU),mean=(a,b)=>a.map((v,i)=>(v+b[i])/2);

 // --- What goes on ----------------------------------------------------------------------------------
 function state(k){
  if(STATES[k])return STATES[k];const q=D.states[k],rows={};for(const [n,{at,v}] of Object.entries(q.rows)){const b=atob(v),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);rows[n]={at,v:new Int16Array(u.buffer)}}return STATES[k]={...q,rows}
 }
 function begin(){
  ++job;busy=false;owed=goal=told=phase=round_=jolts=0;trace=[];const q=state(which);s=new World({size:q.size,m:q.m,h:q.h,hold:q.hold,dt:min(.3,.6/q.rate,.24/q.m)}).load(q);had=s.spin()[2];wide=s.wide();core=s.core();unit=min(wide,.2*s.half[0]);flowed=-1;if(!ruler[which]){measure();ruler[which]=hypot(...runsAt(near()))||1}if(kind==="bare")s.bare();if(kind==="jolt"){jolt();had=s.spin()[2]}most=0;for(let i=0;i<s.sites;i++)most=max(most,s.much(i));was=phase=turn(near());drawn.count=flowed=-1;scatter();note()
 }
 const jolt=()=>{s.jolt(.15,++jolts);drawn.count=-1};
 /** A place at the edge of the wave where the pairs still agree well enough to say how they point */
 const near=()=>[max(wide,core+.6),0,0].map((v,a)=>v+(s.charges[0]?.x[a]??0));
 /** How the pairs in the wave at a site are turned: where a rod is now that lay along x at first. All pairs are taken to point straight away from the charge. */
 const N=[0,0,0];
 function rod(i,ahead,o){
  if(!s.charges.length&&kind==="bare"){const {s:q,v}=s,t=4*i,a=q[t]+ahead*v[t],b=q[t+1]+ahead*v[t+1],c=q[t+2]+ahead*v[t+2],d=q[t+3]+ahead*v[t+3],l=a*a+b*b+c*c+d*d+1e-30;o[0]=(a*a+b*b-c*c-d*d)/l;o[1]=2*(b*c+a*d)/l;o[2]=2*(b*d-a*c)/l;return o}
  s.pointing(i,ahead,N);const [x,y,z]=s.place(i),r=hypot(x,y),R=hypot(r,z),c=r>1e-9?x/r:1,d=r>1e-9?y/r:0,l=hypot(N[0],N[1]),a=l>1e-9?N[0]/l:1,b=l>1e-9?-N[1]/l:0,C=(z*N[2]+r*l)/R,S=(r*N[2]-z*l)/R;o[0]=c*a*C-d*b;o[1]=d*a*C+c*b;o[2]=-a*S;return o
 }
 const T=[0,0,0];let common=null;
 /** The same between sites, and how much of the wave there is. Where pairs don't agree at all we can't tell, but the whole wave turns in step, so take what we see at its edge. */
 function rods(x,ahead=0){
  const {half,off}=s,o=[0,0,0];let i=0,much=0;const f=x.map((v,a)=>{const g=v+half[a],l=clamp(floor(g),0,s.size[a]-2);i+=l*off[a];return g-l});
  for(let k=0;k<8;k++){const w=(k&1?f[0]:1-f[0])*(k&2?f[1]:1-f[1])*(k&4?f[2]:1-f[2]);if(!w)continue;const j=i+(k&1?off[0]:0)+(k&2?off[1]:0)+(k&4?off[2]:0),p=3*j,sure=w*min(1,8*(s.p[p]**2+s.p[p+1]**2+s.p[p+2]**2));rod(j,ahead,T);much+=w*s.much(j);for(let a=0;a<3;a++)o[a]+=sure*T[a]}if(common){o[0]+=.06*cos(common[0]);o[1]+=.06*sin(common[0])}const l=hypot(...o)||1;return {way:o.map(v=>v/l),much}
 }
 const turn=(x,ahead)=>{const {way}=rods(x,ahead);return atan2(way[1],way[0])};
 function note(){told=s.time;trace.push([s.time*s.m,s.spin()[2]/had,s.around()/had]);if(trace.length>3000)trace.splice(0,1000)}
 function step(){s.step();const a=turn(near());phase+=wrap(a-was);was=a;if(s.time-told>=.6/s.m)note()}
 const over=()=>kind==="walk"&&round_>=2*TAU,enough=()=>({turn:4,jolt:16,bare:8}[kind]??0)/s.m;
 /** Units of time in a second, so that the pairs turn once in about four seconds */
 const quick=()=>TAU/state(which).rate/4*(kind==="jolt"?2.5:1)*+value("Pace");
 function forward(dt){if(kind==="walk"){round_=min(2*TAU,round_+dt*WALK*PI/180*+value("Pace"));return}owed+=dt*quick();const t=performance.now();while(owed>=s.dt){if(performance.now()-t>26){owed=min(owed,.9*s.dt);break}step();owed-=s.dt}}
 function tick(dt){if(!s)begin();++job;busy=false;goal=0;const d=clamp(dt,0,.05);forward(d);if(value("Show")==="runs"&&kind!=="walk")run(d);if(kind==="walk"){$("BothRound").value=String(round(round_/PI*180));walked()}picture();return !over()}
 /** Work ahead a little at a time, so that the page doesn't stop. If the view is hidden, wait until it is drawn again. */
 function ahead(to){goal=to;const mine=++job;busy=true;const go=()=>{if(mine!==job)return;if(root.hidden||$("View_both").hidden){busy=false;return}const t=performance.now();while(s.time<goal&&performance.now()-t<30)step();if(s.time<goal)setTimeout(go,0);else{goal=0;busy=false;draw()}};setTimeout(go,0)}

 // --- Where the energy runs -----------------------------------------------------------------------
 const somewhere=()=>{const z=2*Math.random()-1,a=TAU*Math.random(),q=sqrt(1-z*z),r=.4*wide+Math.random()**1.4*(min(s.half[0]-4,4.6*wide)-.4*wide);return {x:[r*q*cos(a),r*q*sin(a),r*z],age:Math.random()*4,path:[]}};
 function scatter(){specks=Array.from({length:340},somewhere)}
 function runsAt(x){const {half,off,size}=s;let i=0;for(let a=0;a<3;a++)i+=clamp(round(x[a]+half[a]),0,size[a]-1)*off[a];return [flow[3*i],flow[3*i+1],flow[3*i+2]]}
 function measure(){if(flowed>=0&&s.count-flowed<14)return;flow=s.flows();flowed=s.count}
 function run(dt){
  measure();const full=ruler[which];for(const [n,q] of specks.entries()){const f=runsAt(q.x),l=hypot(...f)||1e-30,v=7*wide/2*tanh((l/full)**.35)*(l/full>2e-3);q.age+=dt;q.lit=clamp((l/full)**.35,0,1);q.path.push([...q.x]);if(q.path.length>13)q.path.shift();for(let a=0;a<3;a++)q.x[a]+=dt*v*f[a]/l;if(q.age>4){specks[n]=somewhere();specks[n].age=0}}
 }
 /** How much energy runs at the edge of the wave, with the charge there: what we measure the rest by */
 const ruler={};

 // --- The picture ------------------------------------------------------------------------------------
 const sphere=n=>Array.from({length:n},(_,i)=>{const z=1-(2*i+1)/n,r=sqrt(1-z*z),a=i*PI*(3-sqrt(5));return [r*cos(a),r*sin(a),z]}),SEEDS=sphere(24);
 const RINGS=[[1.35,0,10],[.62,0,5],[1.15,.72,7],[1.15,-.72,7]];
 const write=(g,t,x,y,c="#cfe0ea",px=12,side="center")=>{g.font=`600 ${px}px system-ui,sans-serif`;g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.85)";g.strokeText(t,x,y);g.fillStyle=c;g.fillText(t,x,y)};
 /** Lines through a field, followed from x until they leave or come back in */
 function follow(x,field,way,stop){const p=[...x],path=[[...p]],F=[0,0,0],lim=s.half[0]-4.5;for(let i=0;i<90;i++){field(p,F);let l=hypot(...F);if(l<1e-7)break;const m=p.map((v,a)=>v+way*.35*F[a]/l);field(m,F);l=hypot(...F);if(l<1e-7)break;for(let a=0;a<3;a++)p[a]+=way*.7*F[a]/l;path.push([...p]);if(p.some(v=>abs(v)>lim)||i>3&&hypot(...p)<stop)break}return path}
 function lines(){
  if(drawn.count>=0&&s.count-drawn.count<(which==="electron"?6:3))return drawn;const electric=(x,o)=>s.field(x,o),magnetic=(x,o)=>s.magnetism(x,o),e=[],b=[];
  if(s.charges.length){const mid=s.charges[0].x,far=s.half[0]-4.6;for(const d of SEEDS)e.push(core>3?follow(d.map((v,j)=>v*(far+min(3,far*(1/max(...d.map(abs))-1)))),electric,-1,core+1.4):follow(d.map((v,j)=>v*max(1.4,core+.5)+mid[j]),electric,1,0));for(const [t,n,way] of [[.28,5,1],[.7,8,1],[1.1,8,1],[.28,5,-1],[.7,8,-1]])for(let i=0;i<n;i++){const a=(i+(t===.7?.5:0))/n*TAU,x=[sin(t)*cos(a),sin(t)*sin(a),way*cos(t)].map((v,j)=>v*(core>3?core+2:.95*wide)+mid[j]);b.push(follow(x,magnetic,way,core>3?core+1.4:.75*wide))}}
  return drawn={count:s.count,e,b}
 }
 const glow=document.createElement("canvas");glow.width=glow.height=64;{const t=glow.getContext("2d"),q=t.createRadialGradient(32,32,0,32,32,32);q.addColorStop(0,"rgba(90,215,255,.95)");q.addColorStop(.45,"rgba(60,170,255,.4)");q.addColorStop(1,"rgba(40,120,255,0)");t.fillStyle=q;t.fillRect(0,0,64,64)}
 function view(W,H,{turn=yaw,lean=tilt,size=min(s.half[0]-1.4,4.1*wide)}={}){const a=cos(turn),b=sin(turn),c=cos(lean),d=sin(lean),k=min(W/2/size,H/2/size/.93),cx=W/2,cy=H/2;return {k,at:([x,y,z])=>{const q=a*y-b*x;return [cx+(a*x+b*y)*k,cy-(z*c+q*d)*k,z*d-q*c]}}}
 function strokes(g,v,paths,colour,wide_,front){
  const sheets=[new Path2D(),new Path2D(),new Path2D()],far=s.half[0];for(const path of paths){const n=path.length;let from=v.at(path[0]),p=n>1?v.at(path[1]):from;for(let i=1;i<n;i++){const next=i+1<n?v.at(path[i+1]):p,to=mean(p,next);if((p[2]>0)===front){const t=sheets[clamp(floor((p[2]/far+1)*1.5),0,2)];t.moveTo(from[0],from[1]);t.quadraticCurveTo(p[0],p[1],to[0],to[1])}from=to;p=next}}
  g.lineCap="round";for(const [i,t] of sheets.entries()){g.strokeStyle=`rgba(${colour},${.2+.24*i})`;g.lineWidth=wide_*(.8+.3*i);g.stroke(t)}
 }
 /** The wave as a ribbon round the charge, for somebody who walks round and keeps facing it. One edge is where the wave stands upright. */
 const upright=(a,lead)=>lead/2-a/2,R=()=>max(2.35*unit,core+.9*unit),B=()=>.62*unit;
 function edge(a,lead,m=1){const t=upright(a,lead),r=R()+m*B()*sin(t);return [r*cos(a),r*sin(a),m*B()*cos(t)]}
 function ribbon(items,g,v,lead,to){
  const n=120,part=min(to,TAU),k=max(2,round(n*part/TAU));for(let i=0;i<k;i++){const a=part*i/k,b=part*(i+1)/k,c=[edge(a,lead),edge(b,lead),edge(b,lead,-1),edge(a,lead,-1)].map(v.at),m=(a+b)/2,t=upright(m,lead),z=v.at([R()*cos(m),R()*sin(m),0])[2],lit=.32+.4*abs(sin(t+.6));
   items.push([z,()=>{g.fillStyle=`rgba(${110+110*lit},${120+90*lit},${190+65*lit},.62)`;g.beginPath();c.forEach((p,j)=>j?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));g.closePath();g.fill()}])}
  const steps=round(2*n*to/TAU/2);for(let i=0;i<steps;i++){const a=to*i/steps,b=to*(i+1)/steps,p=v.at(edge(a,lead)),q=v.at(edge(b,lead)),first=a<TAU;items.push([(p[2]+q[2])/2+.05,()=>{g.strokeStyle=first?GOLD:"#ff9d4d";g.lineCap="round";g.lineWidth=max(2,.16*v.k);g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(q[0],q[1]);g.stroke()}])}
 }
 function ball(g,p,r,colour){const q=g.createRadialGradient(p[0]-r*.35,p[1]-r*.4,r*.1,p[0],p[1],r);for(const [k,c] of colour)q.addColorStop(k,c);g.fillStyle=q;g.beginPath();g.arc(p[0],p[1],r,0,TAU);g.fill()}
 const RED=[[0,"#ffb09a"],[.55,"#d9482f"],[1,"#7d2214"]],AMBER=[[0,"#fff6cf"],[.5,GOLD],[1,"#b67d12"]];
 /** The thing in a box of W by H pixels */
 function scene(g,W,H,{show="all",turn=yaw,lean=tilt,size,lead=phase,ahead=0,walker=null}={}){
  if(walker!==null)show="ribbon";const v=view(W,H,{turn,lean,size}),{at,k}=v,items=[],strip=show==="ribbon",{e,b}=lines(),pale=strip||show==="runs";
  g.strokeStyle="rgba(150,195,225,.13)";g.lineWidth=1;for(const r of [1,2,3].map(n=>n*s.half[0]/3.6)){g.beginPath();for(let i=0;i<=72;i++){const p=at([r*cos(i/72*TAU),r*sin(i/72*TAU),0]);if(i)g.lineTo(p[0],p[1]);else g.moveTo(p[0],p[1])}g.stroke()}
  g.globalAlpha=pale?.35:1;strokes(g,v,e,"255,176,116",1.1,false);if(!strip)strokes(g,v,b,LILAC,1.5,false);g.globalAlpha=1;
  // The wave as a cloud
  g.globalCompositeOperation="lighter";const px=k*2.6;for(let i=0;i<s.sites;i++){const m=s.much(i)/most;if(m<.012)continue;const p=at(s.place(i));g.globalAlpha=min(1,.13*m**.75/max(1,wide/2)**1.6);g.drawImage(glow,p[0]-px/2,p[1]-px/2,px,px)}g.globalAlpha=1;g.globalCompositeOperation="source-over";
  // A weak charge has no one place inside the wave. So show where its field seems to come from.
  if(s.charges.length){const c=s.charges[0],x=core>3?s.source(c):c.x,p=at(x),r=max(5,.42*k);items.push([p[2],()=>{if(core>3){const G=g.createRadialGradient(p[0],p[1],0,p[0],p[1],core*k*.34);G.addColorStop(0,"rgba(240,96,60,.75)");G.addColorStop(1,"rgba(217,72,47,0)");g.fillStyle=G;g.beginPath();g.arc(p[0],p[1],core*k*.34,0,TAU);g.fill()}else ball(g,p,r,RED);g.strokeStyle="#fff";g.lineWidth=max(1.4,r*.2);g.lineCap="butt";g.beginPath();g.moveTo(p[0]-r*.5,p[1]);g.lineTo(p[0]+r*.5,p[1]);g.moveTo(p[0],p[1]-r*.5);g.lineTo(p[0],p[1]+r*.5);g.stroke()}])}
  const body=(x,n,l,f)=>{const p=at(x),q=at(x.map((c,i)=>c+l*n[i])),m=at(x.map((c,i)=>c-l*n[i]));items.push([p[2],()=>{g.globalAlpha=f;g.lineCap="round";for(const [t,color] of q[2]>m[2]?[[m,MINUS],[q,PLUS]]:[[q,PLUS],[m,MINUS]]){g.strokeStyle=g.fillStyle=color;g.lineWidth=max(1.2,.17*l*k);g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(t[0],t[1]);g.stroke();g.beginPath();g.arc(t[0],t[1],max(1.5,.27*l*k)*(1+.012*t[2]),0,TAU);g.fill()}g.globalAlpha=1}])};
  common=[lead];const mid=s.charges[0]?.x??[0,0,0];if(show!=="runs")for(const [r,t,n] of RINGS)for(let i=0;i<n;i++){const a=(i+(t<0?.5:0))/n*TAU,x=[cos(t)*cos(a),cos(t)*sin(a),sin(t)].map(c=>c*r*wide).map((c,j)=>c+mid[j]),{way}=rods(x,ahead);body(x,way,.3*unit,strip?.5:1)}common=null;
  if(show==="runs")for(const q of specks){const p=at(q.x);if(q.path.length<2)continue;items.push([p[2],()=>{const f=q.lit*min(1,q.age*2,(4-q.age)*2);if(f<.03)return;g.strokeStyle=`rgba(255,226,140,${.95*f})`;g.lineWidth=max(1.2,.13*k);g.lineCap="round";g.beginPath();q.path.concat([q.x]).forEach((x,i)=>{const t=at(x);if(i)g.lineTo(t[0],t[1]);else g.moveTo(t[0],t[1])});g.stroke()}])}
  if(strip){
   const to=walker??2*TAU;if(to>.02)ribbon(items,g,v,lead,to);
   if(walker!==null){const x=edge(walker,lead),p=at(x),o=at([R()*cos(walker),R()*sin(walker),0]);items.push([p[2]+.1,()=>{g.strokeStyle="#fff";g.lineWidth=2;g.beginPath();g.moveTo(o[0],o[1]);g.lineTo(p[0],p[1]);g.stroke();ball(g,p,max(5,.36*k),AMBER)}]);person(items,g,v,walker)}
   else for(const m of [0,1]){const a=lead+m*TAU,p=at(edge(a,lead));if(!m)items.push([p[2]+.1,()=>ball(g,p,max(5,.36*k),AMBER)])}
  }
  items.sort((p,q)=>p[0]-q[0]);for(const [,f] of items)f();g.globalAlpha=pale?.35:1;strokes(g,v,e,"255,176,116",1.1,true);if(!strip)strokes(g,v,b,LILAC,1.5,true);g.globalAlpha=1;return v
 }
 /** Somebody who walks round and keeps facing the charge */
 function person(items,g,v,a){const r=R()+B()+.9*unit,h=.62*unit,x=[r*cos(a),r*sin(a),0],foot=v.at([x[0],x[1],-.5*h]),head=v.at([x[0],x[1],.75*h]),l=foot[1]-head[1],nose=v.at([(r-.2*unit)*cos(a),(r-.2*unit)*sin(a),.75*h]);items.push([head[2],()=>{g.strokeStyle=g.fillStyle="#f2f6fa";g.lineCap="round";g.lineWidth=max(2.5,.17*l);g.beginPath();g.moveTo(head[0],head[1]+.22*l);g.lineTo(foot[0],foot[1]-.35*l);g.lineTo(foot[0]-.14*l,foot[1]);g.moveTo(foot[0],foot[1]-.35*l);g.lineTo(foot[0]+.14*l,foot[1]);g.stroke();g.beginPath();g.arc(head[0],head[1],.17*l,0,TAU);g.fill();g.lineWidth=max(1.5,.07*l);g.beginPath();g.moveTo(head[0],head[1]);g.lineTo(nose[0],nose[1]);g.stroke()}])}
 const night=(g,W,H)=>{const q=g.createRadialGradient(W/2,H*.45,10,W/2,H*.5,W*.7);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H)};
 function picture(){
  if(!s)first();if(!playing&&goal&&!busy)ahead(goal);const [g,W,H]=fit($("BothStage")),show=value("Show");night(g,W,H);if(show==="runs"&&kind!=="walk"){measure();if(!playing)for(let i=0;i<12;i++)run(.05)}
  const a=kind==="walk"?0:owed;scene(g,W,H,{show,ahead:a,lead:phase+(a?wrap(turn(near(),a)-was):0),walker:kind==="walk"?round_:null});words()
 }
 function draw(){picture();charts()}

 // --- What it says ------------------------------------------------------------------------------
 function walked(){const t=round_/PI*180;put("RoundOut",`${num(t,0)}°`);$("BothRound").setAttribute("aria-valuetext",`${num(round_/TAU,2)} rounds`)}
 function words(){
  const q=trace.at(-1),set=(lh,l,ls,rh,r,rs)=>{put("LeftHead",lh);put("Left",l);put("LeftSay",ls);put("RightHead",rh);put("Right",r);put("RightSay",rs)},turns=phase/TAU;
  if(kind==="walk"){
   const c=cos(upright(round_,0)),n=round_/TAU;set("You have gone round",num(n,2),n>.995&&n<1.005?"time":"times","The wave is",c>.97?"upright":c<-.97?"upside down":"tipping",c>.97&&n>1?"as at the start":"to you");
   put("Say",n<.02?"Time stands still. Walk round the charge, and keep facing it. The gold ball marks where the wave stands upright to begin with.":n<.97?"As you go, the pairs seem to turn, because you turn. The wave counts that by halves, so the gold ball tips over.":n<1.03?"You are back, and the pairs look as they did. But the ball is at the bottom: the wave is upside down. It doesn’t fit yet.":n<1.97?"The second time round it goes on tipping over, the same way. The gold line runs along the other side of the ribbon now.":"After two rounds everything fits, and the gold line has closed. It is one single line that goes round twice.");
  }else{
   set("The pairs turn",num(100*q[1],0)+"%","as much as at the start","The energy that runs round makes",num(100*q[2],0).replace("−0","0")+"%","of that as spin");
   put("Say",kind==="bare"?"The charge is gone, and so are its field and the magnet. The pairs go on turning just as much, but nothing runs round. So there is no spin.":kind==="jolt"?s.time*s.m<3?"We pushed everything in the wave about at random.":"It wobbles, and gives off a few ripples. But the spin stays, and it doesn’t fall apart.":value("Show")==="runs"?`The streaks show which way energy runs. It goes round and round, also outside the wave, where the two fields cross. That is the spin. ${{small:"Here two thirds of it are in the crossed fields.",middle:"Here half of it is in the crossed fields.",electron:"With so weak a charge most of it is in the wave itself, and about a quarter in the crossed fields."}[which]}`:value("Show")==="ribbon"?"This is the wave as you would see it if you walked round, facing the charge. The gold ball runs along the edge, and needs two rounds to get back.":turns<.6?"The pairs in the middle turn, all in step. The charge’s field, in orange, stays as it is.":"The turning makes a magnetic field, in lilac. It comes out at the top and goes back in at the bottom.")
  }
  graph()
 }
 function graph(){
  const walk=kind==="walk",[g,W,H]=fit($("BothLine"));if(walk){
   const a=axes(g,W,H,{x0:0,x1:2,y0:-1.2,y1:1.2,yt:[-1,0,1],yf:v=>v>0?"up":v<0?"down":"flat",xt:[0,.5,1,1.5,2],xf:v=>num(v,1),xl:"Rounds"}),p=[];for(let i=0;i<=160;i++)p.push([a.x(i/80),a.y(cos(i/80*PI))]);line(g,p,css("--line"),2);const k=round(round_/TAU*80);if(k>0)line(g,p.slice(0,k+1),css("--amber"),3);g.fillStyle=css("--amber");g.beginPath();g.arc(a.x(round_/TAU),a.y(cos(round_/2)),5,0,TAU);g.fill();$("BothKey").innerHTML='<span style="color:var(--amber)">how the wave stands, to you</span>';return}
  const t1=trace.at(-1)[0],w=max(8,min(60,t1)),gap=w>30?10:w>14?5:2,t0=max(0,t1-w),a=axes(g,W,H,{x0:t0,x1:t0+w,y0:0,y1:1.2,yt:[0,.5,1],yf:v=>num(100*v,0)+"%",xt:[0,1,2,3,4,5,6,7].map(i=>(Math.ceil(t0/gap)+i)*gap).filter(v=>v<=t0+w),xf:v=>num(v,0),xl:"Units of time"}),lay=(k,c)=>line(g,trace.filter(q=>q[0]>=t0).map(q=>[a.x(q[0]),a.y(clamp(q[k],0,1.2))]),css(c),2.6);lay(1,"--sea");lay(2,"--amber");$("BothKey").innerHTML='<span style="color:var(--sea)">how much the pairs turn</span><span style="color:var(--amber)">the spin that runs round</span>'
 }
 const FIRMS=[...new Set(D.rules.map(r=>r.h))].sort((a,b)=>a-b),HOLDS=[...new Set(D.rules.map(r=>r.hold))].sort((a,b)=>a-b),TINTS=["--lilac","--sea","--amber","--blue"];
 /** How many times an electron's charge it takes for one quantum to have this much spin here */
 const strong=r=>sqrt(E/r.spin);
 function charts(){
  const wide_=(g,W,H,o)=>{const a=axes(g,W,H,{x0:0,x1:1,...o,xt:[],xl:"How strong the charge is, next to an electron’s"}),x=v=>a.L+Math.log(v)/Math.log(150)*(a.right-a.L);g.fillStyle=css("--sub");g.textAlign="center";g.textBaseline="top";for(const v of [1,3,10,30,100])g.fillText(v,x(v),a.bottom+5);g.textBaseline="alphabetic";return {...a,x}};
  {const [g,W,H]=fit($("BothShares")),a=wide_(g,W,H,{y0:0,y1:1,yt:[0,.5,1],yf:v=>num(100*v,0)+"%"});for(const [k,c] of [[2,"--sea"],[1,"--lilac"],[0,"--amber"]])line(g,D.spins.map(r=>[a.x(strong(r)),a.y(r.shares[k])]),css(c),2.6)}
  {const [g,W,H]=fit($("BothMagnet")),a=axes(g,W,H,{x0:0,x1:1,y0:0,y1:7,yt:[0,2,4,6],yf:v=>num(v,0),xt:[],xl:"How hard the wave is held, k/m"}),x=v=>a.L+Math.log(v/2.6)/Math.log(23/2.6)*(a.right-a.L);g.fillStyle=css("--sub");g.textAlign="center";g.textBaseline="top";for(const v of HOLDS)g.fillText(v,x(v),a.bottom+5);g.textBaseline="alphabetic";line(g,[[a.L,a.y(2.002)],[a.right,a.y(2.002)]],css("--sub"),1.3,[5,5]);for(const [i,h] of FIRMS.entries()){const row=D.rules.filter(r=>r.h===h);line(g,row.map(r=>[x(r.hold),a.y(r.g)]),css(TINTS[i]),2.6);g.fillStyle=css(TINTS[i]);for(const r of row){g.beginPath();g.arc(x(r.hold),a.y(r.g),3,0,TAU);g.fill()}}}
 }

 // --- Controls ------------------------------------------------------------------------------------
 const BUTTONS={turn:"Turn",walk:"Walk",jolt:"Jolt",bare:"Bare"};
 function controls(){for(const [k,b] of Object.entries(BUTTONS))$("Both"+b+"Show").setAttribute("aria-pressed",String(k===kind));$("BothWalkBar").hidden=kind!=="walk";$("BothShow").disabled=kind==="walk";$("BothShow").options[1].disabled=kind==="bare";put("Top",kind==="walk"?"As somebody sees it who walks round":kind==="bare"?"The wave without the charge":"What there is");walked()}
 function first(){begin();controls();if(calm()&&kind!=="walk")ahead(enough())}
 const go=()=>{if(calm()&&playing)pause();first();draw();if(!playing&&!calm())toggle()};
 function see(k,show){kind=k;if(show)$("BothShow").value=show;else if(k==="bare"&&value("Show")==="ribbon")$("BothShow").value="all";yaw=LOOK;tilt=k==="walk"?.55:LEAN;go()}
 const looks={turn:()=>see("turn","all"),walk:()=>see("walk"),jolt:()=>see("jolt","all"),bare:()=>see("bare"),runs:()=>see("turn","runs"),ribbon:()=>see("turn","ribbon"),electron:()=>{which="electron";$("BothCharge").value=which;see("turn","all")}};
 function setup(){
  for(const [k,b] of Object.entries(BUTTONS))$("Both"+b+"Show").onclick=looks[k];$("BothAgain").onclick=go;$("BothShow").onchange=()=>{scatter();if(!playing)draw()};$("BothCharge").onchange=()=>{which=value("Charge");go()};$("BothRuns").onclick=()=>{looks.runs();$("BothStage").scrollIntoView({block:"center",behavior:calm()?"auto":"smooth"})};
  $("BothRound").oninput=()=>{if(playing)pause();round_=+value("Round")*PI/180;walked();picture()};
  const c=$("BothStage");c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);look=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};
  c.onpointermove=e=>{if(look?.[0]!==e.pointerId)return;yaw=look[3]-(e.clientX-look[1])*.008;tilt=clamp(look[4]+(e.clientY-look[2])*.006,-PI/2,PI/2);if(!playing)picture()};c.onpointerup=c.onpointercancel=c.onlostpointercapture=()=>{if(look){look=null;if(!playing)picture()}};
  c.onkeydown=e=>{const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(!d)return;e.preventDefault();yaw-=.1*d[0];tilt=clamp(tilt-.08*d[1],-PI/2,PI/2);picture()};tables()
 }
 function tables(){
  const r=D.spins.at(-1),size=r.wide*D.set.compton,all=[...D.rules,...D.loose].map(q=>q.wide*D.set.compton),g=D.rules.map(q=>q.g);
  $("BothSizes").textContent=`${num(min(...all),1)} and ${num(max(...all),1)}`;$("BothMagnetKey").innerHTML=FIRMS.map((h,i)=>`<span style="color:var(${TINTS[i]})">${h===1?"usual pairs":h<1?"pairs that agree loosely":`${num(h,1).replace(".0","")} times as firmly`}</span>`).join("")+"<span>dashed: a real electron</span>";
  for(const q of [["Charge","the same, chosen","1.602 × 10⁻¹⁹ C"],["Weight","the same, chosen","0.511 MeV"],["Spin","½ħ","½ħ"],["Rounds until it fits","2","2"],["Does it last?","as long as we looked","yes"],["Its size, from the middle out",`about ${num(size,1)} pm`,"1.2 to 1.6 pm (Fleming), under 10⁻⁶ pm (experiments)"],["How strong a magnet, g",`about ${num(r.g,0)} with our usual rules, ${num(min(...g),0)} to ${num(max(...g),0)} with others`,"2.002"]])fill("BothRows",q)
 }
 function show(part){(looks[part]??looks.turn)()}
 return {draw,tick,state,start(){if(!s)first();if(kind==="walk"&&round_>=2*TAU){round_=0}},setup,show,scene,World}
})();
