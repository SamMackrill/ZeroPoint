 // --- Why doesn't the electron fall into the nucleus? One electron among weakly lined-up pairs in 3D, worked out here as you watch -----
 const atomData=/*ATOM*/;
 const atom=(()=>{
  const TAU=2*Math.PI,LIGHT=[0,.0005,.001,.0015,.002,.003,.004,.005,.006,.01],KEEP=24000,GRID=150,BINS=50,FAR=.5,OUT=2,WAIT=25,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
  const D=atomData,O=D.ours,been=new Float32Array(3*KEEP),heap=new Float32Array(GRID*GRID),layer=document.createElement("canvas");layer.width=layer.height=GRID;const pen=layer.getContext("2d"),picture=pen.createImageData(GRID,GRID);
  let world=null,quantum=null,owed=0,from=0,path=[],far=[],spread=null,sum=0,count=0,half=.4,turned=0,fell=null,way=0,changed=false,wide=false,S=1,box=[0,0],yaw=.6,pitch=.95,grabbed=false,drag=null;
  const light=()=>LIGHT[+$("AtomLight").value],any=()=>$("AtomRule").value==="any",charge=()=>+$("AtomNucleus").value,short=()=>+$("AtomShort").value,gone=()=>world&&world.far>OUT;
  /** Starts counting again from this time on */
  function recount(t){from=t;spread=new Float64Array(BINS+1);sum=count=0}
  function begin({at=[O.start,0,0],thrown=false}={}){
   if(!world||world.nucleus!==charge())world=new AtomWorld({nucleus:charge(),quantum:light(),short:short()});world.any=any();world.pick(short());world.light(light());
   quantum=world.quantum?world.quantumCloud():null;if(thrown)at=[.6,0,0];world.put(...at,thrown?world.roundSpeed(.6):0);wide=thrown||world.far>.4;owed=0;path=[[...at]];far=[[0,world.far]];turned=0;fell=null;way=Math.atan2(at[1],at[0]);changed=false;recount(0)
  }
  /** Something about the random light or the jumps has been changed while it runs. The waves take a while to follow, so wait before counting. */
  function change(){
   controls();if(!world||gone()||!world.time){begin();if(!playing)draw();return}
   world.any=any();if(world.short!==short())world.pick(short());world.light(light());quantum=light()?world.quantumCloud():null;changed=true;recount(world.time+WAIT);if(!playing)draw()
  }
  function note(){
   const w=world,n=w.count,a=Math.atan2(w.y,w.x);turned+=Math.atan2(Math.sin(a-way),Math.cos(a-way));way=a;if(fell===null&&w.time>2&&w.far<.05)fell=Math.max(1,Math.round(Math.abs(turned)/TAU));
   path.push([w.x,w.y,w.z]);if(path.length>700)path.splice(0,200);if(n%5)return;far.push([w.time,w.far]);if(far.length>900)far.splice(0,200);
   if(w.time<from)return;const o=3*(count%KEEP);been[o]=w.x;been[o+1]=w.y;been[o+2]=w.z;sum+=w.far;count++;spread[Math.min(BINS,Math.floor(w.far/FAR*BINS))]++
  }
  const mean=()=>quantum&&count>50?sum/count:null;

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
  function stage(){
   const [g,W,H]=fit($("AtomStage")),w=world,[X,Y,Z]=turn();box=[W,H];const sky=g.createLinearGradient(0,0,0,H);sky.addColorStop(0,"#050f1a");sky.addColorStop(1,"#0b2033");g.fillStyle=sky;g.fillRect(0,0,W,H);
   const near=Math.max(0,...far.slice(-150).map(q=>q[1])),to=clamp(Math.max(.32,(quantum?.mean??0)*3,near*1.12,wide&&w.time<6?.72:0),.32,1.6);half+=(to-half)*(playing?.05:1);S=Math.min(W,H)/(2*half);
   const see=p=>[W/2+S*dot(X,p),H/2-S*dot(Y,p)],c=[W/2,H/2],e=see([w.x,w.y,w.z]),front=dot(Z,[w.x,w.y,w.z])>0;
   if($("AtomPairs").checked){
    // Pairs on the flat plane through the nucleus that faces you
    const gap=Math.max(24,W/30),nx=Math.ceil(W/gap/2),ny=Math.ceil(H/gap/2);g.lineCap="round";g.lineWidth=2.4;
    for(let i=-nx;i<=nx;i++)for(let j=-ny;j<=ny;j++){const u=i*gap/S,v=j*gap/S,p=w.still(...[0,1,2].map(q=>u*X[q]+v*Y[q])),a=-dot(X,p),b=dot(Y,p),size=Math.hypot(...p);if(size<1e-9)continue;const on=Math.min(1,(size/3)**.5),k=gap*.4*(.45+.55*on)/size,x=c[0]+i*gap,y=c[1]-j*gap;g.globalAlpha=.12+.5*on;
     for(const [s,color] of [[1,"#ff8f7d"],[-1,"#7fc4ff"]]){g.strokeStyle=color;g.beginPath();g.moveTo(x,y);g.lineTo(x+s*a*k,y+s*b*k);g.stroke()}}g.globalAlpha=1;g.lineCap="butt"}
   blur(g,...c,"255,110,85",.3);blur(g,...e,"110,175,255",.3);if($("AtomCloud").checked)cloud(g,W,H,[X,Y]);
   if($("AtomRings").checked&&quantum){const m=mean();g.strokeStyle="#c3a6ff";g.lineWidth=2;g.setLineDash([6,5]);g.beginPath();g.arc(...c,S*quantum.mean,0,7);g.stroke();g.setLineDash([]);if(m!==null&&count>500){g.strokeStyle="#4ddac8";g.lineWidth=2.4;g.beginPath();g.arc(...c,S*m,0,7);g.stroke()}}
   if(front)sign(g,...c,true,9);const p=path.slice(-450).map(see);for(let k=0;k<p.length-1;k+=30)line(g,p.slice(k,k+31),`rgba(255,233,176,${.08+.8*((k+1+450-p.length)/450)**2})`,1.7);
   sign(g,...e,false,11);if(!front)sign(g,...c,true,9);
   line(g,[[16,H-16],[16+S/10,H-16]],"#bcd1df",2);g.fillStyle="#bcd1df";g.font="11px system-ui,sans-serif";g.textAlign="left";g.fillText("0.1 λ₀",22+S/10,H-12);
   if(gone()){g.fillStyle="#081928e0";g.fillRect(W/2-130,14,260,36);g.fillStyle="#ffb36f";g.textAlign="center";g.font="600 15px system-ui,sans-serif";g.fillText("It got away after "+num(w.time,0)+" T₀",W/2,37)}
  }

  // --- What it says ------------------------------------------------------------------------------
  function say(){
   const w=world,q=light(),late=far.slice(-80),low=late.length>70&&late.reduce((s,v)=>s+v[1],0)/late.length<.05,m=mean(),thrown=w.thrown&&!changed;
   if(gone())return "The random light has knocked it right out of the atom. Turn the light down, or start again.";
   if(!w.time)return wide?"Press Play to throw the electron round the nucleus.":"Press Play to let the electron go.";
   if(!q){
    if(thrown&&w.time<2)return "Something holds it up while it gets going, just fast enough to go round.";
    if(low)return thrown&&fell?`It has fallen in, after about ${fell===1?"one turn":fell+" turns"}. Going round made light, and the light took its energy away.`:"It has fallen in. With no random light nothing stirs it up again.";
    return thrown?"It is going round. As it goes it turns the pairs back and forth, and that sends light away.":"With no random light, it swings to and fro and loses energy as light."}
   if(w.time<from)return "The new random light is still spreading through the pairs. We start counting when it has.";
   if(m===null||count<2500)return "Random light jolts it about, and the nucleus pulls it back. Each place it has been is added to the cloud, so give it time to fill in.";
   const off=m/quantum.mean-1;return Math.abs(off)<.05?"It never settles and it never falls in. So far the cloud is as wide as quantum mechanics says, to within 5%.":`It never settles and it never falls in. So far the cloud is ${pct(Math.abs(off),0)} ${off>0?"wider":"narrower"} than quantum mechanics says.`
  }
  const curve=()=>[[0,0],...Array.from(quantum.chance,(v,i)=>[(i+1)*quantum.step,v/quantum.step])],size=v=>num(v,v<.0995?3:2)+" λ₀";
  const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)},dots=(g,q,color,r=4,open=false)=>{g.fillStyle=g.strokeStyle=color;g.lineWidth=2;for(const [x,y] of q){g.beginPath();g.arc(x,y,r,0,7);g[open?"stroke":"fill"]()}};
  function readings(){
   const m=mean();$("AtomMeanOf").textContent=m===null?"How far off now":"How far off, on average";
   $("AtomMean").textContent=gone()?"Gone":size(m??world.far);$("AtomQuantum").textContent=quantum?`Quantum mechanics says ${size(quantum.mean)} for this pull and mass.`:"With no random light there is no cloud to compare.";
   $("AtomClock").textContent=num(world.time,0)+" T₀";const words=say();if($("AtomSay").textContent!==words)$("AtomSay").textContent=words;
   {const [g,W,H]=fit($("AtomFar")),end=Math.max(40,world.time),t0=end-40,shown=far.filter(q=>q[0]>=t0),top=[.3,.6,1.2,2.4].find(v=>v>=1.05*Math.max(...shown.map(q=>q[1])))??2.4,a=axes(g,W,H,{x0:t0,x1:end,y0:0,y1:top,yt:[0,1,2,3].map(i=>i*top/3),yf:v=>num(v,1),xt:Array.from({length:5},(_,i)=>Math.ceil(t0/10)*10+10*i).filter(t=>t<=end),xf:v=>num(v,0),xl:"Time · T₀"});
    if(quantum)line(g,[[a.x(t0),a.y(quantum.mean)],[a.x(end),a.y(quantum.mean)]],css("--lilac"),1.6,[5,4]);line(g,shown.map(q=>[a.x(q[0]),a.y(Math.min(top,q[1]))]),css("--sea"),1.8);tag(g,"distance from the nucleus · λ₀",a.right-4,a.T+12,css("--sub"))}
   $("AtomSpread").hidden=!quantum;if(!quantum)return;
   const [g,W,H]=fit($("AtomSpread")),full=clamp(quantum.mean*3,.12,FAR),q=curve(),high=Math.max(...q.map(v=>v[1])),a=axes(g,W,H,{x0:0,x1:full,y0:0,y1:1.4,yt:[],yf:v=>v,xt:[0,.05,.1,.2,.3,.4].filter(v=>v<=full&&(v!==.05||full<.2)),xf:v=>String(v),xl:"Distance from the nucleus · λ₀"});
   if(count>50){g.save();g.beginPath();g.rect(a.x(0),0,a.right-a.x(0),a.bottom);g.clip();g.fillStyle=css("--sea");g.globalAlpha=.55;const h=FAR/BINS;for(let i=0;i<BINS;i++){const v=spread[i]/count/h/high;g.fillRect(a.x(i*h)+.5,a.y(v),a.x(h)-a.x(0)-1,a.bottom-a.y(v))}g.restore()}
   line(g,q.filter(v=>v[0]<=full).map(([x,y])=>[a.x(x),a.y(y/high)]),css("--lilac"),2.4);tag(g,"how often it is at each distance",a.right-4,a.T+12,css("--sub"))
  }
  function sizeChart(){
   const top=.4,[g,W,H]=fit($("AtomSize")),a=axes(g,W,H,{x0:0,x1:.0105,y0:0,y1:top,yt:[0,.1,.2,.3,.4],yf:v=>num(v,1)+" λ₀",xt:[0,.002,.004,.006,.008,.01],xl:"Size of the quantum in the random light"}),at=(k,q)=>[a.x(q),a.y(Math.min(top,D.runs[k+q].mean))],stay=k=>q=>D.runs[k+q].gone<D.runs[k+q].atoms/4;
   line(g,[0,...D.amounts].map((q,i)=>[a.x(q),a.y(i?D.quantum[i-1]:0)]),css("--lilac"),2.4);
   for(const [k,color] of [["pull/light/","--sea"],["any/light/","--amber"]]){dots(g,D.amounts.filter(stay(k)).map(q=>at(k,q)),css(color),4.6);for(const q of D.amounts.filter(q=>!stay(k)(q))){const x=a.x(q),y=a.y(top)+10;line(g,[[x-4,y+4],[x,y-4],[x+4,y+4]],css(color),2.2)}}
   dots(g,D.weak.filter(stay("pull/all/")).map(q=>at("pull/all/",q)),css("--sea"),4.6,true);
   const lost=D.amounts.find(q=>!stay("pull/light/")(q));if(lost)tag(g,"electrons get away",a.x(lost)+9,a.y(top)+14,css("--sea"),"left");tag(g,"quantum mechanics",a.right-2,a.y(D.quantum.at(-1))-26,css("--lilac"));tag(g,"any way, by chance",a.right-2,a.y(.1),css("--amber"));tag(g,"○ every wave let in",a.x(.0002),a.y(.205),css("--sea"),"left");
   const m=mean();if(m!==null&&light()&&charge()===O.nucleus&&count>500){g.strokeStyle=css("--ink");g.lineWidth=2.4;g.beginPath();g.arc(a.x(light()),a.y(Math.min(top,m)),8,0,7);g.stroke()}
  }
  function charts(){
   sizeChart();
   {const [g,W,H]=fit($("AtomFall")),a=axes(g,W,H,{x0:0,x1:40,y0:0,y1:1,yt:[0,.2,.4,.6,.8,1],yf:v=>num(v,1)+" λ₀",xt:[0,10,20,30,40],xl:"Time · T₀"});for(const [k,color,w] of [["box","--blue",1.8],["any","--amber",1.8],["","--sea",2.6]])line(g,D.falls[k].filter(q=>q[0]<=40).map(([t,r])=>[a.x(t),a.y(Math.min(1,r))]),css(color),w);
    tag(g,"the way the pairs pull",a.x(21),a.y(.62),css("--sea"),"left");tag(g,"the same, in a bigger box",a.x(21),a.y(.62)+17,css("--blue"),"left");tag(g,"any way, by chance",a.x(21),a.y(.62)+34,css("--amber"),"left")}
   {const [g,W,H]=fit($("AtomFree")),end=30,a=axes(g,W,H,{x0:0,x1:end,y0:0,y1:6,yt:[0,1,2,3,4,5,6],yf:v=>num(v,0)+" λ₀",xt:[0,10,20,30],xl:"Time · T₀"});g.fillStyle="#7dffb038";g.fillRect(a.x(0),a.T,a.x(2)-a.x(0),a.bottom-a.T);tag(g,"pushed",a.x(2)+5,a.T+13,css("--sub"),"left");
    for(const [k,color,name] of [["pull","--sea","the way the pairs pull"],["any","--amber","any way, by chance"]]){const p=D.free[k].filter(q=>q[0]<=end).map(([t,r])=>[a.x(t),a.y(Math.min(6,r))]);line(g,p,css(color),2.6);tag(g,name,k==="any"?a.right-4:a.x(24),p[k==="any"?p.length-1:Math.floor(p.length*.8)][1]-12,css(color))}}
  }
  function controls(){const q=light(),s=q?String(q):"none";$("AtomLightOut").textContent=s;$("AtomLight").setAttribute("aria-valuetext",q?"a quantum of "+s:s)}
  function draw(){if(!world)begin();stage();readings();charts()}
  function tick(dt){
   if(!world)begin();if(gone())return false;if(!grabbed)yaw+=dt*.12;owed+=dt*+$("AtomPace").value;const start=performance.now();while(owed>0&&!gone()){world.advance();note();owed-=world.step;if(performance.now()-start>13)break}
   owed=Math.min(owed,.5);stage();readings();sizeChart();return !gone()
  }
  function start(){if(!world||gone())begin()}
  const look=()=>$("AtomStage").scrollIntoView({block:"center",behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"}),go=q=>{controls();begin(q);if(!playing)toggle();else draw()};
  function stand(q,{rule="pull",thrown=false,pace="10",every=false}={}){$("AtomLight").value=LIGHT.indexOf(q);$("AtomRule").value=rule;$("AtomNucleus").value=O.nucleus;$("AtomShort").value=every?0:O.short;$("AtomPace").value=pace;go({thrown})}
  function setup(){
   $("AtomThrow").onclick=()=>go({thrown:true});$("AtomDrop").onclick=()=>go();for(const k of ["AtomLight","AtomRule","AtomShort"])$(k).oninput=change;$("AtomNucleus").onchange=()=>{begin();draw()};for(const k of ["AtomPairs","AtomCloud","AtomRings"])$(k).onchange=()=>stage();
   const c=$("AtomStage");c.onpointerdown=e=>{if(e.button)return;drag=[e.clientX,e.clientY,yaw,pitch,false];c.setPointerCapture(e.pointerId)};
   c.onpointermove=e=>{if(!drag)return;const x=e.clientX-drag[0],y=e.clientY-drag[1];if(!drag[4]&&Math.hypot(x,y)<6)return;drag[4]=grabbed=true;yaw=drag[2]-x*.008;pitch=clamp(drag[3]+y*.008,-1.5,1.5);if(!playing)stage()};
   c.onpointercancel=()=>{drag=null};c.onpointerup=e=>{const moved=drag?.[4];if(!drag)return;drag=null;if(moved)return;const r=c.getBoundingClientRect(),u=clamp((e.clientX-r.left-box[0]/2)/S,-1,1),v=clamp((box[1]/2-e.clientY+r.top)/S,-1,1),[X,Y]=turn();go({at:[0,1,2].map(q=>u*X[q]+v*Y[q])})};
   for(const [k,f] of [["Fall",()=>stand(0,{thrown:true})],["Some",()=>stand(O.quantum,{pace:"50"})],["Much",()=>stand(.01,{pace:"50"})],["Every",()=>stand(.0005,{pace:"50",every:true})],["Any",()=>stand(O.quantum,{rule:"any",pace:"50"})]])$("Atom"+k+"Show").onclick=()=>{f();look()};
   controls();words()
  }
  function words(){
   const R=D.runs,row=(label,k)=>fill("AtomRows",[label,size(R["pull/"+k].quantum),...["pull/","any/"].map(rule=>{const q=R[rule+k];return q.gone===q.atoms?"all got away":size(q.mean)+(q.gone?` (${q.gone} of ${q.atoms} got away)`:"")})]),off=k=>R[k].mean/R[k].quantum,near=(z,s)=>D.spring.find(q=>q[0]===z)[1].find(q=>q[0]===s)[1],few=D.amounts.filter(q=>q<=O.quantum),worst=k=>Math.max(...few.map(q=>Math.abs(off(k+q)-1)));
   $("AtomHonest").textContent=`Worked out in your browser as you watch, in a box ${num(O.box,0)} λ₀ wide. The electron and the nucleus are soft blurs ${num(O.width,2)} λ₀ wide, and the discs mark their middles. The pairs drawn are on the flat plane through the nucleus that faces you, and we leave out the random light. With a quantum of 0.002 it is about a ninth as strong as the electron’s own field nearby. Here the pairs line up only a little, so light doesn’t act on light. The electron jumps every ${num(O.wait,2)} T₀. Its mass isn’t put in. It comes from the pairs it has to turn, as in “Push a charge”. Quantum mechanics is worked out for the same pull, that mass and the same size of quantum.`;
   $("AtomFallSay").textContent="It falls in. We throw it just fast enough to go round, 0.6 λ₀ out. It goes round about twice, shedding light, and drops to the nucleus. In a bigger box, where less light is lost, it only takes a little longer. If chance chooses which way it jumps, it falls sooner.";
   $("AtomSizeSay").textContent=`The stronger the random light, the bigger the cloud. We gave each wave half a quantum, as Max Planck did, and tried quanta of different sizes. Up to ${O.quantum} the cloud is within ${num(Math.ceil(100*worst("pull/light/")),0)}% of the size that quantum mechanics gives. Stronger light than that makes it too big, and then electrons start to get away. The ring marks the one you’re watching.`;
   $("AtomSpringSay").textContent=`Don’t read too much into how close that is. It depends on which waves we let in. For weak light the nucleus pulls like a spring, and we can work out our answer exactly. Leave out waves shorter than about ${num(O.short,2)} λ₀, as here, and the cloud is ${num(near(O.nucleus,O.short),2)} times the right size. We chose that knowing it comes close, so the match isn’t a prediction. Leave out those under 2 λ₀ and it is ${num(near(O.nucleus,2),2)} times, and with every wave let in ${num(near(O.nucleus,0),2)}. Nor would one choice suit every nucleus: for one of half the electron’s charge, letting every wave in gives ${num(near(.5,0),2)}, and for the weakest we tried ${num(near(.06,0),2)}. What doesn’t change is that weak random light holds the electron up, in a cloud between half and twice the right size.`;
   $("AtomRuleSay").textContent=`In Fleming’s picture a pair’s electron takes over, and nothing says that pair must lie the way the electron is being pulled. So we also let chance choose the direction of each jump. It then goes as far that way as keeps the energy the same. Near a nucleus it still makes a cloud, about ${pct(1-off("any/light/"+O.quantum),0)} too small. But push such an electron with no nucleus near, and it soon stops. One that goes the way it is pulled carries on, so only the first rule lets a charge coast. The clouds don’t decide between the rules, because their size depends on the waves we let in. With waves down to about 0.8 λ₀, the chance rule comes closer: ${num(off("any/check/short/0.8"),2)} times the right size, against ${num(off("pull/check/short/0.8"),2)}.`;
   for(const [k,label] of D.checks)row(k?label:"Our usual atom",k?"check/"+k:"light/"+O.quantum);for(const z of D.nuclei)row(`Nucleus with ${z} of the electron’s charge`,"nucleus/"+z);for(const t of D.waits)row(`A jump every ${t} T₀`,"wait/"+t);for(const q of D.weak)row(`Every wave let in, and a quantum of ${q}`,"all/"+q);
   $("AtomChecksSay").textContent="If the electron goes the way it is pulled, hardly at all on the box, the time step, how fast light is lost, or where it starts. It does depend on the shortest waves we let in, and on how often it jumps if that is less than a few times in each T₀. If chance chooses the way, how fast light is lost and how much each jump settles change the size too, by up to a sixth."
  }
  function show(part){if(part==="fall")stand(0,{thrown:true});else if(part==="much")stand(.01,{pace:"50"});else if(part==="any")stand(O.quantum,{rule:"any",pace:"50"});else stand(O.quantum,{pace:"50"})}
  return {draw,tick,start,setup,show}
 })();
