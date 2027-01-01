// --- An aether that rings ---
const chimeData=/*CHIME*/;
const reachData=/*REACH*/;
const chimes=(()=>{
 const D=chimeData,RD=reachData,RS=RD.set,S=D.set,R=S.read,{Sea,leak,several}=ChimeWorld,{min,max,abs,round,floor,hypot,sin,cos,sqrt,cbrt,log10,PI}=Math,TAU=2*PI,clamp=(v,a,b)=>max(a,min(b,v)),FAINT="#cfe0ea",WARM="255,170,84",COLD="104,176,255",GOLD="255,215,106",HEAVIEST=R.kinds.at(-1)[1],LIGHTER=R.kinds.slice(0,-1).map(q=>[q[1],1]);
 const el=k=>$("Chime"+k),put=(k,v)=>{const e=el(k);if(e.textContent!==v)e.textContent=v},value=k=>+el(k).value,pressed=(box,k)=>[...el(box).children].forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.k===k)));
 const night=(g,W,H)=>{const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H)},say=(g,t,x,y,align="center",size=12,color=FAINT)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=align;g.fillStyle=color;g.fillText(t,x,y)},dot=(g,x,y,r,color)=>{g.fillStyle=color;g.beginPath();g.arc(x,y,r,0,TAU);g.fill()};
 const glow=(g,x,y,r,rgb,much=1)=>{const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,`rgba(${rgb},${much})`);q.addColorStop(.4,`rgba(${rgb},${.5*much})`);q.addColorStop(1,`rgba(${rgb},0)`);dot(g,x,y,r,q)};
 const seen=(yaw,tilt)=>{const a=cos(yaw),b=sin(yaw),c=cos(tilt),d=sin(tilt);return ([x,y,z])=>{const u=b*x-a*y;return [a*x+b*y,u*d-z*c,-u*c-z*d]}};

 // --- Letting go -------------------------------------------------------------------------------------------
 /** Where the sticks sit: one per wave, further out the more energy it has, and as many at each energy as there are */
 const spread=(kind,n)=>Array.from({length:n},(_,i)=>{const u=(i*.7548776662+.5)%1,k=kind==="aether"?cbrt(u):u,z=1-2*((i*.5698402910+.5)%1),a=i*2.399963,r=sqrt(1-z*z);return {k,x:[k*r*cos(a),k*r*sin(a),k*z]}});
 /** A sea together with what its weight did so far */
 class Watch{
  constructor(kind,start,waves=600){this.sea=new Sea(kind,S.weight,waves);this.go(start)}
  go(start){this.sea.tip(start);this.first=this.sea.weight()/S.weight;this.past=[this.first];this.peaks=[];this.area=0;return this}
  /** Go on by half a unit of time */
  step(){
   this.sea.step(5);const p=this.past,m=this.sea.weight()/S.weight,n=p.length,a=p[n-2],b=p[n-1];this.area+=.25*(m+b);p.push(m);
   if(n>1&&b>=a&&b>m){const at=.5*(a-m)/(a-2*b+m);this.peaks.push([this.sea.time-.5+.5*at,this.area-.25*(m+b)+.5*at*b])}if(p.length>900)p.shift()
  }
  get now(){return this.past.at(-1)}
  /** How fast it rings, next to the weight that it gives, over the last few swings */
  get rate(){const q=this.peaks.slice(-6);if(q.length<2)return null;const [[t,s],[u,v]]=[q[0],q.at(-1)];return TAU*(q.length-1)/(v-s)/S.weight}
  /** Half of the way from the lowest to the highest weight in the last swing */
  swing(back=0){const n=this.past.length-46*back,q=this.past.slice(max(0,n-46),max(1,n));return (max(...q)-min(...q))/2}
 }
 let kind="aether",yaw=.5,tilt=.26,owed=0,since=0,mark=0;const start=()=>value("Start"),SPOTS={aether:spread("aether",430),metal:spread("metal",430)};let watch=new Watch(kind,.6);
 function ball(g,W,H,{of=watch,spots=SPOTS[kind],turn=yaw,lean=tilt,plain=false}={}){
  night(g,W,H);const X=W/2,Y=H*.5,r=min(W/2.45,H/2.28),view=seen(turn,lean),at=v=>{const [x,y,d]=view(v),k=1/(1-d/7);return [X+x*r*k,Y+y*r*k,d]},q=of.sea,L=.115;
  const items=spots.map(({k,x})=>{const i=min(q.n-1,floor(k*q.n)),s=[-q.x[i],-q.y[i],-q.z[i]],c=at(x),b=at(x.map((v,j)=>v+L*s[j])),e=at(x.map((v,j)=>v-L*s[j]));return [c[2],b,e,clamp(abs(q.x[i]),0,1)**.6]}).sort((a,b)=>a[0]-b[0]);
  g.lineCap="round";for(const [far,b,e,tip] of items){const rgb=[104+151*tip,176-6*tip,255-171*tip].map(round).join(),light=clamp(.62+.42*far,.16,1);g.strokeStyle=`rgba(${rgb},${light})`;g.lineWidth=plain?2:2.6;g.beginPath();g.moveTo(e[0],e[1]);g.lineTo(b[0],b[1]);g.stroke();dot(g,b[0],b[1],plain?2.2:3,`rgba(${rgb},${light})`)}g.lineCap="butt";if(plain)return;
  g.fillStyle="rgba(5,14,24,.6)";g.fillRect(6,6,164,38);dot(g,18,17,4.5,`rgb(${COLD})`);say(g,"upright: turns one way",28,21,"left",11);dot(g,18,34,4.5,`rgb(${WARM})`);say(g,"tipped: gives weight",28,38,"left",11)
 }
 function trace(){
  const long=240,p=watch.past.slice(-long),[g,W,H]=fit(el("Trace")),t1=max(long/2,watch.sea.time),t0=t1-long/2,one=PI/S.weight,ticks=[];for(let i=Math.ceil(t0/one);i*one<=t1;i++)ticks.push(i);
  const a=axes(g,W,H,{x0:t0,x1:t1,y0:-.1,y1:1.75,yt:[0,.5,1,1.5],yf:v=>num(100*v,0)+"%",xt:ticks.map(i=>i*one),xf:v=>num(v/one,0),xl:"Time, in swings at twice the weight"});
  line(g,[[a.L,a.y(1)],[a.right,a.y(1)]],css("--sea"),1.6,[5,4]);const t=watch.sea.time;line(g,p.map((v,i)=>[a.x(t-(p.length-1-i)/2),a.y(v)]),css("--amber"),2.6);dot(g,a.x(t),a.y(watch.now),5,css("--amber"));g.font="600 11px system-ui,sans-serif";g.textAlign="left";g.fillStyle=css("--sub");g.fillText(W<430?"Weight":"the weight that they give",a.L+6,a.T+9);g.textAlign="right";g.fillStyle=css("--sea");g.fillText(W<430?"Dashed = rest":"dashed: how far they like to lean",a.right-4,a.T+9)
 }
 function ballWords(){
  const s=start(),rest=abs(s-1)<.005,rate=watch.rate,early=max(abs(watch.first-1),.001),left=watch.swing();pressed("Kind",kind);put("StartOut",num(100*s,0)+"%");put("Now",num(100*watch.now,0)+"%");put("Rate",rest?"no rate":rate?num(rate,2)+" ×":"…");
  put("BallSay",rest?"Now they lean just as far as they like to, so nothing swings. Pick another start, and they begin to ring.":
   kind==="aether"?`We let go of them at ${num(100*s,0)}%. They swing past the middle, come back, and go on like that. ${watch.sea.time<160?"Watch if it dies away.":"The swing hardly gets any smaller."}${s<.35||s>1.4?" We let go so far off that they don’t swing round 100% any more, but round some smaller weight. They still ring at about twice the weight that they give.":""}`:
   `In a cold metal there are many more long waves, and they all ring at nearly the same rate. They drift out of step, so the swing dies away. ${watch.sea.time<160?"":`By now ${num(100*min(1,left/early),0)}% of it is left.`}`)
 }
 function ballAll(){const [g,W,H]=fit(el("Ball"));ball(g,W,H);trace();ballWords()}
 function again(){owed=0;watch=new Watch(kind,start());if(calm())settle();else go()}
 const settle=()=>{for(let i=0;i<360;i++)watch.step()};

 // --- At which energy --------------------------------------------------------------------------------------
 const kinds=m=>[...LIGHTER,[m,1]],GeV=v=>num(v,1)+" GeV",reach=460;let ringAt=0;
 const need=(()=>{let a=30,b=200;for(let i=0;i<40;i++){const c=(a+b)/2;if(several(kinds(c),S.planck)<R.ring[0])a=c;else b=c}return a})();
 /** How far everything swings if one pushes at the energy r, next to a very slow push */
 function answer(m,r){let a=0,b=0,slow=0;for(const [w,n] of kinds(m)){const q=n*w*w*(4*w*w-r*r),[p,l]=leak(r,w,S.planck);a+=q*p;b+=q*l;slow+=4*n*w**4*leak(1e-3*w,w,S.planck)[0]}return slow/hypot(a,b)}
 function lineDraw(){
  const [g,W,H]=fit(el("Line")),m=value("Top"),L=43,Rr=16,floorY=H-40,top=64,x=v=>L+v/reach*(W-L-Rr),y=v=>floorY-clamp(log10(v)+.9,0,3.6)/3.6*(floorY-top);night(g,W,H);ringAt=several(kinds(m),S.planck);
  for(const v of [1,10,100]){
   line(g,[[L,y(v)],[W-Rr,y(v)]],"rgba(207,224,234,.23)",1,[3,4]);
   say(g,v+"×",L-6,y(v)+4,"right",11)
  }
  const a=x(R.ring[0]);glow(g,a,(floorY+top)/2,46,GOLD,.18);g.fillStyle=`rgba(${GOLD},.85)`;g.fillRect(a-1.5,top-6,3,floorY-top+6);
  // The curve, with the peak itself put in, since it is very narrow
  const pts=[];for(let i=1;i<=reach;i++)pts.push(i);pts.push(...[-.6,-.3,-.1,-.03,0,.03,.1,.3,.6].map(d=>ringAt+d));pts.sort((p,q)=>p-q);const curve=pts.map(r=>[x(r),y(answer(m,r+1e-4))]);
  g.beginPath();g.moveTo(x(1),floorY);curve.forEach(q=>g.lineTo(...q));g.lineTo(x(reach),floorY);g.closePath();const fill=g.createLinearGradient(0,top,0,floorY);fill.addColorStop(0,`rgba(${COLD},.55)`);fill.addColorStop(1,`rgba(${COLD},.04)`);g.fillStyle=fill;g.fill();line(g,curve,`rgb(${COLD})`,2.4);const p=x(ringAt);const peak=y(answer(m,ringAt+1e-4));
  glow(g,p,peak,22,COLD,.8);dot(g,p,peak,3.5,"#fff");
  // Separate rows keep both labels visible when the markers coincide.
  const label=(v,Y,color,t)=>{
   g.font="600 12px system-ui,sans-serif";
   const half=g.measureText(t).width/2;
   say(g,t,clamp(v,half+8,W-half-8),Y,"center",12,color)
  };
  label(a,17,`rgb(${GOLD})`,"Measured "+GeV(R.ring[0]));
  label(p,39,"#bfe0ff","Model "+GeV(ringAt));
  line(g,[[p,45],[p,peak-5]],"#bfe0ff",1.3,[2,3]);
  line(g,[[L,floorY],[W-Rr,floorY]],"rgba(207,224,234,.5)",1);
  for(let v=0;v<=400;v+=100)say(g,String(v),x(v),floorY+16,"center",11);
  say(g,"Energy of the push (GeV)",(L+W-Rr)/2,H-7,"center",11);
  const h=x(m);
  line(g,[[h,floorY],[h,floorY-16]],`rgb(${WARM})`,2.5);
  label(h,floorY-21,`rgb(${WARM})`,"Input "+GeV(m))
 }
 function lineWords(){
  const m=value("Top"),off=ringAt/R.ring[0],real=abs(m-HEAVIEST)<.06,hit=abs(off-1)<.004;put("TopOut",GeV(m));put("Ring",GeV(ringAt));put("RingNote",`${num(ringAt/m,2)} times the heaviest thing`);put("Read",GeV(R.ring[0]));
  put("LineSay",hit?`This is what it would take. If the heaviest thing weighed ${GeV(m)}, the aether would ring just where the particle was found. But things of up to 172.5 GeV have been counted, and nothing with this weight.`:
   real?`With the heaviest thing that was ever counted, the aether rings at ${GeV(ringAt)}. That is ${num(off,2)} times too high. So in this simplest sum, the ring isn’t the particle of 125 GeV.`:
   off>1?`Here the ring lies ${num(off,2)} times too high.`:`Here the ring lies too low, at ${num(100*off,0)}% of what was read.`)
 }
 function lineAll(){lineDraw();lineWords()}

 // --- Two rings that belong together -----------------------------------------------------------------------
 function circlePlot(){
  const [g,W,H]=fit(el("Circle")),a=axes(g,W,H,{x0:0,x1:1.12,y0:0,y1:1.12,yt:[0,.25,.5,.75,1],yf:v=>num(v,2),xt:[0,.25,.5,.75,1],xf:v=>num(v,2),xl:"The lower ring, next to twice the weight"}),pt=(p,q)=>[a.x(p),a.y(q)],text=(t,x,y,align="left",color="--ink")=>{g.font="600 11px system-ui,sans-serif";g.textAlign=align;g.fillStyle=css(color);g.fillText(t,x,y)};
  line(g,Array.from({length:61},(_,i)=>pt(sin(i/120*PI),cos(i/120*PI))),css("--sea"),2.6);text("the higher one",a.L+6,a.T+9,"left","--sub");
  const [[low,readLow],[high,readHigh]]=R.helium,q=pt(readLow/2,readHigh/2),w=pt(low/2,high/2);dot(g,...w,4,css("--sea"));line(g,[w,q],css("--sub"),1.2,[3,3]);dot(g,...q,6,css("--amber"));text("helium-3, read",q[0]-9,q[1]+15,"right");
  const b=R.ring[0]/D.real[0][0],p=pt(b,sqrt(1-b*b));g.strokeStyle=css("--lilac");g.lineWidth=2.4;g.beginPath();g.arc(...p,6.5,0,TAU);g.stroke();text(`125 with ${num(D.partner,0)} GeV: not found`,p[0]+11,p[1]-7,"left","--lilac");
  const o=pt(1,0);dot(g,...o,5,css("--sea"));text("one ring only, as above",o[0]-8,o[1]-9,"right")
 }

 // --- What it holds on to ----------------------------------------------------------------------------------
 const THINGS=[["electron",.000510999],...R.hold.map(q=>[q[0],q[1]])],bells=new Watch("aether",.85,160);
 const heft=v=>v<.01?num(1e3*v,2)+" MeV":v<1?num(1e3*v,0)+" MeV":num(v,v<10?2:1)+" GeV";
 function things(g=null,W=0,H=0){
  if(!g)[g,W,H]=fit(el("Things"));night(g,W,H);const now=bells.now-1,n=THINGS.length,step=W/n,tight=W<480,big=min(step*.36,H*.27);
  THINGS.forEach(([name,m],i)=>{const x=(i+.5)*step,y=H*.44,r=big*(.26+.74*(log10(m)+3.3)/5.3),R=r*(1+.9*now),rgb=i<3?COLD:"190,150,255";glow(g,x,y,R*1.9,rgb,.3+1.6*max(0,now+.12));const q=g.createRadialGradient(x-R*.35,y-R*.4,R*.1,x,y,R);q.addColorStop(0,"#e6f2ff");q.addColorStop(.5,`rgb(${rgb})`);q.addColorStop(1,"#1b3f78");dot(g,x,y,R,q);say(g,name,x,H-46,"center",tight?11:13);say(g,heft(m*(1+now)),x,H-29,"center",tight?10:12,"#fff");say(g,`± ${heft(m*.15)}`,x,H-13,"center",tight?10:11,`rgb(${WARM})`)})
 }
 function holdPlot(){
  const [g,W,H]=fit(el("Hold")),a=axes(g,W,H,{log:true,x0:-1.35,x1:2.5,y0:.04,y1:300,yt:[.1,1,10,100],yf:v=>v+" GeV",xt:[-1,0,1,2],xf:v=>["0.1 GeV","1","10","100"][v+1],xl:"What the thing weighs"}),tau=R.hold[1],x=m=>a.x(log10(m));
  line(g,[[a.L,a.y(tau[1])],[a.right,a.y(tau[1])]],css("--sub"),1.6,[5,4]);line(g,[[x(.0447),a.y(.0447)],[x(300),a.y(300)]],css("--sea"),2.4);g.font="600 11px system-ui,sans-serif";g.fillStyle=css("--sub");g.textAlign="left";g.fillText("how hard it holds on",a.L+6,a.T+9);
  // For W and Z the hold goes with the square of the weight, so its root is drawn
  for(const [name,m,...teams] of R.hold){const heavy=m>50,root=v=>heavy?sqrt(v):v;teams.forEach(([v,down,up],i)=>{const X=x(m)+(i?1:-1)*(heavy?name==="W"?5:3:5)+(name==="W"?-5:name==="Z"?7:0),c=css(i?"--blue":"--amber");line(g,[[X,a.y(m*root(v-down))],[X,a.y(m*root(v+up))]],c,2.4);dot(g,X,a.y(m*root(v)),4.5,c)});g.fillStyle=css("--ink");g.textAlign=name==="W"?"right":"left";g.fillText(name,x(m)+(name==="W"?-17:name==="Z"?18:14),a.y(m)+(name==="W"?0:name==="Z"?13:14))}
 }

 // --- Three ways to swing ----------------------------------------------------------------------------------
 let clock=0;
 function ways(){
  const [g,W,H]=fit(el("Ways"));night(g,W,H);const n=floor((W-40)/13),names=["up and down: light, W and Z","from side to side: light, W and Z","along the flight: only W and Z"];
  names.forEach((name,j)=>{const y=H*(.2+.3*j)+6;say(g,name,16,y-H*.115,"left",12,j===2?`rgb(${GOLD})`:FAINT);for(let i=0;i<n;i++){const s=sin(.42*i-3*clock),x=22+13*i+(j===2?8*s:0),d=j===1?s:0;dot(g,x,y+(j===0?H*.055*s:0)+3*d,3.4+1.7*d,j===2?`rgba(${GOLD},.95)`:`rgba(${COLD},${.7+.3*d})`)}});
  g.strokeStyle=g.fillStyle="rgba(207,224,234,.7)";g.lineWidth=2;g.beginPath();g.moveTo(W-66,16);g.lineTo(W-26,16);g.stroke();g.beginPath();g.moveTo(W-16,16);g.lineTo(W-28,11);g.lineTo(W-28,21);g.fill();if(W>430)say(g,"flight",W-72,20,"right",11)
 }

 // --- Longer-range pull ------------------------------------------------------------------------------------
 const sci=v=>{if(v>=.01)return num(100*v,v<.1?2:1)+"%";const e=floor(log10(v)),m=v/10**e;return `${num(m,2)} × 10${String(e).replace("-","−").replace(/\d/g,d=>"⁰¹²³⁴⁵⁶⁷⁸⁹"[d])}`};
 const cutLabel=v=>v>=1e18?"Planck":v>=1e15?"10¹⁵ GeV":v>=1e12?"10¹² GeV":v>=1e9?"10⁹ GeV":v>=1e6?"10⁶ GeV":"1 TeV";
 const elecIdx=RS.fractions.reduce((best,f,i)=>abs(f-RD.atLimit)<abs(RS.fractions[best]-RD.atLimit)?i:best,0);
 let reachMode="electric",pullIdx=elecIdx,cutIdx=RS.cuts.length-1;
 function reachDraw(){
  const [g,W,H]=fit(el("Reach")),a=axes(g,W,H,{x0:0,x1:1,y0:100,y1:360,yt:[125,200,250,300,350],yf:v=>v+" GeV",xt:[0,.25,.5,.75,1],xf:v=>num(v,2),xl:"Long-range pull, fraction of critical edge"});
  const meas=RS.atlas[0],hash=sqrt(2)*RS.heavy;
  line(g,[[a.L,a.y(meas)],[a.right,a.y(meas)]],css("--lilac"),2,[6,4]);
  line(g,[[a.L,a.y(hash)],[a.right,a.y(hash)]],css("--sub"),1.4,[4,4]);
  const curve=RS.fractions.map((f,i)=>[a.x(f),a.y(RD.fixed[i].scalar[cutIdx])]);
  line(g,curve,css("--sea"),2.6);
  const eX=a.x(RD.atLimit),eY=a.y(RD.electric.scalar[cutIdx]);
  dot(g,eX,eY,5.5,css("--amber"));
  const curX=reachMode==="electric"?eX:a.x(RS.fractions[pullIdx]),curY=reachMode==="electric"?eY:a.y(RD.fixed[pullIdx].scalar[cutIdx]);
  g.strokeStyle=css("--ink");g.lineWidth=2.2;g.beginPath();g.arc(curX,curY,8,0,TAU);g.stroke();
  g.font="600 11px system-ui,sans-serif";g.textAlign="right";g.fillStyle=css("--lilac");g.fillText("125.1 GeV measured",a.right-4,a.y(meas)-6);
  g.fillStyle=css("--sub");g.fillText("√2 × M (244 GeV)",a.right-4,a.y(hash)-6)
 }
 function reachWords(){
  const series=reachMode==="electric"?RD.electric:RD.fixed[pullIdx],scalar=series.scalar[cutIdx],excess=series.excess[cutIdx],cut=cutLabel(RS.cuts[cutIdx]),meas=RS.atlas[0];
  pressed("ReachPicks",reachMode==="electric"?"electric":pullIdx===0?"local":pullIdx===RS.fractions.length-1?"critical":"");
  put("PullOut",reachMode==="electric"?`elec (${num(RD.atLimit,3)})`:num(RS.fractions[pullIdx],3));
  put("CutOut",cut);
  put("ReachRing",GeV(scalar));
  put("ReachRatio",`${num(scalar/meas,2)} × measured ${GeV(meas)}`);
  put("ReachTune",sci(excess));
  put("ReachTuneNote",`for 0.511 MeV at ${cut}`);
  put("ReachSay",reachMode==="electric"?`With the lab’s running electric strength (c rises from ${num(RD.atMass,4)} at 172.5 GeV to ${num(RD.atLimit,4)} at Planck), the ring drops only from ${GeV(RD.fixed[0].scalar[cutIdx])} to ${GeV(scalar)} at ${cut} (frozen at the top mass: ${GeV(RD.frozen)} at Planck). Tuning an electron’s mass still needs ${sci(excess)} above the critical contact pull — almost no relief from the local ${sci(RD.fixed[0].excess[cutIdx])}.`:
   pullIdx===0?`With no long-range pull (c = 0), the ring stays at ${GeV(scalar)} at every cutoff, ${num(scalar/meas,2)} times too high, and an electron at ${cut} requires ${sci(excess)} tuning above the critical pull.`:
   pullIdx===RS.fractions.length-1?`Even right at the critical long-range edge (c = 1, over 70 times stronger than electricity), the curvature estimate stops at ${GeV(scalar)} at ${cut} — still ${num(scalar/meas,2)} times above 125.1 GeV. Only here does the electron’s fine-tuning relax to ${sci(excess)}.`:
   `At constant c = ${num(RS.fractions[pullIdx],3)} and cutoff ${cut}, the ring sits at ${GeV(scalar)} (${num(scalar/meas,2)} × measured) and an electron still requires ${sci(excess)} tuning above the critical pull.`)
 }
 function reachAll(){el("Pull").value=String(reachMode==="electric"?elecIdx:pullIdx);el("Cut").value=String(cutIdx);reachDraw();reachWords()}

 // --- The numbers ------------------------------------------------------------------------------------------
 function numbers(){
  const off=(v,d,u)=>d===u?`${num(v,2)} ± ${num(u,2)}`:`${num(v,2)} +${num(u,2)} −${num(d,2)}`;put("Partner",num(D.partner,0));put("Full",num(D.fuller[0][0],0));put("FullRing",num(D.fuller[0][1],0));put("Share","15%");put("Along",num(100*R.along[0],1)+"%");put("AlongOff",`give or take ${num(100*R.along[1],1)}%`);put("AlongWant",num(100*R.along[2],1)+"%");
  put("ReachLocal",GeV(RD.fixed[0].scalar.at(-1)));put("ReachElec",GeV(RD.electric.scalar.at(-1)));put("ReachElecTune",sci(RD.electric.excess.at(-1)));put("ReachCrit",GeV(RD.fixed.at(-1).scalar.at(-1)));
  el("Holds").innerHTML=R.hold.map(([name,,a,c])=>`<tr><th>${name}</th><td>${off(...a)}</td><td>${off(...c)}</td></tr>`).join("");
  // Plot the published ratios directly, before the W and Z square roots used in holdPlot.
  const scale=[.6,.8,1,1.2,1.4],pos=v=>100*(v-scale[0])/(scale.at(-1)-scale[0]);
  const axis=scale.map(v=>`<span>${num(v,1)}</span>`).join("");
  const rows=R.hold.flatMap(([name,,...teams])=>teams.map(([v,d,u],i)=>{
   const style=`--low:${pos(v-d)}%;--right:${100-pos(v+u)}%;--value:${pos(v)}%;--team:var(${i?"--blue":"--amber"});--round:${i?"0":"50%"}`;
   return `<div class="reading"><span>${name} · ${i?"CMS":"ATLAS"}</span><div class="axis" style="${style}"></div></div>`;
  }));
  el("Ranges").innerHTML=`<div class="scale">${axis}</div>`+rows.join("");
  el("Numbers").innerHTML=`ħ and light speed are 1, and so is the finest energy of the 600 waves. At rest the pairs give ${num(100*S.weight,0)}% of it. We picked that so that the swing is easy to see. Each wave is an arrow that turns round the sum of its own energy and the pull of all the others, as Philip Anderson drew it in 1958. After ${num(75,0)} swings we let go again, because 600 waves are few enough to fall back into step in the end, and that isn’t real. The peak was also worked out by hand: it lies at twice the weight for any mix of waves. For several kinds the finest energy is Planck’s, 1.22 × 10¹⁹ GeV, and at 10 TeV the ring comes out within 0.01 GeV of that. Many kinds of middling weight would bring the ring down, but never below twice the lightest of them. For W and Z the hold goes with the square of the weight, so the chart shows its root. The hold of W and Z on the wave without weight, and what is said about them in the textbooks, is not our work. The weights of W and Z are from the Particle Data Group. Our second go at the sum of 1993, with the readings of today, gives ${num(D.fuller[1][0],0)} and ${num(D.fuller[1][1],0)} GeV. What Fleming says is from <em>Goodbye Quarks</em>, chapter 37.`
 }

 // --- Hands on ---------------------------------------------------------------------------------------------
 const visible=e=>{const r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.width>0},go=()=>{if(!calm()&&!playing)toggle()},LAST=75*PI/S.weight;
 function setup(){
  numbers();for(const b of el("Kind").children)b.onclick=()=>{kind=b.dataset.k;again();ballAll()};el("Go").onclick=()=>{again();ballAll()};
  const soon=f=>{let due=0;return ()=>{cancelAnimationFrame(due);due=requestAnimationFrame(f)}};el("Start").oninput=soon(()=>{again();ballAll()});el("Top").oninput=soon(lineAll);const set=v=>()=>{el("Top").value=v.toFixed(1);lineAll()};el("Real").onclick=set(HEAVIEST);el("Need").onclick=set(need);
  el("Pull").max=String(RS.fractions.length-1);el("Cut").max=String(RS.cuts.length-1);
  for(const b of el("ReachPicks").children)b.onclick=()=>{const k=b.dataset.k;if(k==="electric"){reachMode="electric"}else{reachMode="fixed";pullIdx=k==="local"?0:RS.fractions.length-1}reachAll()};
  el("Pull").oninput=soon(()=>{reachMode="fixed";pullIdx=+el("Pull").value;reachAll()});
  el("Cut").oninput=soon(()=>{cutIdx=+el("Cut").value;reachAll()});
  const s=el("Ball"),turn=(a,b)=>{yaw=a;tilt=clamp(b,-1.2,1.2);const [g,W,H]=fit(s);ball(g,W,H)};let from=null;s.onpointerdown=e=>{s.setPointerCapture(e.pointerId);from=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};s.onpointermove=e=>{if(from?.[0]===e.pointerId)turn(from[3]-(e.clientX-from[1])*.008,from[4]+(e.clientY-from[2])*.006)};s.onpointerup=s.onpointercancel=s.onlostpointercapture=()=>{from=null};
  s.onkeydown=e=>{const d={ArrowLeft:[1,0],ArrowRight:[-1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(d){e.preventDefault();turn(yaw+.1*d[0],tilt+.08*d[1])}};
  const wake=new IntersectionObserver(q=>{if(playing||halted||calm()||!active&&root.hidden||!q.some(e=>e.isIntersecting))return;toggle()});for(const k of ["Ball","Things","Ways"])wake.observe(el(k))
 }
 function tick(dt){
  since+=dt;let on=false;if(visible(el("Ball"))){on=true;owed=min(owed+dt*18,6);while(owed>=1){owed--;watch.step()}if(watch.sea.time>LAST)watch.go(start());const [g,W,H]=fit(el("Ball"));ball(g,W,H);trace();if(since-mark>.25){mark=since;ballWords()}}
  if(visible(el("Things"))){on=true;bells.owed=min((bells.owed??0)+dt*18,6);while(bells.owed>=1){bells.owed--;bells.step()}if(bells.sea.time>400)bells.go(.85);things()}
  if(visible(el("Ways"))){on=true;clock+=dt;ways()}return on
 }
 function show(part){
  if(part==="aether"||part==="metal"){kind=part;el("Start").value="0.6";again();ballAll();el("Ball").scrollIntoView({block:"center"})}
  if(part==="reach"){reachMode="electric";cutIdx=RS.cuts.length-1;reachAll();el("Reach").scrollIntoView({block:"center"})}
  if(part==="energy"||part==="hold"||part==="partner"||part==="ways")el({energy:"Line",hold:"Hold",partner:"Circle",ways:"Ways"}[part]).scrollIntoView({block:"center"})
 }
 let model=null,then=null;
 function card(g,W,H,s){model??=new Watch("aether",.5,200);const n=then===null?0:min(8,max(0,round((s-then)*18)));if(then===null||n)then=s;for(let i=0;i<n;i++)model.step();if(model.sea.time>300)model.go(.5);ball(g,W,H,{of:model,spots:SPOTS.aether.slice(0,260),turn:.5+.1*s,lean:.26,plain:true})}
 return {data:D,card,draw(){if(calm()&&watch.sea.time===0)settle();ballAll();lineAll();circlePlot();things();holdPlot();ways();reachAll()},tick,setup,show}
})();
