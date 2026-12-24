// The two images integrate through the same physical cube as Retention.
// Only the maps use the 8-bit log scale. All charts use the native integrals.
const launchName=()=>$("Launch").value==="single"?"single":hand();
const lateRun=(n,flag,launch=launchName())=>tail.runs[n+"_"+flag+"_"+launch];
const firstReversal=values=>values.findIndex((v,i)=>i>0&&v*values[i-1]<0);
function retentionChange(n,subtractSingle){
 const change=launch=>{
  const off=lateRun(n,"off",launch).rows;
  return lateRun(n,"on",launch).rows.map((r,i)=>r[1]-off[i][1])
 };
 const delta=change(launchName());
 if(!subtractSingle)return delta;
 const single=change("single");
 return delta.map((v,i)=>v-single[i])
}
const tileLog=Math.log1p(1/tail.floor);
const tileCeiling=Math.log1p(.01/tail.floor)/tileLog;
const tileColours=Array.from({length:256},(_,q)=>tint((q/(255*tileCeiling))**2,true));
const tileEnergy=q=>tail.floor*Math.expm1(tileLog*q/255);

$("Launch").onchange=()=>refresh();
$("EscapeMetric").onchange=()=>{
 // The chart with the one-pulse control removed has its own reversal time.
 if(hist.subtractSingle!==($("EscapeMetric").value==="contrast"))refresh();
 else{pause();draw()}
};
$("Follow").onclick=()=>{
 const grid=$("Grid").value;
 selectedGrid[5]=tail.grids.includes(+grid)?grid:String(tail.grids.at(-1));
 $("Launch").value="both";where[5]=24;
 displayMode(5);scrollToView()
};
function followEscape(){
 const grid=$("Grid").value;
 active=lateRun(grid,"on");other=lateRun(grid,"off");
 runTimes=active.rows.map(r=>r[0]);
 const chart=$("EscapeMetric"),solo=launchName()==="single";
 chart.querySelector('[value="contrast"]').disabled=solo;
 if(solo&&chart.value==="contrast")chart.value="change";
 const subtractSingle=chart.value==="contrast";
 const delta=retentionChange(grid,subtractSingle);
 // Compare successive recorded signs. No interpolation through the crossing.
 const reversal=firstReversal(delta);
 hist={delta,reversal,subtractSingle};
 $("Hand").hidden=solo;
 set("Question","Where does the energy go after 24 T₀? The two maps show the same "+(launchName()==="single"?"single pulse":"collision")+
  " with and without the experimental pivot. Both sum energy through the full depth of the 3D cube.");
 set("Meta",gridName(grid)+"  ·  x–z projection  ·  24 to 128 T₀");
 set("LeftLabel","Pivot on");set("RightLabel","Pivot off");
 for(const id of ["Left","Right"])$(id).setAttribute("aria-label","Projected energy in the cube, pivot "+(id==="Left"?"on":"off"));
 const count=tail.size**2*runTimes.length;
 loadImages("late_"+grid+"_"+launchName(),[["Left",active.movie,count],["Right",other.movie,count]]);
 const audit=[active,other].map(r=>pc(r.audit.absorbed,3));
 set("EscapeAudit","By the end, the layer has absorbed "+audit[0]+" of launch energy with the pivot and "+
  audit[1]+" without. Some energy can be outside the cube and still inside the larger domain. The larger whole-domain audit error is "+
  pc(max(active.audit.error,other.audit.error),5)+".");
 set("EscapeScale",gridName(grid)+" · "+(launchName()==="single"?"one pulse":same?"same helicity":"opposite helicity")+
  ". Each row averages one launch period at 33 solver samples. These fixed intervals apply at every slider position.");
 const body=$("EscapeBands"),gradient=$("GradientRows");
 body.replaceChildren();gradient.replaceChildren();
 tail.ends.forEach((end,i)=>{
  for(const r of [active,other]){
   const b=bandPower({spectrum:r.spectrum[i]});
   const key=[(end-1)+"–"+end+" T₀",r.enabled?"On":"Off"];
   const go=()=>{pause();seek(tail.times.indexOf(end));scrollToView()};
   addRow(body,[...key,pc(b.long,5),pc(b.short,5),pc(b.grid/b.total,2)],false,go);
   addRow(gradient,[...key,pc(b.electricGrad/b.electric),pc(b.kineticGrad/b.total),
    pc(b.magnetic/(b.electric+b.magnetic+b.pi),3)],false,go)
  }
 });
 const stops=tail.ends.map(t=>[t+" T₀",tail.times.indexOf(t)]);
 if(reversal>0){
  const mark=stops.find(s=>s[1]===reversal);
  if(mark)mark[0]+=" · reversal";
  else stops.push(["Reversal",reversal]);
  stops.sort((a,b)=>a[1]-b[1])
 }
 configurePlayer(stops,nearest(runTimes,where[5]))
}

function escapePanel(id){
 const [g,w,h]=plotCanvas($(id));
 const side=min(w-9,h-12),left=(w-side)/2,top=(h-side)/2;
 const offset=frame*size*size;
 sensor[id]={left,top,side,offset};
 for(let i=0;i<size*size;i++){
  pixels.data.set(tileColours[images[id][offset+i]&255],i*4);
  pixels.data[4*i+3]=255
 }
 context.putImageData(pixels,0,0);
 g.imageSmoothingEnabled=false;
 g.drawImage(tile,left,top,side,side);
 g.strokeStyle=gridInk;g.lineWidth=1;g.strokeRect(left,top,side,side);
 g.strokeStyle="#c8e9ff8a";g.setLineDash([3,4]);
 g.strokeRect(left+side/4,top+side/4,side/2,side/2);g.setLineDash([]);
 label(g,"x",left+9,top+10,mist,"center",10);
 label(g,"z",left+side-9,top+side-10,mist,"center",10)
}
function probeEscape(e){
 if(!images||loading)return;
 const bounds=sensor[e.currentTarget===$("Left")?"Left":"Right"];
 if(bounds?.offset==null)return;
 const {top,left,side,offset}=bounds;
 const x=clamp(Math.floor(size*(e.offsetX-left)/side),0,size-1);
 const y=clamp(Math.floor(size*(e.offsetY-top)/side),0,size-1);
 const tile=id=>pc(tileEnergy(images[id][offset+size*y+x]&255),5);
 const pos=i=>sign(((i+.5)/size-.5)*2*short.limit,2);
 set("Pointer","z, x ("+pos(x)+", "+pos(size-1-y)+") λ₀  ·  On ≈ "+tile("Left")+"  ·  Off ≈ "+tile("Right"))
}
function escapeComparison(){
 const body=$("EscapeRows");
 body.replaceChildren();
 set("EscapeCaption","At "+tail.times[frame]+" T₀, "+(same?"same":"opposite")+" helicity for the two-pulse runs.");
 for(const grid of tail.grids){
  const r=(flag,launch)=>lateRun(grid,flag,launch).rows[frame][1];
  const a=r("on",hand()),b=r("off",hand()),c=r("on","single"),d=r("off","single");
  addRow(body,[gridName(grid),pc(a,4),pc(b,4),pc(c,4),pc(d,4),pp(a-c),pp(b-d)],grid===num("Grid"),
   ()=>{chooseGrid(String(grid));scrollToView()})
 }
}
$("EscapeRows").closest("details").ontoggle=()=>{if(mode===5)escapeComparison()};

// Changing both the box and mesh preserves cell spacing. These two
// additional records therefore have their own comparison and CSV.
const walls=["on","off"].map(flag=>{
 const key=tail.wall_grid+"_"+flag+"_same";
 const base=tail.runs[key],wide=tail.wider[key];
 const diff=wide.rows.map((r,i)=>r[1]-base.rows[i][1]);
 return {base,wide,diff,peak:largest(diff.map(abs))}
});
const finalLong=run=>pc(bandPower({spectrum:run.spectrum.at(-1)}).long,5);
set("WallResult","At the 128³ spacing, widening the box changes long-wave dipole kinetic energy from "+
 finalLong(walls[0].base)+" to "+finalLong(walls[0].wide)+
 " of launch energy over 127–128 T₀ with the pivot on. In Long run, expand the absorber comparison to check both box sizes.");
tail.ends.forEach((end,i)=>{
 for(const {base,wide} of walls){
  const [a,b]=[base,wide].map(r=>bandPower({spectrum:r.spectrum[i]}));
  addRow($("WallBands"),[(end-1)+"–"+end+" T₀",base.enabled?"On":"Off",
   pc(a.long,5),pc(b.long,5),pc(a.short,5),pc(b.short,5)])
 }
});
function wallComparison(){
 const body=$("WallRows");
 body.replaceChildren();
 set("WallTime","Energy in the cube at "+tail.times[frame]+" T₀");
 for(const {base,wide,diff,peak} of walls){
  addRow(body,[base.enabled?"On":"Off",pc(base.rows[frame][1],4),pc(wide.rows[frame][1],4),
   pp(diff[frame]),sign(abs(diff[peak])*100,3)+" pp at "+tail.times[peak]+" T₀"])
 }
}
$("Wall").ontoggle=()=>{if(mode===5&&$("Wall").open)wallComparison()};

function drawEscape(){
 if(images){escapePanel("Left");escapePanel("Right")}
 const key=$("EscapeMetric").value;
 const a=row(tail.columns,active.rows[frame]),b=row(tail.columns,other.rows[frame]);
 set("LeftNote","Inner cube "+pc(a.inner,3));set("RightNote","Inner cube "+pc(b.inner,3));
 set("Pointer","Dashed square · inner cube projection. Touch a tile to compare.");
 stats([["In cube · on",pc(a.region,3)],["In cube · off",pc(b.region,3)],
        ["Change",pp(a.region-b.region)],["In Π alone",pc(a.pivot,4)]]);
 const relative=r=>r.rows[frame][1]/r.rows[0][1];
 const remaining=r=>pc(r.rows.at(-1)[1]/r.rows[0][1],2);
 const j=hist.reversal;
 const crossing=j>0?" between "+tail.times[j-1]+" and "+tail.times[j]+" T₀. Select Reversal to see the first sample after that change.":"";
 if(hist.subtractSingle){
  set("Insight","The chart subtracts the one-pulse pivot change (on − off) from the two-pulse change. The maps still show the collision. "+
   (j>0?"The difference first changes sign"+crossing:"The difference stays "+(hist.delta[0]>0?"positive":"negative")+" at all recorded times.")+
   " At 128 T₀ it is "+pp(hist.delta.at(-1))+".")
 }else{
  const comparison=j>0?"With the pivot on, retention "+(hist.delta[j]<0?"falls below":"rises above")+" the control"+crossing:
   "The pivot-"+(hist.delta[0]>0?"on":"off")+" run retains more at every recorded time from 24 T₀.";
  set("Insight",comparison+" At 128 T₀ the cube holds "+remaining(active)+" of its 24 T₀ energy with the pivot and "+remaining(other)+" without.")
 }
 const compare=key.startsWith("grids-");
 const change=key==="change"||hist.subtractSingle;
 let lines;
 if(compare||change){
  const flag=key.slice(6);
  lines=tail.grids.map((n,i)=>[gridName(n),[theme.amber,theme.blue,theme.lilac,theme.sea][i],
   change?retentionChange(n,hist.subtractSingle):lateRun(n,flag).rows.map(p=>p[1])])
 }else{
  const values=r=>r.rows.map(p=>key==="field"?p[2]+p[4]:key==="relative"?p[1]/r.rows[0][1]:p[tail.columns.indexOf(key)]);
  lines=[["Pivot on",theme.sea,values(active)],["Pivot off",theme.lilac,values(other)]]
 }
 drawPlot(tail.times,lines,{format:change?x=>sign(x*100,1)+" pp":percentTick,signed:change,
  xFormat:t=>sign(t,0)+(t===tail.times.at(-1)?" T₀":"")});
 $("Sample").hidden=false;
 set("Sample",key==="relative"?"Of 24 T₀  ·  On "+pc(relative(active),2)+"  ·  Off "+pc(relative(other),2):
   lines.map(([name,,vals])=>name+" "+(change?pp(vals[frame]):pc(vals[frame],4))).join("  ·  "));
 if($("EscapeRows").closest("details").open)escapeComparison();
 if($("Wall").open)wallComparison()
}
function exportEscape(bands,wall=false){
 const rows=[["grid",...(wall?["box_length"]:[]),"launch","pivot_enabled","U0",...(bands?["window_end",...tail.spectrum_columns]:tail.columns)]];
 const entries=wall?walls.flatMap(({base,wide})=>[["same",base],["same",wide]]):Object.entries(tail.runs);
 for(const [key,run] of entries){
  const prefix=[run.config.n,...(wall?[run.config.box_length]:[]),key.split("_").at(-1),+run.enabled,run.audit.U0];
  if(bands)run.spectrum.forEach((window,i)=>{for(const r of window)rows.push([...prefix,tail.ends[i],...r])});
  else for(const r of run.rows)rows.push([...prefix,...r])
 }
 download(rows,wall?(bands?"pivot_box_spectrum":"pivot_box_size"):(bands?"pivot_long_spectrum":"pivot_long_run"))
}
$("EscapeCSV").onclick=()=>exportEscape(true);
$("WallCSV").onclick=()=>exportEscape(false,true);
$("WallSpectra").onclick=()=>exportEscape(true,true);
