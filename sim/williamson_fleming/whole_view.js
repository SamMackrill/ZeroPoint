// --- Why is every charge the same? ---
const wholeData=/*WHOLE*/;
const wholes=(()=>{
 const D=wholeData,S=D.set,{Row}=WholeWorld,{min,max,abs,round,floor,hypot,sin,cos,sqrt,exp,tanh,PI,random}=Math,clamp=(v,a,b)=>max(a,min(b,v)),TAU=2*PI,LOOK=.5,LEAN=.5;
 const el=k=>$("Whole"+k),put=(k,v)=>{const e=el(k);if(e.textContent!==v)e.textContent=v},percent=(v,d=0)=>num(100*v,d).replace(/^−(?=0(\.0*)?$)/,"")+"%",part=(v,d=2)=>num(v,d).replace(/^−(?=0(\.0*)?$)/,"");
 // One wave more than in empty space is an electron, so its charge is minus one
 const charge=(count,d=2)=>{const t=part(-count,d);return +t.replace("−","-")>0?"+"+t:t},night=(g,x,y,W,H)=>{const q=g.createLinearGradient(0,y,0,y+H);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(x,y,W,H)};
 let clock=0;

 // --- A row of pairs --------------------------------------------------------------------------------------
 /** One pair: a stick that points where its dial does. Straight up is in step with all others. */
 function stick(g,x,y,r,up,early,lit=1){
  const l=hypot(up,early)||1,u=up/l,e=early/l,far=clamp((1-u)/2,0,1);g.lineCap="round";
  g.fillStyle=`rgba(255,205,95,${.34*far*lit})`;g.beginPath();g.arc(x,y,r*1.12,0,TAU);g.fill();g.strokeStyle=`rgba(150,195,225,${.16+.4*far})`;g.lineWidth=1;g.beginPath();g.arc(x,y,r*1.12,0,TAU);g.stroke();
  const q=r*.92*min(1,l);for(const [s,c] of [[-1,"118,186,255"],[1,"255,128,108"]]){g.strokeStyle=`rgba(${c},${.55+.45*far})`;g.lineWidth=max(2,r*.26);g.beginPath();g.moveTo(x,y);g.lineTo(x+s*q*e,y-s*q*u);g.stroke()}
 }
 /** The pairs along a row, and under them how many waves there are more or fewer than in empty space. `view` is how far we look to both sides. */
 function band(g,W,top,H,r,{view,most=.2,push=0,shape=null,name="",tone=null,plain=false,big=11}){
  const X=v=>W/2+v/view*(W/2-14),every=[1,1.5,2,2.5,3,4,5,6,8].find(q=>q/view*(W/2-14)>=(plain?15:big>11?26:19))||8,R=min(big,every/view*(W/2-14)*.43),y=top+max(R*1.5+6,H*.24),base=top+H*.9,tall=H*.52,n=r.n,raw=r.charge(),q=raw.map((v,i)=>.25*raw[i?i-1:n-1]+.5*v+.25*raw[i+1<n?i+1:0]);
  const at=(f,v)=>{const i=clamp(v/r.dx+(n-1)/2,0,n-1.001),a=i|0;return f[a]*(1-i+a)+f[a+1]*(i-a)};
  if(shape){const mid=y+R*1.9;g.strokeStyle=g.fillStyle="rgba(255,240,190,.85)";g.lineWidth=2;for(let v=-12;v<=12;v+=3){const f=(shape(v-.05)-shape(v+.05))/.1*push,l=clamp(f*90,-34,34);if(abs(l)<3||abs(X(v))>W)continue;const x=X(v),s=Math.sign(l);g.beginPath();g.moveTo(x-l/2,mid);g.lineTo(x+l/2,mid);g.moveTo(x+l/2-5*s,mid-4);g.lineTo(x+l/2,mid);g.lineTo(x+l/2-5*s,mid+4);g.stroke()}}
  for(let v=-floor(view/every)*every;v<=view;v+=every)stick(g,X(v),y,R,at(r.sig,v),at(r.pi,v));
  g.strokeStyle="rgba(150,195,225,.4)";g.lineWidth=1;g.beginPath();g.moveTo(14,base);g.lineTo(W-14,base);g.stroke();
  const pts=[];for(let i=0;i<n;i++)if(abs(r.x[i])<=view)pts.push([X(r.x[i]),base-clamp(q[i]/r.dx/most,-1.2,1.2)*tall]);
  for(const [s,c,d] of [[1,"118,186,255","rgba(118,186,255,.38)"],[-1,"255,128,108","rgba(255,128,108,.38)"]]){const p=pts.map(([x,v])=>[x,s>0?min(v,base):max(v,base)]);g.fillStyle=tone&&s>0?tone[1]:d;g.beginPath();g.moveTo(p[0][0],base);for(const a of p)g.lineTo(...a);g.lineTo(p.at(-1)[0],base);g.fill();g.strokeStyle=tone&&s>0?tone[0]:`rgb(${c})`;g.lineWidth=2;g.beginPath();p.forEach((a,i)=>i?g.lineTo(...a):g.moveTo(...a));g.stroke()}
  if(name){g.font="600 13px system-ui,sans-serif";g.textAlign="left";g.fillStyle="#cfe0ea";g.fillText(name,16,top+H*.9-tall*.8)}
  return X
 }

 // --- Turned by hand --------------------------------------------------------------------------------------
 const hand=new Row({n:240}),VIEW=10;let count=0,lone=[];
 function solve(){
  const t=+el("Far").value,w=+el("Wide").value;hand.twist(t,w).fill();count=hand.near(0,20);
  // The places in the gap, as far as they belong to the turn that we see, and not to the far side where the dials go back
  lone=[];for(let i=0;i<hand.n;i++){const e=hand.levels[i];if(abs(e)<.995){const w=hand.wave(i);let near=0;for(let j=0;j<hand.n;j++)if(abs(hand.x[j])<20)near+=w[j]*w[j];if(near>.5)lone.push([e,Float64Array.from(w)])}}
 }
 function top(){const [g,W,H]=fit(el("Stage"));night(g,0,0,W,H);band(g,W,0,H,hand,{view:VIEW,most:.42,big:17});g.font="600 13px system-ui,sans-serif";g.textAlign="center";g.fillStyle="#cfe0ea";g.fillText(abs(count)<.005?"no charge":`charge ${charge(count)}`,W/2,H-6)}
 function ladder(){
  const [g,W,H]=fit(el("Ladder")),y=e=>H/2-e*(H/2-10)/1.7,x=v=>60+(v/VIEW+1)/2*(W-72);g.font="11px system-ui,sans-serif";
  g.fillStyle=css("--blband");g.fillRect(60,y(-1),W-72,y(-1.7)-y(-1));g.strokeStyle=css("--blue");g.lineWidth=1.4;for(let e=-1.03;e>-1.68;e-=.08){g.beginPath();g.moveTo(60,y(e));g.lineTo(W-12,y(e));g.stroke()}
  g.strokeStyle=css("--line");for(let e=1.03;e<1.68;e+=.08){g.beginPath();g.moveTo(60,y(e));g.lineTo(W-12,y(e));g.stroke()}
  g.setLineDash([5,4]);g.strokeStyle=css("--sub");g.beginPath();g.moveTo(60,y(0));g.lineTo(W-12,y(0));g.stroke();g.setLineDash([]);
  g.fillStyle=css("--sub");g.textAlign="right";g.textBaseline="middle";for(const [e,t] of [[1,"mc²"],[0,"0"],[-1,"−mc²"]])g.fillText(t,54,y(e));g.textAlign="center";g.fillStyle=css("--ink");g.font="600 12px system-ui,sans-serif";
  for(const [e,t] of [[1.36,"free"],[-1.36,"all taken, in empty space too"]]){const w=g.measureText(t).width+12;g.fillStyle=css("--blpaper");g.fillRect(60+(W-72)/2-w/2,y(e)-10,w,20);g.fillStyle=css("--ink");g.fillText(t,60+(W-72)/2,y(e))}
  for(const [e,w] of lone){const c=css(e<0?"--blue":"--amber"),pts=[];for(let i=1;i<hand.n-1;i++)if(abs(hand.x[i])<=VIEW)pts.push([x(hand.x[i]),y(e)-(.25*w[i-1]**2+.5*w[i]**2+.25*w[i+1]**2)*180]);
   g.fillStyle=c;g.globalAlpha=.25;g.beginPath();g.moveTo(pts[0][0],y(e));for(const p of pts)g.lineTo(...p);g.lineTo(pts.at(-1)[0],y(e));g.fill();g.globalAlpha=1;line(g,pts,c,2.4)}
  g.textBaseline="alphabetic"
 }
 function words(){
  const t=+el("Far").value,w=+el("Wide").value,a=abs(t),whole=abs(a-round(a))<.01,none=abs(count)<.01,lost=round(abs(t-count)),sign=t>0?"minus":"plus";
  put("FarOut",part(t)+(a===1?" turn":" turns"));put("WideOut","± "+num(w,1));put("Left",part(t));put("Right",abs(count)<.005?"0":charge(count));
  put("Say",a<.01?"All pairs are in step. The sea is there, but it is the same everywhere, so you notice nothing of it.":
   none?"The dials go round so sharply that no wave can follow them. To the waves it is as if they didn’t turn at all. No charge gathers, not even a part of one.":
   lost?`The dials go round so sharply that not every wave can follow. ${lost===1?"One is":"Two are"} missing from what should have gathered. It is always a whole one that is missing, never a part. Make the stretch wider.`:
   !whole&&a<1?`The dials go ${percent(a)} of the way round, and the sea shifts by just as much of a wave. But a row can’t end like this. Far off, all pairs are in step again, so somewhere the dials must go back or go on. Only a whole turn can stand by itself.`:
   a<1.01?`The dials go right round once, and exactly one ${t>0?"wave more":"wave fewer"} than in empty space is here. That is ${t>0?"an electron’s charge":"a positron’s charge"}. Make the turn wider or tighter: the charge gets wider or tighter too, but it stays one, until the turn is too sharp for any wave to follow.`:
   whole?"The dials go round twice, and exactly two charges gather.":`One whole ${sign} charge, and a part of the next. It would have to be finished somewhere further on.`);
  for(const [k,q] of Object.entries(PICKS))el(k+"Pick").setAttribute("aria-pressed",String(abs(q-t)<.001))
 }
 const PICKS={Quarter:.25,Half:.5,One:1,Two:2,Back:-1};
 function changed(){solve();words();top();ladder()}

 // --- Let go ----------------------------------------------------------------------------------------------
 const LONG=S.pushed,WAIT={push:150,alike:110,other:160},KINDS={half:"Half",apart:"Apart",alike:"Alike",other:"Other"};
 const mould={fade:x=>exp(-((x/12)**8)),half(x){return this.fade(x)*x*(1+tanh(x))/2},apart(x){return this.fade(x)*x*tanh(x)}};
 let kind="half",one=null,old=null,track=[],running=false,finger=null;
 const pushing=()=>(kind==="half"||kind==="apart"),over=()=>one.time>=(pushing()?WAIT.push:WAIT[kind])-1e-6,hard=()=>+el("Hard").value;
 function lay(k=kind){
  kind=k;one=new Row(S.rules);if(pushing()){one.set(D.one).fill();old=new Row(S.hole).set(D.hole).fill()}else{one.two(D.one,k==="alike"?8:5,k==="alike").fill();old=null}
  track=[];note();el("Hard").disabled=!pushing()
 }
 /** Charge on the left and on the right, for two of them */
 const sides=()=>{const q=one.charge();let l=0,r=0;for(let i=0;i<one.n;i++)if(one.x[i]<0)l+=q[i];else r+=q[i];return [l,r]};
 function note(){track.push(pushing()?[one.time,one.near(one.middle(),S.room),old.near(old.middle(),S.room)]:[one.time,...sides()])}
 function force(r){
  const V=r.press??=new Float64Array(r.n),t=r.time,f=pushing()&&t<LONG?hard()*sin(PI*t/LONG)**2:0;if(!f&&finger===null)return null;
  for(let i=0;i<r.n;i++)V[i]=(f?f*mould[kind](r.x[i]):0)-(finger===null?0:2.2/sqrt(r.away(i,finger)**2+9));return V
 }
 function go(time){
  const many=max(1,round(time/one.dt));for(const r of [one,old])if(r){const calm_=pushing()&&r.time>LONG,mid=r===old?r.middle():0;r.run(many,{push:force(r),rub:calm_?.05:kind==="other"?(r.edge??=r.x.map(x=>.4*clamp((abs(x)-22)/14,0,1)**2)):0,soak:r===old?(r.wet??=new Float64Array(r.n)).map((_,i)=>1-r.dt*.5*clamp((abs(r.away(i,mid))-22)/18,0,1)**2):null})}
  if(one.time-track.at(-1)[0]>=.99)note()
 }
 /** How far to both sides we look. Two of them can go all the way round. */
 const seen=W=>pushing()?W<520?24:38:39.5;
 function lanes(){
  const [g,W,H]=fit(el("Film"));night(g,0,0,W,H);const t=one.time,f=pushing()&&t<LONG?hard()*sin(PI*t/LONG)**2:0,shape=f?v=>mould[kind](v):null,view=seen(W);
  if(old){band(g,W,0,H/2,one,{view,push:f,shape,name:"A whole turn"});g.strokeStyle="rgba(150,195,225,.3)";g.beginPath();g.moveTo(0,H/2);g.lineTo(W,H/2);g.stroke();band(g,W,H/2,H/2,old,{view,push:f,shape,most:.45,name:"Like our last one: a wave in a hole",tone:["#d7b6ff","rgba(190,150,255,.38)"]})}
  else{const h=min(H,330),top=(H-h)/2;band(g,W,top,h,one,{view})}
  if(finger!==null){const x=W/2+finger/view*(W/2-14);g.fillStyle="rgba(255,128,108,.25)";g.beginPath();g.arc(x,H/2,30,0,TAU);g.fill();g.strokeStyle="#ff9e8c";g.lineWidth=2.5;g.beginPath();g.moveTo(x-9,H/2);g.lineTo(x+9,H/2);g.moveTo(x,H/2-9);g.lineTo(x,H/2+9);g.stroke()}
 }
 function filmWords(){
  const q=track.at(-1),t=one.time,done=over(),[l,r]=pushing()?[q[1],q[2]]:[q[1],q[2]];
  const press=finger===null?null:"There is a plus charge at your finger now. It pulls the electron. Until the electron gets there, look at the sea right by your finger. It gathers a little, and thins out beside that. So the plus charge polarises the aether.";
  if(pushing()){
   put("LeftName","The whole turn has");put("LeftBig",charge(l));put("LeftSay","electron charges, within reach of its middle");put("RightName","The wave in a hole has");put("RightBig",percent(r));put("RightSay","of its wave, and so of its charge");
   put("FilmSay",press??(t<LONG?`The same push acts on both, but only ${kind==="half"?"on their right halves":"to pull their two halves apart"}.`:!done?"The push is over. Some waves run about, and we let those of the pairs die down.":
    `Now it is quiet again. The whole turn still has its whole charge${l>.985?"":", but for waves that slosh about"}. The wave in a hole has lost ${percent(1-r)} of its own for good.`))
  }else{
   put("LeftName","On the left");put("LeftBig",charge(l));put("LeftSay","electron charges");put("RightName","On the right");put("RightBig",charge(r));put("RightSay","electron charges");
   put("FilmSay",press??(kind==="alike"?(t<2?"Two whole turns, both the same way round. We only let them go.":t<45?"They push each other away. Nobody told them to. The waves of the sea need more energy when two turns are close, and that is all.":"The row closes on itself, so on the far side they come near each other again, and turn back once more."):
    t<2?"A whole turn, and beside it a whole turn back. We only let them go.":t<9?"They pull each other, and fall together.":!done?"They go through each other, to and fro. But no dial goes right round any more, and each time some of the energy runs off as waves.":"The one has undone the other. A little of the swinging is left, and it is still dying down. An electron and a positron, too, can go round each other for a while before they are gone."))
  }
  for(const [k,b] of Object.entries(KINDS))el(b+"Go").setAttribute("aria-pressed",String(k===kind));put("HardOut",num(hard(),2))
 }
 function history_(){
  const long=pushing()?WAIT.push:WAIT[kind],[g,W,H]=fit(el("Track")),p=pushing(),a=axes(g,W,H,{x0:0,x1:long,y0:p?0:-1.2,y1:1.2,yt:p?[0,.25,.5,.75,1]:[-1,-.5,0,.5,1],yf:v=>p?percent(v):charge(-v,1),xt:[0,.25,.5,.75,1].map(v=>round(v*long)),xl:"Time, ħ/mc²"});
  if(p){g.fillStyle=css("--blband");g.fillRect(a.x(0),a.T,a.x(LONG)-a.x(0),a.bottom-a.T);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="center";g.fillText("push",a.x(LONG/2),a.bottom-6)}
  g.save();g.beginPath();g.rect(a.L,a.T,a.right-a.L,a.bottom-a.T);g.clip();const s=p?1:-1;line(g,track.map(q=>[a.x(q[0]),a.y(s*q[2])]),css(p?"--lilac":"--amber"),2.4);line(g,track.map(q=>[a.x(q[0]),a.y(s*q[1])]),css("--sea"),2.8);g.restore();
  el("TrackKey").innerHTML=p?'<span style="color:var(--sea)">charge of the whole turn</span><span style="color:var(--lilac)">wave left in the hole</span>':'<span style="color:var(--sea)">charge on the left</span><span style="color:var(--amber)">charge on the right</span>'
 }
 function movie(){lanes();filmWords();history_()}
 function play(k){lay(k);running=true;if(calm()){while(!over())go(1);running=false;movie()}else if(!playing)toggle();else movie()}

 // --- What the pushes did ---------------------------------------------------------------------------------
 function harms(){
  const [g,W,H]=fit(el("Harms")),a=axes(g,W,H,{x0:0,x1:.32,y0:.6,y1:1.04,yt:[.6,.7,.8,.9,1],yf:v=>percent(v),xt:[0,.1,.2,.3],xf:v=>num(v,1),xl:"How hard the push is, m²c³/ħ"});
  for(const [k,c] of [["hole","--lilac"],["turn","--sea"]])for(const [way,dash,size] of [["half",[],3.8],["apart",[5,4],3.8]]){const p=[[0,1],...D.pushes.filter(q=>q.kind===k&&q.way===way).map(q=>[q.push,q.left])].map(q=>[a.x(q[0]),a.y(q[1])]);line(g,p,css(c),2.4,dash);g.fillStyle=css(c);for(const [x,y] of p.slice(1)){g.beginPath();g.arc(x,y,size,0,TAU);g.fill()}}
 }
 function gaps(){
  const G=D.gaps,both=2*D.one.weighs,[g,W,H]=fit(el("Gaps")),a=axes(g,W,H,{x0:0,x1:24,y0:.6,y1:1.5,yt:[.6,.8,1,1.2,1.4],yf:v=>num(v,1),xt:[0,4,8,12,16,20,24],xl:"How far apart, ħ/mc"});line(g,[[a.L,a.y(both)],[a.right,a.y(both)]],css("--sub"),1.4,[5,4]);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="right";g.fillText("two that are far apart",a.right-4,a.y(both)-6);
  g.save();g.beginPath();g.rect(a.L,a.T,a.right-a.L,a.bottom-a.T);g.clip();line(g,G.map(q=>[a.x(q.gap),a.y(q.shared)]),css("--sea"),2,[6,5]);for(const [k,c] of [["alike","--sea"],["other","--amber"]]){const p=G.map(q=>[a.x(q.gap),a.y(q[k].weighs)]);line(g,p,css(c),2.8);g.fillStyle=css(c);for(const [x,y] of p){g.beginPath();g.arc(x,y,3,0,TAU);g.fill()}}g.restore()
 }

 // --- Full space ------------------------------------------------------------------------------------------
 const B=D.ball,SIZES=B.rows.map(q=>q.size),weight=(q,i)=>q.sea[i]+max(q.level,0),best=B.reach.map((_,i)=>B.rows.reduce((a,b)=>weight(b,i)<weight(a,i)?b:a));
 let yaw=LOOK,tilt=LEAN,look=null,swell=null;
 const size=()=>+el("Size").value,reach=()=>+el("Reach").value;
 /** What a ball is like whose size lies between two that we worked out */
 function like(R){const f=clamp((R-SIZES[0])/(SIZES[1]-SIZES[0]),0,SIZES.length-1.001),i=f|0,b=f-i,p=B.rows[i],q=B.rows[i+1],mix=(u,v)=>u*(1-b)+v*b;return {level:mix(p.level,q.level),sea:p.sea.map((v,k)=>mix(v,q.sea[k])),much:p.much.map((v,k)=>mix(v,q.much[k])),radius:mix(p.radius,q.radius)}}
 const cloud=Array.from({length:520},(_,i)=>{const h=(i*.7548776662)%1*2-1,a=(i*.5698402910)%1*TAU,r=((i+.5)/520)**(1/2.2)*3.6,q=sqrt(1-h*h);return [r*q*cos(a),r*q*sin(a),r*h,r]}),glow=document.createElement("canvas");glow.width=glow.height=64;{const g=glow.getContext("2d"),q=g.createRadialGradient(32,32,0,32,32,32);q.addColorStop(0,"rgba(90,205,255,.9)");q.addColorStop(.5,"rgba(60,160,255,.33)");q.addColorStop(1,"rgba(40,120,255,0)");g.fillStyle=q;g.fillRect(0,0,64,64)}
 /** A slice through the middle. A pair that is in step stands upright. One that is early leans away from the middle, and one that is half a turn on stands on its head. */
 function globe(g,W,H,R,{turn=yaw,lean=tilt,plain=false}={}){
  const q=g.createRadialGradient(W/2,H*.45,10,W/2,H/2,W*.7);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H);
  const far=3.7,k=min(W/2/far,H/1.5/far*1.04),a=cos(turn),b=sin(turn),c=cos(lean),d=sin(lean),at=([x,y,z])=>{const v=b*x+a*y;return [W/2+(a*x-b*y)*k,H/2+(v*d-z*c)*k,-v*c-z*d]},ball_=like(R),items=[],step=B.at[1]-B.at[0],much=r=>{const f=min(B.at.length-1.001,r/step),i=f|0;return max(0,ball_.much[i]*(1-f+i)+ball_.much[i+1]*(f-i))};
  g.globalCompositeOperation="lighter";const px=k*1.25;for(const p of cloud){const m=much(p[3]);if(m<.002)continue;const s=at(p);g.globalAlpha=clamp(.3*sqrt(m),0,.42);g.drawImage(glow,s[0]-px/2,s[1]-px/2,px,px)}g.globalAlpha=1;g.globalCompositeOperation="source-over";
  const gap=plain?.62:.46;for(let i=0;i<=round(3.5/gap);i++){const r=i*gap,m=i?round(TAU*i):1,f=2*Math.atan((R/max(r,1e-6))**2);for(let j=0;j<m;j++){const t=TAU*(j+(i%2)/2)/m,x=[r*cos(t),r*sin(t),0],v=[sin(f)*cos(t),sin(f)*sin(t),cos(f)],l=.42*gap,o=at(x);items.push([o[2],()=>{const on=clamp((1-cos(f))/2,0,1);g.fillStyle=`rgba(255,205,95,${.3*on})`;g.beginPath();g.arc(o[0],o[1],l*k*1.2,0,TAU);g.fill();const ends=[-1,1].map(s=>[s,at(x.map((u,n)=>u+s*l*v[n]))]).sort((p,q)=>q[1][2]-p[1][2]);g.lineCap="round";for(const [s,e] of ends){g.strokeStyle=s>0?"rgb(255,128,108)":"rgb(118,186,255)";g.globalAlpha=.55+.45*on;g.lineWidth=max(2,.1*gap*k*2.1);g.beginPath();g.moveTo(o[0],o[1]);g.lineTo(e[0],e[1]);g.stroke()}g.globalAlpha=1}])}}
  items.sort((p,q)=>q[0]-p[0]).forEach(i=>i[1]());
  if(plain)return;g.strokeStyle=g.fillStyle="#cfe0ea";g.lineWidth=2;g.beginPath();g.moveTo(16,20);g.lineTo(16+k,20);g.stroke();g.font="600 11px system-ui,sans-serif";g.textAlign="center";g.fillText("ħ/mc",16+k/2,36)
 }
 function sinks(){
  const [g,W,H]=fit(el("Sinks")),a=axes(g,W,H,{x0:.3,x1:3,y0:-1,y1:1.25,yt:[-1,-.5,0,.5,1],yf:v=>num(v,1),xt:[.5,1,1.5,2,2.5,3],xl:"How far out the pairs turn over, ħ/mc"}),i=reach(),R=size(),q=like(R);
  g.fillStyle=css("--blband");g.fillRect(a.L,a.y(0),a.right-a.L,a.bottom-a.y(0));g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="left";g.fillText("below zero: taken",a.L+6,a.bottom-7);line(g,[[a.L,a.y(1)],[a.right,a.y(1)]],css("--sub"),1.2,[5,4]);g.textAlign="right";g.fillText("a free wave",a.right-4,a.y(1)-6);
  g.save();g.beginPath();g.rect(a.L,a.T,a.right-a.L,a.bottom-a.T);g.clip();line(g,B.rows.map(p=>[a.x(p.size),a.y(p.level)]),css("--lilac"),2.4);line(g,B.rows.map(p=>[a.x(p.size),a.y(weight(p,i))]),css("--sea"),3);g.restore();
  for(const [v,c] of [[q.level,"--lilac"],[q.sea[i]+max(q.level,0),"--sea"]])if(v<1.25){g.fillStyle=css(c);g.beginPath();g.arc(a.x(R),a.y(v),5.5,0,TAU);g.fill()}
 }
 function ballWords(){
  const R=size(),i=reach(),q=like(R),b=best[i],w=weight(b,i),here=q.sea[i]+max(q.level,0),holds=w<.995,taken=q.level<0;
  put("SizeOut",num(R,1)+" ħ/mc");put("ReachOut",num(B.reach[i],2)+" mc²");put("BallLeft",num(q.level,2));put("BallRight",percent(here));
  put("BallSay",`${taken?"The place that belongs to the turn has sunk below zero, among those that are always taken. So the charge is there by itself, and it is exactly one.":"The place that belongs to the turn is still above zero. It has to be taken by a wave that we put there, and that makes the charge one."} ${holds?abs(R-b.size)<.051?`This is the size that it likes best. It weighs ${percent(1-w)} less than a free wave, so it holds itself.`:R<b.size?"It would weigh less if it were bigger.":"It would weigh less if it were smaller.":"If the pairs feel waves with as much energy as this, every size weighs at least as much as a free wave. Then nothing holds it."}`)
 }
 function space(){const [g,W,H]=fit(el("Ball"));globe(g,W,H,size())}
 function ballAll(){space();ballWords();sinks()}

 // --- The numbers -----------------------------------------------------------------------------------------
 function numbers(){
  const worst=(k,ways=["even","half","apart"])=>min(...D.pushes.filter(q=>q.kind===k&&ways.includes(q.way)).map(q=>q.left)),stay=D.others.filter(q=>!q.gone),sharp=D.sharp.filter(q=>abs(q[1])<.01).at(-1)[0],G=D.gaps,near=G.reduce((a,b)=>b.alike.weighs>a.alike.weighs?b:a),top=G.reduce((a,b)=>b.shared>a.shared?b:a),both=2*D.one.weighs,i=0,b=best[i],pm=S.pm*weight(b,i);
  put("Harm",`We did this with ${D.pushes.length/2} different pushes. A whole turn at rest has ${percent(D.pushes[0].rest,1)} of its charge within our reach, and after all pushes ${percent(worst("turn"),0)} or more. What seems to be missing are waves that still slosh about. The dials went round exactly once each time. If we push far harder, the row gets enough energy for many new waves and holes, and then we can’t tell which belong to the turn. The wave in a hole was down to ${percent(worst("hole"))} after the worst push.`);
  put("GapSay",`Two whole turns that are alike weigh ${num(near.alike.weighs,2)} mc² when they are ${near.gap} ħ/mc apart, and ${num(both,2)} mc² when they are far apart. So they push each other away. All of that is in the waves of the sea. Two of them belong to the turns, and near each other one gets a lower place and the other a higher one. If both could share the lower place, the two turns would draw each other in from about ${top.gap} ħ/mc (dashed line). But there is only one wave in each place, and so they push.`);
  put("Rules",`The charge is one whatever the rules are. We tried ${D.others.length} other sets of rules. In ${stay.length} of them the turn found a size of its own and weighed ${percent(min(...stay.map(q=>q.weighs)))} to ${percent(max(...stay.map(q=>q.weighs)))} of a free wave. In the other ${D.others.length-stay.length} the turn grew sharper and sharper until it slipped through between two places and was gone, charge and all. We also made the turn sharper by hand. Below a width of about ${num(sharp,1)} ħ/mc it holds no charge.`);
  const last=polariseData;
  const rows=[["How much charge it has","As much of the wave as we put in","One, or none","One, or none","Always the same"],["After an uneven push",`${percent(1-D_half(last))} of it was torn off`,"Whole","Not tried yet","Whole"],["Two that are alike","Would share one hole","They push each other away","Not tried yet. In theories like this one, some of them pull","They push each other away"],["One and its opposite","Not tried","Close by, they undo each other. From further off they swing through each other for a long time","Not tried yet","They wipe each other out"],["Below zero","It can fall in, and then doesn’t last","All taken","All taken","All taken, as Dirac says"],["Radius",`${num(last.still.pm,1)} pm`,"It is only a row",`${num(b.radius*pm,2)} pm, if it weighs as much as an electron`,"Fleming expects 1.2 to 1.6 pm. In collisions it looks like a point"],["Partner without charge","None","None","One that weighs the same","The neutrino, but that weighs next to nothing"]];
  el("Rows").innerHTML=rows.map(r=>`<tr><th>${r[0]}</th>${r.slice(1).map(c=>`<td>${c}</td>`).join("")}</tr>`).join("");
  const c=D.checks,u=c.find(q=>q.name==="usual");
  put("Fine",`We use units in which ħ, light speed and the weight m of a wave are 1, if all pairs are in step. For an electron, ħ/mc is 0.386 pm. The row has ${S.n} places, ${num(S.dx,2)} ħ/mc apart, and closes on itself. We follow each of the ${S.n/2+1} waves in its sea. Its rules are: pull ${num(S.rules.pull,0)}, firm ${num(S.rules.firm,0)} and lean ${num(S.rules.lean,1)}. One whole turn weighs ${num(u.weighs,3)} mc². With places closer together it was ${c.filter(q=>q.name.startsWith("fine")).map(q=>num(q.weighs,3)).join(" and ")}, and on a longer row ${num(c.find(q=>q.name==="wide").weighs,3)}. In full space we didn’t follow anything in time. We gave the pairs one fixed way to turn over and worked out what the whole sea weighs, by the way of Kahana and Ripka. What the electric field of the charge does to it is left out.`)
 }
 const D_half=d=>d.pushes.filter(q=>q.way==="half").reduce((a,b)=>abs(b.brings-63)<abs(a.brings-63)?b:a).count;

 // --- Hands on --------------------------------------------------------------------------------------------
 const visible=e=>{const r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.width>0};
 function setup(){
  numbers();solve();lay("half");
  for(const [k,q] of Object.entries(PICKS))el(k+"Pick").onclick=()=>{el("Far").value=q;el("Wide").value=abs(q)>1?3:2;changed()};
  let due=0;for(const k of ["Far","Wide"])el(k).oninput=()=>{cancelAnimationFrame(due);due=requestAnimationFrame(changed)};
  for(const [k,b] of Object.entries(KINDS))el(b+"Go").onclick=()=>play(k);
  el("Hard").oninput=()=>{put("HardOut",num(hard(),2))};el("Hard").onchange=()=>{if(pushing())play(kind)};
  const f=el("Film"),where=e=>{const r=f.getBoundingClientRect(),view=seen(r.width);return clamp((e.clientX-r.left-r.width/2)/(r.width/2-14)*view,-view,view)};
  // If someone asked for less motion, each step of the finger works out a stretch of time at once, and shows how it ends
  const put_=v=>{finger=v;running=true;if(calm()){go(10);running=false;movie();return}if(!playing)toggle();lanes()},lift=()=>{if(finger===null)return;finger=null;if(calm())running=false;movie()};
  f.onpointerdown=e=>{f.setPointerCapture(e.pointerId);put_(where(e))};f.onpointermove=e=>{if(finger===null)return;if(!calm())finger=where(e);else if(abs(where(e)-finger)>1)put_(where(e))};f.onpointerup=f.onpointercancel=f.onlostpointercapture=lift;
  f.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();if(e.repeat)return;if(finger===null)put_(12);else lift()}else if(e.key==="Escape")lift();else if(finger!==null&&(e.key==="ArrowLeft"||e.key==="ArrowRight")){e.preventDefault();const view=seen(f.clientWidth);put_(clamp(finger+(e.key==="ArrowLeft"?-1:1),-view,view))}};f.onblur=lift;
  for(const k of ["Size","Reach"])el(k).oninput=()=>{swell=null;ballAll()};
  el("Best").onclick=()=>{el("Size").value=best[reach()].size;swell=null;ballAll()};el("Swell").onclick=()=>{if(calm()){el("Size").value=2.4;ballAll();return}swell=0;el("Ball").scrollIntoView({block:"nearest"});if(!playing)toggle()};
  const c=el("Ball");c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);look=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};c.onpointermove=e=>{if(look?.[0]!==e.pointerId)return;yaw=look[3]-(e.clientX-look[1])*.008;tilt=clamp(look[4]+(e.clientY-look[2])*.006,0,PI/2);space()};c.onpointerup=c.onpointercancel=c.onlostpointercapture=()=>{look=null};
  c.onkeydown=e=>{const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(d){e.preventDefault();yaw-=.1*d[0];tilt=clamp(tilt+.08*d[1],0,PI/2);space()}}
 }
 function tick(dt){
  const d=clamp(dt,0,.05);clock+=d;
  if(running){go(d*15);if(over()&&finger===null)running=false;if(visible(el("Film"))||!running)movie()}
  if(swell!==null){swell+=d;const u=min(1,swell/6);el("Size").value=.3+2.1*u*u*(3-2*u);if(u>=1)swell=null;ballAll()}
  return running||swell!==null
 }
 function show(part){
  if(PICKS[part[0].toUpperCase()+part.slice(1)]!==undefined){el(part[0].toUpperCase()+part.slice(1)+"Pick").click();el("Stage").scrollIntoView({block:"nearest"});return}
  if(part==="push")part="half";if(KINDS[part]){el("Film").scrollIntoView({block:"center"});play(part);return}
  if(part==="ball"){el("Ball").scrollIntoView({block:"center"});el("Swell").click()}
 }
 /** For the front page: a row whose dials go round further and further, and the charge that gathers */
 const small=new Row({n:120,dx:.5});let shownAt=null;
 function card(g,W,H,s){const u=(s/9)%1,t=u<.45?u/.45:1,a=round(t*40)/40;if(a!==shownAt){small.twist(a,2);small.fill();shownAt=a}band(g,W,H*.02,H*.86,small,{view:W/H>1.4?14:10,most:.32,plain:true})}
 return {data:D,card,globe,best,draw(){top();words();ladder();movie();harms();gaps();ballAll()},tick,start(){if(running||swell!==null)return;if(over())lay();running=true},setup,show}
})();
