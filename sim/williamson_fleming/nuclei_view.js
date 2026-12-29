// --- Could protons be knots in the pairs? ---
const nucleiData=/*NUCLEI*/;
const nucleus=(()=>{
 const D=nucleiData,{Pairs}=NucleiWorld,TAU=2*Math.PI,{sin,cos,sqrt,min,max,abs,round,floor,hypot,atan2,PI}=Math,clamp=(v,a,b)=>max(a,min(b,v)),LEVEL=.11,LEAN=.42,LOOK=.6,SCALE=D.alone.scale,ONE=D.rest[`${D.set.grid}/1`],WIDE=D.set.wide;
 // How long we let things go on: steps while knots settle, units of time while they swing
 const KINDS={tie:{steps:900,size:3.1},four:{steps:2600,size:3.1},hit:{time:26,size:4},mirror:{time:14,size:3.3},turn:{time:40,size:2.3},shrink:{time:2.4,size:2.3}};
 let kind="tie",s=null,one=null,resting=0,step_=0,track=[],before=[],look=null,yaw=LOOK,tilt=LEAN,job=0,busy=false,goal=0,owed=0,seed=1,had=1,gone=false,shook=0,drawn="";
 const put=(k,t)=>{const e=$("Nuc"+k);if(e.textContent!==t)e.textContent=t},value=k=>+$("Nuc"+k).value,settling=()=>kind==="tie"||kind==="four";

 // --- What goes on ----------------------------------------------------------------------------------
 /** One knot at rest, that we make copies of */
 const ready=()=>{if(!one)one=new Pairs({wide:7.6}).tie(1);if(step_<170){one.rest(1);++step_;return step_>=170&&one.still()}return true};
 function begin(){++job;busy=false;owed=goal=0;if(track.length>12)before=track;track=[];resting=0;gone=false;shook=0;s=null;if(kind==="tie"){const n=value("Many");s=new Pairs({wide:WIDE[n]}).tie(n);note()}else if(step_>=170)lay()}
 /** Put copies of the one knot where they start */
 function lay(){
  if(kind==="four"){let k=seed*48271%2147483647;const roll=()=>{k=k*16807%2147483647;return k/2147483647};for(let i=0;i<5;i++)roll();s=new Pairs({wide:9.6});for(const c of [[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]])s.put(one,{at:c.map(v=>1.3*v),turn:TAU*roll(),about:[roll()-.5,roll()-.5,roll()-.5]})}
  else if(kind==="hit"){const v=value("Fast"),y=value("Miss")/2,turn=+$("NucTurned").value;s=new Pairs({wide:[11.6,10.4,7.2],soak:1.2}).put(one,{at:[-2.5,-y,0],speed:v}).put(one,{at:[2.5,y,0],turn:turn*PI/180,speed:-v})}
  else if(kind==="mirror")s=new Pairs({wide:[9.6,8.4,8.4],soak:1.4}).put(one,{at:[-1.2,0,0],speed:.2}).put(one,{at:[1.2,0,0],mirror:true,speed:-.2});
  else if(kind==="turn"){s=new Pairs({wide:10,soak:2}).put(one).turned(value("Rate"));had=s.spin()}
  else{s=new Pairs({wide:7.6}).put(one);s.bare=true}
  note()
 }
 /** What we follow in the graph */
 function note(){
  const t=s.time;if(settling()){track.push([resting,s.energy()/ONE.energy/many()]);return}
  if(kind==="turn"){track.push([t,s.spin()/had]);return}const q=s.dense();let S=0,x=0,y=0,z=0;const [a,b]=s.off;
  for(let n=0;n<s.bys;n++){const i=s.by[n],w=abs(q[i]);if(w<.02)continue;const u=(i/a)|0,v=((i-u*a)/b)|0;const X=(u-s.half[0])*s.h,Y=(v-s.half[1])*s.h;S+=w;x+=w*X*X;y+=w*Y*Y;z+=w*X*Y}
  const both=S*s.h**3/ONE.count;if(both<.12)gone=true;if(kind!=="hit"){track.push([t,both]);return}
  // Where the two are: as far out, on average, along the line on which they lie furthest apart
  const far=(x+y)/2+hypot((x-y)/2,z),way=atan2(2*z,x-y)/2,r=sqrt(max(0,far/S-.15));track.push([t,sqrt(x/S),sqrt(y/S),r*cos(way),r*sin(way)])
 }
 const many=()=>kind==="four"?4:value("Many");
 function step(){
  if(!s){if(ready())lay();return}
  if(settling()){s.rest(1);if(++resting%10===0)note();return}
  if(kind==="shrink"&&gone)return;s.swing();if(s.time-track.at(-1)[0]>(kind==="shrink"?.04:.25))note()
 }
 /** Have the knots come to rest? */
 const calmed=()=>settling()&&resting>150&&track.length>24&&abs(track.at(-1)[1]-track.at(-16)[1])<2e-5;
 const over=()=>!!s&&(settling()?calmed()||resting>=KINDS[kind].steps:s.time>=KINDS[kind].time||kind==="shrink"&&gone||kind==="hit"&&s.time>6&&max(track.at(-1)[1],track.at(-1)[2])>3.4),behind=()=>!s||(settling()?resting:s.time)<goal&&!over();
 function forward(dt){owed+=settling()?dt*150*value("Pace"):dt*({shrink:.25,turn:2.4}[kind]??1.8)*value("Pace");const t=performance.now();while(!over()&&(!s||(settling()?owed>=1:owed>=s.dt))){if(performance.now()-t>24){owed=min(owed,settling()?1:.1);break}const was=s;step();if(was)owed-=settling()?1:s.dt}}
 function tick(dt){if(!s&&!step_)begin();++job;busy=false;goal=0;forward(clamp(dt,0,.05));picture();return !over()}
 /** Work ahead a little at a time, so that the page doesn't stop. If the view is hidden, wait until it is drawn again. */
 function ahead(to){goal=to;const mine=++job;busy=true;const go=()=>{if(mine!==job)return;if(root.hidden||$("View_nuclei").hidden){busy=false;return}const t=performance.now();while(behind()&&performance.now()-t<30)step();if(behind())setTimeout(go,0);else{goal=0;busy=false;draw()}};setTimeout(go,0)}

 // --- The picture ------------------------------------------------------------------------------------
 let sheet=null;
 const hue=(x,y,z)=>{const a=atan2(y,x),l=.5+.32*z,c=(.5-abs(l-.5))*1.25*min(1,2.2*hypot(x,y)),f=k=>255*clamp(l+c*cos(a-k*TAU/3),0,1);return [f(0),f(1),f(2)]};
 /** The knots as a surface: where there are this many of them in one unit of space. We follow a ray into the picture for each dot. Its colour says which line the pairs there are turned about. */
 function solid(g,w,{turn,tip,size,W,H,fine=1}){
  const q=w.dense(),{p,n,h,half,off}=w,[a,b]=off,box=[[1e9,-1e9],[1e9,-1e9],[1e9,-1e9]];for(let k=0;k<w.bys;k++){const i=w.by[k];if(abs(q[i])<LEVEL*.35)continue;const x=(i/a)|0,r=i-x*a,y=(r/b)|0,z=r-y*b;[x,y,z].forEach((v,c)=>{if(v<box[c][0])box[c][0]=v;if(v>box[c][1])box[c][1]=v})}
  if(box[0][1]<box[0][0])return;for(const [c,m] of box.entries()){m[0]=max(1,m[0]-1);m[1]=min(n[c]-2,m[1]+1)}
  const X=round(clamp(W/2.2*fine,60,420)),Y=round(X*H/W),img=new ImageData(X,Y),scale=2*size/h/min(X,Y),R=[cos(turn),-sin(turn),0],U=[-sin(turn)*sin(tip),-cos(turn)*sin(tip),cos(tip)],d=[-sin(turn)*cos(tip),-cos(turn)*cos(tip),-sin(tip)],F=[-.35,-.45,.82];
  // The light comes from over the left shoulder of whoever looks
  const L=[0,1,2].map(c=>F[0]*R[c]-F[1]*U[c]-F[2]*d[c]),LL=hypot(...L),at=(x,y,z)=>{const i=x|0,j=y|0,k=z|0,u=x-i,v=y-j,t=z-k,o=i*a+j*b+k;return (1-u)*((1-v)*((1-t)*q[o]+t*q[o+1])+v*((1-t)*q[o+b]+t*q[o+b+1]))+u*((1-v)*((1-t)*q[o+a]+t*q[o+a+1])+v*((1-t)*q[o+a+b]+t*q[o+a+b+1]))};
  const line_=(x,y,z)=>{const i=x|0,j=y|0,k=z|0,u=x-i,v=y-j,t=z-k,T=[0,0,0];for(let c=0;c<8;c++){const w=(c&4?u:1-u)*(c&2?v:1-v)*(c&1?t:1-t),o=4*(i*a+j*b+k+(c&4?a:0)+(c&2?b:0)+(c&1));T[0]+=w*p[o+1];T[1]+=w*p[o+2];T[2]+=w*p[o+3]}return T};
  for(let j=0;j<Y;j++)for(let i=0;i<X;i++){
   const u=(i+.5-X/2)*scale,v=(Y/2-j-.5)*scale,o=[0,1,2].map(c=>half[c]+u*R[c]+v*U[c]);let t0=-1e9,t1=1e9;for(let c=0;c<3;c++){if(abs(d[c])<1e-6){if(o[c]<box[c][0]||o[c]>box[c][1])t1=-1e9;continue}const e=(box[c][0]-o[c])/d[c],f=(box[c][1]-o[c])/d[c];t0=max(t0,min(e,f));t1=min(t1,max(e,f))}if(t0>=t1)continue;
   const m=4*(j*X+i);let glow=0,t=t0+.01,hit=0;for(;t<t1-.01;t+=.8){const f=at(o[0]+t*d[0],o[1]+t*d[1],o[2]+t*d[2]),e=abs(f);glow+=e;if(e>LEVEL){hit=f>0?1:-1;break}}
   if(!hit){const f=min(1,glow*.62);if(f>.015){img.data[m]=110;img.data[m+1]=185;img.data[m+2]=255;img.data[m+3]=round(150*f*f)}continue}
   let lo=max(t0,t-.8),hi=t;for(let k=0;k<5;k++){const c=(lo+hi)/2;if(abs(at(o[0]+c*d[0],o[1]+c*d[1],o[2]+c*d[2]))>LEVEL)hi=c;else lo=c}
   const x=clamp(o[0]+hi*d[0],1.01,n[0]-2.02),y=clamp(o[1]+hi*d[1],1.01,n[1]-2.02),z=clamp(o[2]+hi*d[2],1.01,n[2]-2.02),e=.6,N=[at(x-e,y,z)-at(x+e,y,z),at(x,y-e,z)-at(x,y+e,z),at(x,y,z-e)-at(x,y,z+e)].map(c=>c*hit),l=hypot(...N)||1,lit=max(0,(N[0]*L[0]+N[1]*L[1]+N[2]*L[2])/l/LL),face=-(N[0]*d[0]+N[1]*d[1]+N[2]*d[2])/l,T=line_(x,y,z),r=hypot(...T)||1,C=hue(T[0]/r,T[1]/r,T[2]/r),sh=.26+.74*lit,sp=lit**22*105,rim=(1-clamp(face,0,1))**3*70;
   img.data[m]=min(255,C[0]*sh+sp+rim*.5);img.data[m+1]=min(255,C[1]*sh+sp+rim*.8);img.data[m+2]=min(255,C[2]*sh+sp+rim);img.data[m+3]=255
  }
  sheet??=document.createElement("canvas");if(sheet.width!==X||sheet.height!==Y){sheet.width=X;sheet.height=Y}sheet.getContext("2d").putImageData(img,0,0);g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(sheet,0,0,W,H)
 }
 const night=(g,W,H)=>{const q=g.createRadialGradient(W/2,H*.45,10,W/2,H*.5,W*.7);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H)};
 /** One pair, turned as its four numbers say, seen from the side: a rod with a plus and a minus end, and a short arm that shows how it is turned about the rod */
 function body(g,x,y,r,[w,a,b,c]){
  const arm=[2*(b*a-w*c),1-2*(a*a+c*c),2*(b*c+w*a)].map(v=>-v),rod=[2*(c*a+w*b),2*(c*b-w*a),1-2*(a*a+b*b)],flat=v=>[x+r*(v[0]*.92+v[1]*.28),y-r*(v[2]*.95-v[1]*.12+v[0]*.05)];
  const parts=[[rod,1,"#ff9e5c"],[rod,-1,"#5cb0ff"],[arm,.62,"#dfe9ef"]].map(([v,m,k])=>[flat(v.map(e=>e*m)),v[1]*m,k]).sort((p,q)=>q[1]-p[1]);
  for(const [q,depth,k] of parts){g.strokeStyle=k;g.lineWidth=r*(k==="#dfe9ef"?.16:.22)*(1-.15*depth);g.lineCap="round";g.beginPath();g.moveTo(x,y);g.lineTo(...q);g.stroke();if(k!=="#dfe9ef"){g.fillStyle=k;g.beginPath();g.arc(...q,r*.26*(1-.2*depth),0,TAU);g.fill()}}
 }
 /** The pairs on a line that goes through the middle of one knot from left to right */
 function row(){
  const [g,W,H]=fit($("NucRow"));night(g,W,H);const q=D.alone.line,R=2.8,m=W>560?29:15,r=min(H*.33,W/m*.7);
  for(let i=0;i<m;i++){const x=((i/(m-1))*2-1)*R,d=abs(x),k=min(q.length-2,q.findLastIndex(v=>v[0]<=d)),u=k<0?0:(d-q[k][0])/(q[k+1][0]-q[k][0]),f=(k<0?360:q[k][1]+u*(q[k+1][1]-q[k][1]))*PI/360*(x<0?-1:1);body(g,W*(.03+.94*i/(m-1)),H/2,r,[cos(f),sin(f),0,0])}
 }
 function bar(g,W,H,size){const one=min(W,H)/2/size/SCALE.fm;g.strokeStyle=g.fillStyle="rgba(214,230,240,.8)";g.lineWidth=2;g.beginPath();g.moveTo(18,H-20);g.lineTo(18+one,H-20);g.stroke();g.font="600 13px system-ui";g.textAlign="left";g.fillText("1 fm",18,H-28)}
 /** Where the two came from, and which way they went */
 function trail(g,W,H,size){const k=min(W,H)/2/size;for(const [i,q] of track.entries())for(const m of [-1,1]){const x=m*q[3],y=m*q[4];g.fillStyle=`rgba(255,226,170,${.12+.5*(i+1)/track.length})`;g.beginPath();g.arc(W/2+k*(x*cos(yaw)-y*sin(yaw)),H/2+k*(x*sin(yaw)+y*cos(yaw))*sin(tilt),2.3,0,TAU);g.fill()}}
 function scene(g,W,H,w,{turn=yaw,tip=tilt,size=3,fine=1}={}){solid(g,w,{turn,tip,size,W,H,fine})}
 function picture(){
  if(!s&&!step_)first();if(!playing&&goal&&!busy)ahead(goal);const [g,W,H]=fit($("NucStage"));night(g,W,H);const size=KINDS[kind].size;
  if(s&&kind==="hit")trail(g,W,H,size);if(s)scene(g,W,H,s,{size,fine:playing||busy||look?1:1.7});else if(one)scene(g,W,H,one,{size});bar(g,W,H,size);words()
 }
 function draw(){picture();row();charts()}

 // --- What it says ------------------------------------------------------------------------------
 const NAMES=[,"One knot is a ball. Its middle is the thickest part.","Two make a ring, with a hole on either side.","Three make a pyramid with four corners. There is a hole in each of its four sides.","Four make a cube. There is a hole in each of its six sides. Two protons and two neutrons, held together, are the nucleus of helium.","Five make a cage with eight holes.","Six make a cage with ten holes.","Seven make a cage with twelve holes and twenty corners.","Eight make a cage with fourteen holes."];
 const seconds=t=>num(t*SCALE.fm/.299792,0);
 function words(){
  const q=track.at(-1),n=many(),set=(l,ls,r,rs)=>{put("Left",l);put("LeftSay",ls);put("Right",r);put("RightSay",rs);put("RightHead",settling()?"They weigh":kind==="turn"?"It still has":"This has taken")};if(!s||!q){set("–","","–","");put("Say","First one knot comes to rest. Then we make copies of it.");return}
  if(settling())set(String(n),n===1?"knot":"knots",num(100*q[1],0)+"%",n===1?"of what one weighs at rest":`of what ${n} single ones weigh`);
  else{const both=kind==="hit"?2:kind==="turn"?1:q[1];set(kind==="mirror"||kind==="shrink"?gone?"0":num(both,1):String(both),kind==="mirror"?"knots, of both kinds":kind==="hit"||gone?"knots":"knot",kind==="turn"?num(100*q[1],0)+"%":seconds(s.time),kind==="turn"?"of its spin":"× 10⁻²⁴ seconds")}
  if(kind==="tie")put("Say",shook&&!calmed()?"We shook it. The pairs settle again.":resting<60?"The knot settles into the shape that costs least.":`${shook?"It is back as it was. ":""}${NAMES[n]}`);
  else if(kind==="four")put("Say",q[1]>.955?"Four single knots, each turned at random. They pull at each other, and turn to fit.":q[1]>.9202?"They are growing together, and settle into the shape that costs least.":"Without any help they have made a cube, with a hole in each side.");
  else if(kind==="hit"){const x=q[1],y=q[2],start=track[0],out=y>1.3*x&&y>start[2]+.6;put("Say",s.time<2?"Two knots run at each other.":out?"They have come out sideways, not along the way they went in. While they were together they made a ring, and in a ring nobody can tell which half was which.":x>1.4&&s.time>5&&track.some(v=>v[1]<x-.5)?"They have bounced off each other, and go back the way they came.":hypot(x,y)<1.1?"For a moment they are one.":value("Turned")?"One is turned half round. That way they pull at each other.":"Both are turned alike. That way they push each other off.")}
  else if(kind==="mirror")put("Say",gone?"Both are gone. All that is left are waves, which run out at up to light speed. Nothing else happened to the pairs: they are combed out again.":s.time<1.2?"A knot and its mirror image. In one the pairs are turned to the right, in the other to the left.":"The one undoes the other.");
  else if(kind==="turn"){const r=value("Rate"),slow=r<D.set.hold;put("Say",s.time<4?"The whole knot goes round. You can see it by the colours.":slow?`A pair by itself swings faster than the knot turns, so no wave gets away. It keeps its spin.${abs(r-SCALE.rate)<.03?" This is as fast as a proton’s spin needs.":""}`:`It was set turning faster than a pair swings by itself, so it gives off waves${q[1]<.97?" and loses some of its spin":""}.`)}
  else put("Say",gone?"It has slipped through between two pairs, and is gone.":"If a field costs nothing, a smaller knot is always cheaper. So it shrinks.");
  graph()
 }
 function graph(){
  const [g,W,H]=fit($("NucLine")),set=settling(),T=max(set?300:kind==="shrink"?1.2:12,track.at(-1)?.[0]??0),hitting=kind==="hit",a=axes(g,W,H,{x0:0,x1:T,y0:set?.85:0,y1:set?1.15:hitting?4:kind==="mirror"?2.2:1.2,yt:set?[.9,1,1.1]:hitting?[0,1,2,3]:kind==="mirror"?[0,1,2]:[0,.5,1],yf:v=>set||kind==="turn"?num(100*v,0)+"%":num(v,kind==="shrink"?1:0),xt:(set?[0,200,400,600,800,1000,1500,2000]:kind==="shrink"?[0,.5,1,1.5]:[0,5,10,15,20,30,40]).filter(v=>v<=T),xf:v=>num(v,kind==="shrink"?1:0),xl:set?"Steps":"Units of time"}),lay=(q,k,c,w)=>line(g,q.filter(p=>p[0]<=T).map(p=>[a.x(p[0]),a.y(clamp(p[k],set?.85:0,set?1.15:hitting?4:2.2))]),css(c),w);
  if(set)line(g,[[a.L,a.y(1)],[a.right,a.y(1)]],css("--sub"),1.2,[5,5]);if(hitting){lay(track,1,"--sea",2.6);lay(track,2,"--amber",2.6)}else lay(track,1,"--sea",2.6);
  $("NucKey").innerHTML=set?'<span style="color:var(--sea)">what they weigh</span><span>dashed: as many single ones</span>':hitting?'<span style="color:var(--sea)">how far apart along the way they came</span><span style="color:var(--amber)">how far apart sideways</span>':kind==="turn"?'<span style="color:var(--sea)">the spin that is left</span>':'<span style="color:var(--sea)">how many knots there are</span>'
 }
 /** What our long runs gave. These don't change while the picture moves. */
 function charts(){
  const M=SCALE.mev;
  {const [g,W,H]=fit($("NucPull")),a=axes(g,W,H,{x0:1.5,x1:6,y0:-30,y1:60,yt:[-20,0,20,40,60],yf:v=>num(v,0),xt:[2,3,4,5,6],xf:v=>num(v,0),xl:"How far apart, in fm"}),x=D.set.away.map(v=>v*SCALE.fm);line(g,[[a.L,a.y(0)],[a.right,a.y(0)]],css("--sub"),1.2);for(const [k,c,d] of [["same","--amber",[]],["along","--amber",[6,4]],["quarter","--lilac",[]],["across","--sea",[]]])line(g,D.pull[k].map((v,i)=>[a.x(x[i]),a.y(clamp(v*M,-30,60)),v*M]).filter((v,i,q)=>v[2]<60||q[i+1]?.[2]<60).map(v=>v.slice(0,2)).filter(v=>v[0]>=a.L),css(c),2.4,d)}
  {const [g,W,H]=fit($("NucSpun")),n=D.set.spun.time,a=axes(g,W,H,{x0:0,x1:n,y0:0,y1:1.1,yt:[0,.5,1],yf:v=>num(100*v,0)+"%",xt:[0,5,10,15],xf:v=>num(v,0),xl:"Units of time"});for(const [m,r] of D.set.spun.runs){const q=run(m,r).spin;line(g,q.map((v,t)=>[a.x(t),a.y(v/q[0])]),css(m?"--sea":"--amber"),m?1.4+r:2.4,m?r>1?[]:r>.5?[7,4]:[2,3]:[])}}
 }
 const run=(m,r)=>D.spun[Object.keys(D.spun).find(k=>k.split("/").every((v,i)=>+v===[m,r][i]))];

 // --- Controls ------------------------------------------------------------------------------------
 const BUTTONS={hit:"Hit",four:"Four",mirror:"Mirror",turn:"Spin",shrink:"Shrink"};
 function controls(){
  const n=value("Many"),v=value("Fast"),m=value("Miss"),r=value("Rate");put("ManyOut",n===1?"1 knot":`${n} knots`);put("FastOut",`${num(100*v,0)}% of light speed`);put("MissOut",m?`${num(m*SCALE.fm,1)} fm`:"head on");put("RateOut",`once in ${num(TAU/r,0)} units of time`);for(const k of ["Many","Fast","Miss","Rate"])$("Nuc"+k).setAttribute("aria-valuetext",$("Nuc"+k+"Out").textContent);
  for(const [k,on] of [["TieBar",kind==="tie"],["HitBar",kind==="hit"],["TurnBar",kind==="turn"]])$("Nuc"+k).hidden=!on;for(const [k,b] of Object.entries(BUTTONS))$("Nuc"+b+"Show").setAttribute("aria-pressed",String(k===kind));$("NucTieShow").setAttribute("aria-pressed",String(kind==="tie"))
 }
 const enough=()=>settling()?KINDS[kind].steps:kind==="hit"?19:kind==="mirror"?8:kind==="turn"?14:2.4;
 function first(){controls();begin();if(calm())ahead(enough())}
 const go=()=>{first();if(calm()&&playing)pause();draw();if(!playing&&!calm())toggle()};
 function see(k,q={}){if(k==="four"&&kind==="four")++seed;if(k!==kind)before=[];kind=k;yaw=LOOK;tilt=k==="hit"?.9:LEAN;for(const [i,v] of Object.entries(q))$("Nuc"+i).value=String(v);go()}
 function shake(){if(!s||kind!=="tie")return;++job;busy=false;s.shake(.45,++shook+value("Many"));resting=0;track=[];note();if(calm())ahead(enough());draw();if(!playing&&!calm())toggle()}
 const looks={tie:()=>see("tie"),cube:()=>see("tie",{Many:4}),hit:()=>see("hit",{Turned:180,Miss:0,Fast:.25}),four:()=>see("four"),mirror:()=>see("mirror"),turn:()=>see("turn",{Rate:.3}),shrink:()=>see("shrink")};
 function setup(){
  $("NucMany").oninput=controls;$("NucMany").onchange=()=>see("tie");for(const k of ["Fast","Miss"]){$("Nuc"+k).oninput=controls;$("Nuc"+k).onchange=()=>see("hit")}$("NucTurned").onchange=()=>see("hit");$("NucRate").oninput=controls;$("NucRate").onchange=()=>see("turn");$("NucAgain").onclick=()=>{if(kind==="four")++seed;go()};$("NucShake").onclick=shake;$("NucTieShow").onclick=looks.tie;for(const [k,b] of Object.entries(BUTTONS))$("Nuc"+b+"Show").onclick=looks[k];
  const c=$("NucStage");put("Size",num(SCALE.radius,2));put("Once",num(TAU/SCALE.rate,0));put("Swing",num(TAU/D.set.hold,0));put("Unit",num(SCALE.fm,2));c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);look=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};
  c.onpointermove=e=>{if(look?.[0]!==e.pointerId)return;yaw=look[3]-(e.clientX-look[1])*.008;tilt=clamp(look[4]+(e.clientY-look[2])*.006,-PI/2,PI/2);if(!playing)picture()};c.onpointerup=c.onpointercancel=c.onlostpointercapture=()=>{if(look){look=null;if(!playing)picture()}};
  c.onkeydown=e=>{const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(!d)return;e.preventDefault();yaw-=.1*d[0];tilt=clamp(tilt-.08*d[1],-PI/2,PI/2);picture()};controls();tables()
 }
 function tables(){
  const REAL=[,null,2.2246,8.482,28.296,27.56,31.994,39.245,56.5],E=n=>D.rest[`${D.set.fine[1]}/${n}`].energy,F=n=>D.rest[`${D.set.fine[2]}/${n}`].energy,[,b,c]=D.set.fine,limit=n=>F(n)+(F(n)-E(n))*c*c/(b*b-c*c),one=limit(1);
  for(let n=1;n<=8;n++)fill("NucRows",[String(n),["A ball","A ring","A pyramid","A cube","A cage","A cage","A cage","A cage"][n-1],n<2?"–":String(D.rest[`${D.set.grid}/${n}`].holes),n<2?"–":num(100*(1-limit(n)/n/one),1)+"%",REAL[n]?num(100*REAL[n]/n/D.set.proton,1)+"%":"–"])
 }
 function show(part){(looks[part]??looks.cube)()}
 return {draw,tick,start(){if(!s&&!step_)first()},setup,show,scene,Pairs}
})();
