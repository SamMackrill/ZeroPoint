 // --- Do two atoms pull on each other? Many copies of the same two atoms at once, each in random light of its own, worked out here as you watch -----
 const twoData=/*TWO*/;
 const two=(()=>{
  const TAU=2*Math.PI,D=twoData,O=D.ours,Q=atomData.ours.quantum,COPIES=200,BIG=12,TURN=.16,clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),R=D.runs;
  let world=null,owed=0,path=[],sofar=[],angle=70,yaw=0,pitch=0,drag=null,box=[0,0],S=1;
  const apart=()=>+$("TwoApart").value,light=()=>$("TwoLight").value,held=()=>+$("TwoHold").value,rods=()=>$("TwoMoves").value==="rod",free=()=>rods()&&$("TwoFree").checked;
  /** Reads a curve that was worked out beforehand, between its points. All of them are nearly straight on scales that go up in tenfolds. */
  const read=(rows,x,i=1)=>{const k=clamp(rows.findIndex(q=>q[0]>=x),1,rows.length-1),[a,b]=[rows[k-1],rows[k]],u=Math.log(x/a[0])/Math.log(b[0]/a[0]),sign=Math.sign(a[i]);return sign*Math.exp((1-u)*Math.log(Math.abs(a[i]))+u*Math.log(Math.abs(b[i])))};
  const bend=(x,i)=>{const k=clamp(Math.floor(x/3),0,D.rods.length-2),u=x/3-k;return (1-u)*D.rods[k][i]+u*D.rods[k+1][i]};
  /** What the pull should be: from quantum mechanics if both have the same light, and from the sum for our jumps if not. Null where we haven’t worked it out. */
  function should(){if(light()==="none")return 0;if(rods())return light()==="same"&&held()===O.hold&&apart()===.8?bend(angle,1):null;if(light()==="same")return D.holds.find(q=>q[0]===held())&&read(D.holds.find(q=>q[0]===held())[1],apart());return held()===O.hold?read(D.own,apart()):null}
  function begin(){
   world=new TwoAtoms({echo:atomData.echo,hold:held(),width:O.width,apart:apart(),shared:light()!=="own",rod:rods()?angle:null,pairs:COPIES,step:O.wait});world.quiet=light()==="none";owed=0;path=[];sofar=[]
  }
  const stale=()=>!world||world.apart!==apart()||world.hold!==held()||world.shared!==(light()!=="own")||world.quiet!==(light()==="none")||(world.rod===null)===rods();
  function change(){controls();if(stale()){if(rods()&&world?.rod===null)angle=+$("TwoTurn").value;begin()}if(!playing)draw()}
  function note(){
   const w=world,every=gap=>Math.floor(w.time/gap+1e-6)>Math.floor((w.time-w.step)/gap+1e-6);path.push(Array.from(w.x.subarray(0,6)));if(path.length>90)path.splice(0,40);
   if(free()&&w.time>w.since){
    // The rods of all the copies point the same way, and turn together as they are twisted on average
    const t=w.twist.mean*w.count,last=w.wasTwisted??0;w.wasTwisted=t;angle=clamp(angle+(t-last)*w.step*TURN*180/Math.PI,-179,179);w.turn(angle)}
   if(every(1)&&w.count>5){const q=w.pull;sofar.push(free()?[w.time,Math.abs(angle),0]:rods()?[w.time,w.twist.mean,w.twist.error]:[w.time,q.mean,q.error]);if(sofar.length>1200)sofar=sofar.filter((_,i)=>i%2)}
  }

  // --- The stage: the line between the atoms goes across, and dragging turns the view ------------------
  const turn=()=>{const c=Math.cos(yaw),s=Math.sin(yaw),C=Math.cos(pitch),E=Math.sin(pitch);return [[c,0,s],[s*E,C,-c*E],[-s*C,E,c*C]]};      // across, up and towards you, of z, x and y
  const dot=(u,p)=>u[0]*p[0]+u[1]*p[1]+u[2]*p[2];
  function sign(g,x,y,plus,r){g.fillStyle=plus?"#d4543f":"#3d7dd8";g.beginPath();g.arc(x,y,r,0,7);g.fill();line(g,[[x-r*.45,y],[x+r*.45,y]],"#fff",2.2);if(plus)line(g,[[x,y-r*.45],[x,y+r*.45]],"#fff",2.2)}
  function glow(g,x,y,rgb,alpha){const r=S*O.width*1.7,G=g.createRadialGradient(x,y,0,x,y,r);for(let i=0;i<=8;i++)G.addColorStop(i/8,`rgba(${rgb},${alpha*Math.exp(-((i/8*2.2)**2)/2)*(1-i/8)})`);g.fillStyle=G;g.beginPath();g.arc(x,y,r,0,7);g.fill()}
  function thick(g,x0,y0,x1,y1,color){const a=Math.atan2(y1-y0,x1-x0),L=Math.hypot(x1-x0,y1-y0),h=Math.min(15,L*.6);g.save();g.translate(x0,y0);g.rotate(a);g.fillStyle=color;g.beginPath();g.moveTo(0,-4);g.lineTo(L-h,-4);g.lineTo(L-h,-11);g.lineTo(L,0);g.lineTo(L-h,11);g.lineTo(L-h,4);g.lineTo(0,4);g.fill();g.restore()}
  function stage(){
   const [g,W,H]=fit($("TwoStage")),w=world,[X,Y,Z]=turn(),far=apart();box=[W,H];const sky=g.createLinearGradient(0,0,0,H);sky.addColorStop(0,"#050f1a");sky.addColorStop(1,"#0b2033");g.fillStyle=sky;g.fillRect(0,0,W,H);
   S=W/2.75;const size=Math.sqrt(Q)*BIG,at=[-far/2,far/2].map(z=>[z,0,0]),see=p=>[W/2+S*dot(X,p),H/2-S*dot(Y,p)],spot=(a,x)=>[at[a][0]+size*x[3*a],size*x[3*a+1],size*x[3*a+2]],one=Array.from(w.x.subarray(0,6));
   if($("TwoPairs").checked){
    const gap=Math.max(24,W/30),nx=Math.ceil(W/gap/2),ny=Math.ceil(H/gap/2),e=[0,1].map(a=>spot(a,one));g.lineCap="round";g.lineWidth=2.4;
    for(let i=-nx;i<=nx;i++)for(let j=-ny;j<=ny;j++){
     // The field of both atoms here: each is a nucleus and an electron that has moved a little way from it
     const u=i*gap/S,v=j*gap/S,p=[0,1,2].map(q=>u*X[q]+v*Y[q]);let F=[0,0,0];for(const a of [0,1])for(const [c,s] of [[at[a],1],[e[a],-1]]){const d=p.map((q,k)=>q-c[k]),r=Math.hypot(...d),f=s/(r*r*r+.02);F=F.map((q,k)=>q+f*d[k])}
     const a=dot(X,F),b=dot(Y,F),m=Math.hypot(...F);if(!(m>1e-9))continue;const on=Math.min(1,(m/2.5)**.45),k=gap*.4*(.4+.6*on)/m,x=W/2+i*gap,y=H/2-j*gap;g.globalAlpha=.07+.6*on;
     for(const [s,color] of [[1,"#ff8f7d"],[-1,"#7fc4ff"]]){g.strokeStyle=color;g.beginPath();g.moveTo(x,y);g.lineTo(x+s*a*k,y-s*b*k);g.stroke()}}g.globalAlpha=1;g.lineCap="butt"}
   const mid=at.map(see);for(const a of [0,1]){glow(g,...mid[a],"255,110,85",.3);
    if(rods()){const t=a?angle*Math.PI/180:0,L=.33,d=[L*Math.cos(t),L*Math.sin(t),0],[p,q]=[1,-1].map(s=>see(at[a].map((v,k)=>v+s*d[k])));g.lineCap="round";line(g,[p,q],"#b9cfe040",13);line(g,[p,q],"#dbe9f2",1.6);g.lineCap="butt"}}
   if($("TwoAll").checked)for(let c=1;c<w.pairs;c++)for(const a of [0,1]){const p=spot(a,w.x.subarray(6*c,6*c+6)),[x,y]=see(p);g.fillStyle=`rgba(150,205,255,${clamp(.34+1.2*dot(Z,p.map((v,k)=>v-at[a][k])),.12,.7)})`;g.beginPath();g.arc(x,y,1.9,0,7);g.fill()}
   for(const a of [0,1]){sign(g,...mid[a],true,8);const p=path.slice(-60).map(q=>see(spot(a,q)));for(let k=0;k<p.length-1;k+=10)line(g,p.slice(k,k+11),`rgba(255,233,176,${.08+.8*((k+1)/p.length)**2})`,1.7);const e=see(spot(a,one));glow(g,...e,"110,175,255",.25);sign(g,...e,false,9)}
   // How hard they pull or push so far
   const q=w.pull,sure=w.count>50&&Math.abs(q.mean)>2.5*q.error;if(sure&&!rods()){const L=clamp(.24*Math.abs(q.mean)**.3,.03,.32)*S,way=q.mean>0?1:-1,color=way>0?"#7dffb0":"#ffb36f",dx=mid[1][0]-mid[0][0],dy=mid[1][1]-mid[0][1],r=Math.max(1,Math.hypot(dx,dy)),ux=dx/r,uy=dy/r,up=Math.min(H*.3,S*.36);
    for(const a of [0,1]){const s=(a?-1:1)*way,x=mid[a][0],y=mid[a][1]-up;thick(g,x-s*ux*L/2,y-s*uy*L/2,x+s*ux*L/2,y+s*uy*L/2,color)}g.fillStyle=color;g.font="600 13px system-ui,sans-serif";g.textAlign="center";g.fillText(way>0?"pull":"push",(mid[0][0]+mid[1][0])/2,(mid[0][1]+mid[1][1])/2-up+5)}
   const y=H-34;g.strokeStyle="#7f9db0";line(g,[[mid[0][0],y],[mid[1][0],y]],"#7f9db0",1.4);for(const a of [0,1])line(g,[[mid[a][0],y-5],[mid[a][0],y+5]],"#7f9db0",1.4);g.fillStyle="#bcd1df";g.font="12px system-ui,sans-serif";g.textAlign="center";g.fillText(num(far,2)+" λ₀",(mid[0][0]+mid[1][0])/2,y+17)
  }

  // --- What it says ------------------------------------------------------------------------------
  const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)};
  const dots=(g,a,rows,color)=>{g.strokeStyle=g.fillStyle=color;g.lineWidth=1.6;for(const [x,y,e] of rows){if(e){g.beginPath();g.moveTo(a.x(x),clamp(a.y(y+e),a.T,a.bottom));g.lineTo(a.x(x),clamp(a.y(Math.max(1e-30,y-e)),a.T,a.bottom));g.stroke()}g.beginPath();g.arc(a.x(x),a.y(y),4.2,0,7);g.fill()}};
  const diamond=(g,x,y)=>line(g,[[x-9,y],[x,y-9],[x+9,y],[x,y+9],[x-9,y]],css("--ink"),2.2),places=e=>e<.0005?4:e<.005?3:2;
  const show3=v=>v===0?"0":Math.abs(v)>=.1?num(v,2):String(+v.toPrecision(2)).replace("-","−");
  function say(){
   const w=world,q=w.pull,want=should(),ready=w.count>50,sure=ready&&Math.abs(q.mean)>3*q.error,share=Math.abs(q.error/(want||1));
   if(light()==="none")return "Nothing moves. Each atom has as much plus as minus, so with no random light they take no notice of each other.";
   if(!w.time)return playing?"Here they go.":"Press Play to turn the random light on.";
   if(!w.count)return "The random light has come on. We give it 40 T₀ to get the electrons swinging before we start to count.";
   if(rods()){
    if(free())return Math.abs(angle)>150||Math.abs(angle)<22?"The second rod has swung round until it points at the first atom. Nobody turned it. Random light jolts both electrons, and whenever they lean along the line together the twist turns the rod that way.":"The second rod is being twisted towards the first atom. The twist is weak, and random light jogs it to and fro as it turns.";
    return Math.abs(w.twist.mean)>3*w.twist.error?`The second rod is twisted ${w.twist.mean<0?"towards":"away from"} the line between the atoms.`:"No clear twist yet. It is greatest at 45°, and there is none along the line or straight across it."}
   if(light()==="own")return sure&&q.mean>0?"They pull, even with light of their own. When two electrons this close sway opposite ways they shed hardly any light, so that sway builds up. Across the line it pulls, and held this loosely it beats the push. Move them a little further apart and they push.":sure?"They push each other away. Each electron gives off light as it is jolted, and that light pushes on the other atom, as sunlight pushes on a sail.":"We count how hard they push, over all the copies.";
   if(sure)return `They pull on each other, though neither has any charge left over. Random light sets both electrons swaying, and each feels the other’s sway through the pairs between them.${want&&Math.abs(q.mean/want-1)<.12?" So far the pull is as hard as quantum mechanics says, to within "+pct(Math.max(.01,Math.ceil(100*Math.max(Math.abs(q.mean/want-1),q.error/want))/100),0)+".":""}`;
   if(want&&share>.5)return `The pull is lost among the jolts at this distance. To make it out would take about ${num(Math.max(100,Math.round(w.count*w.step*(3*share)**2/100)*100),0)} T₀. Bring them closer, or let time run as fast as it can.`;
   return "It takes a while for the pull to stand out from the jolts. We take the average over all the copies."
  }
  function readings(){
   const w=world,want=should(),q=rods()?w.twist:w.pull,turning=free(),push=light()==="own"&&!rods()&&!(w.count>50&&q.mean>3*q.error);
   $("TwoMeterOf").textContent=turning?"The second rod points":rods()?"Twist on the second rod":push?"How hard they push each other away":"How hard they pull on each other";
   const side=push?-1:1;$("TwoMeter").textContent=turning?num(Math.abs(angle),0)+"° off the line":w.quiet?"0":w.count>5?`${num(side*q.mean,places(q.error))} ± ${num(q.error,places(q.error))}`:"…";
   $("TwoQuantum").textContent=turning?"0° is pointing at the other atom.":rods()?(light()==="same"&&held()===O.hold&&apart()===.8?`Quantum mechanics says ${show3(bend(Math.abs(angle),2))}. Less than nothing means towards the line.`:""):want===null?"":light()==="none"?"":light()==="own"?`Our sum says ${show3(-want)}.`:`Quantum mechanics says ${show3(want)}. With our usual light, that is about 1 part in ${Math.round(+(1/(4*Math.PI*apart()**2)/want/Q).toPrecision(1)).toLocaleString("en-GB")} of the push between two bare electrons this far apart.`;
   $("TwoClock").textContent=num(w.time,0)+" T₀";const words=say();if($("TwoSay").textContent!==words)$("TwoSay").textContent=words;
   {const [g,W,H]=fit($("TwoSoFar")),t0=40,end=Math.max(t0+60,w.time),aim=turning?0:rods()?(light()==="same"&&held()===O.hold&&apart()===.8?bend(Math.abs(angle),2):null):want,rows=sofar.filter(p=>p[0]>t0+4),late=rows.slice(Math.floor(rows.length*.15)),all=[...late.flatMap(p=>[p[1]-p[2],p[1]+p[2]]),0,aim??0];let lo=turning?0:Math.min(...all),hi=turning?90:Math.max(...all);const pad=turning?0:(hi-lo||1)*.15;if(lo<0)lo-=pad;hi+=pad;
    const gap=turning?30:[1e-4,2e-4,5e-4,.001,.002,.005,.01,.02,.05,.1,.2,.5,1,2,5].find(v=>(hi-lo)/v<5.5)??10,yt=[];for(let v=Math.ceil(lo/gap)*gap;v<=hi+1e-12;v+=gap)yt.push(v);const step=[20,50,100,200,500,1000,2000,5000].find(v=>(end-t0)/v<6)??10000,xt=[];for(let t=Math.ceil(t0/step)*step;t<=end;t+=step)xt.push(t);
    const a=axes(g,W,H,{x0:t0,x1:end,y0:lo,y1:hi,yt,yf:v=>turning?num(v,0)+"°":num(v,gap<.001?4:gap<.01?3:gap<.1?2:1),xt,xf:v=>num(v,0),xl:"Time · T₀"}),inside=v=>clamp(v,lo,hi);
    if(!turning&&rows.length>1){g.fillStyle=css("--sea");g.globalAlpha=.25;g.beginPath();rows.forEach((p,i)=>g[i?"lineTo":"moveTo"](a.x(p[0]),a.y(inside(p[1]+p[2]))));for(const p of [...rows].reverse())g.lineTo(a.x(p[0]),a.y(inside(p[1]-p[2])));g.fill();g.globalAlpha=1}
    if(aim!==null)line(g,[[a.x(t0),a.y(aim)],[a.x(end),a.y(aim)]],css("--lilac"),1.8,[5,4]);if(rows.length>1)line(g,rows.map(p=>[a.x(p[0]),a.y(inside(p[1]))]),css("--sea"),2.4);tag(g,turning?"how far off the line it points":"the average so far",a.right-4,a.T+12,css("--sub"))}
   {// One electron's lean against the other's. Each dot is a copy.
    const [g,W,H]=fit($("TwoLean")),n=rods()?1:2,L=Math.min(H-34,(W-20)/n-14),[along,across]=w.together,reach=3.6;for(let k=0;k<n;k++){
     const x0=W/2+(k-(n-1)/2)*(L+26)-L/2,y0=4,c=[x0+L/2,y0+L/2],s=L/2/reach,r=k?across:along;g.strokeStyle=css("--line");g.lineWidth=1;g.strokeRect(x0,y0,L,L);line(g,[[x0,c[1]],[x0+L,c[1]]],css("--line"),1);line(g,[[c[0],y0],[c[0],y0+L]],css("--line"),1);
     g.save();g.beginPath();g.rect(x0,y0,L,L);g.clip();g.fillStyle=css("--sea");g.globalAlpha=.65;for(let p=0;p<w.pairs;p++)for(const q of k?[1,2]:[0]){const t=rods()?angle*Math.PI/180:0,b=rods()?w.x[6*p+3]*Math.cos(t)+w.x[6*p+4]*Math.sin(t):w.x[6*p+3+q];g.beginPath();g.arc(c[0]+s*w.x[6*p+q],c[1]-s*b,1.7,0,7);g.fill()}g.globalAlpha=1;
     if(w.count>50)line(g,[[c[0]-L,c[1]+L*r],[c[0]+L,c[1]-L*r]],css("--amber"),2.2);g.restore();g.fillStyle=css("--sub");g.font="11px system-ui,sans-serif";g.textAlign="center";g.fillText(rods()?"Leaning along their rods":k?"Leaning across the line":"Leaning along the line",c[0],y0+L+14);if(w.count>50){g.fillStyle=css("--amber");g.fillText(Math.abs(r)<.015?"no link":(r>0?"in step, ":"opposite ways, ")+num(Math.abs(r),2),c[0],y0+L+27)}}}
  }
  const powers=(from,to,gap=1)=>Array.from({length:Math.floor((to-from)/gap)+1},(_,i)=>10**(from+gap*i)),X=v=>Math.log10(v),ticks=[1,2,3,5,10],UP="⁰¹²³⁴⁵⁶⁷⁸⁹",ten=v=>{const p=Math.round(Math.log10(v));return p===0?"1":p===-1?"0.1":p===-2?"0.01":"10⁻"+[...String(-p)].map(c=>UP[+c]).join("")};
  /** What we have counted here so far, if it stands out from the jolts */
  const live=()=>world&&!world.quiet&&world.count>50&&held()===O.hold&&!stale()&&Math.abs(world.pull.mean)>2*world.pull.error?world.pull:null;
  function charts(){
   const gaps=D.gaps.map(v=>[v,R["gap/"+v].pull,R["gap/"+v].error]),here=live(),same=light()==="same"&&!rods();
   {const [g,W,H]=fit($("TwoFall")),a=axes(g,W,H,{x0:X(.75),x1:1,y0:1e-9,y1:3,log:true,yt:powers(-8,0,2),yf:ten,xt:ticks.map(X),xf:v=>num(10**v,0),xl:"Distance between them · λ₀"}),on=i=>D.sweep.filter(q=>q[i]<=3&&q[i]>=1e-9).map(q=>[a.x(X(q[0])),a.y(q[i])]);
    line(g,on(2),css("--amber"),1.8,[6,5]);line(g,on(3),css("--blue"),1.8,[2,4]);line(g,on(1),css("--lilac"),2.6);dots(g,{...a,x:v=>a.x(X(v))},gaps,css("--sea"));if(same&&here?.mean>0)diamond(g,a.x(X(apart())),a.y(clamp(here.mean,1e-9,3)));
    tag(g,"how hard they pull",a.right-4,a.T+12,css("--sub"));tag(g,"careful runs",a.x(X(1.25)),a.y(.25),css("--sea"),"left");tag(g,"London, close together",a.right-4,a.y(6e-4),css("--amber"));tag(g,"quantum mechanics",a.x(X(.8)),a.y(3e-7),css("--lilac"),"left");tag(g,"Casimir and Polder, far apart",a.x(X(.8)),a.y(3e-7)+17,css("--blue"),"left")}
   {const [g,W,H]=fit($("TwoShare")),a=axes(g,W,H,{x0:X(.75),x1:1,y0:0,y1:1.6,yt:[0,.5,1,1.5],yf:v=>num(v,1),xt:ticks.map(X),xf:v=>num(10**v,0),xl:"Distance between them · λ₀"}),law=v=>read(D.sweep,v,2),on=i=>D.sweep.map(q=>[q[0],q[i]/q[2]]).filter(q=>q[1]<=1.6).map(q=>[a.x(X(q[0])),a.y(q[1])]);
    line(g,[[a.x(X(.75)),a.y(1)],[a.right,a.y(1)]],css("--amber"),1.8,[6,5]);line(g,on(3),css("--blue"),1.8,[2,4]);line(g,on(1),css("--lilac"),2.6);dots(g,{...a,x:v=>a.x(X(v))},gaps.map(([v,p,e])=>[v,p/law(v),e/law(v)]),css("--sea"));if(same&&here)diamond(g,a.x(X(apart())),a.y(clamp(here.mean/law(apart()),0,1.6)));
    tag(g,"the pull, over London’s law",a.right-4,a.T+12,css("--sub"));tag(g,"London’s law",a.right-4,a.y(1)-7,css("--amber"));tag(g,"falling as 1/R",a.x(X(2.05)),a.y(1.18),css("--blue"),"left")}
   {const [g,W,H]=fit($("TwoOwnFall")),a=axes(g,W,H,{x0:X(.75),x1:X(6.5),y0:.02,y1:5,log:true,yt:[.1,1],yf:v=>num(v,v<1?1:0),xt:[1,2,3,4,6].map(X),xf:v=>num(10**v,0),xl:"Distance between them · λ₀"}),last=D.own.at(-1);
    line(g,[[a.x(X(1.4)),a.y(-last[1]*(last[0]/1.4)**2)],[a.x(X(last[0])),a.y(-last[1])]],css("--sub"),1.6,[5,4]);line(g,D.own.map(q=>[a.x(X(q[0])),a.y(-q[1])]),css("--lilac"),2.6);dots(g,{...a,x:v=>a.x(X(v))},D.apart.map(v=>[v,-R["own/"+v].pull,R["own/"+v].error]),css("--amber"));if(light()==="own"&&!rods()&&here?.mean<0)diamond(g,a.x(X(apart())),a.y(clamp(-here.mean,.02,5)));
    tag(g,"how hard they push",a.right-4,a.T+12,css("--sub"));tag(g,"careful runs",a.x(X(.8)),a.y(.75),css("--amber"),"left");tag(g,"what the sum gives",a.x(X(.8)),a.y(.75)+17,css("--lilac"),"left");tag(g,"falling with the square",a.x(X(.8)),a.y(.75)+34,css("--sub"),"left")}
   {const [g,W,H]=fit($("TwoTwist")),most=.065,a=axes(g,W,H,{x0:0,x1:90,y0:0,y1:most,yt:[0,.02,.04,.06],yf:v=>num(v,2),xt:[0,15,30,45,60,75,90],xf:v=>v+"°",xl:"Angle between the second rod and the line"});line(g,D.rods.map(q=>[a.x(q[0]),a.y(-q[2])]),css("--lilac"),2.6);dots(g,a,D.angles.map(v=>[v,Math.max(0,-R["rod/"+v].twist),R["rod/"+v].wobble]),css("--sea"));
    if(rods()&&!free()&&world?.count>50&&apart()===.8&&light()==="same"&&held()===O.hold)diamond(g,a.x(clamp(Math.abs(angle),0,90)),a.y(clamp(-world.twist.mean,0,most)));tag(g,"twist towards the line",a.right-4,a.T+12,css("--sub"));tag(g,"quantum mechanics",a.x(45),a.y(.018),css("--lilac"),"center");tag(g,"careful runs",a.x(45),a.y(.018)+17,css("--sea"),"center")}
  }
  function controls(){const s=num(apart(),2)+" λ₀";$("TwoApartOut").textContent=s;$("TwoApart").setAttribute("aria-valuetext",s);$("TwoRodBar").hidden=!rods();$("TwoTurnOut").textContent=$("TwoTurn").value+"°"}
  function draw(){if(!world)begin();stage();readings();charts()}
  function tick(dt){
   if(stale())begin();owed+=dt*+$("TwoPace").value;const start=performance.now();while(owed>0){world.advance();note();owed-=world.step;if(performance.now()-start>13)break}owed=Math.min(owed,.5);stage();readings();charts();return true
  }
  function start(){if(!world)begin()}
  const go=()=>{controls();begin();if(!playing)toggle();else draw()};
  function stand(kind,{at=.8,hold=O.hold,rod=null,turning=true,pace="10"}={}){$("TwoLight").value=kind;$("TwoApart").value=at;$("TwoHold").value=hold;$("TwoMoves").value=rod===null?"any":"rod";if(rod!==null){$("TwoTurn").value=angle=rod;$("TwoFree").checked=turning}$("TwoPace").value=pace;go()}
  function setup(){
   for(const k of ["TwoLight","TwoHold","TwoMoves"])$(k).onchange=change;$("TwoApart").oninput=()=>{controls();if(!playing){stage();readings();charts()}};$("TwoApart").onchange=change;
   $("TwoTurn").oninput=()=>{angle=+$("TwoTurn").value;controls();begin();if(!playing)draw()};$("TwoFree").onchange=()=>{$("TwoTurn").value=5*Math.round(clamp(Math.abs(angle),0,90)/5);if(!free())angle=+$("TwoTurn").value;controls();begin();if(!playing)draw()};for(const k of ["TwoPairs","TwoAll"])$(k).onchange=()=>stage();
   const c=$("TwoStage");c.onpointerdown=e=>{if(e.button)return;drag=[e.clientX,e.clientY,yaw,pitch];c.setPointerCapture(e.pointerId)};c.onpointermove=e=>{if(!drag)return;yaw=clamp(drag[2]+(e.clientX-drag[0])*.006,-1.4,1.4);pitch=clamp(drag[3]+(e.clientY-drag[1])*.006,-1.4,1.4);if(!playing)stage()};c.onpointerup=c.onpointercancel=()=>{drag=null};
   c.onkeydown=e=>{const d={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,-.1],ArrowDown:[0,.1]}[e.key];if(!d)return;e.preventDefault();yaw=clamp(yaw+d[0],-1.4,1.4);pitch=clamp(pitch+d[1],-1.4,1.4);if(!playing)stage()};
   for(const [k,f] of [["Same",()=>stand("same")],["Own",()=>stand("own")],["Rod",()=>stand("same",{rod:75,pace:"50"})],["None",()=>stand("none")]])$("Two"+k+"Show").onclick=f;controls();words()
  }
  function words(){
   const near=R["gap/0.8"],last=D.sweep.at(-1),share=v=>read(D.sweep,v,1)/read(D.sweep,v,2),row=(label,k)=>{const q=R[k],d=places(q.error);fill("TwoRows",[label,/^(own|loose)/.test(k)?"":show3(q.says),q.jumps===q.says?"":show3(q.jumps),`${num(q.pull,d)} ± ${num(q.error,d)}`+(q.twist===undefined?"":`; twist ${num(q.twist,3)} ± ${num(q.wobble,3)}, should be ${num(q.turns,3)}`)])};
   $("TwoNote").textContent=`Drag, or use the arrow keys, to turn the view. The electrons’ swings are drawn ${BIG} times too big, or you wouldn’t see them. The arrows get longer as the pull gets harder, but not in step with it.`;
   $("TwoHonest").textContent=`Worked out in your browser as you watch. There are ${COPIES} copies of the same two atoms, each in random light of its own, and the number above is the average over them all. Each atom is a nucleus held still and an electron with no mass, held to it by a spring. Both are soft blurs ${num(O.width,2)} λ₀ wide with the same amount of charge. The electrons move in jumps, one every ${O.wait} T₀, that keep the energy the same. One electron feels the other’s jumps only once the pairs between them have passed them on, and no sooner than light could. We take off what the same light does to each atom by itself. That comes to nothing on average, but it swamps the pull at first. Pulls are given in units of the quantum times light speed over λ₀².`;
   $("TwoFallSay").textContent=`The dots are careful runs with our jumping electrons, each over about two million T₀ in all or more. Up to 1.2 λ₀ they pin the pull down to within ${pct(Math.ceil(100*Math.max(...[.8,.9,1,1.2].map(v=>R["gap/"+v].error/R["gap/"+v].pull)))/100,0)}. Further out it is lost among the jolts, so there we rely on the sum that quantum mechanics gives. The two laws cross at about 2 λ₀. The diamond is the pair you’re watching.`;
   $("TwoShareSay").textContent=`At 1 λ₀ the pull is ${pct(share(1),0)} of what London’s law says. At 3 λ₀ it is ${pct(share(3),0)}, and at ${last[0]} λ₀ only ${pct(last[1]/last[2],0)}. Closer than 1 λ₀ it is harder than his law says, ${num(share(.8),1)} times at 0.8 λ₀, because then each sway makes the other bigger.`;
   $("TwoOwnSay").textContent=`Suppose instead that each atom had random light of its own, which went past nothing else. Then they push each other away, and harder than they pulled: ${num(-R["own/0.8"].pull,1)} against ${num(near.pull,1)} at 0.8 λ₀. Each electron is jolted by its own light and gives light off, and that shines on the other. Far apart the push falls nearly with the square of the distance, as the light from a lamp does. When the same light goes past both, each atom also takes light out of what goes on to the other, as much as it gives off. The two nearly cancel, and the pull is what is left. Only when they are close and held loosely do they pull even so. Light of its own for each can’t be set up with real atoms, but here we can try it.`;
   $("TwoRodSay").textContent=`The first rod points along the line. The twist on the second is greatest near 45°, and our runs agree with quantum mechanics there: ${num(-R["rod/45"].twist,3)} ± ${num(R["rod/45"].wobble,3)}, where it says ${num(-R["rod/45"].turns,3)}. When you let the second rod turn, we make it turn slowly, as if in thick syrup. How slowly is our choice.`;
   for(const v of D.gaps)row(`${v} λ₀ apart`,"gap/"+v);for(const [k,label] of [["wait/0.05","0.8 λ₀, a jump every 0.05 T₀"],["wait/0.02","0.8 λ₀, a jump every 0.02 T₀"],["hold/0.4","0.8 λ₀, held more loosely"],["hold/1","0.8 λ₀, held about twice as tightly"],["hold/nucleus","0.8 λ₀, held as tightly as its nucleus could"],["width/0.1","0.8 λ₀, blurs 0.1 λ₀ wide"],["width/0.15","1 λ₀, blurs 0.15 λ₀ wide"]])row(label,k);
   for(const v of D.apart)row(`${v} λ₀ apart, light of its own for each`,"own/"+v);row("0.8 λ₀, light of its own for each, held more loosely","loose/0.8");for(const v of D.angles)row(`Rods, the second at ${v}°, 0.8 λ₀ apart`,"rod/"+v)
  }
  function show(part){if(part==="push")stand("own");else if(part==="rods")stand("same",{rod:75,pace:"50"});else stand("same")}
  return {draw,tick,start,setup,show}
 })();
