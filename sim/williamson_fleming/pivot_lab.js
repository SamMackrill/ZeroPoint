// Every replay uses the recorded solver times. Numerical readouts come
// from the original measurements, independently of the display profiles.
const pivotLab=(()=>{
 const short=/*PIVOT_RUNS*/;
 const long=/*PIVOT_TRACKS*/;
 const clocks=/*PIVOT_RETURN*/;
 const refinement=/*PIVOT_REFINEMENT*/;
 const packet=/*PIVOT_PACKET*/;
 const tail=/*PIVOT_TAIL*/;
 const $=name=>document.getElementById("pv"+name);
 const root=document.getElementById("pivotLab");
 if(document.getElementById("pages"))root.hidden=true;
 const {abs,min,max,hypot,PI,sqrt,round}=Math;
 const clamp=(x,a,b)=>min(b,max(a,x));
 const set=(name,v)=>{if($(name).textContent!==String(v))$(name).textContent=v};
 const num=name=>Number($(name).value);
 const select=(id,i)=>Array.from($(id).children).forEach((b,j)=>b.setAttribute("aria-pressed",String(i===j)));
 const bind=(id,fn)=>Array.from($(id).children).forEach((b,i)=>b.onclick=()=>fn(i));
 const sign=(x,k=2)=>(abs(x)<.5*10**-k?0:x).toFixed(k).replace("-","−");
 const pc=(x,k=2)=>x>0&&x<1.e-20?"≈0%":x>0&&x*100<.5*10**-k?"<"+(10**-k).toFixed(k)+"%":sign(100*x,k)+"%";
 const percentTick=x=>pc(x,x!==0&&abs(x)<.001?3:abs(x)<.01?2:1);
 const pp=x=>(x>=.000005?"+":"")+sign(100*x,3)+" pp";
 const degree=(x,k=1)=>x==null?"—":sign(x,k)+"°";
 const small=x=>x===0?"0":abs(x)<1.e-3?x.toExponential(1):sign(x,3);
 const clock=t=>t.toFixed(3)+" T₀";
 const nearest=(a,x)=>a.reduce((k,v,i)=>abs(v-x)<abs(a[k]-x)?i:k,0);
 const largest=a=>a.indexOf(max(...a));
 const row=(fields,t)=>Object.fromEntries(fields.map((name,i)=>[name,t[i]]));
 const nearestRow=(a,x)=>nearest(a.map(p=>p.t),x);
 const options=(id,items)=>$(id).replaceChildren(...items.map(([v,s])=>new Option(s,v)));
 const colours=()=>{
  const el=$("Chart");
  const get=k=>{
   el.style.color="var(--"+k+")";
   const value=getComputedStyle(el).color;
   el.style.color="";
   return value
  };
  return {ink:get("ink"),sub:get("sub"),line:get("line"),sea:get("sea"),
          blue:get("blue"),lilac:get("lilac"),amber:get("amber"),soft:get("soft")}
 };
 const aqua="#63ebdf",orange="#ffba7a",mist="#b1ccdf",gridInk="#25445a";
 const labels={vacuum:"Vacuum",seed:"Supplied Π",absorber:"Vacuum · absorber",linear:"Linear dipoles",
  weak:"Low drive",soft:"High drive",half:"Half step",wide:"Wider box",open:"High · absorber"};
 const nameOf=id=>labels[id]||"High drive";
 const gridName=x=>x==="wide"?"96³ · wide":x==="half"?"64³ · half step":
  x==="half192"?"192³ · half step":x+"³";
 const allGrids=Object.keys(long.runs).filter(k=>k.endsWith("_on_same")).map(k=>k.split("_")[0]);
 const meshes=allGrids.filter(x=>Number.isInteger(+x)).sort((a,b)=>a-b);
 const traceGrids=meshes.filter(k=>long.runs[k+"_on_same"].cohorts.length);
 const times=long.times;
 const hand=()=>same?"same":"opposite";
 const run=(grid,on)=>long.runs[grid+(on?"_on_":"_off_")+hand()];
 const single=(grid,on)=>long.single[grid+(on?"_on":"_off")];
 const series=(r,f)=>r.rows.map(x=>x[long.columns.indexOf(f)]);
 let mode=0,same=true,frame=0,play=0,last=0,progress=0,serial=0;
 let playingPair=false,pairProgress=1;
 let theme,stops=[],runTimes=[],hist=[],example,active,other,chart,images;
 const exampleGrid=refinement.reference.key.split("_")[0];
 let where=[.8,24,1,20,24,24],selectedGrid=["",meshes.at(-1),exampleGrid,"64","",String(tail.grids.at(-1))];
 let currentKey="",loading=false;
 const u8=async blob=>{
  const bytes=Uint8Array.from(atob(blob),c=>c.charCodeAt(0));
  const unzip=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
  return new Int8Array(await new Response(unzip).arrayBuffer())
 };
 function loadImages(id,parts){
  if(currentKey===id&&images)return;
  images=null;currentKey=id;
  loading=true;$("Load").hidden=false;set("Load","Reading fields…");
  $("Play").disabled=true;
  const request=serial;
  Promise.all(parts.map(async ([name,blob,count])=>{
   const bytes=await u8(blob);
   if(bytes.length!==count)throw new Error("Incomplete replay");
   return [name,bytes]
  })).then(entries=>{
   if(request!==serial)return;
   images=Object.fromEntries(entries);loading=false;$("Load").hidden=true;$("Play").disabled=false;draw()
  }).catch(()=>{
   if(request!==serial)return;
   loading=false;currentKey="";$("Play").disabled=false;
   set("Load","The maps need a browser with gzip decompression. The plots and data remain available.")
  })
 }
 function plotCanvas(el){
  const w=el.clientWidth,h=el.clientHeight,k=min(2,window.devicePixelRatio||1);
  if(el.width!==round(w*k)||el.height!==round(h*k)){el.width=round(w*k);el.height=round(h*k)}
  const g=el.getContext("2d");g.setTransform(k,0,0,k,0,0);g.clearRect(0,0,w,h);
  return [g,w,h]
 }
 function line(g,pts,col,width=1,dashes=[]){
  if(!pts.length)return;
  g.setLineDash(dashes);g.lineJoin="round";g.lineCap="round";g.beginPath();
  g.moveTo(...pts[0]);for(let j=1;j<pts.length;j++)g.lineTo(...pts[j]);
  g.strokeStyle=col;g.lineWidth=width;g.stroke();g.setLineDash([])
 }
 function dot(g,x,y,r,col,hollow=false){
  g.beginPath();g.arc(x,y,r,0,2*PI);
  if(hollow){g.lineWidth=1.5;g.strokeStyle=col;g.stroke()}else{g.fillStyle=col;g.fill()}
 }
 function label(g,text,x,y,col,align="center",size=11,bold=false){
  g.fillStyle=col;g.font=(bold?"600 ":"")+size+"px 'Segoe UI',system-ui,sans-serif";
  g.textAlign=align;g.textBaseline="middle";g.fillText(text,x,y)
 }
 function arrow(g,x,y,u,v,col,width=1.4){
  const length=hypot(u,v);
  if(length<1)return;
  const head=min(length*.45,4.3),a=head*u/length,b=head*v/length;
  line(g,[[x,y],[x+u,y+v]],col,width);
  line(g,[[x+u-a-b*.57,y+v-b+a*.57],[x+u,y+v],[x+u-a+b*.57,y+v-b-a*.57]],col,width)
 }
 function legend(id,lines){
  $(id).replaceChildren(...lines.map(([text,color])=>{
   const item=document.createElement("span"),swatch=document.createElement("i");
   swatch.style.background=color;item.append(swatch,text);return item
  }))
 }
 function stats(items){
  Array.from($("Measures").children).forEach((d,i)=>{
   const [name,v]=items[i],a=d.firstElementChild,b=d.lastElementChild;
   if(a.textContent!==name)a.textContent=name;
   if(b.textContent!==v)b.textContent=v
  })
 }
 function addRow(table,values,highlight=false,action=null){
  const tr=document.createElement("tr");if(highlight)tr.setAttribute("aria-current","true");
  values.forEach((v,i)=>{
   const td=document.createElement("td");
   if(!i&&action){
    const b=document.createElement("button");b.textContent=v;b.onclick=action;td.append(b)
   }else td.textContent=v;
   tr.append(td)
  });
  table.append(tr)
 }
 function scrollToView(){$("Mode").scrollIntoView({block:"start"})}
 function pause(){
  if(play)cancelAnimationFrame(play);
  playingPair=false;play=last=0;set("Play","▶ Play");set("PairPlay","▶ Play")
 }
 function seek(i){
  frame=clamp(i,0,runTimes.length-1);
  where[mode]=mode===2?frame/max(1,runTimes.length-1):runTimes[frame];
  $("Seek").value=frame;
  $("Seek").setAttribute("aria-valuetext",clock(runTimes[frame]));
  set("Time",clock(runTimes[frame]));
  select("Stops",stops.findIndex(([,index])=>index===frame));
  draw()
 }
 function tick(now){
  if(last)progress+=min(.1,(now-last)/1000)*num("Speed")/(mode===1||mode>=4?18:9);
  last=now;
  const i=nearest(runTimes,runTimes[0]+progress*(runTimes.at(-1)-runTimes[0]));
  if(i!==frame)seek(i);
  if(progress>=1){pause();return}
  play=requestAnimationFrame(tick)
 }
 function configurePlayer(presets,start){
  $("Seek").max=runTimes.length-1;
  stops=presets;
  $("Stops").replaceChildren(...presets.map(([name,i])=>{
   const b=document.createElement("button");b.textContent=name;
   b.onclick=()=>{pause();seek(i)};return b
  }));
  seek(start)
 }
 $("Play").onclick=()=>{
  if(playingPair)pause();
  if(play){pause();return}
  if(frame===runTimes.length-1)seek(0);
  progress=(runTimes[frame]-runTimes[0])/(runTimes.at(-1)-runTimes[0]);
  set("Play","Ⅱ Pause");play=requestAnimationFrame(tick)
 };
 $("Seek").oninput=()=>{pause();seek(num("Seek"))};
 function displayMode(i){
  pause();mode=i;serial++;select("Mode",i);
  if(mode!==2)cameraControls(false);
  for(const [name,which] of [["Medium",0],["Views",0],["FormInfo",0],["Metric",0],["BudgetView",1],
    ["LongInfo",1],["RetainMetric",1],["TraceControls",2],["Angle",2],["TurnInfo",2],
    ["ClockMetric",3],["ClockInfo",3],["ClockView",3],["Wavelength",4],["Spacing",4],
    ["PacketMetric",4],["PacketView",4],["PacketInfo",4],["Launch",5],["EscapeInfo",5],
    ["EscapeMetric",5],["HeatScale",5]]){
   $(name).hidden=which!==i
  }
  $("Screen").hidden=i!==0&&i!==2&&i!==5;$("Grid").hidden=i===0||i===4;$("Scale").hidden=i!==0;
  $("Law").hidden=$("Box").hidden=i!==2&&i!==3;
  $("Hand").hidden=i===4;
  $("Spread").hidden=true;
  $("Chart").classList.remove("passive");
  if(!$("Grid").hidden){
   const choices=i===1?allGrids:i===3?clocks.grids.map(String):i===5?tail.grids.map(String):traceGrids;
   options("Grid",choices.map(x=>[x,gridName(x)]));
   $("Grid").value=choices.includes(selectedGrid[i])?selectedGrid[i]:choices[0]
  }
  refresh()
 }
 function refresh(peak=false){
  pause();serial++;loading=false;
  $("Load").hidden=$("NoTrace").hidden=true;
  $("Sample").hidden=true;
  $("CSV").disabled=$("Play").disabled=false;
  $("Player").hidden=$("Stops").hidden=$("Chart").hidden=$("Legend").hidden=false;
  $("Angle").hidden=mode!==2;
  select("Hand",same?0:1);
  if(mode===0)formation(peak);
  else if(mode===1)retention();
  else if(mode===2)journey();
  else if(mode===3)forecast();
  else if(mode===4)freePacket();
  else followEscape()
 }
 bind("Mode",displayMode);
 bind("Hand",i=>{same=i===0;refresh()});
 $("Grid").onchange=()=>{selectedGrid[mode]=$("Grid").value;refresh()};
 $("Medium").onchange=()=>refresh(true);
 for(const name of ["Law","Box","Window","Projection"])$(name).onchange=()=>refresh();
 for(const name of ["Plane","Compare","Arrows","Metric","RetainMetric","SpreadLaw","Threshold","Angle","ClockMetric","PacketMetric"]){
  $(name).onchange=()=>{pause();draw()}
 }


 // The 2D maps are central slices. All reported energies use native 3D samples.
 function formation(peak){
  const name=$("Medium").value,id=name+"_"+hand();
  active=short.runs[id];
  hist=active.rows.map(r=>row(short.columns,r));
  runTimes=hist.map(r=>r.t);
  if($("Metric").value==="sectors"&&hist[0].longitudinal==null)$("Metric").value="pivot";
  $("Metric").querySelector('[value="sectors"]').disabled=hist[0].longitudinal==null;
  const pos=largest(hist.map(r=>r.pivot)),blank=hist[pos].pivot<1e-20;
  const critical=blank?largest(hist.map(r=>abs(r.alignment))):pos;
  const atStart=peak?blank?nearest(runTimes,.75):name==="seed"?nearest(runTimes,.38):pos:nearest(runTimes,where[0]);
  const question={
   vacuum:"Williamson’s vacuum equations. The two circular packets start with no pivot and no electric divergence. Can their overlap generate Π?",
   seed:"Positive control. Each packet starts with a supplied pulse of Π. The signs are opposite. Watch how the pivot and the longitudinal electric field exchange energy.",
   absorber:"Boundary control. The packets start with no pivot. Damping the field near the walls can create electric divergence and a spurious pivot signal.",
   linear:"Experimental coupling to linear dipoles. The stiffness stays constant. The packets start transverse and Π starts at zero.",
   weak:"Experimental coupling to nonlinear dipoles at low drive. The electric field can develop divergence as the dipoles soften.",
   soft:"Experimental coupling to nonlinear dipoles. Two waves start with no pivot. Watch where positive and negative Π appear as the packets meet.",
   open:"Experimental coupling to nonlinear dipoles with absorbing walls. Compare the high-drive run without damping to isolate the boundary effect."
  };
  set("Question",question[name]);
  set("LeftLabel","Signed pivot Π");
  set("Meta","64³  ·  "+(active.trial.damping?"absorbing layer":"periodic box")+"  ·  "+(active.config.b17_pivot?"vacuum":"dipoles")+"  ·  A = "+active.config.amplitude);
  formTable();
  const panels=hist.length*short.planes.length;
  loadImages(id,[["layers",active.movie.layers,panels*short.layers.length*short.size**2],
                 ["arrows",active.movie.arrows,panels*short.arrows.length*64]]);
  const buttons=[["Launch",0],["Overlap",nearest(runTimes,.75)]];
  if(!blank&&critical!==0)buttons.push(["Peak Π",critical]);
  if(!blank&&name!=="seed"&&name!=="absorber")buttons.push(["Peak ΔΠ",largest(hist.map(r=>r.difference))]);
  buttons.push(["End",hist.length-1]);
  configurePlayer(buttons,atStart)
 }
 function formTable(){
  const body=$("FormRows");body.replaceChildren();
  for(const [key,run] of Object.entries(short.runs)){
   if(run.config.same_helicity!==same)continue;
   const name=key.split("_")[0],rows=run.rows.map(r=>row(short.columns,r));
   const top=rows[largest(rows.map(r=>r.pivot))];
   const selectRun=()=>{$("Medium").value=name;refresh(true);scrollToView()};
   addRow(body,[nameOf(name),run.config.n+"³",top.pivot<1e-20?"—":top.t.toFixed(3),pc(top.pivot,3),
     pc(top.solo,3),pc(max(...rows.map(r=>r.difference)),3)],run===active,run.movie?selectRun:null)
  }
  const peak=key=>max(...short.runs[key+"_"+hand()].rows.map(r=>r[short.columns.indexOf("pivot")]));
  const spread=label=>sign(100*abs(peak("soft")-peak(label)),4);
  const grids=Object.keys(short.runs).filter(k=>/^soft\d+_same$/.test(k)).map(k=>k.split("_")[0]).sort((a,b)=>+a.slice(4)-b.slice(4));
  const [a,b]=grids.slice(-2);
  set("FormControl","For high drive at fixed spacing, moving the periodic walls changed the peak by "+
    spread("wide")+" percentage points. Halving the time step changed it by "+spread("half")+
    ". Changing the grid from "+gridName(a.slice(4))+" to "+gridName(b.slice(4))+
    " in the original box changed it by "+sign(100*abs(peak(a)-peak(b)),4)+".")
 }
 const cold=[[8,25,40],[12,51,70],[5,120,139],[34,197,187],[159,255,225]];
 const warm=[[8,25,40],[61,36,61],[142,56,71],[239,119,66],[255,222,136]];
 const heat=[[8,25,40],[23,56,111],[66,79,161],[56,174,201],[243,252,201]];
 function tint(x,isEnergy){
  const stops=isEnergy?heat:x<0?warm:cold;
  const t=clamp(sqrt(abs(x))*4,0,4),i=min(3,Math.floor(t)),f=t-i;
  return stops[i].map((v,k)=>round(v+(stops[i+1][k]-v)*f))
 }
 const tile=document.createElement("canvas"),size=short.size;
 tile.width=tile.height=size;
 const context=tile.getContext("2d"),pixels=context.createImageData(size,size);
 const square=q=>q*abs(q)/(127*127);
 const sensor={};
 function mapValues(key){
  const m=active.movie,pane=frame*2+num("Plane"),count=size*size;
  const layer=short.layers.indexOf(key);
  const base=(pane*short.layers.length+layer)*count,scale=m.scale[layer];
  const values=Array.from({length:count},(_,i)=>scale<=1.e-10?0:square(images.layers[base+i])*scale);
  return {values,scale}
 }
 function imagePanel(id,key,commonScale){
  const el=$(id),[g,w,h]=plotCanvas(el);
  const side=min(w-9,h-12),left=(w-side)/2,top=(h-side)/2;
  const data=mapValues(key),scale=commonScale||data.scale;
  sensor[id]={left,top,side,values:data.values,key};
  for(let i=0;i<data.values.length;i++){
   pixels.data.set(tint(data.values[i]/scale,key==="energy"),i*4);
   pixels.data[4*i+3]=255
  }
  context.putImageData(pixels,0,0);
  g.imageSmoothingEnabled=true;g.drawImage(tile,left,top,side,side);
  g.strokeStyle=gridInk;g.lineWidth=1;g.strokeRect(left,top,side,side);
  for(let k=1;k<4;k++){
   const q=side*k/4;
   line(g,[[left+q,top],[left+q,top+side]],"#a6cdf01c",1,[2,4]);
   line(g,[[left,top+q],[left+side,top+q]],"#a6cdf01c",1,[2,4])
  }
  if(id==="Right"&&$("Arrows").value!=="none"){
   const base=(frame*2+num("Plane"))*256,how=$("Arrows").value;
   for(let k=0;k<64;k++){
    const q=j=>square(images.arrows[base+4*k+j]);
    const u=(how==="extra"?0:q(0))+(how==="cross"?0:q(2));
    const v=(how==="extra"?0:q(1))+(how==="cross"?0:q(3));
    const length=hypot(u,v);
    if(length<.0001)continue;
    const cx=left+(k%8+.5)*side/8,cy=top+(Math.floor(k/8)+.5)*side/8;
    const scale=side/8*.81*min(1,length**.3)/length;
    const a=u*scale,b=-v*scale;
    arrow(g,cx-a/2,cy-b/2,a,b,"#072235c9",2.7);
    arrow(g,cx-a/2,cy-b/2,a,b,"#f2faff",1.1)
   }
  }
  const plane=short.planes[num("Plane")];
  label(g,plane==="xz"?"x":"y",left+9,top+10,mist,"center",10);
  label(g,plane==="xz"?"z":"x",left+side-9,top+side-10,mist,"center",10);
  if(max(...data.values.map(abs))<1e-10){
   g.fillStyle="#081928cc";g.fillRect(left+1,h/2-13,side-2,26);
   label(g,"Below 10⁻¹⁰",w/2,h/2,mist,"center",11)
  }
 }
 function probe(e){
  if(mode===5){probeEscape(e);return}
  if(mode||!images||loading)return;
  const left=sensor.Left,right=sensor.Right;if(!left||!right)return;
  const map=e.currentTarget===$("Left")?left:right;
  const x=clamp(Math.floor(size*(e.offsetX-map.left)/map.side),0,size-1);
  const y=clamp(Math.floor(size*(e.offsetY-map.top)/map.side),0,size-1);
  const pos=i=>sign(((i+.5)/size-.5)*2*short.limit,2),index=y*size+x;
  set("Pointer",(num("Plane")?"x, y":"z, x")+" ("+pos(x)+", "+pos(size-1-y)+") λ₀  ·  Π "+
      small(left.values[index])+"  ·  "+({energy:"u",difference:"ΔΠ",divergence:"∇·E",solo:"Π₁+Π₂"})[right.key]+" "+small(right.values[index]))
 }
 for(const id of ["Left","Right"]){
  $(id).addEventListener("pointermove",probe);$(id).addEventListener("pointerdown",probe)
 }
 function drawFields(){
  const r=hist[frame],name=$("Medium").value,view=$("Compare").value;
  const labels={energy:"Energy density",solo:"Solo fields added",difference:"Interaction ΔΠ",divergence:"Electric divergence"};
  set("RightLabel",labels[view]);
  $("Left").setAttribute("aria-label","Positive and negative pivot field on the central slice");
  $("Right").setAttribute("aria-label",labels[view]+" with projected energy current");
  const m=active.movie;
  if(images){
   const common=view==="difference"||view==="solo"?max(m.scale[1],m.scale[short.layers.indexOf(view)]):0;
   imagePanel("Left","pivot",common);imagePanel("Right",view,common)
  }
  set("LeftNote",num("Plane")?"End view · x–y":"Side view · x–z");
  set("RightNote",$("Arrows").selectedOptions[0].text);
  set("Pointer",view==="energy"?"Touch a slice to read its values":"Each side spans 2.16 λ₀");
  stats([["Pivot in cube",pc(r.pivot,3)],["Solo fields added",pc(r.solo,3)],
         ["ΔΠ norm²",pc(r.difference,3)],["Current tilt",degree(r.tilt_deg)]]);
  const messages={
   vacuum:"The light overlaps, but Π stays at roundoff. In these equations, transverse light alone cannot start the pivot wave.",
   seed:"The current changes direction even in a linear system. Adding the two solo fields reproduces the joint pivot. Try the longitudinal energy chart.",
   absorber:"The absorber creates a small signal even for a single packet. Adding the solo fields accounts for it. Compare Vacuum · no seed.",
   linear:"The dipoles respond linearly. They preserve the transverse launch and the scalar stays at roundoff.",
   weak:"A small pivot appears when the dipole stiffness varies with amplitude. The solo fields account for only part of it.",
   soft:"The nonlinear dipoles drive Π even for a single packet. Select Interaction alone to see the part that requires both packets.",
   open:"This includes the effect of the walls. Compare Softening · high drive for the same launch in the periodic box."
  };
  const metric=$("Metric").value;
  set("Insight",metric==="signs"?
    "The two curves coincide. These launches have a symmetry that pairs opposite signs of Π. Charge in Williamson’s equations depends on how Π changes in time.":
    metric==="rho_x"||metric==="rho_z"?
    "The divergence follows the rate of change of Π with opposite sign. In a fixed region, if Π returns to its starting value after a cycle, the average electric divergence is zero.":messages[name]);
  let specs,format=percentTick,signed=false;
  if(metric==="pivot")specs=[["Joint field",theme.sea,"pivot"],["Solo sum",theme.lilac,"solo"]];
  else if(metric==="signs")specs=[["Π > 0",theme.sea,"positive"],["Π < 0",theme.amber,"negative"]];
  else if(metric==="difference")specs=[["ΔΠ norm²",theme.amber,"difference"]];
  else if(metric==="sectors")specs=[["Π",theme.sea,"pivot_box"],["Longitudinal E",theme.lilac,"longitudinal"],
    ["Sum",theme.amber,r=>r.pivot_box+r.longitudinal]];
  else if(metric==="tilt_deg"){specs=[["Mean tilt",theme.blue,metric]];format=x=>degree(x,0)}
  else{
   signed=true;format=small;
   specs=metric==="alignment"?[["√s ∫ E · B",theme.blue,metric]]:
    [["∫ Π",theme.sea,metric.replace("rho","pi")],["∫ ∇ · E",theme.amber,metric]]
  }
  const curves=specs.map(([n,col,field])=>[n,col,hist.map(r=>typeof field==="function"?field(r):r[field])]);
  $("Sample").hidden=["pivot","difference","tilt_deg"].includes(metric);
  set("Sample",curves.map(([n,,q])=>n+"  "+(signed?small(q[frame]):pc(q[frame],3))).join("   ·   "));
  drawPlot(runTimes,curves,{format,signed,floor:format===small ? .001 : metric==="tilt_deg" ? 1 : .0001})
 }


 function retention(){
  const grid=$("Grid").value;
  active=run(grid,true);other=run(grid,false);
  runTimes=series(active,"t");
  set("Question","In the high-drive medium, does the extra current keep energy near the collision? Both runs start with Π = 0 and use the same absorbing walls.");
  set("Meta",gridName(grid)+"  ·  h = "+sign(active.config.box_length/active.config.n,4)+" λ₀  ·  24 T₀");
  const audit=max(active.audit.error,other.audit.error);
  set("Audit","After adding the measured energy removed by the absorber, the larger whole-domain energy imbalance for these two runs is "+pc(audit,5)+" of launch energy.");
  showSpectrum(grid);
  configurePlayer([0,2,8,24].map(t=>[t===0?"Launch":t+" T₀",times.indexOf(t)]),nearest(runTimes,where[1]))
 }
 const bandCache=new WeakMap();
 function bandPower({spectrum}){
  if(bandCache.has(spectrum))return bandCache.get(spectrum);
  const sums=spectrum[0].slice(1).fill(0);
  for(let i=1;i<spectrum.length;i++){
   const p=spectrum[i-1],q=spectrum[i];
   for(let j=0;j<sums.length;j++)sums[j]+=(p[j+1]+q[j+1])*(q[0]-p[0])/2
  }
  const duration=spectrum.at(-1)[0]-spectrum[0][0];
  const [total,short,grid,kineticGrad,electric,electricGrad,magnetic,pi]=sums.map(v=>v/duration);
  const power={total,short,grid,long:total-short,kineticGrad,electric,electricGrad,magnetic,pi};
  bandCache.set(spectrum,power);return power
 }
 function showSpectrum(key){
  const body=$("ModeRows");body.replaceChildren();
  for(const grid of allGrids){
   const a=bandPower(run(grid,true)),b=bandPower(run(grid,false));
   addRow(body,[gridName(grid),pc(a.short/a.total),pc(b.short/b.total),pc(a.grid/a.total),pc(b.grid/b.total)],grid===key)
  }
  const a=bandPower(active),b=bandPower(other);
  set("ModeFinding","For "+gridName(key)+", waves spanning three cells or less on one axis account for "+pc(a.grid/a.total)+
   " of dipole kinetic energy with the pivot and "+pc(b.grid/b.total)+" without. This check uses native dipole velocities. It excludes potential energy and cannot establish binding.")
 }
 function drawBands(){
  if(mode!==1||!$("Spatial").open||root.hidden)return;
  const band=$("Band").value,key=$("Grid").value;
  const power=on=>meshes.map(k=>bandPower(run(k,on))[band]);
  drawPlot(meshes.map(Number),[["Pivot on",theme.sea,power(true)],["Pivot off",theme.lilac,power(false)]],
   {format:percentTick,grid:true,index:meshes.indexOf(key),canvas:"ModeChart",legend:"ModeLegend"});
  set("ModeValue",gridName(key)+" · "+pc(bandPower(active)[band],4)+" of launch energy with the pivot and "+
   pc(bandPower(other)[band],4)+" without."+(meshes.includes(key)?"":" This control is outside the fixed-box series."))
 }
 $("Band").onchange=drawBands;
 $("Spatial").ontoggle=drawBands;
 $("ModesCSV").onclick=()=>{
  const rows=[["trial","pivot_enabled",...long.spectrum_columns]];
  for(const grid of allGrids)for(const enabled of [true,false]){
   for(const a of run(grid,enabled).spectrum)rows.push([grid,+enabled,...a])
  }
  download(rows,"pivot_spectrum_"+hand())
 };
 $("SingleCSV").onclick=()=>{
  const rows=[["trial","pivot_enabled","U0",...long.columns]];
  for(const grid of allGrids)for(const enabled of [true,false]){
   const control=single(grid,enabled);
   for(const a of control.rows)rows.push([grid,+enabled,control.audit.U0,...a])
  }
  download(rows,"pivot_single_pulse")
 };
 function tableForTime(){
  const body=$("LongRows"),key=$("Grid").value;
  body.replaceChildren();
  const region=x=>run(x,true).rows[frame][1];
  for(const grid of allGrids){
   const r=run(grid,true).rows[frame],off=run(grid,false).rows[frame][1];
   const solo=on=>pc(single(grid,on).rows[frame][1],3);
   addRow(body,[gridName(grid),pc(r[1],3),pc(off,3),pp(r[1]-off),pc(r[4],3),pc(r[3],3),solo(true),solo(false)],grid===key,
    ()=>{chooseGrid(grid);scrollToView()})
  }
  const delta=(a,b)=>sign(100*abs(region(a)-region(b)),4);
  const [a,b]=meshes.slice(-2);
  const refinement=a?" The "+gridName(a)+" and "+gridName(b)+" grids differ by "+delta(a,b)+" percentage points.":"";
  const controls=["64","half","wide"].every(k=>allGrids.includes(k))?
    " At the 64³ spacing, widening the box changes retention by "+delta("64","wide")+
    " points and halving the step changes it by "+delta("64","half")+" points.":"";
  const fine=allGrids.includes("half192")?" At 192³, halving the step changes retention by "+
    delta("192","half192")+" points.":"";
  set("LongControl","Pivot on at "+clock(runTimes[frame])+"."+refinement+controls+fine)
 }
 function chooseGrid(grid){
  $("Grid").value=grid;selectedGrid[mode]=grid;refresh()
 }
 function drawBudget(a,b){
  const [g,w,h]=plotCanvas($("Budget"));
  const curtain=1.01*max(a.region,b.region,1e-9),right=w-62,left=69;
  const channels=[["Electromagnetic",theme.blue,"em"],["Dipoles",theme.lilac,"dipoles"],["Pivot",theme.sea,"pivot"]];
  set("BudgetScale","Scale · 0 to "+pc(curtain,2));
  legend("EnergyKey",channels);
  for(let j=0;j<=4;j++){
   const fraction=j/4;
   const x=left+(right-left)*fraction;
   line(g,[[x,12],[x,h-27]],theme.line);
   if(w>=460||j%2===0)label(g,pc(curtain*fraction,curtain<.2?2:1),x,h-12,theme.sub,"center",10)
  }
  for(const [r,y,id] of [[a,36,"Pivot on"],[b,91,"Pivot off"]]){
   label(g,id,0,y,theme.ink,"left",12,true);
   g.fillStyle=theme.soft;g.fillRect(left,y-14,right-left,28);
   let x=left;
   for(const [,color,key] of channels){
    const size=r[key]/curtain*(right-left);g.fillStyle=color;g.fillRect(x,y-14,size,28);x+=size
   }
   label(g,pc(r.region),w-1,y,theme.ink,"right",11,true)
  }
 }
 // Compare sensitivity at each common observation, without inferring
 // continuum error from agreement between two finite grids.
 function refinementGaps(){
  const on=$("SpreadLaw").value==="on";
  const records=["128","160","192","half192"].map(k=>run(k,on).rows);
  return times.map((t,j)=>{
   const [a,b,c,d]=records.map(rows=>rows[j]);
   return [t,c[0],d[0],a[1],b[1],c[1],d[1],100*abs(b[1]-a[1]),100*abs(c[1]-b[1]),100*abs(d[1]-c[1])]
  })
 }
 const firstCrossing=rows=>rows.findIndex(r=>r[8]>num("Threshold"));
 $("Crossing").onclick=()=>{
  const index=firstCrossing(refinementGaps());
  if(index>=0){pause();seek(index)}
 };
 function drawGaps(){
  const rows=refinementGaps(),first=firstCrossing(rows);
  const lines=[["128³ to 160³",theme.lilac,rows.map(r=>r[7])],["160³ to 192³",theme.sea,rows.map(r=>r[8])],
               ["192³ half step",theme.amber,rows.map(r=>r[9])]];
  $("Crossing").disabled=first<0;
  const limit=num("Threshold");
  set("Insight","Absolute gaps in the two-pulse retention with the pivot "+$("SpreadLaw").value+
   ". The 160³ to 192³ gap "+(first<0?"never exceeds "+limit+" pp.":"first exceeds "+limit+" pp at "+clock(rows[first][1])+".")+
   " These gaps measure sensitivity to the grid and time step. The bars above follow the selected grid.");
  set("Sample",lines.map(([name,,values])=>name+" "+sign(values[frame],4)+" pp").join("  ·  "));
  drawPlot(times,[...lines,["Cutoff",theme.sub,times.map(()=>limit)]],{format:q=>sign(q,2)+" pp"})
 }
 function drawRetention(){
  const a=row(long.columns,active.rows[frame]),b=row(long.columns,other.rows[frame]);
  const diff=a.region-b.region;
  stats([["Pivot on",pc(a.region,3)],["Pivot off",pc(b.region,3)],["Change",pp(diff)],["In Π alone",pc(a.pivot,3)]]);
  drawBudget(a,b);
  drawBands();
  const count=meshes.filter(k=>run(k,true).rows[frame][1]>run(k,false).rows[frame][1]).length;
  const msg=times[frame]===0?"The two initial states have equal energy. The packets extend slightly outside the measurement cube.":
   "Near "+times[frame]+" T₀ the pivot run retains more energy on "+count+" of "+meshes.length+
   " fixed-box grids. "+(count&&count<meshes.length?"Even the sign of the change depends on grid size. ":"The amount retained varies with cell size. ")+
   "Use Compare grid sizes to check the trend.";
  set("Insight",msg);
  const key=$("RetainMetric").value,picked=$("Grid").value;
  const units=percentTick;
  $("Spread").hidden=key!=="spread";
  if(key==="spread")drawGaps();
  else if(key==="charge"){
   const mean=series(active,"pi_x").map((x,i,pi)=>i?(pi[0]-x)/(runTimes[i]-runTimes[0]):0);
   set("Insight","Pivot on, fixed +x half of the cube. The mean of ∫ div E since launch is the drop in ∫ Π divided by elapsed time. It includes polarisation. A small average can hide large oscillations.");
   set("Sample",frame?"Mean since launch "+small(mean[frame])+"  ·  Instantaneous "+small(a.rho_x):"Mean undefined at launch");
   drawPlot(runTimes.slice(1),[["Mean ∫ div E",theme.sea,mean.slice(1)]],
     {format:small,signed:true,index:frame-1,first:1})
  }else if(key==="added"){
   const gain=(k,on)=>run(k,on).rows[frame][1]-single(k,on).rows[frame][1];
   const on=gain(picked,true),off=gain(picked,false);
   set("Insight","Each curve subtracts the one-pulse retention fraction from the two-pulse fraction. Where the curves coincide, adding a second pulse changes retention by the same amount with and without the pivot.");
   set("Sample",gridName(picked)+"  ·  On "+pp(on)+"  ·  Off "+pp(off)+"  ·  Difference "+pp(on-off));
   drawPlot(meshes.map(Number),[["Pivot on",theme.sea,meshes.map(k=>gain(k,true))],
    ["Pivot off",theme.lilac,meshes.map(k=>gain(k,false))]],
    {format:v=>sign(v*100,2)+" pp",signed:true,grid:true,index:meshes.indexOf(picked)})
  }else if(key.startsWith("single-")){
   const on=key==="single-on",val=(get,k)=>get(k,on).rows[frame][1];
   const one=val(single,picked),two=val(run,picked);
   set("Insight","Pivot "+(on?"on":"off")+". What changes when we add a counterpropagating pulse? The chart divides each run by its own launch energy. The bars above always show the two-pulse collision.");
   set("Sample",gridName(picked)+"  ·  One "+pc(one,3)+"  ·  Two "+pc(two,3)+"  ·  "+pp(two-one));
   drawPlot(meshes.map(Number),[["One pulse",theme.lilac,meshes.map(k=>val(single,k))],
    ["Two pulses",theme.sea,meshes.map(k=>val(run,k))]],{format:units,grid:true,index:meshes.indexOf(picked)})
  }else if(key==="grid"||key==="field-grid"||key==="dipole-grid"){
   const value=r=>key==="field-grid"?r.em+r.pivot:key==="dipole-grid"?r.dipoles:r.region;
   if(key!=="grid"){
    const field=key==="field-grid";
    set("Insight",field?"The chart adds electric, magnetic and pivot energy. It excludes the dipoles. Even this field energy can include non-radiating components.":
     "The chart isolates the energy stored in the oscillating dipoles. Their kinetic and potential energies both count. Check the wavelengths below to see which scales the grid resolves.");
    set("Sample",gridName(picked)+"  ·  On "+pc(value(a),3)+"  ·  Off "+pc(value(b),3)+"  ·  "+pp(value(a)-value(b)))
   }
   const byGrid=on=>meshes.map(k=>value(row(long.columns,run(k,on).rows[frame])));
   drawPlot(meshes.map(Number),[["Pivot on",theme.sea,byGrid(true)],["Pivot off",theme.lilac,byGrid(false)]],
    {format:units,grid:true,index:meshes.indexOf(picked)})
  }else{
   const prop=key==="late"?"region":key;
   const first=key==="late"?times.indexOf(8):0;
   drawPlot(runTimes.slice(first),[["Pivot on",theme.sea,series(active,prop).slice(first)],
    ["Pivot off",theme.lilac,series(other,prop).slice(first)]],{format:units,index:frame-first,first})
  }
  $("Sample").hidden=key!=="spread"&&key!=="charge"&&key!=="added"&&!key.startsWith("single-")&&!key.endsWith("-grid");
  if($("LongRows").closest("details").open)tableForTime()
 }
 $("LongRows").closest("details").ontoggle=()=>{if(mode===1)tableForTime()};
 function drawPlot(xs,lines,opt){
  const [g,w,h]=plotCanvas($(opt.canvas||"Chart"));
  if(w<90||xs.length<2)return;
  const left=55,right=w-21,bottom=h-24,top=12;
  const upper=max(opt.floor||1e-6,...lines.flatMap(l=>l[2].map(abs)));
  const lower=opt.signed?-upper:0;
  const X=t=>left+(right-left)*(t-xs[0])/(xs.at(-1)-xs[0]);
  const Y=y=>top+(bottom-top)*(upper-y)/(upper-lower);
  const index=opt.index??(opt.canvas?-1:frame);
  const cursor=index>=0&&index<xs.length?X(xs[index]):null;
  const ticks=opt.ticks||(opt.grid?xs:Array.from({length:5},(_,i)=>xs[0]+i*(xs.at(-1)-xs[0])/4));
  for(const y of [lower,(upper+lower)/2,upper]){
   label(g,opt.format(y),left-7,Y(y),theme.sub,"right",10);
   line(g,[[left,Y(y)],[right,Y(y)]],y===0?theme.sub:theme.line)
  }
  let previousLabel=-Infinity;
  for(const [j,t] of ticks.entries()){
   if(opt.grid&&j<ticks.length-1&&(X(t)-previousLabel<28||right-X(t)<30))continue;
   previousLabel=X(t);
   const name=opt.xFormat?opt.xFormat(t):opt.grid?t+"³":(mode===2?sign(t-xs[0],2):sign(t,mode===1||mode===3?0:1))+(j===ticks.length-1?" T₀":"");
   label(g,name,X(t),h-9,theme.sub,"center",10)
  }
  if(cursor!=null)line(g,[[cursor,top-3],[cursor,bottom]],theme.sub,1.2,[4,3]);
  for(const [name,colour,values] of lines.slice().reverse()){
   const pts=values.map((y,i)=>[X(xs[i]),Y(y)]);
   line(g,pts,colour,2,name==="Π > 0"||name==="Cutoff"||name==="Continuum"?[6,6]:[]);
   if(opt.grid||opt.dots)for(const [x,y] of pts)dot(g,x,y,2.8,colour);
   if(cursor!=null)dot(g,cursor,Y(values[index]),4,colour)
  }
  legend(opt.legend||"Legend",lines);
  if(opt.canvas)return;
  $("Chart").classList.toggle("passive",!!opt.passive);
  chart=opt.passive?null:{xs,left,right,grid:!!opt.grid,first:opt.first||0}
 }
 function chartPick(e){
  if(!chart)return;
  pause();
  const {xs,left,right,grid,first}=chart;
  const t=clamp((e.offsetX-left)/(right-left),0,1);
  const index=nearest(xs,xs[0]+t*(xs.at(-1)-xs[0]));
  if(grid)chooseGrid(String(xs[index]));else seek(first+index)
 }
 $("Chart").onpointerdown=chartPick;
 $("Chart").onpointermove=e=>{if(e.buttons===1)chartPick(e)};


 function angles(points){
  let theta=0;
  return points.map(([x,y],i)=>{
   if(i){
    const [a,b]=points[i-1];
    theta+=Math.atan2(a*y-b*x,a*x+b*y)*180/PI
   }
   return theta
  })
 }
 const projection=()=>$("Projection").value;
 const axes=()=>long.planes[projection()];
 function components(pts,offset){
  const [x,y]=axes();
  return pts.map(p=>[p[x+offset],p[y+offset]])
 }
 function twistAngles(pts){
  // Spin of transverse E after the minimal rotation following the 3D current.
  const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  let a,prev,spin=0;
  return pts.map((p,i)=>{
   const v=p.slice(4,7),e=p.slice(7),length=hypot(...v);
   const b=v.map(x=>x/length),w=e.map((x,j)=>x-dot(e,b)*b[j]);
   if(i){
    const q=dot(prev,b)/(1+dot(a,b));
    const u=prev.map((x,j)=>x-q*(a[j]+b[j]));
    spin+=Math.atan2(dot(cross(u,w),b),dot(u,w))*180/PI
   }
   a=b;prev=w;
   return spin
  })
 }
 function findExample(near){
  let best=Infinity,found;
  for(const id of traceGrids){
   for(const on of ["on","off"])for(const spin of ["same","opposite"]){
    const sameRun=id===$("Grid").value&&on===$("Law").value&&spin===hand();
    long.runs[id+"_"+on+"_"+spin].cohorts.forEach(({tracks},j)=>tracks.forEach(({views,points},k)=>{
     const e=views[projection()].example;
     if(!e)return;
     const distance=near?abs(abs(angles(components(points[e.marker],4)).at(-1))-720):
      (sameRun?0:10)+abs(j-num("Window"))+abs(k-num("Box"))*.25;
     if(distance<best){
      best=distance;found={id,on,spin,j,k}
     }
    }))
   }
  }
  if(!found)return;
  same=found.spin==="same";selectedGrid[2]=found.id;$("Grid").value=found.id;
  $("Law").value=found.on;$("Window").value=found.j;$("Box").value=found.k;
  where[2]=1;refresh()
 }
 $("Near").onclick=()=>findExample(true);
 $("Earlier").onclick=()=>findExample(false);
 options("Window",long.starts.map((s,i)=>[i,s+"–"+(s+1)+" T₀"]));
 $("Window").value=refinement.reference.window;
 function replayOriginal(box){
  const ref=refinement.reference;
  same=true;
  $("Projection").value=ref.plane;$("Window").value=ref.window;
  $("Box").value=box;$("Law").value="on";$("Angle").value="target";
  where[2]=1;chooseGrid(ref.key.split("_")[0]);scrollToView()
 }
 $("One").onclick=()=>replayOriginal(0);
 $("Two").onclick=()=>replayOriginal(1);
 const repeatGrids=()=>Object.keys(refinement.runs).sort((a,b)=>(a==="half"?128.5:+a)-(b==="half"?128.5:+b));
 const repeatName=id=>id==="half"?"128³ · half step":gridName(id);
 options("RepeatGrid",repeatGrids().map(id=>[id,repeatName(id)]));
 $("RepeatGrid").value=exampleGrid;
 options("Floor",long.floors.map(f=>[f,pc(f,f<.01?1:0)+" c cutoff"]));
 $("Floor").value=long.floors[1];
 /*PIVOT_SPACE*/
 const pairHome=[-.34,.72];
 let pairAngles=pairHome;
 function rotatePair(a,b){
  pairAngles=[a,clamp(b,-PI/2,PI/2)];drawPair()
 }
 bindRotation($("PairCanvas"),()=>mode===2&&$("Repeat").open,()=>pairAngles,rotatePair);
 $("PairHome").onclick=()=>rotatePair(...pairHome);
 $("OpenPair").onclick=()=>{
  pause();$("Repeat").open=true;repeatedPaths();
  $("Repeat").scrollIntoView({block:"start"});
  $("RepeatGrid").focus({preventScroll:true})
 };
 $("PairSeek").oninput=()=>{
  pause();pairProgress=num("PairSeek")/Number($("PairSeek").max);drawPair()
 };
 $("PairPlay").onclick=()=>{
  const running=playingPair;pause();
  if(running)return;
  if(pairProgress>=1)pairProgress=0;
  playingPair=true;set("PairPlay","Ⅱ Pause");
  function advance(now){
   if(last)pairProgress=min(1,pairProgress+min(100,now-last)/10000);
   last=now;drawPair();
   if(pairProgress>=1)pause();else play=requestAnimationFrame(advance)
  }
  play=requestAnimationFrame(advance)
 };
 const yz=(p,offset)=>p.points.map(q=>[q[offset+1],q[offset+2]]);
 const markerMeasurements=new WeakMap();
 function measured(p){
  if(!markerMeasurements.has(p)){
   const speed=yz(p,4).map(v=>hypot(...v));
   const position=p.position==null?null:angles(yz(p,1));
   const direction=angles(yz(p,4));
   const twist=p.twist_resolved?twistAngles(p.points):null;
   markerMeasurements.set(p,{speed,position,direction,twist})
  }
  const values=markerMeasurements.get(p);
  const valid=p.local&&p.min_speed>=num("Floor")&&p.max_step<90;
  return valid?values:{...values,direction:null,twist:null}
 }
 // A full 3D displacement is independent of the plane and the camera.
 function travel(points){
  const delta=(p,q)=>hypot(p[1]-q[1],p[2]-q[2],p[3]-q[3]);
  const gap=points.map(p=>delta(p,points[0]));
  const length=points.reduce((s,p,i)=>i?s+delta(p,points[i-1]):0,0);
  return {gap,length}
 }
 function drawPair(){
  if(mode!==2||!$("Repeat").open||root.hidden)return;
  const id=$("RepeatGrid").value,key=$("RepeatMetric").value;
  const pair=refinement.runs[id].tracks.map(t=>t[$("Rate").value]);
  const xs=pair[0].points.map(r=>r[0]),speed=key==="speed";
  const index=round(pairProgress*(xs.length-1));
  $("PairSeek").max=xs.length-1;$("PairSeek").value=index;
  $("PairSeek").setAttribute("aria-valuetext",clock(xs[index]));
  set("PairTime",clock(xs[index]));
  pairScene(...plotCanvas($("PairCanvas")),pair,index,pairAngles);
  const journeys=key==="gap"?pair.map(p=>travel(p.points)):null;
  const values=journeys?journeys.map(t=>t.gap):pair.map(p=>measured(p)[key]);
  const lines=values.map((v,i)=>["Box "+(i+1),i?theme.lilac:theme.sea,v]).filter(l=>l[2]);
  if(speed)lines.push(["Cutoff",theme.sub,xs.map(()=>num("Floor"))]);
  $("RepeatChart").hidden=!lines.length;
  if(lines.length){
   drawPlot(xs,lines,{format:speed?percentTick:journeys?v=>sign(v,3):v=>degree(v,0),signed:!speed&&!journeys,
    floor:key==="direction"?720:0,canvas:"RepeatChart",legend:"RepeatLegend",index})
  }else legend("RepeatLegend",[]);
  const readout=pair.map((p,i)=>"Box "+(i+1)+" · "+(speed?"minimum "+pc(p.min_speed)+" c":
    journeys?sign(values[i].at(-1),3)+" λ₀ from start after "+sign(journeys[i].length,3)+" λ₀":
    values[i]?degree(values[i].at(-1)):"unresolved"));
  set("RepeatReadout",readout.join("   /   ")+". Time since release at 1.75 T₀."+
   (speed?" The curves show samples. The minimum also checks the chord between samples.":""))
 }
 function repeatedPaths(){
  if(mode!==2||!$("Repeat").open||root.hidden)return;
  const table=$("RepeatRows"),steps=$("Rate").value;
  table.replaceChildren();
  let both=0;
  const near=d=>d!=null&&abs(abs(d)-720)<=36;
  for(const id of repeatGrids()){
   const points=refinement.runs[id].tracks.map(t=>t[steps]);
   const values=points.map(measured);
   if(values.every(v=>near(v.direction?.at(-1))))both++;
   points.forEach((p,i)=>addRow(table,[repeatName(id),i+1,p.steps,
     degree(values[i].direction?.at(-1),2),degree(p.position),degree(values[i].twist?.at(-1)),
     pc(p.min_speed)+" c",degree(p.max_step)],id===$("RepeatGrid").value))
  }
  set("RepeatResult","Both current directions finished within 36° of two turns in "+both+
   " of these "+repeatGrids().length+" runs at this sampling rate and cutoff. The highlighted rows correspond to the chart.");
  drawPair()
 }
 for(const name of ["Rate","Floor","RepeatGrid"])$(name).onchange=repeatedPaths;
 $("RepeatMetric").onchange=drawPair;
 $("Repeat").ontoggle=()=>{
  if(!$("Repeat").open&&playingPair)pause();
  repeatedPaths()
 };
 $("RepeatCSV").onclick=()=>{
  const fields=["steps","local","min_speed","max_step","direction","position","twist"];
  const rows=[["grid","step_scale","sampling","box","original_marker","speed_cutoff",...fields]];
  for(const id of repeatGrids()){
   const run=refinement.runs[id];
   run.tracks.forEach((track,i)=>{
    for(const [rate,p] of Object.entries(track)){
     const m=measured(p),row={...p,direction:m.direction?.at(-1),twist:m.twist?.at(-1)};
     rows.push([run.config.n,run.step_scale,rate,i+1,refinement.reference.markers[i].marker+1,num("Floor"),...fields.map(k=>row[k])])
    }
   })
  }
  download(rows,"pivot_fixed_markers_yz")
 };
 $("PointsCSV").onclick=()=>{
  const id=$("RepeatGrid").value,rate=$("Rate").value;
  const rows=[["box","marker","centre_x","centre_y","centre_z",...refinement.columns]];
  const ref=refinement.reference;
  refinement.runs[id].tracks.forEach((track,i)=>{
   for(const p of track[rate].points)rows.push([i+1,ref.markers[i].marker+1,...ref.centres[i],...p])
  });
  download(rows,"pivot_fixed_paths_yz_"+id+"_"+rate)
 };
 function journey(){
  repeatedPaths();
  active=run($("Grid").value,$("Law").value==="on");
  const period=active.cohorts[num("Window")],plane=projection();
  const tracks=period.tracks.map(t=>t.views[plane]);
  const one=tracks[num("Box")],current=one.fine.direction[1];
  const resolved=tracks.reduce((a,t)=>a+t.fine.resolved,0);
  const peak=resolved?max(...tracks.map(t=>t.fine.max_excursion||0))*360:null;
  example=one.example;
  set("LeftLabel","Marker position");set("RightLabel","Current direction");
  set("Question","Does the energy travel in a loop, or does its direction change in place? Both panels follow the same marker. Each box shows the resolved direction change closest to ±720° in the selected plane.");
  const body=$("TurnRows");body.replaceChildren();
  for(let j=0;j<long.floors.length;j++)for(const rate of ["fine","coarse"]){
   const add=fn=>tracks.reduce((sum,t)=>sum+fn(t[rate]),0);
   const counts=["resolved","in_band","both","twist_resolved","paired","locked"].map(key=>add(s=>s.direction[j][key]));
   addRow(body,[pc(long.floors[j],j?0:1)+" c",rate==="fine"?long.steps+1:long.steps/2+1,
     add(s=>s.local),...counts],rate==="fine"&&j===1)
  }
  const local=tracks.reduce((n,t)=>n+t.fine.local,0),possible=tracks.reduce((n,t)=>n+t.fine.long_enough,0);
  set("Distance","In the two boxes, "+resolved+" local markers stayed clear of the axis. "+
     (resolved?"Their greatest position excursion was "+degree(peak)+". ":"")+
     "Of "+local+" local paths, "+possible+" covered enough distance for 684° around a fixed axis at least half a cell away. Distance alone cannot establish a loop.");
  const all=traceGrids.flatMap(id=>run(id,active.enabled).cohorts.flatMap(c=>c.tracks.map(t=>t.views[plane].fine.direction[1])));
  const total=key=>all.reduce((a,p)=>a+p[key],0);
  set("Summary","Across "+traceGrids.length+" grids and all four intervals at this helicity with the pivot "+$("Law").value+
      ", "+total("resolved")+" of "+all.length*long.markers+" starts gave a reliable "+plane[0]+"–"+plane[1]+
      " direction. "+total("in_band")+" finished near two turns. "+total("locked")+" passed the twist lock test. Counts use the 1% cutoff and 129 samples.");
  $("Player").hidden=$("Stops").hidden=$("Angle").hidden=$("Chart").hidden=$("Legend").hidden=!example;
  cameraControls(!!example);
  $("NoTrace").hidden=!!example;
  $("CSV").disabled=!example;
  if(!example){
   for(const id of ["Left","Right"])plotCanvas($(id));
   set("Why","No marker in this box passed the locality, 1% speed and sampling checks for this whole interval. The counts below include the paths that stayed local.");
   set("Meta","No qualified direction trace for this box");
   set("Pointer","");set("LeftNote","");set("RightNote","");
   stats([["Local in box",one.fine.local+" / "+long.markers],["Direction resolved","0"],["Position resolved",one.fine.resolved],["Peak position",degree(one.fine.resolved?one.fine.max_excursion*360:null)]]);
   set("Insight","There is no reliable direction angle for this selection. A missing measurement cannot be interpreted as zero rotation.");
   return
  }
  const pts=period.tracks[num("Box")].points[example.marker];
  runTimes=pts.map(r=>r[0]);
  const pos=components(pts,1),vel=components(pts,4);
  const a=angles(pos),b=angles(vel),spin=example.twist_resolved?twistAngles(pts):null;
  hist={pos,vel,a,b,spin,pts,resolved:example.position_resolved,motion:travel(pts),
   radius:period.boxes.side/2,space:spacePaths(pts)};
  const peakFrame=largest(b.map(abs));
  set("Meta",gridName($("Grid").value)+"  ·  box "+(num("Box")+1)+"  ·  marker "+(example.marker+1)+"  ·  "+long.steps+" steps");
  set("Insight","Of "+long.markers+" starts in this box, "+current.resolved+" gave a reliable direction. "+
    current.in_band+" finished within 36° of two turns. "+current.both+" also turned twice in position. "+
    current.locked+" met the twist lock test."+
    (hist.resolved?"":" Position angle is excluded near the axis.")+
    (spin?"":" The electric twist was too weak or too fast to measure reliably on this marker."));
  const phase=$("Angle").querySelector('[value="phase"]');
  phase.disabled=!spin;
  if(!spin&&phase.selected)$("Angle").value="target";
  configurePlayer([["Start",0],["Peak direction",peakFrame],["End",runTimes.length-1]],round(where[2]*long.steps))
 }
 function orbit(id,pts,angle,color){
  const [g,w,h]=plotCanvas($(id)),cx=w/2,cy=h/2;
  const radius=min(w,h)*.416;
  const extent=max(...pts.map(([x,y])=>hypot(x,y)),1.e-12);
  const size=radius/extent;
  const xy=pts.map(([x,y])=>[cx+x*size,cy-y*size]);
  for(const r of [.5,1])dot(g,cx,cy,r*radius,gridInk,true);
  line(g,[[cx-radius,cy],[cx+radius,cy]],gridInk);
  line(g,[[cx,cy-radius],[cx,cy+radius]],gridInk);
  const [x,y]=xy[frame];
  line(g,xy,color+"45",1.55);line(g,xy.slice(0,frame+1),color,1.95);
  line(g,[[cx,cy],xy[0]],mist,1,[3,4]);
  dot(g,cx,cy,2.4,mist);dot(g,...xy[0],4.6,color,true);
  if(id==="Right")arrow(g,cx,cy,x-cx,y-cy,"#e7f4ff",1.35);
  else line(g,[[cx,cy],[x,y]],"#e7f4ff",1.2);
  dot(g,x,y,3.1,"white");
  label(g,"+"+projection()[1],cx,cy-radius-7,mist,"center",10);
  label(g,"+"+projection()[0],min(w-9,cx+radius+9),cy,mist,"center",10);
  set(id+"Note",degree(angle)+"  ·  rim "+extent.toFixed(3)+(id==="Left"?" λ₀":" c"))
 }
 // Rotate the two measured polylines together. Only the right-hand one
 // is normalised. The axes used for winding stay fixed in the experiment.
 const home=[-.58,.38];
 let spatial=false,[yaw,pitch]=home;
 function cameraControls(available){
  const enabled=available&&spatial;
  $("Camera").hidden=!available;
  $("Home").hidden=$("Closure").hidden=!enabled;
  $("Screen").classList.toggle("pvDrag",enabled);
  $("Flat").setAttribute("aria-pressed",String(!spatial));
  $("Space").setAttribute("aria-pressed",String(spatial));
  for(const id of ["Left","Right"])$(id).tabIndex=enabled?0:-1;
  if(!available)return;
  set("LeftLabel",enabled?"3D marker path":"Marker position");
  set("RightLabel",enabled?"Direction on a sphere":"Current direction");
  $("Left").setAttribute("aria-label",enabled?"3D path in the observation sphere. Use arrow keys to rotate both views.":"Marker position relative to its box centre");
  $("Right").setAttribute("aria-label",enabled?"Unit vector of the 3D current. Use arrow keys to rotate both views.":"Projected energy velocity along the path")
 }
 function rotate(a,b){
  yaw=a;pitch=clamp(b,-PI/2,PI/2);draw()
 }
 $("Home").onclick=()=>rotate(...home);
 for(const id of ["Flat","Space"])$(id).onclick=()=>{
  spatial=id==="Space";cameraControls(true);draw()
 };
 for(const canvas of [$("Left"),$("Right")]){
  bindRotation(canvas,()=>mode===2&&example&&spatial,()=>[yaw,pitch],rotate)
 }
 function spacePaths(points){
  const position=points.map(p=>p.slice(1,4));
  const unit=points.map(p=>{
   const v=p.slice(4,7),speed=hypot(...v);
   return v.map(x=>x/speed)
  });
  return {position,unit}
 }
 function sphere(id,points,extent,color){
  const [g,w,h]=plotCanvas($(id)),cx=w/2,cy=h/2,R=.39*min(w,h);
  const view=camera(yaw,pitch);
  const project=p=>{
   const [x,y,z]=view(p);
   return [cx+R*x,cy-R*y,z]
  };
  globe(g,cx,cy,R,project);
  const path=points.map(p=>project(p.map(x=>x/extent)));
  // Paint crossings in depth order, including segments still to come.
  const order=path.slice(1).map((p,i)=>i+1).sort((i,j)=>path[i][2]-path[j][2]);
  for(const i of order){
   const front=path[i][2]>0;
   line(g,[path[i-1],path[i]],color+(i>frame?"37":front?"ff":"a0"),front?2.3:1.55)
  }
  const [x,y]=path[frame];
  dot(g,cx,cy,2,mist);dot(g,path[0][0],path[0][1],4.3,color,true);
  if(id==="Left"){
   line(g,[[path[0][0],path[0][1]],[x,y]],mist,1,[3,4]);
   set("LeftNote","From start "+sign(hist.motion.gap[frame],3)+" λ₀")
  }else{
   arrow(g,cx,cy,x-cx,y-cy,"white",1.4);
   if(hist.spin){
    const u=points[frame],e=hist.pts[frame].slice(7);
    const along=e.reduce((sum,v,j)=>sum+u[j]*v,0);
    const t=e.map((v,j)=>v-u[j]*along),scale=.28/hypot(...t);
    const tip=project(u.map((v,j)=>.83*v+scale*t[j]));
    const base=project(u.map(v=>.83*v));
    arrow(g,base[0],base[1],tip[0]-base[0],tip[1]-base[1],"#dcb7ff",2.2)
   }
   set("RightNote","3D speed "+pc(hypot(...hist.pts[frame].slice(4,7)),1)+" c")
  }
  dot(g,x,y,3.5,"white")
 }
 function drawJourney(){
  drawPair();
  if(!example)return;
  const {pos,vel,a,b,spin,resolved}=hist;
  const plane=projection()[0]+"–"+projection()[1];
  if(spatial){
   sphere("Left",hist.space.position,hist.radius,aqua);sphere("Right",hist.space.unit,1,orange);
   const {length,gap}=hist.motion;
   set("Pointer","Drag or use arrow keys  ·  hollow start  ·  white tip"+(spin?"  ·  violet E⊥":""));
   set("Closure","Over the full interval this marker travels "+sign(length,3)+" λ₀ and ends "+
    sign(gap.at(-1),3)+" λ₀ from its start. Position and direction angles below use the fixed "+plane+" plane.")
  }else{
   orbit("Left",pos,resolved?a[frame]:null,aqua);orbit("Right",vel,b[frame],orange);
   set("Pointer","Hollow start  ·  white tip  ·  both in "+plane)
  }
  stats([["Position now",degree(resolved?a[frame]:null)],["Direction now",degree(b[frame])],
   ["Electric twist",degree(spin?spin[frame]:null)],["Final direction",degree(b.at(-1))]]);
  const lines=[["Direction",theme.amber,b]];
  if($("Angle").value==="phase"&&spin){
   const slip=s=>max(...b.map((v,i)=>abs(v-s*2*spin[i])));
   const s=slip(1)<=slip(-1)?1:-1;
   lines.push([s===1?"2 × twist":"−2 × twist",theme.lilac,spin.map(v=>2*s*v)]);
   set("Pointer","Best matching sense  ·  maximum phase difference "+degree(slip(s)))
  }else{
   if(resolved)lines.unshift(["Position",theme.sea,a]);
   if(spin)lines.push(["Twist",theme.lilac,spin])
  }
  drawPlot(runTimes,lines,{format:v=>degree(v,0),signed:true,floor:$("Angle").value==="target"?720:1})
 }
 // The trial frequency and both spatial patterns were frozen before the later interval.
 const clockRun=(n,on)=>clocks.runs[n+"_"+on+"_"+hand()];
 let wave;
 function forecast(){
  active=clockRun($("Grid").value,$("Law").value);
  hist=active.probes[num("Box")];
  const {full,half,cycles}=hist;
  runTimes=full.rows.map(p=>p[0]);
  set("Question","The field left behind may have its own period. We learn a rhythm before 20 T₀ and predict the next four periods of the launch clock. Only the earlier data choose the frequency, amplitude and phase.");
  set("ClockLocation","Box "+(num("Box")+1)+" is centred at ("+active.boxes.centres[num("Box")].join(", ")+
    ") λ₀. It stays fixed from 16 to 24 T₀. The gap between the two boxes is "+sign(active.boxes.gap,3)+" λ₀.");
  const a=full.returns[1];
  stats([["Fitted period",sign(1/full.frequency,4)+" T₀"],["Earlier fit",pc(full.fraction,1)],
         ["Prediction gain",pc(full.skill,1)],["Field return error",pc(a.field.error,1)]]);
  const local=cycles.reduce((n,c)=>n+c.fine.local,0);
  const possible=cycles.reduce((n,c)=>n+c.fine.long_enough,0);
  set("Insight",(full.skill<0?"The earlier mean predicts the test fields better than this oscillation.":
    "The fixed prediction cuts squared error by "+pc(full.skill,1)+" against the earlier mean.")+
    " Of "+local+" local paths, "+possible+" travelled far enough for a resolved double turn in one fitted period.");
  set("Meta",gridName($("Grid").value)+"  ·  "+sign(full.frequency,4)+" cycles / T₀  ·  "+clocks.sampling+" samples / T₀");
  const table=$("ClockRows"),cycle=$("CycleRows"),other=$("ForecastRows");
  for(const node of [table,cycle,other])node.replaceChildren();
  for(const {cycles:n,field:f,matter:m} of full.returns){
   addRow(table,[n+" × period",...(f?[pc(f.error),sign(f.cosine,3),pc(m.error),sign(m.cosine,3)]:["—","—","—","—"])],n===1)
  }
  for(const {start,fine:g} of cycles){
   addRow(cycle,[clock(start),clock(g.end-start),g.local,g.longest==null?"—":sign(g.longest,4)+" λ₀",sign(g.min_length,4)+" λ₀",g.long_enough])
  }
  set("CycleCheck","At half the sampling rate the fitted period is "+sign(1/half.frequency,4)+" T₀, the field return error is "+
    pc(half.returns[1].field.error,1)+" and "+cycles.reduce((n,c)=>n+c.coarse.long_enough,0)+" local paths reach the distance threshold. Each row starts a new set of markers.");
  for(const n of clocks.grids)for(const on of ["on","off"]){
   clockRun(n,on).probes.forEach((p,i)=>{
    const f=p.full;
    addRow(other,[gridName(n)+" · "+on,String(i+1),clock(1/f.frequency),pc(f.fraction,1),pc(f.skill,1),pc(f.returns[1].field.error,1)],
     p===hist,()=>{$("Box").value=i;$("Law").value=on;chooseGrid(String(n));scrollToView()})
   })
  }
  configurePlayer([["Fit starts",0],["Test starts",clocks.split],["Last T₀",clocks.split+3*clocks.sampling],["End",runTimes.length-1]],nearest(runTimes,where[3]))
 }
 $("Zoom").onchange=()=>{
  pause();
  if($("Zoom").value==="all")draw();
  else seek(clocks.split+($("Zoom").value==="end"?3:0)*clocks.sampling)
 };
 function drawWave(){
  const rows=hist.full.rows;
  const zoom=$("Zoom").value;
  const [g,w,h]=plotCanvas($("Wave"));
  if(w<95)return;
  let first=clocks.split+(zoom==="end"?3:0)*clocks.sampling,last=first+clocks.sampling;
  if(zoom==="all"||frame<first||frame>last){
   first=0;last=rows.length-1;$("Zoom").value="all"
  }
  const left=44,right=w-22,top=26,bottom=h-23;
  const X=t=>left+(t-runTimes[first])*(right-left)/(runTimes[last]-runTimes[first]);
  const upper=max(...rows.map(p=>max(abs(p[1]),abs(p[2]))),1e-6);
  const Y=x=>top+.5*(bottom-top)*(1-x/upper);
  const split=X(runTimes[clocks.split]);
  const test=max(left,split);
  g.fillStyle=theme.soft;g.fillRect(test,top,right-test,bottom-top);
  for(const v of [-upper,0,upper]){
   line(g,[[left,Y(v)],[right,Y(v)]],v===0?theme.sub:theme.line);
   label(g,sign(v,2),left-5,Y(v),theme.sub,"right",10)
  }
  if(!first){
   label(g,"Fit",(left+split)/2,12,theme.sub,"center",11,true);
   line(g,[[split,top],[split,bottom]],theme.sub,1.2,[3,3])
  }
  label(g,"Independent test",(test+right)/2,12,theme.sub,"center",11,true);
  const cursor=X(runTimes[frame]);
  line(g,[[cursor,top],[cursor,bottom]],theme.sub,1.2,[3,3]);
  for(let i=0;i<5;i++){
   const t=runTimes[first]+i*(runTimes[last]-runTimes[first])/4;
   label(g,sign(t,first?2:0)+(i===4?" T₀":""),X(t),h-10,theme.sub,"center",10)
  }
  for(const [j,c] of [[2,theme.lilac],[1,theme.sea]]){
   const pts=rows.slice(first,last+1).map(p=>[X(p[0]),Y(p[j])]);
   line(g,pts,c,first?2:1.4,j===2&&first?[4,3]:[]);
   dot(g,cursor,Y(rows[frame][j]),3.7,c)
  }
  legend("WaveKey",[["Recorded",theme.sea],["Fitted wave",theme.lilac]]);
  set("Interval",frame<clocks.split?"Fitting interval":"Test interval");
  wave={left,right,first,last}
 }
 function pickWave(e){
  if(!wave||mode!==3)return;
  const {left,right,first,last}=wave;
  pause();seek(first+round(clamp((e.offsetX-left)/(right-left),0,1)*(last-first)))
 }
 $("Wave").onpointerdown=pickWave;
 $("Wave").onpointermove=e=>{if(e.buttons===1)pickWave(e)};
 function drawForecast(){
  drawWave();
  const key=$("ClockMetric").value,f=hist.full;
  if(key==="scan"){
   drawPlot(clocks.frequencies,[["Fraction explained",theme.sea,f.scan]],{
    format:percentTick,ticks:[.5,4,8,12,16],xFormat:t=>t===16?"16 / T₀":t,passive:true,
    index:nearest(clocks.frequencies,f.frequency)})
  }else if(key==="return"){
   const q=f.returns.filter(p=>p.field),xs=q.map(p=>p.cycles);
   drawPlot(xs,[["Field",theme.sea,q.map(p=>p.field.error)],["Dipoles",theme.lilac,q.map(p=>p.matter.error)]],
    {format:percentTick,dots:true,ticks:xs,xFormat:x=>x+"×",index:1,passive:true})
  }else{
   drawPlot(runTimes,[["Whole box · RMS units",theme.blue,f.rows.map(p=>sqrt(p[4]))]],
     {format:x=>sign(x,2)})
  }
 }

 /*PIVOT_WAVE*/
 /*PIVOT_ESCAPE*/
 function draw(){
  if(root.hidden||root.clientWidth<150||!active)return;
  theme=colours();
  if(!mode)drawFields();
  else if(mode===1)drawRetention();
  else if(mode===2)drawJourney();
  else if(mode===3)drawForecast();
  else if(mode===4)drawPacket();
  else drawEscape()
 }
 $("CSV").onclick=()=>{
  if(mode===4){exportPacket();return}
  if(mode===5){exportEscape(false);return}
  if(mode===1&&$("RetainMetric").value==="spread"){
   const cols=["pivot_enabled","nominal_T0","full_step_T0","half_step_T0","region_128","region_160","region_192","region_half192",
    "gap_128_160_pp","gap_160_192_pp","gap_full_half_pp"];
   download([cols,...refinementGaps().map(r=>[+($("SpreadLaw").value==="on"),...r])],
    "pivot_gaps_"+hand()+"_"+$("SpreadLaw").value);
   return
  }
  const name=mode?$("Grid").value:$("Medium").value;
  let data,suffix="";
  if(mode===0)data=[short.columns,...active.rows];
  else if(mode===1){
   data=[["pivot_enabled",...long.columns],...[active,other].flatMap(r=>r.rows.map(a=>[+r.enabled,...a]))]
  }else if(mode===3){
   suffix="_"+$("Law").value+"_box"+(num("Box")+1);
   data=[["interval",...clocks.columns],...hist.full.rows.map((r,i)=>[i<clocks.split?"fit":"test",...r])]
  }else{
   if(!example)return;
   suffix="_"+$("Law").value+"_"+projection()+"_"+long.starts[num("Window")]+"T0_box"+(num("Box")+1);
   const centre=active.cohorts[num("Window")].boxes.centres[num("Box")];
   data=[["marker","plane","time_T0","relative_x","relative_y","relative_z","Sx_u","Sy_u","Sz_u","scaled_Ex","scaled_Ey","scaled_Ez",
     "centre_x","centre_y","centre_z","position_deg","direction_deg","twist_deg"],
    ...hist.pts.map((r,i)=>[example.marker+1,projection(),...r,...centre,hist.resolved?hist.a[i]:"",hist.b[i],hist.spin?hist.spin[i]:""])]
  }
  download(data,"pivot_"+["formation","retention","path","period"][mode]+"_"+name+"_"+hand()+suffix)
 };
 function download(data,name){
  const csv=data.map(r=>r.join(",")).join("\r\n")+"\r\n";
  const uri=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));
  const link=document.createElement("a");
  link.href=uri;link.download=name+".csv";
  link.click();setTimeout(()=>URL.revokeObjectURL(uri),1000)
 }
 // The handover is visible from the first screen in both offline editions.
 // Read its results from the same records as the plots, independent of any
 // helicity, grid or time the reader may already have selected.
 const handover=$("Handover");
 for(const n of tail.grids){
  const values=[0,-1].flatMap(i=>["on","off"].map(flag=>pc(lateRun(n,flag,"same").rows.at(i)[1],3)));
  addRow($("HandoverRows"),[gridName(n),...values])
 }
 const finest=tail.grids.at(-1);
 const finalOn=lateRun(finest,"on","same");
 const finalRow=row(tail.columns,finalOn.rows.at(-1));
 const one=lateRun(finest,"on","single").rows.at(-1)[1];
 const crossovers=tail.grids.flatMap(n=>{
  const off=lateRun(n,"off","same").rows;
  const delta=lateRun(n,"on","same").rows.map((r,i)=>r[1]-off[i][1]);
  const j=firstReversal(delta);
  return j>0&&delta[0]>0?[tail.times[j-1]+"–"+tail.times[j]+" T₀ on "+gridName(n)]:[]
 });
 set("HandoverResult","At "+gridName(finest)+" with the pivot on, dipoles hold "+pc(finalRow.dipoles/finalRow.region,1)+
  " of what remains at 128 T₀. The one-pulse control retains "+pc(one,3)+
  " of its own launch energy. "+(crossovers.length?"The pivot advantage reverses at "+crossovers.join(", ")+". ":"")+
  "The late result still depends on grid spacing.");
 function resume(i){
  document.querySelector('#pages [data-view="pivot"]')?.click();
  handover.open=false;same=true;
  if(i===2){
   selectedGrid[i]=exampleGrid;where[i]=1;spatial=true;[yaw,pitch]=home;
   $("Projection").value=refinement.reference.plane;$("Window").value=refinement.reference.window;
   $("Box").value="0";$("Law").value="on";$("Angle").value="target"
  }else if(i===1){
   selectedGrid[i]=meshes.at(-1);where[i]=24;
   $("RetainMetric").value="spread";$("SpreadLaw").value="on";$("Threshold").value="0.5"
  }else{
   selectedGrid[i]=String(finest);where[i]=tail.times.at(-1);
   $("Launch").value="both";$("EscapeMetric").value="change"
  }
  displayMode(i);scrollToView();$("Mode").children[i].focus({preventScroll:true})
 }
 $("ResumeMotion").onclick=()=>resume(2);
 $("ResumeGap").onclick=()=>resume(1);
 $("ResumeLong").onclick=()=>resume(5);
 // Use the same links in both offline editions. Returning from another
 // lab tab or resizing the window preserves the current experiment.
 function init(view){
  if(view==="handover"){handover.open=true;view="long"}
  const i=["formation","retention","motion","period","free","long"].indexOf(view);
  if(!active)displayMode(max(0,i));
  else if(i>=0&&i!==mode)displayMode(i)
 }
 if(!document.getElementById("pages")){
  const openView=()=>init(location.hash.startsWith("#pivot/")?location.hash.slice(7):"formation");
  openView();window.addEventListener("hashchange",openView)
 }
 new ResizeObserver(()=>{if(!root.hidden){init();draw()}}).observe(root);
 document.addEventListener("visibilitychange",()=>{if(document.hidden)pause()});
 matchMedia("(prefers-color-scheme: dark)").addEventListener("change",draw);
 return {pause,draw:view=>{init(view);draw()}}
})();
