// --- When two meet ---
/** A film comes as big pictures with all of its frames side by side, one picture for each thing that it shows. Turn them into numbers, and say when that is `done`. */
const unroll=(q,done)=>{const r={...q,ready:false,sheets:[]};Promise.all(q.sheets.map(async(b,i)=>{const e=new Image();e.src="data:image/webp;base64,"+b;await e.decode();const c=document.createElement("canvas");c.width=e.width;c.height=e.height;const g=c.getContext("2d",{willReadFrequently:true});g.drawImage(e,0,0);const d=g.getImageData(0,0,c.width,c.height).data,o=new Uint8Array(c.width*c.height);for(let j=0;j<o.length;j++)o[j]=d[4*j];r.sheets[i]=o;r.wide=c.width})).then(()=>{r.ready=true;done(r)});return r};
const meetData=/*MEET*/;
const couple=(()=>{
 const D=meetData,{World}=MeetWorld,TAU=2*Math.PI,{sin,cos,sqrt,min,max,abs,round,floor,ceil,hypot,PI}=Math,clamp=(v,a,b)=>max(a,min(b,v));
 const PLUS="#ff9e5c",MINUS="#5cb0ff",SIZE={small:[44,28,28],middle:[52,32,32]},LEAN=.5,LOOK=.22,PAIRS={vanish:[[1,1],[-1,-1]],apart:[[1,1],[1,1]],stay:[[1,1],[-1,1]]},NEAR={small:[6,11,1],middle:[9.6,14.4,1.2]},LONG={vanish:{small:62,middle:190},apart:{small:33,middle:80},stay:{small:62,middle:190}};
 let kind="vanish",which="small",far=8,same=false,s=null,rate=1,places=[],yaw=LOOK,tilt=LEAN,owed=0,job=0,busy=false,goal=0,trace=[],told=0,begun=1,most=1,wide=2,met=0,look=null,drawn={count:-9,paths:[]};
 const put=(k,v)=>{const e=$("Meet"+k);if(e.textContent!==v)e.textContent=v},value=k=>$("Meet"+k).value,weak=()=>kind==="weak",how=()=>kind==="vanish"&&same?"stay":kind;

 // --- What goes on ----------------------------------------------------------------------------------
 function begin(){
  ++job;busy=false;owed=goal=told=met=0;trace=[];if(weak()){film.begin();return}const q=halves.state(which);rate=q.rate;s=new World({size:SIZE[which],m:q.m,h:q.h,hold:q.hold,dt:min(.3,.6/q.rate,.24/q.m)}).bring(q,PAIRS[how()].map(([c,turns],i)=>({q:c,turns,x:(i-.5)*2*round(far/q.m/2)})));
  wide=q.wave;most=0;for(let i=0;i<s.sites;i++)most=max(most,s.much(i));begun=s.energy();drawn.count=-9;note()
 }
 /** Where the two are: the middle of where the pairs don't agree, on each side. Once a plus and a minus have met, there is nothing left to find. */
 function find(){
  if(met){places=[];return}if(kind==="vanish"&&s.time>0&&abs(s.charges.reduce((t,c)=>t+c.q*c.x[0],0))<1.5){met=s.time;places=[];return}
  const {p,sites}=s,o=[[0,0,0,0],[0,0,0,0]];for(let i=0;i<sites;i++){const l=1-p[3*i]**2-p[3*i+1]**2-p[3*i+2]**2,k=l>.05?l*l:0;if(!k)continue;const x=s.place(i),t=o[x[0]<0?0:1];t[3]+=k;for(let a=0;a<3;a++)t[a]+=k*x[a]}places=o.map(t=>t.slice(0,3).map(v=>v/(t[3]||1)))
 }
 /** How far apart the two are, in units of 1/m, or null once they have met */
 const between=()=>places.length?hypot(...places[0].map((v,a)=>v-places[1][a]))*s.m:null;
 function note(){told=s.time;find();trace.push([s.time*s.m,between(),s.energy()/begun])}
 function step(){s.step();if(s.time-told>=1.2)note()}
 const over=()=>weak()?film.over():s.time*s.m>=LONG[how()][which];
 /** Units of time in a second. The pairs turn about one and a half times. */
 const quick=()=>1.5*TAU/rate*+value("Pace");
 function forward(dt){owed+=dt*quick();const t=performance.now();while(owed>=s.dt){if(over()){owed=0;break}if(performance.now()-t>26){owed=min(owed,.9*s.dt);break}step();owed-=s.dt}}
 function tick(dt){if(!s&&!weak())begin();++job;busy=false;goal=0;if(weak())film.forward(clamp(dt,0,.05)*+value("Pace"));else forward(clamp(dt,0,.05));picture();return !over()}
 /** Work ahead a little at a time, so that the page doesn't stop */
 function ahead(){goal=1;const mine=++job;busy=true;const go=()=>{if(mine!==job)return;if(root.hidden||$("View_meet").hidden){busy=false;return}const t=performance.now();while(!over()&&performance.now()-t<30)step();if(!over())setTimeout(go,0);else{goal=0;busy=false;draw()}};setTimeout(go,0)}

 // --- The picture ------------------------------------------------------------------------------------
 const glow=c=>{const e=document.createElement("canvas");e.width=e.height=64;const g=e.getContext("2d"),q=g.createRadialGradient(32,32,0,32,32,32);q.addColorStop(0,`rgba(${c},.95)`);q.addColorStop(.45,`rgba(${c},.38)`);q.addColorStop(1,`rgba(${c},0)`);g.fillStyle=q;g.fillRect(0,0,64,64);return e},GLOWS=[glow("80,205,255"),glow("255,120,200")];
 const sheet=document.createElement("canvas"),STAGE=$("MeetStage").getAttribute("aria-label");
 /** The magnetic field that goes up or down through the plane in which they stand. Near a charge that is its own magnet. Further out it is light. */
 function light(g,v){
  const [nx,ny,nz]=s.size,k=nz/2-1;sheet.width=nx;sheet.height=ny;const q=sheet.getContext("2d"),d=q.createImageData(nx,ny);
  for(let x=0;x<nx;x++)for(let y=0;y<ny;y++){const i=(x*ny+y)*nz+k,b=s.turning(i,2),o=4*(y*nx+x),edge=clamp(min(x,y,nx-1-x,ny-1-y)/6,0,1),a=min(1,(abs(b)/.03)**.75)*.85*edge,c=b>0?[255,214,105]:[165,125,255];d.data[o]=c[0];d.data[o+1]=c[1];d.data[o+2]=c[2];d.data[o+3]=255*a}
  q.putImageData(d,0,0);const [hx,hy]=s.half,o=v.at([-hx-.5,-hy-.5,0]),x=v.at([hx+.5,-hy-.5,0]),y=v.at([-hx-.5,hy+.5,0]);g.save();g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.transform((x[0]-o[0])/nx,(x[1]-o[1])/nx,(y[0]-o[0])/ny,(y[1]-o[1])/ny,o[0],o[1]);g.drawImage(sheet,0,0);g.restore()
 }
 const SEEDS=Array.from({length:14},(_,i)=>{const z=1-(2*i+1)/14,r=sqrt(1-z*z),a=i*PI*(3-sqrt(5));return [r*cos(a),r*sin(a),z]});
 function follow(x,way){const p=[...x],path=[[...p]],F=[0,0,0];for(let i=0;i<110;i++){s.field(p,F);let l=hypot(...F);if(l<1e-7)break;const m=p.map((v,a)=>v+way*.4*F[a]/l);s.field(m,F);l=hypot(...F);if(l<1e-7)break;for(let a=0;a<3;a++)p[a]+=way*.8*F[a]/l;path.push([...p]);if(p.some((v,a)=>abs(v)>s.half[a]-3)||i>3&&places.some(c=>hypot(...c.map((v,a)=>v-p[a]))<(which==="small"?1.3:3.6)))break}return path}
 function lines(){if(abs(s.count-drawn.count)<4)return drawn.paths;return (drawn={count:s.count,paths:places.flatMap((x,i)=>SEEDS.map(d=>follow(d.map((v,a)=>(which==="small"?1.5:4.2)*v+x[a]),PAIRS[how()][i][0])))}).paths}
 function strokes(g,v,paths,front){
  const sheets=[new Path2D(),new Path2D(),new Path2D()],r=s.half[1],mean=(a,b)=>a.map((x,i)=>(x+b[i])/2);for(const path of paths){const n=path.length;let from=v.at(path[0]),p=n>1?v.at(path[1]):from;for(let i=1;i<n;i++){const next=i+1<n?v.at(path[i+1]):p,to=mean(p,next);if((p[2]>0)===front){const t=sheets[clamp(floor((p[2]/r+1)*1.5),0,2)];t.moveTo(from[0],from[1]);t.quadraticCurveTo(p[0],p[1],to[0],to[1])}from=to;p=next}}
  g.lineCap="round";for(const [i,t] of sheets.entries()){g.strokeStyle=`rgba(255,176,116,${.18+.22*i})`;g.lineWidth=.9+.3*i;g.stroke(t)}
 }
 const N=[0,0,0];
 /** Where a pair in the wave of charge c points now, that lay along x at first: as in both_view.js, for pairs that point straight away from the charge */
 function rod(x,[q,turns],mid){
  const o=[0,0,0];let i=0,much=0;const f=x.map((v,a)=>{const g=v+s.half[a],l=clamp(floor(g),0,s.size[a]-2);i+=l*s.off[a];return g-l});
  for(let k=0;k<8;k++){
   const w=(k&1?f[0]:1-f[0])*(k&2?f[1]:1-f[1])*(k&4?f[2]:1-f[2]);if(!w)continue;const j=i+(k&1?s.off[0]:0)+(k&2?s.off[1]:0)+(k&4?s.off[2]:0);much+=w*s.much(j);s.pointing(j,0,N);const n=[q*N[0],turns*q*N[1],turns*q*N[2]],p=s.place(j).map((v,a)=>v-mid[a]),[X,Y,z]=p,r=hypot(X,Y),R=hypot(r,z)||1,c=r>1e-9?X/r:1,d=r>1e-9?Y/r:0,l=hypot(n[0],n[1]),a=l>1e-9?n[0]/l:1,b=l>1e-9?-n[1]/l:0,C=(z*n[2]+r*l)/R,S=(r*n[2]-z*l)/R;o[0]+=w*(c*a*C-d*b);o[1]+=w*(d*a*C+c*b);o[2]-=w*a*S
  }const l=hypot(...o)||1;return {way:o.map(v=>v/l),much}
 }
 const RINGS=[[1.35,0,9],[1.15,.75,5],[1.15,-.75,5]];
 function view(W,H){const a=cos(yaw),b=sin(yaw),c=cos(tilt),d=sin(tilt),k=min(W/2/(.355*s.size[0]),H/2/(.41*s.size[1])),cx=W/2,cy=H/2;return {k,at:([x,y,z])=>{const q=a*y-b*x;return [cx+(a*x+b*y)*k,cy-(z*c+q*d)*k,z*d-q*c]}}}
 function ball(g,p,r,q){const G=g.createRadialGradient(p[0]-r*.35,p[1]-r*.4,r*.1,p[0],p[1],r);for(const [k,c] of q>0?[[0,"#ffb09a"],[.55,"#d9482f"],[1,"#7d2214"]]:[[0,"#a9d2ff"],[.55,"#2f74d9"],[1,"#143a7d"]])G.addColorStop(k,c);g.fillStyle=G;g.beginPath();g.arc(p[0],p[1],r,0,TAU);g.fill();g.strokeStyle="#fff";g.lineWidth=max(1.5,r*.2);g.lineCap="butt";g.beginPath();g.moveTo(p[0]-r*.5,p[1]);g.lineTo(p[0]+r*.5,p[1]);if(q>0){g.moveTo(p[0],p[1]-r*.5);g.lineTo(p[0],p[1]+r*.5)}g.stroke()}
 function scene(g,W,H){
  const back=g.createRadialGradient(W/2,H*.45,10,W/2,H*.5,W*.7);back.addColorStop(0,"#0b2135");back.addColorStop(1,"#040b15");g.fillStyle=back;g.fillRect(0,0,W,H);
  const v=view(W,H),{at,k}=v,items=[],paths=lines();light(g,v);strokes(g,v,paths,false);
  // The waves as clouds. The colour says which way their count goes.
  g.globalCompositeOperation="lighter";const px=k*2.6,soft=max(1,wide/2)**1.6;for(let i=0;i<s.sites;i++){const m=s.much(i)/most;if(m<.012)continue;const p=at(s.place(i)),t=4*i,{s:a,v:b}=s,n=a[t]*b[t+3]-a[t+3]*b[t]-a[t+1]*b[t+2]+a[t+2]*b[t+1];g.globalAlpha=min(1,.15*m**.75/soft);g.drawImage(GLOWS[n<0?1:0],p[0]-px/2,p[1]-px/2,px,px)}g.globalAlpha=1;g.globalCompositeOperation="source-over";
  for(const [i,c] of places.entries()){
   const who=PAIRS[how()][i];items.push([at(c)[2],()=>ball(g,at(c),max(6,.5*k),who[0])]);
   for(const [r,t,n] of RINGS)for(let i=0;i<n;i++){const a=(i+(t<0?.5:0))/n*TAU,x=[cos(t)*cos(a),cos(t)*sin(a),sin(t)].map((q,j)=>q*r*wide+c[j]);if(x.some((q,j)=>abs(q)>s.half[j]-1))continue;const {way,much}=rod(x,who,c),l=.24*wide,p=at(x),A=at(x.map((q,j)=>q+l*way[j])),B=at(x.map((q,j)=>q-l*way[j])),f=clamp(much/most*9,.15,1);
    items.push([p[2],()=>{g.globalAlpha=f;g.lineCap="round";for(const [e,c_] of A[2]>B[2]?[[B,MINUS],[A,PLUS]]:[[A,PLUS],[B,MINUS]]){g.strokeStyle=g.fillStyle=c_;g.lineWidth=max(1.2,.12*k);g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(e[0],e[1]);g.stroke();g.beginPath();g.arc(e[0],e[1],max(1.6,.18*k),0,TAU);g.fill()}g.globalAlpha=1}])}
  }
  items.sort((a,b)=>a[0]-b[0]);for(const [,f] of items)f();strokes(g,v,paths,true)
 }

 function picture(){
  if(!s&&!weak())first();if(!playing&&goal&&!busy)ahead();const [g,W,H]=fit($("MeetStage"));if(weak()){film.scene(g,W,H);film.words();return}if(s.time>told)find();scene(g,W,H);words()
 }
 function draw(){picture();chart()}

 // --- What it says ------------------------------------------------------------------------------
 const percent=(v,d=0)=>num(100*v,d).replace("−0","0")+"%";
 function words(){
  const d=between(),left=trace.at(-1)[2],set=(lh,l,ls,rh,r,rs)=>{put("LeftHead",lh);put("Left",l);put("LeftSay",ls);put("RightHead",rh);put("Right",r);put("RightSay",rs)},start=trace[0][1],soon=s.time*s.m<4,since=(s.time-met)*s.m;
  set("They are",d===null?"together":num(d,1),d===null?"and their charges are gone":"units of length apart","Of their energy",percent(min(1,left)),"is still here");
  put("Top","What they do");put("Say",kind==="apart"?(soon?"Two alike, side by side. The orange lines are their electric fields, and those keep out of each other’s way.":`They push each other apart, and go off faster and faster. ${d>1.5*start?"The further apart they are, the weaker the push gets.":""}`):
   !met?(soon?"A plus and a minus. The orange lines are their electric field, which runs from one to the other.":"They pull each other, harder the nearer they get."):
   !same?(since<6?"They have met. Plus and minus are gone, and so is the field between them.":left>.12?"The gold and lilac that runs out is light. Without a charge nothing holds the two waves any more, so they fly on through each other and spread.":"Nearly all of it has gone off as waves."):
   since<6?"They have met. Plus and minus are gone, but the pairs in the middle go on turning.":which==="small"?"The counts added up, and the rules never lose any of that. But waves as small as these don’t hold together without a charge, so they fly off and spread.":"The counts added up, and the rules never lose any of that. So a lump without a charge stays, and only a little goes off as waves.");
  graph()
 }
 function graph(){
  const [g,W,H]=fit($("MeetLine")),t1=max(12,trace.at(-1)[0]),gap=t1>120?50:t1>60?20:t1>25?10:5,top=max(1.05,...trace.map(q=>(q[1]??0)/trace[0][1])),a=axes(g,W,H,{x0:0,x1:t1,y0:0,y1:top,yt:[0,.5,1,1.5,2].filter(v=>v<=top),yf:v=>num(100*v,0)+"%",xt:Array.from({length:9},(_,i)=>i*gap).filter(v=>v<=t1),xf:v=>num(v,0),xl:"Units of time"});
  line(g,trace.map(q=>[a.x(q[0]),a.y(min(top,q[2]))]),css("--amber"),2.6);line(g,trace.filter(q=>q[1]!==null).map(q=>[a.x(q[0]),a.y(q[1]/trace[0][1])]),css("--sea"),2.6);$("MeetKey").innerHTML='<span style="color:var(--sea)">how far apart they are</span><span style="color:var(--amber)">how much of their energy is still here</span>'
 }

 // --- With an electron's charge --------------------------------------------------------------------
 // These are too heavy to work out here, so we show films of our long runs: the plane in which the two stand, seen from above.
 const film=(()=>{
  const TOLD={vanish:["vanish","a plus and a minus"],alike:["alike","two alike"],stay:["stay","a plus and a minus whose counts add up"]},PM=D.set.compton*D.runs.alike.start.energy/2/D.set.spin,AT=Object.fromEntries(D.set.rows.map((k,i)=>[k,i])),reels={},sheet_=document.createElement("canvas");
  let name="vanish",t=0,sought=null;
  const run=()=>D.runs[name],last=()=>run().rows.at(-1)[AT.time],over_=()=>t>=last()-1e-6;
  function reel(k){return reels[k]??=unroll(D.films[k],()=>{if(!root.hidden&&!$("View_meet").hidden&&weak())picture();sought?.()})}
  const row=(u=t)=>{const {rows}=run(),i=clamp(u/rows[1][AT.time],0,rows.length-1),a=min(rows.length-2,floor(i)),f=i-a;return rows[a].map((v,j)=>v+f*(rows[a+1][j]-v))};
  function paint(r){
   const [nx,ny]=r.size,i=clamp(t/r.step,0,r.count-1),a=min(r.count-2,floor(i)),f=i-a,o=q=>(floor(q/r.cols)*ny)*r.wide+(q%r.cols)*nx,A=o(a),B=o(a+1),[M,C,F]=r.sheets;sheet_.width=nx;sheet_.height=ny;const g=sheet_.getContext("2d"),d=g.createImageData(nx,ny);
   for(let y=0;y<ny;y++)for(let x=0;x<nx;x++){
    const j=A+y*r.wide+x,k=B+y*r.wide+x,at=q=>(q[j]+f*(q[k]-q[j]))/255,m=at(M),c=2*at(C)-1,b=2*at(F)-1,edge=clamp(min(x,y,nx-1-x,ny-1-y)/8,0,1),l=clamp(1.2*m-.1,0,1)*edge,s_=clamp(c*abs(c)/max(m*m,.02),-1,1),z=min(1,max(0,abs(b)-.05)**1.5)*.9*edge,p=4*((ny-1-y)*nx+x),fc=b>0?[255,214,105]:[165,125,255],wc=s_>0?[80,205,255]:[255,120,200],out=l+z*(1-l);
    for(let h=0;h<3;h++){const w=200+abs(s_)*(wc[h]-200);d.data[p+h]=out?(l*w+z*(1-l)*fc[h])/out:0}d.data[p+3]=255*out
   }g.putImageData(d,0,0);return sheet_
  }
  function scene_(g,W,H,k_=name,u=t,plain=false){
   const was=[name,t];name=k_;t=u;const r=reel(name),q=row(),[nx,ny]=r.size,k=max(W/nx,H/ny)*.98,X=v=>W/2+v/r.m*k,Y=v=>H/2-v/r.m*k,back=g.createRadialGradient(W/2,H/2,10,W/2,H/2,W*.7);back.addColorStop(0,"#0b2135");back.addColorStop(1,"#040b15");g.fillStyle=back;g.fillRect(0,0,W,H);
   if(r.ready){g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(paint(r),X(q[AT.grid_x])-nx/2*k,Y(q[AT.grid_y])-ny/2*k,nx*k,ny*k)}else if(!plain){g.fillStyle="#cfe0ea";g.font="600 14px system-ui,sans-serif";g.textAlign="center";g.fillText("Getting the film ready …",W/2,H/2)}
   const share=q[AT.share];if(share>.02)for(const [i,c] of [[0,1],[1,PAIRS_[name]]]){g.globalAlpha=clamp(share,0,1);ball(g,[X(q[AT["x"+i]]),Y(q[AT["y"+i]])],max(6,.011*W),c)}g.globalAlpha=1;
   if(!plain){const l=2/PM/r.m*k;g.strokeStyle="#cfe0ea";g.lineWidth=2;g.beginPath();g.moveTo(16,20);g.lineTo(16+l,20);g.stroke();g.fillStyle="#cfe0ea";g.font="600 11px system-ui,sans-serif";g.textAlign="center";g.fillText("2 pm",16+l/2,36)}
   [name,t]=was;return r.ready
  }
  const PAIRS_={vanish:-1,alike:1,stay:-1};
  function say(){
   const q=row(),q0=run().rows[0],d=hypot(q[AT.x1]-q[AT.x0],q[AT.y1]-q[AT.y0])*PM,left=q[AT.energy]/q0[AT.energy];put("Top","With an electron’s charge and weight");put("LeftHead","Time");put("Left",num(t*PM/299.792458*1e3,1));put("LeftSay","zeptoseconds");put("RightHead","Of their energy");put("Right",percent(min(1,left)));put("RightSay","is still here");
   put("Say",t<6?(name==="alike"?"Two alike, so near to each other that their waves just touch. That is much further apart than real electrons keep away from each other.":name==="vanish"?"A plus and a minus. The pairs in one turn one way round, and those in the other the other way.":"A plus and a minus, but this time their counts add up."):
    name==="alike"?(t<40?"They should push each other away. But the pairs that make room for one wave make room for the other as well, and that pulls harder than their charges push.":"They have melted into one, like two drops of water. Real electrons never do that."):
    name==="vanish"?(left>.15?"They wipe each other out. The rings that run out are light.":"Nearly all of their energy has gone off as light and other waves. A real electron and its opposite, a positron, turn into light too."):
    left>.5&&t<60?"They run together, and the charges cancel.":"A lump without a charge stays, and its pairs go on turning. The rules never lose any of that count.");
   put("FilmOut",num(t*PM/299.792458*1e3,1)+" zs");$("MeetFilm").value=String(round(1000*t/last()));plot()
  }
  function plot(){
   const [g,W,H]=fit($("MeetLine")),zs=PM/299.792458*1e3,{rows}=run(),E=rows[0][AT.energy],a=axes(g,W,H,{x0:0,x1:last()*zs,y0:0,y1:1.05,yt:[0,.25,.5,.75,1],yf:v=>num(100*v,0)+"%",xt:[0,50,100,150,200,250,300].filter(v=>v<=last()*zs),xf:v=>num(v,0),xl:"Time, zeptoseconds"}),past=rows.filter(q=>q[AT.time]<=t);
   line(g,rows.map(q=>[a.x(q[AT.time]*zs),a.y(q[AT.energy]/E)]),css("--grid"),2);line(g,past.map(q=>[a.x(q[AT.time]*zs),a.y(q[AT.energy]/E)]),css("--amber"),2.8);$("MeetKey").innerHTML='<span style="color:var(--amber)">how much of their energy is still here</span>'
  }
  return {begin(){t=0},over:over_,forward(dt){if(reel(name).ready)t=min(last(),t+dt*14)},scene:scene_,words:say,pick(k){name=k;t=0},seek(v){t=v*last()},to(v){t=v},name:()=>name,TOLD,PM,AT,ready:()=>reel(name).ready,when(f){sought=f}}
 })();
 // --- Controls --------------------------------------------------------------------------------------
 const BUTTONS={vanish:"Vanish",apart:"Apart",weak:"Weak"};
 function controls(){
  for(const [k,b] of Object.entries(BUTTONS))$("Meet"+b+"Show").setAttribute("aria-pressed",String(k===kind));$("MeetLiveBar").hidden=weak();$("MeetWeakBar").hidden=!weak();$("MeetLine").setAttribute("aria-label",(weak()?"":"How far apart they are, and ")+(weak()?"How":"how")+" much of their energy is still here, over time");$("MeetStage").setAttribute("aria-label",weak()?"A film, seen from above, of "+film.TOLD[film.name()][1]+", each with a wave in it, drawn as clouds of light. Slide Go to, or press Play.":STAGE);$("MeetWho").value=film.name();$("MeetCharge").value=which;$("MeetSame").checked=same;$("MeetSame").closest("label").hidden=kind!=="vanish";
  const [lo,hi,by]=NEAR[which],e=$("MeetFar");e.min=String(lo);e.max=String(hi);e.step=String(by);far=clamp(far,lo,hi);e.value=String(far);put("FarOut",`${num(far,which==="small"?0:1)} units apart`);
  put("Note",weak()?"A film of one of our long runs, seen from above. Blue and pink are the waves in the two. The colour says which way their pairs turn. Gold and lilac are the magnetic field up and down through the plane. Near the two it is their own, and further out it is light.":"Drag to turn the picture. Blue and pink clouds are the two waves. The colour says which way their pairs turn. Gold and lilac are the magnetic field up and down through the plane. Near the charges it is their own, and further out it is light.")
 }
 function first(){begin();controls();if(calm()&&!weak())ahead();if(calm()&&weak())film.to(name_()==="alike"?60:100)}
 const name_=()=>film.name(),go=()=>{if(calm()&&playing)pause();first();draw();if(!playing&&!calm())toggle()};
 const looks={vanish(){kind="vanish";go()},apart(){kind="apart";go()},weak(){kind="weak";go()},alike(){film.pick("alike");looks.weak()},wiped(){film.pick("vanish");looks.weak()},stay(){film.pick("stay");looks.weak()}};
 function setup(){numbers();
  for(const [k,b] of Object.entries(BUTTONS))$("Meet"+b+"Show").onclick=looks[k];$("MeetAgain").onclick=go;$("MeetFar").oninput=()=>{far=+value("Far");controls()};$("MeetFar").onchange=go;
  $("MeetCharge").onchange=()=>{which=value("Charge");far=which==="small"?8:9.6;go()};$("MeetSame").onchange=()=>{same=$("MeetSame").checked;go()};
  for(const [k,[,l]] of Object.entries(film.TOLD)){const o=document.createElement("option");o.value=k;o.textContent=l;o.selected=k===film.name();$("MeetWho").append(o)}$("MeetWho").onchange=()=>{film.pick(value("Who"));go()};
  $("MeetFilm").oninput=()=>{if(playing)pause();film.seek(+value("Film")/1000);picture()};
  const c=$("MeetStage");let from=null;c.onpointerdown=e=>{if(weak())return;from=[e.clientX,e.clientY,yaw,tilt];c.setPointerCapture(e.pointerId)};c.onpointermove=e=>{if(!from)return;yaw=from[2]+(e.clientX-from[0])*.008;tilt=clamp(from[3]+(e.clientY-from[1])*.006,-.2,1.5);if(!playing)picture()};c.onpointerup=c.onpointercancel=()=>{from=null};
  c.onkeydown=e=>{const d={ArrowLeft:[-.1,0],ArrowRight:[.1,0],ArrowUp:[0,.1],ArrowDown:[0,-.1]}[e.key];if(!d||weak())return;e.preventDefault();yaw+=d[0];tilt=clamp(tilt+d[1],-.2,1.5);if(!playing)picture()}
 }
 /** How the distance between two of our long runs changes, in 1/m */
 const apart=k=>{const {AT}=film,{rows}=D.runs[k],gap=q=>hypot(...[0,1,2].map(a=>q[AT["xyz"[a]+1]]-q[AT["xyz"[a]+0]]));return rows.map(q=>[q[AT.time],gap(q)])};
 /** What Coulomb's law says of that. The charge is 4π of our units, each weighs what its energy says, and `poles` says how lopsided its field is. Both begin at rest. */
 function coulomb(k,way){const {start:{energy,poles:[off,long]},rows}=D.runs[k],out=[],d0=apart(k)[0][1];let d=d0,v=0;for(let t=0;t<=rows.at(-1)[film.AT.time];t++){out.push([t,d]);v+=way*8*PI/energy/d/d*(1+3*(off*off-long)/d/d);d+=v}return out}
 const FAR=[["far/alike","--sea",1],["far/vanish","--amber",-1]],NEARS=Object.keys(D.runs).filter(k=>/^near\/\d+$/.test(k));
 const plot=(id,o)=>{const ZS=film.PM/299.792458*1e3,[g,W,H]=fit($(id));return [g,axes(g,W,H,{x0:0,x1:o.t*ZS,xt:[0,20,40,60,80,100,120,150,200,250,300,350,400].filter(v=>v<=o.t*ZS&&(o.t*ZS<150||v%100===0||v%50===0&&o.t*ZS<250)),xf:v=>num(v,0),xl:"Time, zeptoseconds",...o}),ZS]};
 function chart(){
  const {PM}=film,runs=FAR.map(([k,c,way])=>({c,p:coulomb(k,way),q:apart(k)})),d0=runs[0].q[0][1],top=1.15*PM*max(...runs.flatMap(r=>[...r.p,...r.q].map(q=>abs(q[1]-d0)))),step=[.05,.1,.2,.5,1].find(s=>top/s<3.5)??2;
  {const [g,a,ZS]=plot("MeetPush",{t:runs[0].q.at(-1)[0],y0:-top,y1:top,yt:[-3,-2,-1,0,1,2,3].map(i=>i*step).filter(v=>abs(v)<=top),yf:v=>num(v,step<.1?2:1)});for(const {c,p,q} of runs){line(g,q.map(([x,y])=>[a.x(x*ZS),a.y((y-d0)*PM)]),css(c),2.8);line(g,p.map(([x,y])=>[a.x(x*ZS),a.y((y-d0)*PM)]),css("--ink"),1.4,[5,5])}}
  $("MeetPushKey").innerHTML='<span>how much further apart they are than at first, pm:</span><span style="color:var(--sea)">two alike</span><span style="color:var(--amber)">a plus and a minus</span><span>dashed: Coulomb’s law</span>';
  const near=NEARS.map(apart),hi=PM*max(...near.flatMap(q=>q.map(v=>v[1])))*1.06;
  {const [g,a,ZS]=plot("MeetNear",{t:near[0].at(-1)[0],y0:0,y1:hi,yt:[0,2,4,6,8,10,12].filter(v=>v<=hi),yf:v=>num(v,0)});near.forEach(q=>line(g,q.map(([x,y])=>[a.x(x*ZS),a.y(y*PM)]),css(q.at(-1)[1]<q[0][1]?"--amber":"--sea"),2.4))}
  $("MeetNearKey").innerHTML='<span>how far apart two alike are, pm:</span><span style="color:var(--amber)">they pull each other in</span><span style="color:var(--sea)">they push each other away</span>'
 }
 /** The numbers in the text */
 function numbers(){
  const {PM,AT}=film,left=k=>{const {rows}=D.runs[k];return rows.at(-1)[AT.energy]/rows[0][AT.energy]},ends=NEARS.map(apart).map(q=>[q[0][1],q.at(-1)[1]<q[0][1]]),turn=(max(...ends.filter(q=>q[1]).map(q=>q[0]))+min(...ends.filter(q=>!q[1]).map(q=>q[0])))/2;
  put("Gone",percent(1-left("vanish")));put("Stays",percent(left("alike")));put("Turn",num(turn*PM,0));put("From",num(apart("far/alike")[0][1]*PM,0));put("Within",percent(max(...FAR.map(([k,,way])=>{const q=apart(k),p=coulomb(k,way);return abs((q.at(-1)[1]-q[0][1])/(p.at(-1)[1]-p[0][1])-1)}))));const {start:{poles:[off,long]}}=D.runs["far/alike"],d=apart("far/alike")[0][1];put("Harder",percent(3*(off*off-long)/d/d))
 }
 function show(part){if(looks[part])looks[part]();else looks.vanish()}
 return {draw,tick,start(){if(!s&&!weak())first();if(over())begin()},setup,show,film}
})();
