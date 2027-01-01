// --- Turns of the pairs in full space ---
const wallData=/*WALL*/;
const walls=(()=>{
 const D=wallData,S=D.set,{ALPHA,twist,film,dial,steep,rung,held,flash,lined,own,full,price,weighs}=WallWorld,{min,max,abs,round,floor,hypot,sin,cos,exp,log10,sqrt,PI}=Math,TAU=2*PI,clamp=(v,a,b)=>max(a,min(b,v)),FAINT="#cfe0ea",GOLD="255,215,106",WARM="255,170,84",COLD="104,176,255",GB=v=>round(v).toLocaleString("en-GB");
 const el=k=>$("Wall"+k),put=(k,v)=>{const e=el(k);if(e.textContent!==v)e.textContent=v},value=k=>+el(k).value,pressed=(box,k)=>[...el(box).children].forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.k===String(k))));
 const night=(g,W,H)=>{const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H)},say=(g,t,x,y,align="center",size=12,color=FAINT)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=align;g.fillStyle=color;g.fillText(t,x,y)},dot=(g,x,y,r,color)=>{g.fillStyle=color;g.beginPath();g.arc(x,y,r,0,TAU);g.fill()};
 const glow=(g,x,y,r,rgb,much=1)=>{const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,`rgba(${rgb},${much})`);q.addColorStop(.4,`rgba(${rgb},${.5*much})`);q.addColorStop(1,`rgba(${rgb},0)`);dot(g,x,y,r,q)};
 const arrow=(g,p,q,color,w=2)=>{line(g,[p,q],color,w);const a=Math.atan2(q[1]-p[1],q[0]-p[0]),l=min(8,hypot(q[0]-p[0],q[1]-p[1])*.5);if(l>1.5){g.fillStyle=color;g.beginPath();g.moveTo(...q);for(const s of [-1,1])g.lineTo(q[0]-l*cos(a+s*.45),q[1]-l*sin(a+s*.45));g.fill()}};
 /** A camera that looks at the middle. Points come back with how near they are. */
 const camera=(W,H,scale,yaw,tilt,Y=H/2,far=40)=>{const a=cos(yaw),b=sin(yaw),c=cos(tilt),d=sin(tilt);return (x,y,z)=>{const u=b*x-a*y,k=1/(1+(u*c+z*d*.3)/far);return [W/2+(a*x+b*y)*scale*k,Y+(u*d-z*c)*scale*k,-u]}};
 const paint=items=>items.sort((p,q)=>p[0]-q[0]).forEach(q=>q[1]());
 const turnable=(id,view,draw)=>{const s=el(id),go=(a,b)=>{view.yaw=clamp(a,-1.45,1.45);view.tilt=clamp(b,-1.3,1.3);draw()};let from=null;
  s.onpointerdown=e=>{s.setPointerCapture(e.pointerId);from=[e.pointerId,e.clientX,e.clientY,view.yaw,view.tilt]};s.onpointermove=e=>{if(from?.[0]===e.pointerId)go(from[3]-(e.clientX-from[1])*.006,from[4]+(e.clientY-from[2])*.006)};s.onpointerup=s.onpointercancel=s.onlostpointercapture=()=>{from=null};
  s.onkeydown=e=>{const d={ArrowLeft:[1,0],ArrowRight:[-1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(d){e.preventDefault();go(view.yaw+.1*d[0],view.tilt+.08*d[1])}}};
 let clock=0;

 // --- Light through a wall ---------------------------------------------------------------------------------
 const LARGE=60,SPAN=9,WAVE=2.1,seeing={yaw:.52,tilt:.24};let turns=1;
 function see(g,W,H,{n=turns,thick=value("Thick"),real=el("Real").checked,view=seeing,t=clock,plain=false}={}){
  night(g,W,H);const at=camera(W,H,min(W/(2*SPAN*cos(view.yaw)+1),H/6.6),view.yaw,view.tilt,H*.52),half=thick*WAVE,items=[],part=x=>clamp((x+half)/(2*half),0,1),angle=n*(real?1:LARGE)*ALPHA,point=(x,s=1,way=angle*part(x))=>at(x,s*sin(way),s*cos(way));
  line(g,[at(-SPAN,0,0),at(SPAN,0,0)],"rgba(207,224,234,.35)",1);
  const M=9,R=1.75;for(let i=0;i<M;i++){
   const x=-half+2*half*i/(M-1),a=TAU*n*i/(M-1),c=[[1,1],[1,-1],[-1,-1],[-1,1]].map(([y,z])=>at(x,R*y,R*z)),m=at(x,0,0),tip=at(x,1.2*sin(a),1.2*cos(a)),end=at(x,-1.2*sin(a),-1.2*cos(a));
   items.push([m[2],()=>{g.fillStyle="rgba(95,212,198,.07)";g.strokeStyle="rgba(95,212,198,.35)";g.lineWidth=1;g.beginPath();c.forEach((q,k)=>k?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]));g.closePath();g.fill();g.stroke();line(g,[m,tip],`rgb(${WARM})`,2.2);line(g,[m,end],`rgb(${COLD})`,2.2);dot(g,tip[0],tip[1],3,`rgb(${WARM})`);dot(g,end[0],end[1],3,`rgb(${COLD})`)}])}
  const N=plain?120:200,size=x=>1.9*cos(TAU*x/WAVE-2.4*t)*min(1,(SPAN-abs(x))/1.6);let last=null;for(let i=0;i<=N;i++){const x=-SPAN+2*SPAN*i/N,p=at(x,0,0),q=point(x,size(x));if(last){const [a,b]=last;items.push([p[2]+.01,()=>{g.fillStyle=`rgba(${GOLD},.12)`;g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.lineTo(q[0],q[1]);g.lineTo(p[0],p[1]);g.fill();line(g,[b,q],`rgba(${GOLD},.95)`,plain?1.6:2.2)}])}last=[p,q]}
  paint(items);
  // How it swung before and how it swings behind the wall
  const x=SPAN*.8;if(n){line(g,[at(x,0,2.6),at(x,0,-2.6)],"rgba(255,255,255,.75)",1.6,[4,4]);line(g,[point(x,2.6),point(x,-2.6)],`rgb(${GOLD})`,2.4)}
  if(plain)return;g.fillStyle="rgba(5,14,24,.6)";g.fillRect(6,6,W<520?168:206,40);line(g,[[12,17],[22,17]],"rgba(255,255,255,.8)",1.6,[3,3]);say(g,"how it swung before",28,21,"left",11);line(g,[[12,34],[22,34]],`rgb(${GOLD})`,2.6);say(g,real||!n?"how it swings now":W<520?`now, drawn ${LARGE} × larger`:`how it swings now, ${LARGE} × larger`,28,38,"left",11)
 }
 const degrees=v=>num(v*180/PI,v*180/PI<.095?3:2)+"°";
 function seeWords(){
  const n=turns,a=twist(n);pressed("Turns",n);put("ThickOut",num(2*value("Thick"),1)+" waves");put("Twist",n?degrees(a):"nothing");put("TwistNote",n?`${num(1000*a,2)} thousandths of a radian`:"it swings as before");
  put("SeeSay",n?`Light comes in from the left and swings up and down. The dials of the pairs turn ${n===.5?"half round":n===1?"once round":"round twice"} on the way through the wall, and the light comes out with its swing twisted by ${degrees(a)}. It doesn’t matter how thick the wall is, or what colour the light has. Only the turns count.`:"All dials point the same way, so the light goes through as if there were nothing. From inside you couldn’t tell which way they point.")
 }
 function readPlot(){
  const r=S.read,rows=[["a whole turn, from the strength of a charge",1000*twist(1),1000/r.strength],["half a turn, on its base",1000*film(.5,r.index),r.half]],[g,W,H]=fit(el("Read")),a=axes(g,W,H,{x0:-.55,x1:1.55,y0:0,y1:9,yt:[0,2,4,6,8],yf:v=>num(v,0),xt:[],xf:()=>"",xl:""}),w=min(44,(a.x(1)-a.x(0))*.2);
  g.textAlign="center";rows.forEach(([name,ours,read],i)=>{const x=a.x(i);for(const [k,v,color] of [[-1,ours,"--sea"],[1,read,"--amber"]]){g.fillStyle=css(color);g.fillRect(x+(k<0?-w-2:2),a.y(v),w,a.bottom-a.y(v));g.fillStyle=css("--ink");g.font="600 11px system-ui,sans-serif";g.fillText(num(v,k<0||!i?2:1),x+k*(w/2+2),a.y(v)-5)}g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";const [p,q]=name.split(", ");g.fillText(p,x,a.bottom+14);g.fillText(q,x,a.bottom+27)});
  g.textAlign="left";g.fillStyle=css("--sub");g.fillText("twist, in thousandths of a radian",a.L+6,a.T+10);g.textAlign="right";g.fillStyle=css("--sea");g.fillText("our sum",a.right-4,a.T+10);g.fillStyle=css("--amber");g.fillText("read",a.right-4,a.T+24)
 }
 function seeDraw(){const [g,W,H]=fit(el("See"));see(g,W,H)}
 function pick(n){turns=+n;seeDraw();seeWords()}

 // --- Lines of a magnet through it -------------------------------------------------------------------------
 const SPOTS=(()=>{const q=[];for(let i=-2;i<=2;i++)for(let j=-2;j<=2;j++)if(abs(i+j)<=2)q.push([i+j/2,j*sqrt(3)/2]);return q.sort((a,b)=>hypot(...a)-hypot(...b)||Math.atan2(a[1],a[0])-Math.atan2(b[1],b[0]))})(),LONG=5.4,holding={yaw:.6,tilt:.3};let back=false;
 function magnet(g,W,H,{lines=value("Lines"),wide=value("Wide"),view=holding,other=back,t=clock,plain=false,Y=H/2}={}){
  if(!plain)night(g,W,H);const at=camera(W,H,min(W/(2*LONG*cos(view.yaw)+3.2*sin(abs(view.yaw))+1),H/(plain?5.2:6.2)),view.yaw,view.tilt,Y),items=[],full=held(D,wide).charge,rgb=other?WARM:COLD,n=plain?11:W<520?13:17,room=1.28;
  const spots=lines?SPOTS.slice(0,lines):[[0,0]];
  spots.forEach(([a,b],k)=>{const y=a*room,z=b*room;
   if(lines){items.push([at(0,y,z)[2]-.5,()=>line(g,[at(-LONG,y,z),at(LONG,y,z)],`rgba(${GOLD},.55)`,1.4)]);for(let i=0;i<4;i++){const x=((i*LONG/2+t*1.1+k*.37)%(2*LONG))-LONG,p=at(x,y,z);items.push([p[2],()=>dot(g,p[0],p[1],1.9,`rgba(${GOLD},.9)`)])}}
   for(let i=0;i<n;i++){const x=-LONG*.93+2*LONG*.93*i/(n-1),f=(other?-1:1)*dial(x,wide),m=at(x,y,z),p=at(x,y+.42*sin(f),z+.42*cos(f)),q=at(x,y-.42*sin(f),z-.42*cos(f)),bright=clamp(.62+.06*m[2],.3,1)*(lines>7?.75:1);items.push([m[2],()=>{line(g,[m,p],`rgba(${WARM},${bright})`,1.7);line(g,[m,q],`rgba(${COLD},${bright})`,1.7)}])}
   if(lines&&full){const near=hypot(at(0,y,z+.5)[0]-at(0,y,z)[0],at(0,y,z+.5)[1]-at(0,y,z)[1]);for(let i=-4;i<=4;i++){const x=.42*wide*i,m=at(x,y,z),much=1/Math.cosh(x/wide);if(abs(x)<LONG)items.push([m[2]+.2,()=>glow(g,m[0],m[1],near*(.7+.75*much),rgb,min(.85,(.25+.6*much**2)*(wide<1?.75:1))*(.93+.07*sin(2*t+k)))])}}});
  paint(items);if(plain)return;g.fillStyle="rgba(5,14,24,.6)";g.fillRect(6,6,150,40);line(g,[[12,17],[22,17]],`rgb(${GOLD})`,2);say(g,"line of the magnet",28,21,"left",11);dot(g,17,34,5,`rgb(${rgb})`);say(g,other?"positron":"electron",28,38,"left",11);const p=at(-S.pm/S.pm/2,0,-2.95),q=at(.5,0,-2.95);line(g,[p,q],FAINT,2);say(g,"0.39 pm",(p[0]+q[0])/2,p[1]+15,"center",11)
 }
 function magnetWords(){
  const n=value("Lines"),w=value("Wide"),{charge}=held(D,w),many=n*charge,kind=back?"positron":"electron";put("LinesOut",n?String(n):"none");put("WideOut",num(w*S.pm,2)+" pm");put("Held",many?`${many} ${kind}${many>1?"s":""}`:"nothing");put("HeldNote",many?"and never a part of one":n?"the turn is too sharp":"without a magnet");put("Each",!n?"–":charge?"1":"none");put("EachNote",!n?"there is no line":charge?"counted in Dirac’s sea: "+num(D.rungs[0][2],4):"counted in Dirac’s sea");
  put("MagnetSay",!n?"Without a magnet, the turn alone holds nothing. All waves come in twos then, one above zero and one below.":!charge?"The dials turn so sharply that no wave can follow. The lowest rung stays above zero in the wall, so nothing gathers there. Make the wall wider.":`On each line of the magnet, the waves see just one row of pairs. The dials go round once, and that pulls one wave ${back?"up out of":"down into"} the sea. So each line holds exactly one ${kind}. More lines hold more, but always whole ones.`)
 }
 function rungPlot(){
  const n=value("Lines"),w=value("Wide"),slope=(back?1:-1)*steep(0,w),b=.28*n,[g,W,H]=fit(el("Rungs")),a=axes(g,W,H,{x0:-3,x1:3,y0:-4.4,y1:5.6,yt:[-4,-2,0,2,4],yf:v=>num(v,0).replace("-","−"),xt:[-2,0,2],xf:v=>num(v,0).replace("-","−"),xl:"Push along the field"}),xs=Array.from({length:61},(_,i)=>-3+i*.1),draw=(level,k,color,width,at=slope,dash)=>{let on=[];const flush=()=>{if(on.length>1)line(g,on,color,width,dash);on=[]};for(const x of xs){const v=rung(level,x,b,at)[k];if(abs(v)<4.4)on.push([a.x(x),a.y(v)]);else flush()}flush()};
  line(g,[[a.L,a.y(0)],[a.right,a.y(0)]],css("--sub"),1.2,[4,4]);if(n)for(const l of [3,2,1])for(const k of [0,1,2,3])draw(l,k,css("--lilac"),1.4);else for(const k of [0,1,2,3])draw(1,k,css(k>1?"--amber":"--sea"),2.4);if(n)for(const k of [0,1]){draw(0,k,css("--sub"),1.3,0,[3,3]);draw(0,k,css(k?"--amber":"--sea"),3)}
  g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="left";g.fillText("energy, in electron weights",a.L+6,a.T+10);g.textAlign="right";g.fillText("in the middle of the wall",a.right-4,a.T+10)
 }
 function magnetDraw(){const [g,W,H]=fit(el("Magnet"));magnet(g,W,H)}
 function magnetAll(){magnetDraw();magnetWords();rungPlot()}

 // --- Two flashes that meet --------------------------------------------------------------------------------
 const LAP=9,shape=s=>exp(-((s/1.5)**2))*cos(2.6*s),FAR=5.2;
 /** How far the dial at x has turned by the time t: added up over all that has gone by */
 function turned(x,t,angle){const steps=90,h=(t+FAR)/steps;let sum=0;if(h<=0)return 0;for(let i=0;i<steps;i++){const s=-FAR+(i+.5)*h;sum+=shape(x-s)*shape(x+s)}return 2*sin(angle)*sum*h}
 function meetDraw(t=(clock%LAP)*1.3-FAR){
  const [g,W,H]=fit(el("Meet")),angle=value("Cross")*PI/180;night(g,W,H);const at=camera(W,H,min(W/12.6,H/5.4),.5,.32,H*.46,60),items=[],n=W<520?44:72;line(g,[at(-6,0,0),at(6,0,0)],"rgba(207,224,234,.35)",1);
  const one=flash([1,0,0],[0,0,1]),two=flash([-1,0,0],[0,sin(angle),cos(angle)]);for(let i=0;i<=n;i++){const x=-6+12*i/n,f=1.12*shape(x-t),h=1.12*shape(x+t),m=at(x,0,0);for(const [k,rgb] of [[0,COLD],[1,WARM]]){const v=[0,1,2].map(j=>one[k][j]*f+two[k][j]*h),q=at(x+v[0],v[1],v[2]);if(hypot(...v)>.04)items.push([(m[2]+q[2])/2,()=>line(g,[m,q],`rgba(${rgb},.85)`,1.8)])}}
  paint(items);const y=H-30;const r=W<520?7:11;for(let i=0;i<11;i++){const x=-3+.6*i,X=at(x,0,0)[0],a=1.05*turned(x,t,angle);g.strokeStyle="rgba(207,224,234,.45)";g.lineWidth=1.2;g.beginPath();g.arc(X,y,r,0,TAU);g.stroke();arrow(g,[X-.72*r*sin(a),y+.72*r*cos(a)],[X+.82*r*sin(a),y-.82*r*cos(a)],"#7dffb0",W<520?1.5:2)}
  g.fillStyle="rgba(5,14,24,.6)";g.fillRect(6,6,126,57);line(g,[[12,17],[22,17]],`rgb(${COLD})`,2.6);say(g,"electric field",28,21,"left",11);line(g,[[12,34],[22,34]],`rgb(${WARM})`,2.6);say(g,"magnetic field",28,38,"left",11);line(g,[[12,51],[22,51]],"#7dffb0",2.6);say(g,"dials, far enlarged",28,55,"left",10)
 }
 function meetWords(){const v=value("Cross"),s=sin(v*PI/180),much=abs(lined(flash([1,0,0],[0,0,1]),flash([-1,0,0],[0,s,cos(v*PI/180)])))/2;put("CrossOut",v+"°");put("MeetSay",much<.02?"Both flashes swing along the same line. Even where they meet, their electric and magnetic fields stay square to each other, and no dial turns. They run through each other and nothing is left behind.":much>.98?"The two flashes swing crosswise. Where they meet, the electric field of one lies along the magnetic field of the other, and the dials turn. This is as much as they can do. Half a wave further on they turn the other way, so together they don’t go round.":`Where they meet, the dials turn, but only ${num(100*much,0)}% as far as if they swung crosswise.`)}
 function pionPlot(){const [value,error]=S.read.pion,[g,W,H]=fit(el("Pion")),a=axes(g,W,H,{x0:-.6,x1:1.6,y0:0,y1:10,yt:[0,2,4,6,8],yf:v=>num(v,0)+" eV",xt:[0,1],xf:i=>["our sum","read"][i],xl:""}),w=min(64,(a.x(1)-a.x(0))*.42);[[D.pion,"--sea"],[value,"--amber"]].forEach(([v,c],i)=>{const x=a.x(i);g.fillStyle=css(c);g.fillRect(x-w/2,a.y(v),w,a.bottom-a.y(v));g.fillStyle=css("--ink");g.font="600 12px system-ui,sans-serif";g.textAlign="center";g.fillText(i?`${num(v,2)} ± ${num(error,2)}`:num(v,2),x,a.y(v+(i?error:0))-7)});line(g,[[a.x(1),a.y(value-error)],[a.x(1),a.y(value+error)]],css("--ink"),1.8);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="left";g.fillText("how fast a pion becomes two flashes",a.L+6,a.T+10)}

 // --- A ring -----------------------------------------------------------------------------------------------
 const ringing={yaw:.35,tilt:.62},size=()=>10**value("Size")/S.pm,thin=()=>10**value("Thin");
 function ring(g,W,H,{view=ringing,slim=thin(),t=clock,plain=false,Y=H/2}={}){
  if(!plain)night(g,W,H);const at=camera(W,H,min(W/9.4,H/6.2),view.yaw,view.tilt,Y,30),R=1.75,items=[],spin=.25*t;
  // Lines of its own magnet go up through the hole and come back outside
  for(let k=0;k<12;k++){const b=TAU*k/12+.13;for(const e of [.42,.85,1.5]){const p=[];for(let i=0;i<=48;i++){const s=TAU*i/48,q=Math.cosh(e)-cos(s),r=R*Math.sinh(e)/q,z=R*sin(s)/q;p.push(r<5.2&&abs(z)<3.1?at(r*cos(b),r*sin(b),z):null)}for(let i=0;i<48;i++)if(p[i]&&p[i+1]){const [m,n]=[p[i],p[i+1]];items.push([(m[2]+n[2])/2,()=>line(g,[m,n],`rgba(${GOLD},${clamp(.2+.05*m[2],.07,.42)})`,1.1)])}}}
  // The dials go round once round the line
  const many=W<520?14:20;for(let k=0;k<many;k++){const b=TAU*k/many+spin*.2;for(let j=0;j<6;j++){const a=TAU*j/6,r=.42,y=R+r*cos(a),z=r*sin(a),l=.21,m=at(y*cos(b),y*sin(b),z),p=at((y+l*cos(a))*cos(b),(y+l*cos(a))*sin(b),z+l*sin(a)),q=at((y-l*cos(a))*cos(b),(y-l*cos(a))*sin(b),z-l*sin(a)),bright=clamp(.62+.1*m[2],.2,1);items.push([m[2],()=>{line(g,[m,p],`rgba(${WARM},${bright})`,1.8);line(g,[m,q],`rgba(${COLD},${bright})`,1.8)}])}}
  const w=clamp(20*slim,1.4,7);for(let i=0;i<72;i++){const [a,b]=[i,i+1].map(q=>at(R*cos(TAU*q/72),R*sin(TAU*q/72),0));items.push([(a[2]+b[2])/2,()=>line(g,[a,b],"rgba(125,255,176,.95)",w)])}
  paint(items);if(plain)return;g.fillStyle="rgba(5,14,24,.6)";g.fillRect(6,6,W<520?150:186,57);line(g,[[12,17],[22,17]],"#7dffb0",2.6);say(g,"the ring",28,21,"left",11);line(g,[[12,34],[17,34]],`rgb(${WARM})`,2.6);line(g,[[17,34],[22,34]],`rgb(${COLD})`,2.6);say(g,W<520?"dials, once round":"dials, once round the line",28,38,"left",11);line(g,[[12,51],[22,51]],`rgb(${GOLD})`,2);say(g,"its magnet",28,55,"left",11)
 }
 const weigh=v=>v>=9.95?GB(Number(v.toPrecision(2))):num(v,v<.095?3:v<.95?2:1),pm=v=>{const p=v*S.pm;return p>=9.95?num(p,0)+" pm":p>=.995?num(p,1)+" pm":p>=.0995?num(p,2)+" pm":num(1000*p,p<.00995?1:0)+" fm"},slimness=v=>v>=.0095?num(100*v,0)+"% of that":v>=.00095?num(100*v,1)+"% of that":`1/${GB(Number((1/v).toPrecision(1)))} of that`;
 function ringWords(){
  const r=size(),s=thin(),mine=own(r,s),cost=price(r,s),like=abs(r/.5-1)<.03,lines=mine<.095?`1/${GB(Number((1/mine).toPrecision(2)))}`:num(mine,mine<9.95?mine<.95?2:1:0);put("SizeOut",pm(r));put("ThinOut",slimness(s));put("Own",lines);put("OwnNote",mine<.995?"of a line":mine<1.05?"line":"lines");put("Pay",weigh(cost)+(cost<1.005&&cost>.995?" electron":" electrons"));put("PayNote",`of weight, through ${like?"Williamson’s ring":"this ring"}`);
  put("RingSay",mine>.95?`In a ring as small as this, a magnet as strong as an electron’s does have a whole line. But the field of one line would weigh ${weigh(cost)} times as much as the whole electron. So that can’t be it.`:cost>1?`${like?"This is as large as Williamson’s loop. ":""}To hold a charge, one whole line would have to go through the ring. The electron’s own magnet has only ${lines} of one. And the field of a whole line would weigh ${weigh(cost)} times as much as the whole electron. So that can’t be it.`:`A ring this large could pay for a whole line. But an electron’s own magnet has only ${lines} of one there. And when it is hit, a real electron looks like a point, not like a ring of ${pm(r)}.`)
 }
 function pricePlot(){
  const s=thin(),r=size(),[g,W,H]=fit(el("Price")),a=axes(g,W,H,{x0:-3.5,x1:2.5,y0:-2,y1:6.4,yt:[-2,0,2,4,6],yf:v=>v<0?"1/100":v>3?"10"+"⁰¹²³⁴⁵⁶"[v]:GB(10**v),xt:[-3,-2,-1,0,1,2],xf:v=>v<-1?num(10**(v+3),0)+" fm":num(10**v,v<0?1:0)+" pm",xl:"Radius of the ring"}),at=q=>log10(price(10**q/S.pm,s)),b=log10(.5*S.pm);
  line(g,[[a.L,a.y(0)],[a.right,a.y(0)]],css("--sub"),1.4,[4,4]);line(g,[[a.x(b),a.T],[a.x(b),a.bottom]],css("--line"),1.4,[4,4]);line(g,[[a.x(-3.5),a.y(at(-3.5))],[a.x(2.5),a.y(at(2.5))]],css("--sea"),2.8);dot(g,a.x(log10(r*S.pm)),a.y(log10(price(r,s))),6.5,css("--amber"));
  g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="left";g.fillText("one line weighs, in electrons",a.x(b)+7,a.T+10);const f=a.x(log10(full(s)*S.pm));dot(g,f,a.y(log10(price(full(s),s))),4.5,css("--lilac"));g.fillText("its own magnet has one",f+9,a.y(log10(price(full(s),s)))-3);g.fillStyle=css("--sub");g.fillText("a whole electron",a.L+6,a.y(0)-6);g.fillText("Williamson’s loop",a.x(b)+7,a.bottom-7)
 }
 function ringDraw(){const [g,W,H]=fit(el("Ring"));ring(g,W,H)}
 function ringAll(){ringDraw();ringWords();pricePlot()}
 // --- Pairs that tip each other over in a magnet --------------------------------------------------------------
 let chosen="all";const ALLOWED=["electrons","light","all","both"],COLORS={electrons:"--blue",light:"--lilac",all:"--sea",both:"--amber"},SMALL="⁰¹²³⁴⁵⁶⁷⁸⁹",power=n=>"10"+(n<0?"⁻":"")+[...String(abs(n))].map(q=>SMALL[+q]).join(""),apart=()=>S.finest*10**value("Apart");
 /** An energy in eV, given as a power of ten */
 const volts=q=>{const v=10**q;if(q>=12||q<-1){let n=floor(q),m=10**(q-n);if(m>=9.95){m/=10;n++}return `${num(m,1)} × ${power(n)} eV`}const [k,unit]=q>=9?[1e9,"GeV"]:q>=6?[1e6,"MeV"]:[1,"eV"];return (v/k>=99.5?GB(Number((v/k).toPrecision(2))):num(v/k,v/k<9.95?1:0))+" "+unit};
 function tipWords(){
  const x=value("Apart"),hidden=el("Hide").checked,{weight,over}=weighs(D.tip[chosen],apart(),hidden),off=weight-log10(S.electron),times=10**x,many=v=>GB(Number(v.toPrecision(2))),far=abs(off)<2.9?`${many(10**abs(off))} times`:`${power(round(abs(off)))} times`;
  put("ApartOut",x<.005?"Planck’s length":times<9995?`${times<9.95?num(times,1):many(times)} × Planck’s`:(()=>{const q=log10(1.616255e-35)+x,n=floor(q);return `${num(10**(q-n),1)} × ${power(n)} m`})());put("Gets",volts(weight));put("Pull",`1/${num(over,0)}`);
  put("TipSay",!hidden?`If no pairs lined up round it, a charge would pull just as well from far off. Then the pairs would tip each other over much too easily, and an electron would weigh ${far} too much.`:abs(off)<.12?"This would be right. But we only chose a distance that fits. If it were a tenth larger, the weight would come out a third smaller.":off>0?`Fleming expects a second family of pairs, with protons in it. With them, charges pull ${num(1/ALPHA/over,0)} times as hard here as from far off. That makes an electron ${far} too heavy. If the lines are a bit further apart, it fits.`:chosen==="both"?`Even with Fleming’s proton family, an electron would be ${far} too light here. The lines have to be closer.`:`Any pull tips the pairs here, however weak. But pairs line up round each charge too, and that hides it from further off. What is left makes an electron ${far} too light${x<.005?", even where the lines are as close as Planck’s length":""}.`)
 }
 function tipPlot(){
  const [g,W,H]=fit(el("Tip")),hidden=el("Hide").checked,top=hidden?12:24,low=hidden?-13:-1,a=axes(g,W,H,{x0:0,x1:8,y0:low,y1:top+2,yt:hidden?[-12,-6,0,6,12]:[0,6,12,18,24],yf:v=>({"0":"1 eV","6":"1 MeV"})[v]??power(v),xt:W<420?[0,2,4,6,8]:[0,1,2,3,4,5,6,7,8],xf:v=>v?v===1?"10":v===2?"100":power(v):"1",xl:"How far apart the lines are, next to Planck’s length"}),real=log10(S.electron);
  line(g,[[a.L,a.y(real)],[a.right,a.y(real)]],css("--sub"),1.4,[4,4]);g.font="600 11px system-ui,sans-serif";g.textAlign="right";g.fillStyle=css("--sub");g.fillText("a real electron",a.right-4,a.y(real)-6);g.textAlign="left";g.fillText("an electron would weigh, in eV",a.L+6,a.T+8);
  g.save();g.beginPath();g.rect(a.L,a.T,a.right-a.L,a.bottom-a.T);g.clip();for(const k of [...ALLOWED.filter(q=>q!==chosen),chosen]){const pts=Array.from({length:81},(_,i)=>[a.x(i/10),a.y(weighs(D.tip[k],S.finest*10**(i/10),hidden).weight)]);g.globalAlpha=k===chosen?1:.45;line(g,pts,css(COLORS[k]),k===chosen?3.2:1.8)}g.globalAlpha=1;g.restore();
  const v=weighs(D.tip[chosen],apart(),hidden).weight;if(v>low&&v<top+2)dot(g,a.x(value("Apart")),a.y(v),6.5,css(COLORS[chosen]))
 }
 function tipAll(){pressed("Set",chosen);tipWords();tipPlot()}
 function numbers(){
  const link=(u,t)=>`<a href="${u}" target="_blank" rel="noopener">${t}</a>`;
  el("Numbers").innerHTML=`Where the dials have the slope θ′, light meets a push of α/π · θ′, with the other sign for light that turns the other way, and so its swing is twisted by α for each 2π. We also sent light through walls of four thicknesses, step by step, and got the same to one part in 10,000. The sea in the magnet was counted on a ring of 30 ħ/mc, with fast waves left out more and more. The film from Japan lies on a base that slows light 3.46 times, so half a turn makes only 1.64 thousandths of a radian there. The one from Baltimore stood in a magnet, with 5 or 7 whole turns’ worth, and that has been taken out. The pion’s weight is 135.0 MeV, and 92.3 MeV is the number that says how fast a charged pion falls apart. Rings: the field of a thin wire, after Maxwell. An electron’s magnet is that of one charge which goes round at light speed on a circle of ${num(S.pm,3)} pm. In a smaller ring it takes more current to make the same magnet, and then more lines go through. For the last part we follow the wave of one pair out from its middle on the lowest rung, and let the pairs there line up round a charge, <a href="https://arxiv.org/abs/hep-ph/9908320" target="_blank" rel="noopener">as others showed</a>. How strong a charge is comes from <a href="#ball/strength/all">our own sum</a>. Where charges are strong, at the left of the last curve, such a sum is only rough. More on films: ${link("https://arxiv.org/abs/1603.05482","Würzburg and Vienna")} read a twist of 1/137 as well.`
 }

 // --- Hands on ---------------------------------------------------------------------------------------------
 const visible=e=>{const r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.width>0},STAGES=[["See",()=>seeDraw()],["Magnet",()=>magnetDraw()],["Meet",()=>meetDraw()],["Ring",()=>ringDraw()]];
 const go=()=>{if(!calm()&&!playing)toggle()};
 function setup(){
  numbers();for(const b of el("Turns").children)b.onclick=()=>pick(b.dataset.k);el("Real").onchange=seeDraw;el("Back").onclick=()=>{back=!back;magnetAll()};
  const soon=f=>{let due=0;return ()=>{cancelAnimationFrame(due);due=requestAnimationFrame(f)}};el("Thick").oninput=soon(()=>{seeDraw();seeWords()});el("Lines").oninput=el("Wide").oninput=soon(magnetAll);el("Cross").oninput=soon(()=>{meetDraw();meetWords()});el("Size").oninput=el("Thin").oninput=soon(ringAll);el("Apart").oninput=soon(tipAll);el("Hide").onchange=tipAll;for(const b of el("Set").children)b.onclick=()=>{chosen=b.dataset.k;tipAll()};
  turnable("See",seeing,seeDraw);turnable("Magnet",holding,magnetDraw);turnable("Ring",ringing,ringDraw);
  const wake=new IntersectionObserver(q=>{if(playing||halted||calm()||!active&&root.hidden||!q.some(e=>e.isIntersecting))return;toggle()});for(const [k] of STAGES)wake.observe(el(k))
 }
 function tick(dt){const on=STAGES.filter(([k])=>visible(el(k)));if(!on.length)return false;clock+=dt;for(const [,f] of on)f();return true}
 function show(part){
  if(part==="turn"){pick(1);el("See").scrollIntoView({block:"center"});go()}
  const at={read:"Read",magnet:"Magnet",meet:"Meet",ring:"Ring",tip:"Tip",protons:"Tip"}[part];if(at==="Tip"){chosen=part==="tip"?"all":"both";el("Apart").value=part==="tip"?0:1;el("Hide").checked=true;tipAll()}if(at){el(at).scrollIntoView({block:"center"});if(at!=="Read"&&at!=="Tip")go()}
 }
 function card(g,W,H,s){magnet(g,W,H,{lines:7,wide:1.6,view:{yaw:.55+.12*sin(.3*s),tilt:.3},other:false,t:s,plain:true,Y:H*.47})}
 return {data:D,card,draw(){pick(turns);readPlot();magnetAll();clock=clock||FAR/1.3;meetDraw();meetWords();pionPlot();ringAll();tipAll()},tick,setup,show}
})();
