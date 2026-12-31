// --- Light and an electron ---
const sameData=/*SAME*/;
const sames=(()=>{
 const D=sameData,S=D.set,{count,train,soft,held,two,chance,ways}=SameWorld,{min,max,abs,round,floor,hypot,sin,cos,exp,log,log10,sqrt,PI}=Math,TAU=2*PI,clamp=(v,a,b)=>max(a,min(b,v)),FAINT="#cfe0ea",WARM="255,170,84",COLD="104,176,255",GB=v=>round(v).toLocaleString("en-GB");
 const el=k=>$("Same"+k),put=(k,v)=>{const e=el(k);if(e.textContent!==v)e.textContent=v},value=k=>+el(k).value,pressed=(box,k)=>[...el(box).children].forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.k===k)));
 const night=(g,W,H)=>{const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H)},say=(g,t,x,y,align="center",size=12,color=FAINT)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=align;g.fillStyle=color;g.fillText(t,x,y)},dot=(g,x,y,r,color)=>{g.fillStyle=color;g.beginPath();g.arc(x,y,r,0,TAU);g.fill()};
 const glow=(g,x,y,r,rgb,much=1)=>{const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,`rgba(${rgb},${much})`);q.addColorStop(.4,`rgba(${rgb},${.55*much})`);q.addColorStop(1,`rgba(${rgb},0)`);dot(g,x,y,r,q)};

 // --- A row of pairs ---------------------------------------------------------------------------------------
 const HALF=15,LAP=48,WAVES=.62,SPAN=4.6;                          // half the row that you see, how soon the next one comes, and what a flash looks like
 const flash=(x,swing)=>TAU*swing*exp(-((x/SPAN)**2)/2)*cos(WAVES*x);
 let what="flash",yaw=.5,tilt=.3,time=LAP/2,found=null;
 const dials=(k,v)=>k==="flash"?x=>flash(x,v):k==="electron"?x=>soft(x):x=>soft(x,v/2)-soft(x,-v/2);
 /** Counted in a full sea, on a ring that is much longer than the row you see */
 function look(){const size=4096,ring=256,f=dials(what,value("Swing")),wide=1/ring;found=count(Float64Array.from({length:size},(_,i)=>{const x=(i+.5)/size-.5;return what==="electron"?SameWorld.turn("soft",x,wide):f(x*ring)}))}
 function row(g,W,H,{of=dials(what,value("Swing")),at=(time%LAP)-LAP/2,turn=yaw,lean=tilt,plain=false,Y=H*.43,sticks=W<520?56:84}={}){
  const a=cos(turn),b=sin(turn),c=cos(lean),d=sin(lean),scale=W/(2*HALF*a+3),long=min(H*(plain?.12:.17)/scale,W<520?3.2:2.5),X=W/2,view=(x,y,z)=>{const u=b*x-a*y,k=1/(1+u*c/70);return [X+(a*x+b*y)*scale*k,Y+(u*d-z*c)*scale*k,-u]},lo=-2.1*long,high=1.55*long,items=[];
  const steep=x=>(of(x+.02)-of(x-.02))/.04/TAU,N=180,xs=Array.from({length:N+1},(_,i)=>-HALF+2*HALF*i/N);
  // What the charge is, as a curtain under the row
  if(!plain){
   const top=xs.reduce((m,x)=>max(m,abs(steep(x-at))),0),size=high*min(2.6,1.15/max(top,.05));
   for(const [rgb,sign] of [[COLD,1],[WARM,-1]]){g.fillStyle=`rgba(${rgb},.62)`;g.beginPath();xs.forEach((x,i)=>{const q=view(x,0,lo+max(0,sign*steep(x-at))*sign*size);i?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1])});for(const x of [HALF,-HALF]){const q=view(x,0,lo);g.lineTo(q[0],q[1])}g.closePath();g.fill()}
   const [p,q]=[view(-HALF,0,lo),view(HALF,0,lo)];line(g,[p,q],"rgba(207,224,234,.45)",1.2)
  }
  const ends=[[],[]];for(let i=0;i<sticks;i++){
   const x=-HALF+2*HALF*(i+.5)/sticks,f=of(x-at),s=steep(x-at),y=long*sin(f),z=long*cos(f),m=view(x,0,0),p=view(x,y,z),q=view(x,-y,-z),bright=clamp(.72+.05*m[2],.4,1);ends[0].push(p);ends[1].push(q);
   if(abs(s)>.012)glow(g,m[0],m[1],min(1.35*long*scale,long*scale*(.35+3*abs(s))),s>0?COLD:WARM,min(.3,.06+.8*abs(s)));
   for(const [e,rgb] of [[p,WARM],[q,COLD]])items.push([e[2],()=>{g.strokeStyle=`rgba(${rgb},${bright*.8})`;g.lineWidth=plain?1.6:2;g.beginPath();g.moveTo(m[0],m[1]);g.lineTo(e[0],e[1]);g.stroke();dot(g,e[0],e[1],(plain?1.9:2.7)*(1+e[2]/60),`rgba(${rgb},${bright})`)}])
  }
  ends.forEach((q,i)=>line(g,q,`rgba(${i?COLD:WARM},.34)`,1.4));items.sort((p,q)=>p[0]-q[0]).forEach(q=>q[1]());if(plain)return;
  say(g,"charge",view(-HALF,0,lo)[0]+4,view(-HALF,0,lo)[1]-7,"left",11);g.fillStyle="rgba(5,14,24,.6)";g.fillRect(6,6,142,40);dot(g,17,17,4.5,`rgb(${COLD})`);say(g,"like an electron",27,21,"left",11);dot(g,17,34,4.5,`rgb(${WARM})`);say(g,"like a positron",27,38,"left",11);
  const y=22,x=W-14;g.strokeStyle=g.fillStyle=FAINT;g.lineWidth=2;g.beginPath();g.moveTo(x-44,y);g.lineTo(x-6,y);g.stroke();g.beginPath();g.moveTo(x,y);g.lineTo(x-10,y-5);g.lineTo(x-10,y+5);g.fill();say(g,"light speed",x-52,y+4,"right",11)
 }
 const some=v=>abs(v-round(v))<5e-4?(v<.5?(v>1e-6?"hardly any":"none"):num(v,0)):num(v,v<.1?3:2);
 function rowWords(){
  const v=value("Swing"),{electrons,holes}=found;pressed("What",what);const s=el("Swing");s.disabled=what==="electron";put("SwingWhat",what==="pair"?"Between the two":"The sticks swing out by");put("SwingOut",what==="electron"?"once round":what==="pair"?(v?num(v/2,1)+" widths":"nothing"):num(v,2)+" rounds");put("Electrons",some(electrons));put("Holes",some(holes));
  put("RowSay",what==="electron"?"The sticks go right round, once. Before and behind it all of them stand upright, so far away nothing has changed. Yet it holds one electron, exactly, and no positron. You can move the turn or make it wider, but you can’t comb it out.":
   what==="pair"?(v<.05?"Now the two turns are in the same place. One undoes the other, and nothing is left.":v<3?"So close together, the sticks don’t get round any more. They just swing out and come back. That is a flash of light, and it holds only a part of a pair.":v<10?"The sticks go nearly round, stay there for a while, and come back. Push the two closer together, and it becomes a flash of light.":"Two whole turns, one each way. Between them the sticks have gone right round, so they stand upright again. One of the turns is an electron and the other a positron."):
   v<.005?"The sticks stand upright and nothing happens. This is the empty aether.":`The sticks swing out and come back, and then the other way. Each time they turn one way there is a bit of an electron, and each time they turn back a bit of a positron. In all, this flash holds ${some(electrons)} electrons and just as many positrons. ${electrons<.7?"That means that you often find none in it, and sometimes a pair.":"A strong flash like this one holds about a pair or more."}`)
 }
 /** How many waves there are for each bit of energy: added above zero, and missing below */
 function seaPlot(){
  const h=found.much.length/2,step=TAU/256,reach=floor(3/step),many=Array.from({length:2*reach},(_,i)=>{const n=i-reach,v=found.much[n+h];return [(n+.5)*step,(n<0?1-v:v)/step]}),top=max(1,...many.map(q=>q[1])),[g,W,H]=fit(el("Sea")),a=axes(g,W,H,{x0:-3,x1:3,y0:0,y1:top*1.12,yt:[0],yf:()=>"0",xt:[-3,-2,-1,0,1,2,3],xf:v=>num(v,0).replace("-","−"),xl:"Energy of the place, next to ħc / half a width"});
  for(const [part,color] of [[many.slice(0,reach),"--amber"],[many.slice(reach),"--blue"]]){g.fillStyle=css(color);g.globalAlpha=.75;g.beginPath();g.moveTo(a.x(part[0][0]),a.y(0));part.forEach(q=>g.lineTo(a.x(q[0]),a.y(q[1])));g.lineTo(a.x(part.at(-1)[0]),a.y(0));g.closePath();g.fill();g.globalAlpha=1}
  line(g,[[a.x(0),a.T],[a.x(0),a.bottom]],css("--sub"),1.4,[4,4]);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="right";g.fillText("missing from the full places",a.x(0)-8,a.T+12);g.textAlign="left";g.fillText("added to the empty ones",a.x(0)+8,a.T+12)
 }
 function rowDraw(){const [g,W,H]=fit(el("Row"));night(g,W,H);row(g,W,H)}
 function rowAll(){look();rowDraw();rowWords();seaPlot()}
 function pick(k){const s=el("Swing");what=k;const [top,step,at]=k==="pair"?[14,.1,11]:[1,.01,.3];s.max=top;s.step=step;s.value=at;time=LAP/2-2;go();rowAll()}

 // --- Is it exactly one? -----------------------------------------------------------------------------------
 const COLORS={soft:"--sea",round:"--blue",hard:"--sub"};let shape="soft";
 function trainAll(){
  const q=value("Turns"),{electrons,holes}=train(q,shape,S.wide),[g,W,H]=fit(el("Extra")),a=axes(g,W,H,{x0:0,x1:3.05,y0:0,y1:.3,yt:[0,.1,.2,.3],yf:v=>num(v,2),xt:[0,1,2,3],xf:v=>num(v,0),xl:"How often the sticks go round"});
  pressed("Shape",shape);for(const k of S.shapes)line(g,D.trains[k].map(([x,,y])=>[a.x(x),a.y(y)]),css(COLORS[k]),k===shape?3.2:1.8);for(const k of [1,2,3])line(g,[[a.x(k),a.T],[a.x(k),a.bottom]],css("--line"),1.2,[4,4]);
  g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="left";g.fillText("positrons, so pairs too many, for each turn",a.L+8,a.T+10);dot(g,a.x(q),a.y(min(.3,holes)),6.5,css("--amber"));
  const whole=abs(q-round(q))<.01,clean=holes<5e-4;put("TurnsOut",whole?["not at all","once","twice","three times"][round(q)]:num(q,2)+" times");put("Gives",some(electrons));put("Leaves",some(holes));
  put("TrainSay",q<.01?"The sticks don’t turn, so nothing happens.":whole&&clean?`Such a turn gives ${["","one electron","two electrons","three electrons"][round(q)]} and nothing else, just as a real one is always one and never a bit more.`:whole?"The charge is right, because electrons less positrons always give the number of turns. But the edges are too sharp. They shake the sea, and some pairs come along.":q>1&&shape==="soft"?"The sticks stop part of the way round, so some pairs come along. But after the first round, soft turns make hardly any.":"The sticks stop part of the way round. No wave can be taken in part, so the sea can’t follow neatly, and it gets pairs of an electron and a positron besides.")
 }
 function readPlot(){
  const r=S.read,rows=[["one turn",[["1st",r.turns[0].electrons[0],D.chip[0][0]],["2nd",r.turns[0].electrons[1],D.chip[0][1]],["hole",r.turns[0].hole,D.chip[0][3]]]],["two turns",[["1st",r.turns[1].electrons[0],D.chip[1][0]],["2nd",r.turns[1].electrons[1],D.chip[1][1]],["3rd",r.turns[1].electrons[2],D.chip[1][2]]]],["to and fro",[["electron",[r.swing.electron,0],D.swing[0]],["hole",[r.swing.hole,0],D.swing[3]]]]];
  const [g,W,H]=fit(el("Read")),a=axes(g,W,H,{x0:-.7,x1:9.7,y0:-.13,y1:1.1,yt:[0,.5,1],yf:v=>num(100*v,0)+"%",xt:[],xf:()=>"",xl:""});let x=0;
  for(const [name,bars] of rows){
   const from=x;for(const [label,[read,off],sum] of bars){const X=a.x(x),w=min(20,(a.x(1)-a.x(0))*.34);g.fillStyle=css("--amber");g.fillRect(X-w-1,a.y(read),w,a.y(0)-a.y(read));g.fillStyle=css("--sea");g.fillRect(X+1,a.y(sum),w,a.y(0)-a.y(sum));if(off)line(g,[[X-1-w/2,a.y(read-off)],[X-1-w/2,a.y(read+off)]],css("--ink"),1.8);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="center";g.fillText(label,X,a.y(0)+13);x++}
   g.fillStyle=css("--ink");g.font="600 12px system-ui,sans-serif";g.textAlign="center";g.fillText(name,a.x((from+x-1)/2),a.y(0)+30);x+=.5
  }
 }

 // --- Two of them ------------------------------------------------------------------------------------------
 const SIDE=160,sheet=document.createElement("canvas");sheet.width=sheet.height=SIDE;const ink=sheet.getContext("2d"),spots=ink.createImageData(SIDE,SIDE);
 function twoAll(){
  const d=value("Apart"),R=9,p=spots.data;let top=0;const much=new Float64Array(SIDE*SIDE);
  for(let j=0;j<SIDE;j++)for(let i=0;i<SIDE;i++){const v=chance((2*(i+.5)/SIDE-1)*R,(1-2*(j+.5)/SIDE)*R,d);much[j*SIDE+i]=v;top=max(top,v)}
  much.forEach((v,i)=>{const q=sqrt(v/top);p[4*i]=5+100*q+150*q*q*q;p[4*i+1]=14+162*q+40*q*q;p[4*i+2]=26+229*q;p[4*i+3]=255});ink.putImageData(spots,0,0);
  const [g,W,H]=fit(el("Map")),L=34,B=34,s=min(W-L-10,H-B-8),x0=L+(W-L-10-s)/2,y0=6;g.imageSmoothingEnabled=true;g.drawImage(sheet,x0,y0,s,s);g.save();g.beginPath();g.rect(x0,y0,s,s);g.clip();line(g,[[x0,y0+s],[x0+s,y0]],"rgba(255,170,84,.75)",1.4,[5,5]);g.translate(x0+s*.2,y0+s*.8);g.rotate(-PI/4);say(g,"both in one place",0,-7,"center",11,`rgb(${WARM})`);g.restore();
  g.fillStyle=css("--sub");g.font="600 12px system-ui,sans-serif";g.textAlign="center";g.fillText("where one electron is →",x0+s/2,y0+s+20);g.save();g.translate(x0-12,y0+s/2);g.rotate(-PI/2);g.fillText("where the other is →",0,0);g.restore();
  put("ApartOut",d?num(d/2,1)+" widths":"nothing");put("Times",num(two(d),2)+" ×");
  put("TwoSay",d<.05?"Both turns are in the same place, so the sticks go round twice there. That costs twice as much as two turns far apart. And even now the electrons are never found together: see the dark line.":d<2.9?"The turns overlap, and so the sticks have to go round more steeply. That costs more, and it pushes the two away from each other.":d<10?"The turns overlap less and less. One electron is in one place and one in the other. Which is which, nobody can tell, so there are two bright spots.":"So far apart, two electrons cost hardly more than twice as much as one.");
  const [h,w,k]=fit(el("Cost")),a=axes(h,w,k,{x0:0,x1:6.1,y0:.95,y1:2.08,yt:[1,1.5,2],yf:v=>num(v,1)+" ×",xt:[0,1,2,3,4,5,6],xf:v=>num(v,0),xl:"Between the two turns, in widths"});line(h,Array.from({length:122},(_,i)=>[a.x(i/20),a.y(two(i/10))]),css("--sea"),2.8);for(const [x,,y] of D.pair)if(x<=12)dot(h,a.x(x/2),a.y(y),4,css("--blue"));dot(h,a.x(d/2),a.y(two(d)),6.5,css("--amber"));h.fillStyle=css("--sub");h.font="600 11px system-ui,sans-serif";h.textAlign="right";h.fillText("line: steeper sticks, blue dots: counted in the sea",a.right-4,a.T+10)
 }

 // --- The smallest flash -----------------------------------------------------------------------------------
 let turnOf=0;
 function waysDraw(){
  const k=value("Steps"),[g,W,H]=fit(el("Ways")),all=ways(k),now=floor(turnOf)%k,part=clamp((turnOf%1)*2.2-.35,0,1),ease=part*part*(3-2*part),rows=17,top=16,gap=(H-84)/(rows-1),y=n=>top+gap*(8-n)-gap/2+gap/2,wide=min(420,W*.56),x0=W*.5-wide/2,[hole,place]=all[now];night(g,W,H);
  g.fillStyle="rgba(104,176,255,.09)";g.fillRect(0,y(-.5),W,y(-8.6)-y(-.5));line(g,[[0,y(-.5)],[W,y(-.5)]],"rgba(207,224,234,.4)",1.2,[5,5]);say(g,"empty",10,y(-.5)-8,"left",11);say(g,"full",10,y(-.5)+17,"left",11);
  for(let n=-8;n<=8;n++){const one=all.some(q=>q[0]===n||q[1]===n);line(g,[[x0,y(n)],[x0+wide,y(n)]],one?"rgba(207,224,234,.55)":"rgba(207,224,234,.2)",1.6);if(n<0&&n!==hole)dot(g,x0+wide/2,y(n),4.6,`rgba(${COLD},${one?1:.55})`)}
  const Y=y(hole)+(y(place)-y(hole))*ease,X=x0+wide/2;g.strokeStyle=`rgba(${WARM},.95)`;g.lineWidth=2.2;g.beginPath();g.arc(X,y(hole),5.5,0,TAU);g.stroke();glow(g,X,Y,18,COLD,.8);dot(g,X,Y,5.4,"#fff");
  const ax=x0+wide+14;line(g,[[ax,y(hole)],[ax,y(place)]],`rgb(${WARM})`,2);g.fillStyle=`rgb(${WARM})`;g.beginPath();g.moveTo(ax,y(place)-3);g.lineTo(ax-5,y(place)+7);g.lineTo(ax+5,y(place)+7);g.fill();if(W>330)say(g,k===1?"1 step":k+" steps",ax+9,(y(hole)+y(place))/2+4,"left",12,`rgb(${WARM})`);
  // Who gets how much
  const mine=(place+.5)/k,b=H-34;g.fillStyle=`rgb(${COLD})`;g.fillRect(x0,b,wide*mine,12);g.fillStyle=`rgb(${WARM})`;g.fillRect(x0+wide*mine,b,wide*(1-mine),12);say(g,`electron ${num(100*mine,0)}%`,x0,b+26,"left",11);say(g,`positron ${num(100-100*mine,0)}%`,x0+wide,b+26,"right",11)
 }
 function waysWords(){const k=value("Steps");put("StepsOut",k===1?"1 step":k+" steps");put("Share",num(k,0));put("WaysSay",k===1?"The smallest step of all. Only one wave can take it, from the top of the full places to the lowest empty one.":`One wave is lifted by ${k} steps, and that leaves a gap: an electron and a positron. It can come from any of the ${k} highest places, each as likely as the others. So the electron may get nearly all of the energy, or next to nothing, or anything in between. All ${k} at once make up one single flash.`)}

 // --- How much of it is light ------------------------------------------------------------------------------
 function heldAll(){
  const v=value("Tight"),{part}=held(.5/10**v),[g,W,H]=fit(el("Held")),a=axes(g,W,H,{x0:.3,x1:3.3,y0:0,y1:1.02,yt:[0,.25,.5,.75,1],yf:q=>num(100*q,0)+"%",xt:[1,2,3],xf:q=>GB(10**q)+" ×",xl:"How much longer the row is than the electron"}),pts=Array.from({length:121},(_,i)=>{const q=.3+i/40;return [a.x(q),a.y(held(.5/10**q).part)]});
  g.fillStyle=css("--amber");g.globalAlpha=.3;g.beginPath();g.moveTo(a.x(.3),a.y(0));pts.forEach(p=>g.lineTo(p[0],p[1]));g.lineTo(a.x(3.3),a.y(0));g.fill();g.fillStyle=css("--blue");g.beginPath();g.moveTo(a.x(.3),a.y(1));pts.forEach(p=>g.lineTo(p[0],p[1]));g.lineTo(a.x(3.3),a.y(1));g.fill();g.globalAlpha=1;line(g,pts,css("--ink"),1.8);
  g.font="600 12px system-ui,sans-serif";g.fillStyle=css("--ink");g.textAlign="right";g.fillText("light",a.x(3.1),a.y(.4));g.textAlign="left";g.fillText("the bare turn",a.x(.42),a.y(.85));dot(g,a.x(v),a.y(part),6.5,css("--amber"));
  const many=10**v;put("TightOut",GB(Number(many.toPrecision(2)))+" ×");put("Light",num(100*part,part>.99?1:0)+"%");put("Bare",num(100-100*part,part>.99?1:0)+"%");
  put("HeldSay",v<.7?"This electron fills nearly the whole row. The sticks go round evenly, all along. There is hardly a ripple in it, only the bare turn.":v<1.4?"To draw the electron together, you have to add ripples. Each of them is light.":"To hold the electron in so small a place takes many ripples of light, long ones and short ones. They have nearly all of its energy. The bare turn costs next to nothing, but without it there would be no electron.")
 }

 // --- The numbers ------------------------------------------------------------------------------------------
 function numbers(){
  const link=(u,t)=>`<a href="${u}" target="_blank" rel="noopener">${t}</a>`;put("SecondRead","0.69 ± 0.02");put("Second",num(D.chip[1][1],2));put("Near",num(100*D.near[0],0));
  el("Fine").innerHTML=`ħ and light speed are 1. If the dials stand at φ along the row, the charge is the steepness of φ, divided by 2π, and the energy is the square of that steepness, added up and divided by 4π. Counted in the sea, a wave ends up n places higher as often as the wave exp(iφ) holds the n-th tone, and both ways give the same. A soft turn is φ = 2 arctan(x/w), where w is half of its width. ${link("https://doi.org/10.1103/PhysRevLett.97.116403","Leonid Levitov and others")} worked out that it makes no holes. The chart above it is for turns that follow each other, ${num(1/S.wide,0)} half-widths apart. For the chip, our sum takes the pulses and the cold as they were read: 42 ps, 4,000 million times a second and 0.05 kelvin, and for the swing 31 µV and 0.06 kelvin. No errors were given for the swing. For the first electron after two turns the team just gives 1. What Fleming says is from <em>Goodbye Quarks</em>, chapter 15.`
 }

 // --- Hands on ---------------------------------------------------------------------------------------------
 const visible=e=>{const r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.width>0};
 const go=()=>{if(calm())still();else if(!playing)toggle()};
 /** Without motion the flash stands in the middle of the row, and the lifted wave has arrived */
 function still(){time=LAP/2;turnOf=floor(value("Steps")/2)+.9}
 function setup(){
  numbers();for(const b of el("What").children)b.onclick=()=>pick(b.dataset.k);for(const b of el("Shape").children)b.onclick=()=>{shape=b.dataset.k;trainAll()};
  const soon=f=>{let due=0;return ()=>{cancelAnimationFrame(due);due=requestAnimationFrame(f)}};
  el("Swing").oninput=soon(rowAll);el("Turns").oninput=soon(trainAll);el("Apart").oninput=soon(twoAll);el("Tight").oninput=soon(heldAll);el("Steps").oninput=()=>{turnOf=0;if(calm())still();waysWords();waysDraw()};
  const s=el("Row"),turn=(a,b)=>{yaw=clamp(a,-1.15,1.15);tilt=clamp(b,-1.2,1.2);rowDraw()};let from=null;
  s.onpointerdown=e=>{s.setPointerCapture(e.pointerId);from=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};s.onpointermove=e=>{if(from?.[0]===e.pointerId)turn(from[3]-(e.clientX-from[1])*.006,from[4]+(e.clientY-from[2])*.006)};s.onpointerup=s.onpointercancel=s.onlostpointercapture=()=>{from=null};
  s.onkeydown=e=>{const d={ArrowLeft:[1,0],ArrowRight:[-1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(d){e.preventDefault();turn(yaw+.1*d[0],tilt+.08*d[1])}};
  const wake=new IntersectionObserver(q=>{if(playing||halted||calm()||!active&&root.hidden||!q.some(e=>e.isIntersecting))return;toggle()});for(const k of ["Row","Ways"])wake.observe(el(k))
 }
 function tick(dt){
  const a=visible(el("Row")),b=visible(el("Ways"));if(a){time+=dt*7;rowDraw()}if(b){turnOf+=dt*.55;waysDraw()}return a||b
 }
 function show(part){
  if(["flash","electron","pair"].includes(part)){pick(part);el("Row").scrollIntoView({block:"center"})}
  if(part==="one"){el("Turns").value=1;shape="soft";trainAll();el("Extra").scrollIntoView({block:"center"})}
  const at={two:"Map",smallest:"Ways",light:"Held",read:"Read"}[part];if(at)el(at).scrollIntoView({block:"center"})
 }
 function card(g,W,H,s){night(g,W,H);const at=((s*5+20)%40)-20;row(g,W,H,{of:x=>flash(x,.34),at,turn:.42,lean:.3,plain:true,Y:H*.27,sticks:60});row(g,W,H,{of:x=>soft(x),at,turn:.42,lean:.3,plain:true,Y:H*.68,sticks:60})}
 return {data:D,card,draw(){if(calm())still();rowAll();trainAll();readPlot();twoAll();waysDraw();waysWords();heldAll()},tick,setup,show}
})();
