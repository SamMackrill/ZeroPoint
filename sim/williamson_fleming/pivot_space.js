// Orthographic views of the sampled 3D vectors, shared by both path replays.
// This file is included in the pivotLab closure by vortex_lab.py.
function bindRotation(canvas, enabled, anglesOf, turn){
 let drag;
 canvas.onpointerdown=e=>{
  if(!enabled())return;
  drag=[e.clientX,e.clientY,...anglesOf()];
  canvas.setPointerCapture(e.pointerId)
 };
 canvas.onlostpointercapture=()=>drag=null;
 canvas.onpointermove=e=>{
  if(drag&&enabled())turn(drag[2]-(e.clientX-drag[0])*.013,drag[3]+(e.clientY-drag[1])*.013)
 };
 canvas.onkeydown=e=>{
  if(!enabled())return;
  const delta={ArrowLeft:[1,0],ArrowRight:[-1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];
  if(!delta)return;
  e.preventDefault();
  const [a,b]=anglesOf();
  turn(a+delta[0]*.12,b+delta[1]*.12)
 }
}

function camera(azimuth,elevation){
 const a=Math.cos(azimuth),b=Math.sin(azimuth),c=Math.cos(elevation),d=Math.sin(elevation);
 return ([x,y,z])=>{
  const v=a*y-b*x;
  return [a*x+b*y,d*v+c*z,d*z-c*v]
 }
}

function globe(g,cx,cy,R,project,axes=true){
 const outline=g.createRadialGradient(cx-R*.35,cy-R*.4,0,cx,cy,R);
 outline.addColorStop(0,"#173952");outline.addColorStop(1,"#0c2234");
 dot(g,cx,cy,R,outline);dot(g,cx,cy,R,"#395671",true);
 for(let k=0;k<3;k++){
  const loop=Array.from({length:81},(_,i)=>{
   const v=[0,0,0],t=i*PI/40;
   v[(k+1)%3]=Math.cos(t);v[(k+2)%3]=Math.sin(t);
   return project(v)
  });
  for(let j=1;j<loop.length;j++)line(g,[loop[j-1],loop[j]],loop[j][2]<0?"#244259":"#40647b",.75);
  if(!axes)continue;
  const axis=[0,0,0];axis[k]=1.13;
  const [x,y]=project(axis);
  line(g,[[cx,cy],[x,y]],"#7291a2",.8,[2,4]);
  label(g,"xyz"[k],x,y,mist,"center",11,true)
 }
}

function pairScene(g,w,h,pair,index,angles){
 const {centres,key,window}=refinement.reference;
 const radius=long.runs[key].cohorts[window].boxes.side/2;
 const rotate=camera(...angles);
 // Put z across the screen initially. Return depth for occlusion ordering.
 const project=([x,y,z])=>rotate([z,x,y]);
 const axis=project([0,0,1]);
 const R=min(.225*w,(h-30)/(2.15*(1+abs(axis[1])))),scale=R/radius;
 const screen=p=>{
  const [x,y,z]=project(p);
  return [w/2+scale*x,h/2+8-scale*y,z]
 };
 const tracks=pair.map((sample,i)=>{
  const centre=centres[i],point=sample.points[index];
  const absolute=p=>centre.map((q,k)=>q+p[1+k]);
  const pos=absolute(point),tip=pos.map((q,k)=>q+.25*point[4+k]);
  return {i,centre,origin:screen(centre),pos,tip:screen(tip),color:i?"#c4a7ff":aqua,
          path:sample.points.map(p=>screen(absolute(p)))}
 });
 const distance=hypot(...tracks[0].pos.map((x,j)=>x-tracks[1].pos[j]));
 set("PairDistance","Separation "+sign(distance,4)+" λ₀");
 tracks.sort((a,b)=>a.origin[2]-b.origin[2]);
 for(const {origin,centre} of tracks){
  const [x,y,z]=origin;
  const local=p=>{
   const v=screen(p.map((u,k)=>centre[k]+radius*u));
   return [v[0],v[1],v[2]-z]
  };
  globe(g,x,y,R,local,false);dot(g,x,y,2,mist)
 }
 // Draw both polylines above the translucent guides so a tilted view
 // never loses a marker behind the other sampling sphere.
 line(g,tracks.map(t=>t.path[index]),mist,1,[3,5]);
 for(const {i,path,tip,color} of tracks){
  const [x,y]=path[index];
  line(g,path,color+"55",1.5);
  line(g,path.slice(0,index+1),color,2.3);
  dot(g,path[0][0],path[0][1],5,color,true);
  arrow(g,x,y,tip[0]-x,tip[1]-y,color,2);
  dot(g,x,y,5.5,"#06101d");dot(g,x,y,3.6,"white");
  label(g,"Box "+(i+1),i?w-4:4,10,color,i?"right":"left",12,true)
 }
 // Show the global orientation even when the spheres overlap.
 for(let j=0;j<3;j++){
  const v=[0,0,0];v[j]=1;
  const [x,y]=project(v),cx=27,cy=h-26;
  line(g,[[cx,cy],[cx+17*x,cy-17*y]],mist,1.1);
  label(g,"xyz"[j],cx+23*x,cy-23*y,mist,"center",10)
 }
}
