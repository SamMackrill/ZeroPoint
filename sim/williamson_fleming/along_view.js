// --- Push it along ---
const alongData=/*ALONG*/;
const sledge=(()=>{
 const D=alongData,{World,wrap}=AlongWorld,TAU=2*Math.PI,{sin,cos,sqrt,min,max,abs,round,floor,ceil,hypot,atan2}=Math,clamp=(v,a,b)=>max(a,min(b,v)),E=D.runs.electron,PM=E.start_energy/2/E.spin*D.set.compton,SWING=E.rate/2,LOTS=[...E.lots,...D.runs["electron/fast"].lots];
 // The wave swings once while its pairs turn twice. `lag` says how far behind in its swing it is for each unit of length.
 const stripe=q=>TAU/q.lag;
 const PLUS="#ff9e5c",MINUS="#5cb0ff",HARD={small:.03,middle:.06},SPREAD={small:4.6,middle:6.2,electron:13},QUIET=1.5,GLIDE=26;
 const gamma=v=>1/sqrt(1-v*v),weigh=k=>bothData.spins.find(r=>r.spin===bothData.states[k].spin).energy;
 let kind="push",which="small",way=0,aim=.3,cut=2,s=null,rate=1,m=1,owed=0,job=0,busy=false,goal=0,given=0,field=0,stage="rest",since=0,own=0,was=0,trace=[],told=0,t=0,marked=null,shot=null;
 const put=(k,v)=>{const e=$("Along"+k);if(e.textContent!==v)e.textContent=v},value=k=>$("Along"+k).value,wave=()=>kind==="wave";

 // --- What goes on ----------------------------------------------------------------------------------
 function begin(){
  ++job;busy=false;owed=goal=given=field=since=own=told=t=0;stage="rest";trace=[];marked=shot=null;if(wave()){picked();return}
  const q=halves.state(which);rate=q.rate;m=q.m;s=new World({size:q.size,m,h:q.h,hold:q.hold,dt:min(.3,.6/q.rate,.24/q.m)}).load(q);was=s.clock().turn;note()
 }
 /** What the plates have to give for the speed we aim at: speed times weight, and more when it is fast */
 const need=()=>gamma(aim)*aim*weigh(which)*m;
 /** The field of the plates from now on, and what comes next */
 function plan(){
  const now=s.time*m,most=HARD[which]*m*m,soft=v=>clamp(v/(16*Math.PI*most/m),.04,1);
  if(stage==="rest"&&now>=QUIET)stage="push";
  if(stage==="push"){if(given<need()-1e-6)return min(most*soft(need()-given),field+most/8,(need()-given)/16/Math.PI/s.dt);stage="glide";since=now}
  if(stage==="glide"&&kind==="stop"&&now-since>GLIDE/2)stage="brake";
  if(stage==="brake"){if(given>1e-6)return -min(most*soft(given),abs(min(0,field))+most/8,given/16/Math.PI/s.dt);stage="still";since=now}
  return 0
 }
 function step(){
  if(s.count%4===3){field=plan();given+=16*Math.PI*field*s.dt;s.plates=[0,0,0];s.plates[way]=field}s.step();
  if(s.count%2===0){const {turn}=s.clock();own-=wrap(turn-was);was=turn;if(s.time-told>=.6/m)note()}
 }
 function note(){told=s.time;trace.push([s.time*m,s.where()[way]*m,own,rate*s.time]);if(trace.length>2400)trace.splice(0,800)}
 const over=()=>!wave()&&(stage==="glide"&&kind==="push"&&s.time*m-since>GLIDE||stage==="still"&&s.time*m-since>GLIDE/2);
 /** How fast it goes and how fast its clock runs, over the last while */
 function pace(i=trace.length-1,long=8){const b=trace[i];let j=i;while(j>0&&b[0]-trace[j][0]<long)--j;const a=trace[j],d=b[0]-a[0];return d<3?{v:0,clock:1}:{v:(b[1]-a[1])/d,clock:(b[2]-a[2])/(b[3]-a[3])}}
 /** Units of time in a second. The pairs of the live ones turn once in three quarters of a second. */
 const quick=()=>(wave()?TAU/3.2/SWING:TAU/rate/.75)*+value("Pace");
 function forward(dt){if(wave()){t+=dt*quick();return}owed+=dt*quick();const at=performance.now();while(owed>=s.dt){if(over()){owed=0;break}if(performance.now()-at>26){owed=min(owed,.9*s.dt);break}step();owed-=s.dt}}
 function tick(dt){if(!s&&!wave())begin();++job;busy=false;goal=0;forward(clamp(dt,0,.05));picture();return !over()}
 /** Work ahead a little at a time, so that the page doesn't stop */
 function ahead(){goal=1;const mine=++job;busy=true;const go=()=>{if(mine!==job)return;if(root.hidden||$("View_along").hidden){busy=false;return}const at=performance.now();while(!over()&&performance.now()-at<30)step();if(!over())setTimeout(go,0);else{goal=0;busy=false;draw()}};setTimeout(go,0)}

 // --- The cut -----------------------------------------------------------------------------------------
 const SHOTS={};
 function saved(i){
  if(SHOTS[i])return SHOTS[i];const q=D.cuts[i],read=k=>Uint8Array.from(atob(q[k]),c=>c.charCodeAt(0)),lot=i?LOTS[i-1]:null;
  return SHOTS[i]={wide:q.n,high:q.n,one:q.step,mid:q.middle,much:Float32Array.from(read("much"),v=>(v/255)**2),turned:Float32Array.from(read("swing"),v=>v/256*TAU),agree:Float32Array.from(read("agree"),v=>(v/255)**2),told:true,v:lot?lot.v:0,pace:lot?lot.pace*SWING:SWING,lag:lot?lot.lag:0}
 }
 function picked(){shot=saved(cut)}
 const O=[0,0];
 /** The same for the live one: a slice one step thick on each side of its middle, with the way it goes to the right. Across its spin we look along the spin. */
 function sliced(){
  const {size,off,charges:[c]}=s,up=way?0:1,deep=way?1:2,wide=size[way],high=size[up],n=wide*high,C=new Float32Array(n),S=new Float32Array(n),much=new Float32Array(n),agree=new Float32Array(n),turned=new Float32Array(n),k=clamp(floor(c.x[deep]+s.half[deep]),0,size[deep]-2);let most=0;
  for(const d of [k,k+1])for(let a=0;a<wide;a++)for(let b=0;b<high;b++){const i=a*off[way]+b*off[up]+d*off[deep],j=b*wide+a,q=s.much(i)/2;much[j]+=q;agree[j]+=hypot(s.p[3*i],s.p[3*i+1],s.p[3*i+2])/2;if(q>1e-9){s.turnedAt(i,O);C[j]+=q*O[1]*cos(O[0]);S[j]+=q*O[1]*sin(O[0])}}
  const blur=f=>{const g=f.slice();for(let b=1;b<high-1;b++)for(let a=1;a<wide-1;a++){const j=b*wide+a;f[j]=.4*g[j]+.15*(g[j-1]+g[j+1]+g[j-wide]+g[j+wide])}};for(let i=0;i<2;i++){blur(C);blur(S)}
  for(let j=0;j<n;j++){turned[j]=-atan2(S[j],C[j]);most=max(most,much[j])}for(let j=0;j<n;j++)much[j]/=most;
  return {wide,high,one:1,mid:[c.x[way]+s.half[way],c.x[up]+s.half[up]],much,agree,turned}
 }
 const HUES=Array.from({length:360},(_,i)=>{const a=i/360*TAU;return [round(150+100*cos(a)),round(135+88*cos(a-2.15)),round(158+92*cos(a-4.2))]}),hue=a=>HUES[((round(a/TAU*360)%360)+360)%360],shade=a=>`rgb(${hue(a)})`;
 const GREY=[96,112,126],clear=v=>clamp(Math.log(max(v,1e-9)/.0005)/Math.log(20),0,1),sheet=document.createElement("canvas");
 /** Colours for how far the pairs have turned, and more of them where there is more of the wave. Grey where hardly any pairs are left to tell it by. */
 function paint(q,more){
  sheet.width=q.wide;sheet.height=q.high;const g=sheet.getContext("2d"),d=g.createImageData(q.wide,q.high);
  for(let b=0;b<q.high;b++)for(let a=0;a<q.wide;a++){const j=b*q.wide+a,o=4*((q.high-1-b)*q.wide+a),c=hue(q.turned[j]+more),w=q.told?.22+.78*clear(q.agree[j]):1;for(let i=0;i<3;i++)d.data[o+i]=w*c[i]+(1-w)*GREY[i];d.data[o+3]=255*clamp(1.25*sqrt(q.much[j])-.06,0,1)}g.putImageData(d,0,0);return sheet
 }

 // --- The picture ------------------------------------------------------------------------------------
 const write=(g,l,x,y,c="#cfe0ea",px=12,side="center")=>{g.font=`600 ${px}px system-ui,sans-serif`;g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.85)";g.strokeText(l,x,y);g.fillStyle=c;g.fillText(l,x,y)};
 function dial(g,x,y,r,a,name,turns,own_){
  if(own_)for(let i=0;i<36;i++){g.strokeStyle=shade(i/36*TAU);g.lineWidth=r*.24;g.beginPath();g.arc(x,y,r*.88,-TAU/4+(i-.55)/36*TAU,-TAU/4+(i+.55)/36*TAU);g.stroke()}else{g.strokeStyle="#8fa6b5";g.lineWidth=r*.1;g.beginPath();g.arc(x,y,r*.95,0,TAU);g.stroke()}
  g.fillStyle="rgba(6,18,30,.8)";g.beginPath();g.arc(x,y,r*.76,0,TAU);g.fill();g.strokeStyle=own_?shade(a):"#e8f0f5";g.lineWidth=max(2.5,r*.12);g.lineCap="round";g.beginPath();g.moveTo(x,y);g.lineTo(x+r*.66*sin(a),y-r*.66*cos(a));g.stroke();g.lineCap="butt";write(g,name,x,y-r-8,"#cfe0ea",11);write(g,turns,x,y+r+16,"#e8f0f5",12)
 }
 /** Where it is now and how it stands, in units of 1/m */
 const state_=()=>{if(wave()){const {v,pace:p}=shot;return {x:v*t,v,own:p*t,rest:SWING*t,q:shot,more:p*t}}const {v}=pace(),q=sliced();return {x:s.where()[way]*m,v:abs(v),own,rest:rate*s.time,q:{...q,one:q.one/1},more:0}};
 function scene(g,W,H,now=state_(),{dials=true,kept=wave(),bars=kept,ring=true,reach=SPREAD[kept?"electron":which]}={}){
  const {x:X,v,q,more}=now,unit=kept?1:m,low=dials?64:0,k=min(W/2/reach,(H-low)/2/reach/.72),cx=W/2,cy=(H-low)/2,one=q.one*unit*k;
  const back=g.createRadialGradient(cx,cy,10,cx,cy,W*.7);back.addColorStop(0,"#0b2135");back.addColorStop(1,"#040b15");g.fillStyle=back;g.fillRect(0,0,W,H);
  g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(paint(q,more),cx-(q.mid[0]+.5)*one,cy-(q.high-q.mid[1]-.5)*one,q.wide*one,q.high*one);
  // The pairs stay where they are. They point away from the charge, as they would see it.
  const gap=reach/4.6,near=ceil((X-W/2/k)/gap-1),far=floor((X+W/2/k)/gap+1),rows=ceil((H-low)/2/k/gap)+1,L=.33*gap,fast=gamma(min(.95,v));if(ring&&(marked===null||marked<near))marked=marked===null?1:far-1;
  for(let i=near;i<=far;i++)for(let r=-rows;r<rows;r++){
   const dx=i*gap-X,dy=(r+.5)*gap,l=hypot(fast*dx,dy),a=fast*dx/l,b=dy/l,px=cx+dx*k,py=cy-dy*k;if(py>H-low+4)continue;const u=round(q.mid[0]+dx/unit/q.one),w=round(q.mid[1]+dy/unit/q.one),there=u>=0&&w>=0&&u<q.wide&&w<q.high?q.agree[w*q.wide+u]:1,it=ring&&i===marked&&r===0,e=L*k*max(.12,there);
   g.globalAlpha=it?1:.2+.55*there;g.lineCap="round";g.lineWidth=max(1.4,.11*L*k);for(const [t_,c] of [[-1,MINUS],[1,PLUS]]){g.strokeStyle=g.fillStyle=c;g.beginPath();g.moveTo(px,py);g.lineTo(px+t_*e*a,py-t_*e*b);g.stroke();g.beginPath();g.arc(px+t_*e*a,py-t_*e*b,max(1.8,.17*L*k),0,TAU);g.fill()}
   if(it){g.strokeStyle="#fff";g.lineWidth=1.8;g.beginPath();g.arc(px,py,1.45*L*k,0,TAU);g.stroke()}
  }g.globalAlpha=1;g.lineCap="butt";
  // The charge, where its field seems to come from
  {const o=kept?E.start_off/fast:0,px=cx+o*k,r=max(6,.03*W);g.fillStyle="rgba(217,72,47,.92)";g.beginPath();g.arc(px,cy,r,0,TAU);g.fill();g.strokeStyle="#fff";g.lineWidth=max(1.5,r*.2);g.beginPath();g.moveTo(px-r*.5,cy);g.lineTo(px+r*.5,cy);g.moveTo(px,cy-r*.5);g.lineTo(px,cy+r*.5);g.stroke()}
  if(!kept&&field){const f=clamp(abs(field)/HARD[which]/m/m,.15,1),d=field>0;for(const [x,c,l] of [[0,d?PLUS:MINUS,d?"+":"−"],[W,d?MINUS:PLUS,d?"−":"+"]]){const G=g.createLinearGradient(x,0,x?W-60:60,0);G.addColorStop(0,c);G.addColorStop(1,"rgba(0,0,0,0)");g.globalAlpha=.55*f;g.fillStyle=G;g.fillRect(x?W-60:0,0,60,H-low);g.globalAlpha=1;write(g,l,x?W-16:16,cy+8,"#fff",24)}write(g,d?"the plates push it on":"the plates hold it back",cx,20,"#e8f0f5",12)}
  if(bars){
   // How wide the stripes are, ours and de Broglie's
   if(v>0){const y=H-low-14,ours=stripe(q)*k,his=TAU*D.set.compton/PM/v/fast*k;for(const [l,c,h,name] of [[ours,"#ffd76a",y-22,"our stripes"],[his,"#e8f0f5",y,"de Broglie’s"]]){const a=cx-min(l,.94*W)/2,b=cx+min(l,.94*W)/2;g.strokeStyle=c;g.lineWidth=2.5;g.beginPath();g.moveTo(a,h-5);g.lineTo(a,h+5);g.moveTo(a,h);g.lineTo(b,h);g.moveTo(b,h-5);g.lineTo(b,h+5);g.stroke();write(g,name,b+8>W-90?a+4:b+8,b+8>W-90?h-6:h+4,c,11,"left")}}
   const pm=2/PM*k;g.strokeStyle=g.fillStyle="#cfe0ea";g.lineWidth=2;g.beginPath();g.moveTo(16,20);g.lineTo(16+pm,20);g.stroke();write(g,"2 pm",16+pm/2,36,"#cfe0ea",11)
  }
  if(dials){const r=21,y=H-36;g.fillStyle="rgba(4,11,21,.86)";g.fillRect(0,H-low,W,low);const [a,b]=[W*.3,W*.7],turns=v=>`${num(v/TAU,1)} ${kept?"swings":"turns"}`;for(const [x,an,n,own_] of [[a,now.rest,"one left behind",false],[b,now.own,"its own clock",true]]){dial(g,x,y+4,r,an,"",``,own_);write(g,n,x+r+10,y-2,"#cfe0ea",12,"left");write(g,turns(an),x+r+10,y+16,"#e8f0f5",13,"left")}}
 }
 function picture(){if(!s&&!wave())first();if(wave()&&!shot)picked();if(!playing&&goal&&!busy)ahead();const [g,W,H]=fit($("AlongStage"));scene(g,W,H);words()}
 function draw(){picture();charts()}

 // --- What it says ------------------------------------------------------------------------------
 const percent=(v,d=0)=>num(100*v,d).replace("−0","0")+"%";
 function words(){
  const set=(lh,l,ls,rh,r,rs)=>{put("LeftHead",lh);put("Left",l);put("LeftSay",ls);put("RightHead",rh);put("Right",r);put("RightSay",rs)};
  if(wave()){
   const {v}=shot,ours=v&&stripe(shot)*PM,his=TAU*D.set.compton/(v||1)/gamma(v);put("Top","An electron’s charge and weight");if(!v)set("Its stripes","none","all in step","De Broglie’s","none","either");else set("Its stripes are",num(ours,1),"pm wide","De Broglie’s are",num(his,1),"pm wide");
   put("Say",v?`It goes at ${percent(v)} of light speed. In front the wave is behind what it is at the back, so one colour after another runs through it, along the rim where there are pairs to show it. From one place to the next with the same colour is one stripe.`:"It is at rest. The wave swings everywhere together, so all of it changes colour at once.")
  }else{
   const {v,clock}=pace();put("Top","What it does");set("It goes at",percent(abs(v)),"of light speed","Its clock runs at",percent(clock),"of one left behind");
   put("Say",stage==="rest"?"It is at rest. The pairs in the wave turn all together, so it has one colour, and that changes all at once.":stage==="push"?"The plates push it, and it goes faster and faster. The pairs stay where they are. Watch the ringed one: it only turns as the charge goes by.":stage==="glide"?`The plates are off, and it goes on by itself. Pairs in front are behind those at the back now, so you see ${way?"stripes across its path":"stripes"}. And its clock runs slow.`:stage==="brake"?"Now the plates hold it back, just as long and as hard as they pushed.":"It has stopped, and its clock keeps up again. But it stays behind by what it lost on the way.")
  }graph()
 }
 function graph(){
  const [g,W,H]=fit($("AlongLine")),span=(c,l)=>`<span style="color:var(${c})">${l}</span>`;
  if(wave()){
   // The wave along its path, as it is now
   const q=shot,k=round(q.mid[1]),lo=-11,a=axes(g,W,H,{x0:lo*PM,x1:-lo*PM,y0:-1.25,y1:1.25,yt:[-1,0,1],yf:v=>num(v,0),xt:[-4,-2,0,2,4],xf:v=>num(v,0),xl:"Place along its path, pm"}),p=[],his=[],now=q.pace*t,sure=[[]],f=a_=>cos(q.turned[k*q.wide+a_]+now);
   const mid=(()=>{let c=0,z=0;for(let i=0;i<q.wide;i++){const w=q.much[k*q.wide+i],b=q.turned[k*q.wide+i]+q.lag*(i-q.mid[0])*q.one;c+=w*cos(b);z+=w*sin(b)}return atan2(z,c)})();
   for(let i=0;i<q.wide;i++){const x=(i-q.mid[0])*q.one;if(abs(x)>-lo)continue;const w=sqrt(q.much[k*q.wide+i]);const at=[a.x(x*PM),a.y(w*f(i))];p.push(at);if(clear(q.agree[k*q.wide+i])>.5)sure.at(-1).push(at);else if(sure.at(-1).length)sure.push([])}
   for(let i=0;i<=160;i++){const x=lo+i/160*-2*lo;his.push([a.x(x*PM),a.y(cos(mid+now-q.v*gamma(q.v)*x*PM/D.set.compton))])}line(g,his,css("--sub"),1.4,[5,5]);line(g,p,css("--amber"),1.2);for(const l of sure)if(l.length>1)line(g,l,css("--amber"),3.2);$("AlongKey").innerHTML=span("--amber","our wave along its path (thin where hardly any pairs are left to tell)")+"<span>dashed: de Broglie’s</span>";return
  }
  const t1=trace.at(-1)[0],w=max(24,min(110,t1)),t0=max(0,t1-w),gap=w>60?20:w>30?10:5,a=axes(g,W,H,{x0:t0,x1:t0+w,y0:0,y1:1.1,yt:[0,.25,.5,.75,1],yf:v=>num(100*v,0)+"%",xt:[0,1,2,3,4,5,6,7].map(i=>(ceil(t0/gap)+i)*gap).filter(v=>v<=t0+w),xf:v=>num(v,0),xl:"Units of time"}),all=trace.map((q,i)=>[q[0],i]).filter(q=>q[0]>=t0).map(([x,i])=>({x,...pace(i)}));
  line(g,all.map(q=>[a.x(q.x),a.y(sqrt(1-min(.9,q.v*q.v)))]),css("--sub"),1.4,[5,5]);line(g,all.map(q=>[a.x(q.x),a.y(clamp(abs(q.v),0,1.1))]),css("--sea"),2.6);line(g,all.map(q=>[a.x(q.x),a.y(clamp(q.clock,0,1.1))]),css("--amber"),2.6);$("AlongKey").innerHTML=span("--sea","how fast it goes")+span("--amber","how fast its clock runs")+"<span>dashed: Einstein’s clock at that speed</span>"
 }
 const KINDS=[["electron","--amber","an electron’s charge"],["middle","--sea","4.6 times as much"],["small","--lilac","21 times as much"]];
 function charts(){
  for(const [id,f,says,y0,y1,yt,yf] of [["AlongHeavy",l=>l.energy,v=>gamma(v),.98,1.2,[1,1.05,1.1,1.15],v=>num(v,2)],["AlongClock",l=>l.pace,v=>1/gamma(v),.82,1.02,[.85,.9,.95,1],v=>percent(v)],["AlongShort",l=>l.long,v=>1/gamma(v),.82,1.02,[.85,.9,.95,1],v=>percent(v)]]){
   const [g,W,H]=fit($(id)),a=axes(g,W,H,{x0:0,x1:.56,y0,y1,yt:yt.filter(v=>v>=y0),yf,xt:[0,.2,.4],xf:v=>num(100*v,0)+"%",xl:"Its speed"}),p=[];for(let i=0;i<=56;i++)p.push([a.x(i/100),a.y(says(i/100))]);line(g,p,css("--sub"),1.6);
   for(const [k,c] of KINDS)for(const [n,r] of Object.entries(D.runs)){if(n.split("/")[0]!==k||n==="electron/coarse")continue;for(const l of [{v:0,energy:1,pace:1,long:1},...r.lots]){const x=a.x(l.v),y=a.y(f(l));g.strokeStyle=g.fillStyle=css(c);g.lineWidth=2;g.beginPath();g.arc(x,y,4.2,0,TAU);if(r.way)g.fill();else g.stroke()}}
  }
  $("AlongRunsKey").innerHTML="<span>line: Einstein</span>"+KINDS.map(([,c,l])=>`<span style="color:var(${c})">${l}</span>`).join("")+"<span>full dots: pushed along the spin</span><span>rings: pushed across it</span>"
 }

 // --- Controls ------------------------------------------------------------------------------------
 const BUTTONS={push:"Push",stop:"Stop",wave:"Wave"};
 function controls(){for(const [k,b] of Object.entries(BUTTONS))$("Along"+b+"Show").setAttribute("aria-pressed",String(k===kind));$("AlongPushBar").hidden=wave();$("AlongWaveBar").hidden=!wave();$("AlongLine").setAttribute("aria-label",wave()?"Our wave along its path, as it swings, and the wave that Louis de Broglie says an electron of that speed has":"How fast it goes and how fast its clock runs, over time");put("AimOut",`${num(100*aim,0)}% of light speed`);$("AlongAim").setAttribute("aria-valuetext",`${num(100*aim,0)}% of light speed`);put("Note",wave()?"A cut from our long runs, along its spin. The colour shows where the wave is in its swing. It swings once while its pairs turn twice. In the grey middle hardly any pairs are left to tell it by. The plus is where its field seems to come from.":way?"A cut along its spin. The colour shows how far the pairs in the wave have turned.":"We look along its spin. The colour shows how far the pairs in the wave have turned.")}
 function first(){begin();controls();if(calm()&&!wave())ahead()}
 const go=()=>{if(calm()&&playing)pause();first();draw();if(!playing&&!calm())toggle()};
 const looks={push:()=>{kind="push";go()},stop:()=>{kind="stop";go()},wave:()=>{kind="wave";go()}};
 function setup(){
  for(const [k,b] of Object.entries(BUTTONS))$("Along"+b+"Show").onclick=looks[k];$("AlongAgain").onclick=go;$("AlongAim").oninput=()=>{aim=+value("Aim")/100;controls()};$("AlongAim").onchange=go;$("AlongWay").onchange=()=>{way=+value("Way");go()};$("AlongCharge").onchange=()=>{which=value("Charge");go()};
  for(const [i,c] of D.cuts.entries()){const o=document.createElement("option");o.value=String(i);o.textContent=i?`${num(100*c.v,0)}% of light speed`:"rest";o.selected=i===cut;$("AlongFast").append(o)}$("AlongFast").onchange=()=>{cut=+value("Fast");go()};tables()
 }
 function tables(){
  const all=Object.values(D.runs).flatMap(r=>r.lots),share=r=>r.start_energy/r.start_rate/r.spin;
  put("Far",num(max(...E.lots.map(l=>l.far))/E.start_size,0));put("Lost",percent(max(...all.map(l=>abs(1-l.last/l.first)))));put("Off",num(abs(E.start_off)*PM,1));{const [,far,tip]=D.tipped.at(-1);put("Tip",num(tip,0)+"°");put("TipFar",num(far*PM,0))}put("More",percent(share(E)-1));{const others=bothData.rules.map(r=>r.energy/r.rate/bothData.set.electron-1);put("Less",percent(min(...others)));put("Most",percent(max(...others)))}
  for(const l of LOTS)fill("AlongRows",[percent(l.v)+" of light speed",num(stripe(l)*PM,1)+" pm",num(TAU*D.set.compton/l.v/gamma(l.v),1)+" pm"])
 }
 function show(part){(looks[part]??looks.push)()}
 return {draw,tick,start(){if(!s&&!wave())first();if(over())begin()},setup,show,scene,saved,more:E.start_energy/E.start_rate/E.spin-1}
})();
