 // --- Why doesn't the electron fall into the nucleus? Many atoms at once in 3D, each in random light of its own, worked out here as you watch -----
 const atomData=/*ATOM*/;
 const atom=(()=>{
  const TAU=2*Math.PI,LIGHT=[0,.00002,.00005,.0001,.0002,.0005,.001,.002,.004],KEEP=24000,GRID=150,BINS=45,WAIT=20,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
  const D=atomData,O=D.ours,been=new Float32Array(3*KEEP),heap=new Float32Array(GRID*GRID),layer=document.createElement("canvas");layer.width=layer.height=GRID;const pen=layer.getContext("2d"),picture=pen.createImageData(GRID,GRID);
  let world=null,quantum=null,owed=0,from=0,path=[],far=[],spread=null,sum=0,count=0,places=0,half=.4,wide=0,S=1,box=[0,0],yaw=.6,pitch=.95,grabbed=false,drag=null;
  const light=()=>LIGHT[+$("AtomLight").value],any=()=>$("AtomRule").value==="any",wait=()=>+$("AtomWait").value,charge=()=>+$("AtomNucleus").value,many=()=>+$("AtomMany").value,kind=()=>$("AtomKind").value,gone=()=>world&&!world.here;
  /** What quantum mechanics says, with light left out (`plain`) and with it counted in. Counting it in makes the cloud wider all over, by a share that depends on the nucleus. */
  function expect(){if(!light())return null;const q=world.quantumCloud(),adds=D.adds.find(v=>v[0]===world.nucleus)[1];return {...q,plain:q.mean,adds,mean:q.mean*adds,bin:q.mean*adds*4/BINS}}
  /** Starts counting again from this time on */
  function recount(t){from=t;spread=new Float64Array(BINS+1);sum=count=places=0}
  function begin({at=0,thrown=false}={}){
   const same=world&&world.nucleus===charge()&&world.atoms===many()&&world.sort===kind();
   if(!same){world=new AtomWorld({echo:D.echo,nucleus:charge(),atoms:many(),many:many()>100?300:500,even:kind()==="even",short:kind()==="long"?O.short:0,width:O.width});world.sort=kind()}
   world.any=any();world.every(wait());world.light(light());world.put(at,thrown?world.roundSpeed(at):0);quantum=expect();wide=at;owed=0;path=[[world.x[0],world.y[0],world.z[0]]];far=[[0,at,at]];recount(at>.1?2*WAIT:WAIT);half=span()
  }
  /** Something has been changed while it runs. The clouds take a while to follow the random light, so wait before counting then. */
  function change(){
   controls();if(world&&gone()){go();return}if(!world||!world.time){begin();if(!playing)draw();return}
   const w=world,slow=w.quantum!==light()||w.any!==any();w.any=any();w.every(wait());if(w.quantum!==light())w.light(light());quantum=expect();recount(Math.max(from,w.time+(slow?WAIT:0)));if(!playing)draw()
  }
  function note(){
   const w=world,every=gap=>Math.floor(w.time/gap+1e-6)>Math.floor((w.time-w.step)/gap+1e-6);if(!w.gone[0]&&every(.04)){path.push([w.x[0],w.y[0],w.z[0]]);if(path.length>700)path.splice(0,200)}
   if(!every(.1))return;let s=0,n=0;const add=quantum&&w.time>=from;
   for(let a=0;a<w.atoms;a++){if(w.gone[a])continue;const r=w.far[a];s+=r;n++;if(!add)continue;const o=3*(places++%KEEP);been[o]=w.x[a];been[o+1]=w.y[a];been[o+2]=w.z[a];spread[Math.min(BINS,Math.floor(r/quantum.bin))]++}
   if(add){sum+=s;count+=n}if(n){far.push([w.time,s/n,w.gone[0]?null:w.far[0]]);if(far.length>900)far.splice(0,200)}
  }
  const mean=()=>quantum&&count>8&&world.time-from>1?sum/count:null,enough=()=>(world.time-from)*world.atoms>600&&world.time-from>5;

  // --- The stage: seen from `pitch` above the plane it is thrown in, and turned by `yaw` ----------------
  const turn=()=>{const c=Math.cos(yaw),s=Math.sin(yaw),C=Math.cos(pitch),E=Math.sin(pitch);return [[c,-s,0],[E*s,E*c,C],[-C*s,-C*c,E]]};      // across, up and towards you
  const dot=(u,p)=>u[0]*p[0]+u[1]*p[1]+u[2]*p[2];
  function blur(g,x,y,rgb,alpha){const R=S*O.width*2.4,G=g.createRadialGradient(x,y,0,x,y,R);for(let i=0;i<=8;i++){const u=i/8;G.addColorStop(u,`rgba(${rgb},${alpha*(Math.exp(-((u*2.4)**2)/2)-Math.exp(-2.88))})`)}g.fillStyle=G;g.beginPath();g.arc(x,y,R,0,7);g.fill()}
  function sign(g,x,y,plus,r){g.fillStyle=plus?"#d4543f":"#3d7dd8";g.beginPath();g.arc(x,y,r,0,7);g.fill();line(g,[[x-r*.45,y],[x+r*.45,y]],"#fff",2.2);if(plus)line(g,[[x,y-r*.45],[x,y+r*.45]],"#fff",2.2)}
  function cloud(g,W,H,[X,Y]){
   const have=Math.min(places,KEEP),wideness=Math.max(W,H)/S,k=GRID/wideness;if(have<20)return;heap.fill(0);
   for(let q=0;q<have;q++){const x=been[3*q],y=been[3*q+1],z=been[3*q+2],u=(X[0]*x+X[1]*y+X[2]*z)*k+GRID/2-.5,v=GRID/2-.5-(Y[0]*x+Y[1]*y+Y[2]*z)*k,i=Math.floor(u),j=Math.floor(v);if(i<1||j<1||i>GRID-3||j>GRID-3)continue;const f=u-i,h=v-j,o=j*GRID+i;
    heap[o]+=(1-f)*(1-h);heap[o+1]+=f*(1-h);heap[o+GRID]+=(1-f)*h;heap[o+GRID+1]+=f*h}
   // Smooth it a little, more while there are few places to show
   const soft=new Float32Array(GRID*GRID),times=have<2000?4:have<8000?3:2;for(let t=0;t<times;t++){for(const [step,a,b] of [[1,heap,soft],[GRID,soft,heap]])for(let o=GRID;o<GRID*GRID-GRID;o++)b[o]=(a[o-step]+2*a[o]+a[o+step])/4}
   let most=0;for(const v of heap)if(v>most)most=v;const P=picture.data;for(let o=0;o<GRID*GRID;o++){const u=(heap[o]/most)**.62,q=4*o;P[q]=30+200*u**3;P[q+1]=190+60*u;P[q+2]=180+65*u;P[q+3]=230*u}
   pen.putImageData(picture,0,0);const L=S*wideness;g.save();g.globalAlpha=Math.min(1,have/600);g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(layer,W/2-L/2,H/2-L/2,L,L);g.restore()
  }
  /** How far out the picture should reach: far enough for most of the atoms */
  const span=()=>{const late=far.slice(-20),most=Math.max(...late.map(q=>q[1]));return clamp(Math.max((quantum?.mean??0)*3.6,most*(quantum?2.4:1.5),world.time<1?wide?wide*1.35:quantum?0:.8:0),.05,1.6)};
  function stage(){
   const [g,W,H]=fit($("AtomStage")),w=world,[X,Y,Z]=turn();box=[W,H];const sky=g.createLinearGradient(0,0,0,H);sky.addColorStop(0,"#050f1a");sky.addColorStop(1,"#0b2033");g.fillStyle=sky;g.fillRect(0,0,W,H);
   half+=(span()-half)*(playing?.04:1);S=Math.min(W,H)/(2*half);
   const see=p=>[W/2+S*dot(X,p),H/2-S*dot(Y,p)],c=[W/2,H/2],own=[w.x[0],w.y[0],w.z[0]],e=see(own),front=dot(Z,own)>0,left=!w.gone[0];
   if($("AtomPairs").checked){
    // Pairs on the flat plane through the nucleus that faces you
    const gap=Math.max(24,W/30),nx=Math.ceil(W/gap/2),ny=Math.ceil(H/gap/2);g.lineCap="round";g.lineWidth=2.4;
    for(let i=-nx;i<=nx;i++)for(let j=-ny;j<=ny;j++){const u=i*gap/S,v=j*gap/S,p=w.still(...[0,1,2].map(q=>u*X[q]+v*Y[q])),a=-dot(X,p),b=dot(Y,p),size=Math.hypot(...p);if(size<1e-9)continue;const on=Math.min(1,(size/3)**.5),k=gap*.4*(.45+.55*on)/size,x=c[0]+i*gap,y=c[1]-j*gap;g.globalAlpha=.12+.5*on;
     for(const [s,color] of [[1,"#ff8f7d"],[-1,"#7fc4ff"]]){g.strokeStyle=color;g.beginPath();g.moveTo(x,y);g.lineTo(x+s*a*k,y+s*b*k);g.stroke()}}g.globalAlpha=1;g.lineCap="butt"}
   blur(g,...c,"255,110,85",.22);if(left)blur(g,...e,"110,175,255",.22);if($("AtomCloud").checked)cloud(g,W,H,[X,Y]);
   if($("AtomRings").checked&&quantum){const m=mean();if(m!==null&&enough()){g.strokeStyle="#4ddac8";g.lineWidth=2.4;g.beginPath();g.arc(...c,S*m,0,7);g.stroke()}g.strokeStyle="#c3a6ff";g.lineWidth=2;g.setLineDash([6,5]);g.beginPath();g.arc(...c,S*quantum.mean,0,7);g.stroke();g.setLineDash([])}
   if(front&&left)sign(g,...c,true,9);
   if($("AtomAll").checked)for(let a=1;a<w.atoms;a++){if(w.gone[a])continue;const p=[w.x[a],w.y[a],w.z[a]],[x,y]=see(p),near=dot(Z,p)/half;g.fillStyle=`rgba(150,205,255,${clamp(.62+.3*near,.3,.95)})`;g.beginPath();g.arc(x,y,clamp(2.6+1.1*near,1.6,3.8),0,7);g.fill()}
   if(left){const p=path.slice(-450).map(see);for(let k=0;k<p.length-1;k+=30)line(g,p.slice(k,k+31),`rgba(255,233,176,${.08+.8*((k+1+450-p.length)/450)**2})`,1.7);sign(g,...e,false,10)}
   if(!front||!left)sign(g,...c,true,9);
   const bar=[.5,.2,.1,.05,.02,.01].find(v=>v*S<=.28*W)??.01;line(g,[[16,H-16],[16+S*bar,H-16]],"#bcd1df",2);g.fillStyle="#bcd1df";g.font="11px system-ui,sans-serif";g.textAlign="left";g.fillText(bar+" λ₀",22+S*bar,H-12);
   if(w.here<w.atoms){const s=w.here?`${w.atoms-w.here} of ${w.atoms} got away`:"All of them got away";g.font="600 15px system-ui,sans-serif";g.textAlign="center";const L=g.measureText(s).width+28;g.fillStyle="#081928e0";g.fillRect(W/2-L/2,14,L,34);g.fillStyle="#ffb36f";g.fillText(s,W/2,36)}
  }

  // --- What it says ------------------------------------------------------------------------------
  function say(){
   const w=world,q=light(),low=far.at(-1)[1]<Math.min(.02,wide/5),m=mean(),lost=w.atoms-w.here,one=w.atoms===1,thrown=w.thrown;
   if(gone())return `The random light has knocked ${one?"the electron":"every electron"} right out of its atom, more than ${w.out} λ₀ away. Turn the light down to try again.`;
   if(!w.time)return playing?"Here they go.":wide?"Press Play to throw them round the nucleus.":"Press Play to turn the random light on.";
   if(!q){
    if(thrown&&w.time<3)return "We push each one sideways for 3 T₀, until it is about fast enough to go round, while the nucleus’s pull comes on.";
    if(!wide)return "With no random light, nothing pulls them off the nucleus. Click further out to start them from there.";
    if(low)return thrown?"They have fallen in. Going round made light, and the light took their energy away.":"They have fallen in. With no random light nothing stirs them up again.";
    return thrown?"They are going round. As each one goes it turns the pairs back and forth, and that sends light away.":"With no random light, they swing to and fro and lose energy as light."}
   if(lost)return `Light this strong soon knocks them out: ${lost} of ${w.atoms} ${lost===1?"has":"have"} got away so far. Short waves push hard, and differently from place to place in the atom.`;
   if(w.time<from)return `We wait ${wide>.1?2*WAIT:WAIT} T₀ before we start the average, so that the start doesn’t count.`;
   if(m===null||!enough())return "Random light jolts them about, and the nucleus pulls them back. Each place they have been is added to the cloud, so give it time to fill in.";
   const off=m/quantum.mean-1;return "They don’t settle, and they haven’t fallen in. So far the cloud is "+(Math.abs(off)<.035?"as big as quantum mechanics says, to within a few per cent.":`${pct(Math.abs(off),0)} ${off>0?"wider":"narrower"} than quantum mechanics says.`)
  }
  const curve=()=>[[0,0],...Array.from(quantum.chance,(v,i)=>[(i+1)*quantum.step*quantum.adds,v/quantum.step/quantum.adds])],size=v=>num(v,v<.0995?4:2)+" λ₀";
  const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)},dots=(g,q,color,r=4,open=false)=>{g.fillStyle=g.strokeStyle=color;g.lineWidth=2;for(const [x,y] of q){g.beginPath();g.arc(x,y,r,0,7);g[open?"stroke":"fill"]()}};
  function readings(){
   const m=mean();$("AtomMeanOf").textContent=gone()?"Where are they?":"Average distance from the nucleus";
   $("AtomMean").textContent=gone()?"Gone":size(m??far.at(-1)[1]);$("AtomQuantum").textContent=quantum?`Quantum mechanics says ${size(quantum.mean)}, or ${size(quantum.plain)} with light left out.`:"With no random light there is no cloud to compare.";
   $("AtomClock").textContent=num(world.time,0)+" T₀";const words=say();if($("AtomSay").textContent!==words)$("AtomSay").textContent=words;
   {const [g,W,H]=fit($("AtomFar")),end=Math.max(20,world.time),t0=end-20,shown=far.filter(q=>q[0]>=t0),high=Math.max(...shown.map(q=>Math.max(q[1],q[2]??0))),top=[.03,.06,.12,.3,.6,1.2,2.4].find(v=>v>=1.05*high)??2.4,a=axes(g,W,H,{x0:t0,x1:end,y0:0,y1:top,yt:[0,1,2,3].map(i=>i*top/3),yf:v=>num(v,top<.3?2:1),xt:Array.from({length:5},(_,i)=>Math.ceil(t0/5)*5+5*i).filter(t=>t<=end),xf:v=>num(v,0),xl:"Time · T₀"});
    if(quantum)line(g,[[a.x(t0),a.y(quantum.mean)],[a.x(end),a.y(quantum.mean)]],css("--lilac"),1.6,[5,4]);line(g,shown.filter(q=>q[2]!==null).map(q=>[a.x(q[0]),a.y(Math.min(top,q[2]))]),css("--amber"),1.4);line(g,shown.map(q=>[a.x(q[0]),a.y(Math.min(top,q[1]))]),css("--sea"),2.4);tag(g,"distance from the nucleus · λ₀",a.right-4,a.T+12,css("--sub"));tag(g,"all of them, on average",a.x(t0)+6,a.T+12,css("--sea"),"left");tag(g,"one of them",a.x(t0)+6,a.T+28,css("--amber"),"left")}
   $("AtomSpread").style.visibility=quantum?"visible":"hidden";$("AtomKind").disabled=!light();if(!quantum)return;
   const [g,W,H]=fit($("AtomSpread")),full=quantum.mean*3.2,q=curve(),high=Math.max(...q.map(v=>v[1])),gap=[.005,.01,.02,.05,.1,.2,.5].find(v=>full/v<6)??1,a=axes(g,W,H,{x0:0,x1:full,y0:0,y1:1.4,yt:[],yf:v=>v,xt:Array.from({length:6},(_,i)=>i*gap).filter(v=>v<=full),xf:v=>String(+v.toFixed(3)),xl:"Distance from the nucleus · λ₀"});
   if(count>8){g.save();g.beginPath();g.rect(a.x(0),0,a.right-a.x(0),a.bottom);g.clip();g.fillStyle=css("--sea");g.globalAlpha=.55;const h=quantum.bin;for(let i=0;i<BINS;i++){const v=spread[i]/count/h/high;g.fillRect(a.x(i*h)+.5,a.y(v),a.x(h)-a.x(0)-1,a.bottom-a.y(v))}g.restore()}
   line(g,q.filter(v=>v[0]<=full).map(([x,y])=>[a.x(x),a.y(y/high)]),css("--lilac"),2.4);tag(g,"how often they are at each distance",a.right-4,a.T+12,css("--sub"))
  }
  function sizeChart(){
   const lowest=.000015,[g,W,H]=fit($("AtomSize")),X=q=>Math.log10(q/lowest),end=X(.014),a=axes(g,W,H,{x0:0,x1:end,y0:.7,y1:2,yt:[.8,1,1.2,1.4,1.6,1.8],yf:v=>num(v,1)+"×",xt:[.00002,.0001,.001,.01].map(X),xf:v=>String(+(lowest*10**v).toPrecision(2)),xl:"Size of the quantum in the random light"}),top=1.94,r=k=>D.runs[k],over=k=>r(k).mean/r(k).light,ok=k=>!r(k).gone&&over(k)<top;
   line(g,[[a.x(0),a.y(1)],[a.x(end),a.y(1)]],css("--lilac"),2.4);line(g,[[a.x(0),a.y(1/D.adds.find(q=>q[0]===O.nucleus)[1])],[a.x(end),a.y(1/D.adds.find(q=>q[0]===O.nucleus)[1])]],css("--lilac"),1.4,[5,4]);
   for(const [k,list,color] of [["even/",D.even,"--blue"],["long/",D.long,"--amber"],["light/",D.light,"--sea"]]){const held=list.filter(q=>ok(k+q));line(g,held.map(q=>[a.x(X(q)),a.y(over(k+q))]),css(color),1.6);dots(g,held.map(q=>[a.x(X(q)),a.y(over(k+q))]),css(color),4.4);for(const q of list.filter(q=>!ok(k+q))){const x=a.x(X(q)),y=a.y(top)+4;line(g,[[x-4,y+4],[x+4,y-4]],css(color),2.2);line(g,[[x-4,y-4],[x+4,y+4]],css(color),2.2)}}
   tag(g,"every wave, as it comes",a.x(.05),a.y(1.62),css("--sea"),"left");tag(g,"the same all over the atom",a.x(.05),a.y(1.62)+17,css("--blue"),"left");tag(g,"only the long waves",a.x(.05),a.y(1.62)+34,css("--amber"),"left");tag(g,"✕ too big, or some got away",a.x(.05),a.y(1.62)-17,css("--sub"),"left");tag(g,"quantum mechanics (dashed: with light left out)",a.x(.05),a.y(.92)+17,css("--lilac"),"left");
   const m=mean();if(m!==null&&light()&&enough()&&!any()&&world.here===world.atoms){const x=a.x(X(light())),y=a.y(clamp(m/quantum.mean,.72,top));line(g,[[x-9,y],[x,y-9],[x+9,y],[x,y+9],[x-9,y]],css("--ink"),2.2)}
  }
  function charts(){
   sizeChart();
   {const [g,W,H]=fit($("AtomFall")),a=axes(g,W,H,{x0:0,x1:30,y0:0,y1:.75,yt:[0,.2,.4,.6],yf:v=>num(v,1)+" λ₀",xt:[0,5,10,15,20,25,30],xl:"Time · T₀"});for(const [k,color,w] of [["any","--amber",1.8],["","--sea",2.6]])line(g,D.falls[k].filter(q=>q[0]<=30).map(([t,r])=>[a.x(t),a.y(r)]),css(color),w);
    tag(g,"distance from the nucleus",a.right-4,a.T+12,css("--sub"));tag(g,"the way the pairs pull",a.x(14),a.y(.42),css("--sea"),"left");tag(g,"any way, by chance",a.x(14),a.y(.42)+17,css("--amber"),"left")}
   {const [g,W,H]=fit($("AtomFree")),a=axes(g,W,H,{x0:0,x1:76,y0:0,y1:12.5,yt:[0,3,6,9,12],yf:v=>num(v,0)+" λ₀",xt:[0,15,30,45,60],xl:"Time · T₀"}),draw=(path,color,w)=>{const p=path.map(([t,r])=>[a.x(t),a.y(Math.max(0,r))]);line(g,p,color,w);return p.at(-1)[1]};g.fillStyle="#7dffb038";g.fillRect(a.x(0),a.T,a.x(3)-a.x(0),a.bottom-a.T);tag(g,"pushed",a.x(3)+5,a.T+13,css("--sub"),"left");
    draw(D.free.pull[0][1],css("--sea"),2.6);tag(g,"the way the pairs pull,",a.x(33),a.y(7.6),css("--sea"));tag(g,"however often",a.x(33),a.y(7.6)+15,css("--sea"));let low=a.bottom+12;
    for(const [t,path] of D.free.any){low=Math.min(low-13,draw(path,css("--amber"),1.4+.3*D.free.any.findIndex(q=>q[0]===t))+4);tag(g,t+" T₀",a.x(60)+5,low,css("--amber"),"left")}
    tag(g,"by chance, every",a.right-2,low-15,css("--amber"))}
  }
  function controls(){const q=light(),s=q?"a quantum of "+q:"none";$("AtomLightOut").textContent=s;$("AtomLight").setAttribute("aria-valuetext",s)}
  function draw(){if(!world)begin();stage();readings();charts()}
  function tick(dt){
   if(!world)begin();if(gone())return false;if(!grabbed)yaw+=dt*.12;owed+=dt*+$("AtomPace").value;const start=performance.now();while(owed>0&&!gone()){world.advance();note();owed-=world.step;if(performance.now()-start>13)break}
   owed=Math.min(owed,.5);stage();readings();sizeChart();return !gone()
  }
  function start(){if(!world||gone())begin()}
  const look=()=>$("AtomStage").scrollIntoView({block:"center",behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"}),go=q=>{controls();begin(q);if(!playing)toggle();else draw()};
  function stand(q,{rule="pull",wait=O.wait,thrown=false,pace="10",kind="all"}={}){$("AtomLight").value=LIGHT.indexOf(q);$("AtomRule").value=rule;$("AtomNucleus").value=O.nucleus;$("AtomWait").value=wait;$("AtomKind").value=kind;$("AtomPace").value=pace;go(thrown?{thrown,at:.6}:{})}
  function setup(){
   for(const k of ["AtomLight","AtomRule","AtomWait"])$(k).oninput=change;for(const k of ["AtomNucleus","AtomKind","AtomMany"])$(k).onchange=()=>{begin();draw()};for(const k of ["AtomPairs","AtomCloud","AtomRings","AtomAll"])$(k).onchange=()=>stage();
   const c=$("AtomStage");c.onpointerdown=e=>{if(e.button)return;drag=[e.clientX,e.clientY,yaw,pitch,false];c.setPointerCapture(e.pointerId)};
   c.onpointermove=e=>{if(!drag)return;const x=e.clientX-drag[0],y=e.clientY-drag[1];if(!drag[4]&&Math.hypot(x,y)<6)return;drag[4]=grabbed=true;yaw=drag[2]-x*.008;pitch=clamp(drag[3]+y*.008,-1.5,1.5);if(!playing)stage()};
   c.onpointercancel=()=>{drag=null};c.onpointerup=e=>{const moved=drag?.[4];if(!drag)return;drag=null;if(moved)return;const r=c.getBoundingClientRect(),u=clamp(Math.hypot(e.clientX-r.left-box[0]/2,e.clientY-r.top-box[1]/2)/S,0,1);go({at:u})};
   c.onkeydown=e=>{if(e.ctrlKey||e.metaKey||e.altKey)return;if(/^[0-9]$/.test(e.key)){e.preventDefault();go({at:+e.key/10});return}const d={ArrowLeft:[.12,0],ArrowRight:[-.12,0],ArrowUp:[0,-.1],ArrowDown:[0,.1]}[e.key];if(!d)return;e.preventDefault();grabbed=true;yaw+=d[0];pitch=clamp(pitch+d[1],-1.5,1.5);if(!playing)stage()};
   for(const [k,f] of [["Fall",()=>stand(0,{thrown:true,pace:"2"})],["Some",()=>stand(O.quantum)],["Much",()=>stand(.002,{pace:"2"})],["Even",()=>{stand(.002,{kind:"even"});look()}],["Any",()=>{stand(O.quantum,{rule:"any",wait:.0025,kind:"even",pace:"2"});look()}]])$("Atom"+k+"Show").onclick=f;
   controls();words()
  }
  function words(){
   const R=D.runs,row=(label,k)=>fill("AtomRows",[label,size(R[k].plain),size(R[k].light),R[k].gone===R[k].atoms?"all got away":size(R[k].mean)+(R[k].gone?` (${R[k].gone} of ${R[k].atoms} got away)`:"")]),over=k=>R[k].mean/R[k].light,more=k=>pct(over(k)-1,0);
   $("AtomHonest").textContent=`Worked out in your browser as you watch. Each dot is the electron of a separate atom, and they are laid over each other; they don’t feel one another. The electron and the nucleus are soft blurs ${num(O.width,2)} λ₀ wide, and the discs mark the middles of the nucleus and of one electron. The electron has no mass put in: its inertia comes from the pairs it has to turn, as in “Push a charge”. It moves in jumps, each just long enough that the energy stays the same. There are no walls, so the light it gives off leaves for good. We don’t draw the random light. The pairs drawn show the fields of the nucleus and that one electron, on the flat plane through the nucleus that faces you. They line up only a little, so light goes through light without a trace.`;
   $("AtomFallSay").textContent="It falls in. We push it sideways until it is about fast enough to go round, 0.6 λ₀ out. It goes round about once, shedding light, and in 15 T₀ it is nearly at the nucleus. If chance picks which way it jumps, it falls about as fast.";
   $("AtomSizeSay").textContent=`Very weak light makes a cloud just as big as quantum mechanics says, and we didn’t have to choose anything to make it so. The chart shows our clouds over that size. For a quantum of ${D.light[0]} they agree to within ${num(Math.ceil(100*Math.abs(over("light/"+D.light[0])-1)),0)}%, and at ${O.quantum} ours is ${more("light/"+O.quantum)} too big. Stronger light makes it bigger still, and then electrons start to get away. The diamond marks the ones you’re watching.`;
   $("AtomSpringSay").textContent=`The short waves do that. They push hard, and differently at different places in the atom, so an electron that moves a little is pushed another way. If we make the light the same all over the atom, as if every wave were long, the cloud stays within ${num(Math.ceil(100*Math.max(...D.even.filter(q=>q<=.002).map(q=>Math.abs(over("even/"+q)-1)))),0)}% of the right size up to a quantum of 0.002. Leave out waves shorter than about ${O.short} λ₀ and it holds as well, but then the cloud is a little too small.`;
   $("AtomLightSay").textContent=`Quantum mechanics as it is usually taught leaves out what light does to the electron’s place in the atom. Counting it in makes this cloud ${pct(D.adds.find(q=>q[0]===O.nucleus)[1]-1,0)} wider. For an electron on a spring that can be worked out exactly, and near its middle a blurred nucleus pulls like a spring. It has been known since the 1960s that random light does for a spring what quantum mechanics does. What is new here is only that the electron has no mass and moves in jumps.`;
   const late=t=>num(D.free.any.find(q=>q[0]===t)[1].at(-1)[1],1),often=D.free.any.at(-1)[0],cloud=t=>pct(R["any/"+t].mean/R["even/"+O.quantum].mean-1,0);
   $("AtomRuleSay").textContent=`In Fleming’s picture a pair’s electron takes over, and nothing says that pair must lie the way the electron is being pulled. So we also let chance pick the direction of each jump. It then goes as far that way as keeps the energy the same. Near a nucleus it still makes a cloud. If it jumps every ${O.wait} T₀ the cloud is ${cloud(O.wait)} wider than the other one, but at every ${often} T₀ only ${cloud(often)}.`;
   $("AtomFreeSay").textContent=`Now push such an electron with no nucleus near. If it jumps every ${O.wait} T₀ it soon stops, ${late(O.wait)} λ₀ away. But the more often it jumps the further it gets, and at every ${often} T₀ it goes ${late(often)} λ₀. One that goes the way it is pulled gets ${num(D.free.pull[0][1].at(-1)[1],0)} λ₀ however often it jumps. So if jumps come often enough, it seems not to matter which way each one goes.`;
   row("Our usual atom","light/"+O.quantum);for(const [k,label] of [["later","The same, after 1000 T₀"],["start","Starting 0.1 λ₀ off"],["own","Counting just where it gave off its own light"]])row(label,k);for(const q of D.light)if(q!==O.quantum)row(`A quantum of ${q}`,"light/"+q);for(const z of D.nuclei)row(`Nucleus with ${z===1?"all":z} of the electron’s charge`,"nucleus/"+z);for(const v of D.widths)row(`Blurs ${v} λ₀ wide`,"width/"+v);for(const t of D.waits)row(`A jump every ${t} T₀`,"wait/"+t);
   for(const q of D.even)row(`Light the same all over the atom, and a quantum of ${q}`,"even/"+q);for(const q of D.long)row(`Only long waves, and a quantum of ${q}`,"long/"+q);for(const t of D.often)row(`Chance picks the way, a jump every ${t} T₀, light the same all over`,"any/"+t);
   $("AtomChecksSay").textContent="In weak light, on just what quantum mechanics says it should: how strong the pull is, how heavy the electron is, and the size of the quantum. How often it jumps doesn’t matter, as long as it is about ten times in each T₀ or more.";
  }
  function show(part){if(part==="fall")stand(0,{thrown:true,pace:"2"});else if(part==="much")stand(.002,{pace:"2"});else if(part==="any")stand(O.quantum,{rule:"any",wait:.0025,kind:"even",pace:"2"});else stand(O.quantum)}
  return {draw,tick,start,setup,show}
 })();
