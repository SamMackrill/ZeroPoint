 // --- Do all things fall alike? Patches of light that hold themselves together, let go where light is slower ---
 const dropData=/*DROP*/;
 const galileo=(()=>{
  const D=dropData,{Patch,Stone,W0}=DropWorld,TAU=2*Math.PI,SLOPE=.01,GROUND=1.4,LOWER=14,SLOWER=14,STRONG={alone:["1.95","1.85"],passed:["0.7","0.3"]},MID={alone:"1.9",passed:"0.5"},PAINT=[[255,196,110],[110,214,226]],RUSH={passed:{box:[1.4,.5],at:.7,h:1/70,round:true},alone:{box:[1.8,.6],at:.9,h:.02,round:true}},WIDE=1.4,PUSH={passed:.1,alone:.05},{hypot,min,max,sqrt,PI}=Math,clamp=(v,a,b)=>max(a,min(b,v));
  let patches=[],stone=null,time=0,owed=0,landed=[],track=[],still=null,smooth=[],pushed=0,far=0,apart=0,glow=document.createElement("canvas");
  const look=()=>$("DropLook").value,kind=()=>$("DropKind").value,slowing=()=>+$("DropSlow").value/4,speed=()=>+$("DropSpeed").value/100,pace=()=>+$("DropPace").value,shape=(k,x)=>D.shapes[k+"/"+x],about=(k,x)=>{const [energy,push,half,turns,falls]=D.sums[k+"/"+x];return {energy,push,half,turns,falls}};
  const deep=t=>{const s=clamp((t-1)/LOWER,0,1);return 1+(D.deep-1)*s*s*(3-2*s)};

  // --- What goes on ----------------------------------------------------------------------------------
  function begin(){
   const at=look(),k=kind();time=owed=pushed=far=apart=0;landed=[null,null,null];track=[];smooth=[];
   if(at==="fall"){patches=STRONG[k].map(x=>new Patch({kind:k,shape:shape(k,x),pace:slowing(),slope:SLOPE}));stone=new Stone(SLOPE)}
   else if(at==="lower"){patches=[new Patch({kind:k,shape:shape(k,MID[k]),pace:slowing(),slow:deep,box:[1.2,.6],at:.6,h:.022})];stone=null}
   else{patches=[new Patch({kind:k,shape:shape(k,MID[k]),slope:0,...RUSH[k]})];stone=null}
   still=patches.map(p=>({...p.start,half:p.half()}));note()
  }
  const over=()=>look()==="fall"?landed[1]!==null&&patches.every((p,k)=>landed[2*k]!==null||p.now.at<.9*GROUND):look()==="lower"?time>LOWER+3:apart>0&&time>apart+2;
  /** Go on for a while. All of them take the same steps. */
  function advance(steps){
   const d=patches[0].step;if(look()==="fall"){patches.forEach((p,k)=>{const n=2*k;if(landed[n]===null){p.advance(steps);if((p.now=p.see()).at>=GROUND)landed[n]=p.time}});if(landed[1]===null){stone.advance(steps*d);if(stone.x>=GROUND)landed[1]=time+steps*d}}
   else{const p=patches[0],was=p.now.at;p.advance(steps);p.now=p.see();if(look()==="rush")go(p,steps*d,was)}time+=steps*d;note()
  }
  /** Push it, always as hard, until it has got as much as it needs for the speed we ask for */
  function go(p,t,was){
   const x=p.now.at-was,want=speed()/sqrt(1-speed()**2),more=min(PUSH[kind()]*t,want-pushed);far+=x-RUSH[kind()].box[0]*Math.round(x/RUSH[kind()].box[0]);if(kind()==="alone")p.soak(t,.55,.85);if(more>1e-9&&!apart){p.push(more);pushed+=more}
   if(!apart&&p.now.much<.5*still[0].much)apart=time
  }
  function note(){
   patches.forEach((p,k)=>{p.now??=p.start});const p=patches[0];
   if(look()==="fall")track.push([time,min(GROUND,patches[0].now.at),min(GROUND,stone.x),min(GROUND,patches[1].now.at)]);
   else{const size=look()==="rush"?p.now.long/still[0].long:(p.now.long*p.now.wide**2/(still[0].long*still[0].wide**2))**(1/3);smooth.push([time,size,p.turned,far]);while(smooth.length>2&&smooth[0][0]<time-1.2)smooth.shift();if(!apart)track.push([look()==="lower"?deep(time):fast(),...average()])}
  }
  /** How fast it has gone over the last while */
  function fast(){const a=smooth[0],b=smooth.at(-1);return b[0]-a[0]>.2?max(0,(b[3]-a[3])/(b[0]-a[0])):0}
  /** Its size and how fast it turns, next to when it began or is at rest, over the last while */
  function average(){const a=smooth[0],b=smooth.at(-1),w=shape(kind(),MID[kind()]).turn;return [smooth.reduce((s,q)=>s+q[1],0)/smooth.length,b[0]-a[0]>.5?(b[2]-a[2])/(b[0]-a[0])/w:1]}

  // --- The stage --------------------------------------------------------------------------------------
  const write=(g,s,x,y,c="#cfe0ea",side="center")=>{g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.8)";g.strokeText(s,x,y);g.fillStyle=c;g.fillText(s,x,y)};
  /** One patch. The pairs stay where they are: what goes along is which of them swing. `put` says where a place is on the canvas, k pixels to a λ₀. `to` and `side` are how far to draw. */
  function pattern(g,p,put,k,color,from,to,side,gap=k<170?.09:.07){
   const top=p.p0??=hypot(...p.pair(0,0)),[X,Y]=[Math.round((to-from)/.03),Math.round(2*side/.03)],turn=p.turned/SLOWER-p.angle,flat=put(1,0)[0]!==put(0,0)[0];glow.width=X;glow.height=Y;const c=glow.getContext("2d"),im=c.createImageData(X,Y);
   for(let i=0;i<X;i++)for(let j=0;j<Y;j++){const [a,b]=p.pair(from+(i+.5)*.03,(j+.5)*.03-side),m=min(1.3,(a*a+b*b)/top/top),o=4*(j*X+i);im.data[o]=color[0];im.data[o+1]=color[1];im.data[o+2]=color[2];im.data[o+3]=150*sqrt(m)*min(1,m*6)}
   c.putImageData(im,0,0);g.save();const [x0,y0]=put(from,-side);g.translate(x0,y0);if(!flat)g.transform(0,1,1,0,0,0);g.imageSmoothingEnabled=true;g.drawImage(glow,0,0,(to-from)*k,2*side*k);g.restore();
   const half=gap*k*.46;g.lineCap="round";
   for(let i=Math.ceil(from/gap);i*gap<to;i++)for(let j=-Math.floor(side/gap);j*gap<=side;j++){const [a,b]=p.pair(i*gap,j*gap),m=min(1,hypot(a,b)/top),[u,v]=put(i*gap,j*gap);
    if(m<.02){g.fillStyle="rgba(140,170,190,.28)";g.fillRect(u-.8,v-.8,1.6,1.6);continue}
    const f=Math.atan2(b,a)+turn,l=half*sqrt(m),s=.25+.75*sqrt(m),dx=l*Math.cos(f),dy=l*Math.sin(f);line(g,[[u-dx,v-dy],[u,v]],`rgba(255,170,110,${s})`,2);line(g,[[u,v],[u+dx,v+dy]],`rgba(170,232,255,${s})`,2)}
   g.lineCap="butt"
  }
  function ball(g,x,y,r){const G=g.createRadialGradient(x-r*.35,y-r*.4,r*.1,x,y,r);G.addColorStop(0,"#e8edf0");G.addColorStop(1,"#6c7b86");g.fillStyle=G;g.beginPath();g.arc(x,y,r,0,7);g.fill()}
  function stage(){
   const [g,W,H]=fit($("DropStage")),at=look(),sky=g.createLinearGradient(0,0,0,H),dark=at==="lower"?(deep(time)-1)/(D.deep-1):0,mix=(a,b,t)=>`rgb(${a.map((v,i)=>Math.round(v+(b[i]-v)*t)).join()})`,high=[9,34,52],low=[52,34,88];
   sky.addColorStop(0,at==="fall"?mix(high,low,0):mix(high,low,dark));sky.addColorStop(1,at==="fall"?mix(high,low,1):mix(high,low,dark));g.fillStyle=sky;g.fillRect(0,0,W,H);
   if(at==="fall"){
    const k=(H-34)/(GROUND+.62),top=30+.3*k,side=min(.5,(W/2-14-.12*k)/2/k),lane=[W/2-.12*k-side*k-6,W/2,W/2+.12*k+side*k+6],Y=x=>top+x*k,floor=Y(GROUND+.2);
    g.fillStyle="#0a1420";g.fillRect(0,floor,W,H-floor);line(g,[[0,floor],[W,floor]],"#7e93a6",1.5);
    for(const d of [0,.5,1])line(g,[[0,Y(d)],[W,Y(d)]],"rgba(200,220,235,.13)",1,[3,5]);
    patches.forEach((p,n)=>pattern(g,p,(x,y)=>[lane[2*n]+y*k,Y(x)],k,PAINT[n],-.28,GROUND+.2,side));
    ball(g,lane[1],Y(min(GROUND,stone.x))+.02*k,.075*k);
    write(g,"weak patch",lane[0],18);write(g,"stone",lane[1],18);write(g,"strong patch",lane[2],18);
    for(const [n,t] of landed.entries())if(t!==null)write(g,"down after "+num(t,1)+" T₀",lane[n],floor+(n===1&&W<520?30:16),n===1?"#dbe5ec":`rgb(${PAINT[n/2]})`);
    write(g,"light is slower down here",8,floor-8,"#c9b8ee","left")
   }else if(at==="lower"){
    const k=min(H/.62,W/.7),p=patches[0],put=(x,y)=>[W/2+y*k,H/2+x*k];pattern(g,p,put,k,PAINT[1],-min(.58,H/2/k),min(.58,H/2/k),min(.58,W/2/k),.04);
    const r=still[0].half*k;g.setLineDash([5,5]);g.strokeStyle="#ffe08a";g.lineWidth=1.6;g.beginPath();g.arc(W/2,H/2,r,0,7);g.stroke();g.setLineDash([]);write(g,"half its swing was in here",W/2,H/2-r-9,"#ffe08a");
    const now=p.half()*k;if(now<.93*r){g.strokeStyle="#ffe08a";g.lineWidth=2;g.beginPath();g.arc(W/2,H/2,now,0,7);g.stroke();write(g,"now it is in here",W/2,H/2+now+17,"#ffe08a")}
    write(g,"light is "+num(deep(time),2)+" × slower here",W/2,H-14)
   }else{
    const k=W/WIDE,p=patches[0],y0=H*.44,x0=p.now.at;pattern(g,p,(x,y)=>[W/2+x*k,y0+y*k],k,PAINT[1],-.7,.7,min(.48,y0/k,(H-y0)/k),k<300?.055:.04);
    const r=still[0].half,X=W/2+x0*k,Y=H-44,L=60*(speed()?pushed*sqrt(1-speed()**2)/speed():0);if(!apart){g.setLineDash([5,5]);g.strokeStyle="#ffe08a";g.lineWidth=1.6;for(const d of [-1,0,1]){g.beginPath();g.arc(X+d*RUSH[kind()].box[0]*k,y0,r*k,0,7);g.stroke()}g.setLineDash([]);write(g,"half its swing was in here at rest",clamp(X,110,W-110),y0-r*k-9,"#ffe08a")}
    if(L>8)line(g,[[W/2-L,Y],[W/2+L,Y]],"#cfe0ea",2),line(g,[[W/2+L-8,Y-6],[W/2+L,Y],[W/2+L-8,Y+6]],"#cfe0ea",2);write(g,apart?"half of it has got away":pushing()?"we push it, and it goes at "+pct(fast(),0)+" of light speed":speed()?"no push now, and it goes at "+pct(fast(),0)+" of light speed":"at rest",W/2,Y+20);
   }
  }

  // --- What it says ------------------------------------------------------------------------------
  const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)},put=(k,s)=>{if($(k).textContent!==s)$(k).textContent=s},times=v=>num(v,2)+" ×";
  const pushing=()=>!apart&&pushed<speed()/sqrt(1-speed()**2)-1e-9;
  /** How far a patch has fallen, next to how far a stone had by then */
  function next(n){const t=landed[2*n]??time;let q=track.at(-1);for(const r of track)if(r[0]<=t+1e-9)q=r;return q[2]>.004?q[n?3:1]/q[2]:null}
  function readings(){
   const at=look(),k=kind(),s=slowing(),half=s===.5;
   if(at==="fall"){
    const [a,b]=[next(0),next(1)],names=["The weak patch","The stone","The strong patch"];put("DropMeterOf","Next to the stone, the patches have fallen");put("DropMeter",a===null?"…":times(a)+" and "+times(b));
    if(landed[1]!==null){const down=names.map((n,i)=>[n,landed[i]]).filter(q=>q[1]!==null).sort((x,y)=>x[1]-y[1]),near=down.length>2&&down.at(-1)[1]-down[0][1]<.35;put("DropSum",near?`All three were down after ${num(landed[1],1)} T₀.`:down.length<2?`The stone was down after ${num(landed[1],1)} T₀. The patches ${s?"had a long way to go":"had hardly moved"}.`:down.map(([n,t],i)=>i?`${n.toLowerCase()} after ${num(t,1)}`:`${n} was down after ${num(t,1)} T₀`).join(", ")+".")}
    else put("DropSum",`The weak patch has fallen ${num(max(0,track.at(-1)[1]),2)} λ₀, the stone ${num(track.at(-1)[2],2)} and the strong patch ${num(max(0,track.at(-1)[3]),2)}.`);
    put("DropSay",s===0?"These pairs turn as fast down there as they do up here. So a patch would have just as much energy further down, and nothing draws it there.":(k==="passed"?"Each pair hands its swing on to its neighbours, at light speed. ":"Each pair keeps its swing to itself, and only feels the light that goes between them. ")+(half?k==="passed"?"Then a patch is just as hard to get going as its energy says it should be. So weak or strong, it falls as a stone does.":"The pull on a patch still goes by its energy. But it is easier to get going than its energy says, and the strong one more so. So both of them beat the stone.":s<.5?"These pairs slow less than half as much as light does. That leaves less to draw a patch down.":s===1?`These pairs slow as much as light does. Then nothing shrinks, but patches fall twice as fast as they do when pairs slow half as much.`:"These pairs slow more than half as much as light does. That draws a patch down harder."))
   }else if(at==="lower"){
    const [size,rate]=average(),K=deep(time);put("DropMeterOf","It is now");put("DropMeter",pct(size,0)+" of its size");put("DropSum",`Light is ${num(K,2)} times slower here, and the pairs in the patch turn at ${pct(rate,0)} of the pace they had.`);
    put("DropSay",half?"Nobody told it to shrink. Light sets how far apart things can be and still swing in step. By the end light goes half as fast, and pairs turn 0.71 times as fast. So in one turn light gets 0.71 times as far, and the patch gets as much smaller.":s===1?"These pairs slow as much as light does. In one turn light gets just as far as before, so the patch keeps its size.":s===0?"These pairs don’t slow at all. In one turn light gets only half as far as before, and the patch shrinks to half its size.":"The patch shrinks in step with how far light gets while the pairs turn once.")
   }else{
    const [size,rate]=average(),v=fast(),less=sqrt(max(0,1-v*v));put("DropMeterOf",apart?"Among pairs like these":"At "+pct(v,0)+" of light speed, it is");put("DropMeter",apart?"it let go":pct(size,0)+" as long");
    put("DropSum",apart?`At ${pct(track.at(-1)[0],0)} of light speed it couldn’t hold its light. After ${num(apart,1)} T₀, half of it had got away.`:`It turns at ${pct(rate,0)} of the pace it had at rest. Relativity says ${pct(less,0)} for both.`);
    put("DropSay",!speed()?"At rest, all its pairs point the same way at any one time. Push it with the slider.":k==="passed"?"We push it, always just as hard, but it gains less and less speed. Nobody told it to shrink, or to slow down. That is just how a swing goes along when pairs hand it on at light speed. And the pairs at the front get out of step with those at the back. That looks just like de Broglie’s wave: the faster it goes, the closer together its crests.":"This one gets longer as it goes faster, not shorter. So here you could tell that something rushes through space, from its shape. And from about a third of light speed, light gets out of it.")
   }
   put("DropClock",num(time,1)+" T₀");chart()
  }
  function chart(){
   const [g,W,H]=fit($("DropLine")),at=look();
   if(at==="fall"){
    const S=axes(g,W,H,{x0:0,x1:18,y0:0,y1:1.5,yt:[0,.5,1,1.5],yf:v=>num(v,1),xt:[0,5,10,15],xf:v=>num(v,0),xl:"Time, T₀"}),show=(i,c,w,dash)=>line(g,track.filter((q,n)=>!(n%2)||n===track.length-1).map(q=>[S.x(q[0]),S.y(max(0,q[i]))]),c,w,dash);
    show(1,css("--amber"),2.6);show(3,css("--sea"),2.6);show(2,css("--sub"),2,[6,5]);tag(g,"fallen, in λ₀",S.L+8,S.T+12,css("--sub"),"left");tag(g,"weak patch",S.L+8,S.T+30,css("--amber"),"left");tag(g,"strong patch",S.L+8,S.T+46,css("--sea"),"left");tag(g,"stone (dashed)",S.L+8,S.T+62,css("--sub"),"left")
   }else if(at==="lower"){
    const S=axes(g,W,H,{x0:1,x1:D.deep,y0:.4,y1:1.1,yt:[.5,.75,1],yf:v=>pct(v,0),xt:[1,1.25,1.5,1.75,2],xf:v=>num(v,2),xl:"How many times slower light is"}),Ks=Array.from({length:30},(_,i)=>1+i/29*(D.deep-1)),s=slowing(),run=D.runs["lower/"+kind()+"/"+(s%1?s:num(s,1))];
    line(g,Ks.map(K=>[S.x(K),S.y(K**(s-1))]),css("--sub"),1.4,[6,5]);if(s!==.5)line(g,Ks.map(K=>[S.x(K),S.y(K**-s)]),css("--sub"),1.4,[6,5]);line(g,track.map(q=>[S.x(q[0]),S.y(clamp(q[2],.4,1.1))]),css("--amber"),2.2);line(g,track.map(q=>[S.x(q[0]),S.y(clamp(q[1],.4,1.1))]),css("--sea"),2.6);
    if(run)for(const q of run)for(const [i,c] of [[1,"--sea"],[2,"--amber"]]){g.fillStyle=css(c);g.beginPath();g.arc(S.x(q[0]),S.y(q[i]),3.2,0,7);g.fill()}
    tag(g,"its size",S.L+8,S.bottom-26,css("--sea"),"left");tag(g,"how fast it turns",S.L+8,S.bottom-10,css("--amber"),"left")
   }else{
    const S=axes(g,W,H,{x0:0,x1:.9,y0:.4,y1:1.5,yt:[.5,.75,1,1.25,1.5],yf:v=>pct(v,0),xt:[0,.3,.6,.9],xf:v=>pct(v,0),xl:"Speed, next to light"}),[size,rate]=average();
    line(g,Array.from({length:50},(_,i)=>.9*i/49).map(v=>[S.x(v),S.y(sqrt(1-v*v))]),css("--sub"),1.6,[6,5]);tag(g,"relativity",S.x(.5),S.y(.96),css("--sub"),"left");for(const [i,c] of [[2,"--amber"],[1,"--sea"]])line(g,track.map(q=>[S.x(min(.9,q[0])),S.y(clamp(q[i],.4,1.5))]),css(c),2.4);
    for(const r of D.runs["rush/"+kind()])if(r[2]<1.5)for(const [i,c] of [[2,"--sea"],[4,"--amber"]]){g.fillStyle=css(c);g.beginPath();g.arc(S.x(r[1]),S.y(r[i]),3.4,0,7);g.fill()}
    if(!apart)for(const [y,c] of [[size,"--sea"],[rate,"--amber"]]){g.strokeStyle=css(c);g.lineWidth=2.4;g.beginPath();g.arc(S.x(min(.9,fast())),S.y(clamp(y,.4,1.5)),6.5,0,7);g.stroke()}
    tag(g,"its length",S.L+8,S.bottom-26,css("--sea"),"left");tag(g,"how fast it turns",S.L+8,S.bottom-10,css("--amber"),"left")
   }
  }

  // --- Controls ------------------------------------------------------------------------------------
  function controls(){
   const at=look(),s=slowing();for(const [k,on] of [["SlowBar",at!=="rush"],["SpeedBar",at==="rush"]])$("Drop"+k).hidden=!on;
   const say=(k,s)=>{$("Drop"+k+"Out").textContent=s;$("Drop"+k).setAttribute("aria-valuetext",s)};say("Slow",["not at all","a quarter as much as light","half as much as light","three quarters as much as light","as much as light"][4*s]);say("Speed",pct(speed(),0)+" of light speed");
   $("DropStage").setAttribute("aria-label",{fall:"A weak patch of light, a stone and a strong patch, falling side by side. Each patch is a round spot in which the pairs swing.",lower:"A patch of light from close by, with a ring round where half its swing was at the start, and one round where it is now.",rush:"A patch of light that is pushed along from left to right, with a ring as big as half its swing took up at rest."}[at]);
   $("DropNote").textContent={fall:`Each stick is a pair. The pairs stay put. What goes down is which of them swing. We show them turning ${SLOWER} times slower than they do.`,lower:`Seen from close by. We lower the patch slowly, and don’t let it go. In the chart, the lines are what you watch, the dashes are what the rule says and the dots are from longer runs.`,rush:`We push it, always just as hard, until it should go as fast as you ask. Then we leave it alone. What goes out on the right comes in again on the left. The pairs turn ${SLOWER} times slower here than they do. In the chart, the lines and rings are what you watch and the dots are from finer runs. ${kind()==="passed"?"At high speeds our cells here are a little coarse, and make it look a bit too short.":"Our cells here are a little coarse, so its length wobbles by a few percent."}`}[at]
  }
  function restart(){controls();begin();if(!playing)draw()}
  function draw(){if(!patches.length)begin();stage();readings()}
  function tick(dt){
   if(!patches.length)begin();const t=performance.now(),usual={fall:1.7,lower:1.6,rush:.9}[look()]*pace(),d=patches[0].step;owed=min(max(8*d,usual*.1),owed+dt*usual);
   while(owed>=4*d&&!over()){advance(4);owed-=4*d;if(performance.now()-t>20){owed=0;break}}stage();readings();return !over()
  }
  function stand({at="fall",which="passed",slow=2,v=60}={}){$("DropLook").value=at;$("DropKind").value=which;$("DropSlow").value=slow;$("DropSpeed").value=v;controls();begin();draw();if(!playing)toggle()}
  const looks={passed:()=>stand(),alone:()=>stand({which:"alone"}),same:()=>stand({slow:0}),full:()=>stand({slow:4}),lower:()=>stand({at:"lower"}),rush:()=>stand({at:"rush"}),apart:()=>stand({at:"rush",which:"alone",v:40})};
  function setup(){
   for(const k of ["Look","Kind","Slow","Speed"])$("Drop"+k).onchange=restart;for(const k of ["Slow","Speed"])$("Drop"+k).oninput=controls;$("DropPace").onchange=()=>{};
   $("DropAgain").onclick=()=>{begin();if(!playing)toggle();else draw()};for(const k of ["Passed","Alone","Same","Full","Lower","Rush","Apart"])$("Drop"+k+"Show").onclick=looks[k.toLowerCase()];controls();words()
  }
  function words(){
   const kinds={alone:"keep it to themselves",passed:"hand it on"},which=["Weak","Middling","Strong"],all=k=>Object.keys(D.sums).filter(n=>n.startsWith(k+"/")),fell=n=>D.runs["fall/"+n].ratio;
   for(const k of ["alone","passed"])all(k).forEach((n,i)=>{const q=about(...n.split("/"));fill("DropRows",[kinds[k],which[i],num(q.turns,2)+" per T₀",pct(q.push,q.push>.999?0:1),times(q.falls),times(fell(n))])});
   const a=all("alone").map(fell),b=all("passed").map(fell),[,r]=D.runs["rush/passed"],long=D.runs["rush/alone"],l=k=>D.runs["lower/passed/"+k].at(-1);
   $("DropHonest").textContent="Worked out in your browser as you watch, in space. We draw one slice through the middle of each patch. No pull is put in, only that light and pairs are slower further down. The stone is worked out from Einstein’s rule for falling.";
   $("DropSumSay").textContent=`Among pairs that keep their swing, the three patches fell ${a.map(v=>num(v,2)).join(", ").replace(/, ([^,]*)$/," and $1")} times as far as a stone. Among pairs that hand it on, all three were within ${pct(max(...b.map(v=>Math.abs(v-1))),1)} of the stone.`;
   $("DropShrinkSay").textContent=`In “Slow light and gravity” we had to say how much the gap between the mirrors shrinks. Here nobody has to. In our runs we lowered a patch to where light is half as fast. When pairs slow half as much as light does, it settled at ${pct(l("0.5")[1],0)} of its size, which is just what is needed to fall as things do. When pairs didn’t slow, it was ${pct(l("0.0")[1],0)}, and when they slowed as much as light, ${pct(l("1.0")[1],0)}.`;
   $("DropRushSay").textContent=`We pushed a patch along, from rest. Nobody told it to shrink. But among pairs that hand their swing on, at ${pct(r[1],0)} of light speed it was ${pct(r[2],0)} as long and just as wide, and turned at ${pct(r[4],0)} of its pace. Relativity says ${pct(sqrt(1-r[1]**2),0)} for both. Clocks and rulers made like that change in step, so someone who goes along with them can’t tell from them that they are on the move.`;
   $("DropApartSay").textContent=`Among pairs that keep their swing to themselves, it got longer instead: ${pct(long[2][2]-1,0)} at ${pct(long[2][1],0)} of light speed, and ${pct(long[3][2]-1,0)} at ${pct(long[3][1],0)}. When we pushed it to ${pct(D.runs["rush/alone/on"][0][0],0)} and left it alone, ${pct(1-D.runs["rush/alone/on"].at(-1)[6],0)} of it got away within 25 T₀.`;
   const c=k=>D.runs["check/"+k].ratio;$("DropFineSay").textContent=`Next to a stone, the middling patches fell ${num(D.runs["fall/alone/1.9"].ratio,3)} (pairs that keep their swing) and ${num(D.runs["fall/passed/0.5"].ratio,3)} times as far. With cells two thirds as big it was ${num(c("alone/fine"),3)} and ${num(c("passed/fine"),3)}, with steps half as long ${num(c("alone/steps"),3)} and ${num(c("passed/steps"),3)}, and with four times the pull ${num(c("alone/steep"),3)} and ${num(c("passed/steep"),3)}. If pairs could go just as far before they get soft, however slow light is, it would be ${num(D.runs["own/alone"].ratio,2)} and ${num(D.runs["own/passed"].ratio,2)}.`
  }
  function show(part){(looks[part]??looks.passed)()}
  return {draw,tick,start(){if(!patches.length||over())begin()},setup,show}
 })();
