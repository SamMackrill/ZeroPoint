// The proposed curve and the free simulation use independent coordinates and clocks.
const doubleLoop=(()=>{
 const recordings=/*LOOP_PATHS*/;
 const $=id=>document.getElementById(id);
 const first="#51e4d7",second="#ffbc6e",violet="#c7a4ff",ink="#f6fcff",sub="#abc6d7";
 const pi=Math.PI,tau=2*pi,deg=180/pi,N=1024;
 const {sin,cos,hypot,abs,min,max}=Math;
 const clamp=(x,lo,hi)=>min(hi,max(lo,x));
 const mix=(p,q,t)=>p.map((v,i)=>v+(q[i]-v)*t);
 const offset=(p,t,v)=>p.map((a,i)=>a+t*v[i]);
 const cross=([x,y,z],[a,b,c])=>[y*c-z*b,z*a-x*c,x*b-y*a];
 const group=(id,index)=>Array.from($(id).children).forEach((b,i)=>b.setAttribute("aria-pressed",String(index===i)));
 const onSelect=(id,fn)=>Array.from($(id).children).forEach((b,i)=>b.onclick=()=>fn(i));
 const text=(id,s)=>{if($(id).textContent!==s)$(id).textContent=s};
 const fmt=a=>(abs(a)<.05?"0":a.toFixed(1).replace(/\.0$/,"").replace("-","−"))+"°";
 const home=[.62,.53];
 let [yaw,elevation]=home, fraction=0, comparing=false, drawing=0, previous=0;
 let beta,arc,route,clip,trajectory,guide,backdrop;
 const root=$("loopLab"),screen=$("loopCanvas"),sample=$("measuredCanvas"),slice=$("sliceCanvas");
 const range=$("loopRange"),run=$("loopRun");
 $("loopHead").hidden=!$("pages");

 // Same (2,1) example as geometry.build_torus_curve. Work in major radii
 // for the camera, then rescale each member of a family to one wavelength.
 function point(phi,psi,b=beta,A=1){
  const r=A*(1+b*cos(psi));
  return [r*cos(phi),r*sin(phi),A*b*sin(psi)]
 }
 function distances(b){
  const s=[0],speed=u=>hypot(2*(1+b*cos(u)),b);
  for(let j=1;j<=N;j++)s.push(s[j-1]+(speed((j-1)*tau/N)+speed(j*tau/N))*pi/N);
  return s
 }
 function model(){
  beta=Number($("loopBeta").value)/100;
  guide=$("loopGuide").value;
  text("loopBetaOut",Math.round(beta*100)+"%");
  arc=distances(beta);
  route=arc.map((s,i)=>point(2*tau*i/N,tau*i/N));
  backdrop=null
 }
 function bracket(length,target,value){
  let i=0,k=length-1;
  while(k-i>1){
   const mid=(k+i)>>1;
   if(value(mid)<=target)i=mid;else k=mid
  }
  return [i,clamp((target-value(i))/(value(k)-value(i)),0,1)]
 }
 function parameter(f){
  if(f===0||f===.5||f===1)return f*tau;
  const [j,t]=bracket(arc.length,arc[N]*f,i=>arc[i]);
  return (j+t)*tau/N
 }
 // k = +1 with the inward sign at the start. These vectors are the suite's
 // illustrative transverse seed on the reference, never a measured E or B.
 function frame(u,f){
  const r=1+beta*cos(u),a=cos(2*u),b=sin(2*u),c=cos(u),d=sin(u);
  const normal=[c*a,c*b,d],len=hypot(2*r,beta);
  const tangent=[-beta*d*a-2*r*b,-beta*d*b+2*r*a,beta*c].map(x=>x/len);
  const m=cross(tangent,normal),chi=tau*f+pi;
  const E=normal.map((v,i)=>v*cos(chi)+m[i]*sin(chi));
  return {E,B:cross(tangent,E)}
 }
 function context(canvas){
  const w=canvas.clientWidth,h=canvas.clientHeight,d=min(2,window.devicePixelRatio||1);
  if(canvas.width!==Math.round(w*d)||canvas.height!==Math.round(h*d)){
   canvas.width=Math.round(w*d);canvas.height=Math.round(h*d)
  }
  const g=canvas.getContext("2d");
  g.setTransform(d,0,0,d,0,0);g.clearRect(0,0,w,h);
  g.lineCap=g.lineJoin="round";
  return [g,w,h]
 }
 function camera(w,h,scale,origin=0){
  const a=cos(yaw),b=sin(yaw),c=cos(elevation),d=sin(elevation);
  return ([x,y,z])=>{
   const v=a*y-b*x;
   return [w/2+scale*(a*x+b*y),h/2-3-scale*(d*v+c*(z-origin)),d*(z-origin)-c*v]
  }
 }
 const series=(n,fn)=>Array.from({length:n+1},(_,i)=>fn(tau*i/n,i));
 function stroke(g,pts,color,width=1,fill=false){
  g.beginPath();g.moveTo(pts[0][0],pts[0][1]);
  for(let i=1;i<pts.length;i++)g.lineTo(pts[i][0],pts[i][1]);
  if(fill){g.closePath();g.fillStyle=color;g.fill()}
  else{g.lineWidth=width;g.strokeStyle=color;g.stroke()}
 }
 function dot(g,p,r,fill,ring=null,width=1){
  g.beginPath();g.arc(p[0],p[1],r,0,tau);
  if(fill){g.fillStyle=fill;g.fill()}
  if(ring){g.strokeStyle=ring;g.lineWidth=width;g.stroke()}
 }
 function marker(g,p,color,r=5){
  const glow=g.createRadialGradient(p[0],p[1],0,p[0],p[1],r*4);
  glow.addColorStop(0,color+"da");glow.addColorStop(1,color+"00");
  dot(g,p,r*4,glow);dot(g,p,r+3,"#081a29",color,1.7);dot(g,p,r,ink)
 }
 function label(g,s,[x,y],color=ink,align="center",size=12){
  g.font="600 "+size+'px "Segoe UI",system-ui,sans-serif';
  g.textAlign=align;g.textBaseline="middle";g.lineJoin="round";
  g.strokeStyle="#091b2ae8";g.lineWidth=3;g.strokeText(s,x,y);
  g.fillStyle=color;g.fillText(s,x,y)
 }
 function arrow(g,p,q,colour,size=6){
  const dx=q[0]-p[0],dy=q[1]-p[1],n=hypot(dx,dy);
  if(n<1)return;
  const a=dx*size/n,b=dy*size/n;
  const end=[q[0]+a,q[1]+b],left=[q[0]-a-.79*b,q[1]-b+.79*a],right=[q[0]-a+.79*b,q[1]-b-.79*a];
  stroke(g,[left,end,right,left],"#0a1c30",2.4);
  stroke(g,[left,end,right],colour,0,true)
 }
 function axis(g,P,half,z=0){
  const bottom=P([0,0,z-half]),top=P([0,0,z+half]);
  if(hypot(bottom[0]-top[0],bottom[1]-top[1])<28){
   dot(g,top,5,null,"#91bbcc");dot(g,top,1.7,"#91bbcc");return
  }
  g.setLineDash([4,5]);stroke(g,[bottom,top],"#9cbccc88",1);g.setLineDash([]);
  arrow(g,bottom,top,"#9cbccc",3.5);
  label(g,"z",[top[0]+12,top[1]],sub,"center",11)
 }
 // Orthographic projection of the surface and its latitude/longitude lines.
 function surface(g,P){
  const rows=series(48,u=>series(108,v=>P(point(v,u))));
  for(let i=0;i<48;i++){
   const a=rows[i],b=rows[i+1],light=sin((i+.5)*tau/48);
   const shade="rgba(92,179,219,"+(.066+.054*light)+")";
   stroke(g,[...a,...b.slice().reverse()],shade,0,true)
  }
  for(let i=0;i<48;i+=3)stroke(g,rows[i],"#80c5e335",.85);
  for(let i=0;i<108;i+=3)stroke(g,rows.map(row=>row[i]),"#89c8e63f",.85)
 }
 function nested(g,P){
  // A phase offset turns an entire orbit about z. The smaller surfaces
  // are nested inside the selected one, with the same total path length.
  for(const factor of [.24,.54,.78,1]){
   const b=beta*factor,A=arc[N]/distances(b)[N];
   for(let j=0;j<6;j++){
    if(factor===1&&j===0)continue;
    const curve=series(240,u=>P(point(2*u+j*tau/6,u,b,A)));
    stroke(g,curve,factor===1?"#a6d7e95e":"#87c6e32e",1.05)
   }
  }
 }
 function ribbon(g,P){
  const sides=route.map((p,i)=>{
   const {B}=frame(tau*i/N,arc[i]/arc[N]),radius=min(.125,beta*.62);
   return [P(offset(p,-radius,B)),P(offset(p,radius,B))]
  });
  for(let i=0;i<N;i+=4){
   const [a,b]=sides[i],[c,d]=sides[i+4],color=i<N/2?first:second;
   stroke(g,[a,b,d,c],color+"39",0,true)
  }
  for(const side of [0,1])stroke(g,sides.map(r=>r[side]),"#dbf3ff93",1.15)
 }
 function orbit(g,P,w,scale){
  const pts=route.map(P),width=clamp(w*.012,4.6,8);
  // Separate rims keep the join between adjacent spans continuous.
  const rims=[-1,1].map(sign=>pts.map(([x,y],i)=>{
   const a=pts[(i+N-1)%N],b=pts[(i+1)%N],dx=b[0]-a[0],dy=b[1]-a[1];
   const f=sign*(width/2+.65)/max(.001,hypot(dx,dy));
   return [x-dy*f,y+dx*f]
  }));
  // Draw short spans back to front so each projected crossing is unambiguous.
  const spans=[];
  for(let i=0;i<N;i+=4)spans.push({i,z:pts[i+2][2]});
  spans.sort((a,b)=>a.z-b.z);
  for(const {i,z} of spans){
   const rgb=i<N/2?[81,228,215]:[255,188,110],part=pts.slice(i,i+5);
   const lit=clamp(.86+.22*z,.54,1);
   for(const rim of rims)stroke(g,rim.slice(i,i+5),"#061322",2);
   stroke(g,part,"rgb("+rgb.map(v=>Math.round(v*lit)).join(",")+")",width)
  }
  stroke(g,pts,"#ffffff36",width*.34);
  for(const i of [128,374,690,888]){
   const p=pts[i-4],q=pts[i];
   if(hypot(p[0]-q[0],p[1]-q[1])>scale*.02)arrow(g,p,q,i<N/2?first:second,width*1.1)
  }
 }
 function base(g,w,h,P,scale){
  const key=[w,h,screen.width,screen.height,yaw,elevation,beta,guide].join();
  if(backdrop?.key!==key){
   const layer=document.createElement("canvas");
   layer.width=screen.width;layer.height=screen.height;
   const bg=layer.getContext("2d");
   bg.setTransform(g.getTransform());bg.lineCap=bg.lineJoin="round";
   const limit=(h-80)/2/scale;
   axis(bg,P,min(1.12,limit/max(.05,cos(elevation))));
   if(guide==="torus")surface(bg,P);
   if(guide==="family")nested(bg,P);
   if(guide==="ribbon")ribbon(bg,P);
   orbit(bg,P,w,scale);
   landmarks(bg,P,w,h);
   backdrop={key,layer}
  }
  g.save();g.resetTransform();g.drawImage(backdrop.layer,0,0);g.restore()
 }
 function landmarks(g,P,w,h){
  // Find short leaders in empty space, including in top and edge-on views.
  const line=route.filter((_,i)=>i%4===0).map(P),placed=[];
  for(const [p,name,dir,color] of [[line[0],"0° / 720°",1,first],[line[N/8],"360°",-1,second]]){
   const half=dir===1?29:17,sign=p[0]<w/2?-1:1;
   let best=Infinity,x,y;
   for(const r of [29,39,52,67])for(let i=0;i<16;i++){
    const a=i*tau/16,X=p[0]+sign*dir*r*cos(a),Y=p[1]+dir*r*sin(a);
    if(X<half+4||X>w-half-4||Y<42||Y>h-44||hypot(max(abs(X-p[0])-half,0),max(abs(Y-p[1])-8,0))<18)continue;
    let score=r-5*cos(a)-4*sin(a);
    for(const [u,v] of line)if(abs(u-X)<half+8&&abs(v-Y)<15)score+=8;
    for(const [u,v] of placed)if(abs(u-X)<55&&abs(v-Y)<21)score+=500;
    if(score<best){best=score;x=X;y=Y}
   }
   if(!Number.isFinite(best)){x=w/2;y=h/2+dir*24}
   const end=[x+clamp(p[0]-x,-half,half),y+clamp(p[1]-y,-8,8)];
   placed.push([x,y]);
   stroke(g,[p,end],"#c3dceec9",1.1);
   dot(g,p,4.2,"#091b2a",ink,1.7);
   label(g,name,[x,y],color,"center",w<370?11:12)
  }
 }
 function reference(u){
  const [g,w,h]=context(screen);
  if(!w||!h)return;
  const scale=min(w*.431/(1+beta),(h-89)*.475/(abs(sin(elevation))+beta));
  const P=camera(w,h,scale);
  base(g,w,h,P,scale);
  const phi=u*2,dotPoint=point(phi,u),head=P(dotPoint),color=u<=pi?first:second;
  if(guide==="torus"){
   const section=series(88,v=>P(point(phi,v)));
   stroke(g,section,"#a3e8fa17",0,true);stroke(g,section,"#c0e6f29c",1.15);
   const center=P(point(phi,0,0));
   stroke(g,[center,head],"#d2f3fbd5",1.25);dot(g,center,2.7,"#c0e6f2")
  }
  if(guide==="ribbon"){
   const {E,B}=frame(u,fraction);
   for(const [v,s,c] of [[E,"E","#ff98ab"],[B,"B","#9dbfff"]]){
    const q=P(offset(dotPoint,.37,v)),dx=q[0]-head[0],dy=q[1]-head[1];
    const len=hypot(dx,dy);
    if(len>10){
     stroke(g,[head,q],"#081829",4.6);stroke(g,[head,q],c,2.3);arrow(g,head,q,c,4.6)
    }
    label(g,s,[clamp(q[0]+dx*13/max(len,1),10,w-10),clamp(q[1]+dy*13/max(len,1),42,h-41)],c)
   }
  }
  if(fraction>0){
   const tail=series(18,(_,i)=>{
    const a=parameter(max(0,fraction-(18-i)*.0014));return P(point(2*a,a))
   });
   stroke(g,tail,"#ffffff88",clamp(w*.003,1.4,2.5))
  }
  marker(g,head,color,w<375?4.5:5.5)
 }
 function sectionView(u){
  const [g,w,h]=context(slice);
  if(!w||!h)return;
  const small=w<175||h<138;
  const r=min((w-(small?80:96))*.5,h*.36),cx=w/2,cy=h/2;
  const pt=a=>[cx+r*cos(a),cy-r*sin(a)];
  const ring=series(128,pt);
  stroke(g,ring,"#17405676",0,true);
  g.setLineDash([3,4]);
  stroke(g,[pt(pi/2),pt(1.5*pi)],"#6c99b6aa");stroke(g,[pt(0),pt(pi)],"#6c99b6aa");
  g.setLineDash([]);
  stroke(g,ring.slice(0,65),first,2.5);stroke(g,ring.slice(64),second,2.5);
  arrow(g,pt(1.47),pt(pi/2),first,4);arrow(g,pt(4.61),pt(pi*1.5),second,4);
  dot(g,pt(pi),3.6,"#092034",ink,1.4);dot(g,pt(0),3.6,"#092034",ink,1.4);
  const head=pt(u);
  stroke(g,[[cx,cy],head],ink,1.35);dot(g,[cx,cy],2.8,ink);
  marker(g,head,u<=pi?first:second,4);
  label(g,"Inner",[cx-r-11,cy],sub,"right",small?10:11);
  label(g,"Outer",[cx+r+11,cy],sub,"left",small?10:11)
 }

 // Use recorded solver times, including their small rounding to Yee steps.
 // Accumulate atan2 increments about the actual z axis before projection.
 function stepAngle(p,q){return Math.atan2(p[0]*q[1]-p[1]*q[0],p[0]*q[0]+p[1]*q[1])}
 function prepareClip(){
  clip=recordings[run.value];
  let angle=0;
  const start=clip.points[0][0],duration=clip.points.at(-1)[0]-start;
  trajectory=clip.points.map(([t,x,y,z],i,points)=>{
   const xyz=[x,y,z];
   if(i)angle+=stepAngle(points[i-1].slice(1),xyz);
   return {f:(t-start)/duration,t,xyz,angle}
  });
  text("loopPeak","Jump to peak · "+fmt(360*clip.peak));
  text("loopMeta","Marker "+(clip.marker+1)+" of "+clip.markers+" · "+clip.resolved+" resolved at this start · phase "+
   (clip.cohort+1)+" of "+clip.starts+" · "+(clip.current==="faces"?"grid faces":"centred current")+
   " · "+clip.steps+" steps · "+start.toFixed(3)+"–"+(start+duration).toFixed(3)+" T₀")
 }
 function currentPoint(){
  const [i,f]=bracket(trajectory.length,fraction,j=>trajectory[j].f);
  const a=trajectory[i],b=trajectory[i+1],xyz=mix(a.xyz,b.xyz,f);
  return {i,t:a.t+(b.t-a.t)*f,xyz,angle:a.angle+stepAngle(a.xyz,xyz)}
 }
 function measured(p){
  const [g,w,h]=context(sample);
  if(!w||!h)return;
  const path=trajectory.map(d=>d.xyz);
  const radius=max(...path.map(([x,y])=>hypot(x,y)));
  const low=min(...path.map(q=>q[2])),high=max(...path.map(q=>q[2])),z=(low+high)/2;
  const scale=min(w*.405/radius,(h-96)*.46/(radius*abs(sin(elevation))+(high-low)*.5*abs(cos(elevation))));
  const P=camera(w,h,scale,z),center=P([0,0,z]),outer=(a,r=radius)=>P([r*cos(a),r*sin(a),z]);
  axis(g,P,min(radius,(h-97)/2/scale/max(.05,cos(elevation))),z);
  for(const f of [.25,.5,.75,1])stroke(g,series(120,a=>outer(a,f*radius)),f===1?"#98c4df80":"#98c4df36");
  for(let i=0;i<12;i++)stroke(g,[center,outer(tau*i/12)],"#98c4df2e");
  const a0=Math.atan2(path[0][1],path[0][0]);
  stroke(g,[center,...series(90,a=>outer(a0+p.angle*a/tau))],violet+"23",0,true);
  stroke(g,[center,outer(a0)],"#b0c8d7bb",1.5);
  stroke(g,[center,outer(a0+p.angle)],violet,1.5);
  const pts=path.map(P),head=P(p.xyz);
  g.setLineDash([2,4]);stroke(g,[pts[0],P([path[0][0],path[0][1],z])],"#c6d7ea");
  stroke(g,[head,P([p.xyz[0],p.xyz[1],z])],violet);
  g.setLineDash([]);
  stroke(g,pts,"#081726",6);stroke(g,pts,"#846db2",3);
  stroke(g,[...pts.slice(0,p.i+1),head],violet,4.5);
  dot(g,pts[0],4,"#0a182a",ink,1.5);
  label(g,"Start",[clamp(pts[0][0],24,w-24),clamp(pts[0][1]+(pts[0][1]>h/2?20:-20),45,h-46)],sub,"center",11);
  marker(g,head,violet);
  text("measuredAngle",fmt(p.angle*deg));
  text("measuredTime",p.t.toFixed(2)+" T₀")
 }

 const plot=$("loopPlot"),left=42,right=16;
 function trend(p,u){
  const [g,w,h]=context(plot);
  // Resolve light-dark() using rendered CSS properties before painting.
  const style=getComputedStyle($("loopTrend"));
  const axisColor=getComputedStyle($("loopFinding")).color;
  const sea=getComputedStyle(root.querySelector("#loopTrend .core")).color;
  const lilac=getComputedStyle(root.querySelector("#loopTrend .ref")).color;
  const X=f=>left+(w-left-right)*f,Y=a=>12+(h-39)*(720-a)/900;
  g.textBaseline="middle";g.font="11px "+style.getPropertyValue("--mono");
  g.textAlign="right";g.fillStyle=axisColor;
  for(const a of [720,360,0,-180]){
   stroke(g,[[left,Y(a)],[w-right,Y(a)]],a===0?axisColor:style.borderTopColor);
   g.fillText(fmt(a),left-7,Y(a))
  }
  g.textAlign="center";
  for(let i=0;i<=4;i++)g.fillText(i*25+"%",X(i/4),h-10);
  stroke(g,arc.map((s,i)=>[X(s/arc[N]),Y(720*i/N)]),sea,2.2);
  stroke(g,trajectory.map(pt=>[X(pt.f),Y(pt.angle*deg)]),lilac,2.2);
  const x=X(fraction);
  g.setLineDash([3,4]);stroke(g,[[x,8],[x,h-23]],axisColor);g.setLineDash([]);
  dot(g,[x,Y(u*2*deg)],4,sea);
  dot(g,[x,Y(p.angle*deg)],4,lilac)
 }
 function scrub(e){
  const rect=plot.getBoundingClientRect();
  seek(clamp((e.clientX-rect.left-left)/(rect.width-left-right),0,1))
 }
 plot.onpointerdown=e=>{plot.setPointerCapture(e.pointerId);scrub(e)};
 plot.onpointermove=e=>{if(plot.hasPointerCapture(e.pointerId))scrub(e)};
 $("loopPeak").onclick=()=>seek(trajectory.reduce((a,b)=>abs(b.angle)>abs(a.angle)?b:a).f);
 const names={control:"No bonds",retained:"Open pairs · 0.08",active:"Open pairs · 0.02",native:"Open edges · 0.08",
              equal:"Open edges · matched energy",angle:"Orientation · 0.045",strong:"Orientation · 0.20"};
 const runs=Object.entries(recordings).sort((a,b)=>b[1].peak-a[1].peak);
 for(const [key,r] of runs)run.add(new Option(names[key.replace(/\d+$/,"")]+" · "+r.n+"³",key));
 const overlay={
  torus:"",
  bare:"",
  family:"The faint lines trace other possible loops on nested surfaces. Each has the same total length.",
  ribbon:"The ribbon spans the magnetic direction B. The electric direction E points inward at the start. Both arrows show the reference field along the path."
 };
 function describe(){
  let caption;
  if(fraction===0)caption="Start on the outside. Follow the white dot through two turns around the axis and one around the tube.";
  else if(fraction<.5)caption="First turn. The dot passes over the top of the tube towards the inner rim.";
  else if(fraction===.5)caption="At 360° the dot is back at the same angle around the axis. It has crossed from the outer rim to the inner rim.";
  else if(fraction<1)caption="Second turn. The dot passes underneath the tube and heads back towards the outer rim.";
  else caption="At 720° the dot returns to its starting point with the same direction. The two colours form one closed path.";
  text("loopCaption",caption);
  const note=overlay[guide];
  $("loopOverlay").hidden=!note;text("loopOverlay",note);
  if(!comparing){
   text("loopFinding","The proposed path closes by construction. Across "+runs.length+
    " simulated runs, the furthest a resolved energy marker turned in a late cycle was "+fmt(360*runs[0][1].peak)+". Choose Compare run to see it.");
  }else{
   const end=trajectory.at(-1);
   text("loopFinding","The marker moved up to "+fmt(360*clip.peak)+" from its starting angle. Its final signed displacement was "+
    fmt(end.angle*deg)+". The core still held "+(clip.retained*100).toFixed(2)+"% of launch energy at "+
    clip.end+" T₀. Both views follow one cycle, with each path scaled to fit.")
  }
 }
 function draw(){
  if(root.hidden||!screen.clientWidth)return;
  const u=parameter(fraction);
  reference(u);
  if(comparing){
   const p=currentPoint();
   measured(p);trend(p,u)
  }else sectionView(u);
  text("axisAngle",fmt(2*u*deg));text("tubeAngle",fmt(u*deg));
  range.value=Math.round(1000*fraction);
  range.setAttribute("aria-valuetext",Math.round(fraction*100)+"% of a cycle, "+fmt(2*u*deg)+" around the reference axis");
  group("loopStops",[0,.5,1].indexOf(fraction));
  describe()
 }
 function pause(){
  cancelAnimationFrame(drawing);drawing=0;
  text("loopPlay",fraction===1?"↻ Replay":"▶ Play")
 }
 function seek(f){fraction=f;pause();draw()}
 function animate(now){
  fraction=min(1,fraction+(now-previous)*Number($("loopSpeed").value)/10000);
  previous=now;draw();
  if(fraction===1)pause();else drawing=requestAnimationFrame(animate)
 }
 $("loopPlay").onclick=()=>{
  if(drawing){pause();return}
  if(fraction===1)fraction=0;
  previous=performance.now();drawing=requestAnimationFrame(animate);
  text("loopPlay","Ⅱ Pause")
 };
 function mode(show){
  pause();comparing=show;
  group("loopMode",Number(show));
  $("loopDisplay").classList.toggle("comparing",show);
  $("loopSlice").hidden=show;
  for(const id of ["loopMeasured","loopRunRow","loopTrend","loopMeta","loopExports"])$(id).hidden=!show;
  draw()
 }
 function compare(key){
  if(!recordings[key])return;
  run.value=key;prepareClip();fraction=1;mode(true)
 }
 $("loopCSV").onclick=()=>{
  const rows=[["run","phase","current","steps","marker","time_T0","x_lambda0","y_lambda0","z_lambda0","turns"]];
  for(const p of trajectory)rows.push([run.value,clip.cohort+1,clip.current,clip.steps,clip.marker+1,p.t,...p.xyz,p.angle/tau]);
  const url=URL.createObjectURL(new Blob([rows.map(r=>r.join(",")).join("\r\n")],{type:"text/csv"}));
  const a=document.createElement("a");a.href=url;a.download=run.value+"-peak-path.csv";a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000)
 };
 run.onchange=()=>{pause();prepareClip();draw()};
 range.oninput=()=>seek(Number(range.value)/1000);
 $("loopBeta").oninput=$("loopGuide").onchange=()=>{model();draw()};
 onSelect("loopMode",i=>mode(i===1));
 onSelect("loopStops",i=>seek(i/2));
 function rotate(a,b,index=-1){
  yaw=a;elevation=clamp(b,-pi/2,pi/2);
  group("loopViews",index);draw()
 }
 onSelect("loopViews",i=>{
  const [a,b]=[home,[0,pi/2],[0,0]][i];
  rotate(a,b,i)
 });
 for(const canvas of [screen,sample]){
  let drag;
  canvas.onpointerdown=e=>{
   drag=[e.clientX,e.clientY,yaw,elevation];canvas.setPointerCapture(e.pointerId)
  };
  canvas.onlostpointercapture=()=>drag=null;
  canvas.onpointermove=e=>{
   if(drag)rotate(drag[2]-(e.clientX-drag[0])*.011,drag[3]+(e.clientY-drag[1])*.011)
  };
  canvas.onkeydown=e=>{
   const delta={ArrowUp:[0,1],ArrowDown:[0,-1],ArrowLeft:[1,0],ArrowRight:[-1,0]}[e.key];
   if(delta){e.preventDefault();rotate(yaw+delta[0]*.12,elevation+delta[1]*.12)}
  }
 }
 document.addEventListener("visibilitychange",()=>{if(document.hidden)pause()});
 matchMedia("(prefers-color-scheme: dark)").addEventListener("change",draw);
 new ResizeObserver(draw).observe(screen);
 model();prepareClip();group("loopViews",0);mode(false);
 return {pause,draw,compare}
})();
