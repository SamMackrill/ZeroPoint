// Recorded 3D runs. Keep angular transport, local spin and stored energy distinct.
const drawNeighbours=(()=>{
 const data=/*NEIGHBOURS*/;
 const law=$("bondLaw"),test=$("bondTest"),seek=$("bondSeek"),metric=$("bondMetric");
 const names={edge:"Edge spring",centred:"Cell spring",active:"Open pairs",angle:"Orientation",native:"Open edges"};
 const groups={retained:"Open pairs · 0.08",active:"Open pairs · 0.02",angle:"Orientation · 0.045",
  strong:"Orientation · 0.20",native:"Open edges · 0.08",equal:"Open edges · matched energy",control:"No bonds",active10:"Open pairs · 0.10",
  centred56:"Cell spring · 0.03",weak:"Weak edge springs"};
 const tests={"56":"56³ · reference grid","72":"72³ · finer grid","88":"88³ · finer grid",
  "104":"104³ · finer grid","120":"120³ · finer grid",Wide:"72³ · wider box",
  Reverse:"56³ · reverse launch",Half:"56³ · half time step",Double:"56³ · double precision",
  Var1:"56³ · 1% variance term",Var10:"56³ · 10% variance term",
  Var100:"56³ · full variance term",Balance:"56³ · balanced launch",Speed:"56³ · same speed, no bonds"};
 const text=(id,s)=>$(id).textContent=s;
 const signed=(v,n=3)=>v==null?"—":(v>0?"+":"")+
  (v&&Math.abs(v)<.5*10**(-n)?v.toExponential(1):v.toFixed(n)).replaceAll("-","−");
 const keyFor=(l,s)=>!Number(s)?"sweep_0":(l==="edge"?"sweep":l)+"_"+s;
 const checkKey=(g,k)=>g==="angle"&&k==="Half"?"half":g==="angle"&&k==="Reverse"?"reverse":g+k;
 const refFor=k=>["72","88","104","120","Wide"].includes(k)?k:"56";
 const swatches=["--sea","--blue","--lilac","--amber","--sub","--line"];
 const gridSizes=[56,72,88,104,120];
 let checks=true, idx=7, showShells=false;
 function options(element,entries,choice){
  element.replaceChildren(...entries.map(([k,v])=>new Option(v,k)));
  if(entries.some(([k])=>String(k)===String(choice)))element.value=choice
 }
 function chooseCases(wanted){
  if(!checks)options(test,data.speeds.map(s=>[s,s===0?"0 · no bonds":String(s)]),wanted);
  else if(law.value==="weak")options(test,Object.keys(data.weak).map(k=>[k,k.split("_")[1]+" · 56³"]),wanted);
  else if(data.check[law.value])options(test,[[law.value,tests["56"]]],wanted);
  else options(test,Object.entries(tests).filter(([suffix])=>data.check[checkKey(law.value,suffix)]),wanted);
  draw()
 }
 function stage(next,group="retained",size="56"){
  checks=next;segment("bondStage",Number(next));
  idx=next?7:3;seek.max=idx+1;
  text("bondLawLabel",checks?"Interaction and strength":"Interaction");
  text("bondTestLabel",checks?"Test":"Strength · units of c");
  options(law,Object.entries(checks?groups:names),checks?group:"active");
  chooseCases(checks?size:.08)
 }
 function selection(){
  const group=law.value,k=test.value;
  if(!checks)return {record:data.screen[keyFor(group,k)],ref:data.screen.sweep_0,key:keyFor(group,k)};
  if(group==="weak")return {record:data.weak[k],ref:data.check.control56,key:k};
  const key=data.check[group]?group:checkKey(group,k);
  const variant=k==="Reverse"||k==="Half"||k==="Double"||k==="Balance"||k.startsWith("Var");
  const edgeCheck=group==="native"||group==="equal";
  const ref=data.check[variant?group+"56":(edgeCheck?"retained":"control")+refFor(k)];
  return {record:data.check[key],ref,variant,edgeCheck,key}
 }
 function frame(id,lo,hi,marks,items){
  const [g,w,h]=canvas($(id)),l=44,r=w-14,b=h-23,t=12;
  const X=i=>l+(r-l)*i/items,Y=v=>b-(b-t)*(v-lo)/(hi-lo);
  const [sea,blue,lilac,amber,sub,grid]=swatches.map(ink);
  g.font="10.5px "+getComputedStyle($("bondClock")).fontFamily;
  g.textAlign="right";g.fillStyle=sub;
  for(const [v,label] of marks){
   g.strokeStyle=v===0?sub:grid;line(g,l,Y(v),r,Y(v));g.fillText(label,l-6,Y(v)+3)
  }
  g.textAlign="center";
  return {g,b,t,l,r,X,Y,sea,blue,lilac,amber,sub,grid}
 }
 function band(f,i){
  f.g.fillStyle=f.sea;f.g.globalAlpha=.1;f.g.fillRect(f.X(i),f.t,f.X(1)-f.l,f.b-f.t);f.g.globalAlpha=1
 }
 function energy(record,ref){
  const n=record.windows.length;
  const f=frame("bondEnergy",0,1,[[0,"0%"],[.5,"50%"],[1,"100%"]],n);
  const {g,X,Y,b,sub}=f;
  band(f,idx);
  for(let i=0;i<=n;i+=n/4){
   g.fillStyle=sub;g.fillText(i*80,X(i),b+16)
  }
  for(const [rec,j,c,dash] of [[record,2,f.blue,[2,3]],[record,1,f.sea,[]],[ref,1,f.lilac,[6,4]]]){
   if(rec===record&&dash[0]===6)continue;
   g.strokeStyle=g.fillStyle=c;g.lineWidth=j===1?2:1.6;g.setLineDash(dash);
   g.beginPath();rec.history.forEach(row=>g.lineTo(X(row[0]/80),Y(row[j])));g.stroke();g.setLineDash([]);
   circle(g,X(idx+1),Y(rec.history[(idx+1)*8][j]),3,true)
  }
 }
 function signedFlow(record){
  const vals=record.windows.map(d=>d.transport==null?null:1000*d.transport);
  const peak=Math.max(.001,...vals.map(Math.abs));
  // Symmetric asinh scaling keeps weak late reversals visible, with labelled ticks.
  const scale=.1,limit=Math.asinh(peak/scale)*1.05,transform=v=>Math.asinh(v/scale);
  const ticks=[-1,0,1].map(v=>[v*transform(peak),+(v*peak).toPrecision(3)]);
  if(peak>=1)ticks.push([transform(.3),"0.3"],[-transform(.3),"−0.3"]);
  const f=frame("bondFlow",-limit,limit,ticks,vals.length),{g,X,Y,b,sea,amber,sub}=f;
  band(f,idx);
  for(const [i,v] of vals.entries()){
   const x=X(i+.5),bar=(X(1)-X(0))*.56;
   g.fillStyle=sub;g.fillText((i+1)*80,x,b+16);
   if(v===null){g.fillText("–",x,Y(0)-5);continue}
   g.fillStyle=v>=0?sea:amber;g.globalAlpha=i===idx?1:.65;
   g.fillRect(x-bar/2,Y(0),bar,Y(transform(v))-Y(0));g.globalAlpha=1
  }
 }
 function shells(record){
  const profile=record.profiles[idx+1],values=profile.shells;
  const top=Math.max(.1,Math.ceil(Math.max(...values)*10)/10);
  const f=frame("bondShells",0,top,[[0,"0%"],[top/2,Math.round(top*50)+"%"],[top,Math.round(top*100)+"%"]],7);
  const {g,X,Y,b,sea,blue,sub}=f;
  for(const [i,v] of values.entries()){
   g.fillStyle=i<3?sea:blue;g.fillRect(X(i)+3,Y(v),X(1)-X(0)-6,b-Y(v));
   g.fillStyle=sub;g.fillText([".15",".30",".45",".60",".75",".90",">.9"][i],X(i+.5),b+15)
  }
  text("shellCaption","Radial shells at "+80*(idx+1)+" T₀ · outer radius in λ₀");
  text("shellNote",pct(values.slice(3).reduce((a,b)=>a+b,0))+" sits outside the core. Cell averaging hides "+
   pct(profile.core_kinetic_variance)+" of the core’s dipole kinetic energy at this instant.")
 }
 function grids(){
  const edge=law.value==="equal"?"equal":"native";
  return gridSizes.filter(n=>data.check[edge+n]&&data.check["control"+n]&&data.check["retained"+n])
 }
 function gridProfile(record){
  const sizes=grids(),matched=law.value==="equal",edge=matched?"equal":"native";
  const i=sizes.indexOf(Number(test.value)),n=sizes[i];
  const value=(group,k)=>data.check[group+k].windows[idx].core_end;
  const left=value("retained",n),right=value(edge,n);
  const {g,X,Y,b,sea,blue,amber,sub,t}=frame("bondGrid",0,1,[[0,"0%"],[.5,"50%"],[1,"100%"]],sizes.length-1);
  g.fillStyle=sub;
  sizes.forEach((k,j)=>g.fillText(k+"³",X(j),b+16));
  g.strokeStyle=sub;g.setLineDash([2,3]);line(g,X(i),t,X(i),b);g.setLineDash([]);
  for(const [group,color] of [["control",blue],["retained",sea],[edge,amber]]){
   const ys=sizes.map(k=>Y(value(group,k)));
   g.lineWidth=2;g.strokeStyle=g.fillStyle=color;
   g.beginPath();ys.forEach((y,j)=>g.lineTo(X(j),y));g.stroke();
   ys.forEach((y,j)=>circle(g,X(j),y,i===j?4:2.5,true))
  }
  text("gridEdgeLabel",matched?"Matched edges":"Open edges");
  text("gridNote",n+"³ · Open pairs retain "+pct(left)+" and "+(matched?"matched edges":"open edges")+" "+
    pct(right)+". Cell averaging hides "+pct(record.profiles[idx+1].core_kinetic_variance)+
    " of the selected run’s core dipole kinetic energy.")
 }
 function profile(record){
  $("bondProfile").hidden=!record.profiles;$("bondCompare").hidden=!!record.profiles;
  if(!record.profiles){strength();return}
  const compare=["retained","native","equal","control"].includes(law.value)&&grids().includes(Number(test.value));
  const grid=compare&&!showShells;
  $("bondMode").hidden=!compare;segment("bondMode",grid?0:1);
  $("gridView").hidden=!grid;$("shellView").hidden=grid;
  text("profileTitle",grid?"Core retention":"Where the energy sits");
  if(grid)gridProfile(record);else shells(record)
 }
 function strength(){
  const group=law.value;
  const items=[...test.options].map(o=>group==="weak"?data.weak[o.value]:data.screen[keyFor(group,o.value)]);
  const {g,X,Y,sea,blue,sub,b}=frame("bondStrength",0,1,[[0,"0%"],[.5,"50%"],[1,"100%"]],items.length);
  items.forEach((r,i)=>{
   g.fillStyle=i===test.selectedIndex?sea:blue;g.globalAlpha=i===test.selectedIndex?1:.54;
   g.fillRect(X(i)+2,Y(r.windows[idx].core_end),X(1)-X(0)-4,b-Y(r.windows[idx].core_end));g.globalAlpha=1;
   if(i%3===0&&i<items.length-2||i===items.length-1){
    g.fillStyle=sub;g.fillText(String(r.changes.coupling||0),X(i+.5),b+16)
   }
  })
 }
 function split(id,barId,value){
  text(id,value==null?"—":pct(value)+" with launch");
  const bar=$(barId);bar.style.visibility=value==null?"hidden":"visible";
  bar.firstElementChild.style.width=100*(value||0)+"%"
 }
 function winding(record){
  const w=record.winding;
  $("bondWinding").hidden=!w;if(!w)return;
  $("turnReplay").hidden=!w.peak_path;
  const option=$("turnFlow").value,source=option.slice(0,-1),step=Number(option.at(-1));
  const rows=$("turnRows");rows.replaceChildren();
  let hits=0,valid=0,peak=0,possible=0;
  for(const c of w.cohorts){
   const d=c[source][step],row=rows.insertRow();
   const path=w.peak_path;
   if(path&&path.current===source&&path.steps===w.steps[step]&&c===w.cohorts[path.cohort])row.dataset.replay="";
   valid+=d.resolved;hits+=d.forward+d.backward;peak=Math.max(peak,d.max_excursion||0);
   possible=Math.max(possible,w.markers-d.resolved+d.reached);
   for(const v of [c.start.toFixed(2),d.resolved,d.forward,d.backward,d.max_excursion?.toFixed(4)??"—"]){
    row.insertCell().textContent=v
   }
  }
  text("turnCount",hits+" of "+valid.toLocaleString("en")+" resolved paths finished within "+w.tolerance+
   " turn of "+w.target+" turns in either direction. "+(valid?"The largest excursion was "+peak.toFixed(4)+" turns.":""));
  text("turnLimit","Each start needs "+Math.ceil(w.markers*w.required_weight)+" of "+w.markers+
   " markers turning the same way ("+100*w.required_weight+"%). Counting every unresolved path and every path that ever reached "+
   (w.target-w.tolerance).toFixed(1)+" turns gives at most "+possible+" markers in any start.")
 }
 function readouts({record,ref,variant,edgeCheck}){
  const d=record.windows[idx],control=ref.windows[idx],t=(idx+1)*80,c={...data.base,...record.changes};
  const diff=d.core_end-control.core_end;
  const calibration=law.value==="equal"?" · strength "+c.coupling.toFixed(6)+" to match the initial bond energy of Open pairs at 0.08":"";
  text("bondContext",c.n+"³ · "+c.box+" λ₀ box · "+(record.reverse?"reversed":"matched")+" launch at "+
   +c.f_seed.toFixed(5)+" cycles/T₀ · core radius "+c.core+" λ₀ · "+(c.dtype==="float64"?"FP64":"FP32")+calibration);
  text("bondKept",pct(d.core_end));
  const refName=variant||test.value==="Speed"?"original":edgeCheck?"open pairs":"no bonds";
  text("bondChange",record===ref?"Reference":signed(diff*100,2)+" pts vs "+refName);
  text("bondRef",record===ref?"Reference selected":refName[0].toUpperCase()+refName.slice(1));
  $("bondRef").parentElement.hidden=record===ref;
  text("bondQ",signed(d.transport==null?null:1000*d.transport));
  $("bondQ").style.color=d.transport<0?"var(--amber)":"var(--sea)";
  seek.value=idx+1;text("bondClock",(t-80)+"–"+t+" T₀");seek.setAttribute("aria-valuetext",$("bondClock").textContent);
  split("bondForward","bondFlowBar",d.forward);
  split("bondSpin","bondSpinBar",d.spin_forward);
  text("bondRead",d.alignment==null?"The core fell below the measurement threshold.":
    "Opposing directions cancel "+pct(d.cancellation)+" of gross flow within snapshots. Neighbour spin alignment is "+
    d.alignment.toFixed(3)+" on a scale from −1 to +1.");
  const button=$("bondTrace"),match=c.coupling===0?"matched":Object.keys(data.traces).find(g=>{
   const [l,s]=data.traces[g];return l===c.bond&&s===c.coupling
  });
  button.hidden=!match||c.n!==56||record.reverse||c.step_fraction!==1||c.variance_penalty>0||c.f_seed!==data.base.f_seed||c.dtype!==data.base.dtype;
  button.dataset.name=match||"";button.dataset.window=idx>=4?"_late":"";
  button.textContent=idx>=4?"Late tracers ↗":"Launch tracers ↗";
  let message="At "+t+" T₀, "+pct(d.total_end)+" of the launch energy remains in the box. The core "+
    (d.core_loss>=0?"lost ":"gained ")+Math.abs(100*d.core_loss).toFixed(2)+" percentage points in this interval.";
  if(d.net!=null)message+=" The net flow followed the launch at "+pct(d.positive_time)+" of sampled times.";
  if(checks&&law.value!=="equal"&&gridSizes.includes(Number(test.value))){
   const mesh=gridSizes.map(n=>data.check[law.value+n]).filter(Boolean);
   const values=mesh.map(r=>r.windows[idx].core_end);
   if(values.length>=3){
    const changes=values.slice(1).map((v,i)=>Math.abs(v-values[i]));
    const maxChange=Math.max(...changes.slice(-2));
    message+=" Across the last two mesh refinements, the larger change in retention is "+
      (100*maxChange).toFixed(2)+" points, "+(maxChange>.01?"above":"within")+" the one-point tolerance.";
    if((law.value==="retained"||law.value==="native")&&grids().includes(Number(test.value))){
     const gap=Math.abs(data.check["retained"+test.value].windows[idx].core_end-data.check["native"+test.value].windows[idx].core_end);
     message+=" Changing how the same spring is placed on this grid shifts retention by "+(100*gap).toFixed(2)+" points."
    }
   }
  }
  text("bondSummary",message);
  $("bondCycle").hidden=d.turns_per_period==null;
  if(d.turns_per_period!=null){
   const gross=d.gross_per_period,net=Math.abs(d.turns_per_period);
   text("bondPeriod","Turns per cycle · "+(1/record.frequency).toFixed(2)+" T₀ per cycle");
   text("cycleGross",gross.toFixed(5));text("cycleAbs",d.unsigned_net_per_period.toFixed(5));
   text("cycleNet",signed(d.turns_per_period,5));
   $("bondTrack").firstElementChild.style.width=pct(net/2);
   $("bondTrack").lastElementChild.style.width=pct((gross-net)/2);
   text("cycleNote","If all local flow pointed forward at the recorded speeds, it would reach "+
    pct(gross/2)+" of the target. The filled length shows that share. The rest would require faster transport or a different energy distribution.")
   winding(record)
  }
  profile(record)
 }
 function table(){
  for(const opt of metric.options){
   opt.disabled=opt.value==="core_kinetic_variance"?!checks:opt.value.endsWith("_per_period")&&(!checks||idx!==7);
   if(opt.disabled&&opt.selected)metric.value="core_end"
  }
  const field=metric.value,table=$("bondTable");
  const value=r=>field==="core_kinetic_variance"?r?.profiles[idx+1].core_kinetic_variance:r?.windows[idx]?.[field];
  const format=v=>v==null?"—":field==="transport"?signed(1000*v):field==="alignment"?signed(v):
    field==="turns_per_period"?signed(v,5):field==="gross_per_period"?v.toFixed(5):pct(v);
  const labels=checks?[...Object.keys(data.picks),"native","equal"]:Object.keys(names);
  const labelsText=checks?["Test",...labels.map(k=>groups[k])]:["Strength",...Object.values(names)];
  const entries=checks?Object.keys(tests):data.speeds;
  const rows=entries.map(k=>labels.map(group=>checks?data.check[checkKey(group,k)]:data.screen[keyFor(group,k)]));
  const limit=field==="transport"||field.endsWith("_per_period")?Math.max(1e-8,...rows.flat().map(r=>Math.abs(value(r)||0))):1;
  text("bondTableTitle",(checks?"Controls":"All strengths")+" at "+80*(idx+1)+" T₀");
  text("bondTableHint","Select a value to open its run. "+
    (checks?"Blank cells indicate an untested combination. Turns per cycle use the final window. The selector includes extra spring controls.":"Strength zero is one shared control.")+
    (field==="transport"?" Net flow is weighted by the retained fraction.":""));
  table.replaceChildren();
  const head=table.createTHead().insertRow();
  labelsText.forEach(c=>{const th=document.createElement("th");th.scope="col";th.textContent=c;head.append(th)});
  const body=table.createTBody();
  for(const [i,k] of entries.entries()){
   const tr=body.insertRow(),name=tr.insertCell();
   name.textContent=checks?tests[k]:String(k);
   for(const [j,g] of labels.entries()){
    const cell=tr.insertCell(),r=rows[i][j];if(!r)continue;
    const val=value(r),btn=document.createElement("button");
    btn.type="button";btn.textContent=format(val);
    btn.setAttribute("aria-pressed",String(law.value===g&&test.value===String(k)));
    btn.setAttribute("aria-label",labelsText[j+1]+", "+name.textContent+", "+btn.textContent);
    if(val!=null)btn.style.background="color-mix(in srgb,var("+(val<0?"--amber":"--sea")+") "+(Math.abs(val)/limit*19)+"%,transparent)";
    btn.onclick=()=>{law.value=g;chooseCases(k);law.focus({preventScroll:true});$("bondSettings").scrollIntoView({block:"start"})};
    cell.append(btn)
   }
  }
 }
 function draw(){
  if($("neighbours").hidden||!test.value)return;
  const chosen=selection();
  $("turnReplay").dataset.run=chosen.key;
  energy(chosen.record,chosen.ref);signedFlow(chosen.record);readouts(chosen);table()
 }
 function move(step,strengthChart){
  if(strengthChart)test.selectedIndex=Math.min(test.options.length-1,Math.max(0,step));
  else idx=Math.min(Number(seek.max)-1,Math.max(0,step));
  draw()
 }
 for(const id of ["bondEnergy","bondFlow","bondStrength"]){
  const el=$(id),strengthChart=id==="bondStrength";
  el.onpointerdown=e=>{
   const bounds=el.getBoundingClientRect();
   const x=(e.clientX-bounds.left-44)/(bounds.width-58);
   move(Math.floor(x*(strengthChart?test.options.length:Number(seek.max))),strengthChart)
  };
  el.onkeydown=e=>{
   if(!["ArrowRight","ArrowLeft"].includes(e.key))return;
   e.preventDefault();move((strengthChart?test.selectedIndex:idx)+(e.key==="ArrowRight"?1:-1),strengthChart)
  }
 }
 [...$("bondStage").children].forEach((b,i)=>b.onclick=()=>stage(!!i));
 [...$("bondMode").children].forEach((b,i)=>b.onclick=()=>{showShells=!!i;draw()});
 function selectGrid(i){
  const sizes=grids();test.value=sizes[Math.max(0,Math.min(sizes.length-1,i))];draw()
 }
 $("bondGrid").onpointerdown=e=>{
  const rect=e.target.getBoundingClientRect();
  selectGrid(Math.round((e.clientX-rect.left-44)/(rect.width-58)*(grids().length-1)))
 };
 $("bondGrid").onkeydown=e=>{
  if(!["ArrowRight","ArrowLeft"].includes(e.key))return;
  e.preventDefault();selectGrid(grids().indexOf(Number(test.value))+(e.key==="ArrowRight"?1:-1))
 };
 law.onchange=()=>chooseCases(test.value);test.onchange=draw;metric.onchange=table;
 $("turnFlow").onchange=()=>winding(selection().record);
 seek.oninput=()=>move(Number(seek.value)-1,false);
 function download(rows,name){
  const url=URL.createObjectURL(new Blob([rows.map(row=>row.join(",")).join("\r\n")],{type:"text/csv"}));
  const a=document.createElement("a");a.href=url;a.download="neighbours-"+name+".csv";a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000)
 }
 $("turnExport").onclick=()=>{
  const rows=[["run","start_T0","end_T0","core","current","steps","markers","resolved","forward","backward",
               "reached","median_abs","max_abs","max_excursion","target","tolerance","required_weight"]];
  for(const [key,{winding:w}] of Object.entries(data.check)){
   if(!w)continue;
   for(const c of w.cohorts)for(const source of ["centred","faces"]){
    c[source].forEach((d,i)=>rows.push([key,c.start,c.end,c.core,source,w.steps[i],w.markers,d.resolved,
     d.forward,d.backward,d.reached,d.median_abs,d.max_abs,d.max_excursion,w.target,w.tolerance,w.required_weight]))
   }
  }
  download(rows,"winding")
 };
 $("bondExport").onclick=()=>{
  const rows=[],fields=Object.keys(data.check.control56.windows.at(-1));
  rows.push(["stage","run","law","strength","grid_n","box_lambda0","f_seed","reverse","dtype","step_fraction","variance_penalty",
             "release","initial_core_bonds","start_T0","end_T0","late_frequency","late_purity","core_kinetic_variance",...fields]);
  for(const group of checks?["check","weak"]:["screen"]){
   for(const [name,r] of Object.entries(data[group])){
    const c={...data.base,...r.changes};
    r.windows.forEach((d,i)=>rows.push([group,name,c.bond,c.coupling,c.n,c.box,c.f_seed,r.reverse,c.dtype,c.step_fraction,
      c.variance_penalty,r.release,r.initial_core_bonds,80*i,80*(i+1),i===7?r.frequency:null,i===7?r.purity:null,
      r.profiles?.[i+1].core_kinetic_variance,...fields.map(k=>d[k])]))
   }
  }
  download(rows,checks?"checks":"sweep")
 };
 function waveCheck(){
  const {reference,results}=data.wave;
  text("waveRef","Predicted phase speed "+reference.phase_speed.toFixed(6)+
   " c · Predicted energy speed "+reference.energy_speed.toFixed(6)+" c");
  for(const [i,cell] of results.active.entries()){
   const row=$("waveErrors").insertRow();
   row.insertCell().textContent=cell.n+"³";
   for(const record of [cell,results.native[i]])for(const field of ["phase_speed","energy_speed"]){
    row.insertCell().textContent=(100*Math.abs(record[field]/reference[field]-1)).toFixed(3)+"%"
   }
  }
 }
 waveCheck();stage(true);
 new ResizeObserver(draw).observe($("neighbours"));
 matchMedia("(prefers-color-scheme: dark)").addEventListener("change",draw);
 return key=>{
  if(!key){draw();return}
  const w=data.check[key].winding,path=w.peak_path;
  $("turnFlow").value=path.current+w.steps.indexOf(path.steps);
  stage(true,key.replace(/\d+$/,""),key.match(/\d+$/)[0]);
  $("bondWinding").querySelector("details").open=true;
  $("turnFlow").focus({preventScroll:true});
  $("bondWinding").scrollIntoView({block:"start"})
 }
})();
