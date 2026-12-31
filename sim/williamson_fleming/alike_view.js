// --- Why are all electrons alike? ---
const alikeData=/*ALIKE*/;
const likes=(()=>{
 const D=alikeData,{min,max,abs,round,hypot,PI}=Math,clamp=(v,a,b)=>max(a,min(b,v)),AT=Object.fromEntries(D.set.rows.map((k,i)=>[k,i])),LEAN=.3,LOOK=.6;
 const NAMES={"0.02":"a fiftieth of an electron’s wave","0.2":"a fifth of an electron’s wave","0.5":"half of an electron’s wave","1":"as much as an electron has","1.5":"half as much again","2":"twice as much as an electron"},SHOWS={both:["0.2","2"],tiny:["0.02","0.2"]};
 let pick=[...SHOWS.both],t=0,yaw=LOOK,tilt=LEAN,look=null;
 const reels={},put=(k,v)=>{const e=$("Alike"+k);if(e.textContent!==v)e.textContent=v},value=k=>$("Alike"+k).value,percent=(v,d=0)=>num(100*v,d)+"%";
 /** How many pm a unit of length is, and how many zeptoseconds a unit of time, for one that weighs what an electron does */
 const pm=D.set.compton*D.films["1"].start.energy/2/D.set.electron,zs=pm/299.792458*1e3,last=max(...Object.values(D.films).map(r=>r.rows.at(-1)[AT.time])),over=()=>t>=last-1e-6;
 const spin=q=>hypot(q[AT.jx],q[AT.jy],q[AT.jz]);
 function reel(k){return reels[k]??=orbit(D.films[k],D.set,()=>{if(root.hidden)return;if(!$("View_alike").hidden){if(pick.includes(k))picture()}else if(mode===10&&!playing)story.draw()})}
 const count=(k,u=t)=>u>=reel(k).end&&reel(k).end<last-200?0:reel(k).row(u)[AT.count];              // (the film of one that is gone stops there)

 // --- The films ---------------------------------------------------------------------------------------
 /** Two of them side by side, each in half of the picture */
 function pair(g,W,H,which,u,{plain=false,turn=yaw,lean=tilt}={}){
  which.forEach((k,i)=>{g.save();g.beginPath();g.rect(i*W/2,0,W/2,H);g.clip();g.translate(i*W/2,0);reel(k).scene(g,W/2,H,u,{plain,turn,lean,near:.86,whole:1.25,pm:plain||i?0:pm});g.restore()});
  g.strokeStyle="rgba(150,195,225,.35)";g.lineWidth=1;g.beginPath();g.moveTo(W/2,0);g.lineTo(W/2,H);g.stroke()
 }
 function words(){
  const [a,b]=pick.map(k=>count(k)),near=abs(a-b)<.06*max(a,b),gone=[a,b].map(v=>v<.01),SIDE=["left","right"],does=k=>{const now=count(k),soon=count(k,min(last,t+300));return soon>now*1.004?"gives to":soon<now*.996?"takes from":""},[p,q]=pick.map(does);
  put("Left",percent(a));put("Right",percent(b));
  put("Say",t<=0?`On the left we begin with ${NAMES[pick[0]]}, and on the right with ${NAMES[pick[1]]}. Both have the same charge. Now watch what the aether makes of them.`:
   gone[0]&&gone[1]?"Nothing is left of either wave. What is left is a bare charge without any spin.":
   gone[0]||gone[1]?`On the ${SIDE[gone[0]?0:1]} the wave is gone. There was too little of it, and what is left is a bare charge without any spin. ${over()?`The one on the ${SIDE[gone[0]?1:0]} has ended like all the others.`:`The one on the ${SIDE[gone[0]?1:0]} had just enough to grow.`}`:
   pick[0]===pick[1]?"This is the same film twice. Pick another beginning for one of them.":
   near?(over()?`Now you can’t tell them apart. Each has ${percent((a+b)/2)} of an electron’s wave, and just as much of its spin.`:"Now they have as much as each other."):
   p&&q?(p===q?`The aether ${p} both of them.`:`The aether ${p} the one on the left, and ${q} the one on the right.`):p||q?`The aether ${p||q} the one on the ${SIDE[p?0:1]}. The other one stays much as it is.`:"Both stay much as they are for now.");
  put("FilmOut",num(t*zs,0)+" zs");$("AlikeFilm").value=String(round(1000*t/last));graph()
 }
 const TINT=["--sea","--amber"];
 function graph(){
  const [g,W,H]=fit($("AlikeLine")),end=last*zs,a=axes(g,W,H,{x0:0,x1:end,y0:0,y1:2.1,yt:[0,.5,1,1.5,2],yf:v=>percent(v),xt:[0,4000,8000,12000,16000].filter(v=>v<=end),xf:v=>num(v,0),xl:"Time, zeptoseconds"}),path=(k,u=1e9)=>D.films[k].rows.filter(p=>p[AT.time]<=u).map(p=>[a.x(p[AT.time]*zs),a.y(p[AT.count])]);
  for(const k of Object.keys(D.films))line(g,path(k),css("--line"),2);
  pick.forEach((k,i)=>{const p=path(k,t);p.push([a.x(t*zs),a.y(count(k))]);line(g,p,css(TINT[i]),3)});
  $("AlikeKey").innerHTML='<span style="color:var(--sea)">the one on the left</span><span style="color:var(--amber)">the one on the right</span><span>grey: all of our films</span>'
 }
 function controls(){for(const [k,q] of Object.entries(SHOWS))$("Alike"+k[0].toUpperCase()+k.slice(1)+"Show").setAttribute("aria-pressed",String(q.every((v,i)=>v===pick[i])));$("AlikeOne").value=pick[0];$("AlikeTwo").value=pick[1]}
 function picture(){const [g,W,H]=fit($("AlikeStage"));if(!playing)for(const k of new Set(pick))for(let i=0;i<10;i++)reel(k).run(t,2,.05,160);pair(g,W,H,pick,t);words()}
 const go=()=>{if(playing)pause();t=calm()?last:0;for(const k of pick)reel(k).again();controls();picture();if(!calm())toggle()};
 function forward(dt){if(!pick.every(k=>reel(k).ready()))return;const d=dt*last/26*+value("Pace");t=min(last,t+d);for(const k of new Set(pick))reel(k).run(t,min(d,1.4),dt,160)}

 // --- The charts --------------------------------------------------------------------------------------
 const dot=(g,x,y,c,r=5)=>{g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,2*PI);g.fill()};
 function chart(){
  {const {least,enough}=D.set,f=x=>(x-least)*(enough-x),top=f((least+enough)/2),[g,W,H]=fit($("AlikeRule")),a=axes(g,W,H,{x0:0,x1:2.8,y0:-3.4,y1:1.4,yt:[0],yf:()=>"0",xt:[0,.5,1,1.5,2,2.5],xf:v=>num(v,1),xl:"How thick the wave is"}),pts=(from,to)=>Array.from({length:41},(_,i)=>{const x=from+(to-from)*i/40;return [a.x(x),a.y(f(x)/top)]});
   for(const [from,to,c] of [[0,least,"--amber"],[least,enough,"--sea"],[enough,2.8,"--amber"]]){const p=pts(from,to);g.globalAlpha=.18;g.fillStyle=css(c);g.beginPath();g.moveTo(a.x(from),a.y(0));p.forEach(q=>g.lineTo(q[0],q[1]));g.lineTo(a.x(to),a.y(0));g.closePath();g.fill();g.globalAlpha=1;line(g,p,css(c),3)}
   g.fillStyle=css("--sea");g.font="600 13px system-ui,sans-serif";g.textAlign="center";g.fillText("gives",a.x((least+enough)/2),a.y(.35));g.fillStyle=css("--amber");g.fillText("takes",a.x(least/2)+6,a.y(-1.9));g.fillText("takes",a.x(2.56),a.y(-2.1))}
  $("AlikeRuleKey").innerHTML="<span>How thick: how strong the wave is, squared, in the numbers of our sums. The middle of our electron has about 2.6.</span>";
  {const [g,W,H]=fit($("AlikeRules")),L=W<420?78:104,far=max(...D.rules.map(q=>q.sways[1]))+.08,x=v=>L+v/far*(W-L-14),step=(H-34)/D.rules.length;g.font="12px system-ui,sans-serif";g.textBaseline="middle";
   for(const v of [0,.5,1]){g.strokeStyle=css("--line");g.lineWidth=1;g.beginPath();g.moveTo(x(v),4);g.lineTo(x(v),H-28);g.stroke();g.fillStyle=css("--sub");g.textAlign="center";g.fillText(percent(v),x(v),H-16)}
   D.rules.forEach((q,i)=>{const y=4+(i+.5)*step,own=i===0,c=css(own?"--amber":"--sea"),same=q.rate===D.set.rate;g.textAlign="right";g.fillStyle=css("--ink");g.fillText(own?"our rule":same?`${num(q.least,2)} to ${num(q.enough,2)}`:q.rate<D.set.rate?"half as quick":"twice as quick",L-10,y);g.strokeStyle=c;g.lineWidth=2;g.globalAlpha=.4;g.beginPath();g.moveTo(x(1),y);g.lineTo(x(q.ends),y);g.stroke();g.lineWidth=9;g.lineCap="round";g.globalAlpha=.3;g.beginPath();g.moveTo(x(q.sways[0]),y);g.lineTo(x(q.sways[1]),y);g.stroke();g.lineCap="butt";g.globalAlpha=1;dot(g,x(q.ends),y,c,6)});g.textBaseline="alphabetic"}
  $("AlikeRulesKey").innerHTML='<span>All of them began with 100%. The numbers on the left say between how thin and how thick a wave the aether gives. The wide bars show how much some still go up and down.</span>';
  const over_time=(id,runs,end,tint)=>{const [g,W,H]=fit($(id)),a=axes(g,W,H,{x0:0,x1:end,y0:0,y1:1.1,yt:[0,.25,.5,.75,1],yf:v=>percent(v),xt:[0,1,2,3,4].map(i=>i*(end>8000?4000:2000)).filter(v=>v<=end),xf:v=>num(v,0),xl:"Time, zeptoseconds"});runs.forEach((r,i)=>line(g,r.rows.filter(q=>q[0]*zs<=end).map(q=>[a.x(q[0]*zs),a.y(min(1.1,q[2]))]),css(tint[i]),2.6))};
  over_time("AlikeSpin",[D.knocks.light,D.knocks.hard],last*zs,["--sea","--amber"]);$("AlikeSpinKey").innerHTML='<span style="color:var(--sea)">spin after a light knock</span><span style="color:var(--amber)">after a hard one</span>';
  {const [g,W,H]=fit($("AlikeSpeed")),end=max(...Object.values(D.coast).map(q=>q.rows.at(-1)[0]))*zs,a=axes(g,W,H,{x0:0,x1:end,y0:0,y1:.35,yt:[0,.1,.2,.3],yf:v=>percent(v),xt:[0,500,1000,1500,2000,2500].filter(v=>v<=end),xf:v=>num(v,0),xl:"Time after we let go, zeptoseconds"});
   for(const [k,c,up] of [["alone","--sub"],["waves_up","--sea",1],["fed_up","--amber",1],["waves","--sea"],["fed","--amber"]])line(g,D.coast[k].rows.map(q=>[a.x(q[0]*zs),a.y(q[1])]),css(c),k==="alone"?5:2.8,up?[7,5]:[])}
  $("AlikeSpeedKey").innerHTML='<span style="color:var(--amber)">what the aether gives seeps in</span><span style="color:var(--sea)">it comes in waves</span><span>grey: the aether gives and takes nothing</span><span>dashed: pushed along the spin, not across it</span>';
  over_time("AlikeRandom",[D.jostled.slow,D.jostled.quick,D.jostled.toppled],D.jostled.slow.rows.at(-1)[0]*zs,["--sea","--lilac","--amber"]);$("AlikeRandomKey").innerHTML='<span style="color:var(--sea)">slow pushes</span><span style="color:var(--lilac)">quick ones</span><span style="color:var(--amber)">slow ones, after a hard knock</span>'
 }
 const mean=a=>a.reduce((s,v)=>s+v)/a.length,span=a=>`${num(100*min(...a),0)}% and ${percent(max(...a))}`;
 const stay=Object.values(D.films).filter(r=>r.ends>.1),where=mean(stay.map(r=>r.ends));
 function numbers(){
  const {light,hard}=D.knocks,{slow,quick,toppled}=D.jostled,{fed,fed_up,fed_down}=D.coast,ends=q=>q.rows.at(-1),hundreds=u=>num(round(u*zs/100)*100,0),keV=q=>num(q.warm/D.films["1"].start.energy*511,0);
  const all=D.rules.map(q=>q.ends),others=D.pairs.map(q=>percent(q.ends));
  put("RulesSay",`For how much is left, yes, a lot. The rule has three numbers: how quickly the aether gives and takes, and between how thin and how thick a wave it gives. We tried ${D.rules.length} sets of them, and they end with anything between ${span(all)} of an electron’s wave. For most of them we had made giving and taking nearly balance for a full electron, and those end near each other. Change one number by a few per cent, and there is much less, or more.`);
  put("Wobble","How? One that grows stays calm at first. But once it has about as much of the wave as an electron, its charge begins to circle round the middle, by itself. From then on the aether takes more than it gives, until the circling grows no more. It never quite stops. If you have more of the wave to begin with, it comes down in the same way.");
  put("Quantum",`So it tells us only half of what we want to know. This aether can make all electrons alike. But that ours have ${percent(where)} of a real one’s wave is our doing. With other numbers in the rule it could be just as much as a real one has. Why each electron has as much as it has, and why its charge is as strong as it is, we still can’t say. With other pairs it works as well, and then ${others.slice(0,-1).join(", ")} and ${others.at(-1)} are left.`);
  put("Knock",`No. We gave an upright one a light knock, and another a hard one. After the light knock it ends like all the others. The hard one topples it, and then the aether takes from it until only ${percent(hard.ends)} of the wave is left, with ${percent(hard.spin)} of an electron’s spin. So the aether doesn’t set it upright again, and there are no steps.`);
  put("Jostle",`Fleming’s pairs come and go at random, so they should jostle our electron. We tried that too, without giving or taking. With slow pushes, as strong as ${keV(slow)} keV for each way that it can move, it keeps ${percent(slow.spin)} of its spin. They don’t set one upright that has toppled: that one loses nearly all of it. Quick pushes of ${keV(quick)} keV topple it. We saw no steps in any of them.`);
  put("Coast",`Yes, and that is what is wrong with it. We pushed one across its spin up to ${percent(fed.rows[0][1])} of light speed and let go of it. After ${hundreds(ends(fed)[0])} zeptoseconds it only goes at ${percent(ends(fed)[1])}. Pushed along its spin, either way, it slows down even sooner, to about ${percent((ends(fed_up)[1]+ends(fed_down)[1])/2)} after ${hundreds(ends(fed_up)[0])}. A real electron that nobody pushes goes on for ever, and so did ours before the aether gave and took anything.`);
  put("Waves",`Why, we don’t know for sure. What the aether gives has to come from somewhere. In our sums it seeps in from round about, and the aether that it seeps through is at rest, so that could be what holds things up. But if we let it run in as waves instead, as fast as light, it only helps an electron that we pushed across its spin. One that we pushed along its spin still slows down. In a wider box it does so less, so the walls that soak up our waves have a hand in it, and we can’t say what it would do in open space. And with these waves those at rest no longer settle down: one that begins with twice an electron’s wave still goes up and down after ${hundreds(D.waves.rows.at(-1)[0])} zeptoseconds, and has ${percent(D.waves.ends)} of it by then. So we haven’t found a rule yet that makes them alike and lets them go on.`);
  put("Fine",`Each sum has 128³ places, ${num(D.films["1"].m*pm,2)} pm apart. With places ${num(D.fine.m*pm,2)} pm apart, one that begins with twice as much ends with ${percent(D.fine.ends,1)}, next to ${percent(D.films["2"].ends,1)} here. What one ends with is the average over the last 20 readings of its run. Times and lengths are for one that weighs what an electron does. How long it takes says nothing about real electrons, since we chose how quickly the aether gives and takes. We made the films beforehand, because each of them takes about 20 minutes on a graphics card.`)
 }
 function setup(){
  numbers();for(const id of ["One","Two"]){for(const [k,name] of Object.entries(NAMES)){const o=document.createElement("option");o.value=k;o.textContent=name;$("Alike"+id).append(o)}$("Alike"+id).onchange=()=>{pick[id==="One"?0:1]=value(id);go()}}
  $("AlikeBothShow").onclick=()=>{pick=[...SHOWS.both];go()};$("AlikeTinyShow").onclick=()=>{pick=[...SHOWS.tiny];go()};$("AlikeAgain").onclick=go;$("AlikeFilm").oninput=()=>{if(playing)pause();t=+value("Film")/1000*last;for(const k of pick)reel(k).again();picture()};
  const c=$("AlikeStage");c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);look=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};
  c.onpointermove=e=>{if(look?.[0]!==e.pointerId)return;yaw=look[3]-(e.clientX-look[1])*.008;tilt=clamp(look[4]+(e.clientY-look[2])*.006,-PI/2,PI/2);if(!playing)picture()};c.onpointerup=c.onpointercancel=c.onlostpointercapture=()=>{if(look){look=null;if(!playing)picture()}};
  c.onkeydown=e=>{const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(!d)return;e.preventDefault();yaw-=.1*d[0];tilt=clamp(tilt-.08*d[1],-PI/2,PI/2);picture()}
 }
 function show(part){pick=[...(SHOWS[part]??SHOWS.both)];yaw=LOOK;tilt=LEAN;go()}
 return {pair,last,where,draw(){controls();picture();chart()},tick(dt){forward(clamp(dt,0,.05));picture();return !over()},start(){if(over()){t=0;for(const k of pick)reel(k).again()}controls()},setup,show}
})();
