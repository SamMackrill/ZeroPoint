// --- What could hold Williamson's loop? ---
const railData=/*LOOP*/;
const rails=(()=>{
 const D=railData,S=D.set,{Flat,circle,smooth}=LoopWorld,{min,max,abs,round,floor,hypot,sin,cos,sqrt,atan2,PI}=Math,TAU=2*PI,clamp=(v,a,b)=>max(a,min(b,v)),LOOK=.5,LEAN=.62;
 const el=k=>$("Rail"+k),put=(k,v)=>{const e=el(k);if(e.textContent!==v)e.textContent=v},percent=(v,d=0)=>num(100*v,d).replace(/^−(?=0(\.0*)?$)/,"")+"%",TONE={along:"--sea",against:"--amber",step:"--lilac"},GOLD="#ffd76a",MAUVE="#c9a6ff",TEAL="#5fd4c6",FAINT="#cfe0ea";
 const night=(g,W,H)=>{const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H)},say=(g,t,x,y,align="center",size=12)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=align;g.fillStyle=FAINT;g.fillText(t,x,y)};
 let clock=0;
 /** A pair: a stick with a red and a blue end. `up` and `early` are the hand of its dial, and upright is in step. */
 function stick(g,x,y,r,up,early=0,lit=1){const l=hypot(up,early);if(l<.06)return;g.lineCap="round";g.lineWidth=max(1.4,r*.3);for(const [s,c] of [[-1,"118,186,255"],[1,"255,128,108"]]){g.strokeStyle=`rgba(${c},${lit})`;g.beginPath();g.moveTo(x,y);g.lineTo(x+s*r*early,y-s*r*up);g.stroke()}}
 /** One dial, like a clock with one hand. The hand is upright if the pair is in step. */
 function dial(g,x,y,r,up,early){const far=(1-up)/2;g.fillStyle="rgba(8,25,40,.72)";g.strokeStyle="rgba(190,215,235,.75)";g.lineWidth=max(1,r*.09);g.beginPath();g.arc(x,y,r,0,TAU);g.fill();g.stroke();g.strokeStyle=`rgb(255,${round(255-95*far)},${round(255-170*far)})`;g.lineWidth=max(1.6,r*.22);g.lineCap="round";g.beginPath();g.moveTo(x,y);g.lineTo(x+r*.78*early,y-r*.78*up);g.stroke()}
 const pressed=(box,k)=>[...el(box).children].forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.k===k)));

 // --- The flat world, live --------------------------------------------------------------------------------
 const flat=new Flat(),LONG=110,SIDE=[14.6,11.6],SOFT=.5,SHAPES={ring:circle(7),heart:smooth(Array.from({length:240},(_,i)=>{const t=TAU*i/240;return [.52*16*sin(t)**3,.52*(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))+1.2]}),160,8),clover:smooth(Array.from({length:240},(_,i)=>{const t=TAU*i/240,r=6.4+2.7*cos(3*t+PI/2);return [r*cos(t),r*sin(t)-.6]}),160,2)};
 const sheet=document.createElement("canvas"),ink=sheet.getContext("2d");sheet.width=sheet.height=flat.n;const film=ink.createImageData(flat.n,flat.n);
 let shape="ring",way="along",running=false,turns=0,was=0,left=1,all=1,tracks={},pen=null,armed=false,bright=1,owed=0;
 /** Lay the loop, with all pairs inside it upside down */
 function lay(k){shape=k;if(k==="ring")flat.ring(7,SOFT);else flat.lay(SHAPES[k],SOFT);tracks={};send(way)}
 function send(w){
  way=w;if(shape==="ring")flat.ring(7,SOFT);else flat.lay(SHAPES[shape],SOFT);const right=SHAPES[shape].reduce((a,p,i,f)=>p[0]>f[a][0]?i:a,0);flat.start(right/SHAPES[shape].length,w==="against");if(w==="step")flat.still();
  turns=owed=0;[all,left,was]=flat.count();bright=max(...flat.much);tracks[w]=[[0,left]];pressed("Shapes",shape);pressed("Ways",way)
 }
 const over=()=>flat.time>=LONG-1e-6;
 /** Let `time` go by, in whole steps of ½. What is left over waits for the next time. */
 function go(time){for(owed+=time;owed>=.5&&!over();owed-=.5){flat.run(2);let now;[all,left,now]=flat.count();let d=now-was;d-=round(d);if(left>.3)turns+=d;was=now;if(flat.time-tracks[way].at(-1)[0]>.99)tracks[way].push([flat.time,left])}}
 const view=(W,H)=>{const k=min(W/2/SIDE[0],H/2/SIDE[1]);return {k,X:x=>W/2+k*x,Y:y=>H/2-k*y}};
 function sheetOf(g,W,H,f=flat,{gap=1.9,v=view(W,H),path=SHAPES[shape],gone=way==="step",most=bright,size=.36}={}){
  const {k,X,Y}=v,trace=()=>{g.beginPath();path.forEach(([x,y],i)=>i?g.lineTo(X(x),Y(y)):g.moveTo(X(x),Y(y)));g.closePath()};
  if(!gone){trace();g.fillStyle="rgba(95,212,198,.1)";g.fill()}
  // The wave: one point of light for each place, drawn soft
  const n=f.n,px=film.data;let top=.2*most;for(const m of f.much)if(m>top)top=m;for(let i=0;i<n;i++)for(let j=0;j<n;j++){const q=4*((n-1-j)*n+i),m=sqrt(f.much[i*n+j]/top);px[q]=255;px[q+1]=226;px[q+2]=140;px[q+3]=min(255,275*m)}
  ink.putImageData(film,0,0);g.save();g.imageSmoothingEnabled=true;g.globalCompositeOperation="lighter";const w=n*f.dx*k;g.drawImage(sheet,W/2-w/2,H/2-w/2,w,w);g.restore();
  if(!gone){trace();g.strokeStyle=TEAL;g.lineWidth=1.6;g.stroke()}
  const at=(x,y)=>f.p[clamp(round(x/f.dx+n/2-.5),0,n-1)*n+clamp(round(y/f.dx+n/2-.5),0,n-1)],a=floor(W/2/k/gap),b=floor(H/2/k/gap);
  for(let i=-a;i<=a;i++)for(let j=-b;j<=b;j++){const x=i*gap,y=j*gap,p=at(x,y);stick(g,X(x),Y(y),gap*k*size*abs(p),Math.sign(p),0,p<0?.95:.5)}
 }
 function stage(){
  const [g,W,H]=fit(el("Stage"));night(g,W,H);
  if(armed){const v=view(W,H);if(pen?.length>1){g.strokeStyle=TEAL;g.lineWidth=3;g.lineJoin="round";g.beginPath();pen.forEach(([x,y],i)=>i?g.lineTo(v.X(x),v.Y(y)):g.moveTo(v.X(x),v.Y(y)));g.stroke()}else{say(g,"Draw a loop here,",W/2,H/2-8,"center",16);say(g,"with your finger or the mouse",W/2,H/2+16,"center",16)}return}
  sheetOf(g,W,H)
 }
 function words(){
  put("Left",percent(left));put("Right",armed||way!=="along"||left<.3?"–":num(max(0,abs(turns)),1));const t=flat.time,gone=1-all;
  put("Say",armed?"Draw any loop you like, and close it. Corners are fine, but don’t make them too sharp: the wave can’t turn on the spot.":
   t<.5?{along:"Press play. A short wave sets off along the loop.",against:"The same wave, wound the other way round. Press play.",step:"All pairs are in step, and there is no loop. Press play."}[way]:
   way==="along"?left>.8?`It follows the loop round every bend, at light speed. ${percent(left)} of it is still there. It does get longer on the way, because its slow and fast parts don’t keep together.`:`A part of it has left. Where a bend is as sharp as the wave is wide, or where the loop comes too near itself, some of it gets away. ${percent(left)} is still there.`:
   way==="against"?`It can’t stay. The loop has a place for a wave that runs one way, and none for one that runs the other way. ${percent(left)} of it is still near.`:`With nothing to hold it, it spreads out. ${percent(left)} of it is still where the loop was${gone>.1?`, and ${percent(gone)} has gone right off the sheet`:""}.`)
 }
 function track(){
  const [g,W,H]=fit(el("Track")),a=axes(g,W,H,{x0:0,x1:LONG,y0:0,y1:1.05,yt:[0,.25,.5,.75,1],yf:v=>percent(v),xt:[0,25,50,75,100],xl:"Time, ħ/mc²"});for(const [k,c] of Object.entries(TONE))if(tracks[k])line(g,tracks[k].map(q=>[a.x(q[0]),a.y(q[1])]),css(c),k===way?3:1.6)
 }
 function sheetAll(){stage();words();track()}

 // --- Two rounds ------------------------------------------------------------------------------------------
 const energy=()=>+el("Energy").value,FIT=.72,fits=e=>(1-FIT)/hypot(1+FIT*cos(TAU*e),FIT*sin(TAU*e)),off=e=>abs(e-.5-round(e-.5));
 function rounds(){
  const [g,W,H]=fit(el("Rounds"));night(g,W,H);const e=energy(),R=min(W*.4,H*.66),Z=min(H*.16,60),c=.44,at=(a,z)=>[W/2-R*sin(a),H*.51+R*c*cos(a)-Z*z,cos(a)],items=[],n=90;
  for(let i=0;i<n;i++){const a=TAU*i/n,p=at(a,0),q=at(a+TAU/n,0);items.push([p[2]-.02,()=>{g.strokeStyle="rgba(95,212,198,.75)";g.lineWidth=2;g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(q[0],q[1]);g.stroke()}])}
  for(let k=0;k<2;k++)for(let i=0;i<3*n;i++){const a=TAU*(k+i/3/n),b=a+TAU/3/n,p=at(a,cos(e*a)),q=at(b,cos(e*b)),o=at(a,0);items.push([p[2],()=>{g.lineCap="round";g.strokeStyle=k?MAUVE:GOLD;g.lineWidth=3.2+1.4*p[2];g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(q[0],q[1]);g.stroke();if(i%6===0){g.globalAlpha=.3;g.lineWidth=1.4;g.beginPath();g.moveTo(o[0],o[1]);g.lineTo(p[0],p[1]);g.stroke()}g.globalAlpha=1}])}
  const walk=calm()?0:(clock*1.5)%(2*TAU),w=at(walk,cos(e*walk)),o=at(walk,0);items.push([w[2]+.03,()=>{g.strokeStyle="#fff";g.lineWidth=2;g.beginPath();g.moveTo(o[0],o[1]);g.lineTo(w[0],w[1]);g.stroke();g.fillStyle="#fff";g.beginPath();g.arc(w[0],w[1],6,0,TAU);g.fill()}]);
  items.sort((p,q)=>p[0]-q[0]).forEach(i=>i[1]());
  const s=at(0,0);g.fillStyle=TEAL;g.beginPath();g.arc(s[0],s[1],4.5,0,TAU);g.fill();
  say(g,"start",s[0]+10,s[1]+16,"left");g.textAlign="left";g.fillStyle=GOLD;g.fillText("first round",14,22);g.fillStyle=MAUVE;g.fillText("second round",14,40)
 }
 function roundsWords(){
  const e=energy(),d=off(e),two=round(2*e),good=d<.02,whole=abs(e-round(e))<.02,part=v=>abs(v*2-round(v*2))<.02?(floor(v+.01)||"")+(round(v*2)%2?"½":"")||"0":num(v,2);
  put("EnergyOut",part(e));put("RoundsSay",good?`It fits. After one round the wave comes back upside down, and after two rounds as it was. ${two===1?"That is one whole wave in two rounds.":`That is ${["no","one","two","three","four","five","six","seven"][two]??two} waves in two rounds.`}`:
   whole?"After one round it is back as it was, and you may think that this fits. But the wave has a spin that points along its way. Once round the ring, that has turned round once, and this turns such a wave upside down. So the second round wipes out the first.":
   `It doesn’t fit. Each time round, the wave meets itself at a different height, and after many rounds it has wiped itself out.`);
  for(const b of el("Halves").children)b.setAttribute("aria-pressed",String(abs(+b.dataset.e-e)<.01))
 }
 function fitting(){
  const [g,W,H]=fit(el("Fit")),a=axes(g,W,H,{x0:0,x1:4,y0:0,y1:1.08,yt:[0,1],yf:v=>v?"fits":"not",xt:[0,.5,1,1.5,2,2.5,3,3.5,4],xf:v=>(floor(v)||(v%1?"":"0"))+(v%1?"½":""),xl:"Waves in one round"}),e=energy();
  const pts=[];for(let v=0;v<=4.0001;v+=.02)pts.push([a.x(v),a.y(fits(v))]);line(g,pts,css("--sea"),2.6);line(g,[[a.x(e),a.T],[a.x(e),a.bottom]],css("--ink"),1.4,[4,4]);g.fillStyle=css("--sea");g.beginPath();g.arc(a.x(e),a.y(fits(e)),5.5,0,TAU);g.fill();
  const rows=D.rounds.filter(q=>[2,3,4,6].includes(q[0]));rows.forEach(([size,q],i)=>{const y=a.y(.86-.19*i);g.font="11px system-ui,sans-serif";g.textAlign="right";g.fillStyle=css("--sub");g.fillText(`R = ${num(size,0)}`,a.x(.42),y+4);for(const [,E] of q)if(E*size<4){g.fillStyle=css("--amber");g.beginPath();g.arc(a.x(E*size),y,4,0,TAU);g.fill()}})
 }
 function twice(){rounds();roundsWords();fitting()}

 // --- Full space ------------------------------------------------------------------------------------------
 const F=D.films,[NX,NY,NZ]=S.cloud,R0=S.ring,glow=document.createElement("canvas"),clouds={};glow.width=glow.height=64;{const g=glow.getContext("2d"),q=g.createRadialGradient(32,32,0,32,32,32);q.addColorStop(0,"rgba(255,232,150,.95)");q.addColorStop(.45,"rgba(255,205,95,.36)");q.addColorStop(1,"rgba(255,190,80,0)");g.fillStyle=q;g.fillRect(0,0,64,64)}
 let kind="along",yaw=LOOK,tilt=LEAN,look=null,time=0,flying=false;
 const lasts=k=>F[k].film.length-1,shot=(k,i)=>(clouds[k]??=[])[i]??=Uint8Array.from(atob(F[k].film[i]),c=>c.charCodeAt(0)),rows=k=>F[k].rows,rounded=(()=>{let last=0,s=0;return rows("along").map(q=>{let d=q[3]-last;d-=round(d);s+=d;last=q[3];return abs(s)})})();
 const places=Array.from({length:NX*NY*NZ},(_,o)=>[(floor(o/NY/NZ)-(NX-1)/2)*S.side,(floor(o/NZ)%NY-(NY-1)/2)*S.side,(o%NZ-(NZ-1)/2)*S.side]);
 /** The ring, the dials round it and the wave, as they are at time `t` */
 function space(g,W,H,{k=kind,t=time,turn=yaw,lean=tilt,plain=false}={}){
  night(g,W,plain?H*1.2:H);const far=plain?6.1:6.9,m=min(W/2/far,H/2/(far*(.42+.58*sin(lean)))),a=cos(turn),b=sin(turn),c=cos(lean),d=sin(lean),at=([x,y,z])=>{const v=b*x+a*y;return [W/2+(a*x-b*y)*m,H/2+(v*d-z*c)*m,-v*c-z*d]},items=[],held=k!=="step";
  const n=72;for(let i=0;i<n;i++){const u=TAU*i/n,p=at([R0*cos(u),R0*sin(u),0]),q=at([R0*cos(u+TAU/n),R0*sin(u+TAU/n),0]);if(!held&&i%2)continue;items.push([p[2],()=>{g.strokeStyle=held?TEAL:"rgba(95,212,198,.35)";g.lineWidth=held?max(2,.13*m):1.4;g.lineCap="round";g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(q[0],q[1]);g.stroke()}])}
  // Dials on small circles round the line. The hand goes round once on each.
  const stations=plain?5:6,round_=8,r=1.25;for(let i=0;i<stations;i++){const u=TAU*(i+.5)/stations;for(let j=0;j<round_;j++){const v=TAU*j/round_,x=[(R0+r*cos(v))*cos(u),(R0+r*cos(v))*sin(u),r*sin(v)],p=at(x),q=at([(R0+r*cos(v+TAU/round_))*cos(u),(R0+r*cos(v+TAU/round_))*sin(u),r*sin(v+TAU/round_)]);
   items.push([p[2],()=>{g.strokeStyle="rgba(150,195,225,.28)";g.lineWidth=1;g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(q[0],q[1]);g.stroke();dial(g,p[0],p[1],.33*m,held?cos(v):1,held?sin(v):0)}])}}
  const i=clamp(floor(t),0,lasts(k)),f=t-i,here=shot(k,i),next=shot(k,min(i+1,lasts(k))),go_=k==="along"?-f*S.every/R0:0,C=cos(go_),Q=sin(go_),size=S.side*m*2.3;
  places.forEach(([x,y,z],o)=>{const v=k==="along"?here[o]:here[o]*(1-f)+next[o]*f;if(v<14)return;const p=at([C*x-Q*y,Q*x+C*y,z]);items.push([p[2],()=>{g.globalCompositeOperation="lighter";g.globalAlpha=(v/255)**1.5*.4;g.drawImage(glow,p[0]-size/2,p[1]-size/2,size,size);g.globalAlpha=1;g.globalCompositeOperation="source-over"}])});
  items.sort((p,q)=>q[0]-p[0]).forEach(i=>i[1]());
  if(plain)return;g.strokeStyle=FAINT;g.lineWidth=2;g.beginPath();g.moveTo(16,20);g.lineTo(16+2*m,20);g.stroke();say(g,"2 ħ/mc",16+m,36,"center",11)
 }
 function spaceWords(){
  const i=clamp(round(time),0,lasts(kind)),q=rows(kind)[i],on=q[2],n=rounded[i];put("SpaceLeft",percent(on));put("SpaceRight",kind==="along"?num(n,1):"–");put("TimeOut",num(time,0)+" ħ/mc²");
  put("SpaceSay",kind==="along"?i<3?"A short wave sets off along the line. The pairs are held still.":`It has been round ${num(n,1)} times, and ${percent(on)} is still on the line. ${i>60?"It gets longer and longer, since its parts don’t all keep the same pace. But it doesn’t leave. ":""}It runs at light speed.`:
   kind==="against"?i<3?"The same wave, wound the other way round.":`The line has no place for a wave that goes this way. After ${num(time,0)} ħ/mc² only ${percent(on)} is still near it.`:i<3?"The same wave, but all the pairs are in step. The dashed ring shows where the line was.":`With nothing to hold it, it spreads out in all directions. After ${num(time,0)} ħ/mc² only ${percent(on)} is near where the line was.`)
 }
 function spaceTrack(){const [g,W,H]=fit(el("SpaceTrack")),a=axes(g,W,H,{x0:0,x1:100,y0:0,y1:1.05,yt:[0,.25,.5,.75,1],yf:v=>percent(v),xt:[0,25,50,75,100],xl:"Time, ħ/mc²"});for(const [k,c] of Object.entries(TONE))line(g,rows(k).map(q=>[a.x(q[0]),a.y(q[2])]),css(c),k===kind?3:1.6);const q=rows(kind)[clamp(round(time),0,lasts(kind))];g.fillStyle=css(TONE[kind]);g.beginPath();g.arc(a.x(time),a.y(q[2]),5.5,0,TAU);g.fill()}
 function globe(){const [g,W,H]=fit(el("Space"));space(g,W,H)}
 function spaceAll(){globe();spaceWords();spaceTrack();pressed("Films",kind)}
 function fly(k){kind=k;time=0;el("Time").max=lasts(k);el("Time").value=0;if(calm()){time=lasts(k);el("Time").value=time;spaceAll();return}flying=true;if(!playing)toggle();spaceAll()}

 // --- How big ---------------------------------------------------------------------------------------------
 // In units of ħ/Mc and Mc² of a real electron. The wave has half a turn in one round, and the cost of the line is chosen so that the best size weighs as much as an electron.
 const COST={none:()=>0,long:r=>.5*r,wide:r=>.25/.75**3*r*r},PULL={none:()=>0,long:()=>.5,wide:r=>.5/.75**3*r},BEST={long:1,wide:.75};let cost="long";
 const size=()=>+el("Wide").value/S.pm;
 function scale(){
  const [g,W,H]=fit(el("Size"));night(g,W,H);const r=size(),m=min(W/2/.98,H/2/.66),at=(q,a)=>[W/2+m*q*cos(a),H/2-m*q*.62*sin(a)],ring=(q,color,w,dash=[])=>{g.strokeStyle=color;g.lineWidth=w;g.setLineDash(dash);g.beginPath();g.ellipse(W/2,H/2,m*q,m*q*.62,0,0,TAU);g.stroke();g.setLineDash([])},R=r*S.pm;
  if(cost==="wide"){g.fillStyle="rgba(201,166,255,.16)";g.beginPath();g.ellipse(W/2,H/2,m*R,m*R*.62,0,0,TAU);g.fill()}
  ring(R,cost==="none"?"rgba(95,212,198,.4)":TEAL,cost==="none"?2:5);
  // One wave in two rounds, along the ring
  const amp=min(R*.24,.075);for(let k=0;k<2;k++){g.strokeStyle=k?MAUVE:GOLD;g.lineWidth=2.6;g.beginPath();for(let i=0;i<=120;i++){const a=TAU*(k+i/120),p=at(R,a),y=p[1]-m*amp*cos(a/2-clock*2.2);i?g.lineTo(p[0],y):g.moveTo(p[0],y)}g.stroke()}
  const push=.5/r/r,pull=PULL[cost](r),arrow=(a,from,l,color)=>{if(abs(l)<4)return;const c=cos(a),s=-sin(a)*.62,q=hypot(c,s),u=c/q,v=s/q,[x,y]=at(R,a),X=x+u*from,Y=y+v*from,d=Math.sign(l);g.strokeStyle=g.fillStyle=color;g.lineWidth=4;g.lineCap="butt";g.beginPath();g.moveTo(X,Y);g.lineTo(X+u*(l-7*d),Y+v*(l-7*d));g.stroke();g.beginPath();g.moveTo(X+u*l,Y+v*l);g.lineTo(X+u*(l-9*d)-v*6,Y+v*(l-9*d)+u*6);g.lineTo(X+u*(l-9*d)+v*6,Y+v*(l-9*d)-u*6);g.fill()};
  const reach=min(74,W*.13);for(const a of [0,PI/2,PI,3*PI/2]){arrow(a,8,min(1.6,push)*reach,GOLD);arrow(a,-8,-min(1.6,pull)*reach,MAUVE)}
  g.strokeStyle=FAINT;g.lineWidth=2;g.beginPath();g.moveTo(16,20);g.lineTo(16+.1*m,20);g.stroke();say(g,"0.1 pm",16,38,"left",11);g.fillStyle=GOLD;g.textAlign="right";g.fillText("the wave pushes",W-14,22);if(cost!=="none"){g.fillStyle=MAUVE;g.fillText("the line pulls",W-14,38)}
 }
 function sizeWords(){
  const r=size(),wave=.5/r,all=wave+COST[cost](r),push=.5/r/r,pull=PULL[cost](r),even=abs(push-pull)<.02*push+.004;put("WideOut",num(r*S.pm,3)+" pm");put("Mass",num(all*S.electron,0));put("Magnet",num(r,2));
  put("SizeSay",cost==="none"?abs(all-1)<.02?"The wave alone weighs as much as an electron now. This is the size that Williamson and van der Mark worked out. But nothing holds it there. The wave would weigh less on a bigger loop, so the loop grows for ever.":"Nothing pulls the loop shut, so it grows for ever. At 0.193 pm the wave alone would weigh as much as an electron. That is the size that Williamson and van der Mark worked out.":
   even?cost==="long"?"Here the two balance. Push it either way, and it comes back. The loop weighs as much as an electron, half of that is in the wave, and its magnet is what Dirac says an electron’s is.":"Here the two balance. The loop weighs as much as an electron, and two thirds of that is in the wave. But its magnet is a quarter too weak.":
   push>pull?"The wave pushes harder than the line pulls, so the loop grows.":"The line pulls harder than the wave pushes, so the loop shrinks.");
  pressed("Costs",cost)
 }
 function curve(){
  const [g,W,H]=fit(el("Curve")),a=axes(g,W,H,{x0:.1,x1:.9,y0:0,y1:1250,yt:[0,250,511,750,1000,1250],yf:v=>num(v,0),xt:[.2,.4,.6,.8],xf:v=>num(v,1),xl:"Radius of the loop, pm. Upwards: keV"}),sum=(f,c,w)=>{const p=[];for(let R=.1;R<=.9;R+=.01)p.push([a.x(R),a.y(f(R/S.pm)*S.electron)]);line(g,p,css(c),w)};
  g.save();g.beginPath();g.rect(a.L,a.T,a.right-a.L,a.bottom-a.T);g.clip();line(g,[[a.L,a.y(511)],[a.right,a.y(511)]],css("--sub"),1.3,[5,4]);sum(r=>.5/r,"--amber",2);if(cost!=="none")sum(COST[cost],"--lilac",2);sum(r=>.5/r+COST[cost](r),"--sea",3);g.restore();
  const r=size(),v=(.5/r+COST[cost](r))*S.electron;g.fillStyle=css("--sea");g.beginPath();g.arc(a.x(r*S.pm),a.y(min(v,1250)),6,0,TAU);g.fill()
 }
 function sizeAll(){scale();sizeWords();curve()}
 let slide=null;const glide=()=>{const to=BEST[cost];if(!to)return;const R=to*S.pm;if(calm()){el("Wide").value=R;return}slide=[size()*S.pm,R,0];if(!playing)toggle()};

 // --- With the sea ----------------------------------------------------------------------------------------
 const weight=(q,i)=>q.wave+q.sea[i],best=S.reach.map((_,i)=>D.hold.reduce((a,b)=>weight(b,i)<weight(a,i)?b:a)),holding=S.reach.filter((_,i)=>weight(best[i],i)<.995),magnet=(q,i)=>2*q.moment*weight(q,i);
 let counts="soft";const least=q=>q.rows.reduce((a,b)=>b[1]<a[1]?b:a);
 function weighPlain(){
  const q=D.plain.loop[+el("Reach").value],[g,W,H]=fit(el("Weigh")),a=axes(g,W,H,{x0:.5,x1:2.5,y0:0,y1:2.5,yt:[0,.5,1,1.5,2,2.5],yf:v=>num(v,1),xt:[.5,1,1.5,2,2.5],xl:"Radius of the loop, ħ/mc"});line(g,[[a.L,a.y(q.least)],[a.right,a.y(q.least)]],css("--sub"),1.3,[5,4]);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="right";g.fillText("a free wave",a.right-4,a.y(q.least)+14);
  g.save();g.beginPath();g.rect(a.L,a.T,a.right-a.L,a.bottom-a.T);g.clip();for(const [f,c,w] of [[p=>p[2],"--amber",2],[p=>p[1]-p[2],"--lilac",2],[p=>p[1],"--sea",3]])line(g,q.rows.map(p=>[a.x(p[0]),a.y(f(p))]),css(c),w);g.restore()
 }
 function weigh(){
  if(counts==="plain"){weighPlain();return}
  const i=+el("Reach").value,[g,W,H]=fit(el("Weigh")),a=axes(g,W,H,{x0:.7,x1:3,y0:0,y1:1.25,yt:[0,.25,.5,.75,1],yf:v=>num(v,2),xt:[1,1.5,2,2.5,3],xl:"Radius of the loop, ħ/mc"}),b=best[i];line(g,[[a.L,a.y(1)],[a.right,a.y(1)]],css("--sub"),1.3,[5,4]);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="left";g.fillText("a free wave",a.L+6,a.y(1)-6);
  g.save();g.beginPath();g.rect(a.L,a.T,a.right-a.L,a.bottom-a.T);g.clip();for(const [f,c,w] of [[q=>q.wave,"--amber",2],[q=>q.sea[i],"--lilac",2],[q=>weight(q,i),"--sea",3]])line(g,D.hold.map(q=>[a.x(q.size),a.y(f(q))]),css(c),w);g.restore();g.fillStyle=css("--sea");g.beginPath();g.arc(a.x(b.size),a.y(weight(b,i)),6,0,TAU);g.fill()
 }
 function holdWords(){
  pressed("Counts",counts);
  if(counts==="plain"){const q=D.plain.loop[+el("Reach").value],b=q.rows[0];put("ReachOut",num(q.limit,1)+" mc");put("HoldSay",`Each wave of the sea counts in full, but the pairs hardly feel one with much more momentum than ${num(q.limit,1)} mc. Now the loop has no best size. The smaller it is, the less it weighs, and even at ${num(b[0],1)} ħ/mc it weighs ${num(b[1],2)} mc², more than the ${num(q.least,2)} of a free wave. So it shrinks, until its wave flies off. It is the same for each limit that we tried, and for the ball of pairs too.`);return}
  const i=+el("Reach").value,b=best[i],w=weight(b,i),M=w*S.pm;put("ReachOut",num(S.reach[i],1)+" mc²");
  put("HoldSay",w<.995?`At its best size the loop weighs ${percent(w)} of what a free wave does, so it holds itself. If it weighed as much as an electron, the line would lie ${num(b.size*M,2)} pm from the middle. As a magnet it would be ${num(magnet(b,i)/2,2)} times what Dirac says, so ${percent(magnet(b,i)/2-1)} too strong. The line isn’t thin here: the wave is spread out over most of the loop. But there is a catch. In this way of counting even the slowest waves of the sea count for only ${percent(S.share[i])}. Try the other way.`:`If the pairs feel waves with as much energy as this, every loop weighs at least as much as a free wave. Then nothing holds it, and the wave would rather go free.`)
 }
 function weighAll(){holdWords();weigh()}

 // --- The numbers -----------------------------------------------------------------------------------------
 function numbers(){
  const big=D.rounds.at(-1),n=big[1].slice(0,4).map(q=>num(q[1]*big[0],2)),b=best[0],w=weight(b,0),pm=S.pm*w,end=rows("along").at(-1),last=polariseData,B=wholes.best[0],A=wholes.data.ball,bw=B.sea[0]+max(B.level,0),fine=F.fine.rows.at(60),sames=D.shapes.map(q=>weight(q,0)),around=[1.4,1.6].flatMap(v=>D.shapes.filter(q=>q.size===v).map(q=>weight(q,0))),checks=D.checks.map(q=>weight(q,0));
  put("Mind",`It doesn’t mind bends, as you can see above. In full space it does the same. We let a short wave run along a ring in the pairs. After it had been round ${num(rounded.at(-1),0)} times, ${percent(end[2])} of it was still on the line.`);
  put("Rounded",`On the biggest ring there are ${n.slice(0,3).join(", ")} and ${n[3]} waves in one round. The bigger the ring, the closer they come to ½, 1½, 2½ and 3½.`);
  put("Twin",`Put a wave on the line, and it is an electron. Take the one below zero away, and the hole is a positron. With neither, the loop has no charge, and nothing keeps it open. It shrinks away. For a wide loop, what the sea costs goes up nearly evenly with the radius. So “by its length” is the better guess of the two above.`);
  el("Rows").innerHTML=[["What holds the wave in","A hole in the pairs","Pairs that turn over","A line round which the dials go once","Nobody knows"],["What the wave does","It sits in the hole and turns","It sits in the ball","It runs round at light speed, one way only","Goes round as light does, if Williamson is right"],["Its spin","½, as we put it in","½ or more. We haven’t worked it out","½, and it has to go round twice","½"],["Its magnet, next to what Dirac says",num(last.still.g/2,2),"We haven’t worked it out",`1.00 on a very thin line. About ${num(magnet(b,0)/2,1)} for the loops that we summed up`,"1.001"],["Its charge","As much as we put in","One","One","One"],["Is there a partner without charge?","No","Yes, one that weighs the same","No","The neutrino, but that weighs next to nothing"],["Radius",`${num(last.still.pm,1)} pm`,`${num(B.radius*S.pm*bw,2)} pm`,`${num(S.pm,2)} pm on a very thin line. The cloud in our sums: ${num(b.radius*pm,2)} pm`,"Fleming expects 1.2 to 1.6 pm. In collisions it looks like a point"],["If we let it go","It lasts, but an uneven push tears some off","It would shrink and fall apart, if the sea counts in full","The same","It lasts"]].map(r=>`<tr><th>${r[0]}</th>${r.slice(1).map(c=>`<td>${c}</td>`).join("")}</tr>`).join("");
  put("Fine",`We use units in which ħ, light speed and the weight m of a wave are 1, if all pairs are in step. The flat sheet has ${flat.n} × ${flat.n} places, ${num(flat.dx,2)} ħ/mc apart, and its edge soaks up what gets there. With places half as far apart, ${percent(D.flat.fine.at(-1)[2],1)} is still on the ring at the end, against ${percent(D.flat.runs.along.at(-1)[2],1)}. In full space we used 72³ places, and with 96³ it is ${percent(fine[2],1)} after ${num(fine[0],0)} ħ/mc², against ${percent(rows("along")[round(fine[0])][2],1)}. For the weights we gave the loop a fixed shape and changed its size. We tried ${new Set(D.shapes.map(q=>q.flat+"/"+q.calm)).size} shapes, and near its best size the loop weighed ${num(min(...around),3)} to ${num(max(...around),3)} mc². With a wider space or faster waves the sums change by less than ${percent(max(.001,max(...checks)-min(...checks)),1)}.`)
 }

 // --- Hands on --------------------------------------------------------------------------------------------
 const visible=e=>{const r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.width>0};
 function run(){if(calm()){go(LONG);running=false;sheetAll();return}running=true;if(!playing)toggle();sheetAll()}
 function arm(on){armed=on;pen=null;el("Stage").classList.toggle("draws",on);if(on){running=false;pressed("Shapes","own");pressed("Ways","")}sheetAll()}
 /** A loop drawn by hand: closed, made even, and moved to where the wave can run round it without touching the edge */
 function drawn(p){
  const q=smooth(p,160,10),xs=q.map(a=>a[0]),ys=q.map(a=>a[1]),w=max(...xs)-min(...xs),h=max(...ys)-min(...ys);if(p.length<6||w<4||h<4)return false;const f=min(1,22/w,20/h),mx=(max(...xs)+min(...xs))/2,my=(max(...ys)+min(...ys))/2,X=clamp(mx,-11.5+w*f/2,11.5-w*f/2),Y=clamp(my,-10+h*f/2,10-h*f/2);
  SHAPES.own=q.map(([x,y])=>[(x-mx)*f+X,(y-my)*f+Y]);return true
 }
 function setup(){
  numbers();lay("ring");
  for(const b of el("Shapes").children)b.onclick=()=>{if(b.dataset.k==="own"){arm(true);return}arm(false);way="along";lay(b.dataset.k);run()};
  for(const b of el("Ways").children)b.onclick=()=>{if(armed)arm(false);send(b.dataset.k);run()};
  const c=el("Stage"),where=e=>{const r=c.getBoundingClientRect(),v=view(r.width,r.height);return [(e.clientX-r.left-r.width/2)/v.k,-(e.clientY-r.top-r.height/2)/v.k]};
  c.onpointerdown=e=>{if(!armed)return;c.setPointerCapture(e.pointerId);pen=[where(e)];e.preventDefault()};c.onpointermove=e=>{if(!armed||!pen)return;const p=where(e),q=pen.at(-1);if(hypot(p[0]-q[0],p[1]-q[1])>.25){pen.push(p);stage()}};
  c.onpointerup=()=>{if(!armed||!pen)return;const ok=drawn(pen);pen=null;if(!ok){stage();return}arm(false);way="along";lay("own");run()};c.onpointercancel=()=>{pen=null;if(armed)stage()};
  let due=0;const soon=f=>()=>{cancelAnimationFrame(due);due=requestAnimationFrame(f)};el("Energy").oninput=soon(twice);for(const b of el("Halves").children)b.onclick=()=>{el("Energy").value=b.dataset.e;twice()};
  for(const b of el("Films").children)b.onclick=()=>fly(b.dataset.k);el("Time").oninput=()=>{flying=false;time=+el("Time").value;spaceAll()};
  el("Wide").oninput=()=>{slide=null;sizeAll()};for(const b of el("Costs").children)b.onclick=()=>{cost=b.dataset.k;if(cost==="none"){slide=null;el("Wide").value=.5*S.pm}else glide();sizeAll()};el("Reach").oninput=weighAll;for(const b of el("Counts").children)b.onclick=()=>{counts=b.dataset.k;el("Reach").max=(counts==="plain"?D.plain.loop:S.reach).length-1;el("Reach").value=counts==="plain"?1:0;weighAll()};
  // The two small films start by themselves when they come into sight
  const wake=new IntersectionObserver(q=>{if(playing||halted||calm()||!active&&root.hidden||!q.some(e=>e.isIntersecting))return;quiet=true;toggle();quiet=false});for(const k of ["Rounds","Size"])wake.observe(el(k));
  const s=el("Space");s.onpointerdown=e=>{s.setPointerCapture(e.pointerId);look=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};s.onpointermove=e=>{if(look?.[0]!==e.pointerId)return;yaw=look[3]-(e.clientX-look[1])*.008;tilt=clamp(look[4]+(e.clientY-look[2])*.006,.05,PI/2);globe()};s.onpointerup=s.onpointercancel=s.onlostpointercapture=()=>{look=null};
  s.onkeydown=e=>{const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(d){e.preventDefault();yaw-=.1*d[0];tilt=clamp(tilt+.08*d[1],.05,PI/2);globe()}}
 }
 let shown=0,quiet=false;
 function tick(dt){
  const d=clamp(dt,0,.05);clock+=d;
  if(running){go(d*20);if(over())running=false;if(visible(el("Stage"))||!running){stage();if(clock-shown>.12||!running){shown=clock;words();track()}}}
  if(flying){time=min(lasts(kind),time+d*(kind==="along"?9:6));el("Time").value=round(time);if(time>=lasts(kind))flying=false;if(visible(el("Space"))||!flying)spaceAll()}
  if(slide){slide[2]=min(1,slide[2]+d);const u=slide[2]*slide[2]*(3-2*slide[2]);el("Wide").value=slide[0]+(slide[1]-slide[0])*u;if(slide[2]>=1)slide=null;sizeWords();curve()}
  const seen=[["Rounds",rounds],["Size",scale]].filter(([k])=>visible(el(k)));for(const [,f] of seen)f();return running||flying||!!slide||seen.length>0
 }
 function show(part){
  if(["ring","heart","clover"].includes(part)){el("Stage").scrollIntoView({block:"nearest"});el("Shapes").querySelector(`[data-k=${part}]`).click();return}
  if(part==="draw"){el("Stage").scrollIntoView({block:"center"});arm(true);return}
  if(part==="twice"){el("Rounds").scrollIntoView({block:"center"});if(!calm()&&!playing)toggle();return}
  if(F[part]?.film.length){el("Space").scrollIntoView({block:"center"});fly(part);return}
  if(part==="size"){el("Size").scrollIntoView({block:"center"});el("Costs").querySelector("[data-k=long]").click();return}
  if(part==="hold"||part==="plain"){el("Counts").querySelector(`[data-k=${part==="hold"?"soft":"plain"}]`).click();el("Weigh").scrollIntoView({block:"center"})}
 }
 const card=(g,W,H,s)=>space(g,W,H*.9,{k:"along",t:(s*9)%lasts("along"),turn:LOOK+.08*s,lean:.7,plain:true});
 return {data:D,card,space,best,weight,magnet,draw(){sheetAll();twice();spaceAll();sizeAll();weighAll()},tick,start(){if(quiet||running||flying||slide)return;if(over())send(way);if(!armed)running=true},setup,show}
})();
