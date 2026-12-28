// --- Would the aether slow us down? Atoms that rush through random light ---
const dragData=/*DRAG*/;
const headwind=(()=>{
 const D=dragData,{Swarm,rate,meets,OWN,LOSS,HIGH,STEP}=DragWorld,TAU=2*Math.PI,LONG=160,{sin,cos,min,max,abs,sqrt,PI,tanh,floor,hypot}=Math,clamp=(v,a,b)=>max(a,min(b,v)),INK=["#8fe0ea","#ffc46e"];
 let swarms=null,paths=[],owed=0,seed=1,window_=[-6,6],brakes=[],glow=document.createElement("canvas");
 const start=()=>+$("DragSpeed").value/100,power=()=>+$("DragPower").value,high=()=>+$("DragShort").value,pace=()=>+$("DragPace").value,put=(k,s)=>{if($(k).textContent!==s)$(k).textContent=s};
 const lights=()=>[{power:1,high:high()},{power:power(),high:HIGH}],ORDER=60;

 // --- What goes on ----------------------------------------------------------------------------------
 function begin(){
  owed=0;window_=[-6,6];swarms=lights().map((l,i)=>new Swarm({...l,v:start(),many:ORDER,seed:2*seed+i}));paths=swarms.map(s=>[[0,...s.quarters()]]);
  // How hard each light pushes on an atom, at speeds from 0 to 95%
  brakes=lights().map(l=>Array.from({length:20},(_,k)=>rate(l.power,.05*k,l.high)))
 }
 const over=()=>swarms[0].time>=LONG-1e-6,push=(i,v)=>{const x=min(18.99,abs(v)/.05),k=floor(x),b=brakes[i];return Math.sign(v)*(b[k]+(x-k)*(b[k+1]-b[k]))};
 const NAMES={0:"warm light",.5:"light between the two",1:"the aether’s light again",1.5:"light with more in its short waves",2:"light with far more in its short waves"},lower=()=>NAMES[power()];

 // --- The stage --------------------------------------------------------------------------------------
 const write=(g,s,x,y,c="#cfe0ea",side="center",size=12)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.8)";g.strokeText(s,x,y);g.fillStyle=c;g.fillText(s,x,y)};
 /** A pair or an atom: a stick with a plus end and a minus end */
 function stick(g,x,y,l,angle,b,w){const c=l*cos(angle),s=l*sin(angle);line(g,[[x-c,y-s],[x,y]],`rgba(255,170,110,${b})`,w);line(g,[[x,y],[x+c,y+s]],`rgba(170,232,255,${b})`,w)}
 /** One swarm, seen by someone who goes on at the speed that they all began with */
 function lane(g,W,top,tall,i){
  const s=swarms[i],v=start(),[lo,hi]=window_,k=W/(hi-lo),X=x=>(x-lo)*k;let gap=1;while(gap*k<15)gap*=2;
  g.save();g.beginPath();g.rect(0,top,W,tall);g.clip();const sky=g.createLinearGradient(0,top,0,top+tall);sky.addColorStop(0,"#071522");sky.addColorStop(1,"#0c2236");g.fillStyle=sky;g.fillRect(0,top,W,tall);
  // The pairs of the aether stay put
  for(let x=lo-((lo+v*s.time)%gap+gap)%gap;x<hi+gap;x+=gap)for(let y=top+9;y<top+tall;y+=17)stick(g,X(x),y,4,PI/2,.16,1.2);
  line(g,[[X(0),top],[X(0),top+tall]],"rgba(255,224,138,.75)",1.4,[5,5]);
  const room=tall-26,at=m=>top+20+room*(((m*37+30)%ORDER)+.5)/ORDER;
  for(let m=0;m<s.many;m++){const x=X(s.x[m]-v*s.time),y=at(m);line(g,[[X(0),y],[x,y]],i?"rgba(255,196,110,.16)":"rgba(143,224,234,.16)",1.2)}
  for(let m=0;m<s.many;m++){const x=X(s.x[m]-v*s.time),y=at(m);g.fillStyle=INK[i];g.globalAlpha=.9;g.beginPath();g.arc(x,y,m?2.6:4.2,0,TAU);g.fill();g.globalAlpha=1;if(!m){g.strokeStyle="#fff";g.lineWidth=1.6;g.beginPath();g.arc(x,y,7,0,TAU);g.stroke()}}
  g.restore();write(g,i?`In ${lower()}`:high()<HIGH?"In the aether’s light, without its shortest waves":"In the aether’s own light",8,top+14,INK[i],"left")
 }
 /** The light round one atom, by its own rulers, and round the rim how strong it is from each side */
 function close(g,x0,y0,R,i,W){
  const s=swarms[i],l=lights()[i],v=s.speed(0),n=40,wide=1.5,F=new Float64Array(n*n);
  // Only light near its own pitch gets the swing going, so that is what we draw
  for(const [kx,ky,a,p] of s.round(0)){const w=hypot(kx,ky),b=a*LOSS*w/hypot(OWN*OWN-w*w,LOSS*w);if(b<.06*a)continue;const C=[],S=[],c=[],z=[];for(let j=0;j<n;j++){const d=((j+.5)/n*2-1)*wide;C.push(cos(kx*d+p));S.push(sin(kx*d+p));c.push(cos(ky*d));z.push(sin(ky*d))}for(let r=0,o=0;r<n;r++)for(let j=0;j<n;j++,o++)F[o]+=b*(C[j]*c[r]-S[j]*z[r])}
  glow.width=glow.height=n;const c=glow.getContext("2d"),im=c.createImageData(n,n),big=.42;
  for(let o=0;o<n*n;o++){const u=F[o]/big,q=u>0?[255,186,96]:[96,206,255];im.data.set([...q,215*min(1,abs(u))**.8],4*o)}c.putImageData(im,0,0);
  g.save();g.beginPath();g.arc(x0,y0,R,0,TAU);g.clip();g.fillStyle="#06121e";g.fillRect(x0-R,y0-R,2*R,2*R);g.imageSmoothingEnabled=true;g.drawImage(glow,x0-R,y0-R,2*R,2*R);
  const shrink=sqrt(1-v*v),gap=.42*shrink,slip=((s.x[0]%.42+.42)%.42)*shrink;for(let x=-wide-slip-gap;x<wide+gap;x+=gap)for(let y=-1.47;y<wide;y+=.42){const j=clamp(floor((x/wide+1)/2*n),0,n-1),r=clamp(floor((y/wide+1)/2*n),0,n-1);stick(g,x0+x/wide*R,y0+y/wide*R,.055*R,PI/2+1.3*tanh(1.6*F[r*n+j]/big),.5,1.4)}
  g.restore();
  // The rim
  const T=.2*R,rim=(a,f)=>{const r=R+3+T*f*min(3,meets(l.power,v,a,l.high));return [x0+r*cos(a),y0+r*sin(a)]},ring=Array.from({length:121},(_,k)=>k*TAU/120);
  g.beginPath();ring.forEach((a,k)=>k?g.lineTo(...rim(a,1)):g.moveTo(...rim(a,1)));ring.reverse().forEach(a=>g.lineTo(...rim(a,0)));g.closePath();g.fillStyle=INK[i];g.globalAlpha=.8;g.fill();g.globalAlpha=1;
  // The atom, and the push that is left over
  const f=push(i,v)/.0077*.6*R;if(abs(f)>.05*R){const e=x0+f,d=Math.sign(f);line(g,[[x0,y0],[e,y0]],"#fff",3);line(g,[[e-7*d,y0-6],[e,y0],[e-7*d,y0+6]],"#fff",3)}
  stick(g,x0,y0,.17*R,PI/2+1.3*tanh(9*s.q[0]),1,5);g.fillStyle="#fff";g.beginPath();g.arc(x0,y0,3.4,0,TAU);g.fill();
  write(g,sides(i),x0,y0+R+T*2+17,INK[i],"center",W<480?10.5:12)
 }
 /** How strong the light is from ahead and from behind, for the atom close up */
 function sides(i){
  const l=lights()[i],v=swarms[i].speed(0),ahead=meets(l.power,v,v<0?PI:0,l.high),behind=meets(l.power,v,v<0?0:PI,l.high);
  return abs(ahead-behind)<.05*max(ahead,behind)?"as strong from every side":!behind?"missing from behind":ahead>behind?`${num(ahead/behind,1)} times as strong from ahead`:`${num(behind/ahead,1)} times as strong from behind`
 }
 function stage(){
  const [g,W,H]=fit($("DragStage")),v=start(),low=min(-6,...swarms.flatMap(s=>[...s.x].map(x=>x-v*s.time-3))),top=max(6,...swarms.flatMap(s=>[...s.x].map(x=>x-v*s.time+3)));
  window_=[window_[0]+.15*(low-window_[0]),window_[1]+.15*(top-window_[1])];g.fillStyle="#050f1a";g.fillRect(0,0,W,H);
  const tall=H*.245;lane(g,W,0,tall,0);lane(g,W,tall+3,tall,1);
  const k=W/(window_[1]-window_[0]),bar=[2,5,10,20,50,100].find(b=>b*k>46)??100,Y=2*tall-3;line(g,[[W-10-bar*k,Y],[W-10,Y]],"#cfe0ea",2);write(g,bar+" λ₀",W-10-bar*k/2,Y-6);write(g,v?"where they would be without a push":"where they began",clamp(-window_[0]*k,104,W-104),tall+17,"#ffe08a");
  const R=min(W*.17,H*.155),y0=2*tall+3+(H-2*tall-3)/2-4;close(g,W*.26,y0,R,0,W);close(g,W*.74,y0,R,1,W);write(g,"ahead →",W/2,y0+4,"#8fa3b3","center",11)
 }

 // --- What it says ------------------------------------------------------------------------------
 const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)},now=i=>swarms[i].quarters();
 function readings(){
  const v=start(),t=swarms[0].time,[a,b]=[now(0),now(1)],p=power(),cut=high()<HIGH,half=swarms.map(s=>pct(s.half(),0));
  if(v){put("DragMeterOf","The middle atom of each swarm goes at");put("DragOne",pct(a[1],0));put("DragTwo",pct(b[1],0))}
  else{put("DragMeterOf","Half of the atoms go slower than");put("DragOne",half[0]);put("DragTwo",half[1])}
  put("DragOneOf",cut?"aether’s light, cut short":"aether’s own light");put("DragTwoOf",lower());
  const where=i=>{const d=swarms[i].middle()-v*swarms[i].time;return abs(d)<.05?"just":`${num(abs(d),1)} λ₀ ${d<0?"behind":"ahead of"}`};
  put("DragSum",t<1?`Two swarms of ${ORDER} atoms, ${v?`all at ${pct(v,0)} of light speed`:"all at rest"}. Above, random light like the aether’s. Below, ${lower()}.`:v?`After ${num(t,0)} T₀ the middle atom above is ${where(0)} where it would be without a push. The one below is ${where(1)} where it would be.`:`After ${num(t,0)} T₀. They all began at rest.`);
  const above=v?cut?"We left out the aether’s shortest waves. To an atom on the move, light from behind seems lower. So what it needs from behind is light that is higher next to the aether, and past some pitch there is none. So the aether’s light brakes too, and the faster an atom goes, the harder.":"In the aether’s light a wave with half the pitch has half the energy, and that makes up for what the speed does. So it is as strong from every side. It jostles the atoms, but hardly brakes them."
   :cut?"The aether’s light jostles the atoms now one way, now the other. Without its shortest waves it also brakes the ones that get fast.":"The aether’s light jostles the atoms now one way, now the other. It hardly brakes them, so they spread out more and more.";
  const below=v?p===0?"Every wave of warm light has as much energy, whatever its pitch. Light from ahead seems higher to the atom, and stronger, so below it pushes back.":p<1?"The light below has a bit more energy in its short waves than warm light has. It still brakes, but not as hard.":p===1?cut?"The light below still has its short waves, and hardly brakes.":"Below it is the same, so the two only differ by chance.":"The light below has even more energy in its short waves. There the light from behind is the stronger, and it pushes the atoms on, faster and faster."
   :p===0?"Warm light below jostles them too. But it also brakes whatever is on the move, so there the jostling settles down.":p<1?"The light below still brakes them a bit, so it holds them back more.":p===1?cut?"The light below still has them, and hardly brakes.":"Below it is the same, so the two only differ by chance.":"The light below pushes on whatever is on the move, so there the jostling runs away.";
  put("DragSay",above+" "+below);const round=[0,1].map(sides);$("DragStage").setAttribute("aria-label",`Two swarms of atoms race through random light, one above the other. Below them, one atom of each swarm close up. The light round the upper one is ${round[0]}, and round the lower one ${round[1]}.`);
  put("DragTold",over()?(v?`Done. The middle atom goes at ${pct(a[1],0)} of light speed in the aether’s light, and at ${pct(b[1],0)} in ${lower()}.`:`Done. Half of the atoms go slower than ${half[0]} of light speed in the aether’s light, and ${half[1]} in ${lower()}.`):"");
  put("DragClock",num(t,0)+" T₀");chart()
 }
 function chart(){
  const [g,W,H]=fit($("DragLine")),v=start(),wild=power()>1,low=v>=.5?-.2:v||!wild?-.4:-1,top=v||wild?1:.4,S=axes(g,W,H,{x0:0,x1:LONG,y0:low,y1:top,yt:[-1,-.8,-.6,-.4,-.2,0,.2,.4,.6,.8,1].filter(q=>q>=low&&q<=top&&(top-low<2||q*5%2===0||abs(q)===1)),yf:x=>num(100*x,0)+"%",xt:[0,40,80,120,160],xf:x=>num(x,0),xl:"Time, T₀"}),y=q=>S.y(clamp(q,low,top)),color=[css("--sea"),css("--amber")];
  paths.forEach((p,i)=>{g.globalAlpha=.18;g.fillStyle=color[i];g.beginPath();p.forEach((q,k)=>g[k?"lineTo":"moveTo"](S.x(q[0]),y(q[1])));[...p].reverse().forEach(q=>g.lineTo(S.x(q[0]),y(q[3])));g.closePath();g.fill();g.globalAlpha=1;line(g,p.map(q=>[S.x(q[0]),y(q[2])]),color[i],2.5)});
  if(v)lights().forEach((l,i)=>{let e=Math.atanh(v);const pts=[[S.x(0),y(v)]];for(let t=0;t<LONG;t+=2){e+=2*push(i,tanh(e))/Math.cosh(e);pts.push([S.x(t+2),y(tanh(e))])}line(g,pts,color[i],1.3,[4,4])});
  tag(g,"speed, next to light",S.L+6,S.T+12,css("--sub"),"left")
 }
 /** How hard each light brakes, at each speed */
 function brakesAt(){
  const [g,W,H]=fit($("DragBrakes")),U=.0125,S=axes(g,W,H,{x0:0,x1:.8,y0:-1.05,y1:1.25,yt:[-1,-.5,0,.5,1],yf:v=>num(v,1),xt:[0,.2,.4,.6,.8],xf:v=>pct(v,0),xl:"How fast the atom goes, next to light"}),kinds=[["2",2,HIGH,"--sub"],["1",1,HIGH,"--sea"],["cut",1,2,"--sea"],["0",0,HIGH,"--amber"]];
  for(const [k,p,h,c] of kinds){const color=css(c);line(g,sums(k,p,h).map(([v,r])=>[S.x(v),S.y(r/U)]),color,2.2,k==="cut"?[6,5]:[]);for(const v of [.15,.3,.45,.6,.75]){const [go,r,off]=D.runs[`brake/${k}/${v}`];line(g,[[S.x(go),S.y((r-2*off)/U)],[S.x(go),S.y((r+2*off)/U)]],color,1.5);g.fillStyle=color;g.beginPath();g.arc(S.x(go),S.y(r/U),4,0,TAU);g.fill()}}
  tag(g,"far more in short waves",S.x(.5),S.y(.68),css("--sub"));tag(g,"the aether’s own light",S.x(.79),S.y(.07),css("--sea"));tag(g,"without its shortest waves",S.x(.79),S.y(-.24),css("--sea"));tag(g,"warm light",S.x(.42),S.y(-.56),css("--amber"));tag(g,"pushes on ↑",S.L+6,S.T+12,css("--sub"),"left");tag(g,"brakes ↓",S.L+6,S.bottom-8,css("--sub"),"left")
 }
 const kept={},sums=(k,p,h)=>kept[k]??=Array.from({length:21},(_,i)=>[.04*i,rate(p,.04*i,h)]);

 // --- Controls ------------------------------------------------------------------------------------
 function controls(){
  const say=(k,s)=>{put("Drag"+k+"Out",s);$("Drag"+k).setAttribute("aria-valuetext",s)};say("Speed",start()?pct(start(),0)+" of light speed":"at rest");say("Power",power()?num(2**power(),power()%1?1:0)+"× the energy":"as much energy");
  put("DragNote","Seen from above, by someone who goes on at the speed that they all began with. Each dot is an atom. The sticks are only there to show how the aether streams by: our light is put in as waves, and doesn’t need them. In the circles is the atom with the white ring, with the light near its own pitch, by its own rulers. The band round each circle shows how strong that light is from each side, and the white arrow is the push that is left over on average.")
 }
 function restart(){controls();begin();if(!playing)draw()}
 function draw(){if(!swarms)begin();stage();readings();brakesAt()}
 function tick(dt){
  if(!swarms)begin();const t=performance.now(),usual=6*pace(),d=STEP;owed=min(owed+dt*usual,usual*.1+2*d);
  while(owed>=d&&!over()){swarms.forEach(s=>s.advance());owed-=d;if(swarms[0].count%25===0)swarms.forEach((s,i)=>paths[i].push([s.time,...s.quarters()]));if(performance.now()-t>22){owed=0;break}}stage();readings();return !over()
 }
 function stand({v=60,p=0,short=HIGH}={}){$("DragSpeed").value=v;$("DragPower").value=p;$("DragShort").value=short;controls();begin();draw();if(!playing)toggle()}
 const looks={race:()=>stand(),rest:()=>stand({v:0}),fast:()=>stand({v:80}),short:()=>stand({v:80,short:2}),more:()=>stand({v:30,p:2})};
 function setup(){
  for(const k of ["Speed","Power"])$("Drag"+k).oninput=restart;$("DragShort").onchange=restart;$("DragPace").onchange=()=>{};$("DragAgain").onclick=()=>{seed++;begin();if(!playing)toggle();else draw()};
  for(const k of ["Race","Rest","Fast","Short","More"])$("Drag"+k+"Show").onclick=looks[k.toLowerCase()];controls();words()
 }
 function words(){
  const r=D.runs,b=(k,v)=>r[`brake/${k}/${v}`],end=k=>r[k].at(-1),names={0:"warm light",1:"the aether’s own light",2:"far more in short waves",cut:"the aether’s, without its shortest waves"},each=(x,d=2)=>num(1000*x,d);
  for(const k of ["0","1","2","cut"])for(const v of [.15,.3,.45,.6,.75]){const [go,x,off,sum]=b(k,v);fill("DragRows",[names[k],pct(go,1),each(x)+" ± "+each(2*off),each(sum)])}
  $("DragHonest").textContent=`Worked out in your browser as you watch, with ${ORDER} atoms and 260 waves of light for each swarm. The dashed lines in the chart are what a sum says for an atom that isn’t jostled. The coloured bands hold half of the atoms.`;
  $("DragBrakeSay").textContent=`Below is how hard the light brakes, from longer runs with 24,000 atoms each. It is how much slower or faster an atom gets by its own clock, for someone who goes along with it for that moment. One means ${pct(.0125,2)} of light speed in every T₀. The lines are a sum, and the dots are our runs. Einstein and Ludwig Hopf did such a sum in 1910.`;
  $("DragLeftSay").textContent=`Our aether’s light still brakes a little. By the sum, that is because it stops at waves a fifth as long as the atom’s own. If it went on to every pitch, there would be no brake at all. At 60% of light speed it braked ${num(b("0",.6)[1]/r["wide/3"][1],0)} times less than warm light when we stopped at a third, and ${num(b("0",.6)[1]/r["wide/5"][1],0)} times less at a fifth. When we went on to a twentieth, we could no longer tell the brake from none at all.`;
  $("DragJostleSay").textContent=`Start the atoms at rest, and random light sets them going. In warm light the brake holds that in check: after a while, half of them go slower than ${pct(end("rest/0")[6],0)} of light speed, and it stays like that. In the aether’s light nothing in our model does. After ${LONG} T₀ it was ${pct(end("rest/1")[6],0)}, and still going up.`;
  $("DragCutSay").textContent=`Take away the waves that are less than half as long as the atom’s own, and the aether’s light brakes. At 15% of light speed it brakes ${num(b("0",.15)[1]/b("cut",.15)[1],0)} times less than warm light does, but at 75% it is ${pct(b("cut",.75)[1]/b("0",.75)[1],0)} as hard. The shorter the shortest wave is, the faster an atom has to go to notice.`;
  $("DragFineSay").textContent=`Each number is how much faster the atom gets in every T₀ by its own clock, for someone who goes along with it for that moment, in thousandths of light speed. After the ± is twice the error that chance leaves. With steps half as long, it was ${each(r["check/steps/0"][1])} for warm light at 60% instead of ${each(b("0",.6)[1])}, and with twice as many waves ${each(r["check/waves/0"][1])}.`
 }
 function show(part){(looks[part]??looks.race)()}
 return {draw,tick,start(){if(!swarms||over())begin()},setup,show}
})();
