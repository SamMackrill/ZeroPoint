// --- Could Casimir's push hold a nucleus together? Mirrors in random light ---
const casimirData=/*CASIMIR*/;
const mirrored=(()=>{
 const D=casimirData,{Plates,inside,meant,spectrum,balls,Throw,balance,STEP}=CasimirWorld,TAU=2*Math.PI,LONG=2000,MANY=64,FAST=100,NEWTON=160.218,{sin,cos,min,max,abs,sqrt,PI,floor,round,hypot,log10,log}=Math,clamp=(v,a,b)=>max(a,min(b,v));
 const SLOW=[1,3,10,20,35,50,70,100,140],FAR=20;                          // the least energy of a wave of pairs, in MeV, and the widest gap that we draw, in fm
 const two=balls(D),PASS=[0,.1,.3,.7,1.5,3,10,30,100,300,1000,3000,"real"],BLUE="#8fe0ea",GOLD="#ffc46e",HAPPY="#7fe3b0",ANGRY="#ff9d7a";
 let kind="plates",count=null,shown=null,course=[],shift=[0,0],lights={},seed=1,owed=0,flying=null,angle=0,now=0;
 const get=k=>+$("Cas"+k).value,put=(k,s)=>{if($(k).textContent!==s)$(k).textContent=s};

 // --- Two plates: what goes on ----------------------------------------------------------------------
 const films=()=>({gap:get("Gap"),hold:get("Hold"),quick:get("Quick")*TAU});
 /** The random light stays the same while you move the plates, so it is only made once */
 const lit=()=>lights[`${seed}/${get("Quick")}`]??=[];
 function begin(){const p=films();count=new Plates({...p,many:MANY,seed,lit:lit()});shown=new Plates({...p,many:1,seed,lit:lit()});shown.advance(round(60/STEP));shift=[0,0];course=[];owed=0}
 const over=()=>count.time>=LONG-1e-6;
 function go(dt){
  owed+=dt*get("Pace")/STEP;for(;owed>=1;owed--){shown.advance();shift=[shown.u[0],shown.v[0]].map((q,k)=>.985*shift[k]+STEP*q)}
  // Making the light takes a moment, so we do a few pairs at a time
  const have=count.lit.filter(Boolean).length;if(have<MANY){const t=performance.now();for(let m=0;m<MANY&&performance.now()-t<14;m++)count.light(m);return}
  if(over())return;const goal=min(LONG,count.time+dt*FAST);while(count.time<goal-1e-9){const next=min(goal,(floor(count.time/20+1e-9)+1)*20);count.advance(max(1,round((next-count.time)/STEP)));if(abs(count.time%20)<STEP/2||abs(count.time%20-20)<STEP/2){const q=count.push();if(q.sure<Infinity)course.push([count.time,q.push,q.sure])}}
 }

 // --- Two plates: the picture --------------------------------------------------------------------------
 const write=(g,s,x,y,c="#cfe0ea",side="center",size=12)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.8)";g.strokeText(s,x,y);g.fillStyle=c;g.fillText(s,x,y)};
 function arrow(g,x,y,l,color,w=4){if(abs(l)<3)return;const e=x+l,d=Math.sign(l);line(g,[[x,y],[e-3*d,y]],color,w);g.fillStyle=color;g.beginPath();g.moveTo(e+2*d,y);g.lineTo(e-8*d,y-7);g.lineTo(e-8*d,y+7);g.fill()}
 function platesStage(){
  const [g,W,H]=fit($("CasStage")),p=films(),wide=W<480?1.9:2.5,X=x=>W/2+x/wide*W/2,mid=H*.47,tall=1.25/get("Quick"),big=H*.066*tall,n=floor(2*wide/STEP),xs=Array.from({length:n+1},(_,i)=>-wide+i*STEP);
  const all=xs.map(x=>{const [r,l]=shown.at(x);return r+l}),sky=g.createLinearGradient(0,0,0,H);sky.addColorStop(0,"#071522");sky.addColorStop(1,"#0c2236");g.fillStyle=sky;g.fillRect(0,0,W,H);
  all.forEach((e,i)=>{const s=clamp(e/5*tall,-1,1);g.fillStyle=s>0?`rgba(255,186,96,${.42*s})`:`rgba(96,206,255,${-.42*s})`;g.fillRect(X(xs[i]-STEP/2),H*.1,X(STEP)-X(0)+.6,H*.74)});
  line(g,[[0,mid],[W,mid]],"rgba(207,224,234,.18)",1);
  const wave=(from,to,c)=>line(g,xs.map((x,i)=>[x,all[i]]).filter(([x])=>x>from&&x<to).map(([x,e])=>[X(x),mid-e*big]),c,2.2),h=p.gap/2;wave(-9,-h+1e-9,"#dbe9f2");wave(-h-1e-9,h+1e-9,"#fff");wave(h-1e-9,9,"#dbe9f2");
  // The films, with charges that light moves up and down
  const strong=p.hold/(p.hold+4);[-h,h].forEach((x,k)=>{
   const x0=X(x);g.fillStyle=`rgba(200,228,240,${.16+.5*strong})`;g.fillRect(x0-5,H*.1,10,H*.74);g.save();g.beginPath();g.rect(x0-9,H*.1,18,H*.74);g.clip();
   for(let j=-1;j<16;j++){const y=H*.1+(j+.5)*H*.74/14-shift[k]*H*.22;g.fillStyle="#ffaa6e";g.beginPath();g.arc(x0,y,3.6,0,TAU);g.fill()}g.restore()
  });
  const q=count.push();if(q.sure<Infinity&&q.sure<abs(q.push)){const l=clamp(q.push/.35,-1,1)*min(70,X(h)-X(0)-8);arrow(g,X(-h)+(l<0?-8:8),H*.905,l,HAPPY);arrow(g,X(h)-(l<0?-8:8),H*.905,-l,HAPPY);write(g,"push that is left over",W/2,H*.975,HAPPY,"center",W<480?11:12)}
  write(g,"random light",X(-wide)+8,H*.065,"#9db4c4","left");write(g,"between the plates",W/2,H*.065,"#fff","center",W<480?11:12);write(g,"random light",W-8,H*.065,"#9db4c4","right")
 }

 // --- Two plates: what it says -----------------------------------------------------------------------
 const tag=(g,s,x,y,color,side="right",size=12)=>{g.fillStyle=color;g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=side;g.fillText(s,x,y)};
 function platesSay(){
  const p=films(),q=count.push(),sum=meant(p),ready=q.sure<Infinity,off=2*q.sure;
  put("CasOne",ready?num(q.outside,2):"–");put("CasTwo",ready?num(q.between,2):"–");
  const found=abs(q.push)<off?`the difference is ${num(q.push,3)}, give or take ${num(off,3)}. That is still too little to tell which way it pushes`:q.push>0?`that leaves ${num(q.push,3)}, give or take ${num(off,3)}, which pushes the plates together`:`that leaves ${num(-q.push,3)}, give or take ${num(off,3)}, which pushes the plates apart. That is chance, and it should turn round`;
  put("CasLeft",ready?`${found[0].toUpperCase()+found.slice(1)}. Our sum says ${num(sum,3)}, together.`:"We let light in from both sides and wait until it has gone to and fro.");
  put("CasSay",`Some waves fit between the plates. They go to and fro there and build up, so they are stronger than outside. The others are weaker. By our sum the waves in the aether between them are all in all a little weaker than those outside. So the ones outside win. ${p.quick>9?"Shorter waves push much harder, but on both sides alike. So what is left over hardly changes.":p.gap<.8?"The closer the plates, the less fits, and the harder they are pushed.":p.gap>1.3?"Far apart, nearly all of it fits, so there is hardly a push.":p.hold<4?"These films let much of the light through, so the push is weaker.":"Very short waves go through the films and hardly matter."}`);
  put("CasTold",over()?`Done. Light pushes each plate with ${num(q.outside,2)} from outside and ${num(q.between,2)} from between, so ${found}. Our sum says ${num(sum,3)}.`:"");put("CasClock",num(count.time,0)+" T₀");courseChart(sum);pitchChart(p)
 }
 /** What is left of the push, as we count for longer */
 function courseChart(sum){
  const [g,W,H]=fit($("CasLine")),top=sum>.22?.6:sum>.06?.3:.12,low=-top/2,S=axes(g,W,H,{x0:0,x1:LONG,y0:low,y1:top,yt:[low,0,top/2,top],yf:y=>num(y,2),xt:[0,500,1000,1500,2000],xf:x=>x.toLocaleString("en-GB"),xl:"How long we have counted, T₀"}),y=v=>S.y(clamp(v,low,top)),sea=css("--sea");
  line(g,[[S.L,y(sum)],[S.right,y(sum)]],css("--sub"),1.4,[5,5]);
  if(course.length>1){g.globalAlpha=.2;g.fillStyle=sea;g.beginPath();course.forEach(([t,v,s],i)=>g[i?"lineTo":"moveTo"](S.x(t),y(v+2*s)));[...course].reverse().forEach(([t,v,s])=>g.lineTo(S.x(t),y(v-2*s)));g.closePath();g.fill();g.globalAlpha=1;line(g,course.map(([t,v])=>[S.x(t),y(v)]),sea,2.2)}
  tag(g,"push that is left over",S.right-4,S.T+12,css("--sub"));tag(g,"our sum",S.right-4,y(sum)-6,css("--sub"))
 }
 /** How hard light of each pitch pushes, from outside and from between the plates */
 function pitchChart(p){
  const [g,W,H]=fit($("CasPitch")),end=p.quick>9?4:2,n=600,f=Array.from({length:n+1},(_,i)=>end*i/n),out=f.map(x=>2*TAU*spectrum(TAU*x,p.quick)),mid=f.map((x,i)=>i?out[i]*inside(TAU*x,p):0),top=min(4,1.08*max(...mid,...out)/max(...out))*max(...out);
  const S=axes(g,W,H,{x0:0,x1:end,y0:0,y1:top,yt:[],yf:String,xt:end>2?[0,1,2,3,4]:[0,.5,1,1.5,2],xf:x=>num(x,x%1?1:0),xl:"Pitch of the light, in turns per T₀"}),y=v=>S.y(min(top,v)),sea=css("--sea"),amber=css("--amber");
  for(let i=0,k;i<n;i=k){const up=mid[i+1]>out[i+1];k=i+1;while(k<n&&mid[k+1]>out[k+1]===up)k++;g.fillStyle=up?amber:sea;g.globalAlpha=.3;g.beginPath();for(let j=i;j<=k;j++)g.lineTo(S.x(f[j]),y(out[j]));for(let j=k;j>=i;j--)g.lineTo(S.x(f[j]),y(mid[j]));g.fill()}g.globalAlpha=1;
  line(g,f.map((x,i)=>[S.x(x),y(out[i])]),css("--sub"),1.6,[5,4]);line(g,f.map((x,i)=>[S.x(x),y(mid[i])]),css("--ink"),1.8);
  tag(g,"how hard it pushes",S.right-4,S.T+12,css("--sub"));
  const peaks=f.filter((x,i)=>i>1&&i<n&&mid[i]>out[i]&&inside(TAU*x,p)>inside(TAU*f[i-1],p)&&inside(TAU*x,p)>=inside(TAU*f[i+1],p)).slice(0,3).map(x=>num(x,2));
  $("CasPitch").setAttribute("aria-label",`How hard light of each pitch pushes the plates. Between plates ${num(p.gap,2)} λ₀ apart, light builds up the most if it goes up and down ${peaks.join(", ")}… times in a T₀.`)
 }

 // --- Two balls --------------------------------------------------------------------------------------
 const pass=()=>PASS[get("Through")],size=()=>abs(get("Size")-D.protons.radius)<.005?D.protons.radius:get("Size"),slide=()=>{const g=.1*(FAR/.1)**get("Apart");return +g.toFixed(g<3?2:1)},slow=()=>SLOW[get("Slow")],pushed=()=>$("CasWhat").value==="pairs",gapNow=()=>flying?flying.gap:slide();
 const pull=(gap,through=pass(),r=size())=>through==="real"?two.real(gap,r):two.pull(gap,r,through);
 /** The pull that we look at: of light, or of waves of pairs */
 const acting=(gap,r=size())=>pushed()?two.pairs(gap,r,pass(),slow()):pull(gap,pass(),r),and=(f,r)=>gap=>{const a=f(gap),b=two.electric(gap,r);return {energy:a.energy+b.energy,pull:a.pull-b.push}};
 const net=(through,r=size())=>through===undefined?and(gap=>acting(gap,r),r):and(gap=>pull(gap,through,r),r);
 const newtons=f=>{const n=f*NEWTON;return n<.01?`${num(n/10**floor(log10(n)),1)} × 10${String(floor(log10(n))).replace("-","⁻").replace(/\d/g,d=>"⁰¹²³⁴⁵⁶⁷⁸⁹"[d])}`:n<100?num(n,n<1?2:n<10?1:0):(+n.toPrecision(3)).toLocaleString("en-GB")};
 // Fleming pictures a proton as something like a rhombic triacontahedron: 32 corners, 60 edges
 const SHELL=(()=>{const f=(1+sqrt(5))/2,a=[],b=[],s=[1,-1];for(const p of s)for(const q of s){a.push([0,p,q*f],[p,q*f,0],[q*f,0,p]);b.push([0,p*f,q/f],[p*f,q/f,0],[q/f,0,p*f]);for(const r of s)b.push([p,q,r])}const mean=1.8172;return a.flatMap(u=>b.filter(v=>hypot(...u.map((x,k)=>x-v[k]))<1.3).map(v=>[u,v].map(w=>w.map(x=>x/mean))))})();
 function ball(g,x,y,R,way){
  const t=pass(),solid=t===0,clear=t==="real"?.12:solid?1:clamp(1-.23*log10(t/.05),.2,.95);
  if(solid){const s=g.createRadialGradient(x-way*R*.3,y-R*.42,R*.05,x,y,R);s.addColorStop(0,"#fff");s.addColorStop(.25,"#b9d3df");s.addColorStop(.7,"#5f8296");s.addColorStop(1,"#20394a");g.fillStyle=s;g.beginPath();g.arc(x,y,R,0,TAU);g.fill()}
  else{
   g.fillStyle=`rgba(143,224,234,${.16*clear})`;g.beginPath();g.arc(x,y,R,0,TAU);g.fill();g.strokeStyle=`rgba(143,224,234,${.25+.3*clear})`;g.lineWidth=1;g.beginPath();g.arc(x,y,R,0,TAU);g.stroke();
   const c=cos(angle*way),s=sin(angle*way),turn=([a,b,z])=>{const u=a*c+z*s,w=z*c-a*s,v=b*.94-w*.34,d=w*.94+b*.34;return [x+u*R*(1+.12*d),y-v*R*(1+.12*d),d]};
   for(const [u,v] of SHELL){const p=turn(u),q=turn(v),d=(p[2]+q[2])/2;line(g,[p,q],`rgba(190,236,245,${clear*(.45+.5*d)})`,1+1.6*clear*(1+.5*d))}
  }
  write(g,"+",x,y+8,"#ffaa6e","center",24)
 }
 /** Pairs all round, that swing as waves go by, and hardly do where a ball holds them. This is a picture, and not worked out. */
 const WAVES=Array.from({length:7},(_,i)=>{const a=i*2.4,k=[1.1,1.7,2.3,3.1,3.8,1.4,2.8][i];return [k*cos(a),k*sin(a),k,i*1.9]});
 function swarm(g,W,H,x,y,k,r){
  const cell=W<480?21:26,l=cell*.3,free=min(1,pass()/3);g.lineCap="round";
  for(let u=cell/2;u<W;u+=cell)for(let v=cell/2;v<H-26;v+=cell){
   const X=(u-W/2)/k,Y=(v-y)/k,off=min(...x.map(q=>abs(hypot(X-(q-W/2)/k,Y)-r))),still=free+(1-free)*(1-Math.exp(-((off/.45)**2)));
   const a=PI/2+.55*still*WAVES.reduce((s,[p,q,w,f])=>s+sin(p*X+q*Y-1.3*sqrt(w)*now+f),0),dx=l*cos(a),dy=l*sin(a);line(g,[[u-dx,v-dy],[u,v]],"rgba(255,170,110,.5)",1.5);line(g,[[u,v],[u+dx,v+dy]],"rgba(170,232,255,.5)",1.5)
  }
  g.lineCap="butt"
 }
 function ballsStage(){
  const [g,W,H]=fit($("CasBalls")),r=size(),gap=gapNow(),d=2*r+gap,wide=max(5.2,2*r+d+(W<480?1:2.2)),k=min(W/wide,H*.34/r),y=H*.47,x=[W/2-d/2*k,W/2+d/2*k],a=acting(gap).pull,b=two.electric(gap,r).push,sky=g.createLinearGradient(0,0,0,H);
  sky.addColorStop(0,"#071522");sky.addColorStop(1,"#0c2236");g.fillStyle=sky;g.fillRect(0,0,W,H);if(pushed())swarm(g,W,H,x,y,k,r);x.forEach((q,i)=>ball(g,q,y,r*k,i?1:-1));
  // How long an arrow is goes with the log of the force
  const long=f=>clamp(17*log10(f*NEWTON/.1),0,W*.2),low=min(H-84,y+r*k+22),tiny=f=>long(f)<3?" (too small to draw)":"";
  x.forEach((q,i)=>{const s=i?-1:1;arrow(g,q,low,s*long(a),HAPPY,5);arrow(g,q,low+24,-s*long(b),ANGRY,5)});
  write(g,`${pushed()?"pairs push together":"light pulls"}: ${newtons(a)} N${tiny(a)}`,W/2,low+(W<480?52:50),HAPPY);write(g,`charges push: ${newtons(b)} N${tiny(b)}`,W/2,low+(W<480?70:68),ANGRY);
  const from=x[0]+r*k,to=x[1]-r*k;if(to-from>26){line(g,[[from+3,y],[to-3,y]],"rgba(255,224,138,.8)",1.4,[4,4])}write(g,`${num(gap,gap<9.95?2:1)} fm`,W/2,y-r*k-12,"#ffe08a");
  line(g,[[12,H-14],[12+k,H-14]],"#cfe0ea",2);write(g,"1 fm",12+k/2,H-20,"#cfe0ea","center",11)
 }
 const best=()=>balance(net(),FAR),said=n=>n<10?num(n,1):round(+n.toPrecision(2)).toLocaleString("en-GB"),times=n=>n<.095?pct(n,n<.0095?1:0):n<.995?pct(n,0):`${said(n)} times`;
 /** How strong the pull is next to the nuclear force, at its least and at its most between two gaps */
 const beside=(from,to,f=acting,r=size())=>{const all=Array.from({length:41},(_,i)=>from*(to/from)**(i/40)).map(g=>f(g).pull/two.nuclear(2*r+g).pull);return [min(...all),max(...all)]};
 function ballsSay(){
  const gap=gapNow(),r=size(),t=pass(),of=pushed(),a=acting(gap).pull,b=two.electric(gap,r).push,edge=best(),strong=two.nuclear(2*r+gap).pull,at=num(gap,gap<9.95?2:1),name=of?"pairs":"light";
  put("CasPull",newtons(a)+" N");put("CasPush",newtons(b)+" N");put("CasStrong",strong>0?newtons(strong)+" N":"a push");put("CasPullOf",of?"pairs push together":"light pulls together");
  put("CasNet",a>b?`At ${at} fm the pull is ${said(a/b)} times as strong as the push between their charges.`:`At ${at} fm the push between their charges is ${b/a>1e4?"over ten thousand":said(b/a)} times as strong as the pull.`);
  const wins=edge?`Closer than ${num(edge,1)} fm ${of?"the pairs win":"the light wins"}.`:`The ${name} never win${of?"":"s"} here.`;
  if(of){
   const [low,high]=beside(.5,5),e=slow();
   put("CasBallSay",`Here protons stop the pairs, and not light. ${t?`Waves of pairs shorter than ${num(t,t<2?1:0)} fm mostly go through them.`:"They hold the pairs in their skin quite still."} ${wins} From 0.5 to 5 fm the pull is ${low>.095&&high<9.95?`${num(low,1)} to ${num(high,1)} times`:`${times(low)} to ${times(high)}${high<.995?" of":""}`} the nuclear force by Reid’s fit. ${gap>6?`Out here the nuclear force is as good as gone. The pairs still take away ${times(a/b)} of the push between the charges${a/b>.02?", and that would have been noticed":""}.`:e>=50?"With so much energy in the smallest pulse, the pull fades sooner than the nuclear force does.":gap<.4?"Close up it keeps growing, and nothing stops it.":"But further out it fades too slowly. Pull them 10 fm apart to see."}`)
  }else put("CasBallSay",t==="real"?"Real protons hardly notice light. An electric field pulls the charges in them apart about five hundred times less than it would in a mirror ball. This pull is an estimate, and close up it is a rough one. But it would have to be out by more than ten thousand times for the light to win."
   :t===0?`If protons were perfect mirrors, random light would pull them together, as Fleming says. ${wins} At 1 fm it is about as strong as the nuclear force, as Roderick Reid worked it out from how protons and neutrons bounce off each other.`
   :`Fleming pictures a proton as an open shell that lets short waves through. Here waves shorter than ${num(t,t<2?1:0)} fm mostly do. ${wins} The pull is weaker at every distance, but it still grows as the balls get closer.${t>=3000?" A thin shell with the charge and the weight of a proton would be about this clear.":""}`);
  put("CasBallTold",!flying?.over?"":flying.over==="gone"?`They got to ${num(flying.nearest,2)} fm. Then their charges threw them back.`:t==="real"?"They were fast enough to touch. The light had hardly any part in it.":`${edge&&net()(edge).energy>0?`They got over the hill, and the ${name} pulled them together.`:"They touch."} We stop at ${num(flying.close,2)} fm. What would keep them apart now, our model doesn’t say.`);
  put("CasBallClock",flying?`thrown with ${num(flying.energy,2)} MeV`:"held still");forceChart(gap);hillChart(gap)
 }
 /** How hard they are pulled and pushed, at each distance */
 function forceChart(gap){
  const real=!pushed()&&pass()==="real",y0=real?1e-7:1e-3,end=log10(FAR),wide=innerWidth>520;
  const [g,W,H]=fit($("CasForce")),r=size(),S=axes(g,W,H,{log:true,x0:-1,x1:end,y0,y1:1e6,yt:real?[1e-6,1e-3,1,1e3,1e6]:[1e-3,.1,10,1e3,1e5],yf:v=>v<1e-4?"10⁻⁶":v>5e5?"10⁶":v<1?String(v):v.toLocaleString("en-GB"),xt:wide?[-1,log10(.3),0,log10(3),1,end]:[-1,0,1],xf:x=>num(10**x,10**x<.99?1:0),xl:"Gap between the balls, fm"});
  const xs=Array.from({length:81},(_,i)=>-1+i*(end+1)/80),curve=(f,c,w,d)=>line(g,xs.map(x=>[x,f(10**x)*NEWTON]).filter(([,v])=>v>y0&&v<1e6).map(([x,v])=>[S.x(x),S.y(v)]),c,w,d);
  curve(x=>max(1e-12,two.nuclear(2*r+x).pull),css("--lilac"),2,[2,4]);if(!pushed())curve(x=>two.his(x,r),css("--sub"),1.5,[6,5]);curve(x=>two.electric(x,r).push,css("--amber"),2.2);curve(x=>acting(x).pull,css("--sea"),2.6);
  const at=S.x(clamp(log10(gap),-1,end));line(g,[[at,S.T],[at,S.bottom]],css("--sub"),1,[3,3]);
  tag(g,"force, in newtons",S.right-4,S.T+12,css("--sub"));$("CasHisKey").hidden=pushed();put("CasPullKey",pushed()?"pull of the pairs":"light’s pull");
  $("CasForce").setAttribute("aria-label",`How hard two balls are pulled together by ${pushed()?"waves of pairs":"light"} and pushed apart by their charges, against the gap between them. At 1 fm the pull is ${newtons(acting(1).pull)} newtons and the push ${newtons(two.electric(1,r).push)}. The nuclear force by Reid’s fit is ${newtons(two.nuclear(2*r+1).pull)}. At 10 fm the pull is ${newtons(acting(10).pull)}, the push ${newtons(two.electric(10,r).push)} and the nuclear force ${newtons(two.nuclear(2*r+10).pull)}.${pushed()?"":` Fleming’s formula gives ${newtons(two.his(1,r))} at 1 fm.`}`)
 }
 /** The hill that they have to get over */
 function hillChart(gap){
  const [g,W,H]=fit($("CasHill")),f=net(),e=flying?flying.energy:get("Throw"),S=axes(g,W,H,{x0:0,x1:5,y0:-.5,y1:1.25,yt:[-.5,0,.5,1],yf:v=>num(v,1),xt:[0,1,2,3,4,5],xf:x=>num(x,0),xl:"Gap between the balls, fm"}),y=v=>S.y(clamp(v,-.5,1.25)),pts=Array.from({length:120},(_,i)=>.05+i*4.95/119).map(x=>[x,f(x).energy]);
  line(g,[[S.L,y(e)],[S.right,y(e)]],css("--sub"),1.3,[5,5]);line(g,pts.filter(([,v])=>v>-.5).map(([x,v])=>[S.x(x),y(v)]),css("--sea"),2.4);
  const v=f(gap).energy;if(gap<=5){g.fillStyle=css("--amber");g.beginPath();g.arc(S.x(max(gap,0)),y(v),6,0,TAU);g.fill()}tag(g,"energy they need to get there, MeV",S.right-4,S.T+12,css("--sub"));tag(g,"what the throw gives them",S.right-4,y(e)-6,css("--sub"));
  const edge=best(),top=edge?f(edge).energy:f(.05).energy;$("CasHill").setAttribute("aria-label",edge?`The energy it takes to push the balls together goes up to ${num(top,2)} MeV at a gap of ${num(edge,1)} fm, and down closer than that.`:`The energy it takes to push the balls together goes up all the way, to ${num(top,2)} MeV when they touch.`)
 }

 // --- Controls ------------------------------------------------------------------------------------
 function controls(){
  // The slider moves by itself if its end comes nearer, so set that before we read it
  $("CasThrough").max=pushed()?7:12;const out=(k,s)=>{put("Cas"+k+"Out",s);$("Cas"+k).setAttribute("aria-valuetext",s)},t=pass();
  out("Gap",num(get("Gap"),2)+" λ₀ apart");out("Hold",get("Hold")<4?"poor mirrors":get("Hold")<9?"fair mirrors":"good mirrors");out("Apart",num(slide(),slide()<3?2:1)+" fm");out("Size",num(size(),2)+" fm");out("Throw",num(get("Throw"),2)+" MeV");
  out("Slow",slow()===1?"1 MeV, as for an electron and a positron":slow()===70?"70 MeV, half a pion’s":slow()+" MeV");$("CasSlowBar").hidden=!pushed();
  out("Through",t==="real"?"real protons":t===0?pushed()?"closed to all waves":"perfect mirrors":`waves under ${t<2?num(t,1):t.toLocaleString("en-GB")} fm go through`);
  press("CasKind",b=>b.dataset.k===kind);$("CasPlatesPart").hidden=kind!=="plates";$("CasBallsPart").hidden=kind!=="balls";
  put("CasNote",`One pair of plates close up, slowed down. The white line is how strong the wave in the aether is at each place, and the dots are charges in the films that it moves up and down. Meanwhile we count how hard light pushes on ${MANY} such pairs, each in light of its own.`);
  put("CasBallNote","The arrows show how hard the balls are pulled together and pushed apart. How long they are goes with the number of noughts, or the small ones wouldn’t show."+(pushed()?" The pairs all round are only a picture, and far too big.":""));
  put("CasHonest",kind==="plates"?`Worked out in your browser as you watch. Light only goes to and fro here, so lengths are in λ₀, times in T₀ and pushes in ℏc/λ₀². We let in waves down to about ${num(1/get("Quick"),1)} λ₀, and you can go shorter.`:pushed()?"The idea and the sum are ours, and not Fleming’s. We worked it out beforehand, for one way that pairs can swing, and your browser goes between those runs.":"The pull of light on balls was worked out beforehand, with light that goes every way. Your browser goes between those sums.")
 }
 function choose(k){kind=k;controls();if(!playing)draw()}
 function restart(){controls();begin();if(!playing)draw()}
 function hold(){flying=null;controls();if(!playing)draw()}
 /** Other waves: real protons are only known for light */
 function swap(){flying=null;if(pushed()&&pass()==="real")$("CasThrough").value=PASS.indexOf(.7);controls();if(!playing)draw()}
 function throwThem(){flying=new Throw(net(),{energy:get("Throw")})}
 function draw(){if(!count)begin();if(kind==="plates"){platesStage();platesSay()}else{ballsStage();ballsSay()}}
 function tick(dt){
  dt=clamp(dt,0,.05);if(!count)begin();if(kind==="plates"){go(dt);draw();return true}
  angle+=.5*dt;now+=dt;if(flying&&!flying.over)flying.advance(45*dt);draw();return true
 }
 const run=()=>{draw();if(!playing)toggle()};
 function plates({gap=1,hold=6,quick=1.25}={}){$("CasGap").value=gap;$("CasHold").value=hold;$("CasQuick").value=quick;kind="plates";controls();begin();run()}
 function pair({through=0,gap=1,energy=0,what="light",least=1}={}){$("CasWhat").value=what;$("CasSlow").value=SLOW.indexOf(least);$("CasThrough").max=12;$("CasThrough").value=PASS.indexOf(through);$("CasApart").value=log(gap/.1)/log(FAR/.1);$("CasSize").value=D.protons.radius.toFixed(2);if(energy)$("CasThrow").value=energy;kind="balls";flying=null;controls();if(energy)throwThem();run()}
 const looks={plates:()=>plates(),close:()=>plates({gap:.5}),quick:()=>plates({quick:2.5}),balls:()=>pair(),shells:()=>pair({through:.7}),throw:()=>pair({gap:4,energy:.45}),real:()=>pair({through:"real",gap:4,energy:.45}),pairs:()=>pair({through:.7,what:"pairs"}),reach:()=>pair({through:.7,what:"pairs",gap:10})};
 function setup(){
  for(const k of ["Gap","Hold"])$("Cas"+k).oninput=restart;$("CasQuick").onchange=restart;for(const k of ["Apart","Through","Size","Slow","Throw"])$("Cas"+k).oninput=hold;$("CasWhat").onchange=swap;
  for(const b of $("CasKind").children)b.onclick=()=>choose(b.dataset.k);$("CasAgain").onclick=()=>{seed++;lights={};begin();run()};$("CasThrowNow").onclick=()=>{throwThem();run()};
  for(const k of Object.keys(looks))$("Cas"+k[0].toUpperCase()+k.slice(1)+"Show").onclick=looks[k];controls();words()
 }
 function words(){
  const R=D.protons.radius,at=g=>pull(g,0,R).pull,edge=t=>balance(net(t,R)),P=D.plates,his=balance(g=>({pull:two.his(g,R)-two.electric(g,R).push})),stretch=round(R**3/D.protons.stretch/10)*10,far=at(1)/two.real(1,R).pull;
  $("CasSumSay").textContent=`In longer runs the push that was left over was ${num(P.usual.push,3)} ± ${num(2*P.usual.sure,3)} at 1 λ₀, where a sum says ${num(P.usual.sum,3)}. At half the distance it was ${num(P["gap/0.5"].push,3)}, and at twice the distance ${num(P["gap/2"].push,3)}. When we let in waves half as long, light pushed ${num(P["quick/16"].outside/P.usual.outside,1)} times as hard from outside. But what was left over was ${num(P["quick/16"].push,3)} ± ${num(2*P["quick/16"].sure,3)}, much the same.`;
  $("CasHisSay").textContent=`He used a formula for balls that nearly touch, and by that the pull wins from ${num(his,1)} fm. (For the size that he took for a proton he got 2.7 fm.) He asked for a sum that also holds further apart. We did that sum, for two balls of ${num(R,2)} fm that are perfect mirrors. The pull wins from ${num(edge(0),1)} fm. At 1 fm it is ${newtons(at(1))} newtons against a push of ${newtons(two.electric(1,R).push)}, where his formula says ${newtons(two.his(1,R))}. So if protons were mirrors, he would be right about how strong it is.`;
  $("CasMeasuredSay").textContent=`How does that compare with the real nuclear force? Nobody can measure it straight away. Roderick Reid worked it out in 1968 from how protons and neutrons bounce off each other. By his fit, for two whose spins cancel out, it pulls with ${newtons(two.nuclear(2*R+.5).pull)} newtons at a gap of 0.5 fm, and our mirrors with ${newtons(at(.5))}. At 1 fm it is ${newtons(two.nuclear(2*R+1).pull)} and ${newtons(at(1))}, and at 2 fm ${newtons(two.nuclear(2*R+2).pull)} and ${newtons(at(2))}. So near 1 fm they are about alike. But light’s pull changes much faster with distance. It is too strong closer up and too weak further out. And very close the real force turns into a push, which light’s pull never does.`;
  $("CasShellSay").textContent=`Fleming noticed that too. He pictures a proton as an open shell, and says that waves shorter than about 0.7 fm go through it. Then the pull would stop close up, and the charges would push the protons apart again (p. 195). In our sum it doesn’t stop. With shells like that the pull wins from ${num(edge(.7),1)} fm, and at 0.3 fm it is ${pct(pull(.3,.7,R).pull/at(.3),0)} of what mirrors have. But closer up it only grows. For balls like ours it has to. Each round trip that light makes between them pulls them together, and harder the closer they are.`;
  $("CasRealSay").textContent=`This is where it goes wrong. In a mirror ball, an electric field pulls plus and minus to opposite sides. In a real proton it does so ${stretch} times less. That has been measured, by bouncing gamma rays off protons. Light’s pull needs both balls to answer, and it needs them to do it well. By our estimate, two real protons at a gap of 1 fm pull on each other with ${newtons(two.real(1,R).pull)} newtons, about ${num(far/1e6,1)} million times less than mirrors would. The push of their charges is ${newtons(two.electric(1,R).push)}. The estimate is a rough one this close, but it isn’t out by anything like that much.`;
  const shell=g=>two.pairs(g,R,.7,1),[low,high]=beside(.5,5,shell,R),more=g=>shell(g).pull/two.nuclear(2*R+g).pull,part=g=>pct(shell(g).pull/two.electric(g,R).push,0);
  $("CasPairsSay").textContent=`Then the sum comes out quite differently. We took Fleming’s own shells, which let waves shorter than 0.7 fm through, and pairs of an electron and a positron. We turned nothing to make it fit. From 0.5 to 5 fm the pull is ${num(low,1)} to ${num(high,1)} times the nuclear force by Reid’s fit. At 1 fm it is ${newtons(shell(1).pull)} newtons against ${newtons(two.nuclear(2*R+1).pull)}, and at 3 fm ${newtons(shell(3).pull)} against ${newtons(two.nuclear(2*R+3).pull)}.`;
  $("CasReachSay").textContent=`But it doesn’t fit further out, or closer in. At 10 fm the nuclear force is as good as gone, and the pairs would still take away ${part(10)} of the push between the charges, and ${part(20)} at 20 fm. When slow protons bounce off each other, people have to count changes of less than 1% in that push. They would have seen it. The pull does fade sooner if the smallest pulse of such a wave has more energy, say 70 MeV. But then it is too weak from 1 fm on. And very close, at 0.2 fm, it is ${num(more(.2),0)} times too strong and never turns into a push.`;
  $("CasFineSay").textContent=`Forces are in newtons. The sum for balls comes out as it should when they are far apart, where the pull is known, and it comes close to the pull of plates when they nearly touch. With finer sums the pull of mirrors at the smallest gap changed by less than ${pct(max(.001,abs(D.more["check/fine/0.04"][1]/D.balls.mirror[0][1]-1)*1.05),1)}. For waves of pairs that can’t get into the balls it agrees with the formula to within ${pct(max(...[[.1],[1]].map(([g])=>abs(D.more["simple/"+g][0]/(-(PI**3)/2880/g/g)-1))),0)}. In the runs with plates, steps half as long gave ${num(P.step.push,3)} ± ${num(2*P.step.sure,3)}.`;
  for(const g of [.2,.5,1,1.5,2,3,5,10])fill("CasRows",[num(g,1),newtons(at(g)),newtons(pull(g,.7,R).pull),newtons(two.pairs(g,R,.7,1).pull),newtons(two.real(g,R).pull),newtons(two.his(g,R)),newtons(two.electric(g,R).push),newtons(two.nuclear(2*R+g).pull)])
 }
 function show(part){(looks[part]??looks.plates)()}
 return {draw,tick,start(){if(!count||kind==="plates"&&over())begin();if(kind==="balls"&&flying?.over)throwThem()},setup,show,pull:g=>pull(g,0,D.protons.radius).pull*NEWTON,push:g=>two.electric(g,D.protons.radius).push*NEWTON,wins:t=>balance(net(t,D.protons.radius))}
})();
