 // --- Does slow light make things fall? Trapped light and free light near a heavy ball, worked out here as you watch, next to a stone -----
 const fallData=/*FALL*/;
 const fall=(()=>{
  const D=fallData,R=D.runs,[LONG,WIDE]=FallWorld.BOX,X=FallWorld.ACROSS,Y=FallWorld.DOWN,P=FallWorld.POINT,clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),TALL=.5,EDGE=.95,DEG=Math.PI/180,TAU=2*Math.PI,SHOWN=2.4,BALL=D.ours.radius;
  let world=null,seen=null,tiny=null,stone=null,half=null,owed=0,yaw=-8*DEG,pitch=46*DEG,drag=null,paint=null,path=[],stones=[],rows=[],since=0,passes=[];
  const kind=()=>$("FallTry").value,heavy=()=>+$("FallHeavy").value,shrink=()=>+$("FallShrink").value,far=()=>+$("FallFar").value,speed=()=>+$("FallSpeed").value,thrown=()=>kind()==="throw"||kind()==="rounds",falls=s=>2-s,slower=r=>Math.exp(FallWorld.slow({heavy:heavy(),radius:BALL},r)[0]),rate=r=>slower(r)**(world.shrink/2-1);
  const START=-6;

  function begin(){
   const k=kind(),past=k==="past",o={heavy:heavy(),radius:BALL,trap:past?0:D.ours.trap,shrink:past?1:shrink(),turns:D.ours.turns,wide:.7,at:past?[START,far()]:[-far(),0],speed:[0,thrown()?-speed():0]};
   // A tiny patch needs no waves, only its path
   world=k==="rounds"?{...o,time:0,tick:.05,rounds:true,low:99,high:0}:new FallWorld(o);world.kind=k;world.far=far();world.v=speed();world.dials=[0,0,0];owed=0;since=0;path=[];stones=[];rows=[];passes=[];
   tiny=[...o.at,...FallWorld.launch(o)];half=past?[...tiny]:null;
   stone=past?null:FallWorld.thrown({...o,at:[far(),0],speed:o.speed.map(v=>-v)});seen={x:o.at[0],y:o.at[1],k:tiny.slice(2),time:0};if(past)world.whole=whole(o);if(!world.rounds)world.much=world.look().much;note()
  }
  const stale=()=>!world||world.kind!==kind()||world.heavy!==heavy()||world.far!==far()||(kind()!=="past"&&world.shrink!==shrink())||(thrown()&&world.v!==speed());
  function change(){controls();if(stale())begin();if(!playing)draw();else charts()}
  const out=q=>Math.hypot(q[0],q[1]),turned=k=>-Math.atan2(k[1],k[0])/DEG;
  /** How far a ray turns that comes from far away and goes far away */
  function whole(o){let q=[-400,o.at[1],1,0];while(q[0]<400&&Math.abs(q[1])<400){const r=out(q)/20;q=FallWorld.ray(o,q,r,r)}return turned(q.slice(2))}
  /** When this try is over, or its light has got to the edge, and it is time to start again */
  const over=()=>{const w=world;if(w.rounds)return out(tiny)>7;if(seen.much<(w.kind==="past"?.95:.97)*w.much)return true;if(w.kind==="past")return tiny[0]>6;if(w.kind==="throw")return w.time>46;return w.time>1.25*lasts()||w.time>95};
  /** About how long a stone takes to the middle of the ball, if Newton is right */
  const lasts=()=>Math.PI/2/Math.SQRT2*world.far**1.5/Math.sqrt(world.heavy);
  function note(){
   const w=world,t=w.time;path.push(w.rounds?[tiny[0],tiny[1]]:[seen.x,seen.y]);if(stone)stones.push([stone[0],stone[1]]);for(const q of [path,stones])if(q.length>2600)q.shift();
   if(w.kind==="past")rows.push([t,turned(seen.k),turned(tiny.slice(2)),turned(half.slice(2))]);else rows.push([t,Math.hypot(seen.x,seen.y),out(tiny),out(stone)]);if(w.rounds&&rows.length>900)rows.shift()
  }
  /** Goes on for this long at most, and says how many ms it took */
  function on(limit){
   const w=world,start=performance.now(),old=w.rounds?w.time:seen.time;
   if(w.rounds){
    while(owed>=w.tick){
     const was=tiny[0]*tiny[2]+tiny[1]*tiny[3],a=Math.atan2(tiny[1],tiny[0]);tiny=FallWorld.ray(w,tiny,w.tick,w.tick);stone=FallWorld.stone(w,stone,w.tick,w.tick);w.time+=w.tick;owed-=w.tick;const now=tiny[0]*tiny[2]+tiny[1]*tiny[3];
     // How far round it has gone, each time it is closest to the ball
     const r=out(tiny),more=(Math.atan2(tiny[1],tiny[0])-a+3*Math.PI)%TAU-Math.PI;w.round=(w.round??0)+more;w.low=Math.min(w.low,r);w.high=Math.max(w.high,r);if(was<0&&now>=0){passes.push([w.round-more*now/(now-was),w.low,w.high]);w.low=99;w.high=0}
     if(Math.floor(w.time/.4)>Math.floor((w.time-w.tick)/.4))note();if(performance.now()-start>limit)break}
    go(w.time-old);return}
   while(owed>=w.tick){w.advance();owed-=w.tick;if(performance.now()-start>limit)break}
   seen=w.look();const dt=seen.time-old;if(dt>0){tiny=FallWorld.ray(w,tiny,dt);if(stone)stone=FallWorld.stone(w,stone,dt);if(half)half=FallWorld.ray({...w,heavy:w.heavy/2},half,dt);if(stone&&out(stone)<BALL)w.inside=true;go(dt);note()}
  }

  /** The three clocks go on, each at its own pace */
  function go(dt){const w=world;[1,rate(where()),rate(BALL)].forEach((v,i)=>{w.dials[i]+=v*dt})}
  const where=()=>Math.max(.01,world.rounds?out(tiny):Math.hypot(seen.x,seen.y));

  // --- The stage --------------------------------------------------------------------------------------
  function eye(W,H){const c=Math.cos(yaw),s=Math.sin(yaw),C=Math.cos(pitch),S=Math.sin(pitch),away=26,F=Math.min(W*1.52,H*4);return {c,s,C,S,far:away,F,to:(x,y,z=0)=>{const a=x*c-y*s,b=x*s+y*c,k=F/(away+b*C-z*S);return [W/2+k*a,H*.47-k*(z*C+b*S),k]}}}
  const height=new Float64Array(X*Y);
  /** How high the sheet is. Trapped light swings far too fast to see, so its swing is shown slowed down. Its crests are where they are. */
  function sheet(){
   const w=world;if(w.rounds){height.fill(0);return}
   const {now,last}=w,p=1/2/Math.cos(w.turn/2),m=1/2/Math.sin(w.turn/2),turn=w.trap?(w.time/w.tick-.5)*w.turn-SHOWN*seen.time:0,c=p*Math.cos(turn),s=m*Math.sin(turn);for(let q=0;q<height.length;q++)height[q]=c*(now[q]+last[q])+s*(last[q]-now[q])
  }
  function stage(){
   const [g,W,H]=fit($("FallStage")),E=eye(W,H),w=world,trail=(points,color,width,dash)=>points.length>1&&line(g,points.map(q=>E.to(q[0],q[1])),color,width,dash),label=(text,x,y,color,side="center")=>{const p=E.to(x,y);g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(text,clamp(p[0],side==="left"?8:60,W-60),p[1])};sheet();
   paint??=sheetBrush($("FallSea"),{X,Y,P,LONG,WIDE,EDGE,TALL})??false;
   if(paint)paint(E,W,H,height,false,[w.heavy,BALL]);else{
    // No WebGL: paint the sheet flat, square by square
    const gap=3;for(let j=Y-19;j>18;j-=gap)for(let i=18;i<X-19;i+=gap){const [r,b,c]=signed(clamp(height[j*X+i]/1.1,-1,1)),a=E.to(i*P-LONG/2,j*P-WIDE/2),z=a[2]*P*gap,dark=70*(1-1/slower(Math.hypot(i*P-LONG/2,j*P-WIDE/2)));g.fillStyle=`rgb(${r+dark},${b+dark*.7},${c+dark*1.6})`;g.fillRect(a[0]-z/2,a[1]-z/2,z+1,z+1)}}
   // Pairs: near the ball they turn as slowly as a clock there goes, and are as much smaller as the gap between the mirrors
   if($("FallPairs").checked){g.lineCap="round";for(let i=-11;i<=11;i++)for(let j=-7;j<=7;j++){
    const x=i*.68+(j%2?.34:0),y=j*.68,r=Math.hypot(x,y);if(Math.abs(x)>LONG/2-EDGE-.4||Math.abs(y)>WIDE/2-EDGE-.3||r<BALL+.1)continue;
    const L=.19/slower(r)**(w.shrink/2),a=(i*2.4+j*1.7)+(i+j&1?1:-1)*1.6*w.time*rate(r),c=L*Math.cos(a),s=L*Math.sin(a),o=E.to(x,y),p=E.to(x+c,y+s),q=E.to(x-c,y-s);g.globalAlpha=.5;line(g,[o,p],"#ff8f7d",2);line(g,[o,q],"#7fc4ff",2)}g.globalAlpha=1;g.lineCap="butt"}
   // The ball. Light goes through it, so it is drawn see-through.
   const mid=E.to(0,0),size=BALL*mid[2],G=g.createRadialGradient(mid[0]-size*.35,mid[1]-size*.45,size*.1,mid[0],mid[1],size);G.addColorStop(0,"rgba(235,225,255,.75)");G.addColorStop(.55,"rgba(150,130,215,.5)");G.addColorStop(1,"rgba(70,55,130,.55)");g.fillStyle=G;g.beginPath();g.arc(mid[0],mid[1],size,0,7);g.fill();
   if(w.kind==="past"){
    trail([[START,w.far],[LONG/2-EDGE,w.far]],"rgba(230,240,255,.45)",1.3,[3,6]);const go=(h,color)=>{let q=[START,w.far,D.ours.turns,0];const all=[q];for(let i=0;i<40&&Math.abs(q[0])<LONG/2-EDGE+.01;i++){q=FallWorld.ray({...w,heavy:h},q,.4);all.push(q)}trail(all.filter(q=>q[0]<LONG/2-EDGE),color,1.8,[7,5]);return all.at(-1)};
    go(w.heavy/2,"#ffb36f");go(w.heavy,"#c9b8ff");const q=[START+seen.time,w.far];if(q[0]<LONG/2-EDGE-.3){const p=E.to(...q);g.strokeStyle="rgba(230,240,255,.8)";g.lineWidth=1.6;g.beginPath();g.ellipse(p[0],p[1],p[2]*.8,p[2]*.8*E.S,0,0,7);g.stroke();label("with no ball",q[0],w.far+.95,"#dbe9f2")}
   }else{
    trail(path,w.rounds?"rgba(120,240,225,.75)":"#50e5d3",w.rounds?1.5:2);
    if(!w.rounds){trail(stones,"rgba(214,224,233,.7)",1.8,[4,4])}
    const s=E.to(stone[0],stone[1]),r=Math.max(5,s[2]*.16);
    if(!w.rounds){const G=g.createRadialGradient(s[0]-r*.4,s[1]-r*1.3,1,s[0],s[1]-r*.8,r);G.addColorStop(0,"#fff");G.addColorStop(1,"#8d99a6");g.fillStyle=G;g.beginPath();g.arc(s[0],s[1]-r*.8,r,0,7);g.fill();if(w.time<9){label("a stone",w.far,-.55,"#dbe9f2");label("trapped light",-w.far,-1.5,"#9ff3e6")}}
   }
   if(w.rounds){const p=E.to(tiny[0],tiny[1]),G=g.createRadialGradient(p[0],p[1],0,p[0],p[1],16);G.addColorStop(0,"#fff");G.addColorStop(.25,"#7df5e4");G.addColorStop(1,"rgba(80,229,211,0)");g.fillStyle=G;g.beginPath();g.arc(p[0],p[1],16,0,7);g.fill()}
   const m=[LONG/2-EDGE-1.6,LONG/2-EDGE-.6].map(x=>E.to(x,.55-WIDE/2+EDGE));line(g,m,"#bcd1df",1.6);for(const q of m)line(g,[[q[0],q[1]-4],[q[0],q[1]+4]],"#bcd1df",1.6);label("1 λ₀",LONG/2-EDGE-1.1,.85-WIDE/2+EDGE,"#bcd1df")
  }

  // --- What it says ------------------------------------------------------------------------------
  const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)},dots=(g,a,rows,color)=>{g.fillStyle=color;for(const [x,y] of rows){g.beginPath();g.arc(a.x(x),a.y(y),4.2,0,7);g.fill()}},diamond=(g,x,y)=>line(g,[[x-9,y],[x,y-9],[x+9,y],[x,y+9],[x-9,y]],css("--ink"),2.2);
  const each=()=>{const n=passes.length;return n>1?(Math.abs(passes[n-1][0]-passes[0][0])/(n-1)-TAU)/DEG:null};
  function say(){
   const w=world,s=w.shrink;
   if(!w.time)return playing?"Here it goes.":"Press Play.";
   if(w.kind==="past")return w.time<4?"Free light, on its way past the ball. The ring shows where it would be with no ball.":seen.x<3?"The side nearer the ball goes more slowly, so each crest swings round towards it.":"It has been bent, and it is late. The amber line is how far it would bend if light were slowed only half as much, which is what Einstein worked out in 1911. In 1915 he doubled it.";
   if(w.rounds)return passes.length>1&&passes.at(-1)[1]<BALL?"It goes through the ball, where the pull fades. So its path turns quite differently there.":s===2?"With this rule trapped light at rest doesn’t fall at all. What is thrown bends a little, but it doesn’t come back.":each()===null?"A patch of light much smaller than its path, going round like a planet. We follow only the path here, not the waves.":s===1?"If only Newton’s pull were at work, the path would close and stay put. Here it turns on a little at each round, as Mercury’s does.":"The path turns on here too. But this light falls twice as fast as it should, so it goes round much closer in.";
   if(w.kind==="throw")return w.time<8?"Trapped light, thrown sideways. The stone sets off from the other side, the opposite way, just as fast.":s===1?(w.time<26?"The two go round alike, one on each side. Look how the crests crowd together as the light speeds up.":"The patch is wide, and its side nearer the ball goes round in less time. So it gets strung out, and its middle leaves the stone’s path."):s===0?"The light falls in much further than the stone does. It falls twice as fast.":"The light hardly turns. With this rule its clock doesn’t slow, and it doesn’t fall.";
   if(s===2)return "It stays where it is. Its clock goes as fast here as far away, so no side falls behind and it doesn’t fall. It only spreads out a little.";
   if(w.inside)return "The stone has got to the ball. The light goes on through, and swings out on the other side.";
   if(w.time<8)return "Both start from rest, equally far from the ball. The light’s two sides are beginning to get out of step.";
   return s===1?"They fall side by side. There is no pull in our sums for the light. It goes slower nearer the ball, and that is all it takes.":"The light wins easily. If the gap between its mirrors stays the same, trapped light falls twice as fast as a stone."
  }
  function readings(){
   const w=world,s=w.shrink;let head="",big="…",sum="";
   if(w.kind==="past"){head="The light has been turned by";big=num(Math.max(0,turned(seen.k)),0)+"°";sum=`From far away to far away, a ray would turn by ${num(w.whole,0)}°. Einstein’s formula for a weak pull, 4GM/bc², gives ${num(4*w.heavy/w.far/DEG,0)}°.`}
   else if(w.rounds){head="At each round, the path turns on by";const q=each();if(q!==null)big=num(q,0)+"°";const [,near,far]=passes.at(-1)??[],wide=2*near*far/(near+far);sum=q===null?"It has to go round twice before we can tell.":near<BALL?"Einstein’s formula is for paths that stay outside the ball.":s===1?`For a weak pull, Einstein’s formula gives ${num(6*Math.PI*w.heavy/wide/DEG,0)}°.`:"Newton’s path would stay put."}
   else if(w.kind==="throw"){head="Away from the stone’s path";if(!w.inside)w.big=num(Math.hypot(seen.x+stone[0],seen.y+stone[1]),1)+" λ₀";big=w.big;sum=w.inside?"That was when the stone got to the ball.":"If you turn the stone’s path half way round, that is how far apart they are."}
   else{const a=w.far-Math.hypot(seen.x,seen.y),b=w.far-out(stone);head="Next to the stone, it has fallen";if(b>.12&&!w.inside)w.big=num(Math.max(0,a/b),1)+" × as far";if(w.big)big=w.big;sum=w.inside?"That was when the stone got to the ball."+(s===1?" The patch is wide, so its middle lags a little.":""):`We expect ${num(falls(s),0)} × at the start.`}
   $("FallMeterOf").textContent=head;$("FallMeter").textContent=big;$("FallSum").textContent=sum;$("FallClock").textContent=num(w.time,0)+" T₀";const words=say();if($("FallSay").textContent!==words)$("FallSay").textContent=words;
   {const [g,W,H]=fit($("FallLine")),t0=rows[0][0],t1=Math.max(t0+12,rows.at(-1)[0]),past=w.kind==="past",most=past?Math.max(10,...rows.map(r=>1.15*r[2])):Math.max(...rows.map(r=>r[2]),w.far)*1.3,step=past?(most>25?10:5):most>6?2:1,ticks=Array.from({length:Math.floor(most/step)+1},(_,i)=>i*step),wide=t1-t0,gap=[2,5,10,20,50,100].find(v=>wide/v<7)??200,xt=[];for(let t=Math.ceil(t0/gap)*gap;t<=t1;t+=gap)xt.push(t);
    const a=axes(g,W,H,{x0:t0,x1:t1,y0:0,y1:most,yt:ticks,yf:v=>past?v+"°":v,xt,xf:v=>num(v,0),xl:"Time · T₀"}),run=(i,color,width,dash)=>line(g,rows.map(r=>[a.x(r[0]),a.y(clamp(r[i],0,most))]),color,width,dash);
    if(!past){g.fillStyle=css("--blband");g.fillRect(a.L,a.y(BALL),a.right-a.L,a.bottom-a.y(BALL));tag(g,"inside the ball",a.right-4,a.bottom-6,css("--sub"))}
    if(past){run(3,css("--amber"),1.6,[6,5]);run(2,css("--lilac"),1.8,[6,5]);run(1,css("--sea"),2.4);tag(g,"how far it has turned",a.L+6,a.T+12,css("--sea"),"left");tag(g,"a tiny patch",a.L+6,a.T+28,css("--lilac"),"left");tag(g,"slowed half as much",a.L+6,a.T+44,css("--amber"),"left")}
    else if(w.rounds){run(2,css("--sea"),2);tag(g,"how far from the ball’s middle · λ₀",a.L+6,a.T+12,css("--sub"),"left")}
    else{run(3,css("--sub"),2,[4,4]);run(1,css("--sea"),2.4);const y=a.bottom-34;tag(g,"the light",a.L+6,y,css("--sea"),"left");tag(g,"the stone",a.L+76,y,css("--sub"),"left");tag(g,"how far from the ball’s middle · λ₀",a.right-4,a.T+12,css("--sub"))}}
   clocks()
  }
  /** Clocks made of light that goes to and fro between two mirrors */
  function clocks(){
   const [g,W,H]=fit($("FallClocks")),w=world,here=where(),s=w.shrink;g.fillStyle="#0a1a29";g.beginPath();g.roundRect(0,0,W,H,8);g.fill();
   [["far away",1,1],["where the light is",rate(here),slower(here)**(-s/2)],["at the ball’s edge",rate(BALL),slower(BALL)**(-s/2)]].forEach(([name,go,size],i)=>{
    const x=W*(i+.5)/3,y=H*.44,r=Math.min(H*.25,W*.07),X0=x-r*.85,a=TAU*w.dials[i]/12-Math.PI/2;g.strokeStyle="#bcd1df";g.lineWidth=1.6;g.beginPath();g.arc(X0,y,r,0,7);g.stroke();for(let k=0;k<12;k++){const b=TAU*k/12;line(g,[[X0+.82*r*Math.cos(b),y+.82*r*Math.sin(b)],[X0+.95*r*Math.cos(b),y+.95*r*Math.sin(b)]],"#7f97a8",1.2)}line(g,[[X0,y],[X0+.72*r*Math.cos(a),y+.72*r*Math.sin(a)]],"#ffe9b0",2.4);
    // Between its mirrors the light goes to and fro once for each mark on the dial
    const gap=r*1.7*size,x1=x+r*1.05,u=w.dials[i]%1,z=gap*(u<.5?2*u:2-2*u)-gap/2;for(const k of [-1,1])line(g,[[x1-r*.55,y+k*gap/2],[x1+r*.55,y+k*gap/2]],"#cfe6ff",3);g.fillStyle="#50e5d3";g.beginPath();g.arc(x1,y+z*.86,3.6,0,7);g.fill();
    tag(g,name,x,H*.83,"#bcd1df","center");tag(g,i?`goes at ${pct(go,0)}`:"goes at full speed",x,H*.94,i?"#ffe9b0":"#bcd1df","center")})
  }
  function charts(){
   {const [g,W,H]=fit($("FallShrinks")),a=axes(g,W,H,{x0:0,x1:2,y0:0,y1:2.2,yt:[0,.5,1,1.5,2],yf:v=>v+" ×",xt:[.08,1,1.88],xf:v=>v<.5?"not at all":v>1.5?"as much":"half as much",xl:"How much the gap shrinks, next to how much light slows"});line(g,[[a.L,a.y(1)],[a.right,a.y(1)]],css("--line"),1.6,[2,3]);tag(g,"as things really fall",a.right-4,a.y(1)-6,css("--sub"));line(g,[[a.x(0),a.y(2)],[a.x(2),a.y(0)]],css("--lilac"),2.6);
    dots(g,a,[0,.5,1,1.5,2].map(v=>[v,R["drop/"+v].fell/R["drop/"+v].stone]),css("--sea"));diamond(g,a.x(shrink()),a.y(falls(shrink())));tag(g,"how fast it falls,",a.x(.62),a.y(1.62),css("--lilac"),"left");tag(g,"and how much its clock slows",a.x(.62),a.y(1.62)+16,css("--lilac"),"left");tag(g,"careful runs",a.L+6,a.bottom-8,css("--sea"),"left")}
   {const [g,W,H]=fit($("FallBend")),a=axes(g,W,H,{x0:2.2,x1:5.3,y0:0,y1:28,yt:[0,5,10,15,20,25],yf:v=>v+"°",xt:[2.5,3,3.5,4,4.5,5],xf:v=>num(v,1),xl:"How far from the ball’s middle the light would pass · λ₀"});for(const [m,color,name] of [[.2,"--sea","GM/c² = 0.2 λ₀"],[.1,"--blue","0.1 λ₀"]]){const q=[2.5,3,4,5].map(b=>[b,R[`past/${m}/${b}`]]);line(g,Array.from({length:32},(_,i)=>2.2+.1*i).map(b=>[a.x(b),a.y(4*m/b/DEG)]),css(color),1.6,[6,5]);line(g,q.map(([b,v])=>[a.x(b),a.y(v.says)]),css(color),1.6);dots(g,a,q.map(([b,v])=>[b,v.turned]),css(color));tag(g,name,a.x(3.05),a.y(q[1][1].turned)-10,css(color),"left")}
    tag(g,"dots: waves in our runs",a.right-4,a.T+12,css("--sub"));tag(g,"lines: rays",a.right-4,a.T+28,css("--sub"));tag(g,"dashed: 4GM/bc²",a.right-4,a.T+44,css("--sub"))}
  }
  function controls(){
   const k=kind();$("FallFar").max=k==="past"?3.5:k==="drop"?6:4.5;const h=num(heavy(),2)+" λ₀",f=num(far(),1)+" λ₀",v=num(speed(),2)+" c";$("FallShrinkBar").hidden=k==="past";$("FallSpeedBar").hidden=!thrown();$("FallStoneKey").hidden=k==="past"||k==="rounds";
   $("FallHeavyOut").textContent=h;$("FallHeavy").setAttribute("aria-valuetext","GM/c² is "+h);$("FallFarOut").textContent=f;$("FallFar").setAttribute("aria-valuetext",f);$("FallSpeedOut").textContent=v;$("FallSpeed").setAttribute("aria-valuetext",num(speed(),2)+" of light speed")
  }
  function draw(){if(!world)begin();stage();readings();charts()}
  function tick(dt){
   if(stale())begin();
   // Rest for a moment at the end, then go again
   if(over()){since+=dt;if(since>2.5)begin();stage();return true}
   const pace=+$("FallPace").value,quick=pace>100;owed+=dt*pace*(world.rounds?10:1);on(quick?30:12);owed=Math.min(owed,quick?1:.4);stage();readings();return true
  }
  function start(){if(!world||over())begin()}
  function stand(k,{gap=1,out=5,weight=.2,fast=.18}={}){$("FallTry").value=k;controls();$("FallShrink").value=gap;$("FallFar").value=out;$("FallHeavy").value=weight;$("FallSpeed").value=fast;controls();begin();draw();if(!playing)toggle()}
  const looks={drop:()=>stand("drop"),same:()=>stand("drop",{gap:0}),past:()=>stand("past",{out:3}),throw:()=>stand("throw",{out:4.5}),rounds:()=>stand("rounds",{out:4,fast:.2})};
  function setup(){
   for(const k of ["Try","Shrink","Heavy","Far","Speed"])$("Fall"+k).onchange=change;for(const k of ["Heavy","Far","Speed"])$("Fall"+k).oninput=controls;$("FallPairs").onchange=()=>{if(world)stage()};$("FallAgain").onclick=()=>{begin();if(!playing)toggle();else draw()};
   const c=$("FallStage"),turn=()=>{if(!playing)stage()};c.onpointerdown=e=>{if(e.button)return;drag=[e.clientX,e.clientY,yaw,pitch];c.setPointerCapture(e.pointerId)};c.onpointermove=e=>{if(!drag)return;yaw=clamp(drag[2]+(e.clientX-drag[0])*.006,-1.5,1.5);pitch=clamp(drag[3]+(e.clientY-drag[1])*.006,.25,1.57);turn()};c.onpointerup=c.onpointercancel=()=>{drag=null};
   c.onkeydown=e=>{const d={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,-.1],ArrowDown:[0,.1]}[e.key];if(!d)return;e.preventDefault();yaw=clamp(yaw+d[0],-1.5,1.5);pitch=clamp(pitch+d[1],.25,1.57);turn()};
   for(const [k,f] of [["Drop","drop"],["Same","same"],["Past","past"],["Throw","throw"],["Rounds","rounds"]])$("Fall"+k+"Show").onclick=looks[f];controls();words()
  }
  function words(){
   const q=R["drop/1"],z=R["drop/0"],b=R["past/0.1/3"],sec=v=>num(v,v<10?2:0)+"″";
   $("FallNote").textContent="Drag, or use the arrow keys, to turn the view. Trapped light swings far too fast to see, so its swing is drawn slowed down. Its crests are where they should be. The ball is see-through, and light goes through it.";
   $("FallHonest").textContent="Worked out in your browser as you watch, in a flat world with a ball in the middle. Light goes slower the nearer it is to the ball, by the rule Fleming gives: at a distance r it loses about 2GM/rc² of its speed. The trapped light is between two mirrors, one above the sheet and one below. We add no pull. How heavy the ball is, is given as GM/c², which is a length. At 0.2 λ₀ it is squeezed about as tight as a neutron star. The stone follows Einstein’s general relativity until it gets to the ball, and everything is timed by a clock far away.";
   $("FallWhySay").textContent=`So from rest, how fast it starts to fall goes by how much its clock slows down on the way, and nothing else. That depends on the mirrors. In a weak, steady pull, a stone fell ${num(q.stone,2)} λ₀ in ${num(q.time,0)} T₀ by Newton’s rule. Trapped light fell ${num(z.fell,2)} λ₀ if the gap between its mirrors stayed the same, and ${num(q.fell,2)} λ₀ if the gap shrank half as much as light slowed.`;
   $("FallSizeSay").textContent=`But look at the first column of the table. If trapped light keeps its size, it falls twice as fast as things do, and a clock made of it slows down twice as much as clocks are seen to, and as Fleming says they do. You could slow light only half as much, and put both right. But then starlight bends only half as far as it is seen to, and Mercury’s path turns only a third as far.`;
   $("FallBendSay").textContent=`Fleming’s rule for slow light gives the bending that is seen, all of it, in flat space. For a weak pull that is 4GM/bc², where b is how close the light would pass. In our runs the pull is strong, and light bends a little more: ${num(b.far,1)}° where the formula gives ${num(b.weak,1)}°, if the light comes from far away and goes far away. Light that went past also ended up ${num(b.late,1)} λ₀ behind, mostly because it was slower on the way. Irwin Shapiro measured that kind of delay with radar in the 1960s.`;
   for(const row of [["How fast things fall","twice too fast","right","right","all things alike"],["How much clocks slow near something heavy","twice too much","right","right","GM/rc²"],["How far the Sun’s edge bends starlight",sec(D.edge),sec(D.edge/2),sec(D.edge),"1.75″"],["How far Mercury’s path turns in a century, beyond what the other planets do to it","it would go round too fast",sec(D.mercury[0]),sec(D.mercury[1]),"43″"]])fill("FallTests",row);
   const gap=s=>+s===0?"gap stays the same":+s===1?"gap shrinks half as much as light slows":+s===2?"gap shrinks as much as light slows":`gap shrinks ${num(s/2,2)} times as much as light slows`,fell=(label,k)=>{const q=R[k];fill("FallRows",[label,`falls ${num(q.says,3)} λ₀`,`falls ${num(q.fell,3)} λ₀`,`a stone falls ${num(q.stone,3)} λ₀`])};
   for(const s of [0,.5,1,1.5,2])fell("Dropped, "+gap(s),"drop/"+s);for(const s of [0,1])for(const v of [.2,.4,.6])fell(`Thrown sideways at ${num(v,1)} c, ${gap(s)}`,`thrown/${s}/${v}`);fell("Free light, going sideways","free");
   for(const [k,label] of [["cell","Dropped, on a finer grid"],["step","Dropped, in shorter steps"],["trap","Dropped, mirrors half as far apart"],["wide","Dropped, a wider patch"],["pull","Dropped, pulled twice as hard"]])fell(label,k);
   for(const m of [.1,.2])for(const b of [2.5,3,4,5]){const q=R[`past/${m}/${b}`];fill("FallRows",[`Light past a ball with GM/c² = ${m} λ₀, ${num(b,1)} λ₀ from its middle`,`turned ${num(q.says,1)}°`,`turned ${num(q.turned,1)}°`,`4GM/bc² is ${num(q.weak,1)}°`])}
   for(const [k,label] of [["ball/1","Dropped 5 λ₀ from the ball, gap shrinks"],["ball/0","Dropped 5 λ₀ from the ball, gap stays the same"],["round","Thrown round the ball at 0.23 c, gap shrinks"]]){const q=R[k],a=q.says.at(-1),b=q.seen.at(-1),r=v=>num(Math.hypot(v[1],v[2]),2)+" λ₀ out";fill("FallRows",[`${label}, after ${num(b[0],0)} T₀`,r(a),r(b),q.stone?`a stone, by Newton: ${num(Math.abs(q.stone.at(-1)),2)} λ₀ out`:""])}
  }
  function show(part){(looks[part]??looks.drop)()}
  return {draw,tick,start,setup,show}
 })();
