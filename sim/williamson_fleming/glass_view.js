 // --- Why does light go slower in glass? Light goes past atoms in the flat world, worked out here as you watch, next to the same light with no atoms -----
 /** Draws a sheet that light tips up and down, seen at a slant. `size` says how many points it has and how far apart they are, how long and wide it is, how much of its edges to leave out, and how tall to
  *  draw a wave of height one. Near a heavy ball, where light goes slower, it gives off a faint glow. */
 const sheetBrush=(canvas,{X,Y,P,LONG,WIDE,EDGE,TALL})=>{
  const gl=canvas.getContext("webgl2",{antialias:true});if(!gl)return null;
  const part=(type,text)=>{const s=gl.createShader(type);gl.shaderSource(s,"#version 300 es\nprecision highp float;"+text);gl.compileShader(s);return s},prog=gl.createProgram();
  gl.attachShader(prog,part(gl.VERTEX_SHADER,`in vec2 at;in vec3 wave;uniform vec4 turn;uniform vec3 lens;uniform float tall;out vec3 w;out vec2 p;
   void main(){float z=wave.x*tall,a=at.x*turn.x-at.y*turn.y,b=at.x*turn.y+at.y*turn.x,d=lens.z+b*turn.z-z*turn.w,up=z*turn.z+b*turn.w;gl_Position=vec4(a*lens.x,up*lens.y,(d-lens.z)*.05*d,d);w=wave;p=at;}`));
  gl.attachShader(prog,part(gl.FRAGMENT_SHADER,`in vec3 w;in vec2 p;uniform float tall;uniform vec2 box;uniform float strong;uniform vec2 ball;out vec4 o;
   vec3 ramp(float t){vec3 c[5]=vec3[5](vec3(.031,.098,.157),vec3(.09,.22,.435),vec3(.204,.431,.69),vec3(.22,.769,.784),vec3(.953,.988,.8));t=clamp(t,0.,1.)*4.;int i=int(min(t,3.));return mix(c[i],c[i+1],t-float(i));}
   void main(){vec3 n=normalize(vec3(-w.y*tall,-w.z*tall,1.)),sun=normalize(vec3(-.55,.35,.75));float lit=max(dot(n,sun),0.),h=clamp(abs(w.x)/1.25,0.,1.);
   vec3 c=strong>.5?ramp(w.x*w.x/3.2):mix(vec3(.045,.13,.2),w.x>0.?vec3(.31,.9,.83):vec3(1.,.7,.435),pow(h,.8)*.92);
   c*=.42+.72*lit;c+=vec3(.8,.95,1.)*pow(max(dot(reflect(-sun,n),normalize(vec3(0.,-.7,.7))),0.),26.)*.22;c+=vec3(.42,.3,.78)*(1.-exp(-2.*ball.x/max(length(p),ball.y)))*.55;
   vec2 e=smoothstep(vec2(0.),vec2(.9),box-abs(p));o=vec4(c*e.x*e.y,e.x*e.y);}`));
  gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))return null;gl.useProgram(prog);
  // The part of the sheet that is drawn: its points, and the triangles between them
  const i0=Math.round(EDGE/P),j0=Math.round(EDGE/P),nx=X-2*i0,ny=Y-2*j0,flat=new Float32Array(2*nx*ny),wave=new Float32Array(3*nx*ny),tiles=new Uint16Array(6*(nx-1)*(ny-1));
  for(let j=0,q=0;j<ny;j++)for(let i=0;i<nx;i++){flat[q++]=(i+i0)*P-LONG/2;flat[q++]=(j+j0)*P-WIDE/2}for(let j=0,q=0;j<ny-1;j++)for(let i=0;i<nx-1;i++){const a=j*nx+i;tiles.set([a,a+1,a+nx,a+1,a+nx+1,a+nx],q);q+=6}
  const fill=(name,data,size,how)=>{const b=gl.createBuffer(),k=gl.getAttribLocation(prog,name);gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,data,how);gl.enableVertexAttribArray(k);gl.vertexAttribPointer(k,size,gl.FLOAT,false,0,0);return b};
  fill("at",flat,2,gl.STATIC_DRAW);const moving=fill("wave",wave,3,gl.DYNAMIC_DRAW);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,tiles,gl.STATIC_DRAW);
  const spot=k=>gl.getUniformLocation(prog,k),u={turn:spot("turn"),lens:spot("lens"),tall:spot("tall"),box:spot("box"),strong:spot("strong"),ball:spot("ball")};gl.enable(gl.DEPTH_TEST);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
  return (E,W,H,height,strong,ball=[0,1])=>{
   const q=Math.min(2,devicePixelRatio||1),w=Math.round(W*q),h=Math.round(H*q);if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}gl.viewport(0,0,w,h);
   for(let j=0,k=0;j<ny;j++)for(let i=0;i<nx;i++){const a=(j+j0)*X+i+i0;wave[k++]=height[a];wave[k++]=(height[a+1]-height[a-1])/(2*P);wave[k++]=(height[a+X]-height[a-X])/(2*P)}
   gl.bindBuffer(gl.ARRAY_BUFFER,moving);gl.bufferSubData(gl.ARRAY_BUFFER,0,wave);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   gl.uniform4f(u.turn,E.c,E.s,E.C,E.S);gl.uniform3f(u.lens,2*E.F/W,2*E.F/H,E.far);gl.uniform1f(u.tall,TALL);gl.uniform2f(u.box,LONG/2-EDGE,WIDE/2-EDGE);gl.uniform1f(u.strong,strong?1:0);gl.uniform2f(u.ball,...ball);gl.drawElements(gl.TRIANGLES,tiles.length,gl.UNSIGNED_SHORT,0)}
 }
 const glassData=/*GLASS*/;
 const glass=(()=>{
  const D=glassData,R=D.runs,L=D.live,[LONG,WIDE]=GlassWorld.BOX,X=GlassWorld.ACROSS,Y=GlassWorld.DOWN,P=GlassWorld.POINT,clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),TALL=.42,BOB=36,EDGE=.9,DEG=Math.PI/180;
  let world=null,owed=0,yaw=-10*DEG,pitch=50*DEG,drag=null,paint=null;
  const colour=()=>+$("GlassColour").value,cut=()=>$("GlassCut").checked,held=()=>cut()?0:L.holds[+$("GlassHold").value],shape=()=>$("GlassShape").value,flash=()=>$("GlassFlash").checked,view=()=>$("GlassSee").value;
  /** How many times slower light should go, by the sum. The table has every place the sliders can stop at. */
  const says=()=>cut()?null:L.slower[+$("GlassHold").value][Math.round((colour()-.7)*10)];

  // --- The shapes: their outline, from the middle of the sheet, and which places are inside --------------
  const LENS={half:2.1,round:2.9},PRISM={x:-2,y:-1.6,high:4.8,slant:30},BLOCK={x0:-1.6,x1:1.6,y0:-2.24,y1:.96},lensDeep=2*(LENS.round-Math.sqrt(LENS.round**2-LENS.half**2)),lensOff=LENS.round-lensDeep/2;
  const arc=(cx,cy,r,a,b,n=24)=>Array.from({length:n+1},(_,i)=>[cx+r*Math.cos(a+(b-a)*i/n),cy+r*Math.sin(a+(b-a)*i/n)]);
  const dice=seed=>()=>(seed=(seed*16807)%2147483647)/2147483647,box=[[BLOCK.x0,BLOCK.y0],[BLOCK.x1,BLOCK.y0],[BLOCK.x1,BLOCK.y1],[BLOCK.x0,BLOCK.y1]];
  const SHAPES={
   block:{name:"block",line:-.64,at:0,inside:(x,y)=>x>BLOCK.x0&&x<BLOCK.x1&&y>BLOCK.y0&&y<BLOCK.y1,edge:box},
   lens:{name:"lens",line:0,at:-3,back:lensDeep/2,beam:4,inside:(x,y)=>Math.hypot(x+3-lensOff,y)<LENS.round&&Math.hypot(x+3+lensOff,y)<LENS.round,
    edge:(a=>[...arc(-3-lensOff,0,LENS.round,-a,a),...arc(-3+lensOff,0,LENS.round,Math.PI-a,Math.PI+a)])(Math.asin(LENS.half/LENS.round))},
   prism:{name:"prism",line:.2,at:-1.2,beam:3.4,middle:.7,inside:(x,y)=>{const u=y-PRISM.y;return u>0&&u<PRISM.high&&x>PRISM.x&&x<PRISM.x+(PRISM.high-u)*Math.tan(PRISM.slant*DEG)},edge:[[PRISM.x,PRISM.y],[PRISM.x+PRISM.high*Math.tan(PRISM.slant*DEG),PRISM.y],[PRISM.x,PRISM.y+PRISM.high]]},
   drop:{name:"drop",line:0,at:-2,back:1.7,inside:(x,y)=>Math.hypot(x+2,y)<1.7,edge:arc(-2,0,1.7,0,2*Math.PI,48).slice(0,-1)},
   muddle:{name:"block",line:-.64,at:0,atoms(){const next=dice(4);return Array.from({length:400},()=>[BLOCK.x0+3.2*next(),BLOCK.y0+3.2*next()])},edge:box},
   few:{name:"atoms",line:0,at:0,atoms(){const next=dice(11),out=[];while(out.length<14){const p=[-3+6*next(),-1.9+3.8*next()];if(out.every(q=>Math.hypot(p[0]-q[0],p[1]-q[1])>.7))out.push(p)}return out}},
   one:{name:"atom",line:0,at:-2,atoms:()=>[[-2,0]]}};
  const loose=k=>k==="one"||k==="few",row=k=>Math.round((SHAPES[k].line+WIDE/2)/P);
  function begin(){
   const s=SHAPES[shape()];world=new GlassWorld({colour:colour(),hold:held(),inside:s.inside,atoms:s.atoms?.()??null,beam:s.beam,middle:s.middle,flash:flash()?18:false});Object.assign(world,{shape:shape(),cut:cut()});owed=0
  }
  const stale=()=>!world||world.colour!==colour()||world.hold!==held()||world.shape!==shape()||!!world.flash!==flash();
  function change(){controls();if(stale())begin();if(!playing)draw()}

  // --- What we read off the light ------------------------------------------------------------------
  const steady=()=>world.periods>0&&world.time>25&&!world.flash;
  /** How far the light just behind the glass is turned from the way it came, in degrees. Goes by how its phase runs along and across. */
  function bend(){
   const {re,im}=world,i0=Math.round((LONG/2+1.2)/P),i1=Math.round((LONG/2+3.5)/P),j0=Math.round(1.5/P),j1=Y-j0;let ax=0,bx=0,ay=0,by=0;
   for(let j=j0;j<j1;j++)for(let i=i0;i<i1;i++){const q=j*X+i;ax+=re[q]*re[q+1]+im[q]*im[q+1];bx+=re[q]*im[q+1]-im[q]*re[q+1];ay+=re[q]*re[q+X]+im[q]*im[q+X];by+=re[q]*im[q+X]-im[q]*re[q+X]}
   return Math.atan2(Math.atan2(by,ay),Math.atan2(bx,ax))/DEG
  }
  const snell=n=>Math.asin(Math.min(1,n*Math.sin(PRISM.slant*DEG)))/DEG-PRISM.slant;
  /** Where the light behind a lens is strongest, and how much stronger than with no lens */
  function spot(){
   const {re,im,re0,im0}=world,s=SHAPES[world.shape];let best=[0,0,1];
   for(let i=Math.round((s.at+s.back+.2+LONG/2)/P);i<X-Math.round(1.6/P);i++)for(let j=Y/2-8;j<=Y/2+8;j++){const q=j*X+i,v=re[q]**2+im[q]**2;if(v>best[0])best=[v,i*P-LONG/2-s.at,re0[q]**2+im0[q]**2]}return {times:best[0]/best[2],far:best[1]}
  }
  /** What share of the light there is behind the block, in line with its middle, next to no block */
  function through(){const {re,im,re0,im0}=world,j=row(world.shape);let a=0,b=0;for(let i=Math.round((LONG/2+2.6)/P);i<(LONG/2+5.5)/P;i++)for(let k=-5;k<=5;k++){const q=(j+k)*X+i;a+=re[q]**2+im[q]**2;b+=re0[q]**2+im0[q]**2}return a/b}
  const measured=()=>world.shape==="block"&&!world.cut&&steady()?world.slower([-1.28,-.96,-.64,-.32,0]):null;

  // --- The stage: the light as a sheet, turned by dragging --------------------------------------------
  /** Where a place on the sheet, with a height, is drawn: across, down and how big things are there */
  function eye(W,H){const c=Math.cos(yaw),s=Math.sin(yaw),C=Math.cos(pitch),S=Math.sin(pitch),far=24,F=Math.min(W*1.84,H*4.4);
   return {c,s,C,S,far,F,to:(x,y,z)=>{const a=x*c-y*s,b=x*s+y*c,k=F/(far+b*C-z*S);return [W/2+k*a,H/2-k*(z*C+b*S),k]}}}
  const height=new Float64Array(X*Y);
  /** Fills in how high the sheet is everywhere, and says whether that is how strong the light is */
  function sheet(){
   const w=world,{u}=w.sheet,v=w.empty.u,how=view(),loud=loose(w.shape)?6:1,strong=how==="strong"&&!w.flash;
   for(let j=0,q=0;j<Y;j++)for(let i=0;i<X;i++,q++)height[q]=strong?Math.hypot(w.re[q],w.im[q]):how==="clear"?v[q]:how==="give"?loud*(u[4*j*X+2*i]-v[q]):u[4*j*X+2*i];return strong
  }
  function stage(){
   const [g,W,H]=fit($("GlassStage")),E=eye(W,H),strong=sheet(),s=SHAPES[world.shape],there=view()!=="clear",path=p=>{g.beginPath();p.forEach((q,i)=>i?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]))};
   const label=(text,x,y,color,side="center")=>{const p=E.to(x,y,0);g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(text,side==="left"?Math.max(8,p[0]):p[0],p[1])};
   paint??=sheetBrush($("GlassSea"),{X,Y,P,LONG,WIDE,EDGE,TALL})??false;
   if(paint)paint(E,W,H,height,strong);else{
    // No WebGL: paint the sheet flat, square by square
    const gap=2;for(let j=Y-14;j>12;j-=gap)for(let i=12;i<X-14;i+=gap){const h=height[j*X+i],[r,b,c]=strong?ramp(clamp(h*h/3.2,0,1)):signed(clamp(h/1.25,-1,1)),a=E.to(i*P-LONG/2,j*P-WIDE/2,0),z=a[2]*P*gap;g.fillStyle=`rgb(${r},${b},${c})`;g.fillRect(a[0]-z/2,a[1]-z/2,z+1,z+1)}}
   if(there&&s.edge){
    const up=s.edge.map(([x,y])=>E.to(x,y,.62)),low=s.edge.map(([x,y])=>E.to(x,y,-.3)),every=s.edge.length>8?12:1;path(up);g.closePath();g.fillStyle="rgba(190,225,255,.07)";g.fill();g.strokeStyle="rgba(200,230,255,.75)";g.lineWidth=1.4;g.stroke();path(low);g.closePath();g.strokeStyle="rgba(200,230,255,.25)";g.stroke();up.forEach((p,i)=>{if(i%every===0)line(g,[p,low[i]],"rgba(200,230,255,.3)",1)})}
   if(there&&!strong&&$("GlassAtoms").checked){const few=world.at.length<30,big=few?3.4:1;for(let a=world.at.length-1;a>=0;a--){const x=world.at[a][0]*P/2-LONG/2,y=world.at[a][1]*P/2-WIDE/2,z=clamp(BOB*world.w_[a],-1.4,1.4)*TALL,p=E.to(x,y,0),q=E.to(x,y,z);
    line(g,[p,q],"rgba(207,230,255,.4)",few?1.6:.9);g.fillStyle="#ff7d68";g.beginPath();g.arc(p[0],p[1],Math.max(1.1,p[2]*.017*big),0,7);g.fill();g.fillStyle=z>=0?"#eaf5ff":"#9fc3e8";g.beginPath();g.arc(q[0],q[1],Math.max(1.5,q[2]*.036*big),0,7);g.fill()}}
   const lamp=2-LONG/2,mid=s.middle??0,half=(s.beam??4.4)/2-.3;line(g,[E.to(lamp,mid-half,0),E.to(lamp,mid+half,0)],"rgba(255,233,176,.55)",3);label("light comes in here",lamp-1.3,-3.05,"#ffe9b0","left");const m=[2.2,3.2].map(x=>E.to(x,-2.9,0));line(g,m,"#bcd1df",1.6);for(const q of m)line(g,[[q[0],q[1]-4],[q[0],q[1]+4]],"#bcd1df",1.6);label("1 λ₀",2.7,-3.25,"#bcd1df")
  }

  // --- What it says ------------------------------------------------------------------------------
  const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)};
  const dots=(g,a,rows,color)=>{g.fillStyle=color;for(const [x,y] of rows){g.beginPath();g.arc(a.x(x),a.y(y),4.2,0,7);g.fill()}},diamond=(g,x,y)=>line(g,[[x-9,y],[x,y-9],[x+9,y],[x,y+9],[x-9,y]],css("--ink"),2.2);
  const LIKE=[[1.31,1.36,"as in water"],[1.45,1.54,"as in window glass"],[1.6,1.68,"as in heavy crystal glass"]],like=n=>LIKE.find(q=>n>=q[0]&&n<=q[1])?.[2]??"";
  function say(){
   const w=world,k=w.shape;
   if(!w.time)return playing?"Here it comes.":"Press Play to turn the light on.";
   if(w.flash)return loose(k)?"Each flash sets the electrons bobbing, and rings spread from them.":w.cut?"The flash bounces off.":"One flash at a time. Watch the part that goes through fall behind the part that goes past.";
   if(w.time<12)return "The light is on its way.";
   if(w.cut&&!loose(k))return "The light bounces off. With no spring to hold them, the electrons go wherever the pairs pull them, and what they give off cancels the light inside. That is roughly how a metal mirror works, where some of the electrons are free.";
   if(k==="block")return view()==="give"?"This is only what the electrons give off as they bob. Add it to the light with no glass and you get the slower light. In front of the block you see what it sends back.":"Below, the light goes through the block. Above, it goes past. Inside, the crests are closer together and fall behind, and nothing in there holds on to any light.";
   if(k==="lens")return "The middle of the lens is thickest, so the middle of each crest falls furthest behind. The crests come out curved, and close in on one spot.";
   if(k==="prism")return "The light goes in straight and comes out bent. Lower down there is more glass, so that end of each crest is further behind.";
   if(k==="drop")return "A round drop is a strong lens. It brings the light together close behind it.";
   if(k==="muddle")return "The same block, but its atoms were put down at random. Now much of the light goes off to the sides. Real glass is in disorder too, yet clear, because it has thousands of atoms to a wave and this has about six.";
   return k==="one"?"The light sets one electron bobbing, and rings spread from it at full speed. "+(view()==="give"?"We show only those rings here, six times too high.":"They are faint. Choose “only what the atoms give off” to see them."):"Each atom sends out rings of its own. Where there are many, the rings add up to a new wave, and that is what glass does."
  }
  function readings(){
   const w=world,n=says(),k=w.shape,ready=steady(),s=SHAPES[k];let head="",big="…",sum="";
   if(w.flash){head="One flash at a time";big=num(Math.floor(w.time%w.flash),0)+" T₀";sum="since this flash set out."}
   else if(w.cut&&!loose(k)){head="Gets through";if(ready)big=pct(through(),0)}
   else if(k==="block"){head="In the block, light goes";const m=measured();if(m)big=num(m,2)+" × slower";sum=`Our sum says ${num(n,2)}${like(n)?", "+like(n):""}.`}
   else if(k==="prism"){head="The light is bent by";if(ready)big=num(Math.abs(bend()),0)+"°";sum=`Snell’s law says ${num(snell(n),0)}°, for light that goes ${num(n,2)} times slower in the glass.`}
   else if(s.back){head="At its brightest, behind the "+s.name;if(ready){const q=spot();big=num(q.times,1)+" × stronger";sum=`${num(q.far,1)} λ₀ behind the middle of the ${s.name}.`}}
   else if(k==="muddle"){head="Goes straight on";if(ready)big=pct(through(),0);sum="With the same atoms in neat rows, most of it does."}
   else{head="Atoms";big=String(w.at.length);sum="The rest is only pairs."}
   $("GlassMeterOf").textContent=head;$("GlassMeter").textContent=big;$("GlassSum").textContent=sum;$("GlassClock").textContent=num(w.time,0)+" T₀";const words=say();if($("GlassSay").textContent!==words)$("GlassSay").textContent=words;
   const j=row(k),{u}=w.sheet,v=w.empty.u,there=w.at.filter(q=>Math.abs(q[1]/2-j)<=1).map(q=>q[0]*P/2-LONG/2),x0=1.4-LONG/2,x1=LONG/2-1.4,i0=Math.round((x0+LONG/2)/P),i1=Math.round((x1+LONG/2)/P);
   const [g,W,H]=fit($("GlassLine")),a=axes(g,W,H,{x0,x1,y0:-2,y1:2,yt:[-1,0,1],yf:v=>num(v,0),xt:[-6,-4,-2,0,2,4,6],xf:v=>num(v,0),xl:"Along the middle"+(s.line?" of the "+s.name:"")+" · λ₀"}),run=(f,color,width,dash)=>line(g,Array.from({length:i1-i0+1},(_,q)=>[a.x((i0+q)*P-LONG/2),a.y(clamp(f(i0+q),-2,2))]),color,width,dash);
   if(there.length>2&&k!=="few"){const p=Math.min(...there)-.08,q=Math.max(...there)+.08;g.fillStyle=css("--blband");g.fillRect(a.x(p),a.T,a.x(q)-a.x(p),a.bottom-a.T);tag(g,w.cut?"atoms":"glass",(a.x(p)+a.x(q))/2,a.bottom-5,css("--sub"),"center")}
   run(i=>v[j*X+i],css("--lilac"),1.6,[5,4]);run(i=>u[4*j*X+2*i],css("--sea"),2.3);tag(g,"with no glass",a.right-4,a.T+12,css("--lilac"));tag(g,"the light",a.L+6,a.T+12,css("--sea"),"left");near(j)
  }
  /** Close up, from the side: pairs tipped by the light, and electrons on their springs between them */
  function near(j){
   const [g,W,H]=fit($("GlassNear")),w=world,{u}=w.sheet,v=w.empty.u,many=Math.min(21,Math.round(W/19)),i0=Math.round((SHAPES[w.shape].at+LONG/2)/P)-Math.floor(many/2),gap=W/many,here=new Map();
   w.at.forEach(([i,q],a)=>{if(Math.abs(q/2-j)<=1&&!here.has(i/2))here.set(i/2,a)});g.fillStyle="#0a1a29";g.beginPath();g.roundRect(0,0,W,H,8);g.fill();
   const rod=(x,y,h)=>{const t=clamp(h,-1.5,1.5)*52*DEG,c=Math.cos(t)*gap*.62,s=Math.sin(t)*gap*.95;g.lineCap="round";line(g,[[x,y],[x-c,y+s]],"#7fc4ff",3);line(g,[[x,y],[x+c,y-s]],"#ff8f7d",3);g.lineCap="butt"};
   for(let r=0;r<2;r++){const y=H*(r?.81:.34);tag(g,r?"the same place with no atoms":loose(w.shape)?"among the atoms, from the side":`inside the ${SHAPES[w.shape].name}, from the side`,10,r?H*.6:17,"#bcd1df","left");
    for(let k=0;k<many;k++){const i=i0+k,x=(k+.5)*gap,a=here.get(i);if(r||a===undefined){rod(x,y,r?v[j*X+i]:u[4*j*X+2*i]);continue}
     const z=clamp(BOB*w.w_[a],-1.6,1.6)*H*.105;line(g,[[x,y],[x,y-z]],"#cfe6ff90",1.4);for(const [dy,r2,color] of [[0,3.2,"#d4543f"],[-z,4.6,"#dcecff"]]){g.fillStyle=color;g.beginPath();g.arc(x,y+dy,r2,0,7);g.fill()}}}
  }
  function charts(){
   const n=says(),runs=(start,f)=>Object.entries(R).filter(([k])=>k.startsWith(start)).map(([k,q])=>f(+k.slice(start.length),q));
   {const [g,W,H]=fit($("GlassHolds")),a=axes(g,W,H,{x0:Math.log10(16),x1:Math.log10(130),y0:1,y1:1.95,yt:[1,1.2,1.4,1.6,1.8],yf:v=>num(v,1),xt:[20,30,50,80,120].map(Math.log10),xf:v=>num(10**v,0),xl:"Stiffness of the springs"}),lx=v=>a.x(Math.log10(v));
    for(const [v,t] of [[1.33,"water"],[1.52,"window glass"]]){line(g,[[a.L,a.y(v)],[a.right,a.y(v)]],css("--line"),1.4,[2,3]);tag(g,t,a.right-4,a.y(v)-4,css("--sub"))}
    line(g,D.curves.hold.map(q=>[lx(q[0]),a.y(Math.min(1.95,q[2]))]),css("--amber"),1.8,[6,5]);line(g,D.curves.hold.map(q=>[lx(q[0]),a.y(q[1])]),css("--lilac"),2.6);dots(g,{...a,x:lx},runs("hold/",(v,q)=>[v,q.slower]),css("--sea"));if(!cut()&&colour()===1)diamond(g,lx(held()),a.y(n));
    tag(g,"times slower",a.L+6,a.bottom-8,css("--sub"),"left");tag(g,"if the atoms ran into one",a.right-4,a.T+12,css("--amber"));tag(g,"our sum",a.right-4,a.T+28,css("--lilac"));tag(g,"careful runs",a.right-4,a.T+44,css("--sea"))}
   {const [g,W,H]=fit($("GlassQuick")),q=D.sudden,a=axes(g,W,H,{x0:8,x1:18,y0:-1.4,y1:1.4,yt:[-1,0,1],yf:v=>num(v,0),xt:[8,10,12,14,16,18],xf:v=>num(v,0),xl:"Time · T₀"}),run=(k,color,width,dash)=>line(g,q.times.map((t,i)=>[t,q[k][i]]).filter(p=>p[0]>=8&&p[0]<=18).map(p=>[a.x(p[0]),a.y(p[1])]),color,width,dash);run("clear",css("--lilac"),1.8,[5,4]);run("glass",css("--sea"),2.5);tag(g,"no glass",a.L+6,a.T+12,css("--lilac"),"left");tag(g,"behind the glass",a.L+6,a.T+28,css("--sea"),"left")}
   {const [g,W,H]=fit($("GlassBend")),a=axes(g,W,H,{x0:0,x1:90,y0:0,y1:90,yt:[0,30,60,90],yf:v=>v+"°",xt:[0,15,30,45,60,75,90],xf:v=>v+"°",xl:"Angle at which the light comes in"}),m=R["colour/1"].says,inside=(d,n)=>Math.asin(Math.sin(d*DEG)/n)/DEG;line(g,[[a.x(0),a.y(0)],[a.x(90),a.y(90)]],css("--sub"),1.6,[5,4]);line(g,Array.from({length:46},(_,i)=>[a.x(2*i),a.y(inside(2*i,m))]),css("--lilac"),2.6);
    dots(g,a,runs("slant/",(_,q)=>[q.angle,inside(q.angle,q.slower)]),css("--sea"));tag(g,"angle inside the glass",a.L+6,a.T+12,css("--sub"),"left");tag(g,"if it went straight on",a.x(56),a.y(66),css("--sub"));tag(g,"Snell’s law",a.x(60),a.y(22),css("--lilac"),"left");tag(g,"careful runs",a.x(60),a.y(22)+16,css("--sea"),"left")}
   {const [g,W,H]=fit($("GlassColours")),a=axes(g,W,H,{x0:.6,x1:2.1,y0:1.4,y1:1.65,yt:[1.4,1.45,1.5,1.55,1.6,1.65],yf:v=>num(v,2),xt:[.75,1,1.25,1.5,1.75,2],xf:v=>num(v,2),xl:"Length of the waves in empty space · λ₀"});line(g,D.curves.colour.map(q=>[a.x(q[0]),a.y(q[1])]),css("--lilac"),2.6);dots(g,a,runs("colour/",(v,q)=>[v,q.slower]),css("--sea"));if(!cut()&&n>1.4&&n<1.65)diamond(g,a.x(colour()),a.y(n));tag(g,"times slower",a.L+6,a.T+12,css("--sub"),"left");tag(g,"our sum",a.right-4,a.y(1.45),css("--lilac"));tag(g,"careful runs",a.right-4,a.y(1.45)+16,css("--sea"))}
  }
  function controls(){
   // How strong the light is makes sense only for a steady wave
   const steady=$("GlassSee").querySelector('[value="strong"]');steady.disabled=flash();if(flash()&&view()==="strong")$("GlassSee").value="now";const c=num(colour(),1)+" λ₀",n=says();$("GlassColourOut").textContent=c;$("GlassColour").setAttribute("aria-valuetext",c);$("GlassHold").disabled=cut();$("GlassHoldOut").textContent=cut()?"cut":String(held());$("GlassHold").setAttribute("aria-valuetext",cut()?"cut":held()+(like(n)?", "+like(n):""))}
  function draw(){if(!world)begin();stage();readings();charts()}
  function tick(dt){
   if(stale())begin();owed+=dt*+$("GlassPace").value;const start=performance.now(),long=+$("GlassPace").value>100?30:11;while(owed>=world.step){world.advance();owed-=world.step;if(performance.now()-start>long)break}owed=Math.min(owed,long>11?1:3*world.step);stage();readings();return true
  }
  function start(){if(!world)begin()}
  function stand(kind,{see="now",spring=26,snip=false}={}){$("GlassShape").value=kind;$("GlassSee").value=see;$("GlassHold").value=L.holds.indexOf(spring);$("GlassCut").checked=snip;$("GlassColour").value=1;$("GlassFlash").checked=false;$("GlassAtoms").checked=true;controls();begin();draw();if(!playing)toggle()}
  const looks={block:()=>stand("block"),lens:()=>stand("lens"),prism:()=>stand("prism"),mirror:()=>stand("block",{snip:true}),one:()=>stand("one",{see:"give"})};
  function setup(){
   for(const k of ["Shape","Colour","Hold","Cut","Flash"])$("Glass"+k).onchange=()=>{change();charts()};for(const k of ["Colour","Hold"])$("Glass"+k).oninput=()=>{controls();if(world)charts()};for(const k of ["See","Atoms"])$("Glass"+k).onchange=()=>{if(world){stage();readings()}};
   const c=$("GlassStage"),turn=()=>{if(!playing)stage()};c.onpointerdown=e=>{if(e.button)return;drag=[e.clientX,e.clientY,yaw,pitch];c.setPointerCapture(e.pointerId)};c.onpointermove=e=>{if(!drag)return;yaw=clamp(drag[2]+(e.clientX-drag[0])*.006,-1.5,1.5);pitch=clamp(drag[3]+(e.clientY-drag[1])*.006,.2,1.57);turn()};c.onpointerup=c.onpointercancel=()=>{drag=null};
   c.onkeydown=e=>{const d={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,-.1],ArrowDown:[0,.1]}[e.key];if(!d)return;e.preventDefault();yaw=clamp(yaw+d[0],-1.5,1.5);pitch=clamp(pitch+d[1],.2,1.57);turn()};
   for(const [k,f] of [["Block","block"],["Lens","lens"],["Prism","prism"],["Cut","mirror"],["One","one"]])$("Glass"+k+"Show").onclick=looks[f];controls();words()
  }
  function words(){
   const u=R["colour/1"],q=D.sudden,first=k=>q.times[q[k].findIndex(v=>Math.abs(v)>.01)];
   $("GlassNote").textContent=`Drag, or use the arrow keys, to turn the view. The height of the sheet shows how far the light tips the pairs. The electrons’ swings are drawn ${Math.round(BOB*TALL)} times too big, or you wouldn’t see them.`;
   $("GlassHonest").textContent="Worked out in your browser as you watch, in a flat world. The light is a wave in the pairs. It tips them up and down, out of the sheet. Each atom is a nucleus held still and an electron with no mass, on a spring. About 20 times in each swing of the light, all the electrons jump at once, each just far enough that the energy stays the same. The light is weak, so light goes through light without a trace. The same light with no atoms runs alongside, to compare.";
   $("GlassWhySay").textContent=`The light tips the pairs, and what drives a wave along is that tipped pairs pull back. In glass each electron moves a little way with the light and takes over some of the tilt. Deep in this block the electrons have ${pct(1-u.left,0)} of it, and the pairs are left with ${pct(u.left,0)}. So they pull back less, and the wave takes longer to move on. Here it goes ${num(u.slower,2)} times slower than in empty space. Behind the glass it goes at full speed again.`;
   $("GlassHoldSay").textContent=`The looser the springs, the further the electrons move and the slower the light. The lilac curve is a sum over the grid of atoms, and our runs keep to it to within ${pct(Math.ceil(1000*Math.max(...Object.values(R).filter(q=>q.says).map(q=>Math.abs(q.slower/q.says-1))))/1000,1)}. If the atoms were so close that they ran into one, all you’d need would be how many there are and how stiff their springs are. The dashed curve shows that.`;
   $("GlassQuickSay").textContent=`Nothing is caught here either. All the light that goes in comes out, either at the back or from the front. And nothing gets through uncaught. We switched the light on at once, sent it through 6.4 λ₀ of glass, and even its first trace came out ${num(first("glass")-first("clear"),1)} T₀ late. That is partly because our electrons have no mass, so they answer at once. In real glass they have mass and can’t keep up with a sudden start, so a faint first trace does get through at full speed.`;
   $("GlassBendSay").textContent=`The dots are careful runs with light at three slants. We measured how fast the light goes inside, and it is ${num(R["slant/12"].slower,2)} times slower at each of them, as it is straight on. Snell’s law follows from that. The prism in the lab bends its light by about what his law says, too.`;
   $("GlassColourSay").textContent=`Nearly. In real glass blue light, with its shorter waves, goes slower than red, so a prism spreads white light into colours. In ours the shorter waves go a little faster instead: ${num(R["colour/0.7"].slower,2)} times slower at 0.7 λ₀ and ${num(R["colour/2"].slower,2)} at 2 λ₀. In real glass it is the electrons’ mass that slows blue light more, and ours have none. So this is something our glass gets wrong.`;
   const row=(label,k)=>{const q=R[k];fill("GlassRows",[label,q.says?num(q.says,3):"",q.slower?num(q.slower,3):"",pct(q.through,0),pct(q.back,0)])};
   for(const v of [.7,.8,1,1.3,1.6,2])row(`Waves ${v} λ₀ long`,"colour/"+v);for(const v of [18,22,32,40,60,120])row(`Springs of stiffness ${v}`,"hold/"+v);row("Springs cut","cut");for(const v of [12,9,7])row(`Light at a slant of ${num(R["slant/"+v].angle,0)}°`,"slant/"+v);
   for(const [k,label] of [["wait/0.05","A jump every 0.05 T₀, not 0.02"],["wait/0.01","A jump every 0.01 T₀"],["cells/12","A finer grid"],["blur/0.05","Blurs 0.05 λ₀ wide, not 0.06"],["blur/0.07","Blurs 0.07 λ₀ wide"],["closer","Atoms 0.12 λ₀ apart, not 0.16"]])row(label,k);
   for(const c of [1,2])for(const i of [1,2,3,4])row(`Atoms at random (${i}), waves ${c} λ₀ long`,`random/${c}/${i}`)
  }
  function show(part){(looks[part]??looks.block)()}
  return {draw,tick,start,setup,show}
 })();
