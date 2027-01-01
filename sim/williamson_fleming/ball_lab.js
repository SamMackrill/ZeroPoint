const ballLab=(()=>{
 const root=document.getElementById("ballLab");if(!root)return {draw(){},pause(){}};
 const $=k=>document.getElementById("bl"+k);
 const data=/*BALLS*/,rings=/*RINGS*/,pairs=/*PAIRS*/,renew=/*RENEW*/,free=/*FREE*/,torque=/*TORQUE*/,held=/*HELD*/,one=/*ONE*/,moving=/*MOVING*/,handover=/*HANDOVER*/,gradual=/*GRADUAL*/,born=/*OWN*/,mixed=/*MIXED*/,oneWay=/*ONEWAY*/;
 const {medium:M,family:F,runs}=data,col=Object.fromEntries(data.columns.map((c,i)=>[c,i]));
 const cpt=M.w0/(2*Math.PI),f0=cpt*M.edges[0],f1=cpt*M.edges[1];
 const names=["inside","hold","band","pulses","charge","rings","pairs","free","turn","move","story","live","williamson","slow","make","push","atom","two","glass","fall","shade","kinds","pass","drop","wind","drag","spin","casimir","slits","twins","current","belt","twist","hedgehog","knots","keep","nuclei","both","along","meet","apart","topple","alike","polarise","whole","loop","beat","strength","lean","weight","same","flash","wall","swap","chime"];
 // The labs in chapters, in the order of their buttons. The overview puts its questions in the same ones.
 // `back` is for those that aren't about the electron itself.
 const CHAPTERS=[
  {name:"The electron",ask:"Can the pairs do what Williamson’s electron would have to do?",labs:["williamson","beat","same","flash","wall","swap","strength","lean","weight","chime","loop","polarise","whole","both","along","topple","alike","meet","apart","hedgehog","belt","keep","knots","twist","push","turn"]},
  {name:"Light and charge",ask:"Can a charge hold light, and can light make a charge?",labs:["live","pairs","move","slow","make"]},
  {name:"Light by itself",ask:"Can light hold itself together without a charge?",labs:["free","charge","rings","inside","hold","band","pulses"]},
  {name:"Matter",back:true,ask:"What do pairs and random waves do to atoms, glass and nuclei?",labs:["atom","two","glass","nuclei","casimir"]},
  {name:"Gravity",back:true,ask:"What makes things fall, and how fast does the news of it travel?",labs:["fall","shade","kinds","pass","drop"]},
  {name:"The aether",back:true,ask:"What do the pairs do, and would we notice if we rushed through them?",labs:["spin","current","wind","drag"]},
  {name:"Quantum puzzles",back:true,ask:"Can waves of pairs do what photons do?",labs:["slits","twins"]}];
 const chapterOf=view=>CHAPTERS.find(c=>c.labs.includes(view));
 const pct=(v,d=1)=>(100*v).toFixed(d).replace(/^-(?=0\.?0*$)/,"").replace("-","−")+"%",num=(v,d=2)=>v.toFixed(d).replace("-","−");
 // Canvas can't parse light-dark(), so let the browser resolve each token.
 const probe=document.createElement("i");probe.hidden=true;root.append(probe);
 let tokens={};
 const css=k=>tokens[k]??=(probe.style.color=`var(${k})`,getComputedStyle(probe).color);
 let mode=6,pick=F.balls.reduce((a,b,i)=>Math.abs(b.x-1.9)<Math.abs(F.balls[a].x-1.9)?i:a,0);
 let term="both",paint="energy",phase=0,dots=[],playing=false,last=0,frame=0,queued=0,film="hold/120",measure="spin",launch="solo",active=false;
 const decoded=new Map();

 function fit(canvas){
  const r=canvas.getBoundingClientRect(),q=Math.min(2,devicePixelRatio||1),w=Math.round(r.width*q),h=Math.round(r.height*q);
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
  const g=canvas.getContext("2d");g.setTransform(q,0,0,q,0,0);g.clearRect(0,0,r.width,r.height);
  return [g,r.width,r.height]
 }
 const ramp=(stops=>t=>{
  const i=Math.min(stops.length-2,Math.floor(t*(stops.length-1))),u=t*(stops.length-1)-i;
  return stops[i].map((a,k)=>a+u*(stops[i+1][k]-a))
 })([[8,25,40],[23,56,111],[52,110,176],[56,196,200],[243,252,204]]);
 const signed=t=>{const a=Math.abs(t),c=t>0?[80,229,211]:[255,179,111];return c.map((v,k)=>[8,25,40][k]+a*(v-[8,25,40][k]))};

 // --- The exact solution ---------------------------------------------------
 const ball=()=>F.balls[pick];
 function at(b,r){
  const q=Math.min(r/F.step,F.r.length-1.001),i=Math.floor(q),u=q-i;
  return ["f_r","slope_r","P_r"].map(k=>b[k][i]+u*(b[k][i+1]-b[k][i]))
 }
 function local(b,x,y,angle){
  const w=2*Math.PI*b.f,r=Math.hypot(x,y),[f,s,P]=at(b,r),fx=x*s,fy=y*s,c=Math.cos(angle),n=Math.sin(angle);
  const Bz=(fx*c+fy*n)/w,Pi=(fy*c-fx*n)/w,V=M.w0**2/(2*M.g)*((1-M.zeta)*P*P+M.zeta*Math.log1p(P*P));
  const u=M.share*f*f/2+(r*s)**2/(2*w*w)+w*w*P*P/(2*M.g)+V;
  const eb=[f*n*Bz,-f*c*Bz],pe=[f*c*Pi,f*n*Pi];
  return {u,Pi,S:term==="eb"?eb:term==="pi"?pe:[eb[0]+pe[0],eb[1]+pe[1]]}
 }
 const REACH=.36;
 function reseed(){
  dots=[];for(let ring=0;ring<6;ring++)for(let k=0;k<6+ring*4;k++){
   const r=.035+.04*ring,a=2*Math.PI*(k/(6+ring*4))+ring*.7;dots.push([r*Math.cos(a),r*Math.sin(a),r,a])
  }
 }
 const raster=document.createElement("canvas");raster.width=raster.height=90;
 function inside(){
  const b=ball(),[g,W,H]=fit($("Scene")),R=Math.min(W,H)/2-8,cx=W/2,cy=H/2,k=R/REACH;
  const image=raster.getContext("2d"),px=image.createImageData(90,90);
  const top=local(b,0,0,0).u;let peak=0;
  for(const r of F.r)peak=Math.max(peak,Math.abs(at(b,r)[1]*r)/(2*Math.PI*b.f));
  for(let j=0;j<90;j++)for(let i=0;i<90;i++){
   const x=(i+.5)/45*REACH-REACH,y=REACH-(j+.5)/45*REACH,q=local(b,x,y,phase),o=4*(90*j+i);
   const c=paint==="pivot"?signed(Math.max(-1,Math.min(1,q.Pi/peak))):ramp(Math.sqrt(Math.min(1,q.u/top)));
   px.data.set([c[0],c[1],c[2],255*Math.min(1,Math.max(0,(REACH*1.02-Math.hypot(x,y))/.03))],o)
  }
  image.putImageData(px,0,0);g.imageSmoothingEnabled=true;g.drawImage(raster,cx-R,cy-R,2*R,2*R);
  // Edge of the transparent core. Outside it the medium reflects this frequency.
  let wall=0;for(const r of F.r){const [f,,P]=at(b,r);if(M.share*f>P)wall=r}
  g.setLineDash([5,5]);g.strokeStyle="#ffffffb0";g.lineWidth=1.2;g.beginPath();g.arc(cx,cy,wall*k,0,7);g.stroke();g.setLineDash([]);
  g.fillStyle="#e6f4fb";g.font="11px system-ui,sans-serif";g.textAlign="left";
  g.fillText("Dashed ring: clear inside, mirror outside",12,H-12);
  let Smax=0;for(const r of F.r){const [f,s]=at(b,r);Smax=Math.max(Smax,Math.abs(f*s*r)/(2*Math.PI*b.f))}
  g.lineWidth=1.6;g.strokeStyle=g.fillStyle="#ffd58f";
  for(let i=-4;i<=4;i++)for(let j=-4;j<=4;j++){
   const x=i*.066,y=j*.066;if(Math.hypot(x,y)>.3)continue;
   const S=local(b,x,y,phase).S,m=Math.hypot(...S)/Smax;if(m<.04)continue;
   const L=30*Math.sqrt(m),ux=S[0]/Math.hypot(...S),uy=-S[1]/Math.hypot(...S),X=cx+x*k,Y=cy-y*k;
   arrow(g,X-ux*L/2,Y-uy*L/2,X+ux*L/2,Y+uy*L/2,5)
  }
  g.fillStyle="#fff";for(const d of dots){g.beginPath();g.arc(cx+d[0]*k,cy-d[1]*k,2.1,0,7);g.fill()}
  g.strokeStyle=g.fillStyle="#ff7fa5";g.lineWidth=3.4;const E=44;
  arrow(g,cx-E*Math.cos(phase)*.6,cy+E*Math.sin(phase)*.6,cx+E*Math.cos(phase),cy-E*Math.sin(phase),10);
  $("Turn").textContent=num(phase/(2*Math.PI),1)+" field turns · "+num(phase/(2*Math.PI)*b.turns,2)+" energy circuits (mean)"
 }
 function arrow(g,x0,y0,x1,y1,h){
  const a=Math.atan2(y1-y0,x1-x0);g.beginPath();g.moveTo(x0,y0);g.lineTo(x1,y1);g.stroke();
  g.beginPath();g.moveTo(x1+Math.cos(a)*h*.6,y1+Math.sin(a)*h*.6);g.lineTo(x1+Math.cos(a+2.4)*h,y1+Math.sin(a+2.4)*h);g.lineTo(x1+Math.cos(a-2.4)*h,y1+Math.sin(a-2.4)*h);g.fill()
 }
 function advance(turns){
  const b=ball(),steps=Math.max(1,Math.ceil(turns/.04)),h=turns/steps/b.f;
  for(let i=0;i<steps;i++){
   for(const d of dots){
    const q=local(b,d[0],d[1],phase),mx=d[0]+h/2*q.S[0]/q.u,my=d[1]+h/2*q.S[1]/q.u,m=local(b,mx,my,phase+Math.PI*turns/steps);
    d[0]+=h*m.S[0]/m.u;d[1]+=h*m.S[1]/m.u
   }
   phase+=2*Math.PI*turns/steps
  }
 }
 function readBall(){
  const b=ball();
  $("Freq").textContent=num(b.f,2);$("Energy").textContent=num(b.U,b.U<1?3:2);$("Half").textContent=num(b.half,3)+" λ₀";
  $("Circuit").textContent=num(1/b.turns,0)+" field turns";$("Speed").textContent=num(b.speed,2)+" c";
  $("Spin").textContent=num(b.spin,2);$("Light").textContent=pct(b.light,0);
  const s=stability(b.x);$("Fate").textContent=s
 }
 const kicks=Object.keys(runs).filter(k=>/^kick\/[\d.]+$/.test(k)).map(k=>({x:+k.slice(5),k})).sort((a,b)=>a.x-b.x);
 // Broken patches keep energy as ripples two cells wide. Dipole spin averages those out.
 const spinning=(r,p)=>p[col.spin]/r.rows[0][col.spin];
 const share=(r,p)=>measure==="spin"?spinning(r,p):p[col.total]/r.U0;
 const end=r=>spinning(r,r.rows.at(-1));
 function stability(x){
  const n=kicks.reduce((a,b)=>Math.abs(b.x-x)<Math.abs(a.x-x)?b:a);
  if(Math.abs(n.x-x)>.012)return "This one wasn’t pushed in 3D.";
  const long=runs[n.k+"long"];
  return "After a 10% random push, "+pct(end(runs[n.k]),1)+" of the spin is left at 100 T₀"+(long?" and "+pct(end(long),1)+" at 400 T₀.":".")
 }

 // --- Charts ----------------------------------------------------------------
 function axes(g,W,H,o){
  const L=46,B=30,T=12,Rr=12,x=v=>L+(v-o.x0)/(o.x1-o.x0)*(W-L-Rr),y=v=>{
   const u=o.log?(Math.log10(v)-Math.log10(o.y0))/(Math.log10(o.y1)-Math.log10(o.y0)):(v-o.y0)/(o.y1-o.y0);return H-B-u*(H-B-T)};
  g.font="11px system-ui,sans-serif";g.lineWidth=1;g.fillStyle=css("--sub");g.strokeStyle=css("--line");
  g.textAlign="right";g.textBaseline="middle";
  for(const t of o.yt){g.beginPath();g.moveTo(L,y(t));g.lineTo(W-Rr,y(t));g.stroke();g.fillText(o.yf(t),L-6,y(t))}
  g.textAlign="center";g.textBaseline="top";for(const t of o.xt)g.fillText(o.xf?o.xf(t):t,x(t),H-B+5);
  g.fillText(o.xl,(L+W-Rr)/2,H-13);g.textBaseline="alphabetic";return {x,y,L,T,bottom:H-B,right:W-Rr}
 }
 function line(g,pts,color,width=2,dash=[]){
  g.strokeStyle=color;g.lineWidth=width;g.setLineDash(dash);g.beginPath();pts.forEach((p,i)=>i?g.lineTo(...p):g.moveTo(...p));g.stroke();g.setLineDash([])
 }
 function shade(g,a,labels){
  g.fillStyle=css("--blband");g.fillRect(a.x(f0),a.T,a.x(f1)-a.x(f0),a.bottom-a.T);
  if(labels){g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="center";
   g.fillText("stop band",(a.x(f0)+a.x(f1))/2,a.T+13)}
 }
 function energyMap(){
  const [g,W,H]=fit($("Map")),a=axes(g,W,H,{x0:0,x1:9,y0:.02,y1:60,log:true,yt:[.1,1,10],yf:v=>v,xt:[0,1,2,3,4,5,6,7,8,9],xl:"Frequency · turns per T₀"});
  shade(g,a,true);
  const least=F.balls.reduce((m,b)=>b.U<m.U?b:m);
  line(g,[[a.L,a.y(least.U)],[a.right,a.y(least.U)]],css("--amber"),1.2,[4,4]);
  g.textAlign="left";g.fillStyle=css("--amber");g.font="11px system-ui,sans-serif";g.fillText("least energy: "+least.U.toFixed(3),a.x(1)+5,a.y(least.U)-5);
  line(g,F.balls.map(b=>[a.x(b.f),a.y(b.U)]),css("--sea"),2.4);
  line(g,[[a.x(1),a.bottom],[a.x(1),a.T+20]],css("--sub"),1.4,[2,3]);g.fillStyle=css("--ink");g.fillText("earlier collisions",a.x(1)+5,a.T+29);
  const b=ball();g.fillStyle=css("--sea");g.beginPath();g.arc(a.x(b.f),a.y(b.U),6,0,7);g.fill();g.strokeStyle=css("--blpaper");g.lineWidth=2;g.stroke()
 }
 const holds=[["hold/120","Exact patch","--sea"],["kick/1.9","Pushed, weaker patch","--blue"],["kick/1.6","Pushed, stronger patch","--lilac"],["hold/nopivot","Pivot off","--amber"],["hold/linear","Ordinary dipoles","--sub"]];
 const strips={solo:"One strong pulse",weak:"One weak pulse",add:"Two pulses, spins match",cancel:"Two pulses, spins oppose"};
 const current=()=>mode===1?runs[film]:runs["meet/"+launch+"160"];
 function frames(r){
  if(!decoded.has(r))decoded.set(r,Object.fromEntries(["energy","spin"].filter(k=>r.film[k]).map(k=>[k,Uint8Array.from(atob(r.film[k]),c=>c.charCodeAt(0))])));
  return decoded.get(r)
 }
 const seekers=[null,$("Seek"),null,$("PulseSeek"),null,$("RingSeek"),null,$("FreeSeek")];
 function picture(canvas,r,i,kind){
  const [g,W,H]=fit(canvas),n=r.film.tiles,a=frames(r)[kind],size=Math.min(W,H);
  const tile=document.createElement("canvas");tile.width=tile.height=n;const t=tile.getContext("2d"),px=t.createImageData(n,n);
  const side=r.film.plane==="xz";
  for(let p=0;p<n;p++)for(let q=0;q<n;q++){
   // First index is x. Pulses travel along z, drawn left to right.
   const v=a[i*n*n+p*n+q],c=kind==="spin"?signed(Math.max(-1,Math.min(1,(v-128)/127*1.25))):ramp(Math.min(1,v/255*1.1));
   const X=side?q:p,Y=n-1-(side?p:q);px.data.set([c[0],c[1],c[2],255],4*(Y*n+X))
  }
  t.putImageData(px,0,0);g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";
  const w=side?Math.min(W,H*2):size,h=side?w/2:size,L=r.film.width||r.config.length;
  // The beam view keeps the full length and the central half of the height.
  if(side)g.drawImage(tile,0,n/4,n,n/2,(W-w)/2,(H-h)/2,w,h);else g.drawImage(tile,(W-w)/2,(H-h)/2,w,h);
  g.strokeStyle=g.fillStyle="#d8e8f1";g.lineWidth=2;const k=w/L*.5,x=(W-w)/2+12,y=(H+h)/2-12;
  g.beginPath();g.moveTo(x,y);g.lineTo(x+k,y);g.stroke();g.font="11px system-ui,sans-serif";g.textAlign="left";g.fillText("0.5 λ₀",x,y-6)
 }
 function hold(){
  const r=runs[film],i=+$("Seek").value,row=r.rows[i];picture($("Film"),r,i,"energy");
  $("Clock").textContent=num(row[0],0)+" T₀";
  $("Kept").textContent=pct(share(r,row));$("KeptLabel").textContent=measure==="spin"?"Still spinning":"Energy still in the box";
  $("KeptNote").textContent={"hold/120":"The computed patch, launched with nothing added. The field turns about 670 times in this film.",
   "kick/1.9":"A weaker patch at a higher frequency, with a 10% random push on every dipole. It sheds a little energy, then settles and keeps turning.",
   "kick/1.6":"A stronger patch at a lower frequency, with the same push. The disturbance grows until the patch breaks into fine ripples. Much of the energy stays in the box, but it no longer turns together.",
   "hold/nopivot":"The same launch with the pivot switched off. Almost all the energy stays, but the rotation is gone within 10 T₀. What’s left is dipoles shaking in ripples about two cells wide.",
   "hold/linear":"The same launch in dipoles that never soften. No clear pocket opens, so the light spreads out and leaves."}[film];
  const [g,W,H]=fit($("Decay")),a=axes(g,W,H,{x0:0,x1:100,y0:0,y1:1,yt:[0,.25,.5,.75,1],yf:v=>pct(v,0),xt:[0,20,40,60,80,100],xl:"Time · T₀"});
  for(const [k,,c] of holds){const q=runs[k];line(g,q.rows.map(p=>[a.x(p[0]),a.y(Math.max(0,Math.min(1,share(q,p))))]),css(c),k===film?3.4:1.5)}
  line(g,[[a.x(row[0]),a.T],[a.x(row[0]),a.bottom]],css("--ink"),1);
  g.fillStyle=css("--ink");g.beginPath();g.arc(a.x(row[0]),a.y(Math.max(0,Math.min(1,share(r,row)))),4.5,0,7);g.fill()
 }
 function band(){
  const [g,W,H]=fit($("Scan")),a=axes(g,W,H,{x0:0,x1:9.4,y0:0,y1:1.8,yt:[0,.5,1,1.5],yf:v=>pct(v,0),xt:[0,1,2,3,4,5,6,7,8,9],xl:"Launch frequency · turns per T₀"});
  shade(g,a,true);
  const scans=Object.keys(runs).filter(k=>k.startsWith("scan/")).map(k=>[+k.slice(5)*cpt,runs[k]]).sort((p,q)=>p[0]-q[0]);
  for(const [c,value] of [["--lilac",r=>Math.max(0,end(r))],["--sea",r=>r.rows.at(-1)[col.total]/r.U0]]){
   const pts=scans.map(([f,r])=>[a.x(f),a.y(value(r))]);line(g,pts,css(c),2);
   g.fillStyle=css(c);for(const p of pts){g.beginPath();g.arc(...p,4.2,0,7);g.fill()}
  }
  const [h,w2,h2]=fit($("Kicks")),b=axes(h,w2,h2,{x0:5.6,x1:7.1,y0:0,y1:1,yt:[0,.25,.5,.75,1],yf:v=>pct(v,0),xt:[5.6,5.8,6,6.2,6.4,6.6,6.8,7],xl:"Patch frequency · turns per T₀"});
  const f=x=>cpt*Math.sqrt(x);
  line(h,kicks.map(q=>[b.x(f(q.x)),b.y(Math.max(0,end(runs[q.k])))]),css("--blue"),2);
  for(const q of kicks){h.fillStyle=css("--blue");h.beginPath();h.arc(b.x(f(q.x)),b.y(Math.max(0,end(runs[q.k]))),4.2,0,7);h.fill()}
  h.lineWidth=2;
  for(const [tag,c,s] of [["fine","--amber",7],["seed2","--lilac",5],["long","--ink",6]])for(const k of Object.keys(runs).filter(k=>/^kick\/[\d.]+/.test(k)&&k.replace(/^kick\/[\d.]+/,"")===tag)){
   const X=b.x(f(parseFloat(k.slice(5)))),Y=b.y(Math.max(0,end(runs[k])));h.strokeStyle=css(c);
   if(tag==="fine")h.strokeRect(X-s,Y-s,2*s,2*s);else if(tag==="long"){h.beginPath();h.moveTo(X,Y-s);h.lineTo(X+s,Y+s);h.lineTo(X-s,Y+s);h.closePath();h.stroke()}else{h.beginPath();h.moveTo(X-s,Y-s);h.lineTo(X+s,Y+s);h.moveTo(X-s,Y+s);h.lineTo(X+s,Y-s);h.stroke()}
  }
 }
 function pulses(){
  const r=current(),i=+$("PulseSeek").value,row=r.rows[i];
  picture($("Beam"),r,i,$("BeamPaint").value);
  $("PulseClock").textContent=num(row[0],2)+" T₀";
  $("PulseKept").textContent=num(row[col.total],3);$("PulseLeft").textContent=num(row[col.lower],3);$("PulseRight").textContent=num(row[col.upper],3);
  const spin=v=>(v>0?"+":"")+num(1000*v,2);
  $("SpinLeft").textContent=spin(row[col.spin_lower]);$("SpinRight").textContent=spin(row[col.spin_upper]);
  const top=Math.max(...r.rows.map(p=>p[col.total]))*1.05,[g,W,H]=fit($("PulseChart"));
  const step=top>.4?.1:top>.2?.05:top>.05?.05:.01,ticks=[];for(let t=0;t<=top;t+=step)ticks.push(t);
  const a=axes(g,W,H,{x0:0,x1:24,y0:0,y1:top,yt:ticks,yf:v=>v.toFixed(2),xt:[0,4,8,12,16,20,24],xl:"Time · T₀"}),least=Math.min(...F.balls.map(b=>b.U));
  if(least<top)line(g,[[a.L,a.y(least)],[a.right,a.y(least)]],css("--amber"),1.3,[4,4]);
  for(const [n,c,w] of [["96","--line",1.6],["128","--lilac",1.6],["160","--sea",3]])
   line(g,runs["meet/"+launch+n].rows.map(p=>[a.x(p[0]),a.y(p[col.total])]),css(c),w);
  line(g,[[a.x(row[0]),a.T],[a.x(row[0]),a.bottom]],css("--ink"),1)
 }
 const PULSE_NOTES={
  solo:"No patch is inserted and the pivot starts at zero. The pulse sheds about a third of its energy, then the rest travels as one compact spinning patch at roughly 0.3 c. The three grids agree to within 0.006 on the final energy. The patch turns round at the ends because the dipoles there stop softening. That is the edge of the box at work.",
  weak:"The same pulse at a third of the strength carries 0.030, less than the 0.040 that any patch needs. It spreads out and is gone.",
  add:"Both pulses turn the same way. After they meet, a patch holding about 0.18 stays at the centre while the rest moves off in both directions.",
  cancel:"The pulses turn opposite ways. They pass through each other and two patches carry on, with opposite spins and total spin zero. They already existed before they met, so this isn’t a pair being created. After about 16 T₀ they bounce off the ends and meet again, and from there the grids give different answers."};
 // --- Light round a charge, and free rings -----------------------------------
 const RC=Object.fromEntries(rings.ring_columns.map((c,i)=>[c,i])),SC=Object.fromEntries(rings.shell_columns.map((c,i)=>[c,i]));
 const HEADS={patch:[$("Brow").textContent,$("Title").textContent,$("Lead").innerHTML],
  pairs:["No pivot · no field but the pairs","Light held by the pairs alone","In Fleming’s aether the pairs carry the whole field. The earlier traps failed there, because each needed empty space to carry a share. This one doesn’t. Put a charge in the middle and weak light stays wrapped round it. <strong>The pairs stay put and only the pattern goes round.</strong>"],
  move:["An electron on the move","Nothing slides. The pattern forms again further on","Hand a charge from one place to the next and no pair has to leave its own. Each one only turns to face the charge’s new place, as Fleming has his electron jump “from place to place” (<cite>Quantum jumps</cite>). <strong>Choose how the charge goes on, and see whether the light it holds comes too.</strong>"],
  live:["Live · worked out as you watch","Carry a charge about. Does its light keep up?","This one is no recording. Your browser is working out a flat world of dipole pairs right now, so you can try things we never ran. <strong>Drag the charge slowly, then quickly.</strong> Jump it, bring up a second one, or take it away."],
  williamson:["Williamson and van der Mark’s electron","Does their loop keep its light in?","In 1997 John Williamson and Martin van der Mark pictured an electron as one wavelength of light going twice round a loop. They took it as given that the light stays in. We launched it among pairs that carry the whole field, and let go. <strong>Nearly all of it leaves before it has been round four times.</strong>"],
  slow:["Fleming’s slower light","Can a charge slow light and still hold it?","Fleming says light goes slower near matter, because matter adds to the torque. Our rule has done the opposite: where a charge lines up the pairs, long waves speed up. So here you can raise the magnetic constant near the charge until they slow down. <strong>The light we had been holding gets away. Other light stays.</strong>"],
  make:["Light, and nothing else","Can light make its own charge?","So far we have always put the charge in ourselves. Williamson’s electron has to make its own out of light. Suppose a pair can only be turned so far. Past that it comes apart, and each end joins a neighbour’s. <strong>Send in a ring of light and watch what it leaves in the middle.</strong>"],
  push:["A charge with no mass of its own","What keeps a charge going?","Until now we chose how each charge moved. Here nobody does. The charge has no mass, and at every jump it goes where the pairs round it pull it. <strong>Press and hold beside the charge to pull it along, then let go.</strong> It carries on by itself."],
  atom:["An electron and a nucleus","Why doesn’t the electron fall in?","An electron going round a nucleus should give off light, lose energy and fall in. So something must keep it up. Here the electron has no mass, and it moves in jumps, as Fleming suggests. <strong>With nothing else it does fall in. Add weak random light and it hovers in a cloud, as big as quantum mechanics says. In strong light it gets away.</strong>"],
  two:["Two atoms","Do two atoms pull on each other?","An atom has as much plus as minus, so two of them should take no notice of each other. Yet real ones pull. Without that, argon would never turn liquid. Here are two atoms whose electrons have no mass and move in jumps. <strong>Let the same random light go past both and they pull on each other, just as hard as quantum mechanics says. Give each light of its own and they push instead.</strong>"],
  glass:["Light and atoms","Why does light go slower in glass?","Light crosses a window at about two thirds of its usual speed, and speeds up again on the way out. Here is a block of atoms in the path of a wave. Each has an electron on a spring, with no mass, and the pairs between them are the same as anywhere else. <strong>Nobody tells the light to slow down. It does, it bends, and with the springs cut the block turns into a mirror.</strong>"],
  fall:["Slow light and gravity","Does slow light make things fall?","Fleming says a heavy body makes the pairs near it resist more, so that light goes slower there. Here is a heavy ball with light slowed round it, just as he says, and nothing else. Free light bends as it goes past. <strong>Light that is trapped between two mirrors falls, though we add no pull, and goes round the ball like a planet. How fast it falls depends on whether things shrink where light is slow.</strong>"],
  shade:["Fatio’s push","Could a push from all sides be gravity?","Fleming doesn’t think that bodies pull on each other. Something streams through space from all sides, he says, and each body keeps some of it off the other, so they are pushed together. Here random waves run through the aether from all sides, and two bodies stand in their way. The aether is between the bodies as well, but fewer waves get there. <strong>If they keep the energy of the waves that they stop, they are pushed together just as gravity would do it, and they heat up. If they give back what they take, they stay cool, and the push is gone.</strong>"],
  kinds:["Two kinds of pairs","Do two kinds of pairs push further than one?","Pushes that come from jitter fade far too fast with distance to be gravity. Fleming knows that, and hopes that space filled with two kinds of pairs, like electrons and like protons, can do better. When their electric charges pull, their matter charges push, and he takes that push for gravity. <strong>Here are both forces, between every two ends. Each push comes with a pull that is just as strong, so nothing is left to reach far.</strong>"],
  pass:["Speed of gravity","Does gravity have to be faster than light?","Fleming says that gravity must be at least 20 thousand million times as fast as light. Otherwise, he says, planets would be pulled to where things were some time ago, and fly off. <strong>Here each new pair only takes over from its neighbours, at light speed. That is enough: the pull points to where a star is now, or very nearly, it goes down with distance as gravity does, and orbits last.</strong>"],
  story:["Williamson’s electron in Fleming’s aether","How close are we to an electron?","In 1997 John Williamson and Martin van der Mark asked whether an electron could be light that goes twice round a small loop. Ray Fleming says that space is an aether full of dipole pairs. Light is only energy that runs through them as waves. We try to make the one out of the other. <strong>We can make several parts of an electron, but never all of them in one thing.</strong>"],
  turn:["Fleming’s electron · how would it start to spin?","Do the pairs all turn one way?","Fleming says an electron’s spin isn’t in the electron. Pairs form round its charge pointing at random, swing into line and vanish, over and over. Neighbours find it easier to turn the same way, so in his picture they “preferentially rotate in one direction” (<cite>Particle Spin</cite>, p. 3). <strong>We let them try, and they don’t.</strong> At any moment about as many turn one way as the other."],
  drop:["Falling alike","Do all things fall alike?","Mirrors held the light in “Slow light and gravity”. These patches of light hold themselves together. Let go where light and pairs are slower further down, they fall, though we add no pull. <strong>But they only fall alike, and like a stone, if each pair hands its swing on to its neighbours at light speed. If pairs keep their swing to themselves, a strong patch beats a weak one, and both beat the stone.</strong>"],
  wind:["Aether wind","Could we feel the aether rush by?","Fleming’s aether stays put, and light goes at light speed next to it. So a room that rushes along has an aether wind blowing through it. We put mirrors round a lamp, and let it flash. <strong>If the room keeps its shape, light comes back late and blurred, and the wind shows. If we make it shorter, by the rule that our patches of light came close to by themselves, nothing shows.</strong>"],
  spin:["Spinning pairs","What keeps the pairs turning?","Fleming’s pairs turn, but a pair that turns gives off light, and that slows it down. Here we leave pairs alone with random light and see what they do. <strong>In light with Planck’s zero-point energies they settle at much the same average spin, close to ℏ, however hard they are to turn and however much charge they have.</strong> Along any one line that is ½ ℏ. But each pair has a spin of its own, which keeps changing."],
  casimir:["Casimir’s push","Could light hold a nucleus together?","Random light waves run through the aether every way. Between two mirrors there is just as much aether as outside, but the waves in it are a little weaker. So the waves outside push the mirrors together. Fleming calls this the model for every force, and says that it is what holds protons together in a nucleus. Here we let the light push two plates, and then work out the pull between two balls the size of protons. <strong>If protons were perfect mirrors, at a gap of 1 fm light would pull them together about as hard as the nuclear force does, much as he says. But real protons let nearly all light through, and then the pull is more than a million times too weak.</strong>"],
  slits:["Two slits","Do two slits need fields faster than light?","Send photons at a wall with two slits, one by one. Each makes one dot, but together the dots make fringes, as if each photon had gone through both slits. Fleming says that this needs fields much faster than light. Here a photon is a wave of pairs all round, and a central pair that goes where the energy of the wave goes. <strong>The wave goes through both slits at light speed, the pair goes through one, and the fringes come out as they do for light. If the wave spread sideways any faster, they would be further apart.</strong>"],
  twins:["Twin photons","Is this where fields must be faster than light?","Some light sources make photons two at a time, with an odd link between them. If two filters stand alike, both photons always do the same. If they don’t, the two do the same less often than any plan made at the lamp allows. Fleming doesn’t write about them, as far as we have found, so we asked on his behalf whether his photons could do it. <strong>Not if each goes its own way. But if the first could send word through the aether to the other, and word were much faster than light, they would do what real ones do. The two tests we looked at can’t rule out word as fast as Fleming’s fields.</strong>"],
  current:["Magnetism","Is magnetism spinning pairs?","Fleming says that a magnetic field is pairs of the aether that spin beside moving charges. So we send charges past his pairs and watch. <strong>If the charges in a wire come at random gaps, the pairs do keep turning, the way he says, and about half as fast at twice the distance. But they can’t tell plus charges from minus ones, and a compass can. They also sweep plus and minus charges to the same side, where a magnet sends them to opposite ones. Maxwell’s own picture of 1861 had something more: wheels that spin between the parts that lean. Those do give the right field.</strong>"],
  belt:["Two whole turns","Can a ball keep turning without tearing the aether?","In quantum mechanics the wave of an electron is back as it was only after two whole turns. One isn’t enough. That sounds impossible, but here you can see something like it: a ball holds on to the pairs that touch it, and we turn it. <strong>If pairs can only turn the way the ball does, the aether winds up tighter and tighter. If they can turn any way and each holds on to its neighbours, they come free again after every two turns, and not after one. So the ball could turn for ever, if it doesn’t turn too fast. But somebody has to keep turning it, as it gives off waves.</strong>"],
  twist:["Charge as a twist","What if a charge is a twist in the pairs?","Fleming’s pairs point at a charge, and then <a href=\"#ball/current\">they can’t tell plus from minus as magnets do</a>. Here they point at nothing. They only want to stand as their neighbours do. <strong>A charge is a place round which they make a whole turn, one way for plus and the other way for minus. In a flat world that one rule gives light, charges that push and pull each other, and magnetism with the right sign. Two strong beams of light can make new charges, as many plus as minus.</strong> But it only works in a flat world. <a href=\"#ball/hedgehog\">In real space it takes something more</a>."],
  hedgehog:["Charge in real space","Can a charge be nothing but the way that the pairs point?","Fleming’s pairs point at a charge. Here we put in no charge: <strong>a charge is a place that all pairs round it point away from or towards. If there are wheels between the pairs, as Maxwell once drew them, that is enough in real space. The field falls to a quarter when the distance doubles, plus and minus pull and two alike push, and a moving charge turns the wheels as its magnetic field should. Light that hits light can make new charges.</strong> But such an electron would be far too big."],
  knots:["Knots of pairs","Can Williamson’s double loop hold itself together as a knot?","In 1867 Lord Kelvin thought that atoms are knotted rings in the aether. In 1997 Williamson and van der Mark drew the electron as light that goes twice round a loop. <strong>Here pairs make such a ring. Those that point one way lie on a loop, and the loops of any two ways are linked like a chain. If it costs energy to make a field, the ring holds itself together, and so does a trefoil. But Williamson’s double loop only stands like a pencil on its tip. Slide its halves a little sideways, and it falls over into a single ring.</strong> And none of these has a charge, so none is an electron."],
  nuclei:["Protons as knots","Could protons be knots in the pairs?","Take a place, and turn each pair about the line that runs from it to that place: not at all far away, half round nearer by, and right round in the middle. Nothing can comb that out again. <strong>Such knots last, pull at each other if they are turned the right way, and join into hollow shells with holes, as Tony Skyrme found in 1961. We tie them in Fleming’s pairs. One that is as heavy and as big as a proton can keep the whole of a proton’s spin.</strong> But it has no electric charge yet, and together they hold on to each other more than ten times too tightly."],
  both:["Charge and spin in one","Can one thing have a charge and an electron’s spin?","In our charge all pairs point away from one place, and in the middle they can’t agree. So a wave can hide there. We let one in that counts how far the pairs have turned. <strong>It stays, and it turns on and on. If you walk round the charge, you have to go round twice before the wave fits together again, just as in Williamson and van der Mark’s drawing, and that gives it an electron’s spin. Without the charge the same wave has no spin at all.</strong> It is a magnet too, but how strong a one depends on a number that we choose."],
  meet:["When two meet","Do two of our electrons do what two real ones do?","We put two charges next to each other, each with a wave in it, and let go. <strong>A plus and a minus pull each other, meet and vanish, and light runs out, as when an electron meets its opposite. Two strong charges that are alike push each other away. But with a charge as weak as an electron’s, two that touch melt into one, and real electrons never do that.</strong>"],
  apart:["Keeping two apart","What could keep two electrons apart?","Two of our electrons melt into one if they come near, and real ones never do. Ray Fleming says that there is a second charge besides the electric one: matter pushes matter away, and pulls antimatter in. So we gave ours one. <strong>With a strong enough second charge they push each other back and part, unless they come too fast. But if it is only as strong as the electric charge, as Fleming says in his book, it changes nothing. Two gain by melting until it is about a thousand times stronger, and real electrons don’t show any push like that.</strong>"],
  topple:["Does its spin last?","Can our electron lose its spin?","A real electron never stops spinning. Ours went on turning too, but we had made it perfectly round, and we never waited long. Now we give it a knock and wait. <strong>After a light knock it wobbles, but it stays upright and keeps nearly all of its spin. After a hard one it topples and tumbles end over end, and the knock has taken a quarter of its spin or more, for good. No real electron can do that, because its spin comes in steps. Nothing in our rules makes such steps.</strong>"],
 chime:["A ringing aether","Can the aether ring?","If pairs that hold each other tipped give things their weight, they can also ring. Fleming calls the famous particle of 125 GeV just one more resonance. Could it be the aether itself that rings? <strong>It would hold on to each thing as hard as the thing is heavy, and that is just what was read. But in the simplest sum it rings at 345 GeV, which is 2.76 times too high.</strong>"],
 swap:["Changing places","Why do two electrons keep apart?","Two electrons can’t be in the same place in the same state. Fleming asks which force does that. <strong>It may not take any. If something fits together only after two rounds, as Williamson’s electron does, then its wave is upside down after one. And for pairs that hold on to each other, to change places is the same as to turn once. So two that are alike can’t share a place. With that, helium comes out where it was found.</strong>"],
 wall:["A turn in full space","Can the pairs turn right round in full space?","On a row of pairs, an electron is light with one whole turn of the pairs in it. Is there such a turn in full space, and what does it hold? <strong>It would twist the swing of light by 1/137 of a radian, and in crystals just that has been read. In a magnet it holds exactly one electron for each line of the field. But a flash of light alone can’t make one. And an electron can’t be a turn that closes to a ring, because the magnet that this takes would weigh far more than an electron does. So its charge must sit in the wave.</strong>"],
 flash:["Inside a flash","What is inside a flash of light?","Ray Fleming says that light is made of pairs of an electron and a positron. On our row of pairs that worked, but a row has no room for light to swing in two ways, as real light does. So here is light in full space. <strong>There, pairs open inside it, go round each other and close again, and which way they go round is which way the light turns. They have been hit at CERN. How they share the light’s energy comes out right with nothing adjusted, and they open about as wide as Williamson’s loop. But they are as heavy as free ones, which Fleming says they are not.</strong>"],
 same:["Light and electron","Are light and an electron the same stuff?","Ray Fleming says that light is made of pairs of an electron and a positron. John Williamson says that an electron is made of light. Can both be right? We took the simplest aether in which that can be worked out exactly: one row of pairs, in which nothing has weight. <strong>There, both are turns of the same pairs. In a flash of light the pairs swing out and come back, and in an electron they go right round, once. That makes exactly one electron, two can’t share a place, and electrons in a cold chip behave just so. In full space we can’t do it yet.</strong>"],
 weight:["Why it has weight","Why does an electron have weight?","Light has no weight, so it can never rest. An electron has weight. Ray Fleming says that weight is energy of the aether that a thing pushes out of its place, and that no Higgs field is needed for it. We looked for what the pairs must do to bring that about. <strong>If they pull on each other hard enough, they hold each other tipped, and every wave among them keeps turning over. An electron takes the place of one pair, and it weighs just as much as the energy that this pair can no longer give. But the pull between charges is far too weak for that, and we don’t know yet what else does it.</strong>"],
 lean:["82 charges at once","Do 82 charges do 82 times as much?","Ray Fleming says that each charge always lines up the same amount of the aether. Then the 82 protons in a nucleus of lead should do 82 times as much as one. We worked that out for Dirac’s full aether, and held it against what detectors have read. <strong>Close to many charges, the pairs lean a bit more than their share. Muons that fall round mercury, thallium and lead bear that out. Round one electron the rule holds very well. And if the field gets too strong, it tears pairs right out, and new electrons and positrons fly off.</strong>"],
 strength:["How strong a charge","How strong is a charge?","Ray Fleming says that a charge is a “unit polariser”. It always lines up the same amount of the aether, and how strong it is depends only on how easily the pairs let themselves be lined up. We held that against what instruments have read. <strong>From close by, a charge gets stronger, by just as much as the pairs should make it. If all of the springiness of space comes from pairs, the strength isn’t ours to choose. The pairs that have been counted then give 67 of the 137 that a real charge needs. Fleming expects a second, heavier family. With that it would be 113.</strong>"],
 beat:["The loop in the beat","Where is Williamson’s loop in a real electron?","John Williamson and Martin van der Mark drew an electron as light that goes twice round a small loop. We looked for something that would hold such a loop, and found nothing that surely does. But perhaps nothing has to. <strong>Take Paul Dirac’s wave, with all of Fleming’s pairs in step, and look closely. The middle of a wide cloud goes round a circle at light speed, of just the size of Williamson’s, and it takes two rounds to fit. In a full aether an electron can’t tremble like that. There its charge is a cloud that goes round any spot where you find some of it, much as Fleming describes it. And in a hard collision it looks like a point, as a real electron does.</strong>"],
  loop:["A wave on a loop","What could hold Williamson’s loop?","John Williamson and Martin van der Mark drew an electron as light that goes twice round a small loop. They took it as given that it stays there, but <a href=\"#ball/williamson\">among Fleming’s pairs it leaks away</a>. We looked for something in the pairs that would keep a wave in. <strong>We found a line round which the pairs go once from early to late. A wave on it has no weight, runs along it at light speed, and doesn’t leave. On a closed loop it fits only after two rounds, and it has a spin of ½. If such a loop weighs as much as an electron, it is about as strong a magnet, too. But we held the pairs still for that. What would hold the loop itself, we don’t know yet.</strong>"],
  whole:["Whole charges","Why is every charge the same?","An electron always has the same charge, and never a part of it. Nobody knows why. Ray Fleming thinks that the aether is the reason, and he points to Paul Dirac’s sea: empty space, he said, is full. We put that sea in. <strong>And now, where the pairs turn right round once, exactly one charge gathers, unless they turn too sharply for a wave to follow. Uneven pushes don’t tear any of it off, and two of them push each other away. That is on a row of pairs. In full space it is one charge too, but there it looks more like a proton than an electron.</strong>"],
  polarise:["What makes a charge?","What polarises the aether?","Ray Fleming says that charge is the ability to polarise the aether, which means to make the pairs round it line up. What does that, he leaves open. Until now we put it in by hand, and our electron’s charge slipped to one end. Here one thing does it all: a wave that turns. <strong>It winds the wheels between the pairs, and they line the pairs up, all the way out. So the charge is the wave itself. It sits in the middle, and from outside it looks like a point. It has an electron’s spin, and as a magnet it is only about 15% too strong. But an uneven push can tear some of it off, and nothing here says why every electron has the same charge.</strong>"],
  alike:["All alike","Why are all electrons alike?","Every electron has just the same charge and the same spin. Ours could have had any amount of the wave, and we simply gave it as much as an electron has. Ray Fleming says that the reason must lie in the aether, which is the same everywhere. So here it gives to the wave where there is a fair amount of it, and takes from it where there is too little or too much. <strong>Then it no longer matters how much we begin with: they all end alike, or there is nothing left. How much they end with, we set with our rule. But such an aether also slows down whatever moves through it, and the real one can’t do that. And one that has toppled still doesn’t get up again.</strong>"],
  along:["Push it along","Does our electron do what a real one does when you push it?","A charge with a wave in it has an electron’s spin. Now we push it with an electric field, as you would push an electron, and let it go. <strong>It goes on by itself, though no pair goes along with it: each place hands it on to the next. Its clock, which is the wave, runs slower the faster it goes, just as Einstein says. And there are stripes in the wave, as de Broglie said there are in every moving electron’s, but ours are a little too wide.</strong> We also found something wrong with it, further down."],
  keep:["A ring that turns","Can a ring of pairs go on turning, as light does in Williamson’s electron?","An electron spins for ever. In Williamson and van der Mark’s drawing that is because light goes round in it. Our ring of pairs lost its spin, as it gave off waves. <strong>Here all pairs would rather point up, so that each has a swing of its own. Then a ring that turns more slowly than that keeps its spin, for the same reason that light stays trapped among the pairs. If it is set turning faster, it gives off waves until it is slow enough.</strong> But it can only keep a small part of an electron’s spin, and it has no charge."],
  drag:["Aether drag","Would the aether slow us down?","Random waves run through the aether all the time. Why don’t they slow everything that rushes through it? Here two swarms of atoms go through such random light. <strong>In our model, warm light slows them. In light with Planck’s zero-point energies, where a wave half as long has twice the energy, they keep nearly all their speed.</strong> If that light goes on to every pitch, it is as strong from every side at any speed. But the atoms still get knocked about."],
  free:["No charge · no pivot · no field but the pairs","Light that holds itself together","Take the charge away and weak light spreads out. But strong light lines up the pairs it passes through, and pairs can only line up so far. That stiffens them just enough for the light to hold itself together. <strong>It pulses, but it doesn’t drift apart.</strong>"],
  charge:["No pivot · a charge in Fleming’s dipoles","Light held round a charge","Put a charge in the middle and every nearby pair points at it, as in Fleming’s electron. The charge pulls those pairs open and softens them, which leaves a clear pocket around it. Weak light of the right frequency stays in that pocket for hundreds of turns. <strong>Nothing travels round but the pattern.</strong>"],
  rings:["Williamson’s pivot in Fleming’s dipoles","Rings of light with an extra twist","Give the trapped light one extra turn round the axis and it opens into a ring. It solves the equations exactly, and it is nearer to Williamson’s torus than the round patch. <strong>But it doesn’t last.</strong> Every ring we pushed split into round patches or ripples."]};
 const PATTERNS={"11":{l:1,m:1,run:"charge/hold/80",note:"The pairs round the equator tip up and down one after another. One crest goes round for each turn of the field. Near the poles the pairs swing in small circles."},
  "22":{l:2,m:2,run:"charge/hold/two",note:"Two crests follow each other round, so each takes two field turns to come back to where it started. The light sits a little further out."},
  "10":{l:1,m:0,run:"charge/hold/plain",note:"Without the twist, every pair rocks sideways along the equator at the same moment. Nothing goes round, and the light has no spin."}};
 const ROWS=[["hold/60","One crest"],["hold/80","One crest"],["hold/120","One crest"],["hold/two","Two crests"],["hold/twofine","Two crests"],["hold/plain","No twist"],["hold/share0.2","Bare space carries 20%"],["push/none","One crest, followed for longer"],["push/quiet","Half as strong, pushed at random"],["push/80","Pushed at random, 30% as hard as the wave"],["push/112","The same push"],["push/seed2","A different push"],["loud/0.3","Wave 3× stronger"],["loud/0.3fine","Wave 3× stronger"],["loud/0.5","Wave 5× stronger"],["loud/0.5fine","Wave 5× stronger"],["loud/1.0","Wave 10× stronger"],["torque/0.01","Neighbours resist, 0.01 c"],["torque/0.03","Neighbours resist, 0.03 c"],["torque/0.1","Neighbours resist, 0.1 c"],["torque/0.1fine","Neighbours resist, 0.1 c"],["strong/0.1","Wave 5× stronger, neighbours resist, 0.1 c"],["strong/0.3","Wave 5× stronger, neighbours resist, 0.3 c"],["hold/bare","No charge"],["hold/linear","Charge, dipoles never soften"]];
 const PAIR_ROWS=[["hold/48","Weak light round a charge"],["hold/64","The same"],["hold/96","The same"],["push/none","The same, followed for longer"],["push/64","Pushed at random"],["push/96","The same push"],["push/seed2","A different push"],["loud/0.1","5× stronger"],["loud/0.1fine","5× stronger"],["push/loud","5× stronger, pushed"],["push/loudfine","5× stronger, pushed"],["loud/0.2","10× stronger"],["loud/0.3","15× stronger"],["loud/0.3fine","15× stronger"],["loud/0.1barrier","5× stronger, stiffest law"],["loud/0.3barrier","15× stronger, stiffest law"],["hold/rotor","Another alignment law, stiffer"],["hold/barrier","Another alignment law, stiffest"],["hold/barrierfine","Another alignment law, stiffest"],["hold/short","Torque reaches half as far"],["hold/two","Two crests"],["hold/bare","No charge"],["hold/plain","No limit on alignment"],["hold/soft","Pairs that soften instead"],["hold/notorque","No neighbour torque"]];
 const RENEW_ROWS=[["exact","Continues the rotation exactly"],["keep/0.99999","Loses 0.001% of it"],["keep/0.9999","Loses 0.01% of it"],["keep/0.9999fine","The same, on a finer grid"],["keep/0.999","Loses 0.1% of it"],["jitter/0.1","Continues it with random errors of 10%"],["near/0.003","Copies neighbours within 0.003 λ₀"],["near/0.01","Copies neighbours within 0.01 λ₀"],["near/slow","Copies neighbours within 0.03 λ₀"],["still/1000","Starts still"],["still/100","Starts still"],["still/10","Starts still"],["still/1","Starts still"]];
 let pattern="11",spinPhase=0,ringPick="free/clean";
 const left=r=>r.rows.at(-1)[SC.energy]/r.rows[0][SC.energy],wave=(r,p)=>p[SC.wave]/r.rows[0][SC.wave];
 const globe=[];
 for(const [lat,n] of [[0,24],[32,18],[-32,18],[62,9],[-62,9]])for(let i=0;i<n;i++){
  const a=2*Math.PI*i/n,b=lat*Math.PI/180;globe.push([Math.cos(b)*Math.cos(a),Math.cos(b)*Math.sin(a),Math.sin(b)])
 }
 function lean(n,l,m,t){
  // Re[r x grad Y exp(-it)], the light's direction at unit position n.
  const [x,y,z]=n,c=Math.cos(t),s=Math.sin(t);let gr,gi;
  if(m===0){gr=[0,0,1];gi=[0,0,0]}else if(l===1){gr=[1,0,0];gi=[0,1,0]}else{gr=[x,-y,0];gi=[y,x,0]}
  const g=gr.map((v,k)=>v*c+gi[k]*s);
  return [y*g[2]-z*g[1],z*g[0]-x*g[2],x*g[1]-y*g[0]]
 }
 function globeView(canvas,q){
  const [g,W,H]=fit(canvas),R=Math.min(W*.36,H*.37),tilt=.42;
  const view=v=>[W/2+R*v[0],H/2-R*(v[2]*Math.cos(tilt)+v[1]*Math.sin(tilt)),v[1]*Math.cos(tilt)-v[2]*Math.sin(tilt)];
  g.fillStyle="#081928";g.fillRect(0,0,W,H);
  const core=()=>{const G=g.createRadialGradient(W/2,H/2,2,W/2,H/2,R*.5);G.addColorStop(0,"#8fb8ff70");G.addColorStop(1,"#8fb8ff00");g.fillStyle=G;g.beginPath();g.arc(W/2,H/2,R*.5,0,7);g.fill();
   g.fillStyle="#3d7dd8";g.beginPath();g.arc(W/2,H/2,11,0,7);g.fill();g.strokeStyle="#fff";g.lineWidth=2.4;g.beginPath();g.moveTo(W/2-5,H/2);g.lineTo(W/2+5,H/2);g.stroke()};
  const items=globe.map(n=>{
   const e=lean(n,q.l,q.m,spinPhase),d=n.map((v,k)=>-v+.62*e[k]),s=.15/Math.hypot(...d);   // positive end inward
   const up=q.m?e[2]:0;
   return {n,up,a:view(n.map((v,k)=>v+s*d[k])),b:view(n.map((v,k)=>v-s*d[k])),depth:view(n)[2]}
  }).sort((a,b)=>b.depth-a.depth);
  let cored=false;
  for(const p of items){
   if(!cored&&p.depth<0){core();cored=true}
   const near=.5-.5*p.depth,glow=p.n[2]===0?Math.max(0,p.up):0;
   g.globalAlpha=(p.n[2]===0?.5:.2)+.5*near;
   if(glow>.02){const c=view(p.n),G=g.createRadialGradient(c[0],c[1],1,c[0],c[1],24);G.addColorStop(0,`rgba(255,224,138,${.75*glow**2})`);G.addColorStop(1,"rgba(255,224,138,0)");g.fillStyle=G;g.beginPath();g.arc(c[0],c[1],24,0,7);g.fill()}
   g.strokeStyle="#cfe0ea";g.lineWidth=2;g.beginPath();g.moveTo(p.a[0],p.a[1]);g.lineTo(p.b[0],p.b[1]);g.stroke();
   for(const [e,c] of [[p.a,"#ff8f7d"],[p.b,"#7fc4ff"]]){g.fillStyle=c;g.beginPath();g.arc(e[0],e[1],2.6+2*near,0,7);g.fill()}
  }
  if(!cored)core();
  g.globalAlpha=1
 }
 function charge(){
  const q=PATTERNS[pattern],shell=rings.shells[q.l-1];globeView($("Globe"),q);
  const turns=spinPhase/(2*Math.PI);$("GlobeTurn").textContent=num(turns,1)+" field turns"+(q.m?" · crest round "+num(turns/q.m,1)+" times":"");
  $("PatternNote").textContent=q.note;$("ShellFreq").textContent=num(shell.f,2);
  $("ShellCrest").textContent=q.m?num(2*Math.PI*shell.f*shell.peak/q.m,1)+" c":"none";
  $("ShellSpeed").textContent=q.m?num(shell.speed,2)+" c":"none round";$("ShellTurns").textContent=q.m?num(1/shell.turns,0)+" field turns":"never";
  $("ShellSpin").textContent=String(q.m);$("ShellKept").textContent=pct(left(rings.runs[q.run]),2);
  // Decay
  const [d,w1,h1]=fit($("ShellDecay")),a=axes(d,w1,h1,{x0:0,x1:400,y0:0,y1:1.05,yt:[0,.25,.5,.75,1],yf:v=>pct(v,0),xt:[0,100,200,300,400],xl:"Time · T₀"});
  for(const [k,c,dash] of [["push/none","--sea",[]],["push/112","--blue",[]],["hold/bare","--amber",[]],["hold/linear","--lilac",[5,4]]]){const r=rings.runs["charge/"+k];line(d,r.rows.map(p=>[a.x(p[0]),a.y(p[SC.wave]/r.rows[0][SC.wave])]),css(c),2.4,dash)}
  // Pocket
  const [e,w2,h2]=fit($("ShellWell")),b=axes(e,w2,h2,{x0:0,x1:.6,y0:0,y1:1.05,yt:[0,.5,1],yf:v=>pct(v,0),xt:[0,.1,.2,.3,.4,.5,.6],xl:"Distance from the charge · λ₀"});
  const x2=(shell.f/cpt)**2,clear=shell.r.filter((r,i)=>x2>1-M.zeta+M.zeta/(1+shell.p0[i]**2)+(1-M.share)/M.share);
  if(clear.length){e.fillStyle=css("--blband");e.fillRect(b.x(clear[0]),b.T,b.x(clear.at(-1))-b.x(clear[0]),b.bottom-b.T);e.fillStyle=css("--sub");e.textAlign="center";e.font="600 11px system-ui,sans-serif";e.fillText("clear pocket",(b.x(clear[0])+b.x(clear.at(-1)))/2,b.bottom-8)}
  line(e,shell.r.map((r,i)=>[b.x(r),b.y(shell.p0[i]/shell.open0)]),css("--blue"),2);line(e,shell.r.map((r,i)=>[b.x(r),b.y(shell.f_r[i]**2)]),css("--sea"),2.6);
  // Bare share
  const L=rings.limit,[s,w3,h3]=fit($("Share")),z=axes(s,w3,h3,{x0:0,x1:.55,y0:0,y1:.8,yt:[0,.2,.4,.6,.8],yf:v=>v.toFixed(1),xt:[0,.1,.2,.3,.4,.5],xf:v=>pct(v,0),xl:"Share of the field carried by bare space"});
  line(s,L.map(q=>[z.x(q.share),z.y(q.radius)]),css("--sea"),2.4);s.fillStyle=css("--sea");for(const q of L){s.beginPath();s.arc(z.x(q.share),z.y(q.radius),4,0,7);s.fill()}
  s.fillStyle=css("--ink");s.textAlign="left";s.font="11px system-ui,sans-serif";s.fillText("Fleming: 0%",z.x(0)+6,z.bottom-8);s.fillText("this lab",z.x(.5)-18,z.y(L[0].radius)-10);
  s.fillStyle=css("--sub");s.fillText("How far out the charge must open the pairs · λ₀",z.L+90,z.T+10)
 }
 const PC=Object.fromEntries(pairs.columns.map((c,i)=>[c,i])),kept=k=>{const r=pairs.runs[k];return r.rows.at(-1)[PC.energy]/r.rows[0][PC.energy]};
 function pairsOnly(){
  const s=pairs.shells[0],turns=spinPhase/(2*Math.PI);globeView($("PairGlobe"),PATTERNS["11"]);
  $("PairTurn").textContent=num(turns,1)+" field turns · crest round "+num(turns,1)+" times";
  $("PairTop").textContent=num(pairs.top,2);$("PairFreq").textContent=num(s.f,2);$("PairHalf").textContent=num(s.half,3)+" λ₀";
  $("PairLast").textContent=`Pushed at random, ${pct(pairs.runs["push/96"].rows.at(-1)[PC.wave]/pairs.runs["push/96"].rows[0][PC.wave],0)} of the trapped wave is left after 400 T₀, about ${num(400*s.f,0)} turns. A fifth of the energy goes at once, as the push itself escapes.`;$("PairNote").textContent="“Broke” means some pairs were pushed past full alignment, where the model stops making sense. Light of 5× or more is less settled: pushed, its pattern was still fading at the end on the finer grid. The stiffest law’s weak pattern drifts only on the coarser grid.";$("PairKept").textContent=pct(kept("hold/96"),2);$("PairBare").textContent=pct(kept("hold/bare"),1);
  const need=pairs.electron.map(e=>e.needed);$("PairCount").textContent=need.length;$("PairNeed").textContent=num(Math.min(...need),1)+" to "+num(Math.max(...need),0);
  $("PairMost").textContent=num(Math.max(...Object.entries(pairs.runs).filter(([k,r])=>/^(hold|loud)\//.test(k)&&!r.failed&&kept(k)>.9).map(([,r])=>r.config.amplitude)),1);
  const [d,w1,h1]=fit($("PairDecay")),a=axes(d,w1,h1,{x0:0,x1:400,y0:0,y1:1.1,yt:[0,.25,.5,.75,1],yf:v=>pct(v,0),xt:[0,100,200,300,400],xl:"Time · T₀"});
  for(const [k,c,dash] of [["push/none","--sea",[]],["push/96","--blue",[]],["hold/bare","--amber",[]],["hold/plain","--lilac",[5,4]]]){const r=pairs.runs[k];line(d,r.rows.map(p=>[a.x(p[0]),a.y(p[PC.wave]/r.rows[0][PC.wave])]),css(c),2.2,dash)}
  const [e,w2,h2]=fit($("PairBand")),b=axes(e,w2,h2,{x0:0,x1:60,y0:0,y1:5.2,yt:[0,1,2,3,4,5],yf:v=>v,xt:[0,3,6,9].map(v=>v*2*Math.PI),xf:v=>num(v/(2*Math.PI),0),xl:"Waves per λ₀"});
  line(e,pairs.band.map(p=>[b.x(p.k),b.y(p.bare)]),css("--line"),2,[5,4]);line(e,pairs.band.map(p=>[b.x(p.k),b.y(p.f)]),css("--blue"),2.4);
  line(e,[[b.L,b.y(s.f)],[b.right,b.y(s.f)]],css("--sea"),2.4);e.fillStyle=css("--sea");e.textAlign="right";e.font="600 11px system-ui,sans-serif";e.fillText("trapped round the charge",b.right-4,b.y(s.f)-6);
  mixView()
 }
 // Pairs of mixed rates: the same sum as follow() in mixed_pairs.py. The light keeps its shape, so only the kinds matter.
 let mixDone="",mixCurve=[];
 function mixFollow(spread,y,life,keep){
  const n=!spread?1:life?400:Math.max(400,Math.ceil(1600*spread)),h=life?.005:.01,e=h/2,m=!life?0:keep==="spin"?2:1,b=1/(M.w0*M.w0*y);
  const p=new Float64Array(n).fill(1),[s,turn,push,U,often,pool,D,flow]=Array.from({length:8},()=>new Float64Array(n));
  let mean=0,all=0;
  for(let j=0;j<n;j++){
   const rate=mixed.rate*(1+spread*((j+.5)/n*2-1)),u=2*Math.PI*rate;U[j]=u*u;turn[j]=u**m;push[j]=u**(2-m);mean+=U[j]/n;
   if(life){often[j]=rate/life;all+=often[j];D[j]=1/(1+e*often[j]);flow[j]=turn[j]*often[j]*D[j]/n}
  }
  const jolt=b/(1+b*mean),out=[];let a11=0,a12=0,a21=0,a22=1;
  if(life)for(let j=0;j<n;j++){pool[j]=often[j]/all;a11+=pool[j]*D[j];a12+=e*pool[j]*D[j]*push[j]*jolt;a21-=flow[j];a22-=e*flow[j]*push[j]*jolt}
  const det=a11*a22-a12*a21,kick=()=>{let a=0;for(let j=0;j<n;j++)a+=U[j]*p[j];a*=jolt/n;for(let j=0;j<n;j++)s[j]-=e*push[j]*(p[j]-a)};
  for(let t=0;t<100;t++){
   let peak=0;
   for(let i=Math.round(1/h);i--;){
    kick();for(let j=0;j<n;j++)p[j]+=h*turn[j]*s[j];kick();
    if(life){
     let ps=0,x=0,z=0;for(let j=0;j<n;j++){ps+=pool[j]*D[j]*p[j];x+=pool[j]*D[j]*s[j];z-=flow[j]*s[j]}
     const mid=(a22*x-a12*z)/det,J=(a11*z-a21*x)/det;ps/=a11;
     for(let j=0;j<n;j++){s[j]=2*D[j]*(s[j]+e*(often[j]*mid-jolt*push[j]*J))-s[j];p[j]=2*D[j]*(p[j]+e*often[j]*ps)-p[j]}
    }
    let q=0;for(let j=0;j<n;j++)q+=p[j];peak=Math.max(peak,Math.abs(q/n))
   }
   out.push(peak)
  }
  return out
 }
 function mixView(){
  const d=+$("MixSpread").value/100,life=+$("MixLife").value,law=$("MixLaw").value,keep=$("MixKeep").value,[f,y]=mixed.laws[law],key=[d,life,law,life&&keep].join();
  if(key!==mixDone){mixCurve=mixFollow(d,y,life,keep);mixDone=key}
  $("MixSpreadOut").textContent="±"+pct(d,0);$("MixKeep").disabled=!life;
  const left=Math.max(...mixCurve.slice(-10));$("MixLeft").textContent=left<.01?"under 1%":pct(left,0);
  const [g,W,H]=fit($("MixChart")),a=axes(g,W,H,{x0:0,x1:100,y0:0,y1:1.05,yt:[0,.25,.5,.75,1],yf:v=>pct(v,0),xt:[0,25,50,75,100],xl:"Time · T₀"});
  line(g,[[a.x(0),a.y(1)],[a.x(100),a.y(1)]],css("--line"),2,[5,4]);line(g,[[a.x(0),a.y(1)],...mixCurve.map((v,i)=>[a.x(i+.5),a.y(v)])],css("--sea"),2.6);
  const [e,w,h]=fit($("MixRates")),b=axes(e,w,h,{x0:0,x1:10,y0:0,y1:1,yt:[],yf:v=>v,xt:[0,2,4,6,8,10],xl:"Turns per T₀"}),lo=mixed.rate*(1-d),hi=mixed.rate*(1+d);
  e.fillStyle=css("--blband");e.fillRect(b.x(lo)-1,b.T+20,Math.max(2,b.x(hi)-b.x(lo)),b.bottom-b.T-20);line(e,[[b.x(f),b.T+14],[b.x(f),b.bottom]],css("--sea"),2.6);
  e.font="600 11px system-ui,sans-serif";e.textAlign="center";e.fillStyle=css("--sea");e.fillText("light",b.x(f),b.T+9);e.fillStyle=css("--ink");e.fillText("pairs",b.x(mixed.rate),b.T+40);
  $("MixNote").textContent=!d?"All pairs alike, as in the rest of this view.":life?"Each new pair is of a kind drawn afresh, so pairs that were in step fall out of it.":lo<=f?"Some pairs are as slow as the light. They soak it up.":"Every pair is faster than the light, so most of it stays."
 }
 let mixWait=0;
 for(const k of ["MixSpread","MixLife","MixKeep","MixLaw"])$(k).oninput=()=>{$("MixSpreadOut").textContent="±"+$("MixSpread").value+"%";clearTimeout(mixWait);mixWait=setTimeout(()=>{if(!root.hidden)mixView()},60)};
 // Pairs round a bare charge: the same forces as ring() in one_way.py, on a ring small enough to draw.
 const RING=60,ringPairs={a:new Float64Array(RING),v:new Float64Array(RING),net:[],steps:0},spot=()=>2*Math.PI*Math.random();
 function ringReset(v=0){for(let i=0;i<RING;i++){ringPairs.a[i]=spot();ringPairs.v[i]=v}ringPairs.net=[];ringPairs.steps=0;ringNote()}
 // Net turning is noted every tenth of a unit, so the average doesn't depend on how often the page is drawn.
 function ringNote(){
  const {v,net,steps}=ringPairs;let sum=0,all=0;for(const w of v){sum+=w;all+=Math.abs(w)}
  net.push([steps/50,all>1e-9?sum/all:0]);if(net.length>801)net.shift()
 }
 // Turning force between two pairs half a spacing long, one spacing apart, over the largest a pair can feel from both sides.
 function shove(a,b,side){
  let q=0;for(const s of [1,-1])for(const r of [1,-1]){
   const x=side+.25*(r*Math.sin(b)-s*Math.sin(a)),y=.25*(r*Math.cos(b)-s*Math.cos(a));
   q-=r*.25*(x*Math.cos(a)-y*Math.sin(a))/(x*x+y*y+.0025)**1.5}
  return q
 }
 const shoveMost=(()=>{let m=0;for(let i=0;i<48;i++)for(let j=0;j<48;j++){const a=i*Math.PI/24,b=j*Math.PI/24;m=Math.max(m,Math.abs(shove(a,b,1)+shove(a,b,-1)))}return m})();
 function ringStep(time){
  const {a,v}=ringPairs,h=.02,life=2,drag=+$("TurnDrag").value,push=+$("TurnPush").value,birth=$("TurnBirth").value,f=new Float64Array(RING);
  for(let k=Math.round(time/h);k--;){
   for(let i=0;i<RING;i++){
    const l=(i+RING-1)%RING,r=(i+1)%RING;f[i]=-Math.sin(a[i])-drag*(v[i]-(v[l]+v[r])/2);
    if(push)f[i]+=push*(shove(a[i],a[r],-1)+shove(a[i],a[l],1))/shoveMost
   }
   for(let i=0;i<RING;i++){v[i]+=h*f[i];a[i]+=h*v[i];if(birth!=="same"&&Math.random()<h/life){a[i]=spot();if(birth==="rest")v[i]=0}}
   if(!(++ringPairs.steps%5))ringNote()
  }
 }
 function turnView(){
  const {a,v,net,steps}=ringPairs,clock=steps/50,[g,W,H]=fit($("TurnRing")),cx=W/2,cy=H/2,R=Math.min(W,H)*.38,L=2*Math.PI*R/RING*.8;
  g.lineCap="round";
  for(let i=0;i<RING;i++){
   const t=2*Math.PI*i/RING,x=cx+R*Math.sin(t),y=cy-R*Math.cos(t),d=t+Math.PI+a[i],ux=Math.sin(d)*L*.75,uy=-Math.cos(d)*L*.75,s=Math.min(1,.35+Math.abs(v[i]));
   g.globalAlpha=s;g.strokeStyle=g.fillStyle=v[i]>0?"#7fc4ff":v[i]<0?"#ffb36f":"#9fb2bf";g.lineWidth=2.4;
   g.beginPath();g.moveTo(x-ux,y-uy);g.lineTo(x+ux,y+uy);g.stroke();g.beginPath();g.arc(x+ux,y+uy,3.4,0,7);g.fill()
  }
  g.globalAlpha=1;g.fillStyle="#e6f4fb";g.beginPath();g.arc(cx,cy,13,0,7);g.fill();g.fillStyle="#081928";g.font="700 20px system-ui,sans-serif";g.textAlign="center";g.textBaseline="middle";g.fillText("−",cx,cy);g.textBaseline="alphabetic";
  const right=v.filter(w=>w>0).length,wrong=v.filter(w=>w<0).length;$("TurnCount").textContent=right+" · "+wrong;
  for(const k of ["Drag","Push"])$("Turn"+k+"Out").textContent=num(+$("Turn"+k).value,1);
  const [c,w1,h1]=fit($("TurnChart")),from=Math.max(0,clock-60),z=axes(c,w1,h1,{x0:from,x1:from+60,y0:-1,y1:1,yt:[-1,-.5,0,.5,1],yf:q=>num(100*q,0)+"%",xt:[0,20,40,60].map(q=>from+q),xf:q=>num(q,0),xl:"Time"});
  const shown=net.filter(p=>p[0]>=from),mean=[];let first=0,sum=0;
  net.forEach((p,i)=>{sum+=p[1];while(net[first][0]<p[0]-20)sum-=net[first++][1];if(p[0]>=from)mean.push([p[0],sum/(i-first+1)])});
  if(shown.length>1){line(c,shown.map(p=>[z.x(p[0]),z.y(p[1])]),css("--line"),1.6);line(c,mean.map(p=>[z.x(p[0]),z.y(p[1])]),css("--sea"),2.6)}
  const [e,w2,h2]=fit($("TurnFade")),b=axes(e,w2,h2,{x0:0,x1:100,y0:-.8,y1:1,yt:[-.5,0,.5,1],yf:q=>pct(q,0),xt:[0,25,50,75,100],xl:"Time"});
  for(const [k,q] of [["same","--sea"],["turning","--blue"],["rest","--amber"]])line(e,oneWay.fading[k].map((p,i)=>[b.x(i),b.y(p)]),css(q),2.2)
 }
 function turnSetup(){
  const most=Math.max(...oneWay.dragged.flatMap(q=>q[1]));$("TurnBest").textContent=pct(most,1);
  for(const life of oneWay.lives)for(const head of ["TurnHead","TurnJoinHead"]){const th=document.createElement("th");th.textContent=(life===oneWay.lives[0]?"Pairs last ":"")+life;$(head).append(th)}
  for(const [drag,shares] of oneWay.dragged)fill("TurnRows",[String(drag),...shares.map(q=>pct(q,1))]);
  for(const [drag,shares] of oneWay.joined)fill("TurnJoin",[String(drag),...shares.map(q=>pct(q,q>.999?2+(q>.9999):1))]);
  for(const [drag,push,row] of oneWay.sizes)fill("TurnSizes",[String(drag),String(push),...row.map(q=>num(q,3))]);
  $("TurnStart").onclick=()=>{ringReset(1);if(!playing)toggle();else render()};
  for(const k of ["TurnDrag","TurnPush","TurnBirth"])$(k).oninput=()=>{if(!playing)render()};
  ringReset();ringStep(6)
 }
 const flatWorld=/*FLAT*/,flatSource=/*FLAT_SOURCE*/;
/*MOVE_SCRIPT*//*STORY_SCRIPT*/
/*LIVE_SCRIPT*//*WILLIAMSON_SCRIPT*//*SLOW_SCRIPT*//*MAKE_SCRIPT*//*PUSH_SCRIPT*//*ATOM_SCRIPT*//*TWO_SCRIPT*//*GLASS_SCRIPT*//*FALL_SCRIPT*//*SHADE_SCRIPT*//*KINDS_SCRIPT*//*PASS_SCRIPT*//*DROP_SCRIPT*//*WIND_SCRIPT*//*DRAG_SCRIPT*//*SPIN_SCRIPT*//*CASIMIR_SCRIPT*//*SLITS_SCRIPT*//*TWINS_SCRIPT*//*CURRENT_SCRIPT*//*BELT_SCRIPT*//*TWIST_SCRIPT*//*HEDGEHOG_SCRIPT*//*KNOTS_SCRIPT*//*KEEP_SCRIPT*//*NUCLEI_SCRIPT*//*BOTH_SCRIPT*//*ALONG_SCRIPT*//*MEET_SCRIPT*//*APART_SCRIPT*//*TOPPLE_SCRIPT*//*ALIKE_SCRIPT*//*POLARISE_SCRIPT*//*WHOLE_SCRIPT*//*LOOP_SCRIPT*//*BEAT_SCRIPT*/
/*STRENGTH_SCRIPT*/
/*LEAN_SCRIPT*/
/*WEIGHT_SCRIPT*/
/*SAME_SCRIPT*/
/*FLASH_SCRIPT*/
/*WALL_SCRIPT*/
/*SWAP_SCRIPT*/
/*CHIME_SCRIPT*/ const FC=Object.fromEntries(free.columns.map((c,i)=>[c,i]));
 const FREE_ROWS=[["coarse/hold","Resting patch"],["coarse/push","Pushed at random"],["coarse/bright","10% stronger"],["coarse/bright1.3","30% stronger"],["coarse/faint","10% weaker"],["coarse/faint0.7","30% weaker"],["coarse/nolimit","No limit on alignment"],["coarse/share","Default alignment law"],["room/hold","Resting patch"],["room/push","Pushed at random"],["room/nolimit","No limit on alignment"]];
 // Charges inside one quantum of light: recorded sizes, drawn as a sketch.
 const CHARGES=[0,1,30,60,100,300];
 function quanta(){
  const beta=+$("OneBeta").value,z=CHARGES[$("OneCharge").value],set=CHARGES.map(q=>[q,one.runs[(beta?"both/":"alone/")+q]]).filter(q=>q[1]),r=one.runs[(beta?"both/":"alone/")+z];
  const t=Math.min(200,free.runs["coarse/hold"].rows[$("FreeSeek").value][0]);$("OneClock").textContent=num(t,0)+" T₀";$("OneChargeOut").textContent=z;
  if(!r){$("OneNote").textContent="We didn’t run 60 charges for this case. Try 30 or 100.";fit($("OneChart"));return fit($("OneStage"))}
  const at=(rows,t)=>{let i=0;while(i<rows.length-2&&rows[i+1][0]<=t)i++;const u=Math.max(0,Math.min(1,(t-rows[i][0])/(rows[i+1][0]-rows[i][0])));return rows[i][2]+u*(rows[i+1][2]-rows[i][2])};
  const [g,W,H]=fit($("OneStage")),half=at(r.rows,t),S=H*.62,X=W/2,Y=H/2;g.fillStyle="#081928";g.fillRect(0,0,W,H);
  // Pairs: how far each turns towards the charge falls off with distance as the charge's own pull does.
  for(let i=-Math.ceil(W/44);i<=W/44;i++)for(let j=-6;j<=6;j++){
   const x=i*22+(j&1?11:0),y=j*22,d=Math.max(8,Math.hypot(x,y)),pull=Math.min(1,r.align*(.17*S/d)**2+(d<.17*S?r.align:0)),rest=(Math.sin(i*12.9+j*78.2)*43758.5%1)*Math.PI*2,to=Math.atan2(-y,-x);
   let turn=to-rest;turn=Math.atan2(Math.sin(turn),Math.cos(turn));const a=rest+turn*Math.min(1,pull*1.15),c=Math.cos(a)*7,s=Math.sin(a)*7;g.lineWidth=2;g.globalAlpha=.3+.6*pull;
   g.strokeStyle="#ff8f7d";g.beginPath();g.moveTo(X+x,Y+y);g.lineTo(X+x+c,Y+y+s);g.stroke();g.strokeStyle="#7fc4ff";g.beginPath();g.moveTo(X+x,Y+y);g.lineTo(X+x-c,Y+y-s);g.stroke()}
  g.globalAlpha=1;g.globalCompositeOperation="lighter";const R=half*S,dense=Math.min(1,(r.rows[0][2]/half)**1.5),G=g.createRadialGradient(X,Y,0,X,Y,1.8*R);
  G.addColorStop(0,`rgba(255,214,110,${.75*dense})`);G.addColorStop(.55,`rgba(255,190,90,${.3*dense})`);G.addColorStop(1,"rgba(255,190,90,0)");g.fillStyle=G;g.beginPath();g.arc(X,Y,1.8*R,0,7);g.fill();g.globalCompositeOperation="source-over";
  g.strokeStyle="#ffffff90";g.lineWidth=1.3;g.setLineDash([5,5]);g.beginPath();g.arc(X,Y,r.rows[0][2]*S,0,7);g.stroke();g.setLineDash([]);
  g.fillStyle="#6fb0ff";for(let i=0;i<z;i++){const d=.12*S*Math.sqrt((i+.5)/Math.max(z,30)),a=i*2.39996;g.beginPath();g.arc(X+d*Math.cos(a),Y+d*Math.sin(a),z===1?4:2.2,0,7);g.fill()}
  const [e,w,h]=fit($("OneChart")),b=axes(e,w,h,{x0:0,x1:228,y0:0,y1:.7,yt:[0,.2,.4,.6],yf:v=>num(v,1)+" λ₀",xt:[0,50,100,150,200],xl:"Time · T₀"}),ends=[];
  for(const [q,run] of [...set].sort((p,o)=>(p[0]===z)-(o[0]===z))){line(e,run.rows.map(p=>[b.x(p[0]),b.y(p[2])]),css(q===z?"--sea":"--sub"),q===z?3:1.2);ends.push([b.y(run.rows.at(-1)[2]),q])}
  ends.sort((p,q)=>p[0]-q[0]);for(let k=1;k<ends.length;k++)ends[k][0]=Math.max(ends[k][0],ends[k-1][0]+12);
  e.textAlign="left";for(const [y,q] of ends){e.font=(q===z?"700":"400")+" 11px system-ui,sans-serif";e.fillStyle=css(q===z?"--sea":"--sub");e.fillText(q,b.x(200)+5,y+4)}
  line(e,[[b.x(t),b.T],[b.x(t),b.bottom]],css("--ink"),1);
  const widest=Math.max(...r.rows.map(p=>p[2])),lined=r.align<.01?pct(r.align,1):pct(r.align,0);
  $("OneNote").textContent=(z?`${z===1?"One electron’s charge lines":z+" charges line"} up at most ${lined} of the pairs. `:"No charge. ")+`Half of the light started within ${num(r.rows[0][2],2)} λ₀ and reached ${num(widest,2)} λ₀ at its widest. `+
   (!beta?"Here the light holds itself, so the charge isn’t needed.":z<60?"The light swells up.":z<300?"The light stays in.":"So much charge pushes the light out of shape.")
 }
 function quantaSetup(){for(const k of ["OneCharge","OneBeta"])$(k).oninput=quanta}
 function freeView(){
  quanta();const i=+$("FreeSeek").value,A=free.runs["coarse/hold"],B=free.runs["coarse/nolimit"];
  for(const [id,r,out] of [["FreeHold",A,"FreeA"],["FreeLoose",B,"FreeB"]]){picture($(id),r,Math.min(i,r.rows.length-1),"energy");$(out).textContent="Half of the light lies within "+num(r.rows[i][FC.half],2)+" λ₀."}
  $("FreeClock").textContent=num(A.rows[i][0],0)+" T₀";
  const [g,W,H]=fit($("FreeChart")),a=axes(g,W,H,{x0:0,x1:200,y0:0,y1:1.6,yt:[0,.4,.8,1.2,1.6],yf:v=>num(v,1),xt:[0,50,100,150,200],xl:"Time · T₀"});
  for(const [k,c] of [["coarse/nolimit","--amber"],["coarse/faint","--ink"],["coarse/bright","--lilac"],["coarse/push","--blue"],["coarse/hold","--sea"]])line(g,free.runs[k].rows.map(p=>[a.x(p[0]),a.y(p[FC.half])]),css(c),2.2);
  g.strokeStyle=css("--sub");g.beginPath();g.moveTo(a.x(A.rows[i][0]),a.T);g.lineTo(a.x(A.rows[i][0]),a.bottom);g.stroke();
  $("FreeTop").textContent=num(free.top,3);$("FreeFreq").textContent=num(A.f,3);$("FreePeak").textContent=num(A.rows[0][FC.peak],2)
 }
 function ringFilm(){
  const r=rings.runs[ringPick],i=+$("RingSeek").value,row=r.rows[i];r.film.plane="xy";
  picture($("RingFilm"),r,i,"energy");$("RingClock").textContent=num(row[0],0)+" T₀";$("RingKept").textContent=pct(row[RC.twist],0);
  $("RingNote").textContent={"free/clean":"The exact ring, launched with nothing added. It holds for more than 20 T₀. Then tiny grid errors grow and it splits into two round patches.",
   "free/1.6":"A stronger ring with a 10% random push on every dipole. It splits within 5 T₀. Most of the energy stays as separate lumps."}[ringPick];
  const [g,W,H]=fit($("RingChart")),a=axes(g,W,H,{x0:0,x1:60,y0:0,y1:1,yt:[0,.25,.5,.75,1],yf:v=>pct(v,0),xt:[0,10,20,30,40,50,60],xl:"Time · T₀"});
  for(const [k,c] of [["free/clean","--sea"],["free/1.6","--lilac"]])line(g,rings.runs[k].rows.map(p=>[a.x(p[0]),a.y(p[RC.twist])]),css(c),k===ringPick?3.2:1.5);
  line(g,[[a.x(row[0]),a.T],[a.x(row[0]),a.bottom]],css("--ink"),1)
 }
 const fill=(body,cells)=>{const tr=document.createElement("tr");for(const v of cells){const td=document.createElement("td");td.textContent=v;tr.append(td)}$(body).append(tr)};
 function ringSetup(){
  for(const [k,label] of [["free/clean","Exact ring"],["free/1.6","Pushed ring"]]){const b=document.createElement("button");b.textContent=label;b.dataset.k=k;
   b.onclick=()=>{pause();ringPick=k;press("RingPicks",q=>q===b);$("RingSeek").max=rings.runs[k].rows.length-1;frame=Math.min(frame,+$("RingSeek").max);ringFilm()};$("RingPicks").append(b)}
  press("RingPicks",b=>b.dataset.k===ringPick);$("RingSeek").max=rings.runs[ringPick].rows.length-1;
  $("RingSeek").oninput=()=>{frame=+$("RingSeek").value;ringFilm()};
  [...$("Pattern").children].forEach(b=>b.onclick=()=>{pattern=b.dataset.k;press("Pattern",q=>q===b);charge()});
  for(const [k,r] of Object.entries(rings.runs))if(k.startsWith("free/")){
   const c=r.config,s=rings.rings.find(q=>q.m===c.m&&Math.abs(q.x-c.x)<1e-6),b=F.balls.find(q=>Math.abs(q.x-c.x)<1e-6),gone=r.rows.find(p=>p[RC.twist]<.5);
   const at=r.rows.find(p=>p[0]>39.9);
   fill("RingRows",[num(s.f,2)+(c.noise?"":", unpushed"),String(c.m*c.handed).replace("-","−"),c.n+"³",num(s.U/b.U,1),gone?num(gone[0],0)+" T₀":"not halved",pct(at[RC.total]/r.rows[0][RC.total],0)])
  }
  for(const [k,label] of PAIR_ROWS){const r=pairs.runs[k],z=r.rows.at(-1);fill("PairRows",[label,r.config.n+"³",...(r.failed?[num(r.failed,0),"broke","broke"]:[num(z[0],0),pct(kept(k),2),pct(z[PC.wave]/r.rows[0][PC.wave],1)])])}
  $("FreeSeek").max=free.runs["coarse/hold"].rows.length-1;$("FreeSeek").oninput=()=>{frame=+$("FreeSeek").value;freeView()};
  for(const [k,label] of FREE_ROWS){const r=free.runs[k];if(!r)continue;const h=r.rows.map(p=>p[FC.half]),z=r.rows.at(-1),c=r.config;fill("FreeRows",[label,(c.n+2*c.room)+"³",c.run_law?"none":c.law==="share"?"default":"stiffest",num(h[0],2)+" → "+num(h.at(-1),2)+" λ₀",num(Math.min(...h),2)+"–"+num(Math.max(...h),2),num(Math.max(...r.rows.map(p=>p[FC.peak])),2),r.failed?"broke at "+num(r.failed,0)+" T₀":pct(z[FC.energy]/r.rows[0][FC.energy],0)])}
  for(const k of ["longer/hold","longer/push","longer/fine","longer/finepush","longer/share","longer/nolimit","beta/0.4","strong/0.4","beta/1","window/2","window/2.2","both/fine","both/finepush","share/3","share/fine","share/finepush","both/1.5"]){const r=torque.runs[k],c=r.config,h=r.rows.map(p=>p[2]);
   fill("TorqueRows",[c.law==="plain"?"no limit":num(c.beta,1),c.law==="plain"?"none":c.law==="share"?"default":"stiffest",num(c.scale,1)+"×"+(c.push?", pushed":""),((c.patch==="room/hold"?80:60)+2*c.room)+"³",num(h[0],2)+" → "+num(Math.max(...h),2)+" λ₀",pct(r.rows.at(-1)[1]/r.rows[0][1],0),r.failed?"broke by "+num(r.failed,0)+" T₀":"to "+num(r.rows.at(-1)[0],0)+" T₀"])}
  for(const k of ["alone/0","alone/1","alone/push","alone/30","alone/100","alone/300","both/0","both/1","both/30","both/60","both/100","both/300","both/push","both/step","both/finebare","both/fine","stronger/1","stronger/100","share/0","share/100"]){
   const r=one.runs[k],c=r.config,a=r.rows[0],z=r.rows.at(-1),share=100*r.align;
   fill("OneRows",[num(c.charge,0),num(share,share&&share<1?1:0)+"%",num(c.beta,0),c.law==="share"?"default":"stiffest",num(c.scale,1)+"×"+(c.push?", pushed":"")+(c.step<.01?", half step":""),((c.patch==="room/hold"?80:60)+2*c.room)+"³",num(a[2],2)+" → "+num(Math.max(...r.rows.map(p=>p[2])),2)+" λ₀",pct(z[1]/a[1],0),r.failed?"broke by "+num(r.failed,0)+" T₀":"to "+num(z[0],0)+" T₀"])}
  const MC=Object.fromEntries(moving.columns.map((c,i)=>[c,i]));
  for(const [k,r] of Object.entries(moving.runs))if(!r.config.pulse){
   const c=r.config,a=r.rows[0],z=r.rows.at(-1),speed=c.found?c.speed:a[MC.momentum]/a[MC.energy],signed=v=>num(Math.abs(v)<5e-4?0:v,3).replace("-","−");
   fill("MoveRows",[(c.found?"Shape made for "+num(100*c.speed,0)+"% of light speed":c.speed?"Started at "+num(100*c.speed,0)+"% of light speed":c.kick?"Pushed for "+num(100*speed,0)+"% of light speed":"Left alone")+(c.axis?", along its spin":"")+(c.law==="share"?", default law":"")+(c.scale!==1&&c.law!=="share"&&!c.beta?", "+num(100*Math.abs(c.scale-1),0)+"% "+(c.scale>1?"stronger":"weaker"):"")+(c.beta?", both grow, "+num(c.scale,0)+"× strength":"")+(c.above>.002?", further above the ceiling":"")+(c.step<.01?", half step":""),
    ((c.patch==="room/hold"?80:60)+2*c.room)+"³",num(Math.abs(speed*z[0]),1),signed(z[MC.x]-a[MC.x]),num(a[MC.half],2)+" → "+num(z[MC.half],2)+" λ₀",pct(z[MC.energy]/a[MC.energy],0),r.failed?"broke by "+num(r.failed,0)+" T₀":"to "+num(z[0],0)+" T₀"])}
  for(const r of Object.values(handover.runs)){
   const c=r.config,a=r.rows[0],z=r.rows.at(-1),own=p=>p[CC.energy]-p[CC.bare_energy],law=c.law==="share"?"default law":"stiffest law";
   if(c.jump){const shaking=Math.max(...r.rows.map(p=>p[CC.bare_energy]))/own(a);fill("StepRows",[pct(c.align,0)+", "+law,num(c.jump,3),r.failed?"broke by step "+r.handovers:"lasted all "+r.handovers+" steps",shaking>1?num(shaking,0)+"×":"–"]);continue}
   if(c.flip)continue;
   const late=r.rows.filter(p=>p[0]>=z[0]-30),sum=f=>late.reduce((s,p)=>s+f(p),0),back=sum(p=>p[CC.momentum]-p[CC.bare_momentum])/sum(own);
   fill("CarryRows",[(c.beta?"Both grow, ":"Only lining up grows, ")+law+(c.align<.9?", weaker charge":"")+(c.ramp>10?", gentler start":"")+(c.step<.01?", half step":"")+(c.length>2?", wider box":"")+(c.axis?", along its spin":"")+(c.amplitude>.02?", 5× stronger light":"")+(c.part==="x"?", half swinging about the line of motion":c.part==="y"?", half swinging about an axis across it":""),
    num(100*c.speed,1)+"%",num(c.speed/r.limit,2),c.n+"³",pct(z[CC.near]/a[CC.near],0),(back>0?"+":"")+num(back,2)])}
  for(const align of [.3,.5,.6,.7,.8,.9,.95]){const of=law=>handover.trade.find(q=>q[0]===law&&q[1]===align);fill("TradeRows",[pct(align,0),pct(of("share")[2],1),pct(of("barrier")[2],1),String(Number(of("share")[3].toPrecision(2)))])}
  for(const [law,jump,,,...rates] of gradual.halfway)fill("FadeRows",[num(jump,jump<.1?2:1)+(law==="share"?"":", stiffest law"),
   ...[1,2,5,10,20,40,80].map(t=>stays((law!=="share"?"stiff":jump>.4?"far":"one")+"/"+jump+"/"+t)),jump>.9?"over "+100*Math.floor(.005/Math.max(...[0,1].map(i=>Math.abs(rates[i]-rates[i+2]))))+", to cross":num(1/(Math.min(rates[0],rates[1])-gradual.ceiling),0)]);
  for(const [speed,...names] of [["0.5%","glide/0.0005","","walk/0.1/20","walk/0.2/40"],["1%","glide/0.001","walk/0.05/5","walk/0.1/10","walk/0.2/20"],["2%","glide/0.002","walk/0.05/2.5","walk/0.1/5",""],["3%","glide/0.003","","",""],
   ["2%, stiffest law","","","firm/0.1/5","firm/0.2/10"],["4%, stiffest law","firm/0.0008/0.02","","firm/0.1/2.5","firm/0.2/5"]])fill("WalkRows",[speed,...names.map(name=>stays(name))]);
  // What still rings in the charge's own field at the end, against the light's energy at the start.
  for(const name of ["timed/2.3","timed/2.46","walk/0.05/2.5","timed/2.7","timed/2.87","timed/2.9","uneven/0.05/2.5/1","uneven/0.05/2.5/2"]){
   const r=gradual.runs[name],c=r.config,a=r.rows[0],left=r.rows.at(-1)[GC.bare_energy]/(a[GC.energy]-a[GC.bare_energy]);
   fill("BeatRows",[String(c.jump),c.fade+(c.seed?" on average, at random":""),stays(name),r.failed!==null?"–":num(left,left<.1?2:1)+"×"])}
  // Light the new pair brings itself. Shaking is the most left in the charge's own field once the step is over, at a sample.
  const over=r=>r.config.before+r.config.fade-1e-6,lit=p=>p[GC.energy]-p[GC.bare_energy];
  for(const [step,old,steady,follow] of [["1, in 1 T₀","","steady/1",""],["1, in 1.5 T₀","","steady/1.5","follow/1.5"],["1, in 2 T₀","far/1/2","steady/2","follow/2"],["1, in 3 T₀","","steady/3","follow/3"],["1, in 5 T₀","","steady/5","follow/5"],["1, in 10 T₀","","","follow/10"],
   ["0.5, in 2 T₀","far/0.5/2","","short/0.5"],["0.3, in 2 T₀","one/0.3/2","","short/0.3"],["1, in 2 T₀, stiffest law","","","stiff/2"],["1, in 5 T₀, stiffest law","","","stiff/5"]]){
   const r=born.runs[follow||steady],shaking=Math.max(...r.rows.filter(p=>p[0]>=over(r)).map(p=>p[GC.bare_energy]))/r.rest;
   fill("BornRows",[step,stays(old),stays(steady,born),stays(follow,born),r.failed!==null?"–":shaking<.001?"under 0.1%":pct(shaking,shaking<.1?1:0)])}
  for(const [k,label] of [["0","In step"],["0.0625","1/16 turn"],["0.125","1/8 turn"],["0.25","1/4 turn"],["0.5","1/2 turn"],["0.75","3/4 turn"]]){
   const r=born.runs["whole/"+k];if(r.failed!==null){fill("LateRows",[label,"pairs broke","–","–"]);continue}
   const a=r.rows[0],z=r.rows.at(-1),next=r.rows.find(p=>p[GC.charge]>0);fill("LateRows",[label,pct(z[GC.kept]/a[GC.kept],0),num(lit(next)/lit(a),1)+"×",num(lit(z)/lit(a),1)+"×"])}
  const HC=Object.fromEntries(held.columns.map((c,i)=>[c,i]));
  for(const k of ["hold/0","hold/0.5","hold/1","hold/1.5","hold/1.75","hold/2","hold/bare","push/1","push/fine","push/1.5","plain/0.2fine","strong/0.2fine","plain/0.2push","strong/0.2push","plain/0.3","strong/0.3","plain/0.3fine","strong/0.3fine"]){
   const r=held.runs[k],c=r.config,a=r.rows[0],z=r.rows.at(-1);
   fill("HeldRows",[num(c.beta,2)+(c.bare?", no charge":""),num(c.amplitude,2)+(c.push?", pushed":""),c.n+"³",...(r.failed?["broke by "+num(r.failed,0),"–","–"]:[num(z[0],0),pct(z[HC.energy]/a[HC.energy],0),pct(z[HC.wave]/a[HC.wave],0)])])}
  for(const [law,d,slowest,,,left] of mixed.lasting)if(law==="share"){
   const say=v=>v<.01?"under 1%":pct(v,0),other=mixed.lasting.find(q=>q[0]==="barrier"&&q[1]===d);fill("MixRows",[d?"±"+pct(d,0):"none",num(slowest,1),say(left),say(other[5])])}
  for(const [d,life,lost,gained,faded] of mixed.brief){const say=v=>pct(v,v<.1?2:0);fill("MixBrief",["±"+pct(d,0),life<.1?"about 1/12":"1/2",say(lost),say(gained),say(faded)])}
  $("MixFar").textContent="Ordinary light, at 1 turn per T₀, would lose half its energy in about "+Number(mixed.slow.find(q=>q[0]===1e-4)[2].toPrecision(2)).toLocaleString("en-GB")+" wavelengths.";
  for(const [k,label] of RENEW_ROWS){const r=renew.runs[k],z=r.rows.at(-1),life=r.config.renewal.life*r.f;fill("RenewRows",[label,life<.5?"1/"+num(1/life,0)+" turn":num(life,life<10?1:0)+" turns",pct(z[PC.energy]/r.rows[0][PC.energy],1),pct(Math.exp(-r.predicted*z[0]),1)])}
  for(const [k,label] of ROWS){const r=rings.runs["charge/"+k],z=r.rows.at(-1);fill("ShellRows",[label,r.config.n+"³",num(z[0],0),pct(left(r),2),pct(wave(r,z),1)])}
 }
 function render(){if(root.hidden)return;tokens={};[()=>{inside();energyMap()},hold,band,pulses,charge,ringFilm,pairsOnly,freeView,turnView,move.draw,story.draw,live.draw,williamson.draw,slow.draw,make.draw,push.draw,atom.draw,two.draw,glass.draw,fall.draw,fatio.draw,sorts.draw,onward.draw,galileo.draw,breeze.draw,headwind.draw,whirl.draw,mirrored.draw,young.draw,twinned.draw,rowland.draw,belted.draw,larmor.draw,hogs.draw,knotted.draw,carousel.draw,nucleus.draw,halves.draw,sledge.draw,couple.draw,rivals.draw,topples.draw,likes.draw,polar.draw,wholes.draw,rails.draw,beats.draw,strengths.draw,leans.draw,heavies.draw,sames.draw,glints.draw,walls.draw,swaps.draw,chimes.draw][mode]()}
 /** One more frame, and never two in a row: whoever pauses and plays again before the next frame would otherwise get two loops */
 function beat(){cancelAnimationFrame(queued);queued=requestAnimationFrame(tick)}
 function tick(now){
  if(!playing||root.hidden){playing=false;return}
  // On a slow page the first frame can bear a time from before the start, and time mustn't run backwards
  const dt=Math.max(0,Math.min(.05,(now-last)/1000));last=now;
  if(mode===0)advance(dt*Number($("Rate").value));
  else if(mode===4||mode===6)spinPhase+=2*Math.PI*dt*Number($(mode===4?"GlobeRate":"PairRate").value);
  else if(mode===8)ringStep(Math.max(.02,2*dt));
  else if(mode>8){if(![move,story,live,williamson,slow,make,push,atom,two,glass,fall,fatio,sorts,onward,galileo,breeze,headwind,whirl,mirrored,young,twinned,rowland,belted,larmor,hogs,knotted,carousel,nucleus,halves,sledge,couple,rivals,topples,likes,polar,wholes,rails,beats,strengths,leans,heavies,sames,glints,walls,swaps,chimes][mode-9].tick(dt)){playing=false;buttons()}if(playing)beat();return}
  else{const s=seekers[mode],n=+s.max;frame+=dt*(mode===1?14:mode===5||mode===7?6:12);if(frame>=n){frame=n;playing=false}s.value=Math.floor(frame);if(!playing)buttons()}
  render();if(playing)beat()
 }
 function buttons(){for(const b of ["Play","FilmPlay","PulsePlay","GlobePlay","RingPlay","PairPlay","FreePlay","TurnPlay","MovePlay","StoryPlay","OnePlay","LivePlay","LoopPlay","SlowPlay","LastPlay","MakePlay","PushPlay","AtomPlay","TwoPlay","GlassPlay","FallPlay","ShadePlay","KindsPlay","PassPlay","DropPlay","WindPlay","DragPlay","WhirlPlay","CasPlay","CasBallPlay","SlitPlay","TwinPlay","TwinDayPlay","CurPlay","BeltPlay","TwistPlay","HogPlay","KnotPlay","KeepPlay","NucPlay","BothPlay","AlongPlay","MeetPlay","ApartPlay","TopplePlay","AlikePlay","PolarisePlay","WholePlay","RailPlay","TremPlay","UnitPlay","LeanPlay","HeavyPlay","SamePlay","FlashPlay","WallPlay","SwapPlay","ChimePlay"])$(b).textContent=playing?"❚❚ Pause":"▶ Play"}
 /** Whoever presses Pause means it. Then a picture that scrolls back into sight may not start by itself. */
 let halted=false;
 function pause(){playing=false;buttons();if(mode===11)live.stop();if(mode===14)make.stop();if(mode===15)push.stop()}
 function toggle(){
  if(playing){pause();return}
  const s=seekers[mode];if(s){if(+s.value>=+s.max)s.value=0;frame=+s.value}
  if(mode===9)move.start();
  if(mode===11)live.start();
  if(mode===12)williamson.start();
  if(mode===13)slow.start();
  if(mode===14)make.start();if(mode===15)push.start();if(mode===16)atom.start();if(mode===17)two.start();if(mode===18)glass.start();if(mode===19)fall.start();if(mode===20)fatio.start();if(mode===21)sorts.start();if(mode===22)onward.start();if(mode===23)galileo.start();if(mode===24)breeze.start();if(mode===25)headwind.start();if(mode===26)whirl.start();if(mode===27)mirrored.start();if(mode===28)young.start();if(mode===29)twinned.start();if(mode===30)rowland.start();if(mode===31)belted.start();if(mode===32)larmor.start();if(mode===33)hogs.start();if(mode===34)knotted.start();if(mode===35)carousel.start();if(mode===36)nucleus.start();if(mode===37)halves.start();if(mode===38)sledge.start();if(mode===39)couple.start();if(mode===40)rivals.start();if(mode===41)topples.start();if(mode===42)likes.start();if(mode===43)polar.start();if(mode===44)wholes.start();if(mode===45)rails.start();if(mode===46)beats.start();
  playing=true;halted=false;last=performance.now();buttons();beat()
 }
 for(const b of ["Play","FilmPlay","PulsePlay","GlobePlay","RingPlay","PairPlay","FreePlay","TurnPlay","MovePlay","StoryPlay","OnePlay","LivePlay","LoopPlay","SlowPlay","LastPlay","MakePlay","PushPlay","AtomPlay","TwoPlay","GlassPlay","FallPlay","ShadePlay","KindsPlay","PassPlay","DropPlay","WindPlay","DragPlay","WhirlPlay","CasPlay","CasBallPlay","SlitPlay","TwinPlay","TwinDayPlay","CurPlay","BeltPlay","TwistPlay","HogPlay","KnotPlay","KeepPlay","NucPlay","BothPlay","AlongPlay","MeetPlay","ApartPlay","TopplePlay","AlikePlay","PolarisePlay","WholePlay","RailPlay","TremPlay","UnitPlay","LeanPlay","HeavyPlay","SamePlay","FlashPlay","WallPlay","SwapPlay","ChimePlay"])$(b).onclick=()=>{const stop=playing;toggle();halted=stop};
 const press=(box,on)=>[...$(box).children].forEach(b=>b.setAttribute("aria-pressed",String(on(b))));
 function setMode(i){
  pause();halted=false;mode=i;const here=chapterOf(names[i]);if(here)here.last=names[i];
  press("Chapters",b=>b.dataset.k===(here?here.name:"story"));press("Labs",b=>b.dataset.k===names[i]);
  $("Labs").hidden=!here;for(const b of $("Labs").children)b.hidden=!here?.labs.includes(b.dataset.k);
  const h=HEADS[names[i]]||HEADS.patch;$("Brow").textContent=h[0];$("Title").textContent=h[1];$("Lead").innerHTML=h[2];
  names.forEach((n,k)=>$("View_"+n).hidden=k!==i);render()
 }
 // Keep the address in step, or a link back to the view it names would do nothing.
 const visit=k=>{setMode(names.indexOf(k));history.replaceState(null,"","#ball/"+k)};
 for(const c of CHAPTERS){const b=document.createElement("button");b.dataset.k=b.textContent=c.name;b.onclick=()=>visit(c.last||c.labs[0]);$("Chapters").append(b)}
 $("Chapters").firstElementChild.onclick=()=>visit("story");
 for(const b of $("Labs").children)b.onclick=()=>visit(b.dataset.k);
 [...$("Term").children].forEach(b=>b.onclick=()=>{term=b.dataset.k;press("Term",q=>q===b);reseed();
  $("TermNote").textContent={both:"Added together, the two flows make a steady circle. The white dots follow it round.",
   eb:"On its own, ordinary light’s flow only sloshes from side to side. The dots go nowhere.",
   pi:"The pivot’s share of the flow sloshes too, exactly out of step with the light’s."}[term];render()});
 [...$("Paint").children].forEach(b=>b.onclick=()=>{paint=b.dataset.k;press("Paint",q=>q===b);render()});
 const slider=$("Pick");slider.max=F.balls.length-1;slider.value=pick;
 slider.oninput=()=>{pick=+slider.value;reseed();readBall();slider.setAttribute("aria-valuetext",num(ball().f)+" turns per T₀");render()};
 [...$("Measure").children].forEach(b=>b.onclick=()=>{measure=b.dataset.k;press("Measure",q=>q===b);hold()});
 for(const [k,label,c] of holds){const b=document.createElement("button");b.textContent=label;b.dataset.k=k;b.style.setProperty("--c",`var(${c})`);
  b.onclick=()=>{film=k;press("Holds",q=>q===b);$("Seek").max=runs[k].rows.length-1;hold()};$("Holds").append(b)}
 for(const [k,label] of Object.entries(strips)){const b=document.createElement("button");b.textContent=label;b.dataset.k=k;
  b.onclick=()=>{pause();launch=k;press("Launch",q=>q===b);$("PulseSeek").max=current().rows.length-1;$("PulseNote").textContent=PULSE_NOTES[k];pulses()};$("Launch").append(b)}
 $("Seek").oninput=()=>{frame=+$("Seek").value;hold()};$("PulseSeek").oninput=()=>{frame=+$("PulseSeek").value;pulses()};$("BeamPaint").onchange=pulses;
 for(const [id,seek,span] of [["Decay","Seek",100],["PulseChart","PulseSeek",96],["RingChart","RingSeek",60]])$(id).onpointerdown=e=>{
  const r=e.target.getBoundingClientRect(),u=(e.clientX-r.left-46)/(r.width-58),s=$(seek);s.value=Math.round(Math.max(0,Math.min(1,u))*span);s.oninput()};
 // Convergence table
 for(const k of ["60","80","120","160"]){
  const r=runs["hold/"+k],z=r.rows.at(-1),tr=document.createElement("tr"),exact=F.balls.find(b=>Math.abs(b.x-1.8)<1e-6);
  for(const v of [k+"³",(2/k).toFixed(4),pct(r.U0/exact.U-1,3).replace("-","−"),pct(z[col.total]/r.U0,2),pct(spinning(r,z),2),pct(z[col.turning]/exact.f-1,3).replace("-","−")]){const td=document.createElement("td");td.textContent=v;tr.append(td)}
  $("Rows").append(tr)
 }
 $("CSV").onclick=()=>{
  const rows=[["run",...data.columns].join(",")];for(const [k,r] of Object.entries(runs))for(const p of r.rows)rows.push([k,...p].join(","));
  for(const [kind,cols] of [["free",rings.ring_columns],["charge",rings.shell_columns]]){rows.push(["run",...cols].join(","));for(const [k,r] of Object.entries(rings.runs))if(k.startsWith(kind))for(const p of r.rows)rows.push([k,...p].join(","))}
  for(const [kind,set,cols] of [["pairs",pairs,pairs.columns],["renewal",renew,renew.columns],["free light",free,free.columns],["torque",torque,torque.columns],["charge and torque",held,held.columns],["one quantum",one,one.columns],["moving",moving,moving.columns],["handover",handover,handover.columns],["gradual",gradual,gradual.columns],["own light",born,born.columns],["loop",{runs:loops},["t","energy","near","half","onward","turning","peak"]]]){
   rows.push(["run",...cols].join(","));for(const [k,r] of Object.entries(set.runs))for(const p of r.rows)rows.push([kind+" "+k,...p].join(","))}
  // What the handover tables are worked out from: energies of held light, and turns per T0 with the charge split between two places.
  rows.push("run,held,rough,broke,rest_energy");for(const [kind,set] of [["gradual",gradual],["own light",born]])for(const [k,r] of Object.entries(set.runs))rows.push([kind+" "+k,r.held??"",r.rough??"",r.failed??"",r.rest].join(","));
  rows.push("law,step,grid,box,alike_1,alike_2,opposite_1,opposite_2,ceiling");for(const q of gradual.halfway)rows.push([...q,gradual.ceiling].join(","));
  rows.push("charge_split_by,turns_per_T0_1,energy_per_step2_1,turns_per_T0_2,energy_per_step2_2",...gradual.ringing.map(q=>q.join(",")),"the_same_under_the_stiffest_law_with_a_third_swing",...gradual.ringing_stiffest.map(q=>q.join(",")));
  rows.push("law,spread,slowest_pairs,ceiling,light,strength_after_100",...mixed.lasting.map(q=>q.join(",")),"slow_pairs,energy_after_400,wavelengths_to_half",...mixed.slow.map(q=>q.join(",")),
   "drag,"+oneWay.lives.map(q=>"turning_passed_on_if_pairs_last_"+q).join(","),...oneWay.dragged.map(q=>[q[0],...q[1]].join(",")),"drag,"+oneWay.lives.map(q=>"the_same_if_new_pairs_start_turning_"+q).join(","),...oneWay.joined.map(q=>[q[0],...q[1]].join(",")),"drag,push,net_turning_64,net_turning_256,net_turning_1024,net_turning_4096",...oneWay.sizes.map(q=>[q[0],q[1],...q[2]].join(",")),
   "pair_length,charge_pull,push,life,lean_to_one_side,lined_up,net_turning",...oneWay.leaning.map(q=>q.join(",")),
   "time,net_turning_new_pairs_at_rest,new_pairs_keep_turning,new_pairs_carry_on",...oneWay.fading.rest.map((q,i)=>[i,q,oneWay.fading.turning[i],oneWay.fading.same[i]].join(",")),
   "spread,life_in_own_turns,spin_kept_lost_per_turn,spin_kept_shaking_gained_per_turn,energy_kept_lost_per_turn",...mixed.brief.map(q=>q.join(",")),"law,torque_within_one_kind,spread,turns_per_T0,energy_after_400",...mixed.apart.map(q=>q.join(",")));
  // Williamson's loop: its spin, what stays, and the path slowed by hand. Then the light a charge holds when it slows light near it.
  rows.push("twists,spin_as_drawn,spin_without_magnetic_ends,spin_without_charge",...loopSpin.map(q=>q.join(",")),"loop,turns_of_the_loop,share_near,turns_per_T0_of_what_stays,share_of_swinging_above_the_ceiling",...Object.entries(loopLeft).map(([k,q])=>[k,...q].join(",")));
  for(const [kind,set] of Object.entries(loopSlowed))rows.push("slowed_path,times_slower,"+set[0].slice(1).map((_,i)=>"share_after_"+i).join(","),...set.map(q=>[kind,...q].join(",")));
  rows.push("law,beta,lined_up,light,crests,magnetic_rise,turns_per_T0,half_radius,ceiling");
  for(const [k,set] of Object.entries(slowData.runs))set.forEach((q,i)=>rows.push([...k.split("/"),slowData.dials[i],q?.[0]??"",q?.[1]??"",slowData.ceiling].join(",")));
  rows.push("law,beta,light,crests,lined_up,lost_once_the_magnetic_rise_is");for(const [k,v] of Object.entries(slowData.limits))rows.push([...k.split("/"),.9,v??"over 4"].join(","));
  // The same light in 3D: round a still charge, then a moving one, then on Williamson's loop.
  for(const [kind,cols] of Object.entries(slowRuns.columns)){rows.push(["slowed_light",...cols].join(","));for(const [k,r] of Object.entries(slowRuns.runs))if((k.startsWith("loop")?"loop":r.speed===undefined?"still":"moving")===kind)for(const q of r.rows)rows.push(["slowed_light "+k,...q].join(","))}
  rows.push("letting_go,charge_of_each_kind,pointing_one_way,let_go,pairs_lined_up",...Object.entries(makeData.runs).map(([k,q])=>[k,...q].join(",")),"whole_charge,after_ring,x,y",...Object.entries(makeData.whole.after).flatMap(([k,q])=>q.map((p,i)=>[k,i+1,...p].join(","))),"whole_pairs,freed,left,apart,nearest_to_another",...Object.entries(freedData.runs).map(([k,q])=>[k,...q].join(",")));
  for(const [name,D] of [["push_a_charge_in_3d",ballData],["push_a_charge_in_the_flat_world",pushData]])rows.push(name+",energy_of_its_field_at_rest,inertia_foretold,push_for_each_unit_of_speed,speed_after,speed_at_the_end,how_far",...Object.entries(D.runs).map(([k,q])=>[k,q.still,q.foretold,q.took,q.speed,q.late,q.far].join(",")),"two_charges,t,x_1,x_2",...Object.entries(D.two).flatMap(([k,q])=>q.map(p=>[k,...p].join(","))));
  rows.push("distance_between_charges,"+Object.keys(ballData.law).filter(k=>k!=="gaps").map(k=>"pull_over_inverse_square_"+k).join(","),...ballData.law.gaps.map((d,i)=>[d,...Object.entries(ballData.law).filter(([k])=>k!=="gaps").map(([,q])=>q[i])].join(",")));
  rows.push("electron_near_a_nucleus,distance_on_average,error,quantum_mechanics_with_light_left_out,quantum_mechanics,got_away,electrons",...Object.entries(atomData.runs).map(([k,q])=>[k,q.mean,q.error,q.plain,q.light,q.gone,q.atoms].join(",")),"no_random_light,t,distance",...Object.entries(atomData.falls).flatMap(([k,q])=>q.map(p=>[k||"base",...p].join(","))));
  rows.push("two_atoms,pull,error,quantum_mechanics,what_these_jumps_should_give,twist,twist_error,twist_by_quantum_mechanics",...Object.entries(twoData.runs).map(([k,q])=>[k,q.pull,q.error,/^(own|loose)/.test(k)?"":q.says,q.jumps,q.twist??"",q.wobble??"",q.turns??""].join(",")),"two_atoms_apart,pull_by_quantum_mechanics,london,casimir_and_polder",...twoData.sweep.map(q=>q.join(",")),"two_atoms_apart_with_light_of_their_own,push",...twoData.own.map(([d,v])=>[d,-v].join(",")));
  rows.push("light_in_glass,times_slower_by_the_sum,times_slower_measured,gets_through,comes_back",...Object.entries(glassData.runs).map(([k,q])=>[k,q.says??"",q.slower??"",q.through,q.back].join(",")));
  rows.push("falling_light,by_rays,by_waves,to_compare",...Object.entries(fallData.runs).filter(([,q])=>!q.seen).map(([k,q])=>q.fell!==undefined?[k,q.says,q.fell,q.stone].join(","):[k,q.says,q.turned,q.weak].join(",")),"falling_light_path,time,x_by_rays,y_by_rays,x_by_waves,y_by_waves",...Object.entries(fallData.runs).filter(([,q])=>q.seen).flatMap(([k,q])=>q.seen.map((r,n)=>[k,r[0],...q.says[n].slice(1),...r.slice(1)].join(","))));
  rows.push("bodies_in_random_light,push_on_left,error,push_on_right,error,sum_left,sum_right",...Object.entries(shadeData.runs).map(([k,q])=>[k,...q.left,...q.right,q.says.left,q.says.right].join(",")));
  rows.push("two_kinds_of_pairs,matter_force,apart,energy",...Object.entries(kindsData.balls).flatMap(([m,e])=>e.map((v,i)=>["balls",m,kindsData.ours.apart[i],v].join(","))));
  rows.push("speed_of_gravity,run,turns,apart",...Object.entries(passData.runs).filter(([k])=>/^(circle|old|planet|rush)/.test(k)).flatMap(([k,q])=>q.map(r=>["orbits",k,r[0],r[1]].join(","))));
  const passed=(name,q)=>rows.push(...Object.entries(passData.runs).filter(([k])=>k.split("/")[0]===name).flatMap(([k,v])=>q(v).map(r=>[k,...r].join(","))));
  rows.push("dent,from_the_star,slowness");passed("grow",v=>v.settled);passed("forget",v=>v);rows.push("dent_half_there,from_the_star,time");passed("grow",v=>v.half);rows.push("before_light_is_there,time_to_go,part_of_the_slowness");passed("front",v=>v);
  rows.push("moving_star,from_the_star,degrees_ahead,pull_points,by_the_sum,where_it_was");passed("moving",v=>v);rows.push("star_that_stops,time,"+passData.sides.map(r=>"pull_points_from_"+r).join(","));passed("stopped",v=>v);
  rows.push("energy_that_goes_out_each_turn,through_a_box,to_keep_them_going,by_the_sum");passed("flow",v=>[v]);
  rows.push("falling_patches,run,time,fell,stone",...Object.entries(dropData.runs).filter(([,q])=>q.rows).flatMap(([k,q])=>q.rows.map(r=>["drop",k,...r].join(","))),"patches_lowered,run,times_slower_light,size,how_fast_it_turns",...Object.entries(dropData.runs).filter(([k])=>k.startsWith("lower")).flatMap(([k,q])=>q.map(r=>["lower",k,...r].join(","))),"patches_pushed_along,run,should_go_at,went_at,length,width,how_fast_it_turns,energy,spin_still_near_its_middle,pull_in_its_middle",...Object.entries(dropData.runs).filter(([k])=>k.startsWith("rush")).flatMap(([k,q])=>q.map(r=>["push",k,...r].join(","))),"patches_shaken,run,time,spin_still_near_its_middle",...Object.entries(dropData.runs).filter(([k])=>k.startsWith("jolt")).flatMap(([k,q])=>q.map(r=>["shake",k,...r].join(","))));
  rows.push("aether_wind,room,speed,to_the_end_and_back_T0_by_the_aethers_clock,in_straight_lines,to_the_side_and_back,in_straight_lines,flash_next_to_at_rest,multiply_times_by_this_for_the_rooms_own_clock",...Object.entries(windData.rows).flatMap(([k,q])=>q.map(r=>["wind",k,...r,windData.shapes[k+"/"+r[0]]?.[2]??1].join(","))),"arms_turned,room,degrees,there_and_back_T0_by_the_aethers_clock,in_straight_lines,multiply_times_by_this_for_the_rooms_own_clock",...Object.entries(windData.arms).flatMap(([k,q])=>q.map(r=>["arm",k,...r,windData.shapes[k+"/"+windData.turned][2]].join(","))));
  rows.push("aether_drag,light,start,speed,change_by_own_clock,error,sum",...Object.entries(dragData.runs).filter(([,q])=>q.length===4).map(([k,q])=>["drag",...(k.startsWith("brake/")?k.split("/").slice(1):[k,.6]),...q].join(",")),"aether_drag_race,light,time,middle_speed,a_quarter_below,a_quarter_above,behind,spread,half_go_slower_than",...Object.entries(dragData.runs).filter(([,q])=>q.length!==4).flatMap(([k,q])=>q.map(r=>["race",k,...r].join(","))));
  rows.push("spinning_pairs,run,average_spin,error,sum,along_a_line,average_of_its_square,forgets_after",...Object.entries(spinData.runs).map(([k,q])=>["spin",k,q.spin,q.sure,spinData.sums[k]??"",q.line,q.square,q.keeps??"longer_than_we_could_see"].join(",")),"spin_as_time_goes_on,run,"+spinData.runs.usual.course.map((_,i)=>"part_"+(i+1)).join(","),...Object.entries(spinData.runs).map(([k,q])=>["course",k,...q.course].join(",")),"how_often_each_spin_comes_up,run,"+spinData.runs.usual.share.map((_,i)=>"up_to_"+num(4*(i+1)/spinData.runs.usual.share.length,1)).join(","),...Object.entries(spinData.runs).map(([k,q])=>["share",k,...q.share].join(",")));
  rows.push("casimir_plates,run,push_from_outside,push_from_between,left_over,error,sum,if_light_of_every_pitch_is_let_in",...Object.entries(casimirData.plates).map(([k,q])=>["plates",k,q.outside,q.between,q.push,q.sure,q.sum,q.endless].join(",")),"casimir_balls,waves_shorter_than_this_many_radii_go_through,gap_in_radii,energy,pull",...Object.entries(casimirData.balls).flatMap(([k,q])=>q.map((r,i)=>["balls",k==="mirror"?0:(2*Math.PI/+k).toPrecision(4),casimirData.gaps[i],...r].join(","))),"casimir_balls_that_stop_pairs,waves_shorter_than_this_many_radii_go_through,least_energy_of_a_wave_in_hbar_c_over_radius,gap_in_radii,energy,pull",...Object.entries(casimirData.pairs).flatMap(([k,q])=>q.flatMap((rows,j)=>rows.map((r,i)=>["pairs",k==="mirror"?0:(2*Math.PI/+k).toPrecision(4),casimirData.slow[j],casimirData.reach[i],...r].join(",")))));
  rows.push("two_slits,run,light_took_T0,photons,never_reached_the_screen,wall_took,dots,out_of_place,by_chance,nineteen_times_in_twenty_at_most,crossed_the_middle",...Object.entries(slitsData.runs).map(([k,q])=>["slits",k,q.back??"",q.photons??"",...(q.ends?[q.photons-q.ends[1]-q.hits.reduce((s,v)=>s+v,0),q.ends[1],q.hits.reduce((s,v)=>s+v,0)]:["","",""]),...(slitsData.astray[k]??["","",""]),q.crossed??""].join(",")),"two_slits_screen,run,middle_of_strip,light,dots",...Object.entries(slitsData.runs).flatMap(([k,q])=>q.light.map((v,i)=>["screen",k,(i+.5-q.light.length/2)*slitsData.set.bins,v,q.hits?.[i]??""].join(","))));
  rows.push("twin_photons,rule,same_with_filters_alike,same_with_other_filters,error_alike,error_other,bells_sum",...Object.entries(twinsData.rules).map(([k,q])=>["twins",k,q.same,q.other,...q.sure,q.bell??""].join(",")),"twin_photons_word_too_late,speed_through_the_aether_km_per_s,word_in_light_speeds,minutes_a_day",...Object.entries(twinsData.late).flatMap(([w,q])=>q.map((m,i)=>["late",w,twinsData.set.speeds[i],m].join(","))));
  rows.push("magnetism,row_of_charges,distance_from_wire_in_gaps,radians_per_gap,part_that_keeps_turning",...Object.entries(currentData.beside).flatMap(([k,q])=>q.map((v,i)=>["beside",k,currentData.set.heights[i],...v].join(","))),"magnetism_neighbours,twist,row,radians_per_gap",...Object.entries(currentData.neighbours).flatMap(([k,q])=>q.map((v,i)=>["neighbours",k,i+1,v].join(","))),"magnetism_push_to_the_left,pairs_turn_at,plus_charge,minus_charge",...Object.entries(currentData.sweep).map(([k,q])=>["sweep",k,q.plus[1],q.minus[1]].join(",")),"magnetism_wheels,distance_from_wire,spin,compass",...currentData.wheels.at.map((v,i)=>["wheels",v,currentData.wheels.spin[i],currentData.wheels.compass[i]].join(",")));
  rows.push("turning_ball,pairs,turns,twist_held",...Object.entries(beltData.traces).flatMap(([k,q])=>q.map((v,i)=>["turning",k,i*beltData.set.turns/(q.length-1),v].join(","))),"turning_ball_let_go,pairs,turned_by,ended_at,twist_held_before",...Object.entries(beltData.free).flatMap(([k,q])=>q.map((v,i)=>["let_go",k,beltData.set.stops[Math.floor(i*beltData.set.stops.length/q.length)],...v].join(","))),"turning_ball_cost,pairs,rim_speed,work_each_time_round,carried_off_by_waves,twist_left_at_the_end",...Object.entries(beltData.costs).flatMap(([k,q])=>q.map((v,i)=>["cost",k,beltData.set.speeds[i],...v].join(","))));
  rows.push("twists_held_apart,distance,energy",...twistData.held.map(q=>["held",...q].join(",")),"twist_left_alone,speed_at_first,speed_later",...twistData.coast.map((v,i)=>["alone",twistData.set.speeds[i],v].join(",")),["alone_on_a_finer_grid",twistData.set.speeds.at(-1),twistData.fine].join(","),"twist_plus_and_minus_round_each_other,time_to_meet,turns",["round",...twistData.round].join(","),["round_in_a_wider_world",...twistData.roundwide].join(","),"twist_plus_and_minus_meet,apart_at_first,time,fastest,energy_before,energy_after,part_that_is_light,charges_left",["meet",...["apart","time","fast","before","after","light","left"].map(k=>twistData.meet[k])].join(","),"twists_side_by_side,speed,time_to_part",...twistData.side.map((v,i)=>["side",twistData.set.side[i],v].join(",")),"twist_pushed,field,time,speed",...twistData.pushed.flatMap((q,i)=>q.map((v,j)=>["pushed",twistData.set.fields[i],5*(j+1),v].join(","))),...twistData.pushedfine.map((v,j)=>["pushed_on_a_finer_grid",twistData.set.fields.at(-1),5*(j+1),v].join(",")),"twist_led_past,sign,above,pairs_turned_in_all,as_the_magnetic_field_says",...Object.entries(twistData.led).flatMap(([k,q])=>q.map((v,i)=>["led_past",k,twistData.set.places[i],...v].join(","))),"light_against_light,strength,beams,most_plus,most_minus,left",...["one","two"].flatMap((k,n)=>twistData[k].map((v,i)=>["beams",twistData.set.strong[i],n+1,...v].join(","))),"other_beams_of_light,shape,most_plus,most_minus,left",...Object.entries(twistData.shapes).map(([k,q])=>["two_beams",k,...q].join(",")),...twistData.narrow.map((q,i)=>["one_narrow_beam",i?"finer":"usual",...q].join(",")));
  rows.push("pointing_charge_alone,distance,electric_field,one_over_distance_squared",...hogData.alone.at.map((x,i)=>["alone",x,hogData.alone.field[i],hogData.alone.says[i]].join(",")),"pointing_charge_energy,middle_in_grid_steps,energy",...["alone","fine","finest"].map(k=>["energy",1/hogData[k].m,hogData[k].energy].join(",")),"pointing_charges_held,sign_of_the_second,grid_steps_apart,energy",...hogData.held.map(([[q],v])=>["held",q,...v].join(",")),"pointing_charges_let_go,grid_steps_apart,wheels,time_to_meet_in_grid_steps",...hogData.drop.map(([[d,k],t])=>["let_go",d,k,t].join(",")),"pointing_charge_thrown,led_up_to,speeds_later",...hogData.thrown.map(([v,q])=>["thrown",v,...q].join(",")),"pointing_charge_pushed,grid,time,speed",...["pushed","pushedfine"].flatMap(k=>hogData[k].map(q=>["pushed",k==="pushed"?"usual":"finer",...q].join(","))),"pointing_charge_through_rings,sign,half_width_in_grid_steps,wheels,turns,as_the_magnetic_field_says",...hogData.led.flatMap(([q,v])=>v.map((r,i)=>["rings",q,hogData.set.rings[i],...r].join(","))),"pointing_charges_meet,time,distance",...hogData.meet.track.map(q=>["meet",...q].join(",")),"light_against_light_in_real_space,strength,beams,most_plus,most_minus,plus_left,minus_left",...["one","two"].flatMap((k,n)=>hogData[k].map(([e,q])=>["beams",e,n+1,...q].join(","))),...[["again","other_shaking"],["calm","less_shaking"]].map(([k,t])=>["beams",t,2,...hogData[k]].join(",")),...hogData.shapes.map(([k,q])=>["beams",k,2,...q].join(",")));
  rows.push("knots_of_pairs,kind,energy,energy_on_a_finer_grid,energy_that_others_got,times_linked,radius_where_pairs_point_down",...Object.keys(knotData.rest).map(k=>["knot",k,knotData.rest[k].energy,knotData.fine[k].energy,knotData.set.others[k],knotData.shape[k].link,knotData.shape[k].core].join(",")),"knot_loops,kind,degrees_from_upright,way,loop,times_round,length,knot_3_is_a_trefoil",...Object.entries(knotData.shape).flatMap(([k,v])=>v.loops.flatMap(([a,ways])=>ways.flatMap((q,w)=>q.map((l,i)=>["knot_loop",k,a,w+1,i+1,...l].join(","))))),"double_loop_shaken,how_hard,which,energy_at_first,most_charges_at_any_step,energy_at_the_end,charges_at_the_end,times_linked,how_often_the_loops_go_round_for_two_ways,fell_over_after_steps,energy_then",...knotData.shaken.map(([m,n,v])=>["shaken",m,n,...["start","most","end","charges","linked"].map(n=>v[n]),v.rounds.map(q=>q.join(" ")).join(" | "),v.fell??"",v.last??""].join(",")),"knot_halves_slid_apart,kind,energy_at_first,most_charges_at_any_step,energy_at_the_end,charges_at_the_end,times_linked,how_often_the_loops_go_round_for_two_ways",...Object.entries(knotData.nudged).map(([k,v])=>["slid",k,...["start","most","end","charges","linked"].map(n=>v[n]),v.rounds.map(q=>q.join(" ")).join(" | ")].join(",")),"double_loop_falls_over,grid,box,time,how_far_its_rings_are_apart,all_the_energy",...knotData.topple.flatMap(([h,w,v])=>v.apart.map((d,t)=>["falls_over",h,w,t,d,v.energy[t]].join(","))),"knot_set_turning,kind,time,spin_near_it,how_far_its_rings_are_apart,all_the_energy",...Object.entries(knotData.spun).flatMap(([k,v])=>v.spin.map((j,t)=>["set_turning",k,t,j,k==="double"?v.apart[t]:"",v.energy[t]].join(","))),"two_rings,start,degrees_turned,energy_at_first,most_charges_at_any_step,energy_at_the_end,charges_at_the_end,times_linked,how_often_the_loops_go_round_for_two_ways",...["above","beside"].flatMap(w=>knotData[w].map(([t,v])=>["two_rings",w,t,...["start","most","end","charges","linked"].map(n=>v[n]),v.rounds.map(q=>q.join(" ")).join(" | ")].join(","))),"knot_that_turns,kind,speed_for_half_of_plancks_constant_next_to_light",...Object.entries(knotData.turning).map(([k,v])=>["turning",k,v.speed].join(",")),"knot_without_the_cost_of_a_field,kind,time,energy,volume_that_points_down",...Object.entries(knotData.bare).flatMap(([k,v])=>v.track.map(q=>["bare",k,...q].join(","))));
  rows.push("ring_set_turning,hold,rate_at_first,time,spin_near_it,angle_turned,all_the_energy",...Object.entries(keepData.spun).flatMap(([k,v])=>v.spin.map((j,t)=>["ring_spun",...k.split("/"),t,j,v.turned[t],v.energy[t]].join(","))),"ring_that_turns_steadily,hold,spin,energy,rate,radius_where_pairs_point_down",...Object.entries(keepData.rest).flatMap(([m,q])=>q.map(v=>["ring_steady",m,v.spin,v.energy,v.rate,v.radius].join(","))),"pushed_while_it_turns,kind,time,spin_near_it,angle_turned,how_far_its_rings_are_apart,all_the_energy",...["long","double"].flatMap(k=>keepData[k].spin.map((j,t)=>["pushed",k,2*t,j,keepData[k].turned[t],k==="double"?keepData[k].apart[t]:"",keepData[k].energy[t]].join(","))));
  rows.push("knots_at_rest,grid_step,knots,energy,holes,spread_x,spread_y,spread_z",...Object.entries(nucleiData.rest).map(([k,v])=>["knots",...k.split("/"),v.energy,v.holes,...v.spread].join(",")),"two_knots,how_the_second_is_turned,distance,energy_less_that_of_two_single_ones",...Object.entries(nucleiData.pull).flatMap(([k,q])=>q.map((v,i)=>["two_knots",k,nucleiData.set.away[i],v].join(","))),"knot_set_turning,hold,rate_at_first,time,spin_near_it,all_the_energy",...Object.entries(nucleiData.spun).flatMap(([k,v])=>v.spin.map((j,t)=>["knot_spun",...k.split("/"),t,j,v.energy[t]].join(","))),"two_knots_hit,how_the_second_is_turned,speed,paths_miss_by,time,spread_x,spread_y,knots",...Object.entries(nucleiData.hit).flatMap(([k,v])=>v.spread.map((q,t)=>["knots_hit",...k.split("/"),t,q[0],q[1],v.count[t]].join(","))),"knot_and_mirror_image,time,knots_of_both_kinds,all_the_energy",...nucleiData.wipe.both.map((v,t)=>["knot_and_mirror",t,v,nucleiData.wipe.energy[t]].join(",")));
  rows.push("charge_with_a_wave,spin_in_the_solvers_units,charge_next_to_an_electrons,energy,how_fast_it_turns,radius,g,radius_in_reduced_compton_wavelengths,spin_in_the_wave,in_the_pairs,in_the_crossed_fields",...bothData.spins.map(r=>["charge_with_a_wave",r.spin,Math.sqrt(bothData.set.electron/r.spin),r.energy,r.rate,r.size,r.g,r.wide,...r.shares].join(",")),"charge_with_a_wave_over_time,run,time,energy,turning,spin_from_its_wave,radius,charge,spin_from_how_the_energy_runs",...Object.entries(bothData.last).flatMap(([k,v])=>v.rows.map(q=>["charge_with_a_wave_over_time",k,...q].join(","))));
  rows.push("pushed_along,run,speed,speed_in_the_first_half,speed_in_the_second_half,how_far_it_went_by_itself,energy_next_to_at_rest,how_fast_its_clock_runs,length_next_to_at_rest,how_far_behind_in_its_swing_the_wave_is_for_each_unit_of_length,spin_next_to_at_rest",...Object.entries(alongData.runs).flatMap(([k,r])=>r.lots.map(l=>["pushed_along",k,l.v,l.first,l.last,l.far,l.energy,l.pace,l.long,l.lag,l.spin].join(","))),"pushed_across_its_spin,time,how_far,degrees_that_it_has_tipped,how_much_it_points_along_its_path,spin_from_its_wave",...alongData.tipped.map(q=>["pushed_across_its_spin",...q].join(",")));
  rows.push("two_that_meet,run,"+meetData.set.rows.join(","),...Object.entries(meetData.runs).flatMap(([k,r])=>r.rows.map(q=>["two_that_meet",k,...q].join(","))));
  rows.push("two_kept_apart,who_and_how_strong_the_second_charge_is_and_how_hard_they_are_pushed,"+apartData.set.rows.join(","),...Object.entries(apartData.films).flatMap(([k,r])=>r.rows.map(q=>["two_kept_apart",k,...q].join(","))),"second_charge,how_strong,how_far_it_reaches,energy_of_one,radius_of_one,push,did_they_part,energy_they_bring_in_keV",...apartData.map.flatMap(q=>(q.tried.length?q.tried:[["","",""]]).map(p=>["second_charge",q.strong,q.reach,q.start.energy,q.start.wide,...p].join(","))));
  rows.push("does_its_spin_last,film,"+toppleData.set.rows.join(","),...Object.entries(toppleData.films).flatMap(([k,r])=>r.rows.map(q=>["does_its_spin_last",k,...q].join(","))),"spin_after_a_knock,run,places_across,step_times_m,h_over_m,hold_over_m,charge_in_electron_ones,energy_of_the_knock_in_keV,spin_left,energy_left,degrees_from_its_longest_side_to_its_spin",...["knocks","charges","rules"].flatMap(w=>toppleData[w].map(q=>["spin_after_a_knock",w,q.n,q.m,q.h??1,q.hold??toppleData.set.hold,q.strong,q.brings,q.left,q.weighs,q.lies].join(","))),"spin_over_time,run,places_across,step_times_m,time_times_m,spin_left,energy_left",...[...toppleData.knocks.map(q=>["knock_"+q.knock,q]),["slow_rubbing",toppleData.slow],...toppleData.checks.map(q=>["grid_"+q.name,q])].flatMap(([k,q])=>q.rows.map(p=>["spin_over_time",k,q.n,q.m,...p].join(","))));
  rows.push("all_alike,part_of_an_electron_at_first,"+alikeData.set.rows.join(","),...Object.entries(alikeData.films).flatMap(([k,r])=>r.rows.map(q=>["all_alike",k,...q].join(","))),"all_alike_rules,run,places_across,step_times_m,rate,gives_from,gives_up_to,h_over_m,hold_over_m,part_of_an_electron_at_the_end,spin_at_the_end",...[...alikeData.rules.map(q=>["rule",q]),...alikeData.pairs.map(q=>["other_pairs",q]),["fine_grid",{...alikeData.set,...alikeData.fine}]].map(([k,q])=>["all_alike_rules",k,q.n,q.m,q.rate,q.least,q.enough,q.h??1,q.hold??alikeData.set.hold,q.ends,q.spin].join(",")),"all_alike_over_time,run,places_across,step_times_m,time_times_m,part_of_an_electron,spin",...[...Object.entries(alikeData.knocks).map(([k,q])=>["knock_"+k,q]),...Object.entries(alikeData.jostled).map(([k,q])=>["jostled_"+k,q]),["comes_in_as_waves",alikeData.waves]].flatMap(([k,q])=>q.rows.map(p=>["all_alike_over_time",k,q.n,q.m,...p].join(","))),"all_alike_speed,run,time_times_m,speed_over_that_of_light,part_of_an_electron",...Object.entries(alikeData.coast).flatMap(([k,q])=>q.rows.map(p=>["all_alike_speed",k,...p].join(","))));
  rows.push("charge_of_a_whole_turn,over_how_wide_a_stretch,waves_more,level",...wholeData.sharp.map(q=>["charge_of_a_whole_turn",...q].join(",")),"charge_of_a_part,how_far_the_dials_go_round,waves_more",...wholeData.part.map(q=>["charge_of_a_part",...q].join(",")),"whole_turn_or_hole_after_a_push,kind,which_part,push,energy_brought,at_rest,left,times_round",...[...wholeData.pushes,...wholeData.hard.map(q=>({kind:"turn",...q}))].map(q=>["whole_turn_or_hole_after_a_push",q.kind,q.way,q.push,q.brings,q.rest,q.left,q.turns].join(",")),"two_whole_turns,how_far_apart,alike_weigh,alike_waves,opposite_weigh,opposite_waves,alike_if_two_waves_could_share_a_place",...wholeData.gaps.map(q=>["two_whole_turns",q.gap,q.alike.weighs,q.alike.waves,q.other.weighs,q.other.waves,q.shared].join(",")),"whole_turn_other_rules,pull,firm,lean,slips_away,weighs,level,waves_more",...wholeData.others.map(q=>["whole_turn_other_rules",q.pull,q.firm,q.lean,q.gone?1:0,q.weighs??"",q.level??"",q.charge??""].join(",")),"ball_that_turns_over,size,level,radius,charge,"+wholeData.ball.reach.map(v=>"sea_with_reach_"+v).join(","),...wholeData.ball.rows.map(q=>["ball_that_turns_over",q.size,q.level,q.radius,q.whole,...q.sea].join(",")));
  rows.push("aether_rings,kind,let_go_at,mean_weight,rate_next_to_twice_the_mean,swing_early,swing_half_way,swing_late",...chimeData.lets.map(q=>["aether_rings",...q.map(v=>v??"")].join(",")),"aether_answers,pushed_at_next_to_twice_the_weight,in_the_aether,in_a_cold_metal",...chimeData.curves.aether.map((v,i)=>["aether_answers",chimeData.set.rates[i],v,chimeData.curves.metal[i]].join(",")),"hold_goes_with_weight,thing,weight_GeV,ATLAS,down,up,CMS,down,up",...chimeData.set.read.hold.map(q=>["hold_goes_with_weight",...q.flat()].join(",")),"longer_range_ring,coupling,cutoff_GeV,scalar_GeV,electron_excess",...reachData.set.fractions.flatMap((f,i)=>reachData.set.cuts.map((c,j)=>["longer_range_ring",f,c,reachData.fixed[i].scalar[j],reachData.fixed[i].excess[j]].join(","))),...reachData.set.cuts.map((c,j)=>["longer_range_ring","electric",c,reachData.electric.scalar[j],reachData.electric.excess[j]].join(",")));
  rows.push("two_change_places,places_changed,left_one_turned,held_just_after,held_at_rest,wave",...swapData.moves.map(q=>["two_change_places",...q].join(",")),"two_electrons,charge_of_the_nucleus,spins_alike_eV,spins_opposite_eV,one_taken_out_eV",...Object.entries(swapData.levels).map(([z,q])=>["two_electrons",z,...q].join(",")),"two_electrons_apart,state,distance,how_often",...Object.entries(swapData.gaps).flatMap(([k,q])=>q.map((v,i)=>["two_electrons_apart",k,(i/10).toFixed(1),v].join(","))),"pull_one_out,electrons,read_eV,if_all_shared_eV",...swapData.out.map((v,i)=>["pull_one_out",i+1,swapData.set.read.out[i],v].join(",")));
  rows.push("a_wall_twists_light,turns,how_thick,radians,comes_through",...wallData.light.map(q=>["a_wall_twists_light",...q].join(",")),"in_a_magnet,rung,field,charge_on_each_line",...wallData.rungs.map(q=>["in_a_magnet",...q].join(",")),"how_sharp,width,charge_on_each_line,nearest_energy",...wallData.walls.map(q=>["how_sharp",...q].join(",")),"a_ring,how_thin,field_through,its_own_lines,one_line_weighs,small_enough_for_a_whole_line,which_weighs",...wallData.ring.map(q=>["a_ring",...q].join(",")),"tipped_in_a_magnet,pairs,lines_apart,one_over_the_strength,kinds,weight_as_power_of_ten_eV,if_none_line_up",...Object.entries(wallData.tip).flatMap(([k,q])=>q.map(r=>["tipped_in_a_magnet",k,...r].join(","))));
  rows.push("light_hit,sharpness_GeV2,share_from,share_to,found,error,other_error",...flashData.set.read.held.flatMap(([s,q])=>q.map(r=>["light_hit",s,...r].join(","))),"light_hit_worked_out,share,"+flashData.set.read.held.map(q=>"sharpness_"+q[0]).join(","),...flashData.set.shares.map((u,i)=>["light_hit_worked_out",u,...flashData.real.map(q=>q[i])].join(",")),"pairs_by_width,width_next_to_hbar_over_mc,pairs_each_step",...flashData.size.map(q=>["pairs_by_width",...q].join(",")));
  rows.push("whole_turns_alone,shape,turns,electrons,positrons,energy",...Object.entries(sameData.alone).flatMap(([k,q])=>q.map((r,i)=>["whole_turns_alone",k,i+1,...r].join(","))),"flash,swing,electrons,positrons,energy",...sameData.flashes.map(q=>["flash",...q].join(",")),"turns_that_follow_each_other,shape,turns,electrons,positrons",...Object.entries(sameData.trains).flatMap(([k,q])=>q.map(r=>["turns_that_follow_each_other",k,...r].join(","))),"in_a_chip,turns,first_electron,second,third,hole",...sameData.chip.map((q,i)=>["in_a_chip",i+1,...q].join(",")),["in_a_chip","to and fro",...sameData.swing].join(","),"two_whole_turns_on_a_row,apart,cost,cost_counted_in_the_sea",...sameData.pair.map(q=>["two_whole_turns_on_a_row",...q].join(",")),"light_in_an_electron,half_width_next_to_the_row,ripples,part_of_the_energy",...sameData.held.map(q=>["light_in_an_electron",...q].join(",")));
  rows.push("weight_for_pull,pull,weight",...weightData.edge.map(q=>["weight_for_pull",...q].join(",")),"weight_for_a_far_pull,above_the_edge,log_of_finest_over_weight",...weightData.far.map(q=>["weight_for_a_far_pull",...q].join(",")),"needed_next_to_the_edge,thing,pull",...Object.entries(weightData.need).map(q=>["needed_next_to_the_edge",...q].join(",")),"cost_of_an_electron,sticks,pull,nothing_left_out,as_a_weight",...weightData.few.map(q=>["cost_of_an_electron",...q].join(",")),"flight,speed,speed_worked_out,runs_ahead",...weightData.flights.map(q=>["flight",...q].join(",")),"flemings_shell,thing,radius_fm,energy_MeV,weight_MeV",...weightData.shells.map(q=>["flemings_shell",...q].join(",")));
  rows.push("beyond_their_share,protons,distance,in_proportion,charge_gathered_beyond",...Object.entries(leanData.clouds).flatMap(([z,[e,m]])=>leanData.see.map((r,i)=>["beyond_their_share",z,r,e[i],m[i]].join(","))),"muon_line,metal,line,point_eV,size,in_proportion,beyond",...leanData.lines.map(q=>["muon_line",...q].join(",")),"muon_reading,protons,share_read,error,share_worked_out",...leanData.shares.map(q=>["muon_reading",...q].join(",")),"innermost_place,protons,energy",...leanData.dive.map(q=>["innermost_place",...q].join(",")),"torn_out,field,chance_worked_out,chance_in_the_long_run",...leanData.torn.map(q=>["torn_out",...q].join(",")));
  rows.push("springiness_of_space,finest_length,electrons,light,all,with_flemings_heavy_family",...strengthData.lengths.map((d,i)=>["springiness_of_space",d,...["electrons","light","all","both"].map(k=>strengthData.sums[k][i])].join(",")),"counted,energy_GeV,rate,error",...strengthData.rates.map(q=>["counted",...q].join(",")),"a_pair_in_a_field,how,time,field,strayed",...["sudden","gentle"].flatMap(k=>strengthData[k].map(q=>["a_pair_in_a_field",k,...q].join(","))),"counted_and_added_up,waves,length,counted,added_up",...strengthData.box.flatMap(([n,q])=>q.map(p=>["counted_and_added_up",n,...p].join(","))),"seen_from_close_by,momentum_MeV,electrons,light,all",...strengthData.near.map(q=>["seen_from_close_by",...q].join(",")),"its_own_field,counted_from,empty_aether,full_aether",...strengthData.own.map(q=>["its_own_field",...q].join(",")));
  rows.push("trembling,waves,width,time,x,y,z,fits_onto_itself",...["free","still"].flatMap(k=>beatData[k].flatMap(r=>r.rows.map(q=>["trembling",r.above?"only_above_zero":"half_and_half",r.wide,...q].join(",")))),"charge_round_a_spot,distance,how_much_is_nearer,how_fast_it_seems_to_run",...beatData.sea.rows.map(q=>["charge_round_a_spot",...q].join(",")),"charge_in_a_partly_full_sea,full_up_to,distance,how_much_is_nearer",...beatData.sea.filled.flatMap(([k,q])=>q.map(p=>["charge_in_a_partly_full_sea",k,...p].join(","))),"a_lump_in_a_collision,kick,what_it_gives_back",...beatData.lumps.rows.map(q=>["a_lump_in_a_collision",...q].join(",")),"magnetic_moment_anomaly,piece,value",...["first","electron","other","heavy","rest","read"].map(k=>["magnetic_moment_anomaly",k,momentData[k]].join(",")));
  rows.push("flat_loop,which_way,time,left,on_the_loop,where",...Object.entries(railData.flat.runs).flatMap(([k,q])=>q.map(p=>["flat_loop",k,...p].join(","))),"line_in_space,which_way,time,left,on_the_line,where,how_close_together",...["along","against","step"].flatMap(k=>railData.films[k].rows.map(p=>["line_in_space",k,...p].join(","))),"waves_on_a_ring,radius,rounds,energy",...railData.rounds.flatMap(([R,q])=>q.map(p=>["waves_on_a_ring",R,...p].join(","))),"plain_sums,which,limit,least_of_a_free_wave,radius,weighs,wave",...["loop","ball"].flatMap(k=>railData.plain[k].flatMap(q=>q.rows.map(p=>["plain_sums",k,q.limit,q.least,...p].join(",")))),"loop_in_the_sea,radius,flat,calm,wave,cloud,moment,"+railData.set.reach.map(v=>"sea_with_reach_"+v).join(","),...[...railData.hold,...railData.shapes].map(q=>["loop_in_the_sea",q.size,q.flat,q.calm,q.wave,q.radius,q.moment,...q.sea].join(",")));
  rows.push("polarises_the_aether,film,"+polariseData.set.rows.join(","),...Object.entries(polariseData.films).flatMap(([k,r])=>r.rows.map(q=>["polarises_the_aether",k,...q].join(","))),"wave_in_its_own_hole,how_strongly_wave_and_pairs_act,how_firmly_pairs_agree,charge_next_to_an_electrons,energy,rate,g,radius_in_pm,energy_of_two_in_one_hole_next_to_two_apart,lasts_until,energy_left_then",...[...polariseData.lines,...polariseData.strong].map(q=>["wave_in_its_own_hole",q.pull,q.firm,q.charge,q.energy,q.rate,q.g,q.pm,q.two??"",q.lasts??"",q.left??""].join(",")),"wave_after_a_push,run,which_part,push,how_strongly_wave_and_pairs_act,how_firmly_pairs_agree,places_across,box,step_in_time,energy_of_the_push_in_keV,part_left,spin,speed",...[["at_rest",polariseData.rest],...polariseData.pushes.map(q=>["push",q]),...polariseData.checks.map(q=>["check_"+q.name,q])].map(([k,q])=>["wave_after_a_push",k,q.way,q.push,q.pull,q.firm,q.n,q.box,q.dt,q.brings,q.count,q.spin,q.speed].join(",")),"weak_branch,firm,pull,g,radius_pm,floor_pm,binding_eV,clock_pct,echo,shared_eV",...looseData.fits.map(q=>["weak_branch",q.firm,q.pull,q.g,q.radius,q.floor,q.binding,q.clock,q.echo,q.shared].join(",")),"weak_branch_pulse,time,radius_pm,inside_100,lost_eV",...looseData.pulse.rows.map(r=>["weak_branch_pulse",...r].join(",")));
  const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([rows.join("\n")+"\n"],{type:"text/csv"}));a.download="trapped-light.csv";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
 };
 ringSetup();turnSetup();move.setup();story.setup();live.setup();williamson.setup();slow.setup();make.setup();push.setup();atom.setup();two.setup();glass.setup();fall.setup();fatio.setup();sorts.setup();onward.setup();galileo.setup();breeze.setup();headwind.setup();whirl.setup();mirrored.setup();young.setup();twinned.setup();rowland.setup();belted.setup();larmor.setup();hogs.setup();knotted.setup();carousel.setup();nucleus.setup();halves.setup();sledge.setup();couple.setup();rivals.setup();topples.setup();likes.setup();polar.setup();wholes.setup();rails.setup();beats.setup();strengths.setup();leans.setup();heavies.setup();sames.setup();glints.setup();walls.setup();swaps.setup();chimes.setup();quantaSetup();reseed();readBall();$("Holds").children[0].click();$("Launch").children[0].click();buttons();
 $("Seek").value=0;
 const calm=()=>matchMedia("(prefers-reduced-motion:reduce)").matches;
 function init(view){
  // A link may name a part of a view too: "pairs/mix"
  const [name,part]=(view||"").split("/"),i=names.indexOf(name);
  if(part&&i>=0){active=true;if(i!==mode||$("View_"+name).hidden)setMode(i);if(name==="move")move.show(part);else if(name==="live")live.show(part);else if(name==="williamson")williamson.show(part);else if(name==="slow")slow.show(part);else if(name==="make")make.show(part);else if(name==="push")push.show(part);else if(name==="atom")atom.show(part);else if(name==="two")two.show(part);else if(name==="glass")glass.show(part);else if(name==="fall")fall.show(part);else if(name==="shade")fatio.show(part);else if(name==="kinds")sorts.show(part);else if(name==="pass")onward.show(part);else if(name==="drop")galileo.show(part);else if(name==="wind")breeze.show(part);else if(name==="drag")headwind.show(part);else if(name==="spin")whirl.show(part);else if(name==="casimir")mirrored.show(part);else if(name==="slits")young.show(part);else if(name==="twins")twinned.show(part);else if(name==="current")rowland.show(part);else if(name==="belt")belted.show(part);else if(name==="twist")larmor.show(part);else if(name==="hedgehog")hogs.show(part);else if(name==="knots")knotted.show(part);else if(name==="keep")carousel.show(part);else if(name==="nuclei")nucleus.show(part);else if(name==="both")halves.show(part);else if(name==="along")sledge.show(part);else if(name==="meet")couple.show(part);else if(name==="apart")rivals.show(part);else if(name==="topple")topples.show(part);else if(name==="alike")likes.show(part);else if(name==="polarise")polar.show(part);else if(name==="whole")wholes.show(part);else if(name==="loop")rails.show(part);else if(name==="beat")beats.show(part);else if(name==="strength")strengths.show(part);else if(name==="lean")leans.show(part);else if(name==="weight")heavies.show(part);else if(name==="same")sames.show(part);else if(name==="flash")glints.show(part);else if(name==="wall")walls.show(part);else if(name==="swap")swaps.show(part);else if(name==="chime")chimes.show(part);else document.getElementById("ball_"+part)?.scrollIntoView();if(calm())pause();return}
  if(!active){active=true;setMode(i<0?10:i);if([0,4,6,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,28,29,30,31,32,34,35,36,37,43].includes(mode)&&!calm())toggle()}
  else if(i>=0&&i!==mode)setMode(i)
 }
 if(!document.getElementById("pages")){
  const open=()=>{const view=location.hash.startsWith("#ball/")?location.hash.slice(6):"story";init(view==="live"&&mode===11?"live/one":view)};open();window.addEventListener("hashchange",open)
 }
 new ResizeObserver(render).observe(root);
 matchMedia("(prefers-color-scheme: dark)").addEventListener("change",render);
 document.addEventListener("visibilitychange",()=>{if(document.hidden)pause()});
 return {pause,draw(view){init(view);render()}}
})();
