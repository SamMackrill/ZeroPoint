// --- One electron in three dimensions ---
/** A film of one electron. `film` has its `rows` (what is in them, `set.rows` says) and its pictures (`sheets`), and `done` is called once those are ready. */
const orbit=(()=>{
 const {min,max,abs,floor,hypot,sqrt,sin,cos,PI,random}=Math,clamp=(v,a,b)=>max(a,min(b,v)),TAU=2*PI,MANY=900;
 /** Places spread evenly in a ball, where the cloud is drawn */
 const CLOUD=Array.from({length:MANY},(_,i)=>{const h=(i*.7548776662)%1*2-1,a=(i*.5698402910)%1*TAU,r=((i+.5)/MANY)**(1/3)*.93,q=sqrt(1-h*h);return [r*q*cos(a),r*q*sin(a),r*h]});
 const glow=document.createElement("canvas");glow.width=glow.height=64;{const g=glow.getContext("2d"),q=g.createRadialGradient(32,32,0,32,32,32);q.addColorStop(0,"rgba(90,205,255,.9)");q.addColorStop(.5,"rgba(60,160,255,.33)");q.addColorStop(1,"rgba(40,120,255,0)");g.fillStyle=q;g.fillRect(0,0,64,64)}
 function view(W,H,turn,lean,size){const a=cos(turn),b=sin(turn),c=cos(lean),d=sin(lean),k=min(W,H/.94)/2/size;return {k,at:([x,y,z])=>{const q=a*y-b*x;return [W/2+(a*x+b*y)*k,H/2-(z*c+q*d)*k,z*d-q*c]}}}
 function charge(g,p,k){const r=max(6,.42*k),G=g.createRadialGradient(p[0]-r*.35,p[1]-r*.4,r*.1,p[0],p[1],r);for(const [f,c] of [[0,"#ffb09a"],[.55,"#d9482f"],[1,"#7d2214"]])G.addColorStop(f,c);g.fillStyle=G;g.beginPath();g.arc(p[0],p[1],r,0,TAU);g.fill();g.strokeStyle="#fff";g.lineCap="butt";g.lineWidth=max(1.5,r*.2);g.beginPath();g.moveTo(p[0]-r*.5,p[1]);g.lineTo(p[0]+r*.5,p[1]);g.moveTo(p[0],p[1]-r*.5);g.lineTo(p[0],p[1]+r*.5);g.stroke()}
 return (film,set,done)=>{
  const AT=Object.fromEntries(set.rows.map((k,i)=>[k,i])),N=set.places,GAP=set.step,EDGE=(N-1)/2*GAP,end=film.rows.at(-1)[AT.time];let specks=[],seen=false;
  const reel=unroll({sheets:film.sheets},()=>done());
  const spot=u=>{const f=clamp(u/end*(film.rows.length-1),0,film.rows.length-1-1e-9),a=floor(f);return [a,f-a]};
  /** What it is like at a time. It has no motion of its own just before the knock, so there we don't blend. */
  function row(u){const [a,f]=spot(u),p=film.rows[a],q=film.rows[a+1];if(a+1===film.calm)return p;const same=p[AT.ax]*q[AT.ax]+p[AT.ay]*q[AT.ay]+p[AT.az]*q[AT.az]<0?-1:1;return p.map((v,j)=>v+f*((j>=AT.ax&&j<=AT.az?same:1)*q[j]-v))}
  /** Reads one of the four pictures (how much wave there is, and how the energy runs along x, y and z) between the places and between the frames, from 0 to 1 */
  function reader(u){
   let [a,f]=spot(u);if(a+1===film.calm)f=0;const W=reel.wide,A=a*N*W,B=(a+1)*N*W;
   return (sheet,x,y,z)=>{
    const p=clamp(x/GAP+(N-1)/2,0,N-1.001),q=clamp(y/GAP+(N-1)/2,0,N-1.001),s=clamp(z/GAP+(N-1)/2,0,N-1.001),i=p|0,j=q|0,k=s|0,X=p-i,Y=q-j,Z=s-k,S=reel.sheets[sheet];let out=0;
    for(let c=0;c<8;c++){const w=(c&4?X:1-X)*(c&2?Y:1-Y)*(c&1?Z:1-Z),n=(j+(c>>1&1))*W+(i+(c>>2))*N+k+(c&1);out+=w*((1-f)*S[A+n]+f*S[B+n])}return out/255
   }
  }
  function somewhere(read){for(let i=0;i<30;i++){const x=[0,0,0].map(()=>(2*random()-1)*EDGE*.8);if(read(0,...x)**2>random()*.9)return {x,age:random()*4,path:[]}}return {x:[0,0,0],age:0,path:[]}}
  /** Let the specks go along with the energy for a while, `d` in the film's own time and `dt` in ours */
  function run(u,d,dt,many=300){
   if(!reel.ready)return;const read=reader(u),v=[0,0,0];if(!seen){specks=Array.from({length:many},()=>somewhere(read));seen=true}
   for(const [n,q] of specks.entries()){for(let a=0;a<3;a++)v[a]=(2*read(a+1,...q.x)-1)*set.fast;q.path.push([...q.x]);if(q.path.length>9)q.path.shift();for(let a=0;a<3;a++)q.x[a]+=d*v[a];q.age+=dt;q.lit=clamp(1.6*read(0,...q.x)-.12,0,1);if(q.age>4||q.lit<.02||q.x.some(c=>abs(c)>EDGE)){specks[n]=somewhere(read);specks[n].age=0}}
  }
  /** `near` is how close we look, `whole` how much spin gives the longest arrow, `flash` when it was knocked, `pm` how long a unit is, for the ruler, `ball` whether its charge is a thing of its own, and `bright` how brightly the wave is drawn */
  function scene(g,W,H,u,{turn,lean,near,whole,plain=false,flash=null,pm=0,ball=true,bright=1}){
   const q=row(u),v=view(W,H,turn,lean,(plain?9.6:10.4)*near),{at}=v,back=g.createRadialGradient(W/2,H*.45,10,W/2,H/2,W*.7);
   back.addColorStop(0,"#0b2135");back.addColorStop(1,"#040b15");g.fillStyle=back;g.fillRect(0,0,W,H);
   g.strokeStyle="rgba(150,195,225,.14)";g.lineWidth=1;for(const s of [3,6]){g.beginPath();for(let i=0;i<=72;i++){const p=at([s*cos(i/72*TAU),s*sin(i/72*TAU),0]);if(i)g.lineTo(p[0],p[1]);else g.moveTo(p[0],p[1])}g.stroke()}
   if(!reel.ready){if(!plain){g.fillStyle="#cfe0ea";g.font="600 14px system-ui,sans-serif";g.textAlign="center";g.fillText("Getting the film ready …",W/2,H/2)}return false}
   const read=reader(u);g.globalCompositeOperation="lighter";const px=v.k*3.7;for(const y of CLOUD){const x=y.map(c=>c*EDGE),m=read(0,...x);if(m<.1)continue;const p=at(x);g.globalAlpha=min(1,.075*bright*m*m/near**3);g.drawImage(glow,p[0]-px/2,p[1]-px/2,px,px)}g.globalAlpha=1;g.globalCompositeOperation="source-over";
   // The longest side, as far as there is one
   const items=[],long=[q[AT.ax],q[AT.ay],q[AT.az]],more=!ball?0:clamp((q[AT.long]/q[AT.middle]-1.02)/.06,0,1),L=2*q[AT.long];
   if(more>.02){const a=at(long.map(c=>-c*L)),b=at(long.map(c=>c*L));items.push([-9,()=>{g.strokeStyle=`rgba(222,150,255,${.9*more})`;g.lineCap="round";g.lineWidth=max(2,.17*v.k);g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.stroke()}])}
   if(!plain)for(const s of specks){if(s.path.length<2)continue;const p=at(s.x),f=s.lit*min(1,2*s.age,2*(4-s.age))*clamp(.75+p[2]*.06,.35,1);if(f<.03)continue;items.push([p[2],()=>{g.strokeStyle=`rgba(255,222,130,${.95*f})`;g.lineWidth=max(1.3,.1*v.k);g.lineCap="round";g.beginPath();s.path.concat([s.x]).forEach((x,i)=>{const e=at(x);if(i)g.lineTo(e[0],e[1]);else g.moveTo(e[0],e[1])});g.stroke();g.fillStyle=g.strokeStyle;g.beginPath();g.arc(p[0],p[1],max(1.2,.09*v.k),0,TAU);g.fill()}])}
   // The spin, as an arrow from the middle
   const J=[q[AT.jx],q[AT.jy],q[AT.jz]].map(c=>c/whole*7*near),size=hypot(...J);
   if(size>.25*near){const a=at([0,0,0]),b=at(J),l=hypot(b[0]-a[0],b[1]-a[1])||1,e=[(b[0]-a[0])/l,(b[1]-a[1])/l],h=min(.9*v.k,.5*l);items.push([b[2]/2+.01,()=>{g.strokeStyle=g.fillStyle="#fff";g.lineCap="butt";g.lineWidth=max(3,.2*v.k);g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0]-e[0]*h*.8,b[1]-e[1]*h*.8);g.stroke();g.beginPath();g.moveTo(b[0],b[1]);g.lineTo(b[0]-e[0]*h-e[1]*h*.45,b[1]-e[1]*h+e[0]*h*.45);g.lineTo(b[0]-e[0]*h+e[1]*h*.45,b[1]-e[1]*h-e[0]*h*.45);g.closePath();g.fill()}])}
   if(ball){const p=at([q[AT.x],q[AT.y],q[AT.z]]);items.push([p[2],()=>charge(g,p,v.k)])}
   items.sort((a,b)=>a[0]-b[0]).forEach(i=>i[1]());
   const since=flash===null?-1:(u-flash)/12;if(since>=0&&since<1){g.strokeStyle=`rgba(255,240,190,${.8*(1-since)})`;g.lineWidth=4*(1-since)+1;g.beginPath();g.arc(W/2,H/2,(3+6*since)*v.k,0,TAU);g.stroke()}
   if(pm){const one=v.k/pm;g.strokeStyle=g.fillStyle="#cfe0ea";g.lineWidth=2;g.beginPath();g.moveTo(16,20);g.lineTo(16+2*one,20);g.stroke();g.font="600 11px system-ui,sans-serif";g.textAlign="center";g.fillText("2 pm",16+one,36)}
   return true
  }
  return {film,end,row,run,scene,spot,ready:()=>reel.ready,seen:()=>seen,again:()=>{seen=false}}
 }
})();

// --- Does its spin last? ---
const toppleData=/*TOPPLE*/;
const topples=(()=>{
 const D=toppleData,{min,max,abs,round,hypot,PI}=Math,clamp=(v,a,b)=>max(a,min(b,v)),TAU=2*PI,AT=Object.fromEntries(D.set.rows.map((k,i)=>[k,i]));
 const KINDS={light:"Light",hard:"Hard",rubbed:"Rubbed",strong:"Strong"},TOPS={light:"With an electron’s charge",hard:"With an electron’s charge",rubbed:"With an electron’s charge, and something that takes its spin"},LEAN=.3,LOOK=.6;
 let kind="hard",t=0,yaw=LOOK,tilt=LEAN,look=null;
 const reels={},put=(k,v)=>{const e=$("Topple"+k);if(e.textContent!==v)e.textContent=v},value=k=>$("Topple"+k).value,film=(k=kind)=>D.films[k];
 /** How many zeptoseconds a unit of time is, and how many pm a unit of length, for one that weighs what an electron does */
 const pm=r=>D.set.compton*r.start.energy/2/r.spin,zs=r=>pm(r)/299.792458*1e3;
 const spin=q=>hypot(q[AT.jx],q[AT.jy],q[AT.jz]),whole=r=>spin(r.before),last=(r=film())=>r.rows.at(-1)[AT.time],knocked=r=>r.rows[r.calm][AT.time],over=()=>t>=last()-1e-6;
 function reel(k=kind){return reels[k]??=orbit(D.films[k],D.set,()=>{if(root.hidden)return;if(!$("View_topple").hidden){if(k===kind)picture()}else if(mode===10&&!playing)story.draw()})}
 const row=()=>reel().row(t);
 function scene(g,W,H,k=kind,u=t,{plain=false,turn=yaw,lean=tilt}={}){const F=D.films[k];return reel(k).scene(g,W,H,u,{plain,turn,lean,near:clamp(F.start.size/4.6,.6,1),whole:whole(F),flash:knocked(F),pm:plain?0:pm(F)})}

 // --- What it says -----------------------------------------------------------------------------------
 const percent=(v,d=0)=>num(100*v,d).replace(/^−(?=0(\.0*)?$)/,"")+"%",brings=r=>r.brings;
 function words(){
  const r=film(),q=row(),left=spin(q)/whole(r),end=spin(r.rows.at(-1))/whole(r),early=t<knocked(r),since=(t-knocked(r))*zs(r),down=fallen(r),lost=v=>v<.995?`${percent(v)} of its spin`:"all of its spin";
  put("Left",percent(left));put("LeftSay","of what it had at first");put("Right",num(t*zs(r),0));put("RightSay","zeptoseconds have gone by");
  put("Say",early?"It turns on and on, and its energy runs round and round. Its charge sits at one end. Watch what a knock does to it.":since<120?`We knock it to one side. That brings ${num(brings(r),0)} keV with it, and some of it runs off as waves at once.`:
   kind==="light"?(over()?`It is still wobbling a little, but it is upright, and has kept ${lost(end)}.`:"It wobbles, but it doesn’t fall over."):
   kind==="strong"?(over()?`Its charge is ${num(r.strong,1)} times as strong as an electron’s, and it has kept ${lost(end)}. It hasn’t toppled.`:"This one has a stronger charge. It holds on to its wave tightly and sits right in the middle of it. It shakes for a while, and that is all."):
   t<down?"It wobbles more and more, until it falls over.":
   kind==="hard"?(over()?`It is still tumbling, and has ${lost(end)} left. A real electron never does this.`:"It has toppled. It is longer one way than the other now, and tumbles end over end. That takes less energy than to spin upright."):
   left>.5?"It has toppled, and tumbles end over end. Here its pairs rub in the middle as they turn, and that takes its spin.":over()?`Only ${lost(end)} is left. Its charge is the same, and its pairs turn as much as ever, but it has got ${percent(1-r.weighs,1)} lighter. No real electron does that.`:"It tumbles more and more slowly, and nothing in our rules holds on to its spin.");
  put("FilmOut",num(t*zs(r),0)+" zs");$("ToppleFilm").value=String(round(1000*t/last()));graph()
 }
 /** When it has fallen over for good: from then on its longest side lies more across the spin than along it */
 const falls={};
 function fallen(r){return falls[r.strong+"/"+r.brings+"/"+r.rows.length]??=(()=>{let i=r.rows.length;while(i&&(q=>abs(q[AT.ax]*q[AT.jx]+q[AT.ay]*q[AT.jy]+q[AT.az]*q[AT.jz])<.7*spin(q))(r.rows[i-1]))i--;return r.rows[min(i,r.rows.length-1)][AT.time]})()}
 const knocks=D.knocks.filter(q=>q.knock);
 function graph(){
  const [g,W,H]=fit($("ToppleLine")),r=film(),end=last(r)*zs(r),a=axes(g,W,H,{x0:0,x1:end,y0:0,y1:1.1,yt:[0,.25,.5,.75,1],yf:v=>percent(v),xt:[0,1000,2000,3000,4000,5000,6000].filter(v=>v<=end),xf:v=>num(v,0),xl:"Time, zeptoseconds"}),path=(u=1e9)=>r.rows.filter(p=>p[AT.time]<=u).map(p=>[a.x(p[AT.time]*zs(r)),a.y(min(1.1,spin(p)/whole(r)))]);
  if(kind!=="strong")for(const q of knocks)line(g,q.rows.map(p=>[(p[0]+knocked(r))*zs(q),p[1]]).filter(p=>p[0]<=end).map(p=>[a.x(p[0]),a.y(min(1.1,p[1]))]),css("--line"),1.6);
  line(g,path(),css("--line"),2);line(g,path(t),css("--sea"),3);$("ToppleKey").innerHTML='<span style="color:var(--sea)">how much spin it has in this film</span>'+(kind==="strong"?"":`<span>grey: knocks that bring ${num(knocks[0].brings,0)} to ${num(knocks.at(-1).brings,0)} keV</span>`)
 }
 function controls(){for(const [k,b] of Object.entries(KINDS))$("Topple"+b+"Show").setAttribute("aria-pressed",String(k===kind));put("Top",TOPS[kind]??`A charge ${num(film().strong,1)} times as strong as an electron’s`)}
 function picture(){const [g,W,H]=fit($("ToppleStage")),r=reel();if(!playing)for(let i=0;i<10;i++)r.run(t,2,.05);scene(g,W,H);words()}
 const go=()=>{if(playing)pause();t=calm()?last():0;reel().again();controls();picture();if(!calm())toggle()};
 function forward(dt){if(!reel().ready())return;const d=dt*max(20,last()/70)*+value("Pace");t=min(last(),t+d);reel().run(t,d,dt)}

 // --- The charts --------------------------------------------------------------------------------------
 const SHADES=["--amber","--blue","--lilac","--sea"],GRIDS=D.checks.filter(q=>q.name!=="narrow");
 function chart(){
  const dots=(g,p,c,r=4)=>{g.fillStyle=c;for(const [x,y] of p){g.beginPath();g.arc(x,y,r,0,TAU);g.fill()}};
  {const [g,W,H]=fit($("ToppleWeight")),a=axes(g,W,H,{x0:0,x1:1.05,y0:98.5,y1:100.6,yt:[98.5,99,99.5,100,100.5],yf:v=>num(v,1)+"%",xt:[0,.25,.5,.75,1],xf:v=>percent(v),xl:"How much spin it has"}),at=q=>[a.x(q[0]),a.y(100*q[1])];
   dots(g,D.slow.rows.map(q=>[q[1],q[2]]).filter(q=>q[1]<1).map(at),css("--sea"),2.6);dots(g,[[a.x(1),a.y(100)]],css("--amber"),7)}
  $("ToppleWeightKey").innerHTML='<span style="color:var(--amber)">upright</span><span style="color:var(--sea)">toppled, as something takes its spin</span>';
  {const r=D.films.hard,z=zs(r),end=max(...GRIDS.map(q=>q.rows.at(-1)[0]))*z,[g,W,H]=fit($("ToppleGrids")),a=axes(g,W,H,{x0:0,x1:end,y0:0,y1:1.1,yt:[0,.25,.5,.75,1],yf:v=>percent(v),xt:[0,2000,4000,6000,8000].filter(v=>v<=end),xf:v=>num(v,0),xl:"Time, zeptoseconds"});
   GRIDS.forEach((q,i)=>line(g,q.rows.map(p=>[a.x(p[0]*z),a.y(min(1.1,p[1]))]),css(SHADES[i]),i===GRIDS.length-1?3.2:2))}
  $("ToppleGridsKey").innerHTML=GRIDS.map((q,i)=>`<span style="color:var(${SHADES[i]})">${num(q.m*pm(D.films.hard),2)} pm apart</span>`).join("")
 }
 const mean=a=>a.reduce((s,v)=>s+v)/a.length,lighter=1-mean(D.slow.rows.slice(-5).map(q=>q[2]));
 const falls_over=q=>q.lies>45&&q.longer>1.05,some=a=>a.length<2?a.join(""):a.slice(0,-1).join(", ")+" or "+a.at(-1);
 function numbers(){
  const r=D.films.hard,end=r.rows.at(-1),kev=knocks.filter(falls_over).map(q=>q.brings),stay=knocks.filter(q=>!falls_over(q)).map(q=>q.brings);
  put("Why",`Here knocks that bring up to ${num(max(...stay),0)} keV leave ours upright, and those from ${num(min(...kev),0)} keV on topple it. Once it lies on its side, with ${percent(spin(end)/whole(r))} of its spin, it is ${percent(1-r.weighs,1)} lighter than it was. And if something takes nearly all of its spin, it is ${percent(lighter,1)} lighter. So nothing in our rules holds on to its spin. It keeps it only for as long as nothing takes it.`);
  const [rough,fine]=[GRIDS[0],GRIDS.at(-1)];
  put("Gone",`The knock itself takes some of it, and nothing brings that back. After that it goes on losing a little. But look what happens when we put the places in our sum closer together. With ${num(rough.m*pm(r),2)} pm between them nearly all of its spin goes. With ${num(fine.m*pm(r),2)} pm it loses only ${percent(fine.slips/zs(r))} of a spin of ½ in 1000 zeptoseconds. So most of that is the fault of our grid: as it tumbles across the places, it rubs against them. A little would be left on the finest grid of all, because a charge that goes round gives off waves. We can’t say yet how much.`);
  const down=D.charges.filter(falls_over).map(q=>num(q.strong,1)),up=D.charges.filter(q=>!falls_over(q));
  put("Who",`One with a charge ${some(down)} times as strong as an electron’s topples too. With ${num(up[0].strong,1)} times it stays as it is. The stronger the charge, the tighter it holds on to its wave, and the nearer to its middle it sits. Then there is no long side to fall over on.`);
  put("Fine",`Each sum with an electron’s charge has 176³ places, ${num(.25*pm(r),2)} pm apart, unless we say something else. The weights and energies are for one that weighs what an electron does, 511 keV, and that has an electron’s charge. A knock with ${num(knocks[0].brings,0)} to ${num(knocks.at(-1).brings,0)} keV is a hefty one: X-rays at the dentist’s have up to about 70. We made the films beforehand, because each of them takes minutes on a graphics card.`)
 }
 function setup(){
  numbers();for(const [k,b] of Object.entries(KINDS))$("Topple"+b+"Show").onclick=()=>{kind=k;go()};$("ToppleAgain").onclick=go;$("ToppleFilm").oninput=()=>{if(playing)pause();t=+value("Film")/1000*last();reel().again();picture()};
  const c=$("ToppleStage");c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);look=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};
  c.onpointermove=e=>{if(look?.[0]!==e.pointerId)return;yaw=look[3]-(e.clientX-look[1])*.008;tilt=clamp(look[4]+(e.clientY-look[2])*.006,-PI/2,PI/2);if(!playing)picture()};c.onpointerup=c.onpointercancel=c.onlostpointercapture=()=>{if(look){look=null;if(!playing)picture()}};
  c.onkeydown=e=>{const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(!d)return;e.preventDefault();yaw-=.1*d[0];tilt=clamp(tilt-.08*d[1],-PI/2,PI/2);picture()}
 }
 function show(part){kind=KINDS[part]?part:"hard";yaw=LOOK;tilt=LEAN;go()}
 const from=fallen(D.films.hard);
 return {lighter,from,draw(){controls();picture();chart()},tick(dt){forward(clamp(dt,0,.05));picture();return !over()},start(){if(over()){t=0;reel().again()}controls()},setup,show,scene}
})();
