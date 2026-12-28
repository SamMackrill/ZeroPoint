// --- Do two slits need fields faster than light? One photon at a time, with a wave and a centre ---
const slitsData=/*SLITS*/;
const young=(()=>{
 const D=slitsData,{Shine,fringe,FROM,TO,HALF,DEEP,EDGE,LEFT}=SlitsWorld,TAU=2*Math.PI,WIDE=.25,MOST=8000,FAN=25,{sin,cos,min,max,abs,sqrt,PI,floor,round,hypot}=Math,clamp=(v,a,b)=>max(a,min(b,v));
 const GOLD="#ffc46e",BLUE="#8fe0ea",STRIPS=round(2*HALF/WIDE),TRACED=60,KEPT=80;
 let ray=null,due=null,dots=[],bars=new Array(STRIPS).fill(0),sent=0,taken=0,fastest=0,seed=1,owed=0,rest=0,trails=[],paths=[],mark=null,glow=document.createElement("canvas"),known=new Map(),scout=0;
 const put=(k,s)=>{const e=$("Slit"+k);if(e.textContent!==s)e.textContent=s},value=k=>$("Slit"+k).value;
 const setting=()=>{const glass=value("Open")==="upper"?0:value("Glass");return {apart:+value("Apart"),shut:value("Open"),side:+value("Side"),how:value("How"),glass:glass==="any"?null:+glass}},many=()=>+value("Many");
 const any=()=>value("Glass")==="any"&&value("Open")!=="upper",hop=()=>value("How")==="hop";

 // --- What goes on ----------------------------------------------------------------------------------
 const dice=n=>{const x=sin(n*127.1+311.7)*43758.5453;return x-floor(x)};
 function next(){
  const p=setting();seed++;ray=new Shine({...p,glass:any()?dice(seed):p.glass,photons:many(),fan:FAN,aim:many()===1?1:null,seed,leave:D.leave});sent+=many();rest=0;owed=0;trails=ray.centres.slice(0,TRACED).map(()=>[[-FROM,0]]);mark=null
 }
 /** The longer run with these settings, if there is one */
 const longer=p=>{const n=[p.apart!==3,!!p.shut,p.side!==1,!!p.glass].filter(q=>q).length;return n>1||p.side>1.2?null:D.runs[!n?"flow":p.shut?(p.shut==="upper"?"lower":"upper"):p.glass?"glass/"+p.glass:p.side!==1?"side/"+p.side:"apart/"+p.apart]};
 /** Where the light goes for these settings. If no longer run tells, we send a pulse without photons, a bit at a time so that nothing gets stuck. With glass that changes, we add up the passes as they come. */
 function expect(){
  clearTimeout(scout);due=new Array(STRIPS).fill(0);if(any())return;
  const p=setting(),key=JSON.stringify([p.apart,p.shut,p.side,p.glass]),run=longer(p);if(run)known.set(key,run.light.map(v=>max(0,v)));
  if(known.has(key)){due=known.get(key);return}
  const s=new Shine({...p,how:"flow"}),on=()=>{s.advance(30);if(!s.over){scout=setTimeout(on,4);return}known.set(key,s.strips().map(v=>max(0,v)));due=known.get(key);if(!playing&&!$("View_slits").hidden)draw()};on()
 }
 function begin(){dots=[];paths=[];bars.fill(0);sent=taken=fastest=0;expect();next()}
 /** Take down where photons have ended since the last time */
 function collect(){
  ray.centres.forEach((c,i)=>{if(!c.end||c.told)return;c.told=true;
   if(c.end==="screen"&&trails[i]){paths.push(trails[i]);if(paths.length>KEPT)paths.shift()}
   if(c.end==="screen"){const i=floor((c.hit+HALF)/WIDE);if(i>=0&&i<STRIPS){bars[i]++;if(dots.length<MOST)dots.push([c.hit,dice(dots.length+.5)])}}else if(c.end==="wall")taken++;
   if(many()===1)mark={x:c.x,y:c.end==="screen"?c.hit:c.y,end:c.end}});
  fastest=max(fastest,ray.fastest)
 }
 /** Let it go on by so many steps, and take down where the photon went */
 function forward(n){for(let k=0;k<n;k+=4){ray.advance(min(4,n-k));trails.forEach((way,i)=>{const c=ray.centres[i],q=way.at(-1);if(c.go<=ray.time&&(!q||hypot(q[0]-c.x,q[1]-c.y)>.05))way.push([c.x,c.y])})}collect()}
 function tick(dt){
  dt=clamp(dt,0,.05);if(!ray)begin();
  // Wait a little once all has gone by, and then send the next
  if(ray.over||many()===1&&ray.done&&!any()){rest+=dt*max(1,+value("Pace")/3);if(rest>.8){if(any())ray.strips().forEach((v,i)=>{due[i]+=max(0,v)});next()}}
  if(!ray.over){
   // The first turns are dull: the lamp has hardly begun
   owed+=dt*+value("Pace")*(ray.time<3?4:1)/ray.dt;const n=floor(owed);owed-=n;forward(n)
  }
  draw();return true
 }

 // --- The stage --------------------------------------------------------------------------------------
 const write=(g,s,x,y,c="#cfe0ea",side="center",size=12)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.8)";g.strokeText(s,x,y);g.fillStyle=c;g.fillText(s,x,y)};
 function stage(){
  const [g,W,H]=fit($("SlitStage")),r=ray,from=-FROM-1.2,end=TO+3.4,k=min(W/(end-from),(H-8)/(2*HALF)),x0=(W-(end-from)*k)/2-from*k,y0=H/2,X=x=>x0+x*k,Y=y=>y0-y*k,high=min(HALF,y0/k);
  const sky=g.createLinearGradient(0,0,0,H);sky.addColorStop(0,"#050f1a");sky.addColorStop(1,"#0b2033");g.fillStyle=sky;g.fillRect(0,0,W,H);
  // The wave. It gets weaker as it spreads, so we show it a little stronger further from the lamp.
  const {nx,ny,now}=r,step=2,w=glow.width=ceil2(nx,step),h=glow.height=ceil2(ny,step),c=glow.getContext("2d"),im=c.createImageData(w,h);
  for(let j=0;j<h;j++)for(let i=0;i<w;i++){const u=now[(ny-1-j*step)*nx+i*step],far=hypot(i*step*r.h-LEFT+FROM,(j*step-(ny-1)/2)*r.h),o=4*(j*w+i),C=u>0?[255,186,96]:[96,206,255];im.data[o]=C[0];im.data[o+1]=C[1];im.data[o+2]=C[2];im.data[o+3]=230*min(1,sqrt(max(0,abs(u)*sqrt(far+.5)*GAIN-.02)))}
  c.putImageData(im,0,0);g.save();g.beginPath();g.rect(X(from),0,X(TO)-X(from),H);g.clip();g.imageSmoothingEnabled=true;g.drawImage(glow,X(-LEFT),Y(HALF+EDGE),(nx-1)*r.h*k,(ny-1)*r.h*k);
  // The pairs all round turn a little as the wave goes by
  const gap=W<480?1:.75,l=.27*gap*k;for(let x=from+gap/2;x<TO;x+=gap)for(let y=-floor(high/gap)*gap;y<=high;y+=gap){const i=round((x+LEFT)/r.h),j=round((y+HALF+EDGE)/r.h),u=(now[j*nx+i]??0)*sqrt(hypot(x+FROM,y)+.5)*GAIN,a=PI/2+1.2*Math.tanh(1.5*u),b=.16+min(.6,abs(u)),dx=l*cos(a),dy=l*sin(a);line(g,[[X(x)-dx,Y(y)-dy],[X(x),Y(y)]],`rgba(255,170,110,${b})`,1.3);line(g,[[X(x),Y(y)],[X(x)+dx,Y(y)+dy]],`rgba(170,232,255,${b})`,1.3)}
  g.restore();
  // The wall, the glass and the lamp
  const p=setting(),slits=[1,-1].filter(q=>p.shut!==(q>0?"upper":"lower")).map(q=>q*p.apart/2),edges=[high+1,...slits.flatMap(y=>[y+.5,y-.5]),-high-1],back=g.createLinearGradient(X(-DEEP),0,X(0),0);back.addColorStop(0,"rgba(8,14,20,0)");back.addColorStop(.75,"#0a0f14");back.addColorStop(1,"#5f7482");
  g.fillStyle=back;for(let i=0;i<edges.length;i+=2)g.fillRect(X(-DEEP),Y(edges[i]),DEEP*k,(edges[i]-edges[i+1])*k);
  const thick=any()?dice(seed):p.glass;if(thick&&p.shut!=="upper"){const d=(.25+.75*thick)*DEEP*k;g.fillStyle="rgba(170,225,240,.42)";g.fillRect(X(0)-d,Y(p.apart/2+.5),d,k);g.strokeStyle="rgba(220,245,255,.8)";g.lineWidth=1;g.strokeRect(X(0)-d,Y(p.apart/2+.5),d,k)}
  const lit=clamp(1-abs(r.time-6)/5,0,1);g.fillStyle=lit?`rgba(255,240,190,${.3+.7*lit})`:"#8fa3b3";g.beginPath();g.arc(X(-FROM),Y(0),4+4*lit,0,TAU);g.fill();
  // The screen, the dots on it, and how many there are in each strip
  g.fillStyle="#cfe0ea";g.fillRect(X(TO)-1.5,0,3,H);const room=(end-TO)*k,dot=dots.length>3000?1:dots.length>300?1.4:2.2,half=min(room*.42,1.4*k);g.fillStyle="#fff3c4";g.globalAlpha=dots.length>3000?.45:.9;for(const [y,q] of dots)if(abs(y)<high)g.fillRect(X(TO)+3+q*half-dot/2,Y(y)-dot/2,dot,dot);g.globalAlpha=1;
  const base=X(TO)+half+8,all=bars.reduce((s,v)=>s+v,0),sum=due.reduce((s,v)=>s+v,0),top=max(sum?1.15*max(...due)/sum:0,all>=20&&!sum?1.15*max(...bars)/all:0,1e-9),long=v=>clamp(v/top,0,1)*(X(end)-base-4);
  if(all>=20){g.fillStyle="rgba(127,227,176,.55)";bars.forEach((n,i)=>{const y=-HALF+(i+1)*WIDE;if(abs(y)<high+WIDE)g.fillRect(base,Y(y)+.5,long(n/all),WIDE*k-1)})}
  if(sum)line(g,due.map((v,i)=>[base+long(v/sum),Y(-HALF+(i+.5)*WIDE)]),"#ffe08a",1.6,[4,3]);
  // The ways that some of the central pairs have gone, and where they are
  if(!hop())for(const way of paths)line(g,way.map(([x,y])=>[X(x),Y(y)]),"rgba(255,255,255,.2)",1);
  const live=r.centres.filter(c=>c.go<=r.time&&!c.end);
  if(many()===1){
   const z=r.centres[0],trail=trails[0];if(trail.length>1){line(g,trail.map(([x,y])=>[X(x),Y(y)]),"rgba(255,255,255,.75)",1.6,hop()?[3,4]:undefined);if(hop())for(const [x,y] of trail){g.fillStyle="#fff";g.beginPath();g.arc(X(x),Y(y),2.6,0,TAU);g.fill()}}
   if(z.go<=r.time&&!z.end)couple(g,X(z.x),Y(z.y),max(8,.32*k),PI/2-PI*2*r.time);
   if(mark){const x=X(mark.x),y=Y(mark.y);g.strokeStyle=mark.end==="screen"?"#fff":"#ff9d7a";g.lineWidth=2;if(mark.end==="screen"){g.beginPath();g.arc(x,y,6+10*min(1,rest),0,TAU);g.stroke()}else{line(g,[[x-6,y-6],[x+6,y+6]],"#ff9d7a",2.4);line(g,[[x-6,y+6],[x+6,y-6]],"#ff9d7a",2.4)}}
  }else{g.fillStyle="#fff";for(const z of live){g.beginPath();g.arc(X(z.x),Y(z.y),many()>200?1.3:2,0,TAU);g.fill()}}
  write(g,"lamp",X(-FROM),Y(0)+22);write(g,"wall",X(-.5*DEEP),H-8);write(g,"screen",X(TO)-8,16,"#cfe0ea","right");line(g,[[X(from)+10,H-12],[X(from)+10+k,H-12]],"#cfe0ea",2);write(g,"one wave",X(from)+10,H-19,"#cfe0ea","left",11)
 }
 const GAIN=2.6,ceil2=(n,s)=>Math.ceil(n/s);
 /** The pair in the middle of the photon: a plus and a minus that turn */
 function couple(g,x,y,l,a){const dx=l*cos(a),dy=l*sin(a);line(g,[[x-dx,y-dy],[x+dx,y+dy]],"#fff",3);for(const [s,c] of [[-1,"#ffaa6e"],[1,"#aae8ff"]]){g.fillStyle=c;g.beginPath();g.arc(x+s*dx,y+s*dy,5,0,TAU);g.fill();g.strokeStyle="#07131f";g.lineWidth=1.2;g.stroke()}}

 // --- What it says ------------------------------------------------------------------------------
 const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)};
 const whole=n=>n.toLocaleString("en-GB"),hits=()=>bars.reduce((s,v)=>s+v,0);
 /** Where the bright fringe next to the middle is, if there is one worth the name. For waves that spread faster sideways it can be off this screen, so we take it from the longer runs, whose screens are wider, and the page says so. */
 const found=()=>{const p=setting();return any()||p.shut||p.glass||p.how==="straight"?null:p.apart===3&&p.side>1?sides(p.side):fringe(due)};
 function words(){
  const p=setting(),f=found(),side=p.side;
  put("Dots",whole(hits()));put("Next",f?num(f,1):"–");put("NextOf",f?`waves from the middle to the next bright place${p.apart===3&&side>1?", from our longer runs":""}`:p.shut||p.how==="straight"?"no next bright place":any()?"the bright places move each time":p.glass?"the glass moves the bright places":p.side>1||p.apart<3?"the next bright place is off the screen":"working out where the light goes");
  put("Sum",`We sent ${whole(sent)} photon${sent===1?"":"s"} towards the slits. The wall took ${whole(taken)}. ${p.how==="straight"?"These go straight on at light speed.":!fastest?"":fastest<1.000001?"No central pair has gone faster than light.":`The fastest central pair went at ${num(fastest,2)} times light speed, since the wave does so here.`}`);
  put("Say",p.how==="straight"?`These photons take no notice of the wave. They go straight on, and make ${p.shut?"one stripe behind the open slit":"two stripes, one for each slit"}. There are no fringes.`
   :p.shut?"With one slit there is nothing to make fringes with. Photons now land in places that were dark with both slits open. More ways to get there meant fewer that did."
   :side>1?`Here the wave spreads sideways ${num(side,1)} times as fast as it goes forwards, somewhat as Fleming has it. There are still fringes, but with slits 3 waves apart the next one is ${num(sides(side)/sides(1),1)} times as far from the middle. Real fringes are where a wave at light speed puts them.`
   :any()?`${many()===1?"Each photon finds":"Each batch of photons finds"} another piece of glass in the upper slit. Each one still lands where its own wave says. But the fringes are somewhere else each time, and together they wash out.`
   :p.glass?`The glass holds the wave in the upper slit up, by ${{.25:"a quarter of a",.5:"half a",.75:"three quarters of a",1:"a whole"}[p.glass]} turn. So the fringes move. Photons that go through the lower slit move with them, although they never meet the glass.`
   :p.how==="hop"?"Here the photon is a row of pairs, as Fleming says. Each lives for half a turn, and then the next one forms where the energy went. The dots aren’t quite where the light is, but the fringes are where they should be."
   :"The wave goes through both slits, at light speed. The central pair goes through one. It goes where the energy of the wave goes, so it swerves away from the dark places. One photon makes one dot, and only many dots show the fringes.");
  put("Told",mark&&many()===1?mark.end==="screen"?`This photon made a dot ${num(abs(mark.y),1)} waves ${mark.y>0?"above":"below"} the middle.`:mark.end==="wall"?"The wall took this photon.":"This photon missed the screen.":"");
  put("Clock",num(ray.time,1)+" turns");sideChart(side)
 }
 // How far the next fringe is from the middle, for each speed sideways, by the longer runs
 const sides=s=>{const S=D.set.sides,F=S.map(q=>fringe(D.runs["side/"+q].light));let i=0;while(i<S.length-2&&s>S[i+1])i++;return F[i]+(F[i+1]-F[i])*(s-S[i])/(S[i+1]-S[i])};
 function sideChart(side){
  const [g,W,H]=fit($("SlitSideLine")),S=axes(g,W,H,{x0:1,x1:2,y0:0,y1:15,yt:[0,5,10,15],yf:v=>num(v,0),xt:[1,1.25,1.5,1.75,2],xf:v=>num(v,v%.5?2:1),xl:"How fast the wave spreads sideways, in light speeds"}),pts=D.set.sides.map(s=>[S.x(s),S.y(sides(s))]);
  line(g,pts,css("--sea"),2.4);for(const [x,y] of pts){g.fillStyle=css("--sea");g.beginPath();g.arc(x,y,3,0,TAU);g.fill()}
  g.fillStyle=css("--amber");g.beginPath();g.arc(S.x(side),S.y(sides(side)),6.5,0,TAU);g.fill();tag(g,"the next fringe, waves from the middle",S.right-4,S.T+12,css("--sub"));tag(g,"slits 3 waves apart",S.right-4,S.bottom-8,css("--sub"));tag(g,"real light",S.x(1)+12,S.y(sides(1))+16,css("--ink"),"left");
  $("SlitSideLine").setAttribute("aria-label",`How far the next bright fringe is from the middle, with slits 3 waves apart. If the wave spreads sideways at light speed it is ${num(sides(1),1)} waves, at 1.5 times light speed ${num(sides(1.5),1)}, and at twice light speed ${num(sides(2),1)}.`)
 }

 // --- Controls ------------------------------------------------------------------------------------
 function controls(){
  const out=(k,s)=>{put(k+"Out",s);$("Slit"+k).setAttribute("aria-valuetext",s)};out("Apart",num(+value("Apart"),1)+" waves apart");out("Side",+value("Side")===1?"at light speed":num(+value("Side"),1)+" times light speed");$("SlitGlass").disabled=value("Open")==="upper"
 }
 function restart(){controls();begin();if(!playing)draw()}
 function draw(){if(!ray){begin();forward(round(12.5/ray.dt))}stage();words()}
 const run=()=>{if(calm())forward(round(12.5/ray.dt));draw();if(!playing)toggle()};
 function look({many=1,open="",glass="0",side=1,how="flow",pace=3,apart=3}={}){for(const [k,v] of Object.entries({Many:many,Open:open,Glass:glass,Side:side,How:how,Pace:pace,Apart:apart}))$("Slit"+k).value=String(v);controls();begin();run()}
 const looks={one:()=>look(),many:()=>look({many:2000,pace:6}),shut:()=>look({many:2000,pace:6,open:"upper"}),glass:()=>look({many:2000,pace:6,glass:"0.5"}),any:()=>look({many:2000,pace:12,glass:"any"}),fast:()=>look({many:2000,pace:6,side:1.5}),hops:()=>look({how:"hop"}),straight:()=>look({many:2000,pace:6,how:"straight"})};
 function setup(){
  for(const k of ["Apart","Side"]){$("Slit"+k).oninput=controls;$("Slit"+k).onchange=restart}for(const k of ["Many","Open","Glass","How"])$("Slit"+k).onchange=restart;$("SlitAgain").onclick=()=>{begin();run()};
  for(const k of Object.keys(looks))$("Slit"+k[0].toUpperCase()+k.slice(1)+"Show").onclick=looks[k];controls();
  const R=D.runs,A=D.astray,few=q=>num(100*q,0),one=q=>num(100*q,1),landed=k=>R[k].hits.reduce((s,v)=>s+v,0),way=hypot(FROM,1.5)+hypot(TO,1.5)-FROM-TO;
  $("SlitRunSay").textContent=`In longer runs we sent ${whole(R.fine.photons)} photons, with finer cells. ${whole(landed("fine"))} made dots on the screen. To lie just as the light does, ${one(A.fine[0])} in a hundred of them would have to move. By chance alone it would be ${one(A.fine[1])}, so they don’t follow it perfectly, but closely. And nothing in these runs is faster than light.`;
  $("SlitHopSay").textContent=`Fleming’s pairs live for half a turn. If the photon goes in hops that long, ${few(A["hop/0.5"][0])} in a hundred dots are out of place, but the fringes are still clear and still where they were. With hops of a quarter of a turn it is ${few(A["hop/0.25"][0])}, and with hops of a whole turn ${few(A["hop/1"][0])}. So the wave has to tell each new pair where to form. Twice in a turn is enough for clear fringes here, and once isn’t.`;
  $("SlitTimeSay").textContent=`He also says that a photon gets from the lamp to the middle of the screen in “the same time t” with the wall as without. In our runs it doesn’t. The way through the middle of a slit is ${num(way,2)} waves longer, and the pulse got there ${num(R.flow.back-R.open.back,2)} turns later on average. (Most of it goes through the outer half of each slit, which is further still.) The dark places need that. There, the wave from one slit has further to go than the other, and comes half a turn later.`;
  for(const [k,s] of [["flow","goes where the energy goes"],["hop/0.25","in hops of a quarter of a turn"],["hop/0.5","in hops of half a turn"],["hop/1","in hops of a whole turn"],["straight","goes straight on"]])fill("SlitRows",[s,whole(landed(k)),one(A[k][0]),one(A[k][1])])
 }
 function show(part){(looks[part]??looks.one)()}
 return {draw,tick,start(){if(!ray)begin()},setup,show}
})();
