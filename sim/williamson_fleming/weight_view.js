// --- Why an electron has weight ---
const weightData=/*WEIGHT*/;
const heavies=(()=>{
 const D=weightData,S=D.set,{weight,nearby,ahead,pion,reach,Flight,Sea}=WeightWorld,{min,max,abs,round,floor,hypot,sin,cos,exp,log,log10,sqrt,PI}=Math,TAU=2*PI,clamp=(v,a,b)=>max(a,min(b,v)),FAINT="#cfe0ea",WARM="255,170,84",COLD="104,176,255",GB=v=>round(v).toLocaleString("en-GB").replace("-","−");
 const el=k=>$("Heavy"+k),put=(k,v)=>{const e=el(k);if(e.textContent!==v)e.textContent=v},value=k=>+el(k).value,pressed=(box,k)=>[...el(box).children].forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.k===k)));
 const night=(g,W,H)=>{const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H)},say=(g,t,x,y,align="center",size=12,color=FAINT)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=align;g.fillStyle=color;g.fillText(t,x,y)},dot=(g,x,y,r,color)=>{g.fillStyle=color;g.beginPath();g.arc(x,y,r,0,TAU);g.fill()};
 const glow=(g,x,y,r,rgb,much=1)=>{const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,`rgba(${rgb},${much})`);q.addColorStop(.4,`rgba(${rgb},${.55*much})`);q.addColorStop(1,`rgba(${rgb},0)`);dot(g,x,y,r,q)};
 const power=(v,d=1)=>{const k=floor(log10(v)+1e-9);return `${num(v/10**k,d)} × 10${String(k).replace(/-/,"⁻").replace(/\d/g,q=>"⁰¹²³⁴⁵⁶⁷⁸⁹"[q])}`};
 /** Turned by yaw, tipped by tilt: to the right, down, and towards you */
 const seen=(yaw,tilt)=>{const a=cos(yaw),b=sin(yaw),c=cos(tilt),d=sin(tilt);return ([x,y,z])=>{const u=b*x-a*y;return [a*x+b*y,u*d-z*c,-u*c-z*d]}};

 // --- A wave that turns over -------------------------------------------------------------------------------
 const CELLS=640,PAST=300,wave=new Flight(CELLS,.1),past=document.createElement("canvas");past.width=CELLS;past.height=PAST;const paper=past.getContext("2d"),strip=paper.createImageData(CELLS,1);
 let what="electron",row=0,owed=0,parts=null,smooth=null;
 const speed=()=>what==="none"?1:value("Speed");
 function begin(clear=true){
  wave.begin(what==="flash"?{flash:true}:what==="none"?{heavy:0,at:.2}:{speed:speed(),wide:4,at:.5-.3*min(1,speed()*1.4)});smooth=null;if(clear){paper.fillStyle="#040b15";paper.fillRect(0,0,CELLS,PAST);row=0}write()
 }
 /** The newest row of the picture of the past */
 function write(){
  parts=wave.look();const p=strip.data,{right,left}=parts;let top=0;for(let i=0;i<CELLS;i++)top=max(top,right[i]+left[i]);const k=1/max(top,.05);
  for(let i=0;i<CELLS;i++){const a=(right[i]*k)**.6,b=(left[i]*k)**.6;p[4*i]=min(255,4+250*a+40*b);p[4*i+1]=min(255,11+140*a+130*b);p[4*i+2]=min(255,21+20*a+235*b);p[4*i+3]=255}
  row=(row+PAST-1)%PAST;paper.putImageData(strip,0,row)
 }
 function run(dt){owed=min(owed+dt*75,12);while(owed>=1){owed--;wave.step();write()}if(wave.time>(what==="none"?48:what==="flash"?26:44))begin(false)}
 function zig(g=null,W=0,H=0,plain=false){
  if(!g)[g,W,H]=fit(el("Zig"));night(g,W,H);const floorY=round(H*(plain?.44:.42)),deep=H-floorY,px=W/CELLS,rows=min(PAST,floor(deep/px)),{right,left}=parts;let top=0;for(let i=0;i<CELLS;i++)top=max(top,right[i],left[i]);smooth=smooth===null?top:max(top,smooth*.985);
  // The past slides down, with as much time in each line as light needs for its width
  g.imageSmoothingEnabled=true;const first=min(rows,PAST-row);g.drawImage(past,0,row,CELLS,first,0,floorY,W,first*px);if(rows>first)g.drawImage(past,0,0,CELLS,rows-first,0,floorY+first*px,W,(rows-first)*px);
  const fade=g.createLinearGradient(0,floorY,0,H);fade.addColorStop(0,"rgba(4,11,21,0)");fade.addColorStop(1,"rgba(4,11,21,.75)");g.fillStyle=fade;g.fillRect(0,floorY,W,deep);
  const high=(floorY-34)/smooth;
  for(const [much,rgb] of [[left,COLD],[right,WARM]]){g.beginPath();g.moveTo(0,floorY);for(let i=0;i<CELLS;i+=2)g.lineTo(i*px,floorY-much[i]*high);g.lineTo(W,floorY);g.closePath();g.globalCompositeOperation="lighter";g.fillStyle=`rgba(${rgb},.5)`;g.fill();g.globalCompositeOperation="source-over";g.strokeStyle=`rgba(${rgb},.95)`;g.lineWidth=2;g.stroke()}
  g.strokeStyle="rgba(207,224,234,.5)";g.lineWidth=1;g.beginPath();g.moveTo(0,floorY);g.lineTo(W,floorY);g.stroke();if(plain)return;
  const arrow=(x,w,rgb,t)=>{g.strokeStyle=g.fillStyle=`rgb(${rgb})`;g.lineWidth=2.4;g.beginPath();g.moveTo(x,15);g.lineTo(x+w*34,15);g.stroke();g.beginPath();g.moveTo(x+w*42,15);g.lineTo(x+w*32,10);g.lineTo(x+w*32,20);g.fill();say(g,t,x-w*6,19,w>0?"right":"left",12,`rgb(${rgb})`)};arrow(W-52,1,WARM,"runs to the right");arrow(52,-1,COLD,"runs to the left");
  g.setLineDash([4,5]);g.strokeStyle="rgba(255,255,255,.4)";const k=min(deep-14,W*.2);g.beginPath();g.moveTo(W-10,floorY+4);g.lineTo(W-10-k,floorY+4+k);g.stroke();g.setLineDash([]);say(g,"light",W-20-k*.55,floorY+16+k*.7,"left",11);say(g,"now",8,floorY-7,"left",11);say(g,"before",8,H-9,"left",11)
 }
 function zigWords(){
  const v=value("Speed"),a=what==="electron"?ahead(v):wave.ahead;pressed("What",what);put("SpeedOut",v?num(100*v,0)+"%":"at rest");el("Speed").disabled=what!=="electron";put("Right",num(100*a,0)+"%");put("Left",num(100-round(100*a),0)+"%");
  put("ZigSay",what==="none"?"Without weight nothing turns the wave over. All of it runs one way, always at the speed of light. It can’t go slower, and it can never rest.":
   what==="flash"?"At first, all of this flash runs to the right. Its weight then turns some of it over to the left, and that part soon turns back again. So the numbers swing to and fro. The front runs off at the speed of light, but most of the flash lags behind.":
   v<.005?"This electron is at rest. Yet nothing in it rests. Half of its wave runs to the right and half to the left, both at the speed of light, and each keeps turning into the other. On average it stays where it is.":
   `${num(100*a,0)} parts run to the right and ${num(100-round(100*a),0)} to the left, both at the speed of light. Together that makes ${num(100*v,0)}% of light speed. The faster an electron flies, the less often its wave turns over.`)
 }
 function spinPlot(){
  const [g,W,H]=fit(el("Spin")),a=axes(g,W,H,{x0:0,x1:1.03,y0:0,y1:1.1,yt:[0,.25,.5,.75,1],yf:v=>num(100*v,0)+"%",xt:[0,.25,.5,.75,1],xf:v=>v?num(100*v,0)+"%":"at rest",xl:"Speed, next to light"});
  line(g,[[a.x(0),a.y(0)],[a.x(1),a.y(1)]],css("--sea"),2.6);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="left";g.fillText("spins against its flight more often by",a.L+8,a.T+10);
  for(const [name,kev,p,off] of S.read.spin){const e=1+kev*1e3/S.weights.electron,v=sqrt(1-1/e/e),x=a.x(v);line(g,[[x,a.y((p-off)*v)],[x,a.y((p+off)*v)]],css("--amber"),2.4);dot(g,x,a.y(p*v),5,css("--amber"));g.fillStyle=css("--ink");g.textAlign="left";g.fillText(name,x+10,a.y(p*v)+13)}
  const v=what==="none"?1:value("Speed");if(what!=="flash"){g.strokeStyle=css("--sea");g.lineWidth=2;g.beginPath();g.arc(a.x(v),a.y(v),8,0,TAU);g.stroke()}
 }
 function zigAll(){zig();zigWords();spinPlot()}
 function pick(k){what=k;owed=0;begin();go();zigAll()}

 // --- Pairs that hold each other tipped --------------------------------------------------------------------
 const sea=new Sea(420);let yaw=.5,tilt=.28,inside=false,since=0,mark=0;
 const pull=()=>value("Pull"),push=()=>value("Push");
 function ball(g,W,H,{turn=yaw,lean=tilt,plain=false,of=sea,p=pull()}={}){
  night(g,W,H);const X=W/2,Y=H*(plain?.47:.475),R=min(W/2.5,H/(plain?2.05:2.45)),view=seen(turn,lean),at=v=>{const [x,y,d]=view(v),k=1/(1-d/7);return [X+x*R*k,Y+y*R*k,d]},items=[],[mx,my]=of.over(p),m=hypot(mx,my);
  // Which way they all tip
  if(!plain){const z=-1.12,ring=Array.from({length:49},(_,i)=>at([.62*cos(i/24*PI),.62*sin(i/24*PI),z]));g.strokeStyle="rgba(207,224,234,.28)";g.lineWidth=1.2;g.beginPath();ring.forEach((q,i)=>i?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]));g.stroke();if(m>.004){const l=.62*min(1,m/1.1)**.6/m,a=at([0,0,z]),b=at([mx*l,my*l,z]);g.strokeStyle=`rgb(${WARM})`;g.lineWidth=3.4;g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.stroke();dot(g,b[0],b[1],5,`rgb(${WARM})`)}}
  of.sticks.forEach((q,i)=>{
   const c=at(q.x);if(i===of.gone){items.push([9,()=>{glow(g,c[0],c[1],26,COLD,1);dot(g,c[0],c[1],7,"#fff");if(!plain){g.fillStyle="rgba(5,14,24,.72)";g.fillRect(c[0]-30,c[1]-31,60,17);say(g,"electron",c[0],c[1]-18,"center",12,"#cfe6ff")}}]);return}
   const L=.115,b=at(q.x.map((v,k)=>v+L*q.s[k])),e=at(q.x.map((v,k)=>v-L*q.s[k])),tip=clamp(hypot(q.s[0],q.s[1]),0,1),up=q.s[2]<0?1:0,rgb=[104+151*tip,176-6*tip,255-171*tip].map(round).join(),light=clamp(.62+.42*c[2],.16,1)*(up?.75:1);
   items.push([c[2],()=>{g.strokeStyle=`rgba(${rgb},${light})`;g.lineWidth=plain?2:2.6;g.lineCap="round";g.beginPath();g.moveTo(e[0],e[1]);g.lineTo(b[0],b[1]);g.stroke();dot(g,b[0],b[1],plain?2.2:3,`rgba(${rgb},${light})`);g.lineCap="butt"}])
  });
  items.sort((a,b)=>a[0]-b[0]).forEach(q=>q[1]());if(plain)return;
  g.fillStyle="rgba(5,14,24,.6)";g.fillRect(6,6,164,m>.004?56:38);dot(g,18,17,4.5,`rgb(${COLD})`);say(g,"upright: turns one way",28,21,"left",11);dot(g,18,34,4.5,`rgb(${WARM})`);say(g,"tipped: turns over",28,38,"left",11);if(m>.004){line(g,[[13,51],[23,51]],`rgb(${WARM})`,3);say(g,"which way they all tip",28,55,"left",11)}
 }
 const some=v=>v<5e-4?"none":num(100*v,v<.1?1:0)+"%";
 function ballWords(){
  const p=pull(),now=sea.weight(p),rest=weight(p),k=push(),cost=hypot(k,now);put("PullOut",num(p,2));put("PushOut",k?num(k,2):"at rest");put("Gives",some(now));put("CostWhat",inside?"This electron costs":"An electron would cost");put("Cost",cost<5e-4?"nothing":num(100*cost,cost<.1?1:0)+"%");el("Put").setAttribute("aria-pressed",String(inside));put("Put",inside?"Take the electron out":"Put an electron in");
  const steady=abs(now-rest)<.02+.03*rest;
  put("BallSay",!steady?(p>1?"They are still swinging. Watch how they find a way that suits them all.":"They are standing up again. The pull is too weak to hold them."):
   p<=1?(p===1?"This is just the edge. A tiny bit more, and they all tip over.":"The pull is too weak, so each stick stands upright. Every wave turns only one way and runs at the speed of light. In this aether nothing has any weight.")+(inside?" So an electron at rest costs nothing here.":""):
   inside?`The electron has taken a pair’s place, so that pair can’t lean any more. The ${num(100*cost,0)}% that it gave is missing now. ${k<.005?"The electron is at rest, so that is its weight, and just what all the others give a wave.":`Without weight, this push alone would cost ${num(100*k,0)}%.`}`:
   `Each stick is held over by all the others. The ones in the middle, with long waves, tip the most. So each wave now keeps turning over, and that gives it weight: ${num(100*rest,0)}% of the finest energy in the aether.`)
 }
 function edgePlot(){
  const [g,W,H]=fit(el("Edge")),a=axes(g,W,H,{x0:.5,x1:1.8,y0:0,y1:1.08,yt:[0,.25,.5,.75,1],yf:v=>v?num(100*v,0)+"%":"none",xt:[.5,1,1.5],xf:v=>num(v,1),xl:"How hard they pull, next to the edge"}),pts=[[.5,0],[1,0]];for(let i=1;i<=80;i++)pts.push([1+i/100,weight(1+i/100)]);
  line(g,[[a.x(1),a.T],[a.x(1),a.bottom]],css("--line"),1.4,[4,4]);line(g,pts.map(([x,y])=>[a.x(x),a.y(y)]),css("--sea"),2.8);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="left";g.fillText("weight",a.L+8,a.T+10);dot(g,a.x(pull()),a.y(min(1.08,sea.weight(pull()))),6.5,css("--amber"))
 }
 function ballAll(){const [g,W,H]=fit(el("Ball"));ball(g,W,H);ballWords();edgePlot()}
 const place=()=>sea.take(inside?push():-1);

 // --- How hard they would have to pull ---------------------------------------------------------------------
 const TEN=log(10),WHO=[["electron","an electron"],["muon","a muon"],["proton","a proton"]];
 const volts=v=>{const [k,u]=[[1e18,"million million million eV"],[1e9,"GeV"],[1e6,"MeV"],[1e3,"keV"],[1,"eV"]].find(q=>v>=q[0])??[1,"eV"];return v>=1e15?power(v,0)+" eV":v<.01?power(v,0)+" eV":num(v/k,v/k<10?2:v/k<100?1:0)+" "+u};
 function farAll(){
  const x=10**value("Above"),ln=reach(D,x),w=S.planck*exp(-ln),[g,W,H]=fit(el("Far")),a=axes(g,W,H,{x0:-3,x1:.3,y0:-29,y1:1.2,yt:[-25,-20,-15,-10,-5,0],yf:v=>v?"10"+String(v).replace("-","⁻").replace(/\d/g,q=>"⁰¹²³⁴⁵⁶⁷⁸⁹"[q]):"1",xt:[-3,-2,-1,0],xf:v=>["0.1%","1%","10%","twice"][v+3],xl:"How far the pull is above the edge"});
  for(const [k,name] of WHO){const y=a.y(log10(S.weights[k]/S.planck));line(g,[[a.L,y],[a.right,y]],css("--line"),1.3,[4,4]);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="right";if(k!=="muon")g.fillText(k==="proton"?"a muon, a proton":name,a.right-4,y+(k==="electron"?13:-5))}
  const pts=f=>Array.from({length:133},(_,i)=>{const q=-3+i*.025;return [q,f(10**q)]}).filter(q=>q[1]>-28.9).map(([p,q])=>[a.x(p),a.y(q)]);line(g,pts(q=>log10(nearby(q))),css("--blue"),2.6);line(g,pts(q=>-reach(D,q)/TEN),css("--sea"),2.8);
  for(const [k] of WHO)dot(g,a.x(log10(D.need[k]-1)),a.y(log10(S.weights[k]/S.planck)),4,css("--sea"));const X=a.x(log10(x));line(g,[[X,a.T],[X,a.bottom]],css("--amber"),1.4,[3,3]);dot(g,X,a.y(max(-29,-ln/TEN)),6.5,css("--amber"));
  const share=v=>num(100*v,v<.01?2:v<.1?1:0)+"%",[close]=WHO.map(([k,name])=>[abs(log(w/S.weights[k])),name]).sort((p,q)=>p[0]-q[0]),much=w/S.weights.electron;
  put("AboveOut",share(x));put("Energy",volts(w));put("Like",close[0]<.5?"about as much as "+close[1]:much<1?`${much<1e-3?"next to nothing beside":"less than"} an electron`:much>1e6?"far more than anything known":`${GB(Number(much.toPrecision(2)))} electrons`);put("Each",volts(S.planck*nearby(x)));
  put("FarSay",much<.6?"So close to the edge a wave would weigh less than an electron does. Go a little further from the edge, and it soon weighs as much as a proton.":much<1.65?"Here a wave weighs about as much as a real electron. The pull is just a third of a percent above the edge.":w<.6*S.weights.muon?"A tiny bit further from the edge, and a wave already weighs many times as much as an electron, but not yet as much as a muon.":w<1.65*S.weights.proton?"Only a little further from the edge, and a wave already weighs as much as a muon or a proton, or something in between.":w<1e12?"Here it already weighs more than a proton.":x<.1?"Here it already weighs far more than anything that has been seen.":"Far from the edge, a wave weighs nearly as much as the finest energy there is. Then nothing light could exist.")
 }

 // --- Where it has been read off ---------------------------------------------------------------------------
 function metalPlot(){
  const m=S.read.metals,[g,W,H]=fit(el("Metal")),a=axes(g,W,H,{x0:-.6,x1:m.length-.4,y0:0,y1:3,yt:[0,1,2,3],yf:v=>v?num(v,0)+" meV":"0",xt:m.map((_,i)=>i),xf:i=>m[i][0],xl:""}),w=min(40,(a.x(1)-a.x(0))*.24);
  m.forEach(([,heat,read,off],i)=>{const v=D.metal*.08617333*heat,x=a.x(i);g.fillStyle=css("--sea");g.fillRect(x-w-2,a.y(v),w,a.bottom-a.y(v));g.fillStyle=css("--amber");g.fillRect(x+2,a.y(read),w,a.bottom-a.y(read));line(g,[[x+2+w/2,a.y(read-off)],[x+2+w/2,a.y(read+off)]],css("--ink"),1.8);g.fillStyle=css("--ink");g.font="600 11px system-ui,sans-serif";g.textAlign="center";g.fillText(num(v,2),x-w/2-2,a.y(v)-6);g.fillText(num(read,2),x+w/2+2,a.y(read+off)-5)})
 }
 function higgsPlot(){
  const h=S.read.higgs,tau=h[2],[g,W,H]=fit(el("Higgs")),a=axes(g,W,H,{x0:-.6,x1:2.6,y0:-9,y1:-.6,yt:[-8,-6,-4,-2],yf:v=>["1 : 10⁸","1 : 10⁶","1 : 10⁴","1 : 100"][(v+8)/2],xt:[0,1,2],xf:i=>["electrons","muons","taus"][i],xl:""});
  line(g,[[a.L,a.y(log10(tau[2]))],[a.right,a.y(log10(tau[2]))]],css("--sub"),1.6,[5,4]);line(g,h.map((q,i)=>[a.x(i),a.y(log10(tau[2]*(q[1]/tau[1])**2))]),css("--sea"),1.6,[2,4]);
  h.forEach(([,e,v,down,up],i)=>{const x=a.x(i),want=a.y(log10(tau[2]*(e/tau[1])**2));line(g,[[x-16,want],[x+16,want]],css("--sea"),3.6);if(up){line(g,[[x,a.y(log10(v-down))],[x,a.y(log10(v+up))]],css("--amber"),2.4);dot(g,x,a.y(log10(v)),5.5,css("--amber"))}else{const y=a.y(log10(v));line(g,[[x-12,y],[x+12,y]],css("--amber"),2.4);line(g,[[x,y],[x,y+22]],css("--amber"),2.4);g.fillStyle=css("--amber");g.beginPath();g.moveTo(x,y+30);g.lineTo(x-5,y+20);g.lineTo(x+5,y+20);g.fill();g.fillStyle=css("--ink");g.font="600 11px system-ui,sans-serif";g.textAlign="center";g.fillText("less than this",x,y-8)}})
 }

 // --- The numbers ------------------------------------------------------------------------------------------
 function numbers(){
  const link=(u,t)=>`<a href="${u}" target="_blank" rel="noopener">${t}</a>`,above=k=>num(100*(D.need[k]-1),2)+"%",heavy=v=>v<1?num(1e3*v,0)+" keV":GB(v)+" MeV";
  put("Pion",GB(1/pion(S,S.weights.electron)));put("PionRead",GB(1/S.read.pion[0]));put("Count",GB(sea.count));put("Need",above("electron"));put("NeedMuon",above("muon"));put("Times",GB(D.need.electron*S.edge/S.alpha));put("Grip",num(D.grip,1));put("Strong",num(S.read.hold[0][0]**2/4/PI,0));
  el("Shell").innerHTML=D.shells.map(([name,r,sum,w])=>`<tr><th>${name==="proton"?`A proton with a radius of ${num(r,r===.8775?4:3)} fm${r===.8775?", as he used":", as we know it now"}`:"An electron as wide as its own wave, 2,426 fm"}</th><td>${heavy(sum)}</td><td>${heavy(w)}</td></tr>`).join("");
  el("Fine").innerHTML=`ħ and light speed are 1. The energy of a stick’s own wave goes from 0 in the middle to 1 at the rim. A wave with push p and weight M has the energy √(p² + M²), and M is as big as the pull of all sticks together. For a pull like a charge’s we let two waves swap one piece of light after another, and leave out swaps that cross. Then the edge lies at π/3 of ħc, and a charge has 1/137. Other ways to do that sum move the edge a little, but not a hundredfold. The pion’s number includes ${num(-100*S.read.light,1)}% that light takes away, ${link("https://doi.org/10.1103/PhysRevLett.99.231801","as others worked out")}. The spin of electrons at 24% of light speed was read from tritium, and for four other nuclei ${link("https://doi.org/10.1103/PhysRev.122.536","a team in 1961")} found it in step with the speed too. For aluminium, Giaever and Megerle’s thermometer stood close to where it stops, so we left it out. What Fleming says is from his papers on the weight of the proton and the electron, and from <em>Goodbye Quarks</em>, chapters 7 and 37.`
 }

 // --- Hands on ---------------------------------------------------------------------------------------------
 const visible=e=>{const r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.width>0};
 const go=()=>{if(calm())still();else if(!playing)toggle()};
 /** Without motion: show where it all ends. The wave runs once for each choice, so drawing the page again leaves it alone. */
 let ended=null;
 function still(){const k=what+value("Speed");if(ended!==k){ended=k;begin();for(let i=0;i<220;i++){wave.step();write()}}sea.settle(pull())}
 function setup(){
  numbers();begin();sea.settle(pull());for(const b of el("What").children)b.onclick=()=>{ended=null;pick(b.dataset.k)};
  const soon=f=>{let due=0;return ()=>{cancelAnimationFrame(due);due=requestAnimationFrame(f)}},balls=soon(ballAll);
  el("Speed").oninput=()=>{owed=0;begin(false);go();zigAll()};el("Pull").oninput=()=>{go();balls()};el("Push").oninput=()=>{if(!inside)inside=true;place();go();balls()};el("Shake").onclick=()=>{sea.shake();go();balls()};el("Put").onclick=()=>{inside=!inside;place();go();balls()};el("Above").oninput=soon(farAll);
  const s=el("Ball"),turn=(a,b)=>{yaw=a;tilt=clamp(b,-1.2,1.2);const [g,W,H]=fit(s);ball(g,W,H)};let from=null;
  s.onpointerdown=e=>{s.setPointerCapture(e.pointerId);from=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};s.onpointermove=e=>{if(from?.[0]===e.pointerId)turn(from[3]-(e.clientX-from[1])*.008,from[4]+(e.clientY-from[2])*.006)};s.onpointerup=s.onpointercancel=s.onlostpointercapture=()=>{from=null};
  s.onkeydown=e=>{const d={ArrowLeft:[1,0],ArrowRight:[-1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(d){e.preventDefault();turn(yaw+.1*d[0],tilt+.08*d[1])}};
  const wake=new IntersectionObserver(q=>{if(playing||halted||calm()||!active&&root.hidden||!q.some(e=>e.isIntersecting))return;toggle()});for(const k of ["Zig","Ball"])wake.observe(el(k))
 }
 function tick(dt){
  since+=dt;const a=visible(el("Zig")),b=visible(el("Ball")),words=since-mark>.2;if(words)mark=since;
  if(a){run(dt);zig();if(words&&what==="flash")zigWords()}
  if(b){sea.advance(3.2*dt,pull());yaw+=.06*dt;const [g,W,H]=fit(el("Ball"));ball(g,W,H);if(words){ballWords();edgePlot()}}return a||b
 }
 function show(part){
  if(part==="zig"||part==="flash"||part==="none"){pick(part==="zig"?"electron":part);el("Zig").scrollIntoView({block:"center"})}
  if(part==="tip"||part==="weak"||part==="put"){el("Pull").value=part==="weak"?.7:1.5;inside=part==="put";place();if(part==="tip")sea.shake();go();ballAll();el("Ball").scrollIntoView({block:"center"})}
  if(part==="far"||part==="higgs")el(part==="far"?"Far":"Higgs").scrollIntoView({block:"center"})
 }
 let model=null;
 function card(g,W,H,s){model??=new Sea(260,5).settle(1.5);ball(g,W,H*.94,{turn:.5+.12*s,lean:.28,plain:true,of:model,p:1.5})}
 return {data:D,card,draw(){if(calm())still();zigAll();ballAll();farAll();metalPlot();higgsPlot()},tick,setup,show}
})();
