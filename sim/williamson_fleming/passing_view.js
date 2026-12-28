 // --- Does gravity have to be faster than light? Slowness that every new pair takes over from its neighbours ---
 const passData=/*PASS*/;
 const onward=(()=>{
  const D=passData,{Well,towards,STEP}=PassingWorld,TAU=2*Math.PI,DEG=Math.PI/180,HEAVY=.27,GRID={grow:[96,80,32],move:[96,80,32],two:[80,72,26],planet:[72,72,26]},A=10,ROUND=14,GOES=.15,SPIN=TAU/16,STAR=[[255,205,110],[126,196,255]],clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),{hypot}=Math;
  let wells=[],bodies=[],back=[],rods=new Map(),time=0,owed=0,turned=0,angle=0,gone="",there=true,stopAt=null,track=[],drag=null,view=[-20*DEG,47*DEG];
  const look=()=>$("PassLook").value,wave=()=>$("PassRule").value==="wave",reach=()=>look()==="grow"&&wave()?[Infinity,20,10,5][+$("PassForget").value]:Infinity,fast=()=>+$("PassSpeed").value/100,far=()=>+$("PassFar").value,old=()=>$("PassPull").value==="old",orbit=()=>D.orbits[+$("PassOrbit").value],rush=()=>look()==="two"&&!old()?+$("PassRush").value/100:0,off=()=>wells[0]?.moved??0,pace=()=>+$("PassPace").value,round=()=>look()==="two"||look()==="planet";

  // --- What goes on ----------------------------------------------------------------------------------
  function begin(){
   const at=look(),size=GRID[at],rule=wave()||round()?"wave":"average";wells=[];bodies=[];back=[];rods=new Map();track=[];time=owed=turned=0;gone="";there=true;stopAt=null;
   if(at==="grow")wells=[new Well({size,heavy:HEAVY,rule,reach:reach(),settled:false})];
   else if(at==="move"){const v=fast();wells=[new Well({size,heavy:HEAVY,rule,reach:reach(),path:rule==="wave"?t=>[v*t,0]:()=>[0,0]})]}
   else if(at==="planet"){const heavy=GOES**2*ROUND;wells=[new Well({size,heavy})];bodies=[{at:[ROUND,0],v:[0,GOES],trail:[]}];angle=0;start()}
   else{const v=orbit(),heavy=4*A*v*v,way=(s,t)=>[rush()*t+s*A*Math.cos(v/A*t),s*A*Math.sin(v/A*t)];for(const s of [1,-1]){if(!old())wells.push(new Well({size,heavy,path:t=>way(s,t)}));bodies.push({at:way(s,0),v:[0,s*v],trail:[]})}for(let m=600;m>0;m--)back.push([1,-1].map(s=>way(s,-m*STEP)));angle=0;start()}
  }
  /** What draws each body on: the pairs where it is, with the dents of all the stars in them, its own too. Or something thrown, that left when light would have. */
  function pulls(){
   if(look()==="planet"){const p=bodies[0].at;return [old()?towards(wells[0].heavy,then(0),[0,0]):wells[0].feel(...p).pull]}
   return bodies.map((b,k)=>old()?towards(4*A*orbit()**2,b.at,then(1-k)):wells.reduce((s,w)=>{const f=w.feel(b.at[0]-w.moved,b.at[1]).pull;return [s[0]+f[0],s[1]+f[1]]},[0,0]))
  }
  /** Where a star was when the light that now gets to the other one left it. Or, for a planet, where it was itself when the light that it now gets left the star. */
  function then(k){
   const two=bodies.length>1,to=two?bodies[1-k].at:[0,0],past=ago=>{const i=Math.max(0,back.length-1-ago/STEP),m=Math.floor(i),f=i-m,a=(back[m]??bodies.map(b=>b.at))[k],b=(back[m+1]??back[m]??bodies.map(q=>q.at))[k];return [a[0]*(1-f)+b[0]*f,a[1]*(1-f)+b[1]*f]};
   if(!two)return past(hypot(...bodies[0].at));let ago=0,p=bodies[k].at;for(let n=0;n<60;n++){const r=hypot(p[0]-to[0],p[1]-to[1]);if(Math.abs(r-ago)<1e-6)break;ago=r;p=past(ago)}return p
  }
  function start(){if(look()==="planet")for(let m=200;m>=0;m--)back.push([[ROUND*Math.cos(-GOES/ROUND*m*STEP),ROUND*Math.sin(-GOES/ROUND*m*STEP)]]);else back.push(bodies.map(b=>[...b.at]));const f=pulls();bodies.forEach((b,k)=>{b.f=f[k];const r=hypot(...b.at),v=Math.sqrt(Math.max(1e-6,-(b.f[0]*b.at[0]+b.f[1]*b.at[1])));b.v=[rush()-b.at[1]/r*v,b.at[0]/r*v]});track=[[0,gap()]]}
  const gap=()=>bodies.length>1?hypot(bodies[0].at[0]-bodies[1].at[0],bodies[0].at[1]-bodies[1].at[1]):hypot(...bodies[0].at);
  function advance(){
   if(!round()){const w=wells[0],v=look()==="move"?fast():0;w.heavy=there?HEAVY:0;w.advance([w.at[0]+v*STEP,0]);w.follow();time+=STEP;return}
   if(gone)return;for(const b of bodies)for(const c of [0,1]){b.v[c]+=b.f[c]*STEP/2;b.at[c]+=b.v[c]*STEP}
   const mid=bodies.length>1?(bodies[0].at[0]+bodies[1].at[0])/2:0;if(!old())wells.forEach((w,k)=>{w.advance(bodies.length>1?[bodies[k].at[0]-w.moved,bodies[k].at[1]]:[0,0]);w.follow(mid-w.moved)});back.push(bodies.map(b=>[...b.at]));if(back.length>900)back.splice(0,300);
   pulls().forEach((f,k)=>{const b=bodies[k];b.f=f;for(const c of [0,1])b.v[c]+=f[c]*STEP/2});time+=STEP;
   const a=Math.atan2(bodies[0].at[1]-(bodies[1]?.at[1]??0),bodies[0].at[0]-(bodies[1]?.at[0]??0));let q=a-angle;q-=TAU*Math.round(q/TAU);angle=a;turned+=q/TAU;if(time%6<STEP){bodies.forEach(b=>{b.trail.push([b.at[0]-mid,b.at[1]]);if(b.trail.length>260)b.trail.shift()});track.push([turned,gap()])}
   if(Math.max(...bodies.flatMap(b=>[Math.abs(b.at[0]-mid),Math.abs(b.at[1])]))>28)gone="apart";else if(bodies.length>1&&gap()<5)gone="one"
  }
  /** Each pair that we draw turns a little less far when it is slower */
  function turn(dt){const s=wells[0]?.moved??0,[nx,ny]=GRID[look()];for(let m=Math.ceil((s-nx/2+5)/6);m*6<s+nx/2-4;m++)for(let n=Math.ceil((5-ny/2)/6);n*6<ny/2-4;n++){const k=m+","+n;rods.set(k,(rods.get(k)??0)+slow(m*6-s,n*6)*dt)}for(const k of rods.keys())if(Math.abs(+k.split(",")[0]*6-s)>nx/2+2)rods.delete(k)}
  /** How slow the pairs are at a place on the sheet */
  function slow(x,y){if(round()&&old())return 0;let s=0;for(const w of wells){const [nx,ny,nz]=w.size,a=clamp(x+nx/2-.5,0,nx-1.001),b=clamp(y+ny/2-.5,0,ny-1.001),i=Math.floor(a),j=Math.floor(b),f=a-i,g=b-j,u=w.now,q=(i*ny+j)*nz;s+=(1-f)*((1-g)*u[q]+g*u[q+nz])+f*((1-g)*u[q+ny*nz]+g*u[q+ny*nz+nz])}return s}
  /** Out to where the slowness is at least half what it will be. When the star has been taken away: how far out it is gone. */
  function news(){const w=wells[0],k=1/reach();let r=0;for(let x=3;x<=42;x+=.25){const now=slow(x,0)*x*Math.exp(x*k)/HEAVY;if(there?now>.5:now<.5)r=x;else break}return r}
  /** Where the line of the pull crosses the star's path, next to where the star is */
  function points(r=far()){const w=wells[0],f=w.feel(w.at[0],-r).pull;return f[1]>1e-9?f[0]/f[1]*r:0}

  // --- The stage --------------------------------------------------------------------------------------
  function eye(W,H){const [yaw,pitch]=view,c=Math.cos(yaw),s=Math.sin(yaw),C=Math.cos(pitch),S=Math.sin(pitch),wide=round()?76:98,scale=Math.min(W/wide,H/(round()?56:62)),away=150;return p=>{const a=p[0]*c-p[1]*s,b=p[0]*s+p[1]*c,z=b*C-p[2]*S,k=scale*away/(away+z);return [W/2+k*a,H*.45-k*(p[2]*C+b*S),k,z]}}
  const deep=u=>-9*Math.min(1,u/(.57*(round()?wells[0]?.heavy||1:HEAVY)));
  const ball=(g,x,y,r,c,alpha=1)=>{const G=g.createRadialGradient(x-r*.35,y-r*.4,r*.08,x,y,r),m=(k,w)=>`rgba(${c.map(v=>Math.round(Math.min(255,v*k+w*(255-v*k)))).join()},${alpha})`;G.addColorStop(0,m(1,.65));G.addColorStop(1,m(.55,0));g.fillStyle=G;g.beginPath();g.arc(x,y,r,0,7);g.fill()};
  function arrow(g,a,b,color){const L=hypot(b[0]-a[0],b[1]-a[1]);if(L<5)return;const t=Math.atan2(b[1]-a[1],b[0]-a[0]),h=Math.min(13,L*.6);g.save();g.translate(a[0],a[1]);g.rotate(t);g.fillStyle=color;g.strokeStyle="rgba(5,15,26,.85)";g.lineWidth=1;g.beginPath();g.moveTo(0,-2.6);g.lineTo(L-h,-2.6);g.lineTo(L-h,-7.5);g.lineTo(L,0);g.lineTo(L-h,7.5);g.lineTo(L-h,2.6);g.lineTo(0,2.6);g.closePath();g.fill();g.stroke();g.restore()}
  const write=(g,s,x,y,c="#cfe0ea",side="center")=>{g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.lineWidth=3;g.strokeStyle="rgba(5,15,26,.8)";g.strokeText(s,x,y);g.fillStyle=c;g.fillText(s,x,y)};
  function stage(){
   const [g,W,H]=fit($("PassStage")),sky=g.createLinearGradient(0,0,0,H);sky.addColorStop(0,"#050f1a");sky.addColorStop(1,"#0b2033");g.fillStyle=sky;g.fillRect(0,0,W,H);
   const see=eye(W,H),[nx,ny]=GRID[look()],X=nx/2-4,Y=ny/2-4,step=2,up=(x,y,h=0)=>see([x,y,deep(slow(x,y))+h]),shift=((wells[0]?.moved??0)+(wells[0]&&look()==="move"?0:0))%6;
   // The sheet: how slow the pairs are. Lower is slower.
   const cols=Math.round(2*X/step),rows=Math.round(2*Y/step),net=[];for(let i=0;i<=cols;i++){net.push([]);for(let j=0;j<=rows;j++){const x=i*step-X,y=j*step-Y,u=slow(x,y);net[i].push([...see([x,y,deep(u)]),u])}}
   const quads=[];for(let i=0;i<cols;i++)for(let j=0;j<rows;j++)quads.push([net[i][j][3]+net[i+1][j+1][3],i,j]);quads.sort((a,b)=>b[0]-a[0]);const top=.57*(round()?wells[0]?.heavy||1:HEAVY);
   for(const [,i,j] of quads){const a=net[i][j],b=net[i+1][j],c=net[i+1][j+1],d=net[i][j+1],u=(a[4]+b[4]+c[4]+d[4])/4/top,t=Math.sqrt(clamp(u,0,1)),tilt=clamp((a[4]-c[4]+b[4]-d[4])/top*3,-.35,.35);g.fillStyle=`rgb(${Math.round((18+150*t)*(1+tilt))},${Math.round((44+70*t)*(1+tilt))},${Math.round((66+150*t)*(1+tilt))})`;g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.lineTo(c[0],c[1]);g.lineTo(d[0],d[1]);g.closePath();g.fill();g.strokeStyle=g.fillStyle;g.lineWidth=.7;g.stroke()}
   // Pairs, each turning at its own pace
   const s=wells[0]?.moved??0;g.lineCap="round";for(const [k,lag] of rods){const [m,n]=k.split(",").map(Number),x=m*6-s,y=n*6;if(Math.abs(x)>X||Math.abs(y)>Y)continue;const f=SPIN*(time-lag),dx=1.7*Math.cos(f),dy=1.7*Math.sin(f),h=deep(slow(x,y))+.5,a=see([x-dx,y-dy,h]),b=see([x,y,h]),c=see([x+dx,y+dy,h]);line(g,[[a[0],a[1]],[b[0],b[1]]],"rgba(255,170,110,.85)",2);line(g,[[b[0],b[1]],[c[0],c[1]]],"rgba(150,225,255,.85)",2)}g.lineCap="butt";
   if(!round()){
    const w=wells[0],x=w.at[0];
    if(look()==="move"){
     const r=far(),p=[x,-r],to=points(),was=w.was(x,-r)[0],a=up(...p,1.2),end=up(x+to,0,1.4),q=up(was,0,1.4);
     g.globalAlpha=.55;line(g,Array.from({length:21},(_,i)=>up((i/10-1)*X,0,.3).slice(0,2)),"#8fb3c4",1,[3,5]);g.globalAlpha=1;
     if(Math.abs(was-x)>.8){g.strokeStyle="#ffcd6e";g.lineWidth=1.5;g.setLineDash([4,4]);g.beginPath();g.arc(q[0],q[1],2.1*q[2],0,7);g.stroke();g.setLineDash([]);write(g,"it was here",q[0],q[1]-2.1*q[2]-8,"#ffcd6e")}
     if(there){const m=up(x,0,1.4);ball(g,m[0],m[1],2.1*m[2],STAR[0])}
     line(g,Array.from({length:25},(_,i)=>{const k=i/24;return up(x+to*k,-r*(1-k),1.3).slice(0,2)}),"#ffe08a",1.6,[7,5]);g.strokeStyle="#ffe08a";g.lineWidth=2.4;for(const k of [-1,1]){g.beginPath();g.moveTo(end[0]-6,end[1]-6*k);g.lineTo(end[0]+6,end[1]+6*k);g.stroke()}
     ball(g,a[0],a[1],1.1*a[2],[150,190,170]);const f=.32;arrow(g,a.slice(0,2),up(x+to*f,-r*(1-f),1.3).slice(0,2),"#ffe08a")
    }else{
     const m=up(0,0,1.4),ago=time-(stopAt??0),r=wave()&&reach()===Infinity&&ago<44?ago:0;if(r){const ring=[];for(let i=0;i<=72;i++){const q=[r*Math.cos(i*5*DEG),r*Math.sin(i*5*DEG)];if(Math.abs(q[0])<X&&Math.abs(q[1])<Y)ring.push(up(...q,.4).slice(0,2));else if(ring.length>1)line(g,ring.splice(0),"rgba(255,255,255,.6)",1.4,[5,5]);else ring.length=0}if(ring.length>1)line(g,ring,"rgba(255,255,255,.6)",1.4,[5,5])}
     if(there)ball(g,m[0],m[1],2.1*m[2],STAR[0]);else{g.strokeStyle="#ffcd6e";g.lineWidth=1.5;g.setLineDash([4,4]);g.beginPath();g.arc(m[0],m[1],2.1*m[2],0,7);g.stroke();g.setLineDash([])}
    }
   }else{
    const two=bodies.length>1,here=b=>[b.at[0]-off(),b.at[1]],mid=two?(here(bodies[0])[0]+here(bodies[1])[0])/2:0;bodies.forEach((b,k)=>{const t=[...b.trail.map(p=>[p[0]+mid,p[1]]),here(b)].filter(p=>Math.abs(p[0])<X&&Math.abs(p[1])<Y);g.globalAlpha=.8;line(g,t.map(p=>up(...p,.3).slice(0,2)),two?["#ffcd6e","#7ec4ff"][k]:"#a8e6c4",1.6);g.globalAlpha=1});
    if(!two){const m=up(0,0,1.4);ball(g,m[0],m[1],2.1*m[2],STAR[0])}
    if(old()&&!gone)bodies.forEach((b,k)=>{const c=then(two?1-k:0),q=up(...c,1.4),color=two?["#7ec4ff","#ffcd6e"][k]:"#a8e6c4";g.strokeStyle=color;g.lineWidth=1.5;g.setLineDash([4,4]);g.beginPath();g.arc(q[0],q[1],(two?2.1:1.2)*q[2],0,7);g.stroke();g.setLineDash([]);if(!two)write(g,"A",q[0],q[1]-2*q[2],color)});
    bodies.map((b,k)=>[up(...here(b),1.4),b,k]).sort((a,b)=>b[0][3]-a[0][3]).forEach(([q,b,k])=>{const [x,y]=here(b);if(Math.abs(x)>X+2||Math.abs(y)>Y+2)return;const f=hypot(...b.f)||1,to=see([x+b.f[0]/f*7,y+b.f[1]/f*7,deep(slow(x,y))+1.4]);ball(g,q[0],q[1],(two?2.1:1.2)*q[2],two?STAR[k]:[150,220,180]);if(!gone)arrow(g,q.slice(0,2),to.slice(0,2),"#ffe08a");if(!two&&old())write(g,"B",q[0],q[1]-2*q[2],"#a8e6c4")})
   }
   write(g,round()&&old()?"no slow pairs here: each pull is thrown across":"lower: slower pairs",W/2,H-12)
  }

  // --- What it says ------------------------------------------------------------------------------
  const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)},put=(k,s)=>{if($(k).textContent!==s)$(k).textContent=s};
  function readings(){
   const at=look();
   if(at==="grow"){
    const r=news(),v=wave();put("PassMeterOf",there?"The news of the star has got":"The news that it is gone has got");put("PassMeter",r>41.5?"to the edge":num(r,0)+" light-seconds out");
    put("PassSum",v?reach()===Infinity?"Light would have gone "+num(time-(stopAt??0),0)+" light-seconds.":`These pairs forget, so the slowness fades out. About ${reach()} light-seconds away, it is a third of what it would be.`:`In ${num(time-(stopAt??0),0)} seconds. Light would be ${num(time-(stopAt??0),0)} light-seconds out.`);
    put("PassSay",v?there?reach()<Infinity?"Each new pair forgets a little of the slowness that it takes over. So the dent fades out faster than 1/distance, and well beyond its reach there is hardly any pull. Fleming thinks that gravity’s reach is about 10²⁰ metres.":"Each new pair goes on changing as the one before it did, and is drawn to the average of its neighbours. That is enough. The news goes out at light speed, and leaves behind a dent that goes down as 1/distance. So the pull goes down as 1/distance², like gravity.":"The star is gone, but the pairs further out don’t know it yet. A planet out there would still go round where the star was.":"If each new pair is just the average of its neighbours, the news spreads like ink in water. To get twice as far, it takes four times as long.")
   }else if(at==="move"){
    const w=wells[0],x=points(),r=far(),was=w.was(w.at[0],-r)[0]-w.at[0],v=fast(),side=n=>n<0?"behind":"ahead of";put("PassMeterOf","The pull on the planet points");put("PassMeter",Math.abs(x)<.35?"at the star":`${num(Math.abs(x),1)} ${side(x*(v<0?-1:1))} it`);
    put("PassSum",Math.abs(was)<.05?"The star has been here for as long as it takes light to get to the planet.":`When light that is now at the planet set out, the star was ${num(Math.abs(was),1)} light-seconds ${was*(v||1)<0||!v?"further back":"ahead"}.`);
    const settled=Math.abs(x)<.35;put("PassSay",!wave()?"The dent trails behind like smoke, because the news creeps. This is how it would be if each pair only took the average.":settled?Math.abs(v)<.005?"The star stays put, and the pull points at it.":"The dent goes along with the star. Each pair carries on with the change it took over, so far away too the dent is where the star is now, not where it was.":Math.abs(v)<.005?"The star has stopped, but the planet can’t know yet. It is still drawn to where the star would be now.":"The star’s speed has changed. The news of that is still on its way, so the pull points to where the star would be if it hadn’t.")
   }else{
    const two=at==="two",t=num(Math.abs(turned),1);put("PassMeterOf",two?"The two stars are":"The planet is");put("PassMeter",num(gap(),1)+(two?" apart":" from the star"));put("PassSum",gone==="apart"?`${two?"They have flown apart":"It has flown off"}, after ${t} turns.`:gone==="one"?`They have run into each other, after ${t} turns.`:`After ${t} turns. ${two?"They began with":"It began with"} ${num(track[0]?.[1]??gap(),0)} light-seconds. ${two?"They go":"It goes"} at ${pct(hypot(bodies[0].v[0]-rush(),bodies[0].v[1]),0)} of light speed${rush()?", and both rush along at "+pct(rush(),0):""}.`);
    put("PassSay",old()?two?"This is Eddington’s picture, and Fleming takes it to be so. Each star is drawn to where the other was. That pulls them on along their way, so they speed up and fly apart.":"This is Fleming’s figure 19-1. The planet is at B, but it gets the pull that it would have had at A. That pulls it on along its way, so it speeds up and flies off.":two?"Each star is drawn to where the pairs around it are slower, and nothing else. No one tells it where the other star is. They keep going round, and come a little nearer with every turn, because they send out waves in the pairs."+(rush()?" It makes no odds that both rush along: their dents go with them.":""):"The star stays put, so its dent is already there wherever the planet comes. The planet doesn’t have to wait for news.")
   }
   put("PassClock",num(time,0)+" s");$("PassStop").textContent=at==="grow"?there?"Take the star away":"Put it back":"Stop it dead";chart()
  }
  function chart(){
   const [g,W,H]=fit($("PassLine")),at=look();
   if(at==="grow"){
    const S=axes(g,W,H,{x0:Math.log(2.9),x1:Math.log(43),y0:.01,y1:.5,log:true,yt:[.01,.03,.1,.3],yf:v=>num(v,2),xt:[3,5,10,20,40].map(Math.log),xf:v=>num(Math.exp(v),0),xl:"Light-seconds from the star"}),X=r=>S.x(Math.log(r)),rs=Array.from({length:80},(_,i)=>3*Math.exp(i/79*Math.log(14))),seen=rs.map(r=>[r,slow(r,0)/HEAVY]).filter(p=>p[1]>.0101&&p[1]<.5);
    line(g,rs.map(r=>[X(r),S.y(clamp(1/r,.01,.5))]),css("--sub"),1.6,[6,5]);tag(g,"1/distance",X(8),S.y(1/8)-10,css("--sub"),"left");let part=[];for(const p of [...seen,null]){if(p&&(!part.length||rs.indexOf(p[0])-rs.indexOf(part.at(-1)[0])===1))part.push(p);else{if(part.length>1)line(g,part.map(q=>[X(q[0]),S.y(q[1])]),css("--sea"),2.6);part=p?[p]:[]}}tag(g,"how slow the pairs are",S.L+8,S.bottom-10,css("--sea"),"left")
   }else if(at==="move"){
    const v=fast(),w=wells[0],rs=Array.from({length:27},(_,i)=>7+i),was=rs.map(r=>w.was(w.at[0],-r)[0]-w.at[0]),pulled=rs.map(r=>points(r)),most=Math.max(...[...was,...pulled].map(Math.abs)),big=Math.abs(v)*34<=4&&most<=4?4:Math.min(40,Math.ceil(Math.max(Math.abs(v)*34,most)/5)*5),S=axes(g,W,H,{x0:6,x1:34,y0:-big,y1:big,yt:[-big,0,big],yf:n=>num(n,0),xt:[10,20,30],xf:n=>num(n,0),xl:"Light-seconds from the star to the planet"}),Y=n=>S.y(clamp(n,-big,big));
    line(g,rs.map((r,i)=>[S.x(r),Y(was[i])]),css("--amber"),1.8,[6,5]);line(g,rs.map((r,i)=>[S.x(r),Y(pulled[i])]),css("--sea"),2.6);tag(g,"where it was",S.right-4,Y(w.was(w.at[0],-31)[0]-w.at[0])+(v<0?-10:16),css("--amber"));tag(g,"where the pull points",S.L+8,Y(points(8))-10,css("--sea"),"left");g.fillStyle=css("--sea");g.beginPath();g.arc(S.x(far()),Y(points()),4.6,0,7);g.fill()
   }else{
    const two=at==="two",S=axes(g,W,H,{x0:0,x1:10,y0:0,y1:40,yt:[0,10,20,30,40],yf:n=>num(n,0),xt:[0,2,4,6,8,10],xf:n=>num(n,0),xl:"Turns"}),P=a=>a.map(p=>[S.x(p[0]),S.y(p[1])]),cut=(...a)=>{g.save();g.beginPath();g.rect(S.L,S.T,S.right-S.L,S.bottom-S.T);g.clip();line(g,...a);g.restore()};
    if(two){const n="/"+orbit();cut(P(D.runs["circle"+n]),css("--sub"),1.6,[6,5]);cut(P(D.runs["old"+n]),css("--amber"),1.6,[6,5]);tag(g,"drawn to where it was",S.x(.8),S.y(36),css("--amber"),"left");tag(g,"handed on from pair to pair",S.right-4,S.y(D.runs["circle"+n].at(-1)[1])-10,css("--sub"))}
    cut(P(track.map(p=>[Math.abs(p[0]),p[1]])),css("--sea"),2.6);tag(g,two?"how far apart they are":"how far the planet is from the star",S.L+8,S.bottom-10,css("--sea"),"left")
   }
  }
  function law(){
   const [g,W,H]=fit($("PassLaw")),rows=D.runs.stopped,S=axes(g,W,H,{x0:0,x1:50,y0:-1,y1:12,yt:[0,3,6,9,12],yf:n=>num(n,0),xt:[0,10,20,30,40,50],xf:n=>num(n,0),xl:"Seconds since the star stopped"}),paint=["--sea","--lilac","--amber"];line(g,[[S.x(0),S.y(0)],[S.x(40),S.y(12)]],css("--sub"),1.4,[6,5]);tag(g,"if it hadn’t stopped",S.x(29),S.y(10.6),css("--sub"));D.sides.forEach((r,k)=>{line(g,rows.filter(p=>p[0]<=50).map(p=>[S.x(p[0]),S.y(p[k+1])]),css(paint[k]),2.4);tag(g,r+" away",S.x(r+4),S.y(.33*r*.5),css(paint[k]),"left")})
  }

  // --- Controls ------------------------------------------------------------------------------------
  function controls(){
   const at=look(),r=round();for(const [k,on] of [["RuleBar",!r],["ForgetBar",at==="grow"&&wave()],["SpeedBar",at==="move"],["FarBar",at==="move"],["PullBar",r],["OrbitBar",at==="two"],["RushBar",at==="two"&&!old()],["Stop",!r]])$("Pass"+k).hidden=!on;
   const say=(k,s)=>{$("Pass"+k+"Out").textContent=s;$("Pass"+k).setAttribute("aria-valuetext",s)};say("Forget",reach()===Infinity?"never":`reach ${reach()} light-seconds`);say("Speed",pct(fast(),0)+" of light speed");say("Far",far()+" light-seconds");say("Orbit",pct(orbit(),orbit()%.01>.001&&orbit()%.01<.009?1:0)+" of light speed");say("Rush",pct(+$("PassRush").value/100,0)+" of light speed");
   $("PassNote").textContent={grow:"Drag, or use the arrow keys, to turn the view. The dashed ring goes out at light speed. Each short stick is a pair, and it turns at its own pace.",move:"Drag, or use the arrow keys, to turn the view. We go along with the star. The planet is held still next to it. The dashed line goes the way that the planet is pulled, and the cross is where it meets the star’s path.",two:"Drag, or use the arrow keys, to turn the view. The yellow arrows are the pulls. In the chart, the dashed lines are careful runs with each kind of pull.",planet:"Drag, or use the arrow keys, to turn the view. The yellow arrow is the pull on the planet."}[at]
  }
  function restart(){controls();begin();if(!playing)draw()}
  function change(){controls();if(!playing)draw()}
  function draw(){if(!wells.length&&!bodies.length)begin();stage();readings();law()}
  function tick(dt){
   if(!wells.length&&!bodies.length)begin();const at=look(),t=performance.now(),usual={grow:wave()?8:80,move:wave()?12:60,two:90,planet:90}[at]*pace();owed=Math.min(Math.max(1,usual*.1),owed+dt*usual);const from=time;while(owed>=STEP){advance();owed-=STEP;if(performance.now()-t>18){owed=0;break}}turn(time-from);stage();readings();
   return !gone
  }
  function stand({at="grow",rule="wave",forget=0,v=30,r=16,pull="pass",turn=2,along=0}={}){$("PassLook").value=at;$("PassRule").value=rule;$("PassForget").value=forget;$("PassSpeed").value=v;$("PassFar").value=r;$("PassPull").value=pull;$("PassOrbit").value=turn;$("PassRush").value=along;controls();begin();draw();if(!playing)toggle()}
  const looks={grow:()=>stand(),ink:()=>stand({rule:"average"}),move:()=>stand({at:"move"}),two:()=>stand({at:"two"}),old:()=>stand({at:"two",pull:"old"}),planet:()=>stand({at:"planet",pull:"old"})};
  function setup(){
   for(const k of ["Look","Rule","Forget","Pull","Orbit","Rush"])$("Pass"+k).onchange=restart;for(const k of ["Speed","Far"])$("Pass"+k).oninput=change;$("PassPace").onchange=()=>{};$("PassForget").oninput=controls;$("PassOrbit").oninput=$("PassRush").oninput=controls;
   $("PassAgain").onclick=()=>{begin();if(!playing)toggle();else draw()};$("PassStop").onclick=()=>{if(look()==="grow"){there=!there;stopAt=time}else{$("PassSpeed").value=0;controls()}if(!playing)toggle()};
   const c=$("PassStage"),set=(a,b)=>{view=[clamp(a,-1.5,1.5),clamp(b,.12,1.45)];if(!playing)stage()};c.onpointerdown=e=>{if(e.button)return;drag=[e.clientX,e.clientY,...view];c.setPointerCapture(e.pointerId)};c.onpointermove=e=>{if(drag)set(drag[2]-(e.clientX-drag[0])*.006,drag[3]+(e.clientY-drag[1])*.006)};c.onpointerup=c.onpointercancel=()=>{drag=null};
   c.onkeydown=e=>{const d={ArrowLeft:[.12,0],ArrowRight:[-.12,0],ArrowUp:[0,-.1],ArrowDown:[0,.1]}[e.key];if(!d)return;e.preventDefault();set(view[0]+d[0],view[1]+d[1])};
   for(const k of ["Grow","Ink","Move","Two","Old","Planet"])$("Pass"+k+"Show").onclick=looks[k.toLowerCase()];controls();words()
  }
  function words(){
   const e=D.earth,s=D.shrink,row=(n,v)=>D.runs[n].filter(r=>!r[1]).forEach(r=>fill("PassRows",[`${r[0]} light-seconds away`,pct(v,0)+" of light speed",Math.abs(r[2])<.1?"at the star":`${num(Math.abs(r[2]),1)} ${r[2]>0?"ahead of":"behind"} it`,`${num(-r[4],1)} further back`])),half=D.runs.grow.half.at(-1),ink=D.runs["grow/average"].half.map(r=>r[1]);
   $("PassHonest").textContent="Worked out in your browser as you watch, in space, not in a flat world. We draw one slice of it. A light-second is one cell of our grid, and any other size would do as well. Nothing in the rule for the pairs says that pulls go down as 1/distance², or where any star is. Only the edge of our box uses that: there we let the waves out as if they came straight from the star. In a far bigger box, before the edge could matter, the dent came out the same. The planet and the stars go by Newton’s law of motion, and are drawn to where the pairs are slower. The first star is as heavy as 55 thousand Suns, so that you can see its dent.";
   $("PassEarthSay").textContent=`By our sum, the Earth would be twice as far from the Sun after ${num(e.double/100,0)}00 years.`;
   $("PassStopSay").textContent="It isn’t magic. Stop the star dead, and the pairs far away can’t know that yet. For as long as light takes to get there, they still pull to where the star would be if it hadn’t stopped. The chart shows this for a star that went at 30% of light speed, seen from three distances.";
   $("PassTwoSay").textContent=`Each star turns all the time, so the news of that is always late. But it hardly matters. In our runs, two stars that go at ${pct(s[0][1],0)} of light speed come nearer by ${pct(s[0][0],2)} in each turn, and at ${pct(s[3][1],0)} by ${pct(s[3][0],1)}. They don’t fly apart, as they would if each were pulled to where the other was. They lose energy, because they send out waves of slowness. By the theory of waves, that should bring them nearer by ${pct(s[0][2],2)} and ${pct(s[3][2],1)}. We also led two stars round at a steady speed, and measured the energy that went out through a box around them. It came within ${num(Math.ceil(100*Math.max(...D.orbits.map(v=>{const f=D.runs["flow/"+v];return Math.abs(f[0]/f[2]-1)}))),0)}% of the theory. Going round also works if both rush through space, at 20% of light speed in our run.`;
   $("PassForgetSay").textContent="He also says that gravity only reaches so far, to about 10²⁰ metres (p. 141). If each new pair forgets a little of the slowness that it takes over, that is just what happens. Try it with “A star appears”.";
   $("PassAverageSay").textContent=`If new pairs only took the average of their neighbours, the dent would still end up with the same shape. But the news would creep. In our run it got ${D.runs["grow/average"].half[0][0]} cells away in ${num(ink[0],0)} seconds, and took ${num(ink[2]/ink[0],0)} times as long to get three times as far. With pairs that last as long as an electron and a positron may, the Sun’s news would need about ${num(e.average/1e19,0)} × 10¹⁹ years to reach us.`;
   for(const v of D.speeds)row("moving/"+v,v);
   $("PassFineSay").textContent=`Seen from ahead or behind, the pull points a little off the star, by about the star’s speed squared. That is as it should be for waves, and at the Earth’s speed it is next to nothing. We also ran some of this with cells two thirds as big. The news got ${half[0]} light-seconds away in ${num(half[1],1)} and ${num(D.runs["grow/fine"].half.at(-1)[1],1)} seconds.`
  }
  function show(part){(looks[part]??looks.grow)()}
  return {draw,tick,start(){if(gone||!wells.length&&!bodies.length)begin()},setup,show}
 })();
