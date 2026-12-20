// The event, ideal waves and solver recordings each have their own units and clock.
const creationLab=(()=>{
 const db=/*COLLISIONS*/;
 const markerData=/*MARKER_PATHS*/;
 const $=id=>document.getElementById(id);
 const ui=$("creationLab"),scene=$("colScene"),slider=$("colRange"),phys=collisionPhysics;
 const {sin,cos,sqrt,hypot,abs,min,max,PI}=Math,turn=2*PI;
 const A="#56e3db",B="#b39aff",minus="#6ad8ff",plus="#ffb566",white="#f4fcff",faint="#acc8db";
 const modes=["event","wave","trial","follow","marker"],times=[1,.125,0,1,1];
 let mode=0,raf=0,tick=0,helicity=true;
 const clamp=(v,a=0,b=1)=>max(a,min(b,v));
 const set=(id,s)=>{if($(id).textContent!==s)$(id).textContent=s};
 const input=id=>Number($(id).value);
 const signed=(v,d=2)=>(abs(v)<.5*10**(-d)?0:v).toFixed(d).replace("-","−");
 const pc=(f,d=2)=>f>0&&100*f<.5*10**(-d)?"<"+(10**(-d)).toFixed(d)+"%":signed(100*f,d)+"%";
 const segment=(id,i)=>Array.from($(id).children).forEach((b,j)=>b.setAttribute("aria-pressed",String(i===j)));
 const buttons=(id,fn)=>Array.from($(id).children).forEach((b,i)=>b.onclick=()=>fn(i));
 const scaleLabel=(id,value)=>{
  set(id+"Out",value);$(id).setAttribute("aria-valuetext",value)
 };
 const colors=()=>{
  const s=getComputedStyle(ui);
  const css=name=>{scene.style.color="var(--"+name+")";const c=getComputedStyle(scene).color;scene.style.color="";return c};
  return {sea:css("sea"),lilac:css("lilac"),amber:css("amber"),blue:css("blue"),sub:css("sub"),line:css("line"),ink:s.color}
 };
 let theme=colors();
 if($("pages"))ui.hidden=true;

 function canvas(el){
  const w=el.clientWidth,h=el.clientHeight,d=min(2,window.devicePixelRatio||1);
  if(el.width!==Math.round(w*d)||el.height!==Math.round(h*d)){
   el.width=Math.round(w*d);el.height=Math.round(h*d)
  }
  const g=el.getContext("2d");
  g.setTransform(d,0,0,d,0,0);g.clearRect(0,0,w,h);
  g.lineJoin=g.lineCap="round";
  return [g,w,h]
 }
 const seq=(n,fn)=>Array.from({length:n+1},(_,i)=>fn(i/n,i));
 function path(g,points,color,width=1,fill=false){
  g.beginPath();g.moveTo(...points[0]);
  for(let i=1;i<points.length;i++)g.lineTo(...points[i]);
  if(fill){g.fillStyle=color;g.closePath();g.fill()}
  else{g.strokeStyle=color;g.lineWidth=width;g.stroke()}
 }
 function circle(g,[x,y],r,color,fill=true,width=1){
  g.beginPath();g.arc(x,y,r,0,turn);
  if(fill){g.fillStyle=color;g.fill()}else{g.lineWidth=width;g.strokeStyle=color;g.stroke()}
 }
 function glow(g,[x,y],r,c){
  const grad=g.createRadialGradient(x,y,0,x,y,r);
  grad.addColorStop(0,c+"d9");grad.addColorStop(.24,c+"5c");grad.addColorStop(1,c+"00");
  circle(g,[x,y],r,grad)
 }
 function arrow(g,a,b,c,r=4,width=1.35){
  const x=b[0]-a[0],y=b[1]-a[1],d=hypot(x,y);
  if(d<1)return;
  const dx=x/d,dy=y/d;
  r=min(r,d*.45);
  const end=[b[0]-dx*r*1.45,b[1]-dy*r*1.45];
  path(g,[a,end],c,width);
  path(g,[b,[end[0]-dy*r,end[1]+dx*r],[end[0]+dy*r,end[1]-dx*r]],c,0,true)
 }
 function label(g,s,[x,y],c=white,size=12,align="center",halo=true){
  g.font=(halo?"600 ":"")+size+'px "Segoe UI",system-ui,sans-serif';
  g.textAlign=align;g.textBaseline="middle";
  if(halo){g.strokeStyle="#081b2af2";g.lineWidth=3;g.strokeText(s,x,y)}
  g.fillStyle=c;g.fillText(s,x,y)
 }
 function frameInfo(title,clock,key,scale){
  set("colTitle",title);set("colTime",clock);set("colLegend",key);set("colScale",scale)
 }
 function dash(g,a,b,c){
  g.setLineDash([3,5]);path(g,[a,b],c);g.setLineDash([])
 }

 // The track centres follow p/E in lab coordinates. Helices and loop icons are
 // schematic, sized in screen pixels, and never used as field-solver seeds.
 function photon(g,p,dir,color,scale,energy,time,ghost){
  const size=clamp(scale*.38,42,88),r=clamp(size*.21,8,16);
  const k=turn*clamp(energy/270,1.4,5.8);
  g.save();g.translate(...p);g.rotate(Math.atan2(-dir[1],dir[0]));
  if(!ghost)glow(g,[0,0],size*.58,color);
  const pts=seq(100,f=>{
   const u=f-.5,a=k*f-turn*time,env=r*Math.exp(-7*u*u);
   return [(u*size+.29*env*cos(a)),env*sin(a)]
  });
  g.globalAlpha=ghost?.52:1;
  path(g,pts,color+"30",6);path(g,pts,color,1.9);
  path(g,[[-size*.52,0],[size*.53,0]],color+"9c",1.1);
  arrow(g,[size*.32,0],[size*.65,0],color,4.2,1.6);
  if(!ghost)circle(g,[0,0],2.7,white);
  g.restore()
 }
 function torus(g,center,dir,sense,color,size,progress){
  const r=size*.74,b=.35;
  const view=(phi,u)=>{
   const d=r*(1+b*cos(u)),a=phi-.52;
   return [d*cos(a),-.54*d*sin(a)-r*b*.84*sin(u)]
  };
  g.save();g.translate(...center);
  // Both axes point the same way in this diagram. The paths run in opposite senses.
  g.rotate(Math.atan2(-dir[1],dir[0])+PI*.5);
  glow(g,[0,0],r*1.65,color);
  for(let j=0;j<12;j++){
   const a=j*turn/12;
   path(g,seq(70,f=>view(turn*f,a)),color+"45",.8);
   path(g,seq(36,f=>view(a,turn*f)),color+"3e",.8)
  }
  const tip=turn*progress;
  const point=u=>view(2*sense*u,u);
  const full=seq(160,t=>point(turn*t));
  path(g,full,color+"66",1.6);
  if(progress>.005){
   const pts=seq(144,t=>point(tip*t));
   path(g,pts,"#071728",3.7);path(g,pts,color,2.25);
   for(const u of [.76,3.95])if(u<tip)arrow(g,point(u-.23),point(u),white,3);
   const p=point(tip);glow(g,p,7,color);circle(g,p,2,white)
  }
  g.restore()
 }
 function crossSection(w){
  const [g,width,height]=canvas($("pairSection"));
  const right=max(2400,Math.ceil((w+40)/500)*500);
  const X=x=>9+x*(width-25)/right,Y=y=>height-22-y*(height-37)/180,bottom=Y(0);
  const pts=seq(220,t=>[X(t*right),Y(phys.crossSection(t*right))]);
  g.globalAlpha=.08;path(g,[[X(0),bottom],...pts,[X(right),bottom]],theme.sea,0,true);g.globalAlpha=1;
  path(g,[[X(0),bottom],[X(right),bottom]],theme.line);
  dash(g,[X(phys.threshold),10],[X(phys.threshold),bottom],theme.sub);
  path(g,pts,theme.sea,2);
  const x=X(w),y=Y(phys.crossSection(w));
  path(g,[[x,y],[x,bottom]],theme.amber,1.2);
  circle(g,[x,y],4.2,theme.amber);
  label(g,"0",[X(0),height-9],theme.sub,10,"center",false);
  label(g,"1.022",[X(phys.threshold),height-9],theme.sub,10,"center",false);
  label(g,(right/1000).toFixed(1)+" MeV",[width-2,height-9],theme.sub,10,"right",false);
  label(g,"threshold",[X(phys.threshold)-5,12],theme.sub,10,"right",false)
 }
 const presets={head:[720,720,180,90],cross:[720,720,90,90],rest:[phys.mass,phys.mass,180,90],
                below:[400,400,180,90],unequal:[1250,470,145,65]};
 const parameters=["photonA","photonB","beamAngle","pairScatter"];
 let event;
 const showCurl=()=>event.state==="open"&&$("pairModel").value==="loop";
 const meeting=.34,separation=.66;
 function updateEvent(){
  const args=parameters.map(input);
  event=phys.event(...args);
  for(const [i,id] of parameters.entries())scaleLabel(id,i<2?Math.round(args[i])+" keV":args[i]+"°");
  const {w,state,speed,sigma,outgoing}=event,open=state==="open";
  set("pairEnergy",(w/1000).toFixed(3));
  $("pairMass").classList.toggle("low",!open);
  set("pairGate",open?"Above threshold · pair allowed":state==="threshold"?"Threshold · no separation in CM":"Below threshold · pair forbidden");
  set("pairBalanceName",state==="below"?"Shortfall":"CM kinetic energy");
  set("pairBalance",(abs(w-phys.threshold)/1000).toFixed(3)+" MeV");
  set("pairVelocity",speed==null?"—":speed.toFixed(3)+" c");
  set("pairArea",sigma.toFixed(2)+" mb");
  const pass=$("pairModel").value==="pass";
  $("pairScatter").disabled=!open||pass;
  set("pairHypothesis",!open?"The threshold applies to the energy in the centre-of-momentum frame. Changing the beam angle changes how much is available.":
    pass?"Pair production is one possible channel. This example lets the photons pass through each other.":
   $("pairModel").value==="loop"?"Breit–Wheeler pair creation uses one photon from each beam. The tracks conserve energy and momentum. The enlarged loops illustrate Williamson’s proposed internal structure.":
    "The tracks show one allowed pair event. The exit angle is chosen for this illustration.");
  $("pairAudit").hidden=!open||pass;
  if(open){
   const [a,b]=outgoing;
   set("pairAudit","Lab kinetic energies · electron "+(a[0]-phys.mass).toFixed(2)+" keV · positron "+
     (b[0]-phys.mass).toFixed(2)+" keV. Total energy including both rest masses "+(a[0]+b[0]).toFixed(2)+" keV.")
  }
  stopLabels()
 }
 // Illustrated in momentum space, as in Williamson (2015) Fig. 2. Each
 // mirrored path makes two azimuthal turns and closes after one tube turn.
 function proposedCurl(g,w,h,progress){
  const cx=w/2,cy=h/2,r=min(w*.155,(h-82)/4.64),u=2*turn*progress;
  const incoming=min(w*.32,r*2.7);
  for(let k=0;k<2;k++){
   const s=k?1:-1,c=k?plus:minus,source=k?B:A;
   const lead=seq(100,t=>{
    const a=turn*(t*2.3-progress*.4),env=sin(PI*t)*r*.19;
    return [cx+s*(1-t)*incoming+env*.36*cos(a),cy+env*sin(a)]
   });
   path(g,lead,source+"44",5);path(g,lead,source,1.55);
   arrow(g,lead[73],lead[80],source,3.7);
   label(g,k?"γ B":"γ A",[cx+s*incoming,cy-17],source,12);
   const p=[cx,cy+s*1.15*r];
   glow(g,p,r*1.16,c);
   const onLoop=a=>{
    const rad=r*(1+.15*cos(a/2));
    return [p[0]+.83*rad*sin(a)+.19*r*sin(a/2),p[1]-s*rad*cos(a)]
   };
   path(g,seq(200,t=>onLoop(turn*2*t)),c+"54",1.4);
   if(progress>0){
    const trace=seq(192,t=>onLoop(u*t));
    path(g,trace,c+"32",6);path(g,trace,c,2.2);
    for(const a of [1.2,3.7,7.8,10.8])if(u>=a)arrow(g,onLoop(a-.18),onLoop(a),white,4);
    const tip=onLoop(u);glow(g,tip,11,c);circle(g,tip,2.8,white)
   }
   circle(g,p,2,white);
   const size=w<410?11:13;
   label(g,k?"− p-vot":"+ p-vot",[cx+r*1.25,p[1]-8],c,size,"left");
   label(g,k?"positron e⁺":"electron e⁻",[cx+r*1.25,p[1]+9],faint,size-1,"left")
  }
  frameInfo("Williamson’s proposal",Math.round(720*progress)+"° / 720°","Momentum-space sketch","Illustration");
  set("colCaption",progress<.02?
    "In the centre-of-momentum frame the photons approach head-on. Williamson proposes that the overlapping field divides into two opposite concentrations.":
    progress<.5?"Trace the two bright tips. In the proposed mechanism, each field curls in the opposite sense around its own centre.":
    progress<1?"The first turn brings each tip to the inside. A second turn returns it to the starting point.":
    "Both tips have completed 720°. These opposite double loops are the proposed outcome. The 3D tests check what the freely evolving fields actually do.")
 }
 function eventScene(){
  const [g,w,h]=canvas(scene);
  const {state,incoming,outgoing}=event;
  const option=$("pairModel").value,allowed=state==="open",pair=allowed&&option!=="pass",loops=pair&&option==="loop";
  const f=times[0],parallel=input("beamAngle")===0;
  if(loops&&f>=meeting&&f<=separation){
   proposedCurl(g,w,h,(f-meeting)/(separation-meeting));crossSection(event.w);return
  }
  const t=loops?(f<meeting?f/meeting-1:(f-separation)/(1-separation)):f*2-1;
  const v=([energy,x,y])=>[x/energy,y/energy],sources=incoming.map(v);
  const end=pair?outgoing.map(v):sources;
  const cx=w/2,cy=h/2,origin=[cx,cy],small=w<380;
  const all=[...sources,...end],size=clamp(min(w*.09,h*.108),22,48);
  const unit=min((w*.5-37)/max(.03,...all.map(a=>abs(a[0]))),(h*.5-58)/max(.03,...all.map(a=>abs(a[1]))));
  const xy=(d,u,i=0)=>[cx+unit*u*d[0]+(parallel?(2*i-1)*w*.16:0),cy-unit*u*d[1]];
  for(let r=1;r<=3;r++)circle(g,origin,unit*r/3,"#89d3eb15",false);
  for(let i=0;i<16;i++){
   const a=i*turn/16,c=cos(a),s=sin(a);
   path(g,[[cx+unit*c*.97,cy+unit*s*.97],[cx+unit*c,cy+unit*s]],"#87d8ed30")
  }
  for(let i=0;i<2;i++){
   const d=sources[i],color=i?B:A;
   const start=xy(d,-1,i),hit=xy(d,0,i);
   dash(g,start,hit,color+"94");
   const collinear=!parallel&&end.some(a=>{
    const len=hypot(...a);
    return len>0&&(d[0]*a[0]+d[1]*a[1])/len<-.80
   });
   if(t<0){
    photon(g,xy(d,t,i),d,color,unit,incoming[i][0],t,false)
   }else if(!collinear)photon(g,xy(d,-.69,i),d,color,unit,incoming[i][0],0,true);
   const labelPos=xy(d,-.73,i);
   labelPos[1]=clamp(labelPos[1]+(d[1]>.24?-1:1)*abs(d[0])*(small?24:29),44,h-38);
   labelPos[0]=clamp(labelPos[0]+(i?1:-1)*d[1]*(parallel?22:49),48,w-48);
   if(t>=0&&collinear){
    labelPos[0]=i?w-56:56;labelPos[1]=h-53
   }
   label(g,"γ "+(i?"B":"A")+" · "+Math.round(incoming[i][0])+" keV",labelPos,color,small?10:11)
  }
  if(!parallel){
   glow(g,origin,13+32*Math.exp(-90*t*t),white);circle(g,origin,3.2,white);
   circle(g,origin,8+20*Math.exp(-64*t*t),"#cbe3ff92",false)
  }
  if(t>0){
   const heads=end.map((d,i)=>xy(d,t,i)),gap=hypot(heads[0][0]-heads[1][0],heads[0][1]-heads[1][1]);
   for(let i=0;i<2;i++){
    const d=end[i],p=heads[i];
    if(!pair){
     dash(g,xy(d,0,i),xy(d,1,i),(i?B:A)+"79");
     photon(g,p,d,i?B:A,unit,incoming[i][0],t,false);
     continue
    }
    const color=i?plus:minus,dist=hypot(p[0]-cx,p[1]-cy);
    const r=loops?min(size,dist*.55,gap*.32):6;
    const n=hypot(...d)||1;
    const dx=d[0]/n,dy=-d[1]/n;
    path(g,[origin,p],color+"72",1.6);
    if(dist>22)arrow(g,xy(d,t*.18),xy(d,t*.46),color,3.7);
    if(loops&&r>3)torus(g,p,d,i?-1:1,color,r,1);
    else {glow(g,p,17,color);circle(g,p,5,color);circle(g,p,2,white)}
    if(t>.12){
     const side=abs(dx)<.68?(i?-1:1):0;
     const x=clamp(p[0]+side*(r+12),27,w-27);
     const y=clamp(p[1]+(side?0:(i?1:-1)*(r+14)),45,h-38);
     label(g,i?"e⁺":"e⁻",[x,y],color,small?15:17,side>0?"left":side<0?"right":"center")
    }
   }
  }
  frameInfo(pair?"γ + γ   →   e⁻ + e⁺":"γ + γ   →   γ + γ",parallel?"Parallel":t<-.035?"Approaching":t<.035?"Contact":pair?"Separating":"Transmission",
    loops?"Proposed double loops":pair?"One allowed outcome":"No conversion",input("beamAngle")+"° beam angle");
  set("colCaption",parallel?"Parallel photons have no centre-of-momentum energy available for a pair.":
    state==="below"?"The photons can cross, but their combined momentum leaves too little energy to make both rest masses.":
    state==="threshold"?"At threshold both particles would be at rest in the CM frame. The cross section is zero, so the photons continue.":
    !pair?"Even above threshold a pair need not form. Both photons keep their original energy and direction.":
    t<-.035?"Two photons approach at light speed. The beam angle sets how much energy can become mass.":
    t<.035?"The photons meet. If conversion occurs, energy and momentum pass to two particles of equal mass and opposite charge.":
    "One possible outcome. The electron and positron leave with "+(outgoing[0][0]-phys.mass).toFixed(1)+" and "+
     (outgoing[1][0]-phys.mass).toFixed(1)+" keV of kinetic energy in the lab frame.");
  crossSection(event.w)
 }

 // The probe is an end-on view of the two vectors at exactly the same point.
 // The side view separates the axes for clarity when the fields are parallel.
 const waveLeft=w=>clamp(w*.16,55,86);
 function waveScene(){
  const [g,w,h]=canvas(scene),phase=input("wavePhase"),r=input("waveRatio")/100;
  const t=times[1],z=input("waveZ")/100;
  const at=x=>phys.waves(x,t,helicity,phase,r),probe=at(z);
  const net=helicity?probe.dot:0,mean=helicity?abs(net):4*r/(PI*(1+r*r));
  scaleLabel("waveZ",signed(z)+" λ");scaleLabel("wavePhase",phase+"°");scaleLabel("waveRatio",r.toFixed(2));
  set("waveNet",signed(net,3));set("waveLocal",mean.toFixed(3));set("waveFlux",signed(probe.flow,3));
  set("waveProbe",signed(probe.dot,3));
  set("waveFinding",r===0?"Only A remains. Its electric and magnetic fields are perpendicular. Energy moves along +z at c.":
    helicity?"The two vectors turn together along z. Their dot product oscillates in time, with the same value all along the beam.":
    "The local alignment alternates along z. Positive and negative bands cancel in the average even as the fields rotate in time.");
  set("colCaption",r===1?"Equal waves carry equal energy in opposite directions. The net flow is zero everywhere. Move the probe to compare E and cB at one point.":
    (r<1?"A is stronger.":"B is stronger.")+" The net energy flow points along "+(r<1?"+z":"−z")+". Try equal amplitudes to cancel the flow.");
  frameInfo("Two waves  ·  A →   ← B",t.toFixed(3)+" T","One wavelength along z","Probe "+signed(z)+" λ");
  const left=waveLeft(w),right=w-28,X=x=>left+(x+.5)*(right-left);
  const bottom=h-43,y0=bottom-.092*h,top=y0-.092*h,base=38;
  const ht=(top-base-9)/2,amp=ht*.19,n=w<430?16:24;
  const curves=seq(128,f=>at(f-.5));
  dash(g,[X(z),base],[X(z),bottom+2],"#ffffff8f");
  for(const [key,j,c] of [["E",0,A],["B",1,plus]]){
   const y=base+ht*(.5+j),cx=left*.47,radius=left*.34;
   const origin=x=>[X(x),y];
   const project=(x,[a,b])=>[X(x)-b*amp*.48,y-amp*a+amp*b*.25];
   const pos=([a,b])=>[cx+a*radius*.40,y-b*radius*.40];
   circle(g,[cx,y],radius,c+"16");circle(g,[cx,y],radius,c+"73",false);
   path(g,[[cx-radius,y],[cx+radius,y]],c+"40");path(g,[[cx,y-radius],[cx,y+radius]],c+"40");
   const p=pos(probe[key]);
   arrow(g,[cx,y],p,c,4,2);circle(g,[cx,y],1.7,c);
   label(g,key==="E"?"E":"cB",[cx,y+radius+9],c,11);
   path(g,[origin(-.5),origin(.5)],"#bce7f053");
   path(g,curves.map((wave,i)=>project(i/128-.5,wave[key])),c+"8f",1.45);
   for(let i=0;i<=n;i++){
    const x=i/n-.5;
    arrow(g,origin(x),project(x,at(x)[key]),c+"bf",2.5,1.1)
   }
   const tip=project(z,probe[key]);
   circle(g,origin(z),2.5,white);glow(g,tip,9,c);
   arrow(g,origin(z),tip,white,3.6,2.3);circle(g,tip,2,c)
  }
  const Y=v=>y0-(bottom-y0)*v;
  for(const k of [-1,0,1]){
   path(g,[[left,Y(k)],[right,Y(k)]],k===0?"#dbe9fa70":"#dbe9fa1e");
   if(k)label(g,k>0?"+1":"−1",[right+5,Y(k)],faint,10,"left")
  }
  label(g,"E · B / u",[left*.48,y0],white,w<380?10:12);
  for(const [sign,color] of [[1,A],[-1,plus]]){
   const pts=curves.map((wave,i)=>[X(i/128-.5),Y(sign*max(0,sign*wave.dot))]);
   path(g,[[left,y0],...pts,[right,y0]],color+"33",0,true)
  }
  path(g,curves.map((wave,i)=>[X(i/128-.5),Y(wave.dot)]),white,1.65);
  circle(g,[X(z),Y(probe.dot)],4.5,probe.dot>=0?A:plus);
  circle(g,[X(z),Y(probe.dot)],4.5,white,false)
 }


 // Replays only. All readouts use 3D integrals, never the quantised maps.
 const column=Object.fromEntries(db.columns.map((name,i)=>[name,i]));
 const followCol=Object.fromEntries(db.followColumns.map((name,i)=>[name,i]));
 const names={vacuum:"Vacuum",linear:"Linear dipoles",weak:"Low drive",soft:"High drive",renew:"Renewal",
              soft48:"High drive",soft80:"High drive",soft96:"High drive",wide:"Wider box",
              phase90:"High · 90°",phase180:"High · 180°","phase-90":"High · −90°"};
 const figures={
  region:[["region","Together"],["apart","Solo sum"],["dipoles","In dipoles"]],
  dot:[["dot","Net E · B"],["abs_dot","Unsigned"]],
  residual:[["residual","Field difference"]],
  turn:[["turn_minus","z < 0"],["turn_plus","z > 0"]],
  weaker:[["weaker","Weaker box"],["solo_weaker","Solo benchmark"]],
  local:[["net1","Box 1"],["net2","Box 2"]],
  gross:[["gross1","Box 1"],["gross2","Box 2"]],
  angles:[["a","Box 1"],["b","Box 2"]],
  target:[["a","Box 1"],["b","Box 2"]]
 };
 const last=run=>run.rows.at(-1),peak=(run,key)=>max(...run.rows.map(r=>abs(r[column[key]])));
 const norm=v=>v===0?"0":v<.0001?v.toExponential(2):v.toFixed(4);
 let trial,key,bytes,voxels,overlapIndex,endTime,selection=0,chart;
 let shortPeak=null;
 const maps=document.createElement("canvas");
 maps.width=maps.height=db.size;
 const pixels=maps.getContext("2d"),grid=pixels.createImageData(db.size,db.size);
 const palettes=[
  [[8,26,44],[16,53,97],[14,136,153],[70,226,205],[255,219,124],[255,255,226]],
  [[8,26,44],[20,74,99],[23,157,167],[86,227,219],[217,255,248]],
  [[8,26,44],[109,55,66],[209,90,52],[255,181,102],[255,245,196]],
  [[8,26,44],[45,47,100],[121,83,185],[217,154,251],[255,242,201]]
 ].map(colors=>seq(127,f=>{
  const p=f*(colors.length-1),j=min(Math.floor(p),colors.length-2);
  return colors[j].map((a,i)=>Math.round(a+(colors[j+1][i]-a)*(p-j)))
 }));
 function chartSeries(){
  const metric=$(modes[mode]+"Metric").value,rows=trial.rows;
  const cols=mode===4?{a:1,b:2}:mode===3?followCol:column;
  const late=metric==="lateEnergy"||metric==="latePair";
  // All four extended recordings share the oscillator-limited time step.
  const series=late?Object.entries(db.follow).map(([id,run])=>[
   metric==="lateEnergy"?"region":"weaker",
   run.config.n+"³ "+(run.config.same_helicity?"same":"opposite"),id
  ]):figures[metric];
  const start=late?8:0,first=late?rows.findIndex(row=>row[0]>=start):0;
  const rate=["turn","local","gross"].includes(metric);
  const format=mode===4?x=>signed(x,0)+"°":late?x=>pc(x,1):metric==="region"||metric==="weaker"?x=>pc(x,0):rate?x=>signed(x,3):x=>signed(x,2);
  const lines=series.map(([field,,id])=>(id?db.follow[id].rows:rows).slice(first).map(row=>row[cols[field]]));
  let extent=max(...lines.flat().map(abs),1e-8);
  if(metric==="region")extent=max(1,Math.ceil(extent*10)/10);
  // Keep linear roundoff pinned to zero when changing medium.
  if(metric==="residual"||metric==="dot")extent=max(1,Math.ceil(extent*10)/10);
  if(metric==="weaker")extent=max(.30,Math.ceil(extent*10)/10);
  if(mode===4)extent=metric==="target"?720:Math.ceil(extent);
  if(late)extent=Math.ceil(extent*100)/100;
  const low=mode===4||metric==="turn"||metric==="local"||metric==="dot"?-extent:0;
  const boxes=mode===4||metric==="local"||metric==="gross";
  chart={format,lines,extent,low,start,first,boxes,highlight:late?series.findIndex(item=>item[2]===key):0};
  $("trialLegend").classList.toggle("boxes",boxes);
  $("trialLegend").replaceChildren(...series.map(([,name,id])=>{
   const el=document.createElement("span"),bar=document.createElement("i");
   if(id===key)el.setAttribute("aria-current","true");
   bar.className="cSwatch";el.append(bar,name);return el
  }));
  if(rate)$("trialLegend").append("per T₀")
 }
 const plotLeft=62;
 function plot(i){
  const {extent,low,format,lines,start,first,highlight}=chart;
  const [g,w,h]=canvas($("trialPlot")),right=w-16;
  const X=t=>plotLeft+(right-plotLeft)*(t-start)/(endTime-start),Y=y=>12+(h-39)*(extent-y)/(extent-low);
  for(const value of [low,(low+extent)/2,extent]){
   path(g,[[plotLeft,Y(value)],[right,Y(value)]],value===0?theme.sub:theme.line);
   label(g,format(value),[plotLeft-7,Y(value)],theme.sub,10,"right",false)
  }
  for(let j=0;j<=4;j++){
   const t=start+j*(endTime-start)/4,x=X(t);
   const name=mode===4?["0","¼","½","¾","1"][j]:String(Math.round(t));
   label(g,name+(j===4?" T₀":""),[x,h-11],theme.sub,11,"center",false)
  }
  const x=X(trial.rows[i][0]),hit=X(mode===4?markerPeakTime:mode===3?8:trial.rows[overlapIndex][0]);
  dash(g,[hit,12],[hit,h-27],theme.sub);
  if(i>=first)path(g,[[x,9],[x,h-26]],theme.sub,1.2);
  const hues=chart.boxes?[theme.blue,theme.amber]:[theme.sea,theme.lilac,theme.amber,theme.blue];
  for(let k=lines.length-1;k>=0;k--){
   const pts=lines[k].map((v,j)=>[X(trial.rows[first+j][0]),Y(v)]);
   path(g,pts,hues[k],k===highlight?2.2:1.5);
   if(i>=first)circle(g,pts[i-first],k===highlight?3.7:3,hues[k])
  }
 }
 function compareTable(){
  const tbody=$("trialRows");tbody.replaceChildren();
  for(const [id,run] of Object.entries(db.runs)){
   const name=id.split("_")[0],cfg=run.config,row=document.createElement("tr");
   row.setAttribute("aria-current",String(id===key));
   const cell=value=>{const e=document.createElement("td");e.append(value);row.append(e)};
   if(run.movie){
    const pick=document.createElement("button");
    pick.textContent=names[name];
    pick.onclick=()=>{
     $("trialSource").value=cfg.packet_phase_deg?"soft":name;
     $("trialPhase").value=cfg.packet_phase_deg;
     setHand(cfg.same_helicity);prepare();
     $("trialControls").scrollIntoView({block:"start"})
    };
    cell(pick)
   }else cell(names[name]);
   cell(cfg.same_helicity?"Same":"Opposite");cell(cfg.n+"³");cell(norm(peak(run,"residual")));
   for(const field of ["region","apart","dipoles"])cell(pc(last(run)[column[field]]));
   tbody.append(row)
  }
  const suffix=helicity?"_same":"_opposite";
  const subset=["soft48","soft","soft80","soft96"].map(name=>db.runs[name+suffix]).filter(Boolean);
  const wide=db.runs["wide"+suffix];
  const phases=["soft","phase90","phase180","phase-90"].map(name=>last(db.runs[name+suffix])[column.region]);
  set("trialPhaseRange","Changing only the phase of B on the 64³ high-drive grid gives "+pc(min(...phases))+" to "+
    pc(max(...phases))+" remaining at 8 T₀ for "+(helicity?"matching":"opposite")+" helicities.");
  set("trialConvergence","High drive, zero phase, "+(helicity?"same":"opposite")+" helicity. Energy remaining changes with grid size. "+
   subset.map(r=>r.config.n+"³ → "+pc(last(r)[column.region])).join(" · ")+
   (wide?". Moving the absorber outward at the 64³ spacing gives "+pc(last(wide)[column.region]):"")+
   ". Treat late energy as grid dependent.")
 }
 function selectedKey(){
  let name=$(modes[mode]+"Source").value;
  if(name==="soft"&&input("trialPhase"))name="phase"+input("trialPhase");
  return name+(helicity?"_same":"_opposite")
 }
 function setupTrial(){
  const cfg=trial.config,rows=trial.rows;
  $("trialPhase").hidden=$("trialSource").value!=="soft";
  overlapIndex=rows.reduce((best,r,i)=>r[column.overlap]>rows[best][column.overlap]?i:best,0);
  const t=rows[overlapIndex][0]/endTime;
  if(shortPeak===null||abs(times[2]-shortPeak)<.002)times[2]=t;
  shortPeak=t;
  set("trialConfig",cfg.n+"³  ·  A = "+cfg.amplitude+"  ·  s = "+cfg.share+"  ·  ζ = "+cfg.zeta+
    "  ·  "+(cfg.rule==="none"?"no renewal":"4 groups, renewal")+"  ·  B "+cfg.packet_phase_deg+"°");
  const err=max(trial.error,...trial.solo.map(s=>s.delta_U));
  set("trialAudit","Largest energy balance error across the three runs "+pc(err,4)+". At the end, the absorber has removed "+
   pc(trial.absorbed)+" of the joint launch energy. Net renewal work "+pc(trial.work,4)+
   ". The dashed line in the plot marks the largest spatial overlap of the solo energy densities.");
  compareTable()
 }
 async function inflate(blob){
  const packed=Uint8Array.from(atob(blob),c=>c.charCodeAt(0));
  const raw=new Blob([packed]).stream().pipeThrough(new DecompressionStream("gzip"));
  return new Response(raw).arrayBuffer()
 }
 async function prepare(){
  pause();
  const ticket=++selection;
  const follow=mode===3;
  key=selectedKey();
  trial=(follow?db.follow:db.runs)[key];
  const rows=trial.rows,cfg=trial.config,end=last(trial),m=trial.movie;
  endTime=end[0];
  bytes=voxels=null;
  if(follow){
   set("trialConfig",cfg.n+"³  ·  A = 3  ·  s = 0.5  ·  ζ = 0.85  ·  no renewal  ·  B 0°");
   const err=max(trial.error,...trial.solo.map(s=>s.delta_U));
   set("followAudit","Largest energy balance error "+pc(err,4)+". The graph and CSV use all "+rows.length+
    " samples. The two maps and the readouts step through "+m.indices.length+" recorded frames.")
  }else setupTrial();
  chartSeries();
  $("trialStatus").hidden=false;set("trialStatus","Opening the field recording…");
  $("colPlay").disabled=true;draw();
  try{
   const [data,volume]=await Promise.all([inflate(m.blob),follow?inflate(trial.volume.blob):null]);
   const decoded=follow?new Uint8Array(data):new Int8Array(data);
   if(ticket!==selection)return;
   const length=follow?m.indices.length*2*(cfg.n/2)**2:rows.length*db.channels.length*db.size**2;
   if(decoded.length!==length)throw Error("Incomplete recording");
   if(follow){
    if(volume.byteLength!==m.indices.length*2*trial.volume.size**3)throw Error("Incomplete volume");
    voxels=new Uint8Array(volume)
   }
   bytes=decoded;
   $("trialStatus").hidden=true
  }catch(error){
   if(ticket!==selection)return;
   set("trialStatus","Map unavailable. Try a browser with gzip support. The graph and CSV still work.")
  }
  if(mode===2||mode===3){$("colPlay").disabled=false;draw()}
 }


 function drawMap(g,i,channel,x,y,d){
  const n=db.size,size=n*n,origin=i*size*db.channels.length;
  const offset=origin+channel*size,rgba=grid.data;
  const signedMap=channel===1||channel>=5,gain=input("trialGain");
  for(let j=0;j<size;j++){
   const q=bytes[offset+j];
   const color=palettes[signedMap?q>=0?1:2:channel===0?0:3][min(127,abs(q)*gain)];
   rgba[j*4]=color[0];rgba[j*4+1]=color[1];rgba[j*4+2]=color[2];rgba[j*4+3]=255
  }
  pixels.putImageData(grid,0,0);
  g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";
  g.drawImage(maps,x,y,d,d);
  g.lineWidth=1;g.strokeStyle="#88bad645";g.strokeRect(x,y,d,d);
  dash(g,[x,y+d/2],[x+d,y+d/2],"#a3c3d235");
  dash(g,[x+d/2,y],[x+d/2,y+d],"#a3c3d235");
  if(channel!==0)return;
  const cell=d/n;
  const value=q=>q*abs(q)/(127**2);
  // Both projected flux components were quantised using the same scale.
  for(let row=0;row<n;row+=2){
   for(let col=0;col<n;col+=2){
    const k=origin+row*n+col;
    let u=0,v=0;
    for(const j of [k,k+1,k+n,k+n+1]){
     u+=value(bytes[j+size*3]);v-=value(bytes[j+size*4])
    }
    const len=hypot(u,v);
    if(len<.024)continue;
    const scale=cell*(.54+1.25*sqrt(len/4))/(2*len),cx=x+(col+1)*cell,cy=y+(row+1)*cell;
    const a=[cx-u*scale,cy-v*scale],b=[cx+u*scale,cy+v*scale];
    g.globalAlpha=min(1,.18+1.9*sqrt(len));
    arrow(g,a,b,"#071729ba",min(3.5,cell*.37),2.5);
    arrow(g,a,b,"#f5fdffeb",min(2.6,cell*.28),1.2);g.globalAlpha=1
   }
  }
 }
 function trialScene(){
  const [g,w,h]=canvas(scene),rows=trial.rows;
  const i=frameIndex(),r=rows[i],map=$("trialMap").value;
  const spin=map==="spin",limit=w<420,energy=map==="energy",dot=map==="dot";
  const header={energy:"Energy & flow",dot:"Signed E · B",residual:"Field difference",spin:"Circulation about +z"};
  const keyLabel={energy:"Dim → bright  ·  arrows show flow",dot:"Teal +   ·   orange −",residual:"Joint − both solo fields",spin:"Teal ↺   ·   orange ↻"};
  frameInfo(header[map],r[0].toFixed(3)+" T₀",keyLabel[map],spin?"View from +z":"2.16 λ₀");
  if(bytes&&spin){
   const d=min((w-36)/2,h-139),y=(h-d)/2;
   for(let k=0;k<2;k++){
    const x=w/2+(k?7:-7-d);
    drawMap(g,i,5+k,x,y,d);
    label(g,k?"z > 0":"z < 0",[x+d/2,y-15],white);
    const rate=r[k?column.turn_plus:column.turn_minus];
    label(g,signed(rate,5)+" / T₀",[x+d/2,y+d+18],abs(rate)<5e-6?white:rate>0?A:plus,limit?11:13)
   }
  }else if(bytes){
   const d=min(w-51,h-76),x=(w-d)/2,y=(h-d)/2;
   drawMap(g,i,energy?0:dot?1:2,x,y,d);
   label(g,"+x",[x-6,y+6],faint,11,"right");
   label(g,"+z",[x+d+5,y+d/2],faint,11,"left");
   if(x>82){
    const a=x*.48,b=w-a;
    label(g,"A →",[a,y+d*.5],A);label(g,"← B",[b,y+d*.5],B);
    label(g,"from −z",[a,y+d*.5+18],faint,10);
    label(g,"from +z",[b,y+d*.5+18],faint,10)
   }
  }
  for(const [id,field] of [["Kept","region"],["EM","em"],["Dip","dipoles"],["Apart","apart"]])
   set("trial"+id,pc(r[column[field]]));
  set("trialNet",signed(r[column.dot],4));set("trialAbs",signed(r[column.abs_dot],4));
  set("trialDelta",norm(r[column.residual]));
  const linear=trial.config.zeta===0;
  set("trialFinding",linear?"The field difference peaks at "+norm(peak(trial,"residual"))+
   ". The joint fields agree with linear superposition to numerical precision.":
   "At 8 T₀ the cube holds "+pc(last(trial)[column.region])+" together and "+pc(last(trial)[column.apart])+
   " in the solo runs. "+pc(last(trial)[column.dipoles]/last(trial)[column.region],1)+
   " of what remains in the joint run is in dipoles."+
   (trial.config.rule!=="none"?" Renewal adds "+pc(trial.work)+" of launch energy.":""));
  set("colCaption",spin?"Both halves are viewed from the same end. Compare the signs at launch, during overlap and late in the run. A sign change can occur as the packets pass through each other.":
    dot?(helicity?"The contributions can add across the cube. A strong E · B also occurs when the two packets simply pass through each other.":
    "Positive and negative regions can cancel. Compare the signed integral with the unsigned one, which preserves both contributions."):
    !energy?"Subtract each solo field from the joint field before measuring its strength. The vacuum control stays dark even when the packets overlap.":
    i<overlapIndex?"Both packets start without a torus. The arrows show energy flow projected onto the x–z plane.":
    i===overlapIndex?"The two solo packets now overlap most strongly. Switch to Interaction to see what changes when they evolve together.":
    linear?"The energy travels out of the cube. Use the solo sum to see how much would remain without the other packet.":
    "The dipoles can keep oscillating after the outgoing waves leave. Energy remaining in the cube alone cannot establish two trapped vortices.");
  plot(i)
 }


 // Search boxes are found in 3D before projection. Draw the same two
 // boxes on each view, even where they overlap in a projection.
 const patch=document.createElement("canvas"),context=patch.getContext("2d");
 function followMap(g,row,frame,view,x,y,d){
  const n=trial.config.n/2,gain=input("followGain");
  if(patch.width!==n)patch.width=patch.height=n;
  const data=context.createImageData(n,n),offset=(frame*2+view)*n*n;
  for(let j=0;j<n*n;j++){
   const value=bytes[offset+j];
   const light=Math.asinh(15*value*gain/255)/Math.asinh(15);
   const color=palettes[0][min(127,Math.round(light*127))];
   data.data.set(color,j*4);data.data[j*4+3]=255
  }
  context.putImageData(data,0,0);
  g.imageSmoothingQuality="high";
  g.drawImage(patch,x,y,d,d);
  g.strokeStyle="#88bad645";g.lineWidth=1;g.strokeRect(x,y,d,d);
  dash(g,[x,y+d/2],[x+d,y+d/2],"#a3c3d235");dash(g,[x+d/2,y],[x+d/2,y+d],"#a3c3d235");
  const s=d/(2*db.limit),side=db.window*s;
  for(let k=0;k<2;k++){
   const offset=followCol.x1+k*3;
   const xx=x+(db.limit+row[offset+(view?0:2)])*s-side/2;
   const yy=y+(db.limit-row[offset+(view?1:0)])*s-side/2;
   g.setLineDash(k?[5,3]:[]);
   for(const [color,thick] of [["#041124cf",3.5],[k?plus:minus,1.8]]){
    g.strokeStyle=color;g.lineWidth=thick;g.strokeRect(xx,yy,side,side)
   }
   g.setLineDash([]);
   label(g,String(k+1),k?[xx+side-7,yy+side-9]:[xx+7,yy+9],k?plus:minus,11)
  }
 }
 // Project the 3D volume only when its sample or the camera changes. Layer
 // brightness is fixed relative to the largest native energy column.
 const raster=document.createElement("canvas"),rc=raster.getContext("2d");
 const res=162;
 raster.width=raster.height=res;
 let yaw=.58,pitch=.39,stamp="",drag=null,zoom=1,boxes=true;
 const volumeOn=()=>mode===3&&$("followView").value!=="planes";
 function volumeLayer(frame,view,layer){
  const gain=input("followGain");
  const next=[selection,frame,layer,gain,yaw,pitch].join("/");
  if(stamp===next)return;
  const volume=trial.volume,n=volume.size,size=n**3,base=frame*2*size;
  const rho=new Float32Array(size),scale=2*db.limit/n*volume.scale/(255**2*trial.movie.scale);
  for(let i=0;i<size;i++){
   const e=voxels[base+i],d=voxels[base+size+i];
   rho[i]=scale*((layer==="dip"?0:e*e)+(layer==="em"?0:d*d))
  }
  const projected=collisionVolume.project(rho,n,view,res);
  const img=rc.createImageData(res,res);
  for(let i=0;i<projected.length;i++){
   const value=Math.asinh(15*gain*sqrt(projected[i]))/Math.asinh(15);
   const p=palettes[0][min(127,Math.round(127*value))];
   img.data[i*4]=p[0];img.data[i*4+1]=p[1];img.data[i*4+2]=p[2];
   img.data[i*4+3]=min(1,8*value)*255
  }
  rc.putImageData(img,0,0);stamp=next
 }
 function volumeScene(g,w,h,frame,row){
  const view=collisionVolume.basis(yaw,pitch),layer=$("followView").value,L=db.limit;
  const dot=(p,v)=>p[0]*v[0]+p[1]*v[1]+p[2]*v[2];
  const span=v=>v.reduce((a,x)=>a+abs(x),0)*2*L;
  const unit=zoom*min((w-52)/span(view.right),(h-88)/span(view.up));
  const screen=p=>[w/2+unit*dot(p,view.right),h/2-unit*dot(p,view.up)];
  const c=followCol,box=[row.slice(c.x1,c.x1+3),row.slice(c.x2,c.x2+3)];
  function cage(center,side,color,front,outer){
   const points=seq(7,(_,i)=>center.map((x,k)=>x+(i&(1<<k)?.5:-.5)*side));
   for(let i=0;i<8;i++)for(const bit of [1,2,4]){
    if(i&bit)continue;
    const a=points[i],b=points[i+bit];
    const near=view.front.some((f,j)=>(1<<j)!==bit&&(i&(1<<j)?f:-f)>0);
    if(near!==front)continue;
    const line=[screen(a),screen(b)];
    if(!outer&&front)path(g,line,"#071324b5",3);
    path(g,line,color+(outer?front?"60":"32":front?"f2":"7e"),outer?.9:front?1.45:1)
   }
  }
  volumeLayer(frame,view,layer);
  const side=unit*L*2*sqrt(3);
  g.imageSmoothingQuality="high";
  g.drawImage(raster,(w-side)/2,(h-side)/2,side,side);
  for(const front of [false,true]){
   if(zoom===1)cage([0,0,0],2*L,"#8dbbd2",front,true);
   if(boxes)box.forEach((p,i)=>cage(p,db.window,i?plus:minus,front,false))
  }
  if(boxes)for(let i=0;i<2;i++){
   const p=screen(box[i]),q=screen(box[1-i]),side=p[0]===q[0]?(i?1:-1):Math.sign(p[0]-q[0]);
   const [x,y]=[clamp(p[0]+side*(unit*db.window*.84+12),19,w-19),clamp(p[1],48,h-77)];
   const color=i?plus:minus;
   path(g,[[p[0]+side*unit*db.window*.53,p[1]],[x,y]],color+"9f");
   circle(g,[x,y],9,"#081c30");circle(g,[x,y],9,color,false);
   label(g,String(i+1),[x,y],color,11)
  }
  const origin=[47,h-75];
  for(let k=0;k<3;k++){
   const u=view.right[k],v=-view.up[k],color=[minus,A,plus][k];
   const xy=r=>[origin[0]+r*u,origin[1]+r*v];
   arrow(g,origin,xy(22),color,2.9);
   label(g,"xyz"[k],xy(32),color,11)
  }
 }
 function followScene(){
  const [g,w,h]=canvas(scene),indices=trial.movie.indices,rows=trial.rows,c=followCol;
  const t=times[3]*endTime;
  const frame=indices.reduce((best,j,k)=>abs(rows[j][0]-t)<abs(rows[indices[best]][0]-t)?k:best,0);
  const index=indices[frame],r=rows[index],end=last(trial);
  const tLabel=r[0].toFixed(3)+" T₀";
  if(volumeOn()){
   const layer=$("followView").value;
   const heading={em:"EM energy",dip:"Dipole energy",total:"Total energy"}[layer];
   const amount=layer==="dip"?r[c.dipoles]:layer==="em"?r[c.region]-r[c.dipoles]:r[c.region];
   frameInfo(heading+" · "+pc(amount),tLabel,"Drag or use arrow keys",(zoom>1?"2× · ":"")+trial.volume.size+"³ display bins");
   if(voxels)volumeScene(g,w,h,frame,r)
  }else frameInfo("Two search boxes",tLabel,"Each side 0.54 λ₀","Field 2.16 λ₀");
  const d=min((w-36)/2,h-139),y=(h-d)/2;
  if(bytes&&!volumeOn())for(let k=0;k<2;k++){
   const x=w/2+(k?7:-7-d);
   followMap(g,r,frame,k,x,y,d);
   label(g,k?"End  ·  x →    y ↑":"Side  ·  z →    x ↑",[x+d/2,y-17],white,w<400?11:12);
   label(g,"Box "+(k+1)+"  "+pc(r[k?c.box2:c.box1],3),[x+d/2,y+d+18],k?plus:minus,w<400?11:13)
  }
  const gap=hypot(...[0,1,2].map(k=>max(0,abs(r[c.x1+k]-r[c.x2+k])-db.window)));
  set("followKept",pc(r[c.weaker],3));set("followGap",gap<1.e-8?"Touching":gap.toFixed(3)+" λ₀");
  set("followSolo",pc(r[c.solo_weaker],3));set("followTotal",pc(r[c.region]));
  set("followNet1",signed(r[c.net1],4)+" / T₀");set("followNet2",signed(r[c.net2],4)+" / T₀");
  set("followFinding","At 24 T₀ the full cube retains "+pc(end[c.region])+" of launch energy. Two boxes can each hold at most "+
      pc(end[c.weaker],3)+". The independent waves give "+pc(end[c.solo_weaker],3)+".");
  set("colCaption",r[0]<.45?"At launch the search already finds two concentrations. Watch what happens when the incoming energy meets.":
      r[0]<2?"Both projections show the same two boxes. A single cloud at the collision point can give a large reading here.":
      gap<1.e-8?"The best boxes touch. Check the gap, local turn rates and solo benchmark before interpreting two bright regions as a trapped pair.":
      "The boxes have a gap. Watch whether it persists and compare the turn rates. Two energy peaks alone cannot establish closed flow.");
  plot(index)
 }
 // Keep the two axes fixed at their positions at the START of an interval.
 // Coordinates in these clips are relative to each centre, with a common +z.
 let markerPeakTime=0;
 const degrees=t=>signed(t,2)+"°";
 function angularPath(track){
  let angle=0,distance=0;
  const pts=track.path.points;
  return pts.map(([t,x,y,z],j)=>{
   if(j){
    const [,a,b,c]=pts[j-1];
    distance+=hypot(x-a,y-b,z-c);
    angle+=Math.atan2(a*y-b*x,a*x+b*y)*180/PI
   }
   return {t,x,y,z,angle,distance}
  })
 }
 function travelCheck(tracks){
  const [a,b]=tracks.map(t=>t.fine);
  const longest=max(a.longest,b.longest),limit=a.min_length,enough=a.long_enough+b.long_enough;
  const local=a.local+b.local;
  const screen=Math.round(360*(markerData.target-markerData.tolerance))+"°";
  set("markerLongest","Longest 3D path · "+longest.toFixed(4)+" λ₀");
  set("markerMinimum","Minimum for "+screen+" · "+limit.toFixed(4)+" λ₀");
  $("markerBar").style.width=100*min(1,longest/limit)+"%";
  set("markerTravel",enough?
   enough+" of "+local+" local paths travelled far enough for "+screen+" around a fixed axis. Distance alone cannot show that they turned.":
   "None of the "+local+" local paths travelled far enough for "+screen+" around any fixed axis at least half a cell away. The longest covered "+pc(longest/limit,1)+" of that distance.")
 }
 function markerTable(){
  const win=input("markerWindow"),tbody=$("markerRows");
  tbody.replaceChildren();
  for(const [id,run] of Object.entries(markerData.runs)){
   const cohort=run.cohorts[win],row=document.createElement("tr");
   row.setAttribute("aria-current",String(id===key));
   const button=document.createElement("button");
   button.textContent=run.config.n+"³";
   button.onclick=()=>{
    $("markerSource").value=run.config.n;setHand(run.config.same_helicity);prepareMarkers();
    $("markerControls").scrollIntoView({block:"start"})
   };
   const best=max(...cohort.tracks.map(t=>t.fine.max_excursion));
   for(const value of [button,run.config.same_helicity?"Same":"Opposite",pc(cohort.region),
                        degrees(360*best),...cohort.windows.map(v=>v.gap.toFixed(3))]){
    const cell=document.createElement("td");cell.append(value);row.append(cell)
   }
   tbody.append(row)
  }
  const gaps=trial.cohort.windows.map(v=>v.gap);
  set("markerSensitivity","For the selected launch, changing box width from 0.27 to 0.81 λ₀ gives gaps from "+
   min(...gaps).toFixed(3)+" to "+max(...gaps).toFixed(3)+" λ₀. A gap depends on the measurement as well as the field.")
 }
 function prepareMarkers(){
  pause();selection++;bytes=voxels=null;endTime=1;
  $("trialStatus").hidden=true;$("colPlay").disabled=false;
  key=selectedKey();
  const run=markerData.runs[key],cohort=run.cohorts[input("markerWindow")];
  const tracks=cohort.tracks,paths=tracks.map(angularPath);
  const rows=paths[0].map((p,j)=>[(p.t-cohort.start)/(cohort.end-cohort.start),p.angle,paths[1][j].angle]);
  trial={rows,cohort,paths};
  const magnitude=r=>max(abs(r[1]),abs(r[2]));
  const peak=rows.reduce((best,r)=>magnitude(r)>magnitude(best)?r:best);
  markerPeakTime=peak[0];
  const resolved=tracks[0].fine.resolved+tracks[1].fine.resolved;
  const reached=tracks[0].fine.reached+tracks[1].fine.reached;
  set("markerPeak",degrees(magnitude(peak)));
  set("markerCoarse",degrees(360*max(...tracks.map(t=>t.coarse.max_excursion))));
  set("markerCount",resolved+" / "+2*markerData.markers);
  set("markerFinding",reached?
   reached+" resolved paths reached the two-turn tolerance. Field and position return still need checking.":
   (magnitude(peak)<360?"No resolved marker completed a full turn. ":"No resolved marker reached the two-turn tolerance. ")+
   "The largest excursion was "+pc(magnitude(peak)/720,1)+" of 720°.");
  set("trialConfig",run.config.n+"³  ·  cell "+(run.config.box_length/run.config.n).toFixed(4)+" λ₀  ·  "+markerData.steps+" steps  ·  markers "+
   tracks.map(t=>t.path.marker+1).join(" and ")+"  ·  local coordinates");
  travelCheck(tracks);markerTable();chartSeries();draw()
 }
 function markerScene(){
  const [g,w,h]=canvas(scene),view=$("markerFrame").value,zoom=view!=="axis";
  const side=view==="xz"||view==="yz",u=view==="yz"?"y":"x",v=side?"z":"y";
  const i=trial.rows.reduce((best,r,j)=>abs(r[0]-times[4])<abs(trial.rows[best][0]-times[4])?j:best,0);
  const d=min((w-32)/2,h-136),mid=h/2;
  frameInfo(side?"Side view · "+u+"–z":zoom?"Energy paths · enlarged":"Looking down +z",trial.paths[0][i].t.toFixed(3)+" T₀",
    "Hollow start  ·  bright tip",side?"3D distance":zoom?"x–y close-up":"Initial radius");
  for(let k=0;k<2;k++){
   const pts=trial.paths[k],x=w/2+(k?1:-1)*(d/2+6),color=k?plus:minus;
   const xs=pts.map(p=>p[u]),ys=pts.map(p=>p[v]);
   const cx=zoom?(min(...xs)+max(...xs))/2:0,cy=zoom?(min(...ys)+max(...ys))/2:0;
   const radius=max(1.e-9,...pts.map(p=>hypot(p[u]-cx,p[v]-cy)));
   const scale=d*.426/radius;
   const points=pts.map(p=>[x+(p[u]-cx)*scale,mid-(p[v]-cy)*scale]);
   label(g,"Box "+(k+1),[x,mid-d/2-12],color,12);
   if(!zoom){
    dash(g,[x-d/2,mid],[x+d/2,mid],"#87b0c855");
    dash(g,[x,mid-d/2],[x,mid+d/2],"#87b0c855");
    const r=scale*hypot(pts[0].x,pts[0].y);
    circle(g,[x,mid],r,color+"58",false,1.4);
    path(g,[[x,mid],points[0]],color+"77",1.3);
    path(g,[[x,mid],points[i]],color,1.35);
    circle(g,[x,mid],2.5,white)
   }else{
    const size=.24*d;
    path(g,[[x-size/2,mid+d/2],[x+size/2,mid+d/2]],faint,2);
    label(g,(size/scale).toFixed(4)+" λ₀",[x,mid+d/2+10],faint,10)
   }
   path(g,points,color+"62",2.6);
   path(g,points.slice(0,i+1),color,2.4);
   circle(g,points[0],5,color,false,1.7);
   glow(g,points[i],13,color);circle(g,points[i],2.9,white);
   label(g,side?pts[i].distance.toFixed(4)+" λ₀":degrees(pts[i].angle),[x,mid+d/2+(zoom?27:14)],color,14);
   set(k?"markerTwo":"markerOne",degrees(pts[i].angle))
  }
  set("colCaption",side?"The beam axis z points up. The coloured numbers show the full 3D distance travelled so far. The chart measures angle around z. Motion below one grid cell is interpolated.":
   zoom?"Each panel magnifies one path in the transverse plane. The bars give distances in launch wavelengths. Motion below one grid cell is interpolated.":
   "A full lap around the crosshair would be 360°. Each ring passes through the marker’s starting position. Choose Path close-up to inspect small movements.");
  plot(i)
 }
 function markerCSV(){
  const data=[["run","box","marker","time_T0","x_local","y_local","z_local","distance_3d_lambda0","centre_x","centre_y","centre_z","degrees"]];
  trial.paths.forEach((pts,k)=>{
   const marker=trial.cohort.tracks[k].path.marker+1;
   for(const p of pts)data.push([key,k+1,marker,p.t,p.x,p.y,p.z,p.distance,...trial.cohort.boxes.centres[k],p.angle])
  });
  return data
 }
 function frameIndex(){
  const target=times[2]*endTime;
  return trial.rows.reduce((best,r,i)=>abs(r[0]-target)<abs(trial.rows[best][0]-target)?i:best,0)
 }
 function stops(){
  if(mode===0)return showCurl()?[0,meeting,separation,1]:[0,.5,1];
  if(mode===4)return [0,markerPeakTime,1];
  return mode===3?[0,8/endTime,1]:mode===2?[0,shortPeak,1]:[0,.125,.375]
 }
 function stopLabels(){
  const labels=[showCurl()?["Incoming","Overlap","720° curl","Outgoing"]:["Incoming","Contact","Outgoing"],
    ["0 T","⅛ T","⅜ T"],["Launch","Peak overlap","Late"],["Launch","8 T₀","24 T₀"],["Start","Largest turn","End"]][mode];
  Array.from($("colStops").children).forEach((b,k)=>{
   b.hidden=k>=labels.length;b.textContent=labels[k]||""
  })
 }
 function draw(){
  // A resize or tab switch can briefly collapse the scene between layouts.
  if(ui.hidden||scene.clientWidth<150||scene.clientHeight<150)return;
  const t=times[mode];
  if(mode===0)eventScene();
  else if(mode===1)waveScene();
  else if(mode===2)trialScene();
  else if(mode===3)followScene();
  else markerScene();
  slider.value=String(Math.round(t*1000));
  slider.setAttribute("aria-valuetext",$("colTime").textContent);
  segment("colStops",stops().findIndex(x=>abs(x-t)<(mode===2?.002:.0006)))
 }
 function pause(){
  cancelAnimationFrame(raf);raf=0;tick=0;
  set("colPlay","▶ Play")
 }
 function play(now){
  const current=times[mode];
  times[mode]=min(1,current+(tick?min(75,now-tick):0)*input("colSpeed")/[8000,6000,14000,20000,6500][mode]);
  tick=now;draw();
  if(times[mode]===1||ui.hidden)pause();
  else raf=requestAnimationFrame(play)
 }
 function seek(t){
  pause();times[mode]=clamp(t);draw()
 }
 function setHand(same){
  helicity=same;
  for(const name of ["waveHand","trialHand","followHand","markerHand"])segment(name,same?0:1)
 }
 function show(i){
  pause();mode=i;segment("collisionMode",i);
  for(const name of modes){
   for(const part of ["Controls","Panel","Notes","Settings","Metric"]){
    const el=$(name+part);if(el)el.hidden=name!==modes[i]
   }
  }
  $("trialData").hidden=i<2;
  if(i<2)$("trialStatus").hidden=true;
  scene.toggleAttribute("data-wave",i===1);
  scene.setAttribute("aria-label",["Photon collision and possible products",
    "Electric and magnetic field vectors and their alignment along the collision axis",
    "Projection of recorded three-dimensional fields","Two energy search boxes in side and end projections",
    "The two energy marker paths with the largest angular excursions around their local axes"][i]);
  updateCameraControls();
  stopLabels();
  $("colPlay").disabled=false;
  if(i===4){prepareMarkers();return}
  if(i>=2&&(!bytes||selectedKey()!==key)){prepare();return}
  if(i===2)setupTrial();
  draw()
 }
 buttons("collisionMode",show);
 buttons("waveHand",i=>{setHand(i===0);draw()});
 buttons("trialHand",i=>{setHand(i===0);prepare()});
 buttons("followHand",i=>{setHand(i===0);prepare()});
 buttons("markerHand",i=>{setHand(i===0);prepareMarkers()});
 buttons("colStops",i=>seek(stops()[i]));
 slider.oninput=()=>seek(input("colRange")/1000);
 $("colPlay").onclick=()=>{
  if(raf){pause();return}
  if(times[mode]>=1)times[mode]=0;
  set("colPlay","Ⅱ Pause");raf=requestAnimationFrame(play)
 };
 $("pairPreset").onchange=()=>{
  parameters.forEach((id,i)=>$(id).value=presets[$("pairPreset").value][i]);
  updateEvent();seek(1)
 };
 $("pairModel").onchange=()=>{updateEvent();draw()};
 for(const id of parameters)$(id).oninput=()=>{
  $("pairPreset").value="custom";updateEvent();draw()
 };
 $("waveToTrial").onclick=()=>{
  const phase=90*Math.round(input("wavePhase")/90);
  $("trialSource").value="soft";$("trialPhase").value=phase===-180?180:phase;
  shortPeak=null;show(2)
 };
 $("waveReset").onclick=()=>{
  $("wavePhase").value=$("waveZ").value=0;$("waveRatio").value=100;
  setHand(true);seek(.125)
 };
 for(const id of ["wavePhase","waveRatio","waveZ"])$(id).oninput=draw;
 for(const id of ["trialSource","trialPhase","followSource"])$(id).onchange=prepare;
 for(const id of ["trialMetric","followMetric","markerMetric"])$(id).onchange=()=>{chartSeries();draw()};
 for(const id of ["markerSource","markerWindow"])$(id).onchange=prepareMarkers;
 $("markerFrame").onchange=draw;
 $("followMarkers").onclick=()=>{
  $("markerSource").value=trial.config.n;
  $("markerWindow").value=times[3]*endTime<16?0:1;
  times[4]=1;show(4)
 };
 for(const id of ["trialGain","followGain"])$(id).onchange=draw;
 function updateCameraControls(){
  drag=null;
  $("followCamera").hidden=!volumeOn();
  scene.toggleAttribute("data-volume",volumeOn());
  scene.tabIndex=volumeOn()?0:-1;
  if(mode===3)scene.setAttribute("aria-label",volumeOn()?
   "Rotate the measured energy density and two search boxes with the arrow keys. Home resets the view.":
   "Two energy search boxes in side and end projections")
 }
 function updateView(){
  set("followZoom",zoom===1?"Zoom 2×":"Fit cube");
  set("followBoxes",boxes?"Hide boxes":"Show boxes");
  draw()
 }
 function resetCamera(){yaw=.58;pitch=.39;zoom=1;boxes=true;updateView()}
 $("followReset").onclick=resetCamera;
 $("followZoom").onclick=()=>{zoom=zoom===1?2:1;updateView()};
 $("followBoxes").onclick=()=>{boxes=!boxes;updateView()};
 $("followView").onchange=()=>{updateCameraControls();draw()};
 scene.onkeydown=e=>{
  if(!volumeOn())return;
  if(e.key==="Home"){e.preventDefault();resetCamera();return}
  const delta={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,.12],ArrowDown:[0,-.12]}[e.key];
  if(!delta)return;
  e.preventDefault();yaw+=delta[0];pitch=clamp(pitch+delta[1],-PI/2,PI/2);draw()
 };
 scene.addEventListener("pointerdown",e=>{
  if(!volumeOn()||e.button!==0)return;
  scene.setPointerCapture(e.pointerId);
  drag={x:e.clientX,y:e.clientY,yaw,pitch}
 });
 scene.addEventListener("pointermove",e=>{
  if(!drag||!scene.hasPointerCapture(e.pointerId))return;
  yaw=drag.yaw-(e.clientX-drag.x)*.012;
  pitch=clamp(drag.pitch+(e.clientY-drag.y)*.012,-PI/2,PI/2);
  draw()
 });
 scene.addEventListener("lostpointercapture",()=>{drag=null});
 $("trialMap").onchange=()=>{
  $("trialMetric").value=({energy:"region",dot:"dot",residual:"residual",spin:"turn"})[$("trialMap").value];
  chartSeries();draw()
 };
 function pointer(el,fn){
  const point=e=>fn(e.clientX-el.getBoundingClientRect().left,el.clientWidth);
  el.onpointerdown=e=>{
   if(e.button!==0||el===scene&&mode!==1)return;
   el.setPointerCapture(e.pointerId);point(e)
  };
  el.onpointermove=e=>{if(el.hasPointerCapture(e.pointerId)&&(el!==scene||mode===1))point(e)}
 }
 pointer(scene,(x,w)=>{
  const left=waveLeft(w);
  $("waveZ").value=Math.round(100*clamp((x-left)/(w-28-left))-50);draw()
 });
 pointer($("trialPlot"),(x,w)=>{
  const f=clamp((x-plotLeft)/(w-16-plotLeft));
  seek((chart.start+(endTime-chart.start)*f)/endTime)
 });
 $("colCSV").onclick=()=>{
  const rows=mode===4?markerCSV():[mode===3?db.followColumns:db.columns,...trial.rows];
  const csv=rows.map(row=>row.join(",")).join("\r\n")+"\r\n";
  const a=document.createElement("a");
  const suffix=mode===4?"_"+Math.round(trial.cohort.start)+"T0_paths":"";
  a.download="collision_"+key+suffix+".csv";a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
 };
 new ResizeObserver(draw).observe(scene);
 matchMedia("(prefers-color-scheme: dark)").addEventListener("change",()=>{theme=colors();draw()});
 document.addEventListener("visibilitychange",()=>{if(document.hidden)pause()});
 setHand(true);updateEvent();show(0);
 return {pause,draw}
})();
