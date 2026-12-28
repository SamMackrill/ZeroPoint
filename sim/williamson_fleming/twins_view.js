// --- Two photons made together: do they need word faster than light? ---
const twinsData=/*TWINS*/;
const twinned=(()=>{
 const D=twinsData,{Twins,Day,needed,tooLate,lost,says,AWAY,STEP}=TwinsWorld,TAU=2*Math.PI,{sin,cos,exp,min,max,abs,floor,round,log10,PI}=Math,clamp=(v,a,b)=>max(a,min(b,v)),REAL=.25,THIRD=1/3;
 const SEA="#4ddac8",WARM="#ff9d7a",GOOD="#7fe3b0",ROWS=3;
 let kind="filters",sim=null,now=null,time=0,seed=1,held=[0,0],line_=[],last=[],deck=[1,2,3,4,5,6],day=null,streaks=0,curve={key:""};
 const put=(k,s)=>{const e=$("Twin"+k);if(e.textContent!==s)e.textContent=s},value=k=>$("Twin"+k).value,rule=()=>value("Rule"),speed=()=>[1,2,3,5,7,10,15,20,30,50,100,300,1000][+value("Speed")],late=()=>+value("Late"),daySpeed=()=>+value("DaySpeed")===10.3?2e10:10**+value("DaySpeed"),how=()=>({wind:+value("Wind"),tilt:+value("Tilt"),spread:+value("Spread")?D.set.spread:0});
 const share=v=>v===null?"–":num(100*v,v===1||!v?0:1)+"%",whole=n=>round(n).toLocaleString("en-GB"),dice=n=>{const x=sin(n*127.1+311.7)*43758.5453;return x-floor(x)};
 const times=v=>v<1e6?whole(+v.toPrecision(2))+" times light speed":v<1e9?num(v/1e6,v<1e7?1:0)+" million times light speed":num(v/1e9,v<1e10?1:0)+" billion times light speed";
 const long=m=>m>=1440?"all day":m>=120?num(m/60,1)+" hours":m>=1?num(m,m<10?1:0)+" minutes":m*60>=1?num(m*60,m*60<10?1:0)+" seconds":m*6e4>=1?num(m*6e4,0)+" thousandths of a second":"less than a thousandth of a second";
 /** A part of the couples, in words */
 const some=p=>p>=.995?"all couples":p>=.01?num(100*p,0)+"% of the couples":p>1e-12?`one couple in ${whole(+(1/p).toPrecision(2))}`:"no couple";
 /** The plane in which a pair turns that would do what the card says, if photons went through whenever they turn within 45° of the filter. Two of the cards can't come about like that. */
 const planeOf=card=>({4:0,6:30,2:60,3:90,1:120,5:150})[card]??null;

 // --- What goes on ----------------------------------------------------------------------------------
 function next(){now=sim.couple();now.old=held;held=[STEP*now.i,STEP*now.j];now.told=false;time=0}
 function begin(){sim=new Twins({rule:rule(),deck,speed:speed(),late:late(),seed:++seed});line_=[];last=[];next()}
 function count(c){sim.add(c);const q=sim.tally(false);if(q.n&&(!line_.length||q.n>line_.at(-1)[0]*1.02+.5))line_.push([q.n,q.part])}
 const newDay=()=>{day=new Day({speed:daySpeed(),...how(),seed:++seed})};
 function tick(dt){
  dt=clamp(dt,0,.05);
  if(kind==="day"){if(!day)newDay();const d=dt*+value("DayPace");day.advance(d,40);streaks+=dt;drawDay();return true}
  if(!sim)begin();const pace=value("Pace"),end=AWAY+late();time+=dt*(pace==="slow"?2.5:pace==="many"?14:7);
  if(!now.told&&time>=end){now.told=true;count(now);last.push(now);if(last.length>120)last.shift()}
  if(pace==="many")for(let k=0;k<round(dt*1500);k++)count(sim.couple());
  if(time>end+3)next();
  draw();return true
 }

 // --- The stage --------------------------------------------------------------------------------------
 const write=(g,s,x,y,c="#cfe0ea",size=12,side="center")=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.85)";g.strokeText(s,x,y);g.fillStyle=c;g.fillText(s,x,y)};
 /** A pair, seen from the front, that turns in a plane we see edge on. Angles are from upright. */
 function pair(g,x,y,l,plane,swing,b=1,wide=2.6){const a=plane*PI/180,q=l*swing,dx=q*sin(a),dy=-q*cos(a);g.globalAlpha=b;line(g,[[x-dx,y-dy],[x+dx,y+dy]],"#fff",wide);for(const [s,c] of [[-1,"#ffaa6e"],[1,"#aae8ff"]]){g.fillStyle=c;g.beginPath();g.arc(x+s*dx,y+s*dy,wide*1.6,0,TAU);g.fill()}g.globalAlpha=1}
 function card(g,c,x,y){const w=15;g.fillStyle="rgba(240,248,252,.94)";g.beginPath();g.roundRect(x-1.6*w,y-w*.75,3.2*w,1.5*w,4);g.fill();for(let i=0;i<3;i++){g.fillStyle=says(c,i)?"#157a5a":"#c24a2c";g.font="700 12px system-ui,sans-serif";g.textAlign="center";g.fillText(says(c,i)?"●":"○",x+(i-1)*w,y+4)}}
 function draw(){
  if(!sim)begin();const [g,W,H]=fit($("TwinStage")),L=late(),from=-AWAY-3,to=AWAY+L+3,k=W/(to-from),X=x=>(x-from)*k,Y=H*.43,R=min(1.9*k,H*.19,72),gap=min(H*.09,34),sky=g.createLinearGradient(0,0,0,H);
  sky.addColorStop(0,"#050f1a");sky.addColorStop(1,"#0b2033");g.fillStyle=sky;g.fillRect(0,0,W,H);
  const c=now,cards=rule()==="cards",plane=cards?planeOf(c.card):c.plane,word=rule()==="told"&&time>AWAY?-AWAY+speed()*(time-AWAY):null,front=word===null?null:min(word,c.caught??AWAY+L),swing=cos(PI*time*1.3);
  const has=c.caught!==null&&time>=c.caught,right=has?c.then:plane,xl=-min(time,AWAY),xr=min(time,AWAY+L);
  // The pairs of the aether: they lean to a photon's plane as it goes by, and to the plane that word brings
  const n=round((AWAY*2+L)/.55),s=.25*k;
  for(let i=0;i<=n;i++){const x=-AWAY+(2*AWAY+L)*i/n;for(let j=-ROWS;j<=ROWS;j++){
   const near=exp(-(((x+time)/.9)**2))*(time<AWAY)+exp(-(((x-time)/.9)**2))*(time<AWAY+L),told=front!==null&&x<=front?exp(-(front-x)/4)*exp(-max(0,time-AWAY-1.5)):0,rest=180*dice(i*7+j*31+3)+14*sin(time*.9+i+j*2),w=clamp((near+told)*(1-.2*abs(j)),0,1),aim=told>near?STEP*c.i+(c.x?0:90):x>0&&has?c.then:plane??rest;
   let turn=((aim-rest)%180+270)%180-90;const a=(rest+turn*w)*PI/180,y=Y+j*gap,dx=s*sin(a),dy=-s*cos(a),b=.2+.6*w;
   if(told>near)line(g,[[X(x)-dx,y-dy],[X(x)+dx,y+dy]],`rgba(77,218,200,${b})`,2);
   else{line(g,[[X(x)-dx,y-dy],[X(x),y]],`rgba(255,170,110,${b})`,1.5);line(g,[[X(x),y],[X(x)+dx,y+dy]],`rgba(170,232,255,${b})`,1.5)}}}
  if(front!==null&&word<=(c.caught??AWAY+L)+2){const x=X(front);g.strokeStyle=SEA;for(let i=0;i<3;i++){g.globalAlpha=.9-.28*i;g.lineWidth=2.4;g.beginPath();g.arc(x-26-9*i,Y,26,-.8,.8);g.stroke()}g.globalAlpha=1;write(g,"word",x-20,Y-gap*ROWS-12,SEA)}
  // The filters. They turn to a new angle while the photons fly.
  const q=clamp((time-.25*AWAY)/(.3*AWAY),0,1),ease=q*q*(3-2*q);
  for(const e of [0,1]){
   const x=X(e?AWAY+L:-AWAY),a=(c.old[e]+(held[e]-c.old[e])*ease)*PI/180,at=e?AWAY+L:AWAY,on=time>=at,ok=e?c.y:c.x;
   g.fillStyle="rgba(8,24,40,.82)";g.beginPath();g.arc(x,Y,R,0,TAU);g.fill();g.save();g.beginPath();g.arc(x,Y,R-3,0,TAU);g.clip();for(let i=-4;i<=4;i++){const p=i*R/4.2,dx=sin(a),dy=-cos(a);line(g,[[x+p*dy-R*dx,Y-p*dx-R*dy],[x+p*dy+R*dx,Y-p*dx+R*dy]],i?"rgba(200,224,236,.4)":"#ffe08a",i?1.3:3)}g.restore();
   g.strokeStyle=on?(ok?GOOD:WARM):"#8fb0c2";g.lineWidth=on?4:2;g.beginPath();g.arc(x,Y,R,0,TAU);g.stroke();write(g,`${held[e]}°`,x,Y+R+18,"#ffe08a",14);
   if(on){const u=min(1,(time-at)/1.6),side=e?1:-1;if(ok)pair(g,x+side*(R+u*1.1*k),Y,.5*R,held[e],swing,1-.5*u);else pair(g,x+side*.25*k*u,Y-R-u*.12*H,.5*R,held[e]+90,swing,1-.5*u);write(g,ok?"through":"aside",x,Y-R-(ok?12:.2*H),ok?GOOD:WARM,14)}
  }
  // The photons
  const l=.42*R+4;for(const [x,p,go] of [[xl,plane,time<AWAY],[xr,right,time<AWAY+L]])if(go){
   if(p===null){g.strokeStyle="#cfe0ea";g.setLineDash([3,3]);g.lineWidth=1.2;g.beginPath();g.arc(X(x),Y,l,0,TAU);g.stroke();g.setLineDash([])}
   else{const a=p*PI/180;line(g,[[X(x)-1.5*l*sin(a),Y+1.5*l*cos(a)],[X(x)+1.5*l*sin(a),Y-1.5*l*cos(a)]],x>0&&has?"rgba(77,218,200,.9)":"rgba(255,255,255,.45)",1.2,[3,3]);pair(g,X(x),Y,l,p,swing)}
   if(cards)card(g,c.card,X(x),Y-gap*ROWS-16)}
  g.fillStyle=time<1.2?"#fff0be":"#8fa3b3";g.beginPath();g.arc(X(0),Y,5,0,TAU);g.fill();write(g,"lamp",X(0),Y+gap*ROWS+26);
  // What the last ones did
  [["filters alike",true],["not alike",false]].forEach(([s,alike],i)=>{const y=H-44+24*i,x=W<480?92:112,seen=last.filter(q=>(q.i===q.j)===alike).slice(-floor((W-x-14)/15));write(g,s,x-14,y+4,"#9fc0d2",12,"right");seen.forEach((q,m)=>{g.fillStyle=q.x===q.y?GOOD:WARM;g.beginPath();g.arc(x+15*m,y,5,0,TAU);g.fill()})});
  if(c.told){const same=c.x===c.y;write(g,`${c.i===c.j?"filters alike":"filters not alike"}: they do ${same?"the same":"not do the same"}`.replace("do not do","don’t do"),W/2,26,same?GOOD:WARM,15)}
  words()
 }

 // --- What it says ------------------------------------------------------------------------------
 function words(){
  const a=sim.tally(true),b=sim.tally(false),r=rule(),m=sim.meant;put("Same",share(a.part));put("Other",share(b.part));
  put("Say",r==="chance"?"Each photon goes by its own chance, as at the two slits. The nearer its pair turns to the filter’s angle, the more likely it goes through. But even if the filters stand alike, the two only do the same three times out of four. In a perfect test, real ones always do."
   :r==="cards"?`Both photons carry the same card, with an answer for each angle. So with filters alike they always do the same. With filters that aren’t, your cards give ${share(m.other)} in the long run. You can’t get below a third: with three angles and only two answers, each card has the same answer for at least two of them.`
   :sim.inTime?`The left photon is split first. Then word goes out through the aether: turn to this plane. At ${whole(speed())} times light speed it gets to the right photon in time, and the two do as real ones do.`
   :`${speed()===1?"Word at light speed never catches the right photon, which goes at light speed too.":late()?`Word goes at ${whole(speed())} times light speed, but it would have to be ${whole(Math.ceil(sim.needed))} times to get there in time.`:"Both photons are split at the same moment. No word is fast enough for that."} So the right photon goes by chance, as if none had been sent.`);
  put("Sum",`We have counted ${whole(sim.sent)} ${sim.sent===1?"couple":"couples"}. ${sim.sent>600?`On the right, ${share(sim.right(0))} went through while the left filter stood at 0°, ${share(sim.right(1))} at 60° and ${share(sim.right(2))} at 120°. But for chance, that is the same for all three. So nobody there can tell from it how the left filter stands.`:""}`);
  for(let i=0;i<3;i++)for(let j=0;j<3;j++){const e=$("TwinGrid").rows[i].cells[j+1],n=sim.count[i][j],t=n?share(sim.same[i][j]/n):"–";if(e.textContent!==t)e.textContent=t}
  lines(b)
 }
 const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)};
 function lines(b){
  const most=max(sim.meant.other,...line_.map(q=>q[1]))>.59?1:.6,[g,W,H]=fit($("TwinLine")),top=max(40,10**Math.ceil(log10(max(1,b.n)))),S=axes(g,W,H,{x0:0,x1:log10(top)*1.06,y0:0,y1:most,yt:most>.6?[0,.25,.5,.75,1]:[0,.1,.2,.3,.4,.5,.6],yf:v=>num(100*v,0)+"%",xt:Array.from({length:floor(log10(top))+1},(_,i)=>i),xf:v=>whole(10**v),xl:"Couples counted, with filters that aren’t alike"}),flat=(v,c)=>line(g,[[S.L,S.y(v)],[S.right,S.y(v)]],c,1.6,[5,4]);
  flat(THIRD,css("--amber"));flat(REAL,css("--sub"));tag(g,"no cards get below this",S.right-4,S.y(THIRD)-6,css("--amber"));tag(g,"real photons",S.right-4,S.y(REAL)+15,css("--sub"));
  const pts=[...line_,...(b.n?[[b.n,b.part]]:[])].map(([n,v])=>[S.x(log10(n)),S.y(v)]);if(pts.length>1)line(g,pts,css("--sea"),2.4);if(pts.length){g.fillStyle=css("--sea");g.beginPath();g.arc(...pts.at(-1),4.5,0,TAU);g.fill()}
  $("TwinLine").setAttribute("aria-label",`How often the two photons do the same with filters that aren’t alike: ${share(b.part)} so far. No cards get below 33.3%, and real photons come to 25%.`)
 }

 // --- A day of looking ----------------------------------------------------------------------------
 function drawDay(){
  if(!day)newDay();const [g,W,H]=fit($("TwinDayStage")),R=min(H*.33,W*.27),x0=W/2,y0=H*.52,turn=TAU*day.minute/1440,part=lost(day.speed,day.minute,how()),ok=part<.5,c=ok?SEA:WARM,sky=g.createLinearGradient(0,0,0,H);sky.addColorStop(0,"#050f1a");sky.addColorStop(1,"#0b2033");g.fillStyle=sky;g.fillRect(0,0,W,H);
  // The aether streams past. If we go along the Earth's axis, it goes straight away from us, and we see it end on.
  const h=how(),flat=cos(h.tilt*PI/180),level=flat>.01;
  for(let i=0;i<46;i++){const y=H*dice(i*3+1),u=(dice(i*5+2)+flat*streaks*(.05+.012*log10(h.wind)))%1,x=u*(W+80)-40,l=26*flat;if(Math.hypot(x-x0,y-y0)<R+6)continue;if(level)line(g,[[x-l,y],[x,y]],"rgba(143,190,214,.35)",1.4);else{const q=(dice(i*7+4)+streaks*.4)%1;g.fillStyle=`rgba(143,190,214,${.6*(1-q)})`;g.beginPath();g.arc(x,y,3*(1-q)+.4,0,TAU);g.fill()}}
  write(g,!level?"the aether streams straight away from us":flat>.9?"the aether streams past →":"the aether streams past → and away from us",14,22,"#9fc0d2",12,"left");
  // The Earth from above the North Pole, with the two places on an east-west line. At midnight that line points along the stream.
  const ball=g.createRadialGradient(x0-R*.35,y0-R*.35,R*.1,x0,y0,R);ball.addColorStop(0,"#5f9fc0");ball.addColorStop(1,"#173a55");g.fillStyle=ball;g.beginPath();g.arc(x0,y0,R,0,TAU);g.fill();g.strokeStyle="rgba(220,240,250,.25)";g.lineWidth=1;for(const f of [.33,.66]){g.beginPath();g.arc(x0,y0,R*f,0,TAU);g.stroke()}
  for(let i=0;i<8;i++){const a=i*TAU/8-turn;line(g,[[x0,y0],[x0+R*cos(a),y0+R*sin(a)]],"rgba(220,240,250,.16)",1)}g.fillStyle="#fff";g.beginPath();g.arc(x0,y0,3,0,TAU);g.fill();write(g,"North Pole",x0,y0+18,"#dcebf3",11);
  const mid=-PI/2-turn,far=.2,spot=a=>[x0+R*1.03*cos(a),y0+R*1.03*sin(a)],a=spot(mid-far),b=spot(mid+far);line(g,[a,b],c,ok?3:4,ok?[]:[4,4]);for(const p of [a,b]){g.fillStyle="#fff";g.beginPath();g.arc(...p,5,0,TAU);g.fill();g.strokeStyle=c;g.lineWidth=2;g.stroke()}
  // Word goes from the place where the photon is split first, by the aether's time. We go to the left here, and the place in front is later.
  const u=(streaks*1.3)%1,[p,q]=a[0]>=b[0]?[a,b]:[b,a];if(ok){g.fillStyle=SEA;g.beginPath();g.arc(p[0]+(q[0]-p[0])*u,p[1]+(q[1]-p[1])*u,3.4,0,TAU);g.fill()}
  const m=needed(day.minute,h.wind,h.tilt);write(g,h.spread?part>1e-12?`word is too late for ${some(part)} now`:"word is in time for every couple now":m>1e12?"word can’t be fast enough now":`word needs ${times(m)} now`,x0,H-14,c,14);write(g,ok?"in time":"too late",W-14,22,c,14,"right");
  dayWords()
 }
 function dayWords(){
  const v=daySpeed(),h=how(),m=tooLate(v,h.wind,h.tilt),p=lost(v,360,h),hour=floor(day.minute/60),k=floor(day.minute%60),n=108/p**2;put("DayClock",`${String(hour).padStart(2,"0")}:${String(k).padStart(2,"0")}`);
  put("LostTop",h.spread?"When the line stands square to the stream, word is too late for":"Word comes too late for");put("Lost",h.spread?some(p):m>=1440?"24 hours":long(m));put("LostUnit",h.spread?"":"a day");
  put("DaySay",p>.99&&m>=1440?`Word at ${times(v)} is too late all day here. So these photons never do as real ones do.`
   :p>.9?`Word at ${times(v)} comes too late for ${long(m)} a day, when the line between the two places stands square to the stream. Then the photons do the same too often. ${h.spread?"":"This is so if both photons are split at exactly the same moment, as nobody can make sure of."}`
   :`The two photons of a couple don’t come at quite the same moment, and that hides it. Even at the best time of day, word at ${times(v)} is too late for only ${some(p)}. ${p<.05?`To notice that, you would have to count about ${n<1e12?times(n).replace(" times light speed",""):whole(+(n/1e12).toPrecision(1))+" million million"} couples at that time of day.`:""}`);
  dayLine()
 }
 /** For which part of the couples word is late, for each half a minute of the day */
 function lateness(){const v=daySpeed(),h=how(),key=JSON.stringify([v,h]);if(curve.key!==key)curve={key,v:Array.from({length:2881},(_,i)=>lost(v,i/2,h))};return curve.v}
 function dayLine(){
  const [g,W,H]=fit($("TwinDayLine")),S=axes(g,W,H,{x0:0,x1:24,y0:0,y1:.6,yt:[0,.1,.2,.3,.4,.5,.6],yf:v=>num(100*v,0)+"%",xt:[0,6,12,18],xf:v=>v+":00",xl:"Time of day"}),v=daySpeed(),h=how(),m=tooLate(v,h.wind,h.tilt),q=lateness(),shade=(a,b,o)=>{g.fillStyle=`rgba(255,140,100,${.2*o})`;g.fillRect(S.x(a/60),S.T,S.x(b/60)-S.x(a/60),S.bottom-S.T)};
  if(h.spread)q.forEach((p,i)=>{if(p>.01&&i<2880)shade(i/2,i/2+.5,p)});
  else if(m>=1440)shade(0,1440,1);
  else for(const at of [360,1080]){shade(at-m/4,at+m/4,1);if(S.x(m/120)-S.x(0)<3){const x=S.x(at/60);g.fillStyle=css("--amber");g.beginPath();g.moveTo(x,S.T+14);g.lineTo(x-5,S.T+5);g.lineTo(x+5,S.T+5);g.fill();if(at===360)tag(g,`late for ${long(m/2)}`,x+9,S.T+13,css("--amber"),"left")}}
  line(g,[[S.L,S.y(REAL)],[S.right,S.y(REAL)]],css("--sub"),1.4,[5,4]);tag(g,"real photons",S.right-4,S.y(.14),css("--sub"));
  line(g,q.map((p,i)=>[S.x(i/120),S.y(REAL+.125*p)]),css("--amber"),1.4);
  day.count.forEach((n,i)=>{if(n>=60){g.fillStyle=css("--sea");g.beginPath();g.arc(S.x((i+.5)/4),S.y(day.same[i]/n),2.6,0,TAU);g.fill()}});
  line(g,[[S.x(day.minute/60),S.T],[S.x(day.minute/60),S.bottom]],css("--ink"),1);
  $("TwinDayLine").setAttribute("aria-label",`How often the two photons do the same through the day, with filters that aren’t alike. Real ones come to 25%. When the line stands square to the stream, word is too late for ${some(lost(v,360,h))}.`)
 }

 // --- Controls ------------------------------------------------------------------------------------
 const paint=()=>kind==="day"?drawDay():draw();
 function controls(){
  const out=(k,s)=>{put(k+"Out",s);$("Twin"+k).setAttribute("aria-valuetext",s)};out("Speed",speed()===1?"at light speed":whole(speed())+" times light speed");out("Late",`${num(AWAY+late(),late()%1?1:0)} steps from the lamp, the left one ${AWAY}`);out("DaySpeed",times(daySpeed()));
  $("TwinDeck").hidden=rule()!=="cards";$("TwinWord").hidden=rule()!=="told";for(const b of $("TwinDeck").querySelectorAll("button"))b.setAttribute("aria-pressed",String(deck.includes(+b.dataset.k)));
  for(const b of $("TwinKind").children)b.setAttribute("aria-pressed",String(b.dataset.k===kind));$("TwinFiltersPart").hidden=kind!=="filters";$("TwinDayPart").hidden=kind!=="day"
 }
 const restart=()=>{controls();if(kind==="day")newDay();else begin();if(!playing)paint()};
 const run=()=>{if(calm()){if(kind==="day")day.advance(300,40);else{sim.many(400);time=.62*AWAY}}paint();if(!playing)toggle()};
 function look({part="filters",rule:r="chance",cards=[1,2,3,4,5,6],fast=9,late:l=2,pace="usual",word=4,stream=370,tilt=-7,spread=1}={}){kind=part;deck=[...cards];for(const [k,v] of Object.entries({Rule:r,Speed:fast,Late:l,Pace:pace,DaySpeed:word,Wind:stream,Tilt:tilt,Spread:spread}))$("Twin"+k).value=String(v);controls();sim=day=null;if(kind==="day")newDay();else begin();run()}
 const looks={chance:()=>look(),cards:()=>look({rule:"cards"}),light:()=>look({rule:"told",fast:0}),told:()=>look({rule:"told"}),many:()=>look({rule:"told",pace:"many"}),day:()=>look({part:"day"}),fleming:()=>look({part:"day",word:10.3})};
 function setup(){
  for(const b of $("TwinDeck").querySelectorAll("button"))b.onclick=()=>{const k=+b.dataset.k;deck=deck.includes(k)?deck.filter(c=>c!==k):[...deck,k];if(!deck.length)deck=[k];restart()};
  for(const b of $("TwinKind").children)b.onclick=()=>{kind=b.dataset.k;controls();paint()};
  $("TwinRule").onchange=restart;for(const k of ["Speed","Late","DaySpeed"])$("Twin"+k).oninput=restart;for(const k of ["Wind","Tilt","Spread"])$("Twin"+k).onchange=restart;$("TwinAgain").onclick=()=>{begin();run()};
  for(const k of Object.keys(looks))$("Twin"+k[0].toUpperCase()+k.slice(1)+"Show").onclick=looks[k];
  controls();const R=D.rules,p=v=>num(100*v,1)+"%";
  for(const [k,s] of [["chance","Each goes by its own chance"],["best","Cards: the six that don’t say the same three times"],["cards","Cards: all eight"],["told","Word comes in time"],["late","Word comes too late"]])fill("TwinRows",[s,p(R[k].same),p(R[k].other),R[k].bell===undefined?"–":num(R[k].bell,2)]);
  D.set.speeds.forEach((v,i)=>fill("TwinLateRows",[times(v).replace(" times light speed",""),...D.set.winds.map(w=>long(D.late[w][i])),some(D.lost[i])]));
  $("TwinSearchSay").textContent=`We also dealt cards in ${whole(D.search.cards)} uneven ways, made up at random. None got below a third. And we made up ${whole(D.search.tries)} rules in which both photons share a secret, and do as it says or by odds that it gives. None passed 2 in John Bell’s sum, which no plan made at the lamp can pass, as long as the lamp can’t know how the filters will stand. Quantum mechanics comes to ${num(2*Math.SQRT2,2)}, and experiments pass 2 as well.`
 }
 function show(part){(looks[part]??looks.chance)()}
 return {draw:()=>paint(),tick,start(){if(!sim)begin()},setup,show}
})();
