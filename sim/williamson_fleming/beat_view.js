// --- Where is Williamson's loop in a real electron? ---
const beatData=/*BEAT*/;
const momentData=/*MOMENT*/;
const beats=(()=>{
 const D=beatData,MD=momentData,S=D.set,{Cloud,within,speed,filled}=BeatWorld,{min,max,abs,round,floor,hypot,sin,cos,sqrt,acos,atan2,exp,log,PI}=Math,TAU=2*PI,clamp=(v,a,b)=>max(a,min(b,v)),LOOK=.5,LEAN=.5,LAST=6;
 const el=k=>$("Trem"+k),put=(k,v)=>{const e=el(k);if(e.textContent!==v)e.textContent=v},percent=(v,d=0)=>num(100*v,d).replace(/^−(?=0(\.0*)?$)/,"")+"%",GOLD="#ffd76a",TEAL="#5fd4c6",BLUE="#6aa8ff",FAINT="#cfe0ea";
 const night=(g,W,H)=>{const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H)},say=(g,t,x,y,align="center",size=12)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=align;g.fillStyle=FAINT;g.fillText(t,x,y)};
 const arrow=(g,x,y,u,v,color,w=1.6)=>{const l=hypot(u,v);if(l<1.5)return;const a=u/l,b=v/l,h=min(6,.45*l);g.strokeStyle=g.fillStyle=color;g.lineWidth=w;g.beginPath();g.moveTo(x-u/2,y-v/2);g.lineTo(x+u/2-a*h*.8,y+v/2-b*h*.8);g.stroke();g.beginPath();g.moveTo(x+u/2,y+v/2);g.lineTo(x+u/2-a*h-b*h*.55,y+v/2-b*h+a*h*.55);g.lineTo(x+u/2-a*h+b*h*.55,y+v/2-b*h-a*h*.55);g.fill()};
 const pressed=(box,k)=>[...el(box).children].forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.k===k)));
 let clock=0;

 // --- The cloud, live -------------------------------------------------------------------------------------
 // One round takes π, and a real electron's loop is half of ħ/mc in radius
 const cloud=new Cloud(LoopWorld.fourier),STEPS=24,WILL=S.pm/2,SHOW=7.5;let above=false,wide=3,rounds=0,running=false,track=[];
 const sheet=document.createElement("canvas"),ink=sheet.getContext("2d");sheet.width=sheet.height=cloud.n;const film=ink.createImageData(cloud.n,cloud.n);
 /** Where the middle of a cloud will be, and how well it will fit */
 const follow=c=>Array.from({length:LAST*STEPS+1},(_,i)=>{c.at(i/STEPS*PI);return [...c.middle,c.fits]});
 const spread=c=>{const {n,x,much,middle:[mx,my]}=c;let all=0,s=0;for(let i=0;i<n;i++)for(let j=0;j<n;j++){const m=much[i*n+j];all+=m;s+=m*((x[i]-mx)**2+(x[j]-my)**2)/2}return sqrt(s/all)*S.pm};
 function make(){
  cloud.put(wide,above);const startWidth=spread(cloud);track=follow(cloud);cloud.at(rounds*PI);
  // Keep a fixed scale that fits the projected width even at the widest slider setting.
  const limit=4.1*S.pm;
  put("WidthLabel",above?"Starting RMS width (after projection)":"Starting RMS width of the cloud");
  for(const [key,length] of [["Width",startWidth],["Orbit",above?0:radius()],["Ref",WILL]]){
   put(key+"Value",num(length,3)+" pm");
   el(key+"Bar").style.width=min(100,100*length/limit)+"%";
  }
 }
 const radius=()=>hypot(track[STEPS/2][0]-track[0][0],track[STEPS/2][1]-track[0][1])/2*S.pm;
 function draw(g,W,H,{plain=false,c=cloud,path=track,done=rounds,calmly=above}={}){
  night(g,W,H);const n=c.n,k=min(W,H)/2/(plain?5.2:SHOW),px=film.data;let top=0;for(const m of c.much)top=max(top,m);
  for(let i=0;i<n;i++)for(let j=0;j<n;j++){const q=4*((n-1-j)*n+i);px[q]=255;px[q+1]=214;px[q+2]=110;px[q+3]=235*(c.much[i*n+j]/top)**.8}
  ink.putImageData(film,0,0);g.save();g.imageSmoothingEnabled=true;const w=n*c.dx*k;g.drawImage(sheet,W/2-w/2,H/2-w/2,w,w);g.restore();
  const far=floor(min(8,W/2/k)),room=plain?1.5:1;for(let x=-far;x<=far;x+=room)for(let y=-floor(H/2/k);y<=H/2/k;y+=room){const i=round(x/c.dx+n/2-.5),j=round(y/c.dx+n/2-.5);if(i<0||j<0||i>=n||j>=n)continue;const o=i*n+j,m=c.much[o]/top;if(m<.012)continue;const [u,v]=c.runs(o),l=(calmly?4:.8)*room*k;arrow(g,W/2+x*k,H/2-y*k,l*u,-l*v,`rgba(255,255,255,${min(.95,.25+sqrt(m))})`)}
  // The middle of the cloud, from close by
  const r=min(W,H)*(plain?.21:.2),X=plain?W-r-14:W-r-16,Y=plain?r+14:r+16,z=r/.85,[mx,my]=c.middle;g.fillStyle="rgba(5,14,24,.92)";g.strokeStyle="rgba(190,215,235,.7)";g.lineWidth=1.4;g.beginPath();g.arc(X,Y,r,0,TAU);g.fill();g.stroke();
  const at=([x,y])=>[X+z*x,Y-z*(y-.5)];g.save();g.beginPath();g.arc(X,Y,r-1,0,TAU);g.clip();g.strokeStyle=TEAL;g.lineWidth=1.6;g.setLineDash([5,4]);g.beginPath();g.arc(X,Y,.5*z,0,TAU);g.stroke();g.setLineDash([]);
  if(!calmly){const s=min(path.length-1,round(done*STEPS)),from=max(0,s-2*STEPS);g.lineWidth=2.2;for(let i=from;i<s;i++){const p=at(path[i]),q=at(path[i+1]);g.strokeStyle=`rgba(255,215,106,${.15+.85*(i-from)/(s-from)})`;g.beginPath();g.moveTo(...p);g.lineTo(...q);g.stroke()}}
  const [a,b]=at([mx,my]);g.fillStyle="#fff";g.beginPath();g.arc(a,b,plain?4:5,0,TAU);g.fill();g.restore();if(plain)return;
  say(g,"centre ×"+num(z/k,1),X,Y+r+16,"center",11);g.strokeStyle=FAINT;g.lineWidth=2;g.beginPath();g.moveTo(16,H-18);g.lineTo(16+k/S.pm,H-18);g.stroke();say(g,"1 pm",16+k/S.pm/2,H-25,"center",11);g.fillStyle=TEAL;g.textAlign="left";g.fillText("Williamson’s loop, 0.193 pm",16,22)
 }
 function stage(){const [g,W,H]=fit(el("Stage"));draw(g,W,H)}
 function words(){
  const r=radius(),fits=cloud.fits,n=rounds;put("Left",num(above?0:r,2)+" pm");put("Right",above?"–":num(n,1));put("WideOut",num(wide*S.pm,2)+" pm");put("TimeOut",num(n*PI,1)+" ħ/mc²");
  put("Say",above?`Now it doesn’t tremble. Its middle stays where it is. Yet the wave runs round it, slowly in the middle and faster outside. (These arrows are drawn five times as long.) That makes it a magnet, ${num(D.still.find(q=>q.wide===4).magnet,2)} times as strong as Dirac says if the cloud is ${num(4*S.pm,1)} pm wide, and nearer to 1 the wider it is. An electron in a full aether is made like this.`:
   n<.02?"Press play. Nothing holds this cloud, and nobody pushes it. At each place the wave runs at light speed, to the right just now.":
   `The arrows all turn together, so the whole cloud goes round a small circle, without turning itself. ${wide<2?"A small cloud soon spreads out, and then its parts don’t keep the same beat any more.":abs(n-round(n))<.13&&round(n)?round(n)%2?`After ${round(n)===1?"one round":`${round(n)} rounds`} it is back where it was, but the wave is upside down.`:`After ${["no","one","two","three","four","five","six"][round(n)]} rounds the wave is as it was.`:"After one round it is back, but upside down. After two it fits."} That is how Williamson and van der Mark drew their electron.`);
  pressed("Waves",above?"above":"both")
 }
 function fits(){
  const [g,W,H]=fit(el("Fits")),a=axes(g,W,H,{x0:0,x1:LAST,y0:-1.1,y1:1.25,yt:[-1,0,1],yf:()=>"",xt:[0,1,2,3,4,5,6],xl:"Rounds"});line(g,track.map((q,i)=>[a.x(i/STEPS),a.y(q[2])]),css("--sea"),2.6);g.font="600 11px system-ui,sans-serif";g.textAlign="center";g.fillStyle=css("--sub");g.fillText("as it was",a.x(3),a.y(1)+4);g.fillText("upside down",a.x(4),a.y(-1)+4);g.fillStyle=css("--sea");g.beginPath();g.arc(a.x(rounds),a.y(cloud.fits),5.5,0,TAU);g.fill()
 }
 function cloudAll(){cloud.at(rounds*PI);stage();words();fits();el("Time").value=rounds}

 // --- A full aether ---------------------------------------------------------------------------------------
 // Shells round the spot, each with its own dots. A gold dot is a bit of the charge, a blue one a bit that is missing.
 const SHELLS=44,FAR=3.6,DOTS=1500,edge=i=>FAR*(i/SHELLS)**1.25,mids=Array.from({length:SHELLS},(_,i)=>(edge(i)+edge(i+1))/2),fullest=[0,...mids.map((_,i)=>within(edge(i+1)))],NEAR=.1/S.pm,HALF=D.sea.half;
 const seed=(()=>{let s=7;return ()=>(s=(s*16807)%2147483647)/2147483647})(),dots=mids.map(()=>Array.from({length:220},()=>[acos(2*seed()-1),TAU*seed(),seed()-.5])),turned=mids.map(()=>0);
 const depth=v=>v<=0?0:v>=100?Infinity:.15*exp(v/99*log(60/.15)),memo=new Map();
 /** How much there is within each shell if the sea is full up to some momentum, and how much of the current runs there */
 function sea(v){if(!memo.has(v)){const P=depth(v),f=r=>P===0?[1,0]:P===Infinity?[within(r),1]:filled(r,P);memo.set(v,{much:[0,...mids.map((_,i)=>f(edge(i+1))[0])],runs:mids.map(r=>f(r)[1]),near:f(NEAR)[0],curve:Array.from({length:61},(_,i)=>{const r=.012+i*.055;return [r*S.pm,f(r)[0]]})})}return memo.get(v)}
 let full=100,yaw=LOOK,tilt=LEAN,look=null;
 function around(g,W,H,{v=full,turn=yaw,lean=tilt,plain=false}={}){
  night(g,W,H);const q=sea(v),m=min(W/2/2.9,H/2/2.35),a=cos(turn),b=sin(turn),c=cos(lean),d=sin(lean),at=([x,y,z])=>{const u=b*x-a*y;return [W/2+(a*x+b*y)*m,H/2+(u*d-z*c)*m,-u*c-z*d]},items=[];
  mids.forEach((r,s)=>{const p=q.much[s+1]-(s?q.much[s]:v>=100?0:1),n=min(dots[s].length,round(abs(p)*DOTS)),color=p>0?"255,215,106":"106,168,255";for(let i=0;i<n;i++){const [t,f,o]=dots[s][i],R=r+o*(edge(s+1)-edge(s)),A=f+turned[s],h=at([R*sin(t)*cos(A),R*sin(t)*sin(A),R*cos(t)]);items.push([h[2],()=>{g.fillStyle=`rgba(${color},${clamp(.62-.2*h[2],.2,.95)})`;g.beginPath();g.arc(h[0],h[1],clamp(2.1-.35*h[2],1.1,3.2),0,TAU);g.fill()}])}});
  const up=at([0,0,2.05]),down=at([0,0,-2.05]);items.push([9,()=>{g.strokeStyle="rgba(207,224,234,.35)";g.lineWidth=1.2;g.setLineDash([4,5]);g.beginPath();g.moveTo(down[0],down[1]);g.lineTo(up[0],up[1]);g.stroke();g.setLineDash([])}]);
  if(v>0){const R=1.75,n=60,p=Array.from({length:n+1},(_,i)=>{const u=-.4+5*i/n;return at([R*cos(u),R*sin(u),0])});for(let i=0;i<n;i++){const h=(p[i][2]+p[i+1][2])/2;items.push([h,()=>{g.strokeStyle=`rgba(95,212,198,${clamp(.75-.25*h,.25,.95)})`;g.lineWidth=2;g.beginPath();g.moveTo(p[i][0],p[i][1]);g.lineTo(p[i+1][0],p[i+1][1]);g.stroke();if(i===n-1){const u=p[n][0]-p[n-2][0],w=p[n][1]-p[n-2][1],l=hypot(u,w)||1,A=u/l*9,B=w/l*9;g.fillStyle=TEAL;g.beginPath();g.moveTo(p[n][0]+A,p[n][1]+B);g.lineTo(p[n][0]-B*.55,p[n][1]+A*.55);g.lineTo(p[n][0]+B*.55,p[n][1]-A*.55);g.fill()}}])}}
  // The spot itself: how much of the charge is still right there
  const left=v>=100?0:1,[X,Y]=at([0,0,0]);items.push([0,()=>{const w=left?9:4.5,l=g.createRadialGradient(X,Y,0,X,Y,w*2.6);l.addColorStop(0,left?"rgba(255,245,215,.95)":"rgba(255,255,255,.5)");l.addColorStop(1,"rgba(255,240,200,0)");g.fillStyle=l;g.beginPath();g.arc(X,Y,w*2.6,0,TAU);g.fill();g.fillStyle="#fff";g.beginPath();g.arc(X,Y,w*.55,0,TAU);g.fill()}]);
  items.sort((p,q)=>q[0]-p[0]).forEach(i=>i[1]());if(plain)return;
  const k=m/S.pm*.2;g.strokeStyle=FAINT;g.lineWidth=2;g.beginPath();g.moveTo(16,20);g.lineTo(16+k,20);g.stroke();say(g,"0.2 pm",16,38,"left",11);say(g,"its spin points up",up[0]+8,up[1]+4,"left",11);g.fillStyle=GOLD;g.textAlign="right";g.fillText("charge",W-14,22);if(v>0&&v<100){g.fillStyle=BLUE;g.fillText("charge that is missing",W-14,38)}
 }
 function whirl(d){const q=sea(full);mids.forEach((r,s)=>{turned[s]=(turned[s]+min(7,q.runs[s]*speed(r)/r*.8)*d)%TAU})}
 function globe(){const [g,W,H]=fit(el("Sea"));around(g,W,H)}
 function seaWords(){
  const q=sea(full),P=depth(full);put("Near",percent(q.near));put("Runs",percent(P===Infinity?1:max(0,1-min(...q.curve.map(p=>p[1])))));put("FullOut",P===0?"empty":P===Infinity?"full":`up to ${P<1?num(P,2):num(P,P<10?1:0)} mc`);
  put("SeaSay",P===0?"In an empty aether the whole electron is at the spot where you find it. It is a point, and nothing goes round it.":P===Infinity?`Nothing is left of the point. Half of the charge is more than ${num(HALF*S.pm,2)} pm away from the spot where you found some. All of it together is still exactly one, and it goes round and round. The sea made the point into a cloud.`:
   `Only the slower waves of the sea are there${P<1?", and they don’t do much yet":""}. The electron keeps them away from itself. So there is a hole in the sea round the spot, and what was pushed out of it gathers further out. The fuller the sea, the smaller and the deeper the hole. In the end it swallows the point.`);
  for(const b of el("Fills").children)b.setAttribute("aria-pressed",String(+b.dataset.v===full))
 }
 function withinPlot(){
  const [g,W,H]=fit(el("Within")),a=axes(g,W,H,{x0:0,x1:1.25,y0:0,y1:1.08,yt:[0,.25,.5,.75,1],yf:v=>percent(v),xt:[0,.25,.5,.75,1,1.25],xf:v=>num(v,2),xl:"No further than so many pm"});
  g.save();g.beginPath();g.rect(a.L,a.T-4,a.right-a.L,a.bottom-a.T+4);g.clip();line(g,[[a.L,a.y(1)],[a.right,a.y(1)]],css("--amber"),1.6,[5,4]);line(g,sea(100).curve.map(q=>[a.x(q[0]),a.y(q[1])]),css("--lilac"),1.6,[5,4]);line(g,sea(full).curve.map(q=>[a.x(q[0]),a.y(q[1])]),css("--sea"),3);g.restore()
 }
 function seaAll(){globe();seaWords();withinPlot();el("Full").value=full}

 // --- Two of them collide ---------------------------------------------------------------------------------
 // Each has the energy E. Its loop is ħc/2E in radius, and the hardest kick, back the way it came, shows nothing finer than ħ/2p.
 const energy=()=>.52*exp(+el("Energy").value/100*log(1e5/.52)),HC=S.pm*S.electron/1e3,length=v=>v>=.095?num(v,2)+" pm":v>=.00095?num(v*1e3,v>=.0095?0:1)+" fm":v>=.95e-6?num(v*1e6,v>=.95e-5?0:1)+" am":num(v*1e6,2)+" am";
 function hit(){
  const [g,W,H]=fit(el("Hit"));night(g,W,H);const E=energy(),m=S.electron/1e3,p=sqrt(E*E-m*m),fine=HC/2/p,loop=HC/2/E,k=min(W*.2,H*.33)/fine,X=W/2,Y=H/2,lump=1.205*k;
  if(lump<3e4){const q=g.createRadialGradient(X,Y,0,X,Y,min(lump*1.6,4e3));q.addColorStop(0,"rgba(201,166,255,.34)");q.addColorStop(.6,"rgba(201,166,255,.15)");q.addColorStop(1,"rgba(201,166,255,0)");g.fillStyle=q;g.fillRect(0,0,W,H)}else{g.fillStyle="rgba(201,166,255,.34)";g.fillRect(0,0,W,H)}
  g.fillStyle="rgba(255,215,106,.17)";g.strokeStyle=GOLD;g.lineWidth=1.6;g.setLineDash([6,5]);g.beginPath();g.arc(X,Y,fine*k,0,TAU);g.fill();g.stroke();g.setLineDash([]);
  g.strokeStyle=TEAL;g.lineWidth=3;g.beginPath();g.arc(X,Y,loop*k,0,TAU);g.stroke();const a=calm()?.6:-clock*3;g.fillStyle="#fff";g.beginPath();g.arc(X+loop*k*cos(a),Y+loop*k*sin(a),5,0,TAU);g.fill();
  say(g,"the finest thing that this hit can show",X,Y-fine*k-10);g.fillStyle=TEAL;g.fillText("the loop",X,loop*k<34?Y+loop*k+20:Y+4);g.fillStyle="#d9c4ff";g.textAlign="left";g.fillText("our lump, 1.2 pm",14,22)
 }
 function hitWords(){
  const E=energy(),m=S.electron/1e3,p=sqrt(E*E-m*m),fine=HC/2/p,loop=HC/2/E;put("EnergyOut",E<1e3?num(E,E<10?2:0)+" MeV":num(E/1e3,E<1e4?1:0)+" GeV");
  put("HitSay",`The faster an electron, the shorter its wave, and the smaller its loop. Here it is ${length(loop)} in radius. The hardest hit, straight back, can’t show anything finer than ${length(fine)}. So the loop always stays just out of sight, however hard you hit. Williamson and van der Mark gave this reason in 1997.`)
 }
 function lumps(){
  const [g,W,H]=fit(el("Lumps")),mev=S.electron/1e3,a=axes(g,W,H,{x0:0,x1:1.5,y0:0,y1:1.08,yt:[0,.25,.5,.75,1],yf:v=>percent(v),xt:[0,.25,.5,.75,1,1.25,1.5],xf:v=>num(v,2),xl:"How hard the kick is, MeV/c"});
  g.save();g.beginPath();g.rect(a.L,a.T-4,a.right-a.L,a.bottom-a.T+4);g.clip();line(g,[[a.L,a.y(1)],[a.right,a.y(1)]],css("--sea"),3);line(g,D.lumps.rows.map(q=>[a.x(q[0]*mev),a.y(q[1])]),css("--amber"),2.6);
  const E=energy(),k=2*sqrt(E*E-mev*mev);if(k<1.5)line(g,[[a.x(k),a.T],[a.x(k),a.bottom]],css("--ink"),1.4,[4,4]);g.restore()
 }
 function hitAll(){hit();hitWords();lumps()}

 // --- Magnetic moment anomaly -----------------------------------------------------------------------------
 function momentPlot(){
  const [g,W,H]=fit(el("Moment")),pairs=MD.electron+MD.other+MD.heavy,s1=(MD.first-MD.read)*1e6,s2=(MD.first+pairs-MD.read)*1e6,s3=(MD.first+pairs+MD.rest-MD.read)*1e6;
  const stages=[["+ 1-loop (α/2π)",s1,"--amber"],["+ lab pairs",s2,"--blue"],["+ rest of 2-loop",s3,"--sea"]];
  const a=axes(g,W,H,{x0:-.35,x1:2.1,y0:0,y1:3.6,yt:[],yf:()=>"",xt:[0,.5,1,1.5,2],xf:v=>(v>0?"+":"")+num(v,1),xl:"Difference from Fan et al. 2023 (× 10⁻⁶)"});
  line(g,[[a.x(0),a.T],[a.x(0),a.bottom]],css("--ink"),1.8,[5,4]);
  const h=max(12,(a.bottom-a.T)/7.5);
  stages.forEach(([label,val,tone],i)=>{
   const cy=a.y(2.55-.98*i),x0=a.x(0),x1=a.x(val);
   g.fillStyle=css(tone);g.fillRect(min(x0,x1),cy-h/2,max(3,abs(x1-x0)),h);
   g.font="600 11px system-ui,sans-serif";g.fillStyle=css("--ink");g.textAlign="left";
   g.fillText(`${label}: ${val>=0?"+":""}${num(val,3)}`,a.L+6,cy-h/2-5)
  });
  g.font="600 11px system-ui,sans-serif";g.fillStyle=css("--sub");g.textAlign="right";
  g.fillText(W<360?"Free wave: −1159.65 (off left)":"Free wave alone: −1159.65 (off scale left)",a.right-4,a.T+11)
 }
 function momentWords(){
  const pairs=MD.electron+MD.other+MD.heavy,total=MD.first+pairs+MD.rest,gap=(total-MD.read)*1e6;
  put("MomentTotal",num(total*1e6,3)+" × 10⁻⁶");
  put("MomentGap",`gap ${num(gap,3)} × 10⁻⁶ from measured ${num(MD.read*1e6,3)}`);
  put("MomentHeavy",num(MD.heavy*1e12,3)+" × 10⁻¹²");
  put("MomentPub",`published ${num(MD.published[0]*1e12,3)} ± ${num(MD.published[1]*1e12,3)} × 10⁻¹²`);
  const fmt=v=>(v>0?"+":"")+num(v*1e6,Math.abs(v)<1e-10?6:5);
  const rows=[
   ["Free Dirac wave","beat.py","0"],
   ["1-loop self-field (α/2π)","QED (added)",fmt(MD.first)],
   ["Electron pairs","strength.py",fmt(MD.electron)],
   ["Muon & tau pairs","strength.py",fmt(MD.other)],
   ["Heavy pairs","strength.py",fmt(MD.heavy)],
   ["Rest of 2-loop QED","QED (added)",fmt(MD.rest)],
   ["Total through 2 loops","Combined",num(total*1e6,5)],
   ["Measured (Fan et al. 2023)","Experiment",num(MD.read*1e6,5)]
  ];
  el("MomentRows").innerHTML=rows.map(r=>`<tr><th>${r[0]}</th><td>${r[1]}</td><td>${r[2]}</td></tr>`).join("");
  put("MomentSay",`Using the rubidium-recoil fine-structure constant (1/α = ${num(MD.inverse,6)}), integrating the lab’s existing pair-polarisation curve from strength.py gives ${num(MD.heavy*1e12,3)} × 10⁻¹² for heavy pairs — inside Keshavarzi et al.’s ${num(MD.published[0]*1e12,3)} ± ${num(MD.published[1]*1e12,3)} × 10⁻¹² band. Both use collision counts, so this checks our integral without independently proving Fleming’s aether. Pair polarisation alone adds only ${num(pairs*1e6,4)} × 10⁻⁶; closing the 0.116% shortfall still relies on the added 1-loop and non-polarisation 2-loop QED terms (not double-counted), leaving ${num(gap,3)} × 10⁻⁶ for 3-loop+ diagrams.`)
 }
 function momentAll(){momentPlot();momentWords()}

 // --- The numbers -----------------------------------------------------------------------------------------
 function numbers(){
  const best=D.free.at(-1),fast=D.fast.at(-1),last=polariseData.still;
  put("Space",`A cloud ${num(best.wide*S.pm,1)} pm wide goes round a circle of ${num(best.radius*S.pm,3)} pm there, and the wider it is, the closer that comes to 0.193. If it has a momentum along its axis, the circle gets smaller. In a cloud that travels, the charge makes a corkscrew, and that is narrower still.`);
  put("Fast",num(speed(HALF),1));put("Two",num(D.hydrogen.two,1));
  el("Rows").innerHTML=[["What holds it together","A hole that it makes in the pairs","We don’t know yet","Nothing has to. The pairs turn it back everywhere","Nobody knows"],["How big it is",`${num(last.pm,1)} pm`,"0.4 to 0.6 pm",`Its beat is a circle of 0.193 pm. Its charge is a cloud: half of it is within ${num(HALF*S.pm,2)} pm`,"Fleming expects 1.2 to 1.6 pm"],["In a hard collision","It would look like a lump","It would look like a lump","It looks like a point","It looks like a point"],["Its spin","½","½","½","½"],["Its magnet, next to what Dirac says",num(last.g/2,2),"1.00 on a very thin line, 1.2 in fuller sums","1.00","1.001"],["Its charge","As much as we put in","One","One, as each place holds one wave","One"],["Two that are alike","They melt into one","Not tried","They keep out of each other’s place, by a rule that we took as given","They keep apart"],["If we let it go","It lasts, but an uneven push tears some off","It would shrink and fall apart, if the sea counts in full","It lasts. Its wave spreads out, as real ones do","It lasts"]].map(r=>`<tr><th>${r[0]}</th>${r.slice(1).map(c=>`<td>${c}</td>`).join("")}</tr>`).join("");
  put("Fine",`We use units in which ħ, light speed and the weight m of the wave are 1. For an electron, ħ/mc is ${num(S.pm,3)} pm. The live sheet has ${cloud.n} × ${cloud.n} places. In full space we used 64³, and with smaller steps, or a wider space, the circle changes by less than one part in ten thousand. The width is the distance from the middle, in each direction, in which the cloud gets thinner by as much as a bell curve does in one standard deviation. The cloud round the spot comes from a formula. We checked it on a small lattice, straight from the rule that each place holds one wave, and the two agree to thirteen digits. Seen from the spot, the current makes twice Dirac’s magnet. Seen from far away it is just his, because the spot itself trembles, too.`)
 }

 // --- Hands on --------------------------------------------------------------------------------------------
 const visible=e=>{const r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.width>0};
 function run(){if(rounds>=LAST-1e-6)rounds=0;if(calm()){rounds=1;running=false;cloudAll();return}running=true;if(!playing)toggle();cloudAll()}
 function pick(k){above=k==="above";make();rounds=0;run()}
 function fill(v){full=v;seaAll()}
 function setup(){
  numbers();make();for(const b of el("Waves").children)b.onclick=()=>pick(b.dataset.k);
  let due=0;const soon=f=>()=>{cancelAnimationFrame(due);due=requestAnimationFrame(f)};
  el("Time").oninput=()=>{running=false;rounds=+el("Time").value;cloudAll()};el("Wide").oninput=soon(()=>{wide=+el("Wide").value;make();cloudAll()});
  for(const b of el("Fills").children)b.onclick=()=>fill(+b.dataset.v);el("Full").oninput=soon(()=>fill(+el("Full").value));el("Energy").oninput=soon(hitAll);
  const wake=new IntersectionObserver(q=>{if(playing||halted||calm()||!active&&root.hidden||!q.some(e=>e.isIntersecting))return;quiet=true;toggle();quiet=false});for(const k of ["Sea","Hit"])wake.observe(el(k));
  const s=el("Sea");s.onpointerdown=e=>{s.setPointerCapture(e.pointerId);look=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};s.onpointermove=e=>{if(look?.[0]!==e.pointerId)return;yaw=look[3]-(e.clientX-look[1])*.008;tilt=clamp(look[4]+(e.clientY-look[2])*.006,-PI/2,PI/2);globe()};s.onpointerup=s.onpointercancel=s.onlostpointercapture=()=>{look=null};
  s.onkeydown=e=>{const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(d){e.preventDefault();yaw-=.1*d[0];tilt=clamp(tilt+.08*d[1],-PI/2,PI/2);globe()}}
 }
 let shown=0,quiet=false;
 function tick(dt){
  const d=clamp(dt,0,.05);clock+=d;
  if(running){rounds=min(LAST,rounds+d*.45);if(rounds>=LAST)running=false;if(visible(el("Stage"))||!running){cloud.at(rounds*PI);stage();el("Time").value=rounds;if(clock-shown>.12||!running){shown=clock;words();fits()}}}
  const s=visible(el("Sea")),h=visible(el("Hit"));if(s&&full>0){whirl(d);globe()}if(h)hit();return running||s||h
 }
 function show(part){
  if(part==="both"||part==="above"){el("Stage").scrollIntoView({block:"nearest"});pick(part);return}
  if(part==="full"||part==="empty"){el("Sea").scrollIntoView({block:"center"});fill(part==="full"?100:0);if(!calm()&&!playing)toggle();return}
  if(part==="moment"){el("Moment").scrollIntoView({block:"center"});momentAll();return}
  if(part==="hit"){el("Hit").scrollIntoView({block:"center"});if(!calm()&&!playing)toggle()}
 }
 // The small picture on the overview has a cloud of its own, so that it leaves the one in the lab alone
 let small=null;
 function card(g,W,H,s){if(!small){const c=new Cloud(LoopWorld.fourier).put(3);small={c,path:follow(c)}}const done=(s*.45)%LAST;small.c.at(done*PI);draw(g,W,H*.92,{plain:true,...small,done,calmly:false})}
 return {data:D,card,around,whirl,draw(){cloudAll();seaAll();hitAll();momentAll()},tick,start(){if(quiet||running)return;if(rounds>=LAST-1e-6)rounds=0;running=true},setup,show}
})();
