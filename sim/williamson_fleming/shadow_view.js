 // --- Could a push from all sides be gravity? Two bodies in random light, worked out here as you watch -----
 const shadeData=/*SHADE*/;
 const fatio=(()=>{
  const D=shadeData,R=D.runs,L=D.live,[LONG,WIDE]=ShadowWorld.BOX,X=ShadowWorld.ACROSS,Y=ShadowWorld.DOWN,P=ShadowWorld.POINT,SIZE=D.ours.radius,WEIGHT=150,WARM=6,TALL=.4,EDGE=1.35,DEG=Math.PI/180,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
  let world=null,owed=0,yaw=-10*DEG,pitch=52*DEG,drag=null,paint=null,rows=[],bins=[],span=5,since=0,seed=1,start=null,soft=null,wait=0;
  const does=()=>$("ShadeDo").value,from=()=>$("ShadeFrom").value,apart=()=>+$("ShadeApart").value,takes=()=>L.takes[L.takes.length-1-$("ShadeTakes").value],free=()=>$("ShadeFree").checked,through=v=>Math.exp(-4*v*SIZE);
  const NAMES={keep:"Both keep it",even:"Both give back as much",one:"The left one gives back, the right one keeps",mirror:"Mirrors"};
  const says=(kind,v,d)=>{const r=L.kinds[kind][kind==="mirror"?0:L.takes.indexOf(v)],i=clamp((d-L.apart[0])/(L.apart[1]-L.apart[0]),0,L.apart.length-1),k=Math.min(L.apart.length-2,Math.floor(i)),u=i-k;return r[k].map((a,j)=>a*(1-u)+r[k+1][j]*u)};
  function begin(){
   const k=does(),keep={takes:takes(),gives:0,stiff:0},even={...keep,gives:1},mirror={takes:0,gives:0,stiff:D.ours.stiff};
   world=new ShadowWorld({kinds:k==="mirror"?[mirror,mirror]:k==="one"?[even,keep]:k==="even"?[even,even]:[keep,keep],apart:apart(),from:from(),seed:seed++});Object.assign(world,{does:k,through:takes(),free:free()});owed=0;rows=[];bins=[];span=5;since=0;start=null;soft=null
  }
  const stale=()=>!world||world.does!==does()||world.from!==from()||world.apart!==apart()||world.free!==free()||(does()!=="mirror"&&world.through!==takes());
  function change(){
   // Light from one side can't show giving back: the bodies would be the only ones to shine
   if(from()==="left"&&(does()==="even"||does()==="one"))$("ShadeDo").value="keep";controls();if(stale())begin();if(!playing)draw();else law()}
  const met=()=>world.gap<=2*SIZE+.02,gone=()=>world.free&&(met()||world.gap>9.5||world.at.some(a=>Math.abs(a[0])>LONG/2-ShadowWorld.RIM-SIZE||Math.abs(a[1])>WIDE/2-ShadowWorld.RIM-SIZE));
  /** The push on each body along x so far, on average, and how unsure that is */
  function push(k){if(!start||world.time-start.time<1)return null;const T=world.time-start.time,mean=(world.sums[k][0]-start.sums[k][0])/T,n=bins.length;if(n<4)return [mean,NaN];const m=bins.reduce((s,b)=>s+b[k],0)/n;return [mean,Math.sqrt(bins.reduce((s,b)=>s+(b[k]-m)**2,0)/(n-1)/n)]}
  function pull(){const a=push(0),b=push(1);if(!a||!b)return null;const n=bins.length,m=bins.reduce((s,c)=>s+(c[0]-c[1])/2,0)/Math.max(1,n);return [(a[0]-b[0])/2,n<4?NaN:Math.sqrt(bins.reduce((s,c)=>s+((c[0]-c[1])/2-m)**2,0)/(n-1)/n)]}
  let last=null;
  function note(){
   const w=world;if(!start){if(w.time<WARM+LONG/2)return;start={time:w.time,sums:w.sums.map(s=>[...s]),taken:[...w.taken]};last={time:w.time,sums:start.sums};w.energy.fill(0);w.gathered=0;if(w.free)w.weight=WEIGHT;return}
   if(w.time-last.time>=span){const T=w.time-last.time;bins.push(w.sums.map((s,k)=>(s[0]-last.sums[k][0])/T));last={time:w.time,sums:w.sums.map(s=>[...s])};if(bins.length>=4000){bins=Array.from({length:2000},(_,i)=>[0,1].map(k=>(bins[2*i][k]+bins[2*i+1][k])/2));span*=2}}
   // Bodies that move leave their old shadows behind, so then we only count the light of late
   if(w.free&&w.gathered>260){for(let q=0;q<w.energy.length;q++)w.energy[q]/=2;w.gathered/=2}
   const t=w.time-start.time;if(!rows.length||t-rows.at(-1)[0]>=1){const q=w.free?[w.gap,0]:from()==="left"?null:does()==="one"?null:pull(),a=push(0),b=push(1);if(a&&b)rows.push([t,...(q??[NaN,NaN]),...a,...b]);if(rows.length>1500)rows=rows.filter((_,i)=>i%2===0)}
  }

  // --- The stage --------------------------------------------------------------------------------------
  function eye(W,H){const c=Math.cos(yaw),s=Math.sin(yaw),C=Math.cos(pitch),S=Math.sin(pitch),away=26,F=Math.min(W*1.6,H*3.9);return {c,s,C,S,far:away,F,to:(x,y,z=0)=>{const a=x*c-y*s,b=x*s+y*c,k=F/(away+b*C-z*S);return [W/2+k*a,H*.48-k*(z*C+b*S),k]}}}
  const height=new Float64Array(X*Y);
  /** How hot a body looks: it glows once it has kept a lot */
  const glow=q=>{const t=clamp(q/WEIGHT,0,1.2),c=[[52,58,72],[150,40,30],[240,110,40],[255,214,120]],u=Math.min(2.999,t/1.2*3),i=Math.floor(u);return c[i].map((v,k)=>Math.round(v+(c[i+1][k]-v)*(u-i)))};
  function arrow(g,E,x,y,dx,color){
   if(Math.abs(dx)<.3)return;const way=Math.sign(dx),a=E.to(x,y),b=E.to(x+dx,y),L=Math.hypot(b[0]-a[0],b[1]-a[1]),h=Math.min(15,L*.6),t=Math.atan2(b[1]-a[1],b[0]-a[0]);g.save();g.translate(a[0],a[1]);g.rotate(t);g.fillStyle=color;g.beginPath();g.moveTo(0,-3.5);g.lineTo(L-h,-3.5);g.lineTo(L-h,-10);g.lineTo(L,0);g.lineTo(L-h,10);g.lineTo(L-h,3.5);g.lineTo(0,3.5);g.closePath();g.fill();g.strokeStyle="rgba(5,15,26,.8)";g.lineWidth=1;g.stroke();g.restore()
  }
  function stage(){
   const [g,W,H]=fit($("ShadeStage")),E=eye(W,H),w=world,label=(text,x,y,color,side="center")=>{const p=E.to(x,y);g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(text,clamp(p[0],60,W-60),p[1])};
   for(let q=0;q<height.length;q++)height[q]=4.2*w.now[q];paint??=sheetBrush($("ShadeSea"),{X,Y,P,LONG,WIDE,EDGE,TALL})??false;
   if(paint)paint(E,W,H,height,false);else{const gap=3;for(let j=Y-22;j>21;j-=gap)for(let i=21;i<X-22;i+=gap){const [r,b,c]=signed(clamp(height[j*X+i]/1.25,-1,1)),a=E.to(i*P-LONG/2,j*P-WIDE/2),z=a[2]*P*gap;g.fillStyle=`rgb(${r},${b},${c})`;g.fillRect(a[0]-z/2,a[1]-z/2,z+1,z+1)}}
   w.at.map((a,k)=>k).sort((a,b)=>w.at[b][1]-w.at[a][1]).forEach(k=>{
    // A flat round body with a little height
    const [x,y]=w.at[k],kind=w.kinds[k],p=E.to(x,y,.28),q=E.to(x,y,-.1),r=SIZE*p[2],kept=kind.takes&&!kind.gives&&start?w.taken[k]-start.taken[k]:0,c=glow(kept),mirror=kind.stiff>0,own=kind.gives>0;
    g.fillStyle=mirror?"#7d8c9a":own?"#2b6d74":`rgb(${c.map(v=>Math.round(v*.6)).join()})`;g.beginPath();g.ellipse(q[0],q[1],r,r*E.S,0,0,Math.PI);g.lineTo(p[0]-r,p[1]);g.ellipse(p[0],p[1],r,r*E.S,0,Math.PI,0,true);g.closePath();g.fill();
    const G=g.createRadialGradient(p[0]-r*.4,p[1]-r*.4,r*.1,p[0],p[1],r*1.1);if(mirror){G.addColorStop(0,"#fff");G.addColorStop(.5,"#c5d2dd");G.addColorStop(1,"#8697a6")}else if(own){G.addColorStop(0,"#9af0e4");G.addColorStop(1,"#3a8f92")}else{G.addColorStop(0,`rgb(${c.map(v=>Math.min(255,v+45)).join()})`);G.addColorStop(1,`rgb(${c.join()})`)}
    g.fillStyle=G;g.beginPath();g.ellipse(p[0],p[1],r,r*E.S,0,0,7);g.fill();g.strokeStyle="rgba(230,242,250,.75)";g.lineWidth=1.4;g.stroke()});
   if(start)for(const k of [0,1]){const f=push(k);if(f&&!w.free)arrow(g,E,w.at[k][0],w.at[k][1],clamp(f[0]*(w.from==="left"?1.4:14),-3,3),"#ffe08a")}
   if(w.from==="left")label("light comes in here",2-LONG/2,.9-WIDE/2+EDGE,"#ffe9b0","left");
   const m=[LONG/2-EDGE-1.6,LONG/2-EDGE-.6].map(x=>E.to(x,.35-WIDE/2+EDGE));line(g,m,"#bcd1df",1.6);for(const q of m)line(g,[[q[0],q[1]-4],[q[0],q[1]+4]],"#bcd1df",1.6);label("1 λ₀",LONG/2-EDGE-1.1,.65-WIDE/2+EDGE,"#bcd1df")
  }

  // --- The light so far, seen from above -------------------------------------------------------------
  const SMALL=2,NX=X/SMALL,NY=Y/SMALL,picture=document.createElement("canvas");picture.width=NX;picture.height=NY;const dye=picture.getContext("2d"),ink=dye.createImageData(NX,NY);
  function smooth(){
   const {energy:e,gathered:n}=world;let a=new Float32Array(NX*NY),b=new Float32Array(NX*NY);for(let j=0;j<NY;j++)for(let i=0;i<NX;i++){let s=0;for(let v=0;v<SMALL;v++)for(let u=0;u<SMALL;u++)s+=e[(j*SMALL+v)*X+i*SMALL+u];a[j*NX+i]=s/SMALL/SMALL/n}
   // Three runs of a plain average, along each way in turn, are close to a soft blur
   const reach=3;for(let k=0;k<3;k++)for(const [step,line,many,lines] of [[1,NX,NX,NY],[NX,1,NY,NX]]){for(let l=0;l<lines;l++){const at=l*line;let s=0,c=0;for(let i=0;i<Math.min(reach,many);i++){s+=a[at+i*step];c++}for(let i=0;i<many;i++){if(i+reach<many){s+=a[at+(i+reach)*step];c++}if(i-reach-1>=0){s-=a[at+(i-reach-1)*step];c--}b[at+i*step]=s/c}}[a,b]=[b,a]}
   return a
  }
  function map(){
   const [g,W,H]=fit($("ShadeMap"));g.fillStyle="#0a1a29";g.beginPath();g.roundRect(0,0,W,H,8);g.fill();const w=world,x0=EDGE+.25,wide=LONG-2*x0,tall=WIDE-2*x0,k=Math.min(W/wide,(H-20)/tall),ox=(W-k*wide)/2,oy=(H-20-k*tall)/2,see=(x,y)=>[ox+k*(x+wide/2),oy+k*(tall/2-y)];
   g.fillStyle="#bcd1df";g.font="600 12px system-ui,sans-serif";g.textAlign="center";
   if(!start||w.gathered<3){g.fillText("How strong the waves are will show here",W/2,H/2);return}
   if(!soft||wait--<=0){soft=smooth();wait=12;for(let q=0;q<NX*NY;q++){const t=clamp((soft[q]-.45)/.75,0,1),c=t<.5?[14+2*t*(74-14),20+2*t*(66-20),48+2*t*(120-48)]:[74+(2*t-1)*(255-74),66+(2*t-1)*(226-66),120+(2*t-1)*(150-120)];ink.data.set([...c,255],4*((NY-1-(q/NX|0))*NX+q%NX))}dye.putImageData(ink,0,0)}
   g.save();g.beginPath();g.rect(ox,oy,k*wide,k*tall);g.clip();g.imageSmoothingEnabled=true;g.drawImage(picture,x0/P/SMALL,x0/P/SMALL,wide/P/SMALL,tall/P/SMALL,ox,oy,k*wide,k*tall);
   for(const a of w.at){const p=see(...a);g.fillStyle="#0a1a29";g.strokeStyle="#dbe9f2";g.lineWidth=1.4;g.beginPath();g.arc(p[0],p[1],SIZE*k,0,7);g.fill();g.stroke()}g.restore();g.fillStyle="#bcd1df";g.fillText(`how strong the waves in the aether were${w.free?" lately":""}: dark is weaker`,W/2,H-6)
  }

  // --- What it says ------------------------------------------------------------------------------
  const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)},signed2=v=>(v<0?"−":"")+num(Math.abs(v),2);
  function say(){
   const w=world,k=w.does;if(!w.time)return playing?"Here it comes.":"Press Play.";
   if(!start)return "The light is spreading over the sheet. We start to measure once it is everywhere.";
   if(w.from==="left")return k==="mirror"?"The first one throws light back, so it is pushed hard. The second stands behind it.":"The one on the left takes the light, and the other stands in its shadow. The light pushes the first one harder, so it would catch up with the second.";
   if(w.free){
    if(met())return k==="even"||k==="mirror"?"They have met, but only by chance. Try again, and they may drift apart.":"They have met. Look how hot they are.";
    return k==="even"?"Each is jolted about at random. Nothing brings them together, and neither heats up.":k==="mirror"?"Mirrors are jolted harder still, but nothing brings them together.":k==="one"?"The left one, which gives its light back, goes after the other. The other takes no notice of it.":"The jolts are random, but each comes a little more often from outside than from between them. As they keep light, they heat up."}
   if(k==="even")return "Each takes in light and gives back just as much. So there is no shadow, no heat, and no push that lasts. What you see is chance, and it dies away.";
   if(k==="mirror")return "Mirrors send light on without taking any in. It comes evenly from all sides again, so there is no shadow.";
   if(k==="one")return "The right one keeps light, so it has a shadow, and the left one is pushed into it. The left one fills in its own shadow, so next to nothing pushes the right one.";
   return "The light jolts them all the time, each way in turn. Over time a small push together is left, because each stands in the other’s shadow."
  }
  function readings(){
   const w=world,k=w.does,q=pull(),a=push(0),b=push(1);let head="",big="…",sum="";const sure=f=>f&&Number.isFinite(f[1])&&f[1]<.04;
   if(w.free){head="Gap between them";big=num(Math.max(0,w.gap-2*SIZE),1)+" λ₀";const got=i=>pct(Math.max(0,w.taken[i]-(start?.taken[i]??0))/WEIGHT,0);sum=k==="mirror"?"They take nothing in.":k==="even"?"On the whole they give back all they take in.":!start?"":k==="one"?`The right one has taken in ${got(1)} as much energy as it is worth itself (mc²).`:`They have taken in ${got(0)} and ${got(1)} as much energy as each is worth itself (mc²).`}
   else if(w.from==="left"){head="Push on the first and on the second";if(a&&b)big=num(a[0],1)+" and "+num(b[0],1);sum="A push of 1 is what light would do if all of it fell on a body 1 λ₀ wide and stayed there."}
   else if(k==="one"){const f=says("one",takes(),apart());head="Push on the left one, and on the right one";if(sure(a)&&sure(b))big=signed2(a[0])+" and "+signed2(-b[0]);sum=`Our sum says ${signed2(f[0])} and ${signed2(-f[1])}, towards each other. So far this is good to about ${a&&Number.isFinite(a[1])?num(Math.max(a[1],b[1]),2):"…"}.`}
   else{const f=says(k,takes(),apart());head="They are pushed together by";if(sure(q))big=signed2(q[0]);sum=`Our sum says ${Math.abs(f[0])<.0005?"0.00":signed2(f[0])}. So far this is good to about ${q&&Number.isFinite(q[1])?num(q[1],2):"…"}. Each takes in ${num(Math.max(0,f[2]),1)} of energy every T₀.`}
   $("ShadeMeterOf").textContent=head;$("ShadeMeter").textContent=big;$("ShadeSum").textContent=sum;$("ShadeClock").textContent=num(w.time,0)+" T₀";const words=say();if($("ShadeSay").textContent!==words)$("ShadeSay").textContent=words;map();
   {const [g,W,H]=fit($("ShadeLine")),t1=Math.max(40,rows.at(-1)?.[0]??0),gap=[10,20,50,100,200,500,1000,2000].find(v=>t1/v<7)??5000,xt=[];for(let t=0;t<=t1;t+=gap)xt.push(t);
    if(w.free){const most=Math.max(4,apart()*1.2),A=axes(g,W,H,{x0:0,x1:t1,y0:0,y1:most,yt:[0,2,4,6,8].filter(v=>v<=most),yf:v=>v,xt,xf:v=>num(v,0),xl:"Time · T₀"});line(g,rows.map(r=>[A.x(r[0]),A.y(clamp(r[1]-2*SIZE,0,most))]),css("--sea"),2.4);tag(g,"gap between them · λ₀",A.right-4,A.T+12,css("--sub"))}
    else{const two=k==="one"||w.from==="left",high=w.from==="left"?2.4:.32,low=w.from==="left"?0:-.12,A=axes(g,W,H,{x0:0,x1:t1,y0:low,y1:high,yt:w.from==="left"?[0,1,2]:[-.1,0,.1,.2,.3],yf:v=>num(v,1).replace("-","−"),xt,xf:v=>num(v,0),xl:"Time · T₀"}),one=(i,sign,color)=>{const z=rows.filter(r=>Number.isFinite(r[i+1]));if(z.length>1){g.fillStyle=color;g.globalAlpha=.18;g.beginPath();z.forEach((r,j)=>g[j?"lineTo":"moveTo"](A.x(r[0]),A.y(clamp(sign*r[i]+r[i+1],low,high))));z.slice().reverse().forEach(r=>g.lineTo(A.x(r[0]),A.y(clamp(sign*r[i]-r[i+1],low,high))));g.fill();g.globalAlpha=1}line(g,rows.map(r=>[A.x(r[0]),A.y(clamp(sign*r[i],low,high))]),color,2.2)};
     if(w.from!=="left"){const f=says(k,takes(),apart());for(const [v,color] of two?[[f[0],"--sea"],[-f[1],"--amber"]]:[[f[0],"--sea"]])line(g,[[A.L,A.y(v)],[A.right,A.y(v)]],css(color),1.4,[6,5])}
     if(two){one(3,1,css("--sea"));one(5,w.from==="left"?1:-1,css("--amber"));tag(g,"left one",A.right-70,A.T+12,css("--sea"));tag(g,"right one",A.right-4,A.T+12,css("--amber"))}else{one(1,1,css("--sea"));tag(g,"push so far, and our sum",A.right-4,A.T+12,css("--sea"))}}}
  }
  function law(){
   const [g,W,H]=fit($("ShadeLaw")),v=takes(),a=axes(g,W,H,{x0:1.8,x1:8.2,y0:-.02,y1:.24,yt:[0,.05,.1,.15,.2],yf:q=>num(q,2),xt:[2,3,4,5,6,7,8],xf:q=>q,xl:"How far apart their middles are · λ₀"}),q=L.apart.map((d,i)=>[d,i]),curve=(kind,color,width)=>line(g,q.map(([d])=>[a.x(d),a.y(says(kind,v,d)[0])]),css(color),width);
   const c=says("keep",v,8)[0]*8;line(g,Array.from({length:50},(_,i)=>1.9+i*.126).map(d=>[a.x(d),a.y(Math.min(.24,c/d))]),css("--sub"),1.6,[6,5]);curve("keep","--sea",2.6);curve("even","--lilac",2.4);curve("mirror","--amber",1.8);
   if(v===D.ours.takes){for(const [kind,color] of [["keep","--sea"],["even","--lilac"],["mirror","--amber"]])for(const d of [2.4,4,6]){const r=R[`${kind}/${d}`];if(!r)continue;const x=a.x(d),y=a.y(r.pull[0]);line(g,[[x,a.y(r.pull[0]-r.pull[1])],[x,a.y(r.pull[0]+r.pull[1])]],css(color),1.6);g.fillStyle=css(color);g.beginPath();g.arc(x,y,4.2,0,7);g.fill()}tag(g,"dots: careful runs",a.right-4,a.T+44,css("--sub"))}
   tag(g,"lines: our sum",a.right-4,a.T+12,css("--sub"));tag(g,"dashed: as gravity in a flat world",a.right-4,a.T+28,css("--sub"));tag(g,"they keep the light",a.x(5.1),a.y(says("keep",v,5)[0])-12,css("--sea"),"left");tag(g,"they give it back",a.right-4,a.y(0)-8,css("--lilac"));tag(g,"mirrors",a.x(2.35),a.y(.028),css("--amber"),"left")
  }
  function controls(){
   const f=num(apart(),1)+" λ₀",t=pct(through(takes()),through(takes())<.01?1:0);$("ShadeApartOut").textContent=f;$("ShadeApart").setAttribute("aria-valuetext",f);$("ShadeTakesOut").textContent=t;$("ShadeTakes").setAttribute("aria-valuetext",t);$("ShadeTakesBar").hidden=does()==="mirror";for(const o of $("ShadeDo").options)o.disabled=from()==="left"&&(o.value==="even"||o.value==="one");$("ShadeHonest").textContent=`Worked out in your browser as you watch, in a flat world. ${from()==="left"?"Light comes in at the left. A rim round the sheet, out of sight, takes in all that gets to it.":"A rim round the sheet, out of sight, takes in all the light that gets to it and gives off random light, so light comes evenly from all sides."} Its waves are about 1 λ₀ long, and each body is ${num(2*SIZE,1)} λ₀ wide. We count energy in units of the random light on one λ₀². The push on a body is what the light’s momentum loses there. The band round the push so far is one standard error. If you let the bodies move, each weighs as much as the light on ${WEIGHT} λ₀², and we don’t let it get heavier as it heats up.`
  }
  function draw(){if(!world)begin();stage();readings();law()}
  function tick(dt){
   if(stale())begin();if(gone()){since+=dt;if(since>4)begin();stage();return true}
   const pace=+$("ShadePace").value,quick=pace>100,w=world,t=performance.now();owed+=dt*pace;while(owed>=ShadowWorld.STEP){w.advance();owed-=ShadowWorld.STEP;note();if(performance.now()-t>(quick?30:14)||gone())break}owed=Math.min(owed,quick?1:.3);stage();readings();return true
  }
  function begin2(){if(!world||gone())begin()}
  function stand({what="keep",way="round",gap=4,loose=false,clear=0,pace="12"}={}){$("ShadeDo").value=what;$("ShadeFrom").value=way;$("ShadeApart").value=gap;$("ShadeTakes").value=clear;$("ShadeFree").checked=loose;$("ShadePace").value=pace;controls();begin();draw();if(!playing)toggle()}
  const looks={side:()=>stand({way:"left"}),keep:()=>stand({pace:"1000"}),go:()=>stand({loose:true}),even:()=>stand({what:"even",pace:"1000"}),one:()=>stand({what:"one",pace:"1000"})};
  function setup(){
   for(const k of ["Do","From","Apart","Takes","Free"])$("Shade"+k).onchange=change;for(const k of ["Apart","Takes"])$("Shade"+k).oninput=controls;$("ShadeAgain").onclick=()=>{begin();if(!playing)toggle();else draw()};
   const c=$("ShadeStage"),turn=()=>{if(!playing)stage()};c.onpointerdown=e=>{if(e.button)return;drag=[e.clientX,e.clientY,yaw,pitch];c.setPointerCapture(e.pointerId)};c.onpointermove=e=>{if(!drag)return;yaw=clamp(drag[2]+(e.clientX-drag[0])*.006,-1.5,1.5);pitch=clamp(drag[3]+(e.clientY-drag[1])*.006,.25,1.57);turn()};c.onpointerup=c.onpointercancel=()=>{drag=null};
   c.onkeydown=e=>{const d={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,-.1],ArrowDown:[0,.1]}[e.key];if(!d)return;e.preventDefault();yaw=clamp(yaw+d[0],-1.5,1.5);pitch=clamp(pitch+d[1],.25,1.57);turn()};
   for(const k of ["Side","Keep","Go","Even","One"])$("Shade"+k+"Show").onclick=looks[k.toLowerCase()];controls();words()
  }
  function words(){
   const e=D.earth,k=R["keep/4"],give=v=>`${signed2(v[0])} ± ${num(v[1],3)}`,big=v=>{const p=Math.floor(Math.log10(v));return `${num(v/10**p,0)} × 10${[...String(p)].map(c=>"⁰¹²³⁴⁵⁶⁷⁸⁹"[c]).join("")}`};
   $("ShadeNote").textContent="Drag, or use the arrow keys, to turn the view. A body that keeps light glows as it heats up.";
   $("ShadeLawSay").textContent=`Our careful runs and a sum over waves agree. At 4 λ₀ the push was ${num(k.pull[0],3)} ± ${num(k.pull[1],3)}, and the sum gives ${num(k.says.left,3)}. When most light gets through, the push goes by how much each body takes in, and that goes by how much matter there is in it. That is why Fatio said that matter must be nearly all holes.`;
   $("ShadeEarthSay").textContent=`Suppose the Earth gets its push by stopping light and keeping its energy. The Sun takes up only about five millionths of the sky, so of all that push at most that share can be missing. To get the Sun’s pull out of it, the Earth would have to take in ${big(e.power)} watts, or as much as ${num(e.suns/1e9,0)} thousand million Suns give off. Every ${num(e.days,0)} days it would take in as much energy as it is worth itself (mc²). And that is if the Sun let nothing through. The more it lets through, the worse it gets.`;
   $("ShadeDragSay").textContent=`Richard Feynman’s objection was another one: the Earth would run into the light ahead of it. Ordinary light would hold it back more than ${10*Math.floor(e.drag/10)} times as hard as the Sun pulls. Here Fleming has a good answer: the random light of empty space looks the same however fast you go, so there is no headwind. (Ours isn’t like that.) But it doesn’t tell us how a body could keep taking energy from it.`;
   for(const [n,label] of [["keep/4","Both keep light"],["even/4","Both give it back"],["mirror/4","Mirrors"],["one/4","One gives it back"],["one/4","… the other keeps it"]]){const q=R[n],right=label[0]==="…",f=n==="one/4"?(right?[-q.right[0],q.right[1]]:q.left):q.pull,s=right?-q.says.right:q.says.left;fill("ShadeTests",[label,give(f),num(Math.abs(s)<.0005?0:s,3).replace("-","−"),(v=>num(Math.abs(v)<.05?0:v,1).replace("-","−"))(right?q.says.took_right:q.says.took_left)])}
   const names={"keep/2.4":"They keep it, 2.4 λ₀ apart","keep/4":"They keep it, 4 λ₀ apart","keep/6":"They keep it, 6 λ₀ apart","even/2.4":"They give it back, 2.4 λ₀ apart","even/4":"They give it back, 4 λ₀ apart","mirror/4":"Mirrors, 4 λ₀ apart","one/4":"The left one gives it back, 4 λ₀ apart","thin/4":"They keep it, but half gets through, 4 λ₀ apart",seed:"They keep it, 4 λ₀ apart, other random light",wide:"The same in a bigger world",cell:"The same on a finer grid"};
   for(const [n,label] of Object.entries(names)){const q=R[n];if(q)fill("ShadeRows",[label,give(q.left),give(q.right),`${signed2(q.says.left)} and ${signed2(q.says.right)}`])}
  }
  function show(part){(looks[part]??looks.keep)()}
  return {draw,tick,start:begin2,setup,show}
 })();
