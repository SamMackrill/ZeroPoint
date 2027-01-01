// --- Two electrons that change places ---
const swapData=/*SWAP*/;
const swaps=(()=>{
 const D=swapData,S=D.set,{Row,MANY,Cloud,wave,both,nearer,across}=SwapWorld,{min,max,abs,round,hypot,sin,cos,sqrt,PI}=Math,TAU=2*PI,NM=.0529177,clamp=(v,a,b)=>max(a,min(b,v)),FAINT="#cfe0ea",WARM="255,170,84",COLD="104,176,255",GOLD="255,215,106";
 const el=k=>$("Swap"+k),put=(k,v)=>{const e=el(k);if(e.textContent!==v)e.textContent=v},value=k=>+el(k).value,pressed=(box,k)=>[...el(box).children].forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.k===String(k))));
 const night=(g,W,H)=>{const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H)},say=(g,t,x,y,align="center",size=12,color=FAINT)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=align;g.fillStyle=color;g.fillText(t,x,y)},dot=(g,x,y,r,color)=>{g.fillStyle=color;g.beginPath();g.arc(x,y,r,0,TAU);g.fill()};
 const camera=(W,H,scale,yaw,tilt,Y,far=5)=>{const a=cos(yaw),b=sin(yaw),c=cos(tilt),d=sin(tilt);return (x,y,z)=>{const u=b*x-a*y,k=1/(1+(u*c+z*d*.3)/far);return [W/2+(a*x+b*y)*scale*k,Y+(u*d-z*c)*scale*k,-u*c]}};
 const ball=(g,x,y,r)=>{const q=g.createRadialGradient(x-r*.35,y-r*.4,r*.1,x,y,r);q.addColorStop(0,"#d7eaff");q.addColorStop(.45,"#5aa2f0");q.addColorStop(1,"#1d4f94");dot(g,x,y,r,q)};

 // --- The row between two balls ------------------------------------------------------------------------------
 const hanging={yaw:.5,tilt:.34};let row=new Row().step(3000),done=[0,0],plan=[],kicks=0,quiet=0;
 function rowDraw(g,W,H,{r=row,view=hanging,plain=false}={}){
  night(g,W,H);const scale=min(W/.92,H/.72),at=camera(W,H,scale,view.yaw,view.tilt,H*.31),c=cos(r.round)*.225,s=sin(r.round)*.225,items=[],P=r.places().map(([x,y,z])=>[x-c,y-s,z]),wide=.052;
  items.push([-9,()=>line(g,Array.from({length:49},(_,i)=>at(.225*cos(TAU*i/48),.225*sin(TAU*i/48),0)),"rgba(207,224,234,.16)",1.2,[4,5])]);
  // The row as a belt, green in front and lilac behind, with the pairs across it
  const side=r.q.map(q=>across(q)),face=([w,x,y,z])=>{const n=[2*(x*y-w*z),w*w-x*x+y*y-z*z,2*(y*z+w*x)];return (-sin(view.yaw)*n[0]+cos(view.yaw)*n[1])*cos(view.tilt)-n[2]*sin(view.tilt)};
  for(let i=0;i<MANY;i++){const q=[[P[i],side[i],1],[P[i],side[i],-1],[P[i+1],side[i+1],-1],[P[i+1],side[i+1],1]].map(([p,u,k])=>at(...p.map((v,j)=>v+k*wide*u[j]))),lit=face(r.q[i]);
   items.push([(q[0][2]+q[2][2])/2,()=>{g.fillStyle=lit>0?`rgba(95,212,198,${.22+.3*lit})`:`rgba(176,148,240,${.22-.3*lit})`;g.beginPath();q.forEach((p,k)=>k?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));g.closePath();g.fill()}])}
  for(let i=1;i<MANY;i++){const m=at(...P[i]),[p,q]=[1,-1].map(k=>at(...P[i].map((v,j)=>v+k*wide*side[i][j]))),R=max(2,scale*.0068);items.push([m[2]+.002,()=>{line(g,[m,p],`rgb(${WARM})`,2);line(g,[m,q],`rgb(${COLD})`,2);dot(g,p[0],p[1],R,`rgb(${WARM})`);dot(g,q[0],q[1],R,`rgb(${COLD})`)}])}
  for(const [x,y,turned,name] of [[-c,-s,r.left,"A"],[c,s,r.right,"B"]]){const p=at(x,y,.03),R=scale*.052,tip=at(x+.115*cos(turned),y+.115*sin(turned),.03);items.push([p[2]+.02,()=>{ball(g,p[0],p[1],R);line(g,[p,tip],"#fff",2.6);dot(g,tip[0],tip[1],3.4,"#fff");if(!plain)say(g,name,p[0],p[1]-R-6,"center",13)}])}
  items.sort((a,b)=>a[0]-b[0]).forEach(q=>q[1]());if(plain)return;
  // The wave as it was, and as it is now
  const w=W<520?96:130,x0=W-w-14,y0=H-34,sign=plan.length?0:r.wave(),sine=(k,color,width,dash)=>line(g,Array.from({length:41},(_,i)=>[x0+w*i/40,y0-k*15*sin(TAU*i/20)]),color,width,dash);g.fillStyle="rgba(5,14,24,.6)";g.fillRect(x0-8,y0-38,w+16,62);say(g,"the wave",x0,y0-24,"left",11);if(sign)sine(sign,`rgb(${GOLD})`,2.4);sine(1,"rgba(207,224,234,.7)",1.4,[3,3]);
  const small=W<520,Y=small?H-63:0;g.fillStyle="rgba(5,14,24,.6)";g.fillRect(6,small?H-44:6,small?112:190,small?38:57);if(!small){dot(g,17,17,5,"#5aa2f0");say(g,"two electrons",28,21,"left",11)}line(g,[[12,Y+34],[17,Y+34]],`rgb(${WARM})`,2.6);line(g,[[17,Y+34],[22,Y+34]],`rgb(${COLD})`,2.6);say(g,small?"pairs":"pairs that hold on",28,Y+38,"left",11);line(g,[[12,Y+51],[22,Y+51]],"rgba(207,224,234,.7)",1.4,[3,3]);say(g,"wave before",28,Y+55,"left",11)
 }
 const times=n=>n===1?"once":n===2?"twice":`${n} times`;
 function rowWords(){
  const [a,b]=done,wound=(a+b)%2===1,busy=plan.length>0,tight=row.held()>D.moves[0][3]+.12;
  put("Bound",busy?"on the move":tight?"wound up":"free");put("BoundNote",busy?"":wound?"by one whole turn":tight?"but it can get out of that":"it just hangs there");put("Wave",busy?"…":row.wave()<0?"upside down":"as before");put("WaveNote",a||b?[a?`places changed ${times(a)}`:"",b?`left one turned ${times(b)}`:""].filter(Boolean).join(", "):"nothing has happened yet");
  const what=a&&b?"After both together":a?`After they changed places ${times(a)}`:`After ${b===1?"one whole turn":`${b} whole turns`} of the left one`;
  put("RowSay",busy?"The balls move, and the pairs between them follow. Neither ball turns when they change places: watch the white pointers.":!a&&!b?"A row of pairs links two electrons, and each pair holds on to how its neighbours are turned. Let the two change places. They don’t turn, they only go round each other. Watch what that does to the row.":wound?`${what}, the row is wound up, and it can’t get rid of that, however long you shake it. A wave that goes along it comes out upside down.${a===1&&!b?" Now start again and turn the left one right round instead. You get the same.":!a&&b===1?" That is just what is left when they change places once.":""}`:tight?`${what}, the row is wound up twice as far. Give it a moment, and a little shaking. It finds a way out by itself.`:`${what}, the row is free again, and the wave is as it was. It is as if nothing had happened.`)
 }
 function movesTable(){
  const names={"0,0":"Nothing","1,0":"Changed places once","0,1":"Turned one right round","1,1":"Both, each once","2,0":"Changed places twice","0,2":"Turned one round twice"},free=D.moves[0][3];
  el("Moves").innerHTML=D.moves.filter(q=>names[[q[0],q[1]]]).map(q=>`<tr><td>${names[[q[0],q[1]]]}</td><td>${q[3]>free+.1?"<strong>one whole turn</strong>":"nothing"}</td></tr>`).join("")
 }
 function rowPaint(){const [g,W,H]=fit(el("Row"));rowDraw(g,W,H)}
 const settled=()=>{row.round=PI*done[0];row.left=TAU*done[1]};
 /** Let time run on: first whatever is planned, then the row comes to rest */
 function rowTick(dt){
  const left=min(dt,.05);if(plan.length){const move=plan[0],places=move[0]==="places",d=min(move[1],left/2.4);if(places)row.round+=PI*d;else row.left+=TAU*d;move[1]-=d;row.step(round(1500*d)+4);if(move[1]<1e-9){done[places?0:1]++;plan.shift();if(!plan.length){settled();kicks=8}}quiet=0}
  else{quiet+=left;if(kicks&&el("Shake").checked&&quiet>.25){row.shake(.1);kicks--;quiet=0}row.step(140)}
 }
 /** Do at once what is planned, for those who want less motion */
 function finish(){while(plan.length){const [kind,togo]=plan.shift(),places=kind==="places";row.move(places?togo:0,places?0:togo);done[places?0:1]++}settled();if(el("Shake").checked)row.settle(Math.random,8,6000);else row.step(6000)}
 function order(kind){if(plan.length<3)plan.push([kind,1]);if(calm()){finish();rowPaint()}else go();rowWords()}
 function fresh(){row=new Row().step(3000);done=[0,0];plan=[];kicks=0;rowPaint();rowWords()}

 // --- Two electrons in helium --------------------------------------------------------------------------------
 let state="alike",cloud=null,first=[1.6*cos(.6),1.6*sin(.6)],drawn="",mapped="";const SIGN={alike:-1,opposite:1,bottom:1},WIDE={alike:5.4,opposite:5.4,bottom:3},field=document.createElement("canvas"),chart=document.createElement("canvas");
 /** Colours from dark to bright */
 const shine=t=>{const s=sqrt(clamp(t,0,1));return [7+s*s*200+s*20,22+s*150+s*s*70,40+s*200]};
 function picture(canvas,w,h,much){let top=0;const v=Float64Array.from({length:w*h},(_,i)=>{const m=much(i%w,Math.floor(i/w));top=max(top,m);return m});canvas.width=w;canvas.height=h;const g=canvas.getContext("2d"),q=g.createImageData(w,h);v.forEach((m,i)=>{const [a,b,c]=shine(sqrt(m/top));q.data.set([a,b,c,255],4*i)});g.putImageData(q,0,0)}
 function atomDraw(g,W,H){
  const half=WIDE[state],k=H/2/half,r=hypot(...first),key=[state,...first.map(v=>v.toFixed(3)),W,H].join();
  if(key!==drawn){drawn=key;const rows=D.waves[state],w=Math.ceil(W/4),h=Math.ceil(H/4),d=4/k;picture(field,w,h,(i,j)=>{const x=(i+.5-w/2)*d,y=(h/2-j-.5)*d;return wave(rows,SIGN[state],r,hypot(x,y),hypot(x-first[0],y-first[1]))**2})}
  g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(field,0,0,W,H);const X=x=>W/2+x*k,Y=y=>H/2-y*k;
  for(const [x,y] of cloud.p)if(abs(x*k)<W/2&&abs(y*k)<H/2)dot(g,X(x),Y(y),1.3,"rgba(225,240,255,.55)");
  if(state==="alike"){g.strokeStyle="rgba(255,255,255,.4)";g.setLineDash([3,5]);g.lineWidth=1.2;g.beginPath();g.arc(W/2,H/2,r*k,0,TAU);g.stroke();g.setLineDash([])}
  dot(g,W/2,H/2,5.5,"#ff7a5c");ball(g,X(first[0]),Y(first[1]),10);g.strokeStyle="#fff";g.lineWidth=1.6;g.beginPath();g.arc(X(first[0]),Y(first[1]),10,0,TAU);g.stroke();
  const long=.1/NM*k;line(g,[[W-14-long,H-14],[W-14,H-14]],FAINT,2);say(g,"0.1 nm",W-14-long/2,H-20,"center",11);
  g.fillStyle="rgba(5,14,24,.6)";g.fillRect(6,6,W<520?150:206,57);ball(g,17,17,5.5);say(g,W<520?"first electron":"the first electron: drag it",28,21,"left",11);dot(g,17,34,5,"rgb(120,190,255)");say(g,W<520?"where the other is":"where the other one may be",28,38,"left",11);dot(g,17,51,4.5,"#ff7a5c");say(g,"nucleus",28,55,"left",11)
 }
 function atomWords(){
  const read=S.read.levels["2"],ours=D.levels["2"],i={alike:0,opposite:1}[state],chance=100*nearer(D.gaps[state],1),share=num(chance,chance<.95?2:chance<9.95?1:0);pressed("State",state);put("FirstOut",num(hypot(...first)*NM,3)+" nm");
  put("Ours",i===undefined?"0":num(ours[i],2)+" eV");put("OursNote",i===undefined?`pulling one out takes ${num(ours[2],2)} eV`:"with nothing adjusted");put("Found",i===undefined?"0":num(read[i],2)+" eV");put("Near",i===undefined?`read: ${num(read[2],2)} eV`:`nearer than 0.053 nm: ${share}% of the time`);
  put("AtomSay",state==="alike"?"Both spins point the same way, so the wave is upside down when the two change places. See the dark ring: the other one is never just as far out as the first, whichever way it lies. So they never meet. And because of that, one of them has to stay further up.":state==="opposite"?"One spin points up and the other down, so the two are not in the same state. Then nothing keeps them from the same place. There is a dark ring here too, where a crest of the wave turns into a trough, but the first one can be on either side of it. They come close far more often. This is the next level up for opposite spins.":`Here both are as far down as they can be, in one and the same place. That only works with opposite spins. They still push each other as charges do, so the glow is a bit weaker round the first one. They are nearer than 0.053 nm ${share}% of the time.`)
 }
 function mapPlot(){
  const [g,W,H]=fit(el("Map")),top=state==="bottom"?3.4:6.8,n=90,side=min(W-60,H-48),x0=(W-side)/2+16,y0=10,X=v=>x0+v/top*side,Y=v=>y0+side-v/top*side,r=hypot(...first);
  if(mapped!==state){mapped=state;const rows=D.waves[state],at=i=>(i+.5)/n*top;picture(chart,n,n,(i,j)=>both(rows,SIGN[state],at(i),at(n-1-j)))}
  g.imageSmoothingEnabled=true;g.drawImage(chart,x0,y0,side,side);if(r<top)line(g,[[X(r),y0],[X(r),y0+side]],"rgba(255,255,255,.75)",1.4,[4,4]);
  g.fillStyle=css("--sub");g.font="11px system-ui,sans-serif";const ticks=state==="bottom"?[0,.05,.1,.15]:[0,.1,.2,.3],text=t=>num(t,state==="bottom"&&t%.1?2:1);g.textAlign="center";for(const t of ticks)g.fillText(text(t),X(t/NM),y0+side+13);g.fillText("one is this far out, in nm",x0+side/2,y0+side+28);g.textAlign="right";for(const t of ticks.slice(1))g.fillText(text(t),x0-5,Y(t/NM)+4);g.save();g.translate(x0-32,y0+side/2);g.rotate(-PI/2);g.textAlign="center";g.fillText("and the other this far",0,0);g.restore()
 }
 function atomPaint(){const [g,W,H]=fit(el("Atom"));atomDraw(g,W,H)}
 function atomAll(){if(!cloud)cloud=new Cloud(D.waves[state],SIGN[state],[...first]).step(80);else{cloud.set(D.waves[state],SIGN[state],[...first]);if(calm()||!playing)cloud.step(60)}atomPaint();atomWords();mapPlot()}
 function place(r,a=Math.atan2(first[1],first[0])){first=[r*cos(a),r*sin(a)];el("First").value=String(Number(r.toFixed(2)))}
 function choose(name){state=name;const r=hypot(...first);if(name==="bottom"?r>1.4:r<.9)place(name==="bottom"?.8:1.6);atomAll()}
 function levelsTable(){const names={"2":"Helium","3":"Lithium, one missing","4":"Beryllium, two missing"};el("Levels").innerHTML=Object.entries(D.levels).map(([z,q])=>`<tr><td>${names[z]}<br><small>read</small></td>${q.map((v,i)=>`<td>${num(v,3)}<br><small>${num(S.read.levels[z][i],3)}</small></td>`).join("")}</tr>`).join("")}

 // --- If one round were enough -------------------------------------------------------------------------------
 const NAMES="H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar".split(" ");
 function outPlot(){
  const [g,W,H]=fit(el("Out")),a=axes(g,W,H,{log:true,x0:.3,x1:18.7,y0:3,y1:500,yt:[5,10,20,50,100,200],yf:v=>num(v,0),xt:NAMES.map((_,i)=>i+1).filter(i=>W>460||i%2===1||i===18),xf:v=>NAMES[v-1],xl:"Atoms, from light to heavy"}),w=(a.x(2)-a.x(1))*.62;
  S.read.out.forEach((v,i)=>{g.fillStyle=css([3,11].includes(i+1)?"--lilac":"--amber");g.fillRect(a.x(i+1)-w/2,a.y(v),w,a.bottom-a.y(v))});line(g,D.out.map((v,i)=>[a.x(i+1),a.y(v)]),css("--sea"),2.8);
  g.font="600 11px system-ui,sans-serif";g.textAlign="left";g.fillStyle=css("--sub");g.fillText("to pull one electron out, in eV",a.L+6,a.T+8);g.textAlign="right";g.fillStyle=css("--sea");g.fillText("if all shared one place",a.x(10.4),a.y(215));g.fillStyle=css("--amber");g.fillText("read",a.right-4,a.y(22))
 }
 function numbers(){el("Numbers").innerHTML=`The row has ${MANY} pairs, and the balls are ${num(S.span*100,0)}% of its length apart. What two neighbours hold goes with the square of the turn between them. The row may pass through itself; a real belt goes round its own end instead, which comes to the same. Helium: ten waves of the kind exp(−a·r − b·s − c·d), where r and s are how far the two are from the nucleus and d how far from each other, each with its twin in which they have changed places. We looked for the a, b and c that bring the energy down furthest. What was found is from the <a href="https://physics.nist.gov/PhysRefData/ASD/levels_form.html" target="_blank" rel="noopener">tables of NIST</a>. How heavy the nuclei are is in the sum, Einstein’s small corrections aren’t. If all shared one place: each electron in a round cloud, and each of the others takes 5/16 off the charge that it feels.`}

 // --- Hands on -----------------------------------------------------------------------------------------------
 const visible=e=>{const r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.width>0},go=()=>{if(!calm()&&!playing)toggle()},STEPS={ArrowLeft:[1,0],ArrowRight:[-1,0],ArrowUp:[0,1],ArrowDown:[0,-1]};
 function setup(){
  numbers();movesTable();levelsTable();el("Go").onclick=()=>order("places");el("Turn").onclick=()=>order("turn");el("Fresh").onclick=fresh;for(const b of el("State").children)b.onclick=()=>choose(b.dataset.k);
  let due=0;const soon=f=>{cancelAnimationFrame(due);due=requestAnimationFrame(f)};el("First").oninput=()=>soon(()=>{place(value("First"));atomAll()});
  const s=el("Row"),look=(a,b)=>{hanging.yaw=a;hanging.tilt=clamp(b,-.2,1.3);rowPaint()};let from=null;s.onpointerdown=e=>{s.setPointerCapture(e.pointerId);from=[e.pointerId,e.clientX,e.clientY,hanging.yaw,hanging.tilt]};s.onpointermove=e=>{if(from?.[0]===e.pointerId)look(from[3]-(e.clientX-from[1])*.007,from[4]+(e.clientY-from[2])*.006)};s.onpointerup=s.onpointercancel=s.onlostpointercapture=()=>{from=null};
  s.onkeydown=e=>{const d=STEPS[e.key];if(d){e.preventDefault();look(hanging.yaw+.1*d[0],hanging.tilt+.08*d[1])}};
  const c=el("Atom");let held=null;const drag=e=>{const q=c.getBoundingClientRect(),k=q.height/2/WIDE[state],x=(e.clientX-q.left-q.width/2)/k,y=(q.height/2-e.clientY+q.top)/k;soon(()=>{place(clamp(hypot(x,y),.05,5),Math.atan2(y,x));atomAll()})};c.onpointerdown=e=>{held=e.pointerId;c.setPointerCapture(held);drag(e)};c.onpointermove=e=>{if(held===e.pointerId)drag(e)};c.onpointerup=c.onpointercancel=c.onlostpointercapture=()=>{held=null};
  c.onkeydown=e=>{const d=STEPS[e.key];if(d){e.preventDefault();place(clamp(hypot(...first)+.1*d[1],.05,5),Math.atan2(first[1],first[0])+.12*d[0]);atomAll()}};
  const wake=new IntersectionObserver(q=>{if(playing||halted||calm()||!active&&root.hidden||!q.some(e=>e.isIntersecting))return;toggle()});for(const k of ["Row","Atom"])wake.observe(el(k))
 }
 function tick(dt){let on=false;if(visible(el("Row"))){on=true;rowTick(dt);rowPaint();rowWords()}if(cloud&&visible(el("Atom"))){on=true;cloud.step(1);atomPaint()}return on}
 function show(part){
  if(part==="places"||part==="turn"){fresh();el("Row").scrollIntoView({block:"center"});order(part)}
  if(part in SIGN){choose(part);el("Atom").scrollIntoView({block:"center"});go()}
  if(part==="out")el("Out").scrollIntoView({block:"center"})
 }
 let shown=null;
 function card(g,W,H,s){shown??=new Row().move(1).step(6000);rowDraw(g,W,H,{r:shown,view:{yaw:.5+.5*sin(.25*s),tilt:.34},plain:true})}
 return {data:D,card,draw(){rowPaint();rowWords();atomAll();outPlot()},tick,setup,show}
})();
