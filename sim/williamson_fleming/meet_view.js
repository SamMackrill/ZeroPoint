// --- When two meet ---
const meetData=/*MEET*/;
const couple=(()=>{
 const D=meetData,{World}=MeetWorld,TAU=2*Math.PI,{sin,cos,sqrt,min,max,abs,round,floor,ceil,hypot,PI}=Math,clamp=(v,a,b)=>max(a,min(b,v));
 const PLUS="#ff9e5c",MINUS="#5cb0ff",SIZE={small:[44,28,28],middle:[52,32,32]},LEAN=.5,LOOK=.22,PAIRS={vanish:[[1,1],[-1,-1]],apart:[[1,1],[1,1]],stay:[[1,1],[-1,1]]},USUAL={vanish:["small",8],apart:["small",7],stay:["middle",10]},LONG={vanish:{small:62,middle:190},apart:{small:33,middle:80},stay:{small:62,middle:190}};
 let kind="vanish",which="small",far=8,s=null,rate=1,places=[],yaw=LOOK,tilt=LEAN,owed=0,job=0,busy=false,goal=0,trace=[],told=0,begun=1,most=1,wide=2,met=0,look=null,drawn={count:-9,paths:[]};
 const put=(k,v)=>{const e=$("Meet"+k);if(e.textContent!==v)e.textContent=v},value=k=>$("Meet"+k).value;

 // --- What goes on ----------------------------------------------------------------------------------
 function begin(){
  ++job;busy=false;owed=goal=told=met=0;trace=[];const q=halves.state(which);rate=q.rate;s=new World({size:SIZE[which],m:q.m,h:q.h,hold:q.hold,dt:min(.3,.6/q.rate,.24/q.m)}).bring(q,PAIRS[kind].map(([c,turns],i)=>({q:c,turns,x:(i-.5)*round(far/q.m)})));
  wide=q.wave;most=0;for(let i=0;i<s.sites;i++)most=max(most,s.much(i));begun=s.total();drawn.count=-9;note()
 }
 /** Where the two are: the middle of where the pairs don't agree, on each side. Once a plus and a minus have met, there is nothing left to find. */
 function find(){
  if(met){places=[];return}if(kind!=="apart"&&s.time>0&&abs(s.charges.reduce((t,c)=>t+c.q*c.x[0],0))<1.5){met=s.time;places=[];return}
  const {p,sites}=s,o=[[0,0,0,0],[0,0,0,0]];for(let i=0;i<sites;i++){const l=1-p[3*i]**2-p[3*i+1]**2-p[3*i+2]**2,k=l>.05?l*l:0;if(!k)continue;const x=s.place(i),t=o[x[0]<0?0:1];t[3]+=k;for(let a=0;a<3;a++)t[a]+=k*x[a]}places=o.map(t=>t.slice(0,3).map(v=>v/(t[3]||1)))
 }
 /** How far apart the two are, in units of 1/m, or null once they have met */
 const between=()=>places.length?hypot(...places[0].map((v,a)=>v-places[1][a]))*s.m:null;
 function note(){told=s.time;find();trace.push([s.time*s.m,between(),s.total()/begun])}
 function step(){s.step();if(s.time-told>=1.2)note()}
 const over=()=>s.time*s.m>=LONG[kind][which];
 /** Units of time in a second. The pairs turn about one and a half times. */
 const quick=()=>1.5*TAU/rate*+value("Pace");
 function forward(dt){owed+=dt*quick();const t=performance.now();while(owed>=s.dt){if(over()){owed=0;break}if(performance.now()-t>26){owed=min(owed,.9*s.dt);break}step();owed-=s.dt}}
 function tick(dt){if(!s)begin();++job;busy=false;goal=0;forward(clamp(dt,0,.05));picture();return !over()}
 /** Work ahead a little at a time, so that the page doesn't stop */
 function ahead(){goal=1;const mine=++job;busy=true;const go=()=>{if(mine!==job)return;if(root.hidden||$("View_meet").hidden){busy=false;return}const t=performance.now();while(!over()&&performance.now()-t<30)step();if(!over())setTimeout(go,0);else{goal=0;busy=false;draw()}};setTimeout(go,0)}

 // --- The picture ------------------------------------------------------------------------------------
 const glow=c=>{const e=document.createElement("canvas");e.width=e.height=64;const g=e.getContext("2d"),q=g.createRadialGradient(32,32,0,32,32,32);q.addColorStop(0,`rgba(${c},.95)`);q.addColorStop(.45,`rgba(${c},.38)`);q.addColorStop(1,`rgba(${c},0)`);g.fillStyle=q;g.fillRect(0,0,64,64);return e},GLOWS=[glow("80,205,255"),glow("255,120,200")];
 const sheet=document.createElement("canvas");
 /** The magnetic field that goes up or down through the plane in which they stand. Near a charge that is its own magnet. Further out it is light. */
 function light(g,v){
  const [nx,ny,nz]=s.size,k=nz/2-1;sheet.width=nx;sheet.height=ny;const q=sheet.getContext("2d"),d=q.createImageData(nx,ny);
  for(let x=0;x<nx;x++)for(let y=0;y<ny;y++){const i=(x*ny+y)*nz+k,b=s.turning(i,2),o=4*(y*nx+x),edge=clamp(min(x,y,nx-1-x,ny-1-y)/6,0,1),a=min(1,(abs(b)/.03)**.75)*.85*edge,c=b>0?[255,214,105]:[165,125,255];d.data[o]=c[0];d.data[o+1]=c[1];d.data[o+2]=c[2];d.data[o+3]=255*a}
  q.putImageData(d,0,0);const [hx,hy]=s.half,o=v.at([-hx-.5,-hy-.5,0]),x=v.at([hx+.5,-hy-.5,0]),y=v.at([-hx-.5,hy+.5,0]);g.save();g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.transform((x[0]-o[0])/nx,(x[1]-o[1])/nx,(y[0]-o[0])/ny,(y[1]-o[1])/ny,o[0],o[1]);g.drawImage(sheet,0,0);g.restore()
 }
 const SEEDS=Array.from({length:14},(_,i)=>{const z=1-(2*i+1)/14,r=sqrt(1-z*z),a=i*PI*(3-sqrt(5));return [r*cos(a),r*sin(a),z]});
 function follow(x,way){const p=[...x],path=[[...p]],F=[0,0,0];for(let i=0;i<110;i++){s.field(p,F);let l=hypot(...F);if(l<1e-7)break;const m=p.map((v,a)=>v+way*.4*F[a]/l);s.field(m,F);l=hypot(...F);if(l<1e-7)break;for(let a=0;a<3;a++)p[a]+=way*.8*F[a]/l;path.push([...p]);if(p.some((v,a)=>abs(v)>s.half[a]-3)||i>3&&places.some(c=>hypot(...c.map((v,a)=>v-p[a]))<(which==="small"?1.3:3.6)))break}return path}
 function lines(){if(abs(s.count-drawn.count)<4)return drawn.paths;return (drawn={count:s.count,paths:places.flatMap((x,i)=>SEEDS.map(d=>follow(d.map((v,a)=>(which==="small"?1.5:4.2)*v+x[a]),PAIRS[kind][i][0])))}).paths}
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
  g.globalCompositeOperation="lighter";const px=k*2.6;for(let i=0;i<s.sites;i++){const m=s.much(i)/most;if(m<.012)continue;const p=at(s.place(i)),t=4*i,{s:a,v:b}=s,n=a[t]*b[t+3]-a[t+3]*b[t]-a[t+1]*b[t+2]+a[t+2]*b[t+1];g.globalAlpha=min(1,.15*m**.75);g.drawImage(GLOWS[n<0?1:0],p[0]-px/2,p[1]-px/2,px,px)}g.globalAlpha=1;g.globalCompositeOperation="source-over";
  for(const [i,c] of places.entries()){
   const who=PAIRS[kind][i];items.push([at(c)[2],()=>ball(g,at(c),max(6,.5*k),who[0])]);
   for(const [r,t,n] of RINGS)for(let i=0;i<n;i++){const a=(i+(t<0?.5:0))/n*TAU,x=[cos(t)*cos(a),cos(t)*sin(a),sin(t)].map((q,j)=>q*r*wide+c[j]);if(x.some((q,j)=>abs(q)>s.half[j]-1))continue;const {way,much}=rod(x,who,c),l=.24*wide,p=at(x),A=at(x.map((q,j)=>q+l*way[j])),B=at(x.map((q,j)=>q-l*way[j])),f=clamp(much/most*9,.15,1);
    items.push([p[2],()=>{g.globalAlpha=f;g.lineCap="round";for(const [e,c_] of A[2]>B[2]?[[B,MINUS],[A,PLUS]]:[[A,PLUS],[B,MINUS]]){g.strokeStyle=g.fillStyle=c_;g.lineWidth=max(1.2,.12*k);g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(e[0],e[1]);g.stroke();g.beginPath();g.arc(e[0],e[1],max(1.6,.18*k),0,TAU);g.fill()}g.globalAlpha=1}])}
  }
  items.sort((a,b)=>a[0]-b[0]);for(const [,f] of items)f();strokes(g,v,paths,true)
 }

 function picture(){if(!s)first();if(!playing&&goal&&!busy)ahead();const [g,W,H]=fit($("MeetStage"));if(s.time>told)find();scene(g,W,H);words()}
 function draw(){picture();film.draw()}

 // --- What it says ------------------------------------------------------------------------------
 const percent=(v,d=0)=>num(100*v,d).replace("−0","0")+"%";
 function words(){
  const d=between(),left=trace.at(-1)[2],set=(lh,l,ls,rh,r,rs)=>{put("LeftHead",lh);put("Left",l);put("LeftSay",ls);put("RightHead",rh);put("Right",r);put("RightSay",rs)},start=trace[0][1],soon=s.time*s.m<4,since=(s.time-met)*s.m;
  set("They are",d===null?"together":num(d,1),d===null?"and their charges are gone":"units of length apart","Of their energy",percent(min(1,left)),"is still here");
  put("Say",kind==="apart"?(soon?"Two alike, side by side. The orange lines are their electric fields, and those keep out of each other’s way.":`They push each other apart, and go off faster and faster. ${d>1.5*start?"The further apart they are, the weaker the push gets.":""}`):
   !met?(soon?"A plus and a minus. The orange lines are their electric field, which runs from one to the other.":"They pull each other, harder the nearer they get."):
   kind==="vanish"?(since<6?"They have met. Plus and minus are gone, and so is the field between them.":left>.12?"What is left shakes itself to pieces. The rings that run out from it are light.":"Nearly all of it has gone off as waves."):
   since<6?"They have met. Plus and minus are gone, but the pairs in the middle go on turning.":"The two counts added up, and the rules never lose any of that. So a lump without a charge stays, and only a little goes off as waves.");
  graph()
 }
 function graph(){
  const [g,W,H]=fit($("MeetLine")),t1=max(12,trace.at(-1)[0]),gap=t1>120?50:t1>60?20:t1>25?10:5,top=max(1.05,...trace.map(q=>(q[1]??0)/trace[0][1])),a=axes(g,W,H,{x0:0,x1:t1,y0:0,y1:top,yt:[0,.5,1,1.5,2].filter(v=>v<=top),yf:v=>num(100*v,0)+"%",xt:Array.from({length:9},(_,i)=>i*gap).filter(v=>v<=t1),xf:v=>num(v,0),xl:"Units of time"});
  line(g,trace.map(q=>[a.x(q[0]),a.y(min(top,q[2]))]),css("--amber"),2.6);line(g,trace.filter(q=>q[1]!==null).map(q=>[a.x(q[0]),a.y(q[1]/trace[0][1])]),css("--sea"),2.6);$("MeetKey").innerHTML='<span style="color:var(--sea)">how far apart they are</span><span style="color:var(--amber)">how much of their energy is still here</span>'
 }
 const film={draw(){}};
 return {scene,step(){step()},begin(k,w,d){kind=k;which=w;far=d;begin()},s:()=>s,met:()=>met}
})();
