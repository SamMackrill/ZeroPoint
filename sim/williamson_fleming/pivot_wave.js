// The straight packet is an independent linear control. It shares only
// the player and chart conventions with the collision measurements.
const packetLabel=(wave,key)=>key==="continuum"?"Continuum":
 sign(wave.wavelength/wave.runs[key].h,wave===packet.waves.short?0:1);
let profileMax=0;

$("Slow").onclick=()=>{
 $("Wavelength").value="short";
 where[4]=24;displayMode(4);scrollToView()
};
$("Wavelength").onchange=()=>{
 where[4]=$("Wavelength").value==="short"?24:2;
 refresh()
};
$("Spacing").onchange=()=>refresh();

function freePacket(){
 hist=packet.waves[$("Wavelength").value];
 const selected=$("Spacing").value||"1";
 const grids=Object.keys(hist.runs).filter(k=>k!=="continuum");
 options("Spacing",grids.map(k=>[k,packetLabel(hist,k)+" cells per wave"]));
 $("Spacing").value=selected;
 active=hist.runs[selected];other=hist.runs.continuum;
 runTimes=active.rows.map(r=>r[0]);
 // Use a common vertical scale at this wavelength, including all times
 // and all grid spacings. No rescaling of a diminishing remnant.
 profileMax=max(...Object.values(hist.runs).map(r=>max(...r.profiles.map(p=>max(...p)))));
 set("Question","Can an unbound wave look trapped? This prepared longitudinal packet starts with a pivot field. It travels along a straight line in a linear dipole medium. Watch it cross the shaded interval.");
 set("Meta","1D · h = "+sign(active.h,7)+" λ₀ · "+packetLabel(hist,selected)+" cells per wave");
 const half=active.rows.findIndex(r=>r[1]<.5);
 const stops=[["Launch",0]];
 if(hist===packet.waves.short)stops.push(["24 T₀",hist.times.indexOf(24)]);
 if(half>0)stops.push(["Grid half out",half]);
 stops.push([hist.times.at(-1)+" T₀",runTimes.length-1]);
 configurePlayer(stops,nearest(runTimes,where[4]))
}

function packetTable(){
 const body=$("PacketRows");
 body.replaceChildren();
 const reference=other.rows[frame][2];
 set("PacketCaption","At "+hist.times[frame]+" T₀, for a fixed wavelength of "+hist.wavelength+
  " λ₀. Halving the cell size also reduces the integration step when the wave stability limit requires it.");
 for(const [key,r] of Object.entries(hist.runs)){
  const [,fraction,x]=r.rows[frame];
  addRow(body,[packetLabel(hist,key),pc(r.group_speed,3)+" c",sign(x,6),pc(fraction,5),
   r.continuum?"—":sign(abs(x-reference),6),r.continuum?"—":abs(r.group_speed-other.group_speed).toExponential(2)],r===active,
   r.continuum?null:()=>{$("Spacing").value=key;refresh();scrollToView()})
 }
}
$("PacketRows").closest("details").ontoggle=()=>{if(mode===4)packetTable()};

function drawProfile(){
 const [g,w,h]=plotCanvas($("Profile"));
 if(w<100)return;
 const [start,end]=hist.span,dx=(end-start)/active.profiles[0].length;
 const left=46,right=w-13,bottom=h-30,top=25;
 const X=x=>left+(right-left)*(x-start)/(end-start);
 const Y=q=>bottom-(bottom-top)*q/profileMax;
 const a=X(-packet.half_width),b=X(packet.half_width);
 g.fillStyle="#18394e";g.fillRect(a,top,b-a,bottom-top);
 for(const x of [a,b])line(g,[[x,top],[x,bottom]],"#6995aa",1,[4,4]);
 for(const q of [0,.5*profileMax,profileMax]){
  label(g,pc(q,1),left-6,Y(q),mist,"right",10);
  line(g,[[left,Y(q)],[right,Y(q)]],gridInk)
 }
 const ticks=hist===packet.waves.short?[-2,0,2,4,6]:[0,5,10,15,20];
 for(const x of ticks){
  label(g,x+(x===ticks.at(-1)?" λ₀":""),X(x),bottom+14,mist);
  line(g,[[X(x),top],[X(x),bottom]],gridInk)
 }
 label(g,"Window",(a+b)/2,11,mist,"center",11,true);
 for(const [r,col] of [[active,aqua],[other,orange]]){
  const profile=r.profiles[frame],centre=X(r.rows[frame][2]);
  const xy=profile.map((q,i)=>[X(start+(i+.5)*dx),Y(q)]);
  if(r===active){
   g.beginPath();g.moveTo(left,bottom);
   for(const [x,y] of xy)g.lineTo(x,y);
   g.lineTo(right,bottom);g.closePath();g.fillStyle=col+"2e";g.fill()
  }
  line(g,xy,col,2.2,r===other?[5,5]:[]);
  dot(g,centre,bottom,r===active?4:6,col,r===other)
 }
 set("Bin","Dots mark energy centres  ·  "+sign(dx,3)+" λ₀ per bin  ·  window ±"+packet.half_width+" λ₀")
}

function drawPacket(){
 const [,inside,centre]=active.rows[frame],reference=other.rows[frame],metric=num("PacketMetric");
 drawProfile();
 stats([["Inside · grid",pc(inside,3)],["Inside · continuum",pc(reference[1],3)],
  ["Centre · λ₀",sign(centre,3)],["Group speed",pc(active.group_speed,2)+" c"]]);
 const shortWave=hist===packet.waves.short;
 const half=hist.times[other.rows.findIndex(r=>r[1]<.5)];
 set("Insight",(shortWave?"At 24 T₀ the continuum packet still has "+pc(other.rows[hist.times.indexOf(24)][1],3)+
  " of its energy in the window. ":"At the longer wavelength the packet travels faster. ")+
  "By "+half+" T₀ more than half of the continuum packet has left. There is no orbit. A retention measurement alone cannot establish confinement.");
 const lines=[["Grid",theme.sea,active.rows.map(r=>r[metric])],
              ["Continuum",theme.amber,other.rows.map(r=>r[metric])]];
 drawPlot(hist.times,lines,{format:metric===1?percentTick:v=>sign(v,2),floor:metric===1?1:.1,
  xFormat:x=>sign(x,0)+(x===hist.times.at(-1)?" T₀":"")});
 if($("PacketRows").closest("details").open)packetTable()
}

function exportPacket(){
 const rows=[["wavelength","cells_per_wave","step","group_speed",...packet.columns]];
 for(const [key,r] of Object.entries(hist.runs)){
  for(const sample of r.rows)rows.push([hist.wavelength,r.continuum?"continuum":hist.wavelength/r.h,
   r.dt,r.group_speed,...sample])
 }
 download(rows,"pivot_free_"+$("Wavelength").value)
}
