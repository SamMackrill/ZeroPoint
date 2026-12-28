// --- Can a knot in the pairs hold itself together? ---
const knotData=/*KNOTS*/;
const knotted=(()=>{
 const D=knotData,{Pairs,link,toward,TAU}=KnotsWorld,{sin,cos,sqrt,min,max,abs,ceil,floor,round,hypot,PI}=Math,clamp=(v,a,b)=>max(a,min(b,v));
 const PLUS="#ffaa6e",MINUS="#aae8ff",COLORS=[[255,196,110],[96,214,196],[201,173,255],[255,143,125],[143,208,255],[166,224,140]],GRID={seven:.36},SIZE={one:4.1,double:4.3,two:5,three:5.4,seven:5.4,join:5.2},LEAN=.95,LOOK=.5;
 const NAMES={one:"one ring",double:"Williamson’s double loop",two:"a ring with two twists",three:"a ring with three twists",seven:"a trefoil",join:"two rings"},TIMES=["","once","twice","three times","four times","five times","six times","seven times"];
 let kind="double",s=null,seed=1,steps=0,owed=0,trace=[],calmed=false,torn=[],tied=0,pieces=1,shaken=0,drawn=null,look=null,yaw=LOOK,tilt=LEAN,turned=false,job=0,busy=false,goal=0,gone=false,zoom=0;
 const put=(k,t)=>{const e=$("Knot"+k);if(e.textContent!==t)e.textContent=t},value=k=>$("Knot"+k).value,lean=()=>+value("Lean")*PI/180,many=()=>+value("Many"),costs=()=>$("KnotCosts").checked;
 const single=()=>D.live[String(GRID[kind]??.3)].energy,ways=(n=many())=>Array.from({length:n},(_,i)=>toward(lean(),.7+i*TAU/n));

 // --- What goes on ----------------------------------------------------------------------------------
 function begin(){++job;++seed;busy=false;s=new Pairs({kind,h:GRID[kind]??.3,bare:!costs()});steps=owed=goal=shaken=0;trace=[];torn=[];calmed=gone=false;drawn=null;zoom=0;count()}
 /** How often any two loops are linked, and how often each goes round before it closes */
 function count(){const [a,b]=[.7,.7+PI].map(t=>s.loops(toward(1.75,t)));let l=0;for(const p of a)for(const q of b)l+=link(p,q);tied=torn.length?0:abs(round(l));pieces=a.length;gone=!a.length&&!b.length&&!torn.length&&steps>3}
 function step(){
  const e=s.step();steps++;trace.push([steps,e/single()]);if(trace.length>1500)trace.splice(0,500);
  if(steps%10===0){torn=shaken||s.bare?s.charges():[];count()}
  // At rest once the energy has stopped falling
  if(trace.length>45&&abs(trace.at(-45)[1]-trace.at(-1)[1])<4e-4||gone)calmed=true
 }
 const wake=()=>{calmed=false;trace=trace.slice(-300);s.last=Infinity};
 function shake(much){if(!s)return;s.shake(much,++seed);shaken=much;torn=s.charges();wake();trace.push([steps,s.push()/single()]);count();if(!playing){if(calm())ahead(150);else toggle()}draw()}
 function forward(dt){
  owed+=dt*45*+value("Pace");const t=performance.now();while(owed>=1&&!calmed){if(performance.now()-t>20){owed=min(owed,1);break}step();owed--}if(calmed)owed=0
 }
 function tick(dt){if(!s)begin();++job;busy=false;goal=0;const n=steps;dt=clamp(dt,0,.05);forward(dt);if(!turned&&!look)yaw+=.16*dt;if(steps!==n||!turned||look)draw();return true}
 /** Work ahead a little at a time, so that the page doesn't stop. If the view is hidden, wait until it is drawn again. */
 function ahead(n){goal=steps+n;const mine=++job;busy=true;const go=()=>{if(mine!==job)return;if($("View_knots").hidden){busy=false;return}const t=performance.now();while(steps<goal&&!calmed&&performance.now()-t<30)step();if(steps<goal&&!calmed)setTimeout(go,0);else{goal=0;busy=false;draw()}};setTimeout(go,0)}

 // --- The picture ------------------------------------------------------------------------------------
 const write=(g,t,x,y,c="#cfe0ea",px=12,side="center")=>{g.font=`600 ${px}px system-ui,sans-serif`;g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.85)";g.strokeText(t,x,y);g.fillStyle=c;g.fillText(t,x,y)};
 /** The world w in a box of W by H pixels. `loops` holds what w.loops gives for each way. */
 function scene(g,W,H,w,{turn=yaw,tip=tilt,show="loops",loops=[],ways=[],size=4.5,charges=[]}={}){
  const a=cos(turn),b=sin(turn),c=cos(tip),d=sin(tip),k=min(W,H*1.25)/2/size,cx=W/2,cy=H/2,items=[],at=(x,y,z)=>{const q=a*y-b*x;return [cx+(a*x+b*y)*k,cy-(z*c+q*d)*k,z*d-q*c]},shade=z=>clamp(.62+.38*z/size*1.3,.28,1);
  const pair=(x,n,l,f=1)=>{const p=at(...x),q=at(x[0]+l*n[0],x[1]+l*n[1],x[2]+l*n[2]),m=at(x[0]-l*n[0],x[1]-l*n[1],x[2]-l*n[2]);items.push([p[2]+.12,()=>{g.globalAlpha=f*shade(p[2]);g.lineCap="round";for(const [e,color] of q[2]>m[2]?[[m,MINUS],[q,PLUS]]:[[q,PLUS],[m,MINUS]]){g.strokeStyle=g.fillStyle=color;g.lineWidth=max(1.2,.055*k);g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(e[0],e[1]);g.stroke();g.beginPath();g.arc(e[0],e[1],max(1.6,.085*k),0,TAU);g.fill()}g.globalAlpha=1}])};
  if(show!=="slice")loops.forEach((all,i)=>{
   const C=COLORS[i%COLORS.length],r=.085*k;
   for(const path of all){
    const n=path.length/3,P=Array.from({length:n},(_,j)=>at(path[3*j],path[3*j+1],path[3*j+2]));
    for(let j=path.open?1:0;j<n-(path.open?1:0);j++){
     const u=P[(j+n-1)%n],p=P[j],v=P[(j+1)%n],x0=(u[0]+p[0])/2,y0=(u[1]+p[1])/2,x1=(p[0]+v[0])/2,y1=(p[1]+v[1])/2;
     items.push([p[2],()=>{const f=shade(p[2]),A=1/(hypot(p[0]-x0,p[1]-y0)||1),B=1/(hypot(x1-p[0],y1-p[1])||1),L=hypot(x1-x0,y1-y0)||1,X=(y0-y1)/L,Y=(x1-x0)/L,lit=-(.3*X+.4*Y)*r,draw=(w,c,dx=0,dy=0,a=0,b=0)=>{g.strokeStyle=c;g.lineWidth=w;g.beginPath();g.moveTo(x0+dx-a*(p[0]-x0),y0+dy-a*(p[1]-y0));g.quadraticCurveTo(p[0]+dx,p[1]+dy,x1+dx+b*(x1-p[0]),y1+dy+b*(y1-p[1]));g.stroke()};g.lineCap="butt";draw(2*r+3.5,"rgba(4,12,22,.9)");draw(2*r,`rgb(${C.map(v=>round(v*f*.86))})`,0,0,A,B);draw(.7*r,`rgb(${C.map(v=>round(min(255,(v+(255-v)*.55)*f)))})`,lit*X,lit*Y,A,B)}])
    }
    // The pairs on it, which all point the same way
    if(show!=="only"){const each=max(3,round(1.15/(path.length?hypot(path[3]-path[0],path[4]-path[1],path[5]-path[2]):1)));for(let j=0;j+each/2<n;j+=each)pair([path[3*j],path[3*j+1],path[3*j+2]],ways[i],.34)}
   }});
  if(show==="slice"||show==="all"){
   const {p,size:N,half,off,h}=w,e=size>4.6?.7:.6,m=floor(.88*size/e);for(let i=-m;i<=m;i++)for(let j=-m;j<=m;j++){if(hypot(i,j)>m+.3)continue;const x=i*e,z=j*e,X=round(x/h+half[0]),Y=round(half[1]),Z=round(z/h+half[2]);if(X<0||Z<0||X>=N[0]||Z>=N[2])continue;const o=3*(X*off[0]+Y*off[1]+Z);pair([x,0,z],[p[o],p[o+1],p[o+2]],.26,show==="all"?.55:.95)}
  }
  for(const q of charges){const p=at(...q.x),r=clamp(.24*k,8,15);items.push([p[2]+.2,()=>{const c=g.createRadialGradient(p[0]-r*.35,p[1]-r*.4,r*.1,p[0],p[1],r);for(const [v,t] of q.q>0?[[0,"#ffb09a"],[.55,"#d9482f"],[1,"#7d2214"]]:[[0,"#a9ccff"],[.55,"#3a74cf"],[1,"#183a77"]])c.addColorStop(v,t);g.fillStyle=c;g.beginPath();g.arc(p[0],p[1],r,0,TAU);g.fill();g.strokeStyle="#fff";g.lineWidth=max(1.8,r*.2);g.lineCap="butt";g.beginPath();g.moveTo(p[0]-r*.5,p[1]);g.lineTo(p[0]+r*.5,p[1]);if(q.q>0){g.moveTo(p[0],p[1]-r*.5);g.lineTo(p[0],p[1]+r*.5)}g.stroke()}])}
  items.sort((p,q)=>p[0]-q[0]);for(const [,f] of items)f()
 }
 const sky=(g,W,H)=>{const q=g.createRadialGradient(W/2,H*.45,10,W/2,H*.5,W*.7);q.addColorStop(0,"#0f2940");q.addColorStop(1,"#050d18");g.fillStyle=q;g.fillRect(0,0,W,H)};
 /** Keep the loops in view. A ring that shrinks away should be seen to do so, so then we don't go nearer. */
 function near(loops){
  let r=0;if(value("Show")!=="slice")for(const all of loops)for(const q of all)for(let i=0;i<q.length;i+=3)r=max(r,hypot(q[i],q[i+1],q[i+2]));
  const to=r?clamp(1.3*r,2.8,6.5):SIZE[kind];zoom=!zoom?to:s.bare||!r&&value("Show")!=="slice"?max(zoom,to*(r?1:0)):playing?zoom+.12*(to-zoom):to;return zoom
 }
 function draw(){
  if(!s)first();if(!playing&&goal&&!busy)ahead(goal-steps);const [g,W,H]=fit($("KnotStage"));sky(g,W,H);
  const key=[steps,shaken,lean(),many()].join();if(drawn?.key!==key){const w=ways();drawn={key,ways:w,loops:w.map(v=>s.loops(v,{open:torn.length>0}))}}
  scene(g,W,H,s,{...drawn,show:value("Show"),size:near(drawn.loops),charges:torn});words()
 }

 // --- What it says ------------------------------------------------------------------------------
 function words(){
  const e=(trace.at(-1)?.[1]??s.push()/single());
  put("Left",torn.length?"–":gone?"0":String(tied));put("LeftSay",torn.length?"the pairs are torn":gone?"it is gone":tied===1?"time: like a chain":pieces>1?"times in all, on two rings":"times");put("Right",num(e,2));put("RightSay",costs()?"where one ring costs 1":"where one ring cost 1");put("Say",say(e));graph()
 }
 function say(e){
  if(gone)return s.bare?"Gone. All the pairs point up again. Nothing had to tear until the ring was smaller than the gaps between the pairs.":"Gone. All the pairs point up again.";
  if(torn.length)return `Torn. Next to each other, some pairs have come to point in nearly opposite ways, and there a plus and a minus have come up, as in “Charge in real space”. Some lines now run from the one to the other, so the loops can come undone.${calmed?" In our grid the charges are stuck where they are.":""}`;
  if(s.bare)return "Making a field costs nothing now. Then a smaller ring is always cheaper than a bigger one, so it shrinks and shrinks.";
  if(shaken&&!calmed)return "Shaken. The pairs turn back, and the loops are still linked.";
  if(!calmed)return kind==="join"?"Two rings, one above the other. They pull each other together.":"The pairs turn until nothing drives them on.";
  const back=shaken?"It is back as it was. ":"";
  if(!tied)return "The loops aren’t linked any more.";
  return back+({one:"This is the simplest knot of pairs. All those that point one way lie on one loop, and any two loops are linked like a chain. So it can’t come undone without a tear.",
   double:lean()>2.48?"Pairs that lean over this far lie on two loops, one above the other. All others lie on a loop that goes round twice.":"Each loop goes round twice before it closes. That is the way that Williamson’s light goes in his electron. Here it is pairs that hold it, and they stay so by themselves.",
   two:"Each loop goes round once, but any two are wound round each other twice. This costs less than the double loop. The double loop can’t change into it by itself, as it would have to get over a hill first.",
   three:"With three twists the ring bends out of its plane. A straight belt does the same if you twist it too far.",
   seven:lean()>1.02?"All the loops are trefoil knots, and any two of them are linked seven times.":"Pairs that lean over less than this knot lie on two loops, and not on one.",
   join:"The two rings have become one double loop, like Williamson’s, and that costs less than two rings apart."}[kind])
 }
 function graph(){
  const [g,W,H]=fit($("KnotLine")),t0=trace[0]?.[0]??0,t1=max(t0+150,trace.at(-1)?.[0]??0),top=max(1.2,...trace.map(p=>p[1])),y1=top>8?ceil(top/4)*4:top>4?ceil(top/2)*2:ceil(top),S=axes(g,W,H,{x0:t0,x1:t1,xt:[0,.5,1].map(f=>t0+f*(t1-t0)),xf:v=>num(v,0),y0:0,y1,yt:[0,y1/2,y1],yf:v=>num(v,y1%2?1:0),xl:"Steps"}),apart={one:1,double:2,two:2,join:2,three:3,seven:7}[kind];
  if(apart<=y1)line(g,[[S.x(t0),S.y(apart)],[S.x(t1),S.y(apart)]],css("--sub"),1.4,[4,4]);line(g,trace.map(p=>[S.x(p[0]),S.y(p[1])]),css("--sea"),2.2);
  put("KeyApart",`dashed: ${["","one ring at rest","two rings, far apart","three rings, far apart"][apart]??"seven rings, far apart"}`);$("KnotLine").setAttribute("aria-label",`What the knot costs, step by step. Now it is ${$("KnotRight").textContent}, where one ring costs 1.`)
 }

 // --- Controls ------------------------------------------------------------------------------------
 function controls(){kind=value("Kind");const t=`${value("Lean")}°`;put("LeanOut",t);$("KnotLean").setAttribute("aria-valuetext",`${value("Lean")} degrees`)}
 function first(){controls();begin();if(calm())ahead(kind==="join"?300:220)}
 const restart=()=>{first();draw()},run=()=>{first();if(calm()&&playing)pause();draw();if(!playing&&!calm())toggle()};
 function see(q){yaw=LOOK;tilt=LEAN;turned=false;$("KnotCosts").checked=true;for(const [k,v] of Object.entries({Show:"loops",Lean:95,Many:3,Pace:1,...q}))$("Knot"+k).value=String(v);run()}
 const looks={double:()=>see({Kind:"double",Many:2}),one:()=>see({Kind:"one"}),two:()=>see({Kind:"two",Many:2}),seven:()=>see({Kind:"seven",Many:2}),join:()=>{see({Kind:"join",Many:2});tilt=.3},shrink:()=>{see({Kind:"double",Many:2});shrink()}};
 /** Let it settle, and then take away what it costs to make a field */
 function shrink(){s.run(130);steps=130;$("KnotCosts").checked=false;cost();draw()}
 function cost(){s.bare=!costs();s.v.fill(0);torn=[];shaken=0;wake();if(!playing){if(calm())ahead(16);else toggle()}draw()}
 function setup(){
  $("KnotKind").onchange=()=>{$("KnotCosts").checked=true;restart()};for(const k of ["Lean","Many","Show"])$("Knot"+k).oninput=()=>{controls();draw()};
  $("KnotAgain").onclick=()=>{$("KnotCosts").checked=true;run()};$("KnotShake").onclick=()=>shake(.3);$("KnotHard").onclick=()=>shake(.6);$("KnotCosts").onchange=()=>s?cost():first();
  for(const k of Object.keys(looks))$("Knot"+k[0].toUpperCase()+k.slice(1)+"Show").onclick=looks[k];
  const c=$("KnotStage");c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);look=[e.pointerId,e.clientX,e.clientY,yaw,tilt];turned=true};
  c.onpointermove=e=>{if(look?.[0]!==e.pointerId)return;yaw=look[3]-(e.clientX-look[1])*.008;tilt=clamp(look[4]+(e.clientY-look[2])*.006,-PI/2,PI/2);if(!playing)draw()};
  c.onpointerup=c.onpointercancel=c.onlostpointercapture=()=>{look=null};
  c.onkeydown=e=>{const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(!d)return;e.preventDefault();turned=true;yaw-=.1*d[0];tilt=clamp(tilt-.08*d[1],-PI/2,PI/2);draw()};controls();
  const E=D.rest.one.energy,F=D.fine.one.energy;
  for(const [k,name] of [["one","One ring"],["double","Williamson’s double loop"],["two","A ring with two twists"],["three","A ring with three twists"],["seven","A trefoil"]]){const at=D.shape[k].loops.find(l=>l[0]===90)[1];fill("KnotKindRows",[name,num(D.fine[k].energy,2),num(D.set.others[k],2),num(D.fine[k].energy/F,2),String(round(D.shape[k].link)),TIMES[at[0][0]]])}
  for(const m of D.set.shakes){const rows=D.shaken.filter(r=>r[0]===m).map(r=>r[2]),whole=rows.filter(r=>!r[1]);const e=rows.map(r=>r[0]/D.rest.double.energy);fill("KnotShakeRows",[`${num(min(...e),1)} to ${num(max(...e),1)} times`,`${whole.length} of ${rows.length}`,`${rows.filter(r=>!r[3]&&abs(r[4]-2)<.1).length} of ${rows.length}`])}
  put("Cheaper",num(100*(1-D.rest.double.energy/2/E),0)+"%");put("CheaperTwo",num(100*(1-D.rest.two.energy/2/E),0)+"%");// If a charge is a place that all pairs point away from, one unit of energy for one unit of length is e²/4πε₀ × 32π²√2 / 8π = 25.6 MeV fm.
  put("Size",String(10*round(2.56*D.fine.double.energy/.511*D.shape.double.core)));put("Hill",num(100*(D.rest.double.energy/D.rest.two.energy-1),0)+"%")
 }
 function show(part){(looks[part]??looks.double)()}
 return {draw,tick,start(){if(!s)first()},setup,show,scene,Pairs}
})();
