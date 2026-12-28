// --- Could we feel the aether rush by? A flash of light in a room of mirrors that rushes through it ---
const windData=/*WIND*/;
const breeze=(()=>{
 const D=windData,{Room,trip,ROOM,START,ARC}=WindWorld,TAU=2*Math.PI,GAP=.42,END=2,FASTEST={kept:60,passed:60,alone:30},{sin,cos,min,max,abs,sqrt,PI}=Math,clamp=(v,a,b)=>max(a,min(b,v));
 const HIGH=max(...D.seen["rest/all"].filter(q=>q[0]>5).map(q=>abs(q[1])));
 let room=null,owed=0,glow=document.createElement("canvas");
 const kind=()=>$("WindKind").value,speed=()=>+$("WindSpeed").value/100,two=()=>$("WindMirrors").value==="two",turn=()=>+$("WindTurn").value*PI/180,pace=()=>+$("WindPace").value;
 const shape=()=>speed()?D.shapes[kind()+"/"+speed()]:[1,1,1],arms=()=>two()?[turn(),turn()+PI/2]:null,ways=()=>arms()??[0,PI/2];
 /** How long light takes there and back along each arm, or to the end and to the side, by the room's own clock */
 const times=()=>ways().map(a=>trip(speed(),shape(),a)*shape()[2]);

 // --- What goes on ----------------------------------------------------------------------------------
 function begin(){owed=0;room=new Room({v:speed(),shape:shape(),arms:arms()})}
 const over=()=>room.own>max(...times())+START+END,back=()=>room.own>max(...times())+START+.9;

 // --- The stage --------------------------------------------------------------------------------------
 const write=(g,s,x,y,c="#cfe0ea",side="center")=>{g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.8)";g.strokeText(s,x,y);g.fillStyle=c;g.fillText(s,x,y)};
 function stage(){
  const [g,W,H]=fit($("WindStage")),v=speed(),[long,wide]=shape(),r=room,past=$("WindFrom").value==="pairs",whole=(max(...times())+START+END)/r.pace,far=2*ROOM*max(1,long)+.5+(past?v*whole:0),k=min((H-46)/(2*ROOM*max(1,wide)+.3),(W-10)/far),x0=W/2+(past?(r.time-whole/2)*v*k:0),y0=(H-34)/2+4;
  const sky=g.createLinearGradient(0,0,0,H);sky.addColorStop(0,"#050f1a");sky.addColorStop(1,"#0b2033");g.fillStyle=sky;g.fillRect(0,0,W,H);
  // The light
  const n=r.n,X=glow.width=glow.height=n,c=glow.getContext("2d"),im=c.createImageData(X,X);
  for(let i=0;i<n;i++)for(let j=0;j<n;j++){const u=r.u[(i+2)*r.row+j+2],o=4*(j*n+i),C=u>0?[255,186,96]:[96,206,255];im.data[o]=C[0];im.data[o+1]=C[1];im.data[o+2]=C[2];im.data[o+3]=235*min(1,sqrt(max(0,abs(u)-.012)*1.5))}
  c.putImageData(im,0,0);g.imageSmoothingEnabled=true;const s=n*r.h*k;g.drawImage(glow,x0-s/2,y0-s/2,s,s);
  // The pairs stay where they are, and turn a little as light goes by
  const slip=((past?(W/2-whole/2*v*k)/k:W/2/k-r.time*v)%GAP+GAP)%GAP,l=.15*k;g.lineCap="round";
  for(let x=slip-GAP;x*k<W+l;x+=GAP)for(let y=(y0/k)%GAP-GAP;y*k<H-26;y+=GAP){const u=r.light(x-x0/k,y-y0/k),a=PI/2+1.45*Math.tanh(1.6*u),b=min(1,.26+abs(u)*2.4),p=x*k,q=y*k,dx=l*cos(a),dy=l*sin(a);line(g,[[p-dx,q-dy],[p,q]],`rgba(255,170,110,${b})`,1.7);line(g,[[p,q],[p+dx,q+dy]],`rgba(170,232,255,${b})`,1.7)}
  g.lineCap="butt";
  // The mirrors, as they are at rest, and the lamp
  const at=(a,f=1)=>[x0+f*ROOM*long*cos(a)*k,y0+f*ROOM*wide*sin(a)*k],arc=(a,b,f,color,w,dash)=>line(g,Array.from({length:49},(_,i)=>at(a+(b-a)*i/48,f)),color,w,dash),thick=max(3,.1*k),out=1+.05/ROOM;
  if(long!==1){g.setLineDash([4,5]);g.strokeStyle="rgba(255,224,138,.6)";g.lineWidth=1.3;g.beginPath();g.arc(x0,y0,ROOM*k,0,TAU);g.stroke();g.setLineDash([])}
  if(two())arms().forEach((a,i)=>{line(g,[at(a,.05),at(a)],"rgba(200,220,235,.45)",1.4);arc(a-ARC,a+ARC,out,"#dfeaf1",thick);
   const [e,f]=[ROOM*long*cos(a),ROOM*wide*sin(a)],q=e*v,z=sqrt(q*q+(e*e+f*f)*(1-v*v)),go=(z+q)/(1-v*v),come=(z-q)/(1-v*v),t=r.time-START/r.pace;if(t>0&&t<go+come+.6){const w=t<go?t/go:max(0,1-(t-go)/come);g.fillStyle=["#fff3c4","#c4f3d2"][i];g.beginPath();g.arc(...at(a,w),5,0,TAU);g.fill();g.strokeStyle="#07131f";g.lineWidth=1.2;g.stroke()}});
  else arc(0,TAU,out,"#dfeaf1",thick);
  const lit=clamp(1-abs(r.own-START)/.5,0,1);g.fillStyle=lit?`rgba(255,240,190,${lit})`:"#8fa3b3";g.beginPath();g.arc(x0,y0,4+7*lit,0,TAU);g.fill();g.strokeStyle="#dfeaf1";g.lineWidth=1.4;g.beginPath();g.arc(x0,y0,5,0,TAU);g.stroke();
  if(long!==1&&!past)write(g,"dashed: at rest",8,17,"#ffe08a","left");
  // The wind
  const Y=H-26,L=60*v/.6,d=past?1:-1;if(v){line(g,[[W/2-L*d,Y],[W/2+L*d,Y]],"#cfe0ea",2);line(g,[[W/2+(L-8)*d,Y-6],[W/2+L*d,Y],[W/2+(L-8)*d,Y+6]],"#cfe0ea",2)}
  write(g,v?past?`the room goes at ${pct(v,0)} of light speed`:`the aether goes past at ${pct(v,0)} of light speed`:"the room is at rest",W/2,H-9)
 }

 // --- What it says ------------------------------------------------------------------------------
 const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)},put=(k,s)=>{if($(k).textContent!==s)$(k).textContent=s};
 /** The most that the light has swung at the lamp since it came back, next to at rest */
 const high=()=>{const t=min(...times())+START-1.1;return max(0,...room.seen.filter(q=>q[0]>t).map(q=>abs(q[1])))/HIGH};
 function readings(){
  const v=speed(),k=kind(),[a,b]=times(),late=abs(a-b),agree=late<.005,rest=abs(a-2*ROOM)<.005,back2=num(2*ROOM,2);
  if(!back()){put("WindMeterOf","By the room’s own clock, since the flash");put("WindMeter",num(max(0,room.own-START),1)+" T₀")}
  else if(two()){put("WindMeterOf","In straight lines, light from the two arms is back");put("WindMeter",agree?"at once":num(late,2)+" T₀ apart")}
  else{put("WindMeterOf","Back at the lamp, the light swings");put("WindMeter",pct(high(),0)+" as far as at rest")}
  const [A,B]=two()?["along the first arm and back","along the second"]:["to the front and back","to the side and back"];
  put("WindSum","In straight lines, and by the room’s own clock, light takes "+(!agree?`${num(a,2)} T₀ ${A}, and ${num(b,2)} T₀ ${B}. At rest it takes ${back2} T₀ either way.`:`${num(a,2)} T₀ ${two()?"along either arm and back":"to any mirror and back"}${!v?".":rest?", just as it does at rest.":`. At rest it takes ${back2} T₀.`}`));
  put("WindTold",!over()?"The light is on its way.":two()?`The light is back. In straight lines, the two arms ${agree?"agree":`are ${num(late,2)} T₀ apart`}.`:`The light is back. At the lamp it swings ${pct(high(),0)} as far as at rest.`);
  put("WindSay",!v?"At rest light gets to all the mirrors at once, and it all comes back at once. Now let the room go.":k==="passed"?"We gave this room the shape and the clock that our patches of light came close to when pairs hand their swing on. It is shorter the way it goes, and its clocks are as much slower. That hides the wind: the light comes back just as it does at rest. Whoever is in the room can’t tell from it that they are on the move.":agree?"With each arm turned halfway into the wind, light is late on both by as much. So here the arms agree with each other, but not with a room at rest. Turn them on.":k==="kept"?"This room keeps its shape, and only its clocks slow down. That is the simplest way to read Fleming. But then light takes longer to the front and back than to the side and back. So whoever is in the room can feel the aether rush by.":"We gave this room the shape that our patches of light had when each pair keeps its swing to itself. On the move it gets longer, and wider too. That makes light even later, so the wind shows all the more. Much faster than this, such patches don’t hold together.");
  put("WindClock",num(room.own,1)+" T₀");chart()
 }
 function chart(){
  const [g,W,H]=fit($("WindLine")),t=two(),top=t?2.5:3.4,S=axes(g,W,H,{x0:0,x1:11,y0:-top,y1:top,yt:t?[-1,0,1]:[-2,0,2],yf:v=>num(v,0),xt:[0,2,4,6,8,10],xf:v=>num(v,0),xl:"The room’s own time, T₀"}),at=q=>[S.x(q[0]),S.y(clamp(q[1],-top,top))],rest=D.seen[t?"rest/two":"rest/all"];
  line(g,rest.filter(q=>q[0]<11).map(at),css("--sub"),1.6,[6,5]);line(g,room.seen.filter((q,i)=>!(i%2)&&q[0]<11).map(at),css("--sea"),2.5);
  tag(g,"light in the middle",S.L+8,S.T+12,css("--sea"),"left");tag(g,"dashed: at rest",S.L+8,S.T+28,css("--sub"),"left");tag(g,"the flash",S.x(START)+16,S.bottom-8,css("--sub"),"left");tag(g,"back again",S.x(START+2*ROOM)+6,S.T+12,css("--sub"),"center")
 }
 /** How much later light is back from the first arm than from the second, however they are turned */
 function turned(){
  const [g,W,H]=fit($("WindArms")),v=D.turned,S=axes(g,W,H,{x0:0,x1:90,y0:-.34,y1:.34,yt:[-.2,0,.2],yf:v=>num(v,1),xt:[0,15,30,45,60,75,90],xf:v=>v+"°",xl:`How far the arms are turned, at ${pct(v,0)} of light speed`}),p=sqrt(1-v*v);
  for(const [k,c] of [["kept","--amber"],["passed","--sea"]]){const s=v=>D.shapes[k+"/"+v],late=t=>p*(trip(v,s(v),t*PI/180)-trip(v,s(v),t*PI/180+PI/2)),run=t=>D.arms[k].find(q=>q[0]===t)[1];line(g,Array.from({length:46},(_,i)=>[S.x(2*i),S.y(late(2*i))]),css(c),2.2);for(const t of D.turns.filter(t=>t<=90)){g.fillStyle=css(c);g.beginPath();g.arc(S.x(t),S.y(p*(run(t)-run(t+90))),4,0,TAU);g.fill()}}
  tag(g,"a room that keeps its shape",S.x(33),S.y(.17),css("--amber"),"left");tag(g,"a room that gets shorter",S.right-4,S.y(0)-9,css("--sea"));tag(g,"first arm later, T₀",S.L+8,S.bottom-8,css("--sub"),"left")
 }

 // --- Controls ------------------------------------------------------------------------------------
 function controls(){
  const most=FASTEST[kind()];if(+$("WindSpeed").value>most)$("WindSpeed").value=most;$("WindSpeed").max=most;$("WindTurnBar").hidden=!two();
  const say=(k,s)=>{$("Wind"+k+"Out").textContent=s;$("Wind"+k).setAttribute("aria-valuetext",s)};say("Speed",pct(speed(),0)+" of light speed");say("Turn",num(+$("WindTurn").value,0)+"°");
  $("WindNote").textContent=`Seen from above. ${two()?"The two dots go in straight lines, at light speed next to the aether, and the times in the text are theirs. ":""}Each stick is a pair, and orange and blue are the light. The pairs stay with the aether, so ${$("WindFrom").value==="room"?"they stream through the room as it rushes along":"the room rushes past them"}. In the chart is the light that is seen in the middle.`
 }
 function restart(){controls();begin();if(!playing)draw()}
 function draw(){if(!room)begin();stage();readings();turned()}
 function tick(dt){
  if(!room)begin();const t=performance.now(),usual=1.3*pace()/room.pace,d=room.step;owed=min(max(4*d,usual*.12),owed+dt*usual);
  while(owed>=2*d&&!over()){room.advance(2);owed-=2*d;if(performance.now()-t>24){owed=0;break}}stage();readings();return !over()
 }
 function stand({which="kept",v=60,mirrors="all",turn=0,from="room"}={}){$("WindKind").value=which;$("WindSpeed").max=60;$("WindSpeed").value=v;$("WindMirrors").value=mirrors;$("WindTurn").value=turn;$("WindFrom").value=from;controls();begin();draw();if(!playing)toggle()}
 const looks={kept:()=>stand(),passed:()=>stand({which:"passed"}),rest:()=>stand({v:0}),arms:()=>stand({mirrors:"two"}),hidden:()=>stand({which:"passed",mirrors:"two"}),past:()=>stand({which:"passed",from:"pairs"}),alone:()=>stand({which:"alone",v:30})};
 function setup(){
  for(const k of ["Kind","Mirrors"])$("Wind"+k).onchange=restart;for(const k of ["Speed","Turn"])$("Wind"+k).oninput=restart;$("WindFrom").onchange=()=>{controls();if(!playing)draw()};$("WindPace").onchange=()=>{};
  $("WindAgain").onclick=()=>{begin();if(!playing)toggle();else draw()};for(const k of ["Kept","Passed","Rest","Arms","Hidden","Past","Alone"])$("Wind"+k+"Show").onclick=looks[k.toLowerCase()];controls();words()
 }
 function words(){
  const names={kept:"keeps its shape",passed:"gets shorter by the rule",alone:"has the shape of patches whose pairs keep their swing",patch:"has just the shape and clock that our patches had",prompt:"gets shorter by the rule, but its lamp flashes all at once"},own=(k,v,t)=>num(t*D.shapes[(k==="prompt"?"passed":k)+"/"+v][2],2);
  for(const [k,rows] of [...Object.entries(D.rows),...Object.entries(D.tried)])for(const [v,a,A,b,B,h] of rows)fill("WindRows",[names[k],pct(v,k==="patch"?1:0),own(k,v,a),own(k,v,A),own(k,v,b),own(k,v,B),pct(h,0)]);
  const at=(k,v)=>D.rows[k].find(r=>r[0]===v),[,a,,b]=at("passed",.6),p=.8,worst=max(...Object.values(D.rows).flat().flatMap(r=>[abs(r[1]/r[2]-1),abs(r[3]/r[4]-1)])),f=D.fine.kept,r=at("kept",.5),[u,c,,d,,h]=D.tried.patch.at(-1),w=D.shapes["patch/"+u],m=D.tried.prompt[0];
  $("WindHonest").textContent="Worked out in your browser as you watch, in the flat world. The light goes at light speed next to the aether, and to nothing else. The room starts as a circle, 3 λ₀ from the lamp to the mirrors. We put in its shape and its clock. The chart shows the light itself, and times are by the room’s own clock, which slows as it goes faster.";
  $("WindTurnedSay").textContent=`We turned our arms too, in a room that goes at ${pct(D.turned,0)} of light speed, and timed one arm at a time. The dots below are our runs, and the lines are what light does in straight lines. In a room that keeps its shape, first one arm’s light is late and then the other’s. In one that gets shorter by the rule, they never differ.`;
  $("WindHideSay").textContent=`In “Falling alike” we pushed a patch of light along. When pairs hand their swing on at light speed, it got shorter the way it went, and turned more slowly, both by close to √(1−v²). Nobody told it to. Here we did tell the room. We gave it just that shape and that clock, and a lamp that flashes a little earlier at the back than at the front. Then the wind is gone. At 60% of light speed, light was back after ${num(a*p,2)} T₀ from the front and ${num(b*p,2)} T₀ from the side, where at rest it takes ${num(2*ROOM,2)}. It all came back at once, and at the lamp it swung ${pct(at("passed",.6)[5],0)} as far as at rest. In the room that kept its shape it was only ${pct(at("kept",.6)[5],0)}.`;
  $("WindTriedSay").textContent=`Our patches weren’t quite so neat. The one that we pushed to ${pct(u,1)} was ${pct(w[0],1)} as long, and its clock went at ${pct(w[2],1)} of its pace, where the rule says ${pct(sqrt(1-u*u),1)} for both. A room with just that shape and that clock hides the wind nearly as well: ${num(c*w[2],2)} T₀ to the front and back, ${num(d*w[2],2)} to the side, and ${pct(h,0)} as far. And if the lamp flashes all at once, it is ${num(m[1]*p,2)}, ${num(m[3]*p,2)} and ${pct(m[5],0)}. So it is the shape and the clock that hide it, and not the lamp.`;
  $("WindFineSay").textContent=`Times are in T₀, by the room’s own clock. They agree with light in straight lines to within ${pct(worst,1)}. The room that keeps its shape is worst, because its light comes back stretched out. With cells two thirds as big, in that room at 50% of light speed, light took ${num(f[0]*sqrt(.75),2)} and ${num(f[1]*sqrt(.75),2)} instead of ${num(r[1]*sqrt(.75),2)} and ${num(r[3]*sqrt(.75),2)}, and swung ${pct(f[2],0)} as far at the lamp instead of ${pct(r[5],0)}. The last column is the most that the light swings at the lamp when it comes back. In the room that gets longer the lamp gets bigger too, so at low speeds its light swings a little further than at rest.`
 }
 function show(part){(looks[part]??looks.kept)()}
 return {draw,tick,start(){if(!room||over())begin()},setup,show}
})();
