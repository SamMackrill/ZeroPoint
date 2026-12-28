 // --- Fleming's two kinds of pairs: what is left of the push between them? -----------------------------
 const kindsData=/*KINDS*/;
 const sorts=(()=>{
  const D=kindsData,O=D.ours,{ends,forces,Sea}=KindsWorld,TAU=2*Math.PI,DEG=Math.PI/180,SIZE=1,COLOR={"-1":[80,229,211],1:[201,167,255]},PUSH="#ff9d5c",PULL="#7fc4ff",clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),rgb=(c,k=1,a=1)=>`rgba(${c.map(v=>Math.round(Math.min(255,v*k))).join()},${a})`;
  let sea=null,owed=0,time=0,drag=null,view={two:[-18*DEG,14*DEG],sea:[-32*DEG,20*DEG]},curve=null,seed=1;
  const look=()=>$("KindsLook").value,pair=()=>({mix:[-1,1],electron:[-1,-1],proton:[1,1]})[$("KindsPair").value],matter=()=>O.matter[+$("KindsMatter").value],far=()=>+$("KindsFar").value,gap=()=>+$("KindsGap").value,still=()=>$("KindsStill").checked;
  /** Which way each pair points. They turn about without a plan, but the same way each time. */
  const points=t=>still()?[[Math.PI/2,0],[Math.PI/2+(pair()[0]*pair()[1]>0?Math.PI:0),0]]:[[.9+.55*t+.9*Math.sin(.31*t),.7*Math.sin(.43*t+.4)],[2.6-.47*t+1.1*Math.sin(.37*t+1),.7*Math.sin(.52*t+2)]];
  const both=(t=time,d=far())=>{const [a,b]=points(t);return [ends(...a,[-d/2,0,0],SIZE),ends(...b,[d/2,0,0],SIZE)]};
  /** The force on average over how the pairs point: all together, and only the ends that push */
  function average(){
   const key=[...pair(),matter()].join();if(curve?.key===key)return curve;let s=7;const dice=()=>{s=(s*16807)%2147483647;return s/2147483647},ways=Array.from({length:160},()=>[0,1].map(()=>[TAU*dice(),Math.asin(2*dice()-1)])),rows=[];
   for(let d=1.2;d<=6.01;d+=.2){let all=0,push=0;for(const [a,b] of ways){const f=forces(ends(...a,[-d/2,0,0],SIZE),ends(...b,[d/2,0,0],SIZE),pair(),matter());all+=f.all.reduce((q,v)=>q+v*v,0);push+=f.push}rows.push([d,Math.sqrt(all/ways.length),push/ways.length])}
   return curve={key,rows}
  }
  const begin=()=>{sea=new Sea({apart:gap(),matter:matter(),ease:O.ease,seed:seed++});owed=0};
  const stale=()=>!sea||sea.apart!==gap()||sea.matter!==matter();
  function change(){controls();if(look()==="sea"&&stale())begin();if(!playing)draw();else{charts();law()}}

  // --- The stage --------------------------------------------------------------------------------------
  function eye(W,H,scale,away){const [yaw,pitch]=view[look()],c=Math.cos(yaw),s=Math.sin(yaw),C=Math.cos(pitch),S=Math.sin(pitch);return p=>{const a=p[0]*c-p[1]*s,b=p[0]*s+p[1]*c,z=b*C-p[2]*S,k=scale*away/(away+z);return [W/2+k*a,H/2-k*(p[2]*C+b*S),k,z]}}
  const ball=(g,x,y,r,c,alpha=1)=>{const G=g.createRadialGradient(x-r*.35,y-r*.4,r*.08,x,y,r);G.addColorStop(0,rgb(c.map(v=>v+(255-v)*.6),1,alpha));G.addColorStop(1,rgb(c,.55,alpha));g.fillStyle=G;g.beginPath();g.arc(x,y,r,0,7);g.fill()};
  function arrow(g,a,b,color,text){const L=Math.hypot(b[0]-a[0],b[1]-a[1]);if(L<4)return;const t=Math.atan2(b[1]-a[1],b[0]-a[0]),h=Math.min(15,L*.6);g.save();g.translate(a[0],a[1]);g.rotate(t);g.fillStyle=color;g.strokeStyle="rgba(5,15,26,.8)";g.lineWidth=1;g.beginPath();g.moveTo(0,-3.5);g.lineTo(L-h,-3.5);g.lineTo(L-h,-10);g.lineTo(L,0);g.lineTo(L-h,10);g.lineTo(L-h,3.5);g.lineTo(0,3.5);g.closePath();g.fill();g.stroke();g.restore();if(text){g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign="center";g.fillText(text,b[0],b[1]-14)}}
  function twoPairs(g,W,H){
   const d=far(),see=eye(W,H,Math.min(W/(d+2.6),H/2.3),9),p=both(),f=forces(...p,pair(),matter()),near=Math.max(...f.strands.map(s=>Math.abs(s.electric)));
   // Between every two ends: one strand for the electric force and one for the matter force
   for(const s of f.strands){const a=see(p[0][s.i]),b=see(p[1][s.j]),L=Math.hypot(b[0]-a[0],b[1]-a[1])||1,n=[-(b[1]-a[1])/L,(b[0]-a[0])/L];
    for(const [v,side] of [[s.electric,-1],[s.matter,1]]){if(!v)continue;const w=1+7*Math.sqrt(Math.abs(v)/near),o=side*(w/2+1.2);g.globalAlpha=.25+.65*Math.sqrt(Math.abs(v)/near);line(g,[[a[0]+n[0]*o,a[1]+n[1]*o],[b[0]+n[0]*o,b[1]+n[1]*o]],v>0?PUSH:PULL,w)}}
   g.globalAlpha=1;const parts=[];
   p.forEach((e,k)=>{const kind=pair()[k];e.forEach((q,i)=>parts.push([see(q)[3],()=>{const [x,y,u]=see(q),m=see([k?d/2:-d/2,0,0]),r=.27*u;g.lineCap="round";line(g,[[m[0],m[1]],[x,y]],rgb(COLOR[kind],.6),r*.7);g.lineCap="butt";ball(g,x,y,r,COLOR[kind]);g.fillStyle="#071420";g.font=`700 ${Math.round(clamp(r*.85,10,30))}px system-ui,sans-serif`;g.textAlign="center";g.textBaseline="middle";const plus=(i?-kind:kind)>0;g.fillText((i?"a":"m")+(plus?"+":"−"),x,y+1);g.textBaseline="alphabetic"}]))});
   parts.sort((a,b)=>b[0]-a[0]).forEach(q=>q[1]());
   // What is left of it all, on each of them
   const size=Math.hypot(...f.all),show=clamp(1.1*Math.sqrt(size/f.push),0,1.3);
   if(size/f.push>.004)for(const k of [0,1]){const at=[k?d/2:-d/2,0,0],way=f.all.map(v=>(k?1:-1)*v/size*show),a=see(at),b=see(at.map((v,q)=>v+way[q]));arrow(g,a,b,"#ffe08a")}
   g.fillStyle="#cfe0ea";g.font="12px system-ui,sans-serif";g.textAlign="center";g.fillText("m matter, a antimatter, + and − electric charge",W/2,H-12)
  }
  function seaOf(g,W,H){
   const s=sea,see=eye(W,H,Math.min(W/15.5,H/8.6),26),list=[];s.at.forEach((p,i)=>{const lean=[0,1,2].map(k=>.36*s.kind[i]*s.x[3*i+k]),a=see(p.map((v,k)=>v+lean[k])),b=see(p.map((v,k)=>v-lean[k]));list.push([see(p)[3],()=>{const near=clamp(1.05-(see(p)[3]+6)/17,.18,1),c=COLOR[s.kind[i]];g.globalAlpha=near;line(g,[b,a],rgb(c,.55),2.2);g.fillStyle=rgb(c,1.1);g.beginPath();g.arc(a[0],a[1],2.7,0,7);g.fill();g.globalAlpha=1}])});
   s.bodies.forEach(b=>{const q=see(b);list.push([q[3],()=>{ball(g,q[0],q[1],1.55*q[2],[128,140,156]);g.strokeStyle="rgba(230,242,250,.5)";g.lineWidth=1.2;g.beginPath();g.arc(q[0],q[1],1.55*q[2],0,7);g.stroke()}])});g.lineCap="round";list.sort((a,b)=>b[0]-a[0]).forEach(q=>q[1]());g.lineCap="butt";
   g.fillStyle="#cfe0ea";g.font="12px system-ui,sans-serif";g.textAlign="center";g.fillText("the bright end of each pair is its matter end",W/2,H-12)
  }
  function stage(){const [g,W,H]=fit($("KindsStage")),sky=g.createLinearGradient(0,0,0,H);sky.addColorStop(0,"#050f1a");sky.addColorStop(1,"#0b2033");g.fillStyle=sky;g.fillRect(0,0,W,H);if(look()==="two")twoPairs(g,W,H);else seaOf(g,W,H)}

  // --- What it says ------------------------------------------------------------------------------
  const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)},tens=v=>{const p=Math.round(Math.log10(v));return p>=0?String(10**p):"10⁻"+[...String(-p)].map(c=>"⁰¹²³⁴⁵⁶⁷⁸⁹"[c]).join("")};
  const small=v=>{const p=Math.floor(Math.log10(Math.abs(v)));return p>=-2?num(v,3):`${num(v/10**p,1)} × 10⁻${[...String(-p)].map(c=>"⁰¹²³⁴⁵⁶⁷⁸⁹"[c]).join("")}`},energy=(m,d)=>-D.balls[String(m)===String(Math.round(m))?m.toFixed(1):String(m)][O.apart.indexOf(d)],times=(m,d)=>energy(m,d)/energy(m,2*d);
  function readings(){
   if(look()==="two"){
    const f=forces(...both(),pair(),matter()),size=Math.hypot(...f.all),part=size/f.push,mix=pair()[0]!==pair()[1];$("KindsMeterOf").textContent="All the forces together, next to the push";$("KindsMeter").textContent=pct(part,0);
    $("KindsSum").textContent=`Along the line between the pairs, the ends push with ${num(f.push,2)} and pull with ${num(f.pull,2)}. Across it there is ${num(Math.hypot(f.all[1],f.all[2]),2)}.`;
    const words=mix&&matter()===1?"Every push has a pull beside it, just as strong. So nothing is left, however they turn and however far apart they are.":mix&&matter()>0?"The matter force is weaker, so it only takes away part of the electric force. What is left acts as between any two dipoles: now this way, now that way, and it fades fast as you move them apart.":mix?"With no matter force, these are two plain electric dipoles. The push and the pull nearly cancel, and what is left depends on how they point.":matter()===0?"With no matter force, these are two plain electric dipoles.":"Two of a kind push and pull each other in both ways at once, and the two forces add up. But the ends still cancel in part, and more and more as you move them apart. So what is left fades fast.";
    if($("KindsSay").textContent!==words)$("KindsSay").textContent=words
   }else{
    const d=gap(),m=matter();$("KindsMeterOf").textContent="Twice as far apart, the energy that holds them is";$("KindsMeter").textContent=num(times(m,d),0)+" × less";
    $("KindsSum").textContent=`With gravity it would be 2 × less. It takes ${small(energy(m,d))} of one pair’s quantum to pull them right apart from here.`;const words=m===1?"Each kind only feels its own kind now, so this is two seas in one place. Together they press the bodies together, and it fades as fast as with one kind.":m>0?"Both forces are at work between all the pairs. It makes the push a little stronger or weaker, but it fades as fast.":"With no matter force the two kinds are the same. This is the usual van der Waals force, made by a sea of pairs.";
    if($("KindsSay").textContent!==words)$("KindsSay").textContent=words
   }
   charts()
  }
  const decades=(a,b)=>Array.from({length:b-a+1},(_,i)=>10**(a+i));
  function charts(){
   const [g,W,H]=fit($("KindsLine"));
   if(look()==="two"){
    const {rows}=average(),A=axes(g,W,H,{x0:Math.log(1.15),x1:Math.log(6.2),y0:1e-3,y1:10,log:true,yt:decades(-3,1),yf:tens,xt:[1.5,2,3,4,6].map(Math.log),xf:v=>num(Math.exp(v),Math.exp(v)%1>.1?1:0),xl:"How far apart, in lengths of a pair"}),X=d=>A.x(Math.log(d)),Y=v=>A.y(clamp(v,1e-3,10));
    line(g,rows.map(r=>[X(r[0]),Y(r[2])]),PUSH,2.4);tag(g,"the push alone",X(4)+6,Y(rows.find(r=>r[0]>3.95)[2])-12,PUSH,"left");const none=rows[0][1]<1e-9;if(none)tag(g,"all together: nothing at all",A.right-4,A.bottom-10,css("--sea"));else{line(g,rows.filter(r=>r[1]>1e-3).map(r=>[X(r[0]),Y(r[1])]),css("--sea"),2.6);tag(g,"all together",X(2.4)-8,Y(rows.find(r=>r[0]>2.35)[1])+14,css("--sea"))}
    const c=rows.at(-1)[2]*36;line(g,rows.map(r=>[X(r[0]),Y(c/r[0]**2)]),css("--sub"),1.5,[6,5]);tag(g,"dashed: as gravity",A.right-4,A.T+12,css("--sub"));const f=forces(...both(),pair(),matter()),v=Math.hypot(...f.all);if(v>1e-3){g.fillStyle=css("--sea");g.beginPath();g.arc(X(far()),Y(v),4.5,0,7);g.fill()}
   }else seaCurves(g,W,H,[matter()],gap())
  }
  function seaCurves(g,W,H,all,mark){
   const A=axes(g,W,H,{x0:Math.log(3.9),x1:Math.log(16.5),y0:1e-7,y1:.1,log:true,yt:[1e-7,1e-5,1e-3,1e-1],yf:tens,xt:[4,6,8,12,16].map(Math.log),xf:v=>num(Math.exp(v),0),xl:"How far apart, in gaps between pairs"}),X=d=>A.x(Math.log(d)),e=energy(1,4),paints=["--sub","--amber","--ink","--lilac","--sea"];
   line(g,O.apart.map(d=>[X(d),A.y(e*4/d)]),css("--sub"),1.6,[6,5]);tag(g,"as gravity",A.right-4,A.y(e/4)-8,css("--sub"));
   all.forEach(m=>line(g,O.apart.map(d=>[X(d),A.y(energy(m,d))]),css(all.length>1?paints[O.matter.indexOf(m)]:"--sea"),2.2));if(all.length>1)all.forEach((m,i)=>tag(g,`matter force ${pct(m,0)}`,A.L+8,A.bottom-10-15*(all.length-1-i),css(paints[O.matter.indexOf(m)]),"left"));else tag(g,"energy to pull them apart",A.L+8,A.bottom-10,css("--sea"),"left");
   if(mark){g.fillStyle=css("--sea");g.beginPath();g.arc(X(mark),A.y(energy(all[0],mark)),4.8,0,7);g.fill()}
  }
  function law(){const [g,W,H]=fit($("KindsSeaLine"));seaCurves(g,W,H,[0,.5,1])}
  function controls(){
   const two=look()==="two",f=num(far(),1)+" lengths",s=gap()+" gaps",m=pct(matter(),0);for(const [id,on] of [["PairBar",two],["FarBar",two],["StillBar",two],["GapBar",!two]])$("Kinds"+id).hidden=!on;$("KindsLine").setAttribute("aria-label",two?"How the force goes down with distance, next to one that goes down as gravity does":"How the energy that holds the two bodies together goes down with distance, next to one that goes down as gravity does");root.querySelectorAll(".blKindsTwo").forEach(e=>{e.hidden=!two});
   $("KindsFarOut").textContent=f;$("KindsFar").setAttribute("aria-valuetext",f);$("KindsGapOut").textContent=s;$("KindsGap").setAttribute("aria-valuetext",s);$("KindsMatterOut").textContent=m;$("KindsMatter").setAttribute("aria-valuetext",m);
   $("KindsNote").textContent=two?"Drag, or use the arrow keys, to turn the view. Between every two ends, one line is the electric force and one the matter force. Thick lines are strong. A yellow arrow is what is left. The chart is for pairs that point at random: the push on average, and the typical size of all the forces together.":"Drag, or use the arrow keys, to turn the view. The jitter is worked out as you watch. The push it makes is far smaller than the jitter, so that comes from our sum."
  }
  function draw(){if(look()==="sea"&&stale())begin();stage();readings();law()}
  function tick(dt){
   if(look()==="two"){if(!still())time+=dt}else{if(stale())begin();const t=performance.now();owed=Math.min(.5,owed+dt*4);while(owed>=Sea.STEP){sea.advance();owed-=Sea.STEP;if(performance.now()-t>16)break}}
   stage();readings();return true
  }
  function stand({at="two",kind="mix",strong=4,d=2,g=6,hold=false}={}){$("KindsLook").value=at;$("KindsPair").value=kind;$("KindsMatter").value=strong;$("KindsFar").value=d;$("KindsGap").value=g;$("KindsStill").checked=hold;controls();draw();if(!playing)toggle()}
  const looks={mix:()=>stand(),like:()=>stand({kind:"electron"}),weak:()=>stand({strong:2}),sea:()=>stand({at:"sea"})};
  function setup(){
   for(const k of ["Look","Pair","Far","Gap","Matter","Still"])$("Kinds"+k).onchange=change;for(const k of ["Far","Gap","Matter"])$("Kinds"+k).oninput=change;$("KindsAgain").onclick=()=>{time=0;if(look()==="sea")begin();if(!playing)toggle();else draw()};
   const c=$("KindsStage"),turn=()=>{if(!playing)stage()},set=(a,b)=>{view[look()]=[clamp(a,-1.5,1.5),clamp(b,-1.3,1.3)];turn()};c.onpointerdown=e=>{if(e.button)return;drag=[e.clientX,e.clientY,...view[look()]];c.setPointerCapture(e.pointerId)};c.onpointermove=e=>{if(drag)set(drag[2]-(e.clientX-drag[0])*.006,drag[3]+(e.clientY-drag[1])*.006)};c.onpointerup=c.onpointercancel=()=>{drag=null};
   c.onkeydown=e=>{const d={ArrowLeft:[.12,0],ArrowRight:[-.12,0],ArrowUp:[0,-.1],ArrowDown:[0,.1]}[e.key];if(!d)return;e.preventDefault();const [a,b]=view[look()];set(a+d[0],b+d[1])};
   for(const k of ["Mix","Like","Weak","Sea"])$("Kinds"+k+"Show").onclick=looks[k.toLowerCase()];controls();words()
  }
  function words(){
   const share=(a,b)=>num(a/b,0)+" times less";
   $("KindsHonest").textContent=`Worked out in your browser as you watch. The two pairs are drawn as if held, and turned about without a plan. In the sea, each pair leans out and is pulled back as if by a spring, and the others make it lean too. They have the least jitter they can have together, half a quantum in each way to swing. The two bodies take the place of ${O.takes} pairs each, as many of one kind as of the other.`;
   $("KindsLeftSay").textContent="Fleming gives the two forces the same constants (p. 118 and 119), and that makes them as strong as each other. If the matter force is weaker, part of the electric force is left. But that is the force between two dipoles. If they point at random, it pulls as often as it pushes. And far apart it goes down as 1/distance⁴.";
   $("KindsSeaSay").textContent=`We worked out how the energy of the jitter changes with how far apart two bodies are, by a sum over every way that the pairs can swing. The bodies are pushed together. But from ${O.apart.at(-1)/2} to ${O.apart.at(-1)} gaps apart, the energy that holds them gets ${num(times(1,8),0)} times smaller with the matter force as strong as the electric one, and ${num(times(0,8),0)} times smaller with none. It goes down nearly as 1/distance⁶ either way, and the force as 1/distance⁷. With gravity the energy would halve.`;
   for(const m of O.matter)fill("KindsRows",[`Matter force ${pct(m,0)} as strong`,share(energy(m,8),energy(m,16))]);
   for(const [k,e] of Object.entries(D.ease))fill("KindsRows",[`Pairs that lean ${+k<O.ease?num(O.ease/k,0)+" times less":num(k/O.ease,1)+" times more"} easily`,share(e[4],e[12])]);
   const one=Object.values(D.mixed).map(v=>Math.max(...v.map(r=>Math.abs(r[1]/r[0]))));
   $("KindsMixedSay").textContent=`From 8 to 16 gaps apart. Exactly 1/distance⁶ would be 64 times. The grid has the two kinds taking turns. We also put them down at random and took out single pairs. With both forces as strong, one of each kind ${Math.max(...one)<1e-6?"didn’t feel each other at all":"hardly felt each other"} there either.`
  }
  function show(part){(looks[part]??looks.mix)()}
  return {draw,tick,start(){if(look()==="sea"&&stale())begin()},setup,show}
 })();
