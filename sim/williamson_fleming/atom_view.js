 // --- Why doesn't the electron fall into the nucleus? One electron among weakly lined-up pairs in 3D, worked out here as you watch -----
 const atomData=/*ATOM*/;
 const atom=(()=>{
  const TAU=2*Math.PI,LIGHT=[0,.0005,.001,.0015,.002,.003,.004,.005,.006,.01],KEEP=24000,GRID=150,BINS=50,FAR=.5,OUT=2,WAIT=25,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
  const D=atomData,O=D.ours,been=new Float32Array(3*KEEP),heap=new Float32Array(GRID*GRID),layer=document.createElement("canvas");layer.width=layer.height=GRID;const pen=layer.getContext("2d"),picture=pen.createImageData(GRID,GRID);
  let world=null,quantum=null,owed=0,from=0,path=[],far=[],spread=null,sum=0,count=0,seen=0,half=.4,turned=0,fell=null,way=0,changed=false,wide=false,S=1,box=[0,0],yaw=.6,pitch=.95,grabbed=false,drag=null;
  const light=()=>LIGHT[+$("AtomLight").value],any=()=>$("AtomRule").value==="any",wait=()=>+$("AtomWait").value,charge=()=>+$("AtomNucleus").value,short=()=>+$("AtomShort").value,gone=()=>world&&world.far>OUT;
  /** Starts counting again from this time on */
  function recount(t){from=t;spread=new Float64Array(BINS+1);sum=count=0}
  function begin({at=[O.start,0,0],thrown=false}={}){
   if(!world||world.nucleus!==charge())world=new AtomWorld({nucleus:charge(),quantum:light(),short:short()});world.any=any();world.every(wait());world.pick(short());world.light(light());
   quantum=world.quantum?world.quantumCloud():null;if(thrown)at=[.6,0,0];world.put(...at,thrown?world.roundSpeed(.6):0);wide=thrown||world.far>.4;owed=0;path=[[...at]];far=[[0,world.far]];seen=0;turned=0;fell=null;way=Math.atan2(at[1],at[0]);changed=false;recount(world.far>.3?WAIT:0);half=span()
  }
  /** Something has been changed while it runs. The waves take a while to follow the random light, so wait before counting then. */
  function change(){
   controls();if(world&&gone()){go();return}if(!world||!world.time){begin();if(!playing)draw();return}
   const slow=world.short!==short()||world.quantum!==light();world.any=any();world.every(wait());world.pick(short());world.light(light());quantum=light()?world.quantumCloud():null;changed=true;recount(world.time+(slow?WAIT:0));if(!playing)draw()
  }
  function note(){
   const w=world,a=Math.atan2(w.y,w.x),every=(gap)=>Math.floor(w.time/gap+1e-6)>Math.floor((w.time-w.step)/gap+1e-6);turned+=Math.atan2(Math.sin(a-way),Math.cos(a-way));way=a;if(fell===null&&w.time>2&&w.far<.05)fell=Math.max(1,Math.round(Math.abs(turned)/TAU));
   if(!every(.02))return;path.push([w.x,w.y,w.z]);if(path.length>700)path.splice(0,200);if(every(.1)){far.push([w.time,w.far]);if(far.length>900)far.splice(0,200)}
   if(w.time<from)return;const o=3*(count%KEEP);been[o]=w.x;been[o+1]=w.y;been[o+2]=w.z;sum+=w.far;count++;spread[Math.min(BINS,Math.floor(w.far/FAR*BINS))]++
  }
  const mean=()=>quantum&&count>8&&world.time-from>1?sum/count:null,enough=()=>world.time-from>50;

  // --- The stage: seen from `pitch` above the plane it is thrown in, and turned by `yaw` ----------------
  const turn=()=>{const c=Math.cos(yaw),s=Math.sin(yaw),C=Math.cos(pitch),E=Math.sin(pitch);return [[c,-s,0],[E*s,E*c,C],[-C*s,-C*c,E]]};      // across, up and towards you
  const dot=(u,p)=>u[0]*p[0]+u[1]*p[1]+u[2]*p[2];
  function blur(g,x,y,rgb,alpha){const R=S*O.width*2.4,G=g.createRadialGradient(x,y,0,x,y,R);for(let i=0;i<=8;i++){const u=i/8;G.addColorStop(u,`rgba(${rgb},${alpha*(Math.exp(-((u*2.4)**2)/2)-Math.exp(-2.88))})`)}g.fillStyle=G;g.beginPath();g.arc(x,y,R,0,7);g.fill()}
  function sign(g,x,y,plus,r){g.fillStyle=plus?"#d4543f":"#3d7dd8";g.beginPath();g.arc(x,y,r,0,7);g.fill();line(g,[[x-r*.45,y],[x+r*.45,y]],"#fff",2.2);if(plus)line(g,[[x,y-r*.45],[x,y+r*.45]],"#fff",2.2)}
  function cloud(g,W,H,[X,Y]){
   const have=Math.min(count,KEEP),wideness=Math.max(W,H)/S,k=GRID/wideness;if(have<20)return;heap.fill(0);
   for(let q=0;q<have;q++){const x=been[3*q],y=been[3*q+1],z=been[3*q+2],u=(X[0]*x+X[1]*y+X[2]*z)*k+GRID/2-.5,v=GRID/2-.5-(Y[0]*x+Y[1]*y+Y[2]*z)*k,i=Math.floor(u),j=Math.floor(v);if(i<1||j<1||i>GRID-3||j>GRID-3)continue;const f=u-i,h=v-j,o=j*GRID+i;
    heap[o]+=(1-f)*(1-h);heap[o+1]+=f*(1-h);heap[o+GRID]+=(1-f)*h;heap[o+GRID+1]+=f*h}
   // Smooth it a little, more while there are few places to show
   const soft=new Float32Array(GRID*GRID),times=have<2000?4:have<8000?3:2;for(let t=0;t<times;t++){for(const [step,a,b] of [[1,heap,soft],[GRID,soft,heap]])for(let o=GRID;o<GRID*GRID-GRID;o++)b[o]=(a[o-step]+2*a[o]+a[o+step])/4}
   let most=0;for(const v of heap)if(v>most)most=v;const P=picture.data;for(let o=0;o<GRID*GRID;o++){const u=(heap[o]/most)**.62,q=4*o;P[q]=30+200*u**3;P[q+1]=190+60*u;P[q+2]=180+65*u;P[q+3]=230*u}
   pen.putImageData(picture,0,0);const L=S*wideness;g.save();g.globalAlpha=Math.min(1,have/600);g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(layer,W/2-L/2,H/2-L/2,L,L);g.restore()
  }
  /** How far out the picture should reach */
  const span=()=>clamp(Math.max(.32,(quantum?.mean??0)*3,Math.max(0,...far.slice(-150).map(q=>q[1]))*1.12,wide&&world.time<6?.9:0),.32,1.6);
  function stage(){
   const [g,W,H]=fit($("AtomStage")),w=world,[X,Y,Z]=turn();box=[W,H];const sky=g.createLinearGradient(0,0,0,H);sky.addColorStop(0,"#050f1a");sky.addColorStop(1,"#0b2033");g.fillStyle=sky;g.fillRect(0,0,W,H);
   half+=(span()-half)*(playing?.05:1);S=Math.min(W,H)/(2*half);
   const see=p=>[W/2+S*dot(X,p),H/2-S*dot(Y,p)],c=[W/2,H/2],e=see([w.x,w.y,w.z]),front=dot(Z,[w.x,w.y,w.z])>0;
   if($("AtomPairs").checked){
    // Pairs on the flat plane through the nucleus that faces you
    const gap=Math.max(24,W/30),nx=Math.ceil(W/gap/2),ny=Math.ceil(H/gap/2);g.lineCap="round";g.lineWidth=2.4;
    for(let i=-nx;i<=nx;i++)for(let j=-ny;j<=ny;j++){const u=i*gap/S,v=j*gap/S,p=w.still(...[0,1,2].map(q=>u*X[q]+v*Y[q])),a=-dot(X,p),b=dot(Y,p),size=Math.hypot(...p);if(size<1e-9)continue;const on=Math.min(1,(size/3)**.5),k=gap*.4*(.45+.55*on)/size,x=c[0]+i*gap,y=c[1]-j*gap;g.globalAlpha=.12+.5*on;
     for(const [s,color] of [[1,"#ff8f7d"],[-1,"#7fc4ff"]]){g.strokeStyle=color;g.beginPath();g.moveTo(x,y);g.lineTo(x+s*a*k,y+s*b*k);g.stroke()}}g.globalAlpha=1;g.lineCap="butt"}
   blur(g,...c,"255,110,85",.3);blur(g,...e,"110,175,255",.3);if($("AtomCloud").checked)cloud(g,W,H,[X,Y]);
   if($("AtomRings").checked&&quantum){const m=mean();if(m!==null&&enough()){g.strokeStyle="#4ddac8";g.lineWidth=2.4;g.beginPath();g.arc(...c,S*m,0,7);g.stroke()}g.strokeStyle="#c3a6ff";g.lineWidth=2;g.setLineDash([6,5]);g.beginPath();g.arc(...c,S*quantum.mean,0,7);g.stroke();g.setLineDash([])}
   if(front)sign(g,...c,true,9);const p=path.slice(-450).map(see);for(let k=0;k<p.length-1;k+=30)line(g,p.slice(k,k+31),`rgba(255,233,176,${.08+.8*((k+1+450-p.length)/450)**2})`,1.7);
   sign(g,...e,false,11);if(!front)sign(g,...c,true,9);
   line(g,[[16,H-16],[16+S/10,H-16]],"#bcd1df",2);g.fillStyle="#bcd1df";g.font="11px system-ui,sans-serif";g.textAlign="left";g.fillText("0.1 λ₀",22+S/10,H-12);
   if(gone()){g.fillStyle="#081928e0";g.fillRect(W/2-130,14,260,36);g.fillStyle="#ffb36f";g.textAlign="center";g.font="600 15px system-ui,sans-serif";g.fillText("It got away after "+num(w.time,0)+" T₀",W/2,37)}
  }

  // --- What it says ------------------------------------------------------------------------------
  function say(){
   const w=world,q=light(),late=far.slice(-80),low=late.length>70&&late.reduce((s,v)=>s+v[1],0)/late.length<.05,m=mean(),thrown=w.thrown&&!changed;
   if(gone())return `The random light has knocked it right out of the atom: it is more than ${OUT} λ₀ away. Turn the light down to try again.`;
   if(!w.time)return playing?"Here it goes.":wide?"Press Play to throw the electron round the nucleus.":"Press Play to let the electron go.";
   if(!q){
    if(thrown&&w.time<2)return "We hold it up and push it sideways for 2 T₀, until it is just fast enough to go round.";
    if(low)return thrown&&fell?`It has fallen in, after about ${fell===1?"one turn":fell+" turns"}. Going round made light, and the light took its energy away.`:"It has fallen in. With no random light nothing stirs it up again.";
    return thrown?"It is going round. As it goes it turns the pairs back and forth, and that sends light away.":"With no random light, it swings to and fro and loses energy as light."}
   if(w.time<from)return "We wait 25 T₀ before we start the average, so that the start doesn’t count.";
   if(m===null||!enough())return "Random light jolts it about, and the nucleus pulls it back. Each place it has been is added to the cloud, so give it time to fill in.";
   const off=m/quantum.mean-1;return "It doesn’t settle, and it hasn’t fallen in. So far the cloud is "+(Math.abs(off)<.05?"within 5% of the size that quantum mechanics gives.":`${pct(Math.abs(off),0)} ${off>0?"wider":"narrower"} than quantum mechanics gives.`)
  }
  const curve=()=>[[0,0],...Array.from(quantum.chance,(v,i)=>[(i+1)*quantum.step,v/quantum.step])],size=v=>num(v,v<.0995?3:2)+" λ₀";
  const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)},dots=(g,q,color,r=4,open=false)=>{g.fillStyle=g.strokeStyle=color;g.lineWidth=2;for(const [x,y] of q){g.beginPath();g.arc(x,y,r,0,7);g[open?"stroke":"fill"]()}};
  function readings(){
   const m=mean();$("AtomMeanOf").textContent=gone()?"Where is it?":m===null?"Distance from the nucleus":"Average distance from the nucleus";
   $("AtomMean").textContent=gone()?"Gone":size(m??world.far);$("AtomQuantum").textContent=quantum?`Quantum mechanics says ${size(quantum.mean)} for this pull and inertia.`:"With no random light there is no cloud to compare.";
   $("AtomClock").textContent=num(world.time,0)+" T₀";const words=say();if($("AtomSay").textContent!==words)$("AtomSay").textContent=words;
   {const [g,W,H]=fit($("AtomFar")),end=Math.max(40,world.time),t0=end-40,shown=far.filter(q=>q[0]>=t0),top=[.3,.6,1.2,2.4].find(v=>v>=1.05*Math.max(...shown.map(q=>q[1])))??2.4,a=axes(g,W,H,{x0:t0,x1:end,y0:0,y1:top,yt:[0,1,2,3].map(i=>i*top/3),yf:v=>num(v,1),xt:Array.from({length:5},(_,i)=>Math.ceil(t0/10)*10+10*i).filter(t=>t<=end),xf:v=>num(v,0),xl:"Time · T₀"});
    if(quantum)line(g,[[a.x(t0),a.y(quantum.mean)],[a.x(end),a.y(quantum.mean)]],css("--lilac"),1.6,[5,4]);line(g,shown.map(q=>[a.x(q[0]),a.y(Math.min(top,q[1]))]),css("--sea"),1.8);tag(g,"distance from the nucleus · λ₀",a.right-4,a.T+12,css("--sub"))}
   $("AtomSpread").style.visibility=quantum?"visible":"hidden";$("AtomShort").disabled=!light();if(!quantum)return;
   const [g,W,H]=fit($("AtomSpread")),full=clamp(quantum.mean*3,.12,FAR),q=curve(),high=Math.max(...q.map(v=>v[1])),a=axes(g,W,H,{x0:0,x1:full,y0:0,y1:1.4,yt:[],yf:v=>v,xt:[0,.05,.1,.2,.3,.4].filter(v=>v<=full&&(v!==.05||full<.2)),xf:v=>String(v),xl:"Distance from the nucleus · λ₀"});
   if(count>8){g.save();g.beginPath();g.rect(a.x(0),0,a.right-a.x(0),a.bottom);g.clip();g.fillStyle=css("--sea");g.globalAlpha=.55;const h=FAR/BINS;for(let i=0;i<BINS;i++){const v=spread[i]/count/h/high;g.fillRect(a.x(i*h)+.5,a.y(v),a.x(h)-a.x(0)-1,a.bottom-a.y(v))}g.restore()}
   line(g,q.filter(v=>v[0]<=full).map(([x,y])=>[a.x(x),a.y(y/high)]),css("--lilac"),2.4);tag(g,"how often it is at each distance",a.right-4,a.T+12,css("--sub"))
  }
  function sizeChart(){
   const top=.4,[g,W,H]=fit($("AtomSize")),a=axes(g,W,H,{x0:0,x1:.0105,y0:0,y1:top,yt:[0,.1,.2,.3,.4],yf:v=>num(v,1)+" λ₀",xt:[0,.002,.004,.006,.008,.01],xl:"Size of the quantum in the random light"}),at=(k,q)=>[a.x(q),a.y(Math.min(top,D.runs[k+q].mean))],stay=k=>q=>D.runs[k+q].gone<D.runs[k+q].atoms/4;
   line(g,[0,...D.amounts].map((q,i)=>[a.x(q),a.y(i?D.quantum[i-1]:0)]),css("--lilac"),2.4);
   for(const [k,color] of [["pull/light/","--sea"],["any/light/","--amber"]]){dots(g,D.amounts.filter(stay(k)).map(q=>at(k,q)),css(color),4.6);for(const q of D.amounts.filter(q=>!stay(k)(q))){const x=a.x(q),y=a.y(top)+10;line(g,[[x-4,y+4],[x,y-4],[x+4,y+4]],css(color),2.2)}}
   dots(g,D.weak.filter(stay("pull/all/")).map(q=>at("pull/all/",q)),css("--sea"),4.6,true);
   const lost=D.amounts.find(q=>!stay("pull/light/")(q));if(lost)tag(g,"most get away",a.x(lost)-9,a.y(top)+15,css("--sea"));tag(g,"quantum mechanics",a.right-2,a.y(D.quantum.at(-1))-26,css("--lilac"));tag(g,"any way, by chance",a.right-2,a.y(.1),css("--amber"));tag(g,"● the way the pairs pull",a.x(.0002),a.y(.29),css("--sea"),"left");tag(g,"○ the same, with every wave let in",a.x(.0002),a.y(.25),css("--sea"),"left");
   const m=mean();if(m!==null&&light()&&charge()===O.nucleus&&(short()===O.short||!short())&&enough()){const x=a.x(light()),y=a.y(Math.min(top,m));g.strokeStyle=css("--ink");g.lineWidth=2.4;line(g,[[x-9,y],[x,y-9],[x+9,y],[x,y+9],[x-9,y]],css("--ink"),2.2)}
  }
  function charts(){
   sizeChart();
   {const [g,W,H]=fit($("AtomFall")),a=axes(g,W,H,{x0:0,x1:40,y0:0,y1:1,yt:[0,.2,.4,.6,.8,1],yf:v=>num(v,1)+" λ₀",xt:[0,10,20,30,40],xl:"Time · T₀"});for(const [k,color,w] of [["box","--blue",1.8],["any","--amber",1.8],["","--sea",2.6]])line(g,D.falls[k].filter(q=>q[0]<=40).map(([t,r])=>[a.x(t),a.y(Math.min(1,r))]),css(color),w);
    tag(g,"distance from the nucleus",a.right-4,a.T+12,css("--sub"));tag(g,"the way the pairs pull",a.x(21),a.y(.62),css("--sea"),"left");tag(g,"the same, in a bigger box",a.x(21),a.y(.62)+17,css("--blue"),"left");tag(g,"any way, by chance",a.x(21),a.y(.62)+34,css("--amber"),"left")}
   {const [g,W,H]=fit($("AtomFree")),a=axes(g,W,H,{x0:0,x1:76,y0:0,y1:10.5,yt:[0,2,4,6,8,10],yf:v=>num(v,0)+" λ₀",xt:[0,15,30,45,60],xl:"Time · T₀"}),draw=(path,color,w)=>{const p=path.map(([t,r])=>[a.x(t),a.y(Math.max(0,r))]);line(g,p,color,w);return p.at(-1)[1]};g.fillStyle="#7dffb038";g.fillRect(a.x(0),a.T,a.x(2)-a.x(0),a.bottom-a.T);tag(g,"pushed",a.x(2)+5,a.T+13,css("--sub"),"left");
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
  function stand(q,{rule="pull",thrown=false,pace="10",every=false}={}){$("AtomLight").value=LIGHT.indexOf(q);$("AtomRule").value=rule;$("AtomNucleus").value=O.nucleus;$("AtomWait").value=O.wait;$("AtomShort").value=every?0:O.short;$("AtomPace").value=pace;go({thrown})}
  function setup(){
   for(const k of ["AtomLight","AtomRule","AtomWait","AtomShort"])$(k).oninput=change;$("AtomNucleus").onchange=()=>{begin();draw()};for(const k of ["AtomPairs","AtomCloud","AtomRings"])$(k).onchange=()=>stage();
   const c=$("AtomStage");c.onpointerdown=e=>{if(e.button)return;drag=[e.clientX,e.clientY,yaw,pitch,false];c.setPointerCapture(e.pointerId)};
   c.onpointermove=e=>{if(!drag)return;const x=e.clientX-drag[0],y=e.clientY-drag[1];if(!drag[4]&&Math.hypot(x,y)<6)return;drag[4]=grabbed=true;yaw=drag[2]-x*.008;pitch=clamp(drag[3]+y*.008,-1.5,1.5);if(!playing)stage()};
   c.onpointercancel=()=>{drag=null};c.onpointerup=e=>{const moved=drag?.[4];if(!drag)return;drag=null;if(moved)return;const r=c.getBoundingClientRect(),u=clamp((e.clientX-r.left-box[0]/2)/S,-1,1),v=clamp((box[1]/2-e.clientY+r.top)/S,-1,1),[X,Y]=turn();go({at:[0,1,2].map(q=>u*X[q]+v*Y[q])})};
   for(const [k,f] of [["Fall",()=>stand(0,{thrown:true})],["Some",()=>stand(O.quantum,{pace:"50"})],["Much",()=>stand(.01,{pace:"10"})],["Every",()=>{stand(.0005,{pace:"50",every:true});look()}],["Any",()=>{stand(O.quantum,{rule:"any",pace:"50"});look()}]])$("Atom"+k+"Show").onclick=f;
   controls();words()
  }
  function words(){
   const R=D.runs,row=(label,k)=>fill("AtomRows",[label,size(R["pull/"+k].quantum),...["pull/","any/"].map(rule=>{const q=R[rule+k];return q.gone===q.atoms?"all got away":size(q.mean)+(q.gone?` (${q.gone} of ${q.atoms} got away)`:"")})]),off=k=>R[k].mean/R[k].quantum,near=(z,s)=>D.spring.find(q=>q[0]===z)[1].find(q=>q[0]===s)[1],few=D.amounts.filter(q=>q<=O.quantum),worst=k=>Math.max(...few.map(q=>Math.abs(off(k+q)-1)));
   $("AtomHonest").textContent=`Worked out in your browser as you watch, in a box ${num(O.box,0)} λ₀ wide. The electron and the nucleus are soft blurs ${num(O.width,2)} λ₀ wide, and the discs mark their middles. The electron has no mass put in: its inertia comes from the pairs it has to turn, as in “Push a charge”. It moves in jumps, each just long enough that the energy stays the same. Light fades slowly, as if far-off matter soaked it up. The pairs drawn are on the flat plane through the nucleus that faces you. We don’t draw the random light. With a quantum of ${O.quantum} it is about a ninth as strong as the electron’s own field nearby. The pairs line up only a little here, so light goes through light without a trace.`;
   $("AtomFallSay").textContent="It falls in. We push it sideways until it is just fast enough to go round, 0.6 λ₀ out. It swings out a little, goes round about twice, shedding light, and drops to the nucleus. In a bigger box, where light also fades more slowly, it takes a little longer. If chance picks which way it jumps, it falls sooner.";
   $("AtomSizeSay").textContent=`The stronger the random light, the bigger the cloud. We gave each wave half a quantum, as Max Planck did, and tried quanta of different sizes. Up to ${O.quantum}, and with the shortest waves left out, the cloud is within ${num(Math.ceil(100*worst("pull/light/")),0)}% of the size that quantum mechanics gives. Stronger light than that makes it bigger still, and then electrons start to get away. The diamond marks the one you’re watching.`;
   $("AtomSpringSay").textContent=`Don’t read too much into how close that is. It depends on which waves we let in. Near its middle, a blurred nucleus pulls like a spring: harder the further out the electron is. For a spring and weak light we can work out our answer exactly. Leave out waves shorter than about ${num(O.short,2)} λ₀, as here, and the cloud is ${num(near(O.nucleus,O.short),2)} times quantum mechanics’ size. We chose that knowing it comes close, so the match isn’t a prediction. Leave out those under 2 λ₀ and it is ${num(near(O.nucleus,2),2)} times, and with every wave let in ${num(near(O.nucleus,0),2)}. Nor would one choice suit every nucleus: for one of half the electron’s charge, letting every wave in gives ${num(near(.5,0),2)}, and for the weakest we tried ${num(near(.06,0),2)}. The button lets every wave in, and turns the light down to 0.0005, because any stronger soon knocks the electron out.`;
   const far=t=>num(D.free.any.find(q=>q[0]===t)[1].at(-1)[1],1),often=D.free.any.at(-1)[0];
   $("AtomRuleSay").textContent=`In Fleming’s picture a pair’s electron takes over, and nothing says that pair must lie the way the electron is being pulled. So we also let chance pick the direction of each jump. It then goes as far that way as keeps the energy the same. Near a nucleus it still makes a cloud, ${pct(1-R["any/light/"+O.quantum].mean/R["pull/light/"+O.quantum].mean,0)} smaller than the other one.`;
   $("AtomFreeSay").textContent=`Now push such an electron with no nucleus near. If it jumps every ${O.wait} T₀ it soon stops, ${far(O.wait)} λ₀ away. But each time we halve the wait it gets about twice as far, and at every ${often} T₀ it goes ${far(often)} λ₀. One that goes the way it is pulled gets ${num(D.free.pull[0][1].at(-1)[1],0)} λ₀ however often it jumps. So if jumps come often enough, it may not matter which way each one goes. We can’t say for sure: at our shortest wait the two are still far apart.`;
   $("AtomMassSay").textContent=`The comparison with quantum mechanics isn’t exact either. That treats the electron as having one fixed mass, so we use its inertia when pushed slowly. But the pairs take time to turn. Shaken as fast as it swings in this nucleus, the electron has ${pct(D.heavier[1]-1,0)} more inertia, which by itself would change the size by about ${pct(1-D.heavier[1]**-.25,0)}.`;
   for(const [k,label] of D.checks)row(k?label:"Our usual atom",k?"check/"+k:"light/"+O.quantum);for(const z of D.nuclei)row(`Nucleus with ${z} of the electron’s charge`,"nucleus/"+z);for(const t of D.waits)row(`A jump every ${t} T₀`,"wait/"+t);for(const q of D.weak)row(`Every wave let in, and a quantum of ${q}`,"all/"+q);
   $("AtomChecksSay").textContent="If the electron goes the way it is pulled, hardly at all on the box, how fast light fades, or where it starts. It does depend on the shortest waves we let in, and on how often it jumps if that is less than a few times in each T₀. If chance picks the way, how often it jumps matters more.";
  }
  function show(part){if(part==="fall")stand(0,{thrown:true});else if(part==="much")stand(.01);else if(part==="any")stand(O.quantum,{rule:"any",pace:"50"});else stand(O.quantum,{pace:"50"})}
  return {draw,tick,start,setup,show}
 })();
