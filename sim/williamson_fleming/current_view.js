// --- Is magnetism spinning pairs? ---
const currentData=/*CURRENT*/;
const rowland=(()=>{
 const D=currentData,{Beside,Through,Wheels,magnet}=CurrentWorld,TAU=2*Math.PI,{sin,cos,min,max,abs,floor,round,hypot,PI}=Math,clamp=(v,a,b)=>max(a,min(b,v));
 const PLUS="#ffaa6e",MINUS="#aae8ff",SEA="#4ddac8",WARM="#ff9d7a",GOLD="#ffe08a",WIDE=16,WAIT=8,TENTH=10/TAU,TURN=180/PI,FIELD=.022,SOON=3;
 let kind="beside",one=false,sim=null,twins=[],seed=1,rest=0,trace=[];
 const put=(k,s)=>{const e=$("Cur"+k);if(e.textContent!==s)e.textContent=s},value=k=>$("Cur"+k).value,sign=()=>+value("Sign"),crowd=()=>2**+value("Crowd"),pull=()=>2**+value("Pull"),twist=()=>+value("Twist"),spin=()=>+value("Spin");
 const signed=(v,d=1)=>(v<0?"−":"")+num(abs(v),d),mark=()=>one?"one":kind;

 // --- What goes on ----------------------------------------------------------------------------------
 function begin(){
  ++seed;rest=0;trace=[];
  if(kind==="into"){sim=null;twins=[1,-1].map((s,i)=>new Through({sign:s,spin:spin(),seed:2*seed+i}));return}
  twins=[];sim=kind==="wheels"?new Wheels({gaps:value("Gaps"),sign:sign(),crowd:crowd(),seed}):new Beside(one?{one,sign:sign(),pull:pull()}:{gaps:value("Gaps"),kind:value("KindOf"),sign:sign(),crowd:crowd(),pull:pull(),twist:twist(),seed})
 }
 /** Which pairs stand nearest to the middle of the picture, just above the wire */
 const middle=()=>sim.high*sim.length+sim.length/2;
 function forward(dt){
  if(kind==="into"){if(twins.every(s=>s.over)){rest+=dt;if(rest>3)begin()}else for(const s of twins)s.advance(dt);return}
  if(kind==="wheels"){sim.advance(3*dt);return}
  if(one&&sim.gone>WIDE/2+6){rest+=dt;if(rest>2)begin();return}
  const before=sim.time;sim.advance(dt);if(one){const g=sim.gone,k=middle();trace.push([g-.5,sim.turned[k]*TURN])}else if(before<WAIT&&sim.time>=WAIT)sim.mark()
 }
 function tick(dt){if(!sim&&!twins.length)begin();forward(clamp(dt,0,.05)*(one?2.6:1.5)*+value("Pace"));draw();return true}

 // --- The stage --------------------------------------------------------------------------------------
 const write=(g,s,x,y,c="#cfe0ea",size=12,side="center")=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.85)";g.strokeText(s,x,y);g.fillStyle=c;g.fillText(s,x,y)};
 /** A pair. The ends leave a streak behind them, longer the faster it turns. */
 function pair(g,x,y,l,a,w,b=1){
  const c=cos(a),s=sin(a),back=clamp(w*.32,-1.5,1.5);
  for(const [k,color] of [[1,PLUS],[-1,MINUS]]){const q=k>0?a:a+PI,X=x+k*l*c,Y=y-k*l*s;g.strokeStyle=color;if(abs(back)>.06){g.globalAlpha=.38*b;g.lineWidth=l*.22;g.beginPath();g.arc(x,y,l,-q,-(q-back),back<0);g.stroke()}g.globalAlpha=b;g.lineWidth=max(1.3,l*.13);g.beginPath();g.moveTo(x,y);g.lineTo(X,Y);g.stroke();g.fillStyle=color;g.beginPath();g.arc(X,Y,l*.24,0,TAU);g.fill()}
  g.globalAlpha=1
 }
 function charge(g,x,y,r,s){g.fillStyle=s>0?"#d4543f":"#3d7dd8";g.beginPath();g.arc(x,y,r,0,TAU);g.fill();g.fillStyle="#fff";g.fillRect(x-r*.55,y-r*.13,r*1.1,r*.26);if(s>0)g.fillRect(x-r*.13,y-r*.55,r*.26,r*1.1)}
 /** A field that points out of the picture (a dot) or into it (a cross) */
 function sight(g,x,y,r,s,color=GOLD){g.strokeStyle=g.fillStyle=color;g.lineWidth=2;g.beginPath();g.arc(x,y,r,0,TAU);g.stroke();if(s>0){g.beginPath();g.arc(x,y,r*.28,0,TAU);g.fill()}else if(s<0){const d=r*.7;line(g,[[x-d,y-d],[x+d,y+d]],color,2);line(g,[[x-d,y+d],[x+d,y-d]],color,2)}}
 function sky(){const [g,W,H]=fit($("CurStage")),q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,"#050f1a");q.addColorStop(1,"#0b2033");g.fillStyle=q;g.fillRect(0,0,W,H);return [g,W,H]}
 function besideStage(){
  const [g,W,H]=sky(),small=W<480,side=one?0:small?34:62,k=min((W-side)/WIDE,H/(2*sim.high+.1)),from=(sim.length-WIDE)/2,X=x=>(W-side-k*WIDE)/2+(x-from)*k,Y=y=>H/2-y*k,l=.3*k;
  g.fillStyle="rgba(120,160,185,.16)";if(!one)g.fillRect(0,Y(0)-.2*k,W-side,.4*k);
  for(let i=0;i<sim.x.length;i++){const x=sim.x[i];if(x>from&&x<from+WIDE)pair(g,X(x),Y(sim.y[i]),l,sim.angle[i],sim.spin[i],one&&i===middle()?1:.86)}
  g.save();g.beginPath();g.rect(0,0,W-side,H);g.clip();for(const x of sim.places()){const q=X(x);if(q>-k&&q<W-side+k)charge(g,q,Y(0),(sim.crowd>2?.14:.2)*k,sim.sign)}g.restore();
  if(one){const i=middle();g.strokeStyle=GOLD;g.lineWidth=1.5;g.beginPath();g.arc(X(sim.x[i]),Y(sim.y[i]),.46*k,0,TAU);g.stroke();return}
  const x=W-side/2,r=small?9:13;write(g,"compass",x,Y(1.6)-r-8,GOLD,small?8:12);sight(g,x,Y(1.6),r,sim.sign);sight(g,x,Y(-1.6),r,-sim.sign);if(sim.time<WAIT)write(g,"settling down …",10,18,"#9fc0d2",12,"left")
 }
 function intoStage(){
  // Seen from the side: the charges go to the right here, and to the left of their way is up
  const [g,W,H]=sky(),s=twins[0],k=min(W/(s.tall+7.5),H/(s.wide+1.4)),X=y=>k*(y+4.2),Y=x=>H/2+x*k;
  for(let i=0;i<s.pairs;i++){const [x,y]=s.place(i);pair(g,X(y),Y(x),.27*k,s.angle[i]-PI/2,s.w[i],.5)}
  for(const [t,c] of [[twins[0],"212,84,63"],[twins[1],"61,125,216"]]){for(const q of t.trails)line(g,q.map(([x,y])=>[X(y),Y(x)]),`rgba(${c},.34)`,1.1);t.at.forEach(q=>{g.fillStyle=`rgb(${c})`;g.beginPath();g.arc(X(q.y),Y(q.x),2.2,0,TAU);g.fill()})}
  const field=FIELD*spin();for(const [q,c] of [[1,"#ff9d7a"],[-1,"#9cc4ff"]])if(field)line(g,magnet(q,field).map(([x,y])=>[X(y),Y(x)]),c,2,[6,5]);
  for(const [t,c] of [[twins[0],"#ff7f66"],[twins[1],"#6aa8ff"]]){const m=average(t);if(m.length>1)line(g,m.map(([x,y])=>[X(y),Y(x)]),c,4.5)}
  charge(g,X(-4)+4,Y(-.35),.24*k,1);charge(g,X(-4)+4,Y(.35),.24*k,-1);write(g,"thick: the mean of 40 charges · dashed: in a magnet",10,H-10,"#cfe0ea",W<480?9:12,"left")
 }
 /** The mean path of all charges in a field, by how far up they are */
 function average(t){const out=[],top=min(...t.at.map(q=>q.y));for(let y=-4;y<=min(top,t.tall+2);y+=.5){let s=0;for(const q of t.trails){let i=q.findIndex(p=>p[1]>=y);if(i<0)i=q.length-1;s+=q[i][0]}out.push([s/t.many,y])}return out}
 function wheelsStage(){
  const [g,W,H]=sky(),k=min(W/sim.length,H/(2*3.3)),X=x=>(W-k*sim.length)/2+x*k,Y=y=>H/2-y*k;g.fillStyle="rgba(120,160,185,.16)";g.fillRect(0,Y(0)-.2*k,W,.4*k);
  for(let j=-3;j<3;j++)for(let i=0;i<2*sim.length;i++){
   const x=.25+.5*i,y=j+.5+(j<0?-.12:.12),odd=(i+(j&1))&1;
   if(odd){const w=sim.wheel(x,y),r=.24*k,b=clamp(abs(w.spin)*1.6,.12,1),c=w.spin>0?"77,218,200":"200,150,255";g.fillStyle=`rgba(${c},${.12+.2*b})`;g.strokeStyle=`rgba(${c},${.25+.7*b})`;g.lineWidth=1.8;g.beginPath();g.arc(X(x),Y(y),r,0,TAU);g.fill();g.stroke();for(let q=0;q<4;q++){const a=-w.angle+q*TAU/4;line(g,[[X(x),Y(y)],[X(x)+r*cos(a),Y(y)+r*sin(a)]],g.strokeStyle,q?1.1:2.4)}}
   else{const [u,v]=sim.lean(x,y),e=hypot(u,v),b=clamp(e*.9,.12,1);pair(g,X(x),Y(y),.1*k+.12*k*b,Math.atan2(v,u),0,.25+.75*b)}
  }
  for(const x of sim.charges)charge(g,X(x),Y(0),.2*k,sim.sign);
  write(g,sim.sign>0?"above: anticlockwise, out of the picture":"above: clockwise, into the picture",10,18,sim.sign>0?SEA:"#c896ff",12,"left")
 }
 const SHOWS={one:"One charge that goes past pairs of the aether, above and below its track",beside:"Pairs of the aether above and below a row of charges that move to the right",into:"The tracks of forty plus and forty minus charges that go to the right through pairs that turn, their mean tracks, and where a magnet would send them",wheels:"Pairs that lean and wheels that spin between them, above and below a wire with charges that move to the right"};
 /** The first time, and if things shouldn’t move by themselves, go on to where there is something to see */
 function first(){begin();if(calm())settle()}
 function draw(){
  if(!sim&&!twins.length)first();const s=SHOWS[mark()];if($("CurStage").getAttribute("aria-label")!==s)$("CurStage").setAttribute("aria-label",s);({beside:besideStage,into:intoStage,wheels:wheelsStage})[kind]();words()
 }

 // --- What it says ------------------------------------------------------------------------------
 const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)},way=v=>v>0?"out ⊙":v<0?"in ⊗":"none";
 const both=()=>{const q=sim.rates(),n=q.length;return Array.from({length:n/2},(_,i)=>({y:q[n/2+i].y,rate:(q[n/2+i].rate-q[n/2-1-i].rate)/2}))},key=q=>{const s=q.map(([c,t])=>`<span><i style="background:${c}"></i>${t}</span>`).join("");if($("CurKey").innerHTML!==s)$("CurKey").innerHTML=s};
 function words(){
  if(one){
   const t=sim.turned[middle()]*TURN,p=pull();const past=sim.gone>SOON;put("Top","The marked pair has turned by");put("Left",signed(t,0)+"°");put("LeftSay","anticlockwise counts as plus");put("Right","180°");put("RightSay","if it kept in line with the charge");
   put("Say",!past?"The charge comes up from the left. At first the pair is in line with it.":p>=4?"The pair kept in line with the charge, so it turned half round. That is Fleming’s Figure 6-14. The pairs below turned the other way.":p>=2?"The pair could just about keep in line. It turned half round, but now it slowly swings back, as nothing holds it.":p>=1?"The charge went about as fast as a pair can follow. The pair turned too far, and as nothing slows it down it goes on turning.":"The charge was gone before the pair could follow it. But it gave the pair a knock, and as nothing slows it down it goes on turning.");
   put("Note",`Orange is the plus end of a pair, and pale blue its minus end. ${sign()>0?"":"With a minus charge each pair points the other way, but it turns the same way. "}The charge goes at ${how()}. The dot on the line is where the tables further down read off the turning.`);oneLine();return
  }
  if(kind==="beside"){
   const ready=sim.time>WAIT+4,q=both(),near=q[0].rate,turns=abs(near)>.25,s=sim.sign,row=sim.kind==="beam"?"beam":"wire";put("Top",`The field above the ${row} points`);put("Left",ready?turns?way(near):"none":"–");put("LeftSay","by Fleming’s rule, from how the nearest pairs turn on average");put("Right",way(s));put("RightSay","by a compass");
   put("Say",!ready?"The pairs start off pointing any way they like. Wait for them to settle down.":!turns?`Next to the ${row} there is little steady turning either way. ${sim.twist?"Pairs that twist their neighbours shake each other both ways.":row==="beam"?"With no resting charges, pairs point away from the beam or towards it, and rock to and fro.":sim.gaps==="even"?"With even gaps, the pushes of the charges cancel out a little way from the wire. Pairs only keep turning if they are nearer than about half a gap.":"The pairs rock to and fro."} A compass still feels the full field.`
    :near<0?"Just now the nearest pairs turn the other way on average, which isn’t how Fleming has it. That can happen by chance."
    :s>0?`The pairs above turn anticlockwise and the ones below clockwise, as Fleming says. ${sim.crowd===1?"By his right-hand rule the field above points out of the picture, and a compass agrees.":`But there are ${fold()} charges as before. A compass feels ${sim.crowd>1?"that much more":"half as much"}. The pairs${sim.gaps==="even"?"":" turn about as fast as before"}${sim.gaps==="even"?" can’t tell":""}.`}`
    :"The charges are minus now, like the electrons in a metal wire. Each pair points the other way, but it turns just as before. So Fleming’s rule still says “out of the picture”. A compass has turned round.");
   put("Note",`A piece of a long ${row}. Orange is the plus end of a pair, and pale blue its minus end. The dot in a ring is a field that points out of the picture, at you, and the cross is one that points into it. Rows above and below turn opposite ways, so for the numbers we put them together.`);rateLine(q,ready);return
  }
  if(kind==="into"){
   const [a,b]=twins.map(t=>-t.aside),done=twins.every(t=>t.at.every(q=>q.y>t.tall-.5||abs(q.x)>t.wide-1)),say=v=>abs(v)<.05?"straight on":`${num(abs(v),1)} ${v>0?"left":"right"}`;put("Top","On average they have moved aside by");put("Left",say(a));put("LeftSay","plus charges");put("Right",say(b));put("RightSay","minus charges");
   put("Say",!spin()?"The pairs don’t turn at first, so neither side is favoured. What is left is chance.":!done?`Forty plus and forty minus charges set out along the same line, through pairs that turn ${spin()>0?"anticlockwise":"clockwise"}. Each meets pairs of its own.`:`${a*b>0&&min(abs(a),abs(b))>=.05?"Plus and minus charges went to the same side on average, though they scatter a lot.":"This time the two didn’t go to the same side. Each charge meets pairs of its own, so forty of them can differ by chance. Over many tries both get the same push, as the graph shows."} A magnet would send them to opposite sides, along the dashed lines. Its field would point ${spin()>0?"out of":"into"} the picture.`);
   put("Note","Left and right are as the charges see them: left of their way is up in the picture. The dashed lines are for a magnet as strong as we liked. The pairs that you see are those that the first plus charge meets. How fast they turn is in radians, while a charge goes one step between pairs.");sweepLine();return
  }
  const w=sim.mean(1),far=min(1,sim.time/12);put("Top","The field above the wire points");put("Left",way(far>.25?w:0));put("LeftSay","by how the wheels spin");put("Right",way(sim.sign));put("RightSay","by a compass");
  put("Say",far<1?"The charges set off, and the news spreads from wheel to wheel at light speed.":`The wheels above spin ${sim.sign>0?"anticlockwise":"clockwise"} and the ones below the other way. ${sim.sign>0?"Swap the sign of the charges, and they turn round.":"With plus charges they would spin the other way round."} At twice the distance they spin half as fast, and with twice as many charges twice as fast.`);
  put("Note","The pairs lean, and the wheels between them spin. This is a cut through a round wire, so each wheel is part of a ring round it. The charges go at 0.3 light speeds. Near them the pairs lean most.");wheelLine()
 }
 const fold=()=>sim.crowd===4?"four times as many":sim.crowd===2?"twice as many":"half as many",how=()=>`${({8:"an eighth of",4:"a quarter of",2:"half",1:"just",.5:"twice",.25:"4 times"})[pull()]} the speed that a pair can follow`;
 function oneLine(){
  const [g,W,H]=fit($("CurLine")),most=trace.reduce((a,p)=>max(a,p[1]),0),least=trace.reduce((a,p)=>min(a,p[1]),0),y1=max(360,180*Math.ceil(most/180)),y0=min(-90,90*floor(least/90)),gap=y1-y0>1200?360:y1-y0>540?180:90,first=Math.ceil(y0/gap),S=axes(g,W,H,{x0:-8,x1:8,y0,y1,yt:Array.from({length:floor(y1/gap)-first+1},(_,i)=>(first+i)*gap),yf:v=>v+"°",xt:[-8,-4,0,4,8],xf:v=>signed(v,0),xl:"Where the charge is, next to the pair"});
  line(g,Array.from({length:81},(_,i)=>{const x=-8+i/5;return [S.x(x),S.y((Math.atan2(.5,-x)-Math.atan2(.5,8.5+4))*TURN)]}),css("--sub"),1.6,[5,4]);const q=trace.filter(([x])=>x>=-8&&x<=8).map(([x,v])=>[S.x(x),S.y(v)]);if(q.length>1)line(g,q,css("--sea"),2.4);const soon=trace.find(([x])=>x>=SOON);if(soon){g.fillStyle=css("--amber");g.beginPath();g.arc(S.x(soon[0]),S.y(soon[1]),4.5,0,TAU);g.fill()}
  key([["var(--sub)","in line with the charge"],["var(--sea)","the pair"],["var(--amber)","where the tables read it"]]);$("CurLine").setAttribute("aria-label",`How far the pair above the middle has turned as the charge goes by: ${signed(sim.turned[middle()]*TURN,0)} degrees so far.`)
 }
 function rateLine(q,ready){
  const [g,W,H]=fit($("CurLine")),S=axes(g,W,H,{x0:0,x1:4,y0:-6,y1:6,yt:[-6,-3,0,3,6],yf:v=>signed(v,0),xt:[0,1,2,3,4],xf:v=>v,xl:"Distance from the wire · steps between pairs"}),c=.9*TENTH*sim.compass(1)/2,pts=[];
  line(g,[[S.L,S.y(0)],[S.right,S.y(0)]],css("--sub"),1);for(let i=0;i<=60;i++){const x=.05+i*3.95/60,y=c/x;if(abs(y)<=6)pts.push([S.x(x),S.y(y)])}line(g,pts,css("--amber"),2,[6,4]);
  if(ready)for(const {y,rate} of q){g.fillStyle=css("--sea");g.beginPath();g.arc(S.x(y),S.y(clamp(rate*TENTH,-6,6)),5,0,TAU);g.fill()}
  tag(g,"turns while a charge goes 10 steps",S.right-4,S.T+12,css("--sub"));key([["var(--sea)","how fast the pairs turn"],["var(--amber)","what a compass feels, drawn so that the two agree for plus charges, one for each step"]]);
  $("CurLine").setAttribute("aria-label",`How fast the pairs turn, by their distance from the wire: ${ready?q.map(p=>`${signed(p.rate*TENTH)} turns at ${p.y}`).join(", "):"not settled yet"}. A compass feels a field that points ${sim.sign>0?"the same way":"the other way"}.`)
 }
 function sweepLine(){
  const [g,W,H]=fit($("CurLine")),S=axes(g,W,H,{x0:-3,x1:3,y0:-9,y1:9,yt:[-8,-4,0,4,8],yf:v=>signed(v,0),xt:[-3,-2,-1,0,1,2,3],xf:v=>signed(v,0),xl:"How fast the pairs turn · anticlockwise is plus"}),side=(k,s)=>[...D.set.spins.map(w=>[-w,-D.sweep[w][k][1]]).reverse(),[0,0],...D.set.spins.map(w=>[w,D.sweep[w][k][1]])].map(([x,y])=>[S.x(x),S.y(y)+s]);
  line(g,[[S.L,S.y(0)],[S.right,S.y(0)]],css("--sub"),1);line(g,[[S.x(0),S.T],[S.x(0),S.bottom]],css("--sub"),1);for(const [s,c] of [[-1,"#d4543f"],[1,"#3d7dd8"]])line(g,[[S.x(-3),S.y(-3*s*2.4)],[S.x(3),S.y(3*s*2.4)]],c,1.4,[5,4]);
  line(g,side("plus",-1.5),"#d4543f",2.4);line(g,side("minus",1.5),"#3d7dd8",2.4);line(g,[[S.x(spin()),S.T],[S.x(spin()),S.bottom]],css("--ink"),1);tag(g,"push to the left",S.L+6,S.T+12,css("--sub"),"left");tag(g,"push to the right",S.right-4,S.bottom-8,css("--sub"));
  key([["#d4543f","plus charges"],["#3d7dd8","minus charges (the two lines lie on each other)"],["var(--line)","dashed: in a magnet, as strong as we liked"]]);$("CurLine").setAttribute("aria-label","The push to the side that a charge gets on average from pairs that turn. It is the same for plus and minus charges. In a magnet the two would be opposite.")
 }
 function wheelLine(){
  const [g,W,H]=fit($("CurLine")),S=axes(g,W,H,{x0:0,x1:5,y0:-2,y1:2,yt:[-2,-1,0,1,2],yf:v=>signed(v,0),xt:[0,1,2,3,4,5],xf:v=>v,xl:"Distance from the wire"}),pts=[],q=[];line(g,[[S.L,S.y(0)],[S.right,S.y(0)]],css("--sub"),1);
  for(let i=0;i<=80;i++){const x=.05+i*4.9/80,y=sim.compass(x);if(abs(y)<=2)pts.push([S.x(x),S.y(y)])}line(g,pts,css("--amber"),2,[6,4]);for(let r=.35;r<4.9;r+=.3){const v=sim.mean(r);if(abs(v)<=2)q.push([S.x(r),S.y(v)])}for(const p of q){g.fillStyle=css("--sea");g.beginPath();g.arc(...p,3.6,0,TAU);g.fill()}
  tag(g,"how fast they spin",S.right-4,S.T+12,css("--sub"));key([["var(--sea)","how fast the wheels spin"],["var(--amber)","what a compass feels"]]);$("CurLine").setAttribute("aria-label",`How fast the wheels spin, by their distance from the wire: ${signed(sim.mean(1),2)} at 1, ${signed(sim.mean(2),2)} at 2 and ${signed(sim.mean(4),2)} at 4. A compass feels ${signed(sim.compass(1),2)}, ${signed(sim.compass(2),2)} and ${signed(sim.compass(4),2)}.`)
 }

 // --- Controls ------------------------------------------------------------------------------------
 function controls(){
  const out=(k,s)=>{put(k+"Out",s);$("Cur"+k).setAttribute("aria-valuetext",s)},c=crowd();out("Crowd",c===1?"one for each step":c<1?"one for two steps":`${c} for each step`);out("Pull",how());out("Twist",twist()?signed(twist(),1):"not at all");out("Spin",!spin()?"not at all":`${num(abs(spin()),1)}, ${spin()>0?"anticlockwise":"clockwise"}`);
  for(const e of document.querySelectorAll("#blView_current [data-for]"))e.hidden=!e.dataset.for.split(" ").includes(mark());for(const b of $("CurKind").children)b.setAttribute("aria-pressed",String(b.dataset.k===kind))
 }
 const restart=()=>{controls();begin();if(calm())settle();if(!playing)draw()};
 /** For those who don't want things to move: go on to where there is something to see */
 const settle=()=>{for(let t=0,end=one?20:kind==="into"?19:kind==="wheels"?8:30;t<end;t+=.05)forward(.05)};
 const run=()=>{if(calm())settle();draw();if(!playing)toggle()};
 function look({part="beside",single=false,charge:s=1,gaps="random",many=0,of="wire",follow=1,hard=0,turn=1}={}){kind=part;one=single;for(const [k,v] of Object.entries({Sign:s,Gaps:gaps,Crowd:many,KindOf:of,Pull:follow,Twist:hard,Spin:turn}))$("Cur"+k).value=String(v);controls();begin();run()}
 const looks={one:()=>look({single:true,follow:2}),wire:()=>look(),minus:()=>look({charge:-1}),more:()=>look({many:2}),even:()=>look({gaps:"even"}),into:()=>look({part:"into"}),wheels:()=>look({part:"wheels"})};
 function setup(){
  for(const b of $("CurKind").children)b.onclick=()=>{kind=b.dataset.k;one=false;restart()};
  for(const k of ["Sign","Gaps","KindOf"])$("Cur"+k).onchange=restart;for(const k of ["Crowd","Pull","Twist","Spin"])$("Cur"+k).oninput=restart;$("CurAgain").onclick=()=>{begin();run()};
  for(const k of Object.keys(looks))$("Cur"+k[0].toUpperCase()+k.slice(1)+"Show").onclick=looks[k];controls();
  const f=v=>num(v,abs(v)<.05?0:2),B=D.beside;D.set.heights.forEach((h,i)=>fill("CurRateRows",[num(h,h%1?2:0),...["random/wire","even/wire","random/beam","even/beam"].map(k=>f(abs(B[k][i][0])<.005?0:B[k][i][0]))]));
  D.set.twists.forEach(t=>fill("CurTwistRows",[num(t,1),...D.neighbours[t].map(v=>signed(abs(v)<.005?0:v,2))]));D.set.pulls.slice().reverse().forEach(p=>fill("CurOneRows",[p>=1?p===1?"just as fast":`1/${p}`:`${1/p} times as fast`,signed(D.passing[p].turned*TURN,0)+"°",signed(abs(D.passing[p].left)<.005?0:D.passing[p].left,2)]))
 }
 function show(part){(looks[part]??looks.wire)()}
 return {draw,tick,start(){if(!sim&&!twins.length)first()},setup,show}
})();
