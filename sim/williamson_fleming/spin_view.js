// --- What keeps the pairs turning? Pairs in random light ---
const spinData=/*SPIN*/;
const whirl=(()=>{
 const D=spinData,{Swarm,should,often,lasts}=SpinWorld,TAU=2*Math.PI,LONG=400,TOP=3.2,{sin,cos,min,max,abs,sqrt,PI,floor,round,ceil,hypot}=Math,clamp=(v,a,b)=>max(a,min(b,v)),INK=["#8fe0ea","#ffc46e"];
 let swarms=null,seen=[[],[]],goal=0,seed=1,moved=[0,0];
 const get=k=>+$("Whirl"+k).value,put=(k,s)=>{if($(k).textContent!==s)$(k).textContent=s},kind=()=>$("WhirlLight").value,near=()=>({none:{},gives:{near:4},takes:{near:4,back:false}})[$("WhirlNear").value];
 const pairs=()=>[{kind:kind(),start:get("Start")},{kind:kind(),start:get("Start"),weight:get("Weight"),charge:get("Charge"),...near()}];

 // --- What goes on ----------------------------------------------------------------------------------
 function begin(){goal=0;moved=[0,0];swarms=pairs().map((p,i)=>new Swarm({...p,seed:2*seed+i}));seen=[[],[]];swarms.forEach(look)}
 /** Note how much each pair spins, how much of it points at us, and how often each spin comes up */
 function look(s,i){
  const sizes=s.sizes(),bars=new Array(17).fill(0);for(const j of sizes)bars[min(16,floor(j/.2))]++;
  seen[i].push({t:s.time,mean:sizes.reduce((a,b)=>a+b,0)/s.many,along:sizes.reduce((a,_,m)=>a+abs(s.spin[3*m+2]),0)/s.many,bars})
 }
 const over=()=>goal>=LONG-1e-6,late=i=>{const t=seen[i].at(-1).t;return seen[i].filter(q=>q.t>=max(t-100,t/2)-1e-9)},mean=(i,k)=>{const q=late(i);return q.reduce((s,x)=>s+x[k],0)/q.length};
 function go(dt){
  goal=min(LONG,goal+dt);swarms.forEach((s,i)=>{while(s.time<goal-1e-9){const next=min(goal,floor(s.time+1+1e-9)),n=max(1,round((next-s.time)/s.step));s.advance(n);if(abs(s.time-round(s.time))<s.step/2&&round(s.time)>seen[i].at(-1).t+.5)look(s,i)}moved[i]=dt})
 }
 const times=x=>num(x,x%1?x*10%1?2:1:0),fold=x=>x===2?"twice":times(x)+" times";
 /** What the pairs below are like */
 function lower(){
  const w=get("Weight"),c=get("Charge"),n=$("WhirlNear").value,all=[w===1?"":w<1?`${fold(1/w)} as easy to turn`:`${fold(w)} as hard to turn`,c===1?"":`${fold(c)} the charge`,n==="none"?"":n==="gives"?"matter close by":"matter that only takes"].filter(Boolean);
  return all.length?all.join(", "):"just the same"
 }

 // --- The stage --------------------------------------------------------------------------------------
 const write=(g,s,x,y,c="#cfe0ea",side="center",size=12)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.8)";g.strokeText(s,x,y);g.fillStyle=c;g.fillText(s,x,y)};
 /** One pair, as seen from the front. The ring is where its ends go, and it is thicker the more spin the pair has. */
 function pair(g,s,m,cx,cy,R,i){
  const o=3*m,x=[s.x[o],s.x[o+1],s.x[o+2]],J=[s.spin[o],s.spin[o+1],s.spin[o+2]],j=hypot(...J),a=J.map(q=>j?q/j:0),y=[a[1]*x[2]-a[2]*x[1],a[2]*x[0]-a[0]*x[2],a[0]*x[1]-a[1]*x[0]];
  const at=t=>{const c=cos(t),d=sin(t);return x.map((q,k)=>q*c+y[k]*d)},spot=([p,q,z],k=1)=>[cx+k*p*R*(1+.16*z),cy-k*q*R*(1+.16*z)];
  if(j>1e-6){g.strokeStyle=INK[i];g.globalAlpha=min(.75,.12+.5*j);g.lineWidth=.6+3*min(j,2.6);g.beginPath();for(let k=0;k<=40;k++){const p=spot(at(k*TAU/40));if(k)g.lineTo(...p);else g.moveTo(...p)}g.stroke();g.globalAlpha=1}
  // A pair that turns a long way between two pictures leaves a blur
  const swept=min(PI,j/s.inertia*moved[i]),blur=swept>.35?4:0;
  for(let b=blur;b>=0;b--){
   const p=at(-b/5*swept),q=p.map(v=>-v),ends=[[p,"255,170,110"],[q,"170,232,255"]].sort((u,v)=>u[0][2]-v[0][2]),fade=b?.16:blur?.6:1;
   for(const [e,c] of ends){const [X,Y]=spot(e),r=R*.15*(1+.35*e[2])*s.weight**.33;g.strokeStyle=`rgba(${c},${.75*fade})`;g.lineWidth=max(1.6,R*.085);g.beginPath();g.moveTo(cx,cy);g.lineTo(X,Y);g.stroke();g.fillStyle=`rgba(${c},${fade})`;g.beginPath();g.arc(X,Y,r,0,TAU);g.fill()}
  }
 }
 function stage(){
  const [g,W,H]=fit($("WhirlStage")),cols=W<480?6:7,rows=W<480?3:2,tall=(H-3)/2;g.fillStyle="#050f1a";g.fillRect(0,0,W,H);
  swarms.forEach((s,i)=>{
   const top=i*(tall+3),sky=g.createLinearGradient(0,top,0,top+tall);sky.addColorStop(0,"#071522");sky.addColorStop(1,"#0c2236");g.fillStyle=sky;g.fillRect(0,top,W,tall);
   const wide=W/cols,high=(tall-24)/rows,R=min(wide,high)*.37;for(let r=0;r<rows;r++)for(let c=0;c<cols;c++)pair(g,s,r*cols+c,(c+.5)*wide,top+22+(r+.5)*high,R,i);
   write(g,i?lower()[0].toUpperCase()+lower().slice(1):"Usual pairs",8,top+15,INK[i],"left",W<480?11:12)
  })
 }

 // --- What it says ------------------------------------------------------------------------------
 const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)};
 /** What goes on, for these pairs in this light */
 function say(){
  const k=kind(),w=get("Weight"),c=get("Charge"),n=$("WhirlNear").value,out=[];
  if(k==="dark")return !get("Start")?"There is no random light, and the pairs were at rest. So nothing turns.":"We have switched off the random light. A pair that turns still gives off light of its own, and that slows it down. Nothing gets it going again."+(n==="none"?"":" Matter takes in light, so the pairs below are slowed even more.");
  if(k==="warm")out.push("Warm light has less in its short waves than the aether’s. It gives pairs that settle in it the same energy on average, not the same spin.");
  else out.push("A pair that turns gives off light, and that slows it down. But random light twists it too, now one way and now the other. At every pitch there is as much more of one as of the other. So pairs settle at the same spin on average, whatever they are like.");
  if(n==="takes")return out.concat("But the matter below takes in light and gives nothing back. There the balance is lost, and with it nearly all the spin. Nothing we know of is like that.").join(" ");
  if(w!==1)out.push(k==="warm"?`Pairs that are ${w<1?"easier":"harder"} to turn end up with ${w<1?"less":"more"} spin.`:`The pairs below are ${w<1?"easier":"harder"} to turn, so with the same spin they go round ${fold(max(w,1/w))} as ${w<1?"fast":"slowly"}.`);
  if(c!==1)out.push("With more charge, a pair is slowed more, but also twisted more.");
  if(n==="gives")out.push("Matter takes in light, so near it a pair is slowed a lot more. But this matter also gives off random light, and that makes up for it.");
  if(w===1&&c===1&&n==="none")out.push("Below are more of the same pairs, in other random light. They only differ by chance.");
  return out.join(" ")
 }
 /** How long the pairs below need to settle, in T₀, if that is long next to what we have seen so far */
 const waits=()=>{const p=pairs()[1],t=4*lasts(p);return kind()!=="dark"&&p.back!==false&&goal<t&&t>100?10*round(t/10):0};
 function readings(){
  const t=goal,[a,b]=[mean(0,"mean"),mean(1,"mean")],[p,q]=[mean(0,"along"),mean(1,"along")],w=get("Weight"),wait=waits(),span=num(t-late(0)[0].t,0),aim=pairs().map(should);
  put("WhirlMeterOf",t<2?"Average spin of a pair":`Average spin of a pair, over the last ${span} T₀`);put("WhirlOne",num(a,2)+" ℏ");put("WhirlTwo",num(b,2)+" ℏ");put("WhirlTwoOf",lower());
  put("WhirlSum",t<1?`Two lots of ${swarms[0].many} pairs${get("Start")?`, all with a spin of ${times(get("Start"))} ℏ`:", all at rest"}. We show some of them.`:`Along the line from us to the pairs, that is ${num(p,2)} ℏ above and ${num(q,2)} ℏ below, one way or the other. A pair above goes round ${num(a,1)} times in a T₀, and a pair below ${num(b/w,1)} times.`);
  put("WhirlSay",say());put("WhirlWait",wait?`The pairs below take their time. They need about ${wait} T₀ to settle.`:"");
  const ends=i=>aim[i]===null?"":`, where our sum says ${num(aim[i],2)} ℏ`;put("WhirlTold",over()?`Done. The average spin is ${num(a,2)} ℏ for usual pairs${ends(0)}. It is ${num(b,2)} ℏ below${ends(1)}.${wait?" The pairs below haven’t settled yet.":""}`:"");
  put("WhirlClock",num(t,0)+" T₀");course();chances()
 }
 /** The average spin as time goes on */
 function course(){
  const [g,W,H]=fit($("WhirlLine")),top=max(2,ceil(2*get("Start")+.2)/2),S=axes(g,W,H,{x0:0,x1:LONG,y0:0,y1:top,yt:[0,.5,1,1.5,2,2.5,3].filter(y=>y<=top),yf:y=>num(y,1),xt:[0,100,200,300,400],xf:x=>num(x,0),xl:"Time, T₀"}),color=[css("--sea"),css("--amber")];
  pairs().forEach((p,i)=>{const y=should(p);if(y)line(g,[[S.L,S.y(y)],[S.right,S.y(y)]],color[i],1.3,i?[4,8]:[4,4])});
  seen.forEach((q,i)=>line(g,q.map(({t,mean})=>[S.x(t),S.y(min(top,mean))]),color[i],2));tag(g,"average spin, in ℏ",S.L+6,S.T+12,css("--sub"),"left")
 }
 /** How often each spin comes up */
 function chances(){
  const all=[0,1].map(i=>{const q=late(i),sum=new Array(17).fill(0);q.forEach(({bars})=>bars.forEach((n,k)=>{sum[k]+=n}));return sum.map(n=>n/q.length/swarms[i].many)}),most=max(...all.flatMap(q=>q.slice(0,16)))/.2,top=most<=1.15?1.2:most<=2.4?2.5:5.2,past=all.map(q=>q[16]);
  const [g,W,H]=fit($("WhirlOften")),S=axes(g,W,H,{x0:0,x1:TOP,y0:0,y1:top,yt:top<2?[0,.5,1]:top<5?[0,1,2]:[0,1,2,3,4,5],yf:y=>num(y,1),xt:[0,1,2,3],xf:x=>num(x,0),xl:"Spin of a pair, in ℏ"}),color=[css("--sea"),css("--amber")];
  pairs().forEach((p,i)=>{
   const h=all[i].slice(0,16).map(n=>n/.2);g.fillStyle=color[i];g.globalAlpha=.25;h.forEach((y,k)=>g.fillRect(S.x(.2*k),S.y(y),S.x(.2)-S.x(0),S.bottom-S.y(y)));g.globalAlpha=1;line(g,h.flatMap((y,k)=>[[S.x(.2*k),S.y(y)],[S.x(.2*k+.2),S.y(y)]]),color[i],1.5);
   if(should(p))line(g,Array.from({length:81},(_,k)=>[S.x(k*TOP/80),S.y(often(k*TOP/80,p))]),color[i],1.4,i?[4,8]:[4,4])
  });tag(g,"how many pairs have it, for each ℏ",S.right-4,S.T+12,css("--sub"));if(max(...past)>=.005)tag(g,`more than ${num(TOP,1)} ℏ: ${pct(past[0],0)} above, ${pct(past[1],0)} below`,S.right-4,S.T+28,css("--sub"));
  const half=q=>{let n=0;for(let k=0;k<16;k++){if(n+q[k]>=.5)return .2*(k+(.5-n)/q[k]);n+=q[k]}return TOP},spare=q=>pct(q.slice(10).reduce((s,x)=>s+x,0),0);
  $("WhirlOften").setAttribute("aria-label",`How many pairs have how much spin. Half of the usual pairs have less than ${num(half(all[0]),1)} ℏ, and ${spare(all[0])} have more than 2 ℏ. Of the pairs below, half have less than ${num(half(all[1]),1)} ℏ, and ${spare(all[1])} have more than 2 ℏ.`)
 }

 // --- Controls ------------------------------------------------------------------------------------
 function controls(){
  const out=(k,s)=>{put("Whirl"+k+"Out",s);$("Whirl"+k).setAttribute("aria-valuetext",s)},w=get("Weight"),c=get("Charge");
  out("Start",get("Start")?times(get("Start"))+" ℏ of spin":"at rest");out("Weight",w===1?"just as hard to turn":w<1?times(1/w)+"× easier to turn":times(w)+"× harder to turn");out("Charge",c===1?"as much charge":times(c)+"× the charge");
  put("WhirlNote","Each stick is a pair, with a plus end and a minus end. It stays where it is, but it can turn any way. The ring shows where its ends go, and it is thicker the more spin the pair has."+(kind()==="dark"?"":" The pairs don’t notice each other. The random light at each is different, as if they were far apart."))
 }
 function restart(){controls();begin();if(!playing)draw()}
 function draw(){if(!swarms)begin();stage();readings()}
 function tick(dt){if(!swarms)begin();go(clamp(dt,0,.05)*get("Pace"));stage();readings();return !over()}
 function stand({start=0,light="aether",weight=1,charge=1,by="none"}={}){$("WhirlStart").value=start;$("WhirlLight").value=light;$("WhirlWeight").value=weight;$("WhirlCharge").value=charge;$("WhirlNear").value=by;controls();begin();draw();if(!playing)toggle()}
 const looks={weight:()=>stand({weight:.5}),fast:()=>stand({start:3,weight:.5}),charge:()=>stand({charge:2}),matter:()=>stand({by:"gives"}),takes:()=>stand({start:1,by:"takes"}),warm:()=>stand({light:"warm",weight:.5}),dark:()=>stand({start:2,light:"dark",weight:.5})};
 function setup(){
  for(const k of ["Start","Weight","Charge"])$("Whirl"+k).oninput=restart;for(const k of ["Light","Near"])$("Whirl"+k).onchange=restart;$("WhirlAgain").onclick=()=>{seed++;begin();if(!playing)toggle();else draw()};
  for(const k of Object.keys(looks))$("Whirl"+k[0].toUpperCase()+k.slice(1)+"Show").onclick=looks[k];controls();words()
 }
 function words(){
  const r=D.runs,j=(k,d=2)=>num(r[k].spin,d),give=k=>`${j(k)} ± ${num(2*r[k].sure,2)}`,names={usual:"usual","weight/0.5":"half as hard to turn","weight/2":"twice as hard to turn","charge/0.5":"half the charge","charge/2":"twice the charge",start:"began with 3 ℏ",near:"matter close by","near/takes":"matter that only takes","warm/0.5":"warm light, half as hard to turn","warm/1":"warm light, usual","warm/2":"warm light, twice as hard to turn",flat:"can only turn in one plane"};
  for(const [k,n] of Object.entries(names)){const s=D.sums[k];fill("WhirlRows",[n,give(k),s===null?"–":num(s,2),num(r[k].line,2),num(r[k].square,2)])}
  $("WhirlHonest").textContent="Worked out in your browser as you watch, with 120 pairs of each sort. The light and the drag are twice as strong as in our longer runs, so that you don’t have to wait so long. The dashed lines are what a sum says once pairs have settled. For each pair we cut its light out of eight long stretches, from places picked at random.";
  $("WhirlSameSay").textContent=`By our sum the average is ℏ for all of them, as long as the light only nudges a pair in each turn. In runs with up to 1,024 pairs of each sort, it came to ${j("usual")} ℏ for usual pairs. It was ${j("weight/0.5")} ℏ for pairs that are half as hard to turn, and ${j("weight/2")} ℏ for those that are twice as hard. With half the charge it was ${j("charge/0.5")} ℏ, and with twice the charge ${j("charge/2")} ℏ. Our runs also come out a little high when there is more quick light, as that makes the pairs tremble.`;
  $("WhirlLineSay").textContent=`Pick any line you like, and see how much of a pair’s spin is along it. On average that was ${num(r.usual.line,2)} ℏ, one way or the other. An electron’s spin along any line is ½ ℏ too. But for an electron it is always exactly that. Our pairs have all sorts of spins, and only the average is ½ ℏ.`;
  $("WhirlKeepsSay").textContent=`Nor does a pair hold on to its spin. After about ${num(r.usual.keeps,0)} T₀, the spin of a usual pair has little to do with what it was.`;
  $("WhirlMatterSay").textContent=`We put matter next to the pairs that slowed them five times as hard at one turn in a T₀. Their average spin was ${j("near")} ℏ, much the same as before. With matter that takes in light and gives none back, it fell to ${j("near/takes")} ℏ.`;
  $("WhirlFineSay").textContent=`Spins are in ℏ. After the ± is twice the error that chance leaves. With steps half as long the usual pairs had ${j("check/steps")} ℏ, with twice as wide a range of light ${j("check/cut")} ℏ, and with other random light ${j("check/seed")} ℏ. With light and drag a quarter as strong it was ${j("weak/usual")} ℏ, and ${j("weak/flat")} ℏ for pairs that can only turn in one plane.`
 }
 function show(part){(looks[part]??looks.weight)()}
 return {draw,tick,start(){if(!swarms||over())begin()},setup,show}
})();
