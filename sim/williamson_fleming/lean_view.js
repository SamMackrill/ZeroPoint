// --- Many charges at once ---
const leanData=/*LEAN*/;
const leans=(()=>{
 const D=leanData,S=D.set,{rate,torn,cloud,orbit,falls,Plates,Driven}=LeanWorld,{min,max,abs,round,floor,hypot,sin,cos,exp,log10,sqrt,PI}=Math,TAU=2*PI,clamp=(v,a,b)=>max(a,min(b,v)),GOLD="#ffd76a",TEAL="#5fd4c6",FAINT="#cfe0ea",PLUS="255,128,108",MINUS="118,186,255",FM=S.pm*1e3,GB=v=>round(v).toLocaleString("en-GB").replace("-","−");
 const el=k=>$("Lean"+k),put=(k,v)=>{const e=el(k);if(e.textContent!==v)e.textContent=v},value=k=>+el(k).value,pressed=(box,k)=>[...el(box).children].forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.k===k)));
 const night=(g,W,H)=>{const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H)},say=(g,t,x,y,align="center",size=12,color=FAINT)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=align;g.fillStyle=color;g.fillText(t,x,y)},dot=(g,x,y,r,color)=>{g.fillStyle=color;g.beginPath();g.arc(x,y,r,0,TAU);g.fill()};
 const glow=(g,x,y,r,rgb,much=1)=>{const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,`rgba(${rgb},${much})`);q.addColorStop(.4,`rgba(${rgb},${.55*much})`);q.addColorStop(1,`rgba(${rgb},0)`);dot(g,x,y,r,q)};
 const NAMES="hydrogen helium lithium beryllium boron carbon nitrogen oxygen fluorine neon sodium magnesium aluminium silicon phosphorus sulphur chlorine argon potassium calcium scandium titanium vanadium chromium manganese iron cobalt nickel copper zinc gallium germanium arsenic selenium bromine krypton rubidium strontium yttrium zirconium niobium molybdenum technetium ruthenium rhodium palladium silver cadmium indium tin antimony tellurium iodine xenon caesium barium lanthanum cerium praseodymium neodymium promethium samarium europium gadolinium terbium dysprosium holmium erbium thulium ytterbium lutetium hafnium tantalum tungsten rhenium osmium iridium platinum gold mercury thallium lead bismuth polonium astatine radon francium radium actinium thorium protactinium uranium neptunium plutonium americium curium berkelium californium einsteinium fermium mendelevium nobelium lawrencium rutherfordium dubnium seaborgium bohrium hassium meitnerium darmstadtium roentgenium copernicium nihonium flerovium moscovium livermorium tennessine oganesson".split(" ");
 const rand=s=>()=>(s=(s*16807)%2147483647)/2147483647,cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=v=>{const l=hypot(...v)||1;return v.map(x=>x/l)};
 /** A stick that turns about some axis of its own */
 const stick=r=>{const h=2*r()-1,a=TAU*r(),q=sqrt(1-h*h),n=[q*cos(a),q*sin(a),h],e=unit(cross(n,abs(h)<.8?[0,0,1]:[1,0,0]));return {e,f:cross(n,e),turn:TAU*r(),fast:1.4+1.4*r()}};
 /** Its plus end points this way, when `pull` drags it */
 const points=(s,t,pull)=>{const p=s.turn+s.fast*t;return unit([0,1,2].map(k=>s.e[k]*cos(p)+s.f[k]*sin(p)+pull[k]))};
 /** Turned by yaw, tipped by tilt: to the right, down, and towards you */
 const seen=(yaw,tilt)=>{const a=cos(yaw),b=sin(yaw),c=cos(tilt),d=sin(tilt);return ([x,y,z])=>{const u=b*x-a*y;return [a*x+b*y,u*d-z*c,-u*c-z*d]}};
 function pair(g,at,x,v,L,bright,w){const h=at(x),A=at(x.map((q,k)=>q+L*v[k])),B=at(x.map((q,k)=>q-L*v[k]));g.lineCap="round";g.lineWidth=w;for(const [E,rgb] of [[A,PLUS],[B,MINUS]]){g.strokeStyle=`rgba(${rgb},${bright})`;g.beginPath();g.moveTo(h[0],h[1]);g.lineTo(E[0],E[1]);g.stroke()}g.lineCap="butt"}
 let clock=0;

 // --- A nucleus among the pairs ---------------------------------------------------------------------------
 // Distances are squeezed: twice as far out in the picture is four times as far away
 const WIDE=1000,squeeze=fm=>sqrt(fm/WIDE),near=(()=>{const r=rand(23);return Array.from({length:330},()=>{const h=2*r()-1,a=TAU*r(),q=sqrt(1-h*h),d=.17+.83*r()**.62;return {...stick(r),d,out:[q*cos(a),q*sin(a),h],long:.05+.03*r()}})})();
 let yaw=.5,tilt=.3,look=null,over=0;
 const many=()=>value("Many"),most=q=>min(...q),big=z=>1.2*Math.cbrt(z<2?.35:2.5*z);
 /** How much charge comes in or goes out there, as colours */
 function halo(g,X,Y,R,z){
  const {more}=cloud(D,z),rows=[];for(let i=1;i<more.length;i++){const a=squeeze(D.see[i-1]*FM),b=squeeze(D.see[i]*FM);if(b>1.15)break;rows.push([(a+b)/2,(more[i]-more[i-1])/(b-a)])}
  const top=max(...rows.map(q=>abs(q[1]))),much=clamp((-most(more)/.056)**.22,0,1);if(!(much>.05))return;const q=g.createRadialGradient(X,Y,0,X,Y,1.15*R);q.addColorStop(0,`rgba(${MINUS},${.8*much})`);for(const [s,v] of rows)q.addColorStop(clamp(s/1.15,0,1),`rgba(${v<0?MINUS:"255,150,84"},${(.8*much*clamp((v<0?1:1.9)*abs(v)/top,0,1)**.7).toFixed(3)})`);q.addColorStop(1,"rgba(255,150,84,0)");dot(g,X,Y,1.15*R,q)
 }
 function crowd(g,W,H,{z=many(),turn=yaw,lean=tilt,t=clock,plain=false,gone=over}={}){
  night(g,W,H);const X=W/2,Y=H/2,R=min(W/2.1,H/(plain?1.7:2.12)),view=seen(turn,lean),at=v=>{const [x,y,d]=view(v);return [X+x*R,Y+y*R,d]},items=[],pull=1.5*sqrt(z/82);halo(g,X,Y,R,z);
  for(const s of near){const x=s.out.map(v=>v*s.d),q=min(5,pull/(.12+1.7*s.d**2)),v=points(s,t,s.out.map(o=>o*q)),d=at(x)[2],b=clamp(.55+.4*d,.14,.95);items.push([d,()=>pair(g,at,x,v,s.long,b,(plain?2:2.6)*(.8+.3*d))])}
  const r=max(7,squeeze(big(z))*R),torn=z>=D.meets?[1.2,3.4].filter(s=>gone>s):[];
  items.push([0,()=>{if(torn.length)glow(g,X,Y,squeeze(60)*R*1.2,MINUS,.45*torn.length);glow(g,X,Y,2*r,PLUS,.9);dot(g,X,Y,r,"#f4785f");if(r>11)say(g,String(z),X,Y+4.5,"center",clamp(round(r*.8),11,15),"#fff")}]);
  torn.forEach((s,i)=>{const far=.25+.36*(gone-s),a=1.1+2.6*i+.5*far,p=[cos(a)*far,sin(a)*far*.8,.35*far*(i?-1:1)];if(far>2.2)return;const h=at(p);items.push([h[2],()=>{glow(g,h[0],h[1],17,PLUS,1);dot(g,h[0],h[1],6,"#fff");say(g,"+",h[0],h[1]+5,"center",14,"#d8452c");say(g,"a positron",h[0],h[1]-14,"center",12,"#ffb9aa")}])});
  items.sort((a,b)=>a[0]-b[0]).forEach(q=>q[1]());if(plain)return;
  g.strokeStyle="rgba(207,224,234,.35)";g.lineWidth=1;g.setLineDash([3,5]);for(const fm of [100,1000]){const q=squeeze(fm)*R;g.beginPath();g.arc(X,Y,q,0,TAU);g.stroke()}g.setLineDash([]);for(const [t,y] of [["100 fm",Y+squeeze(100)*R+14],["1,000 fm",Y+R-6]]){g.fillStyle="rgba(5,14,24,.72)";g.fillRect(X-26,y-11,52,15);say(g,t,X,y,"center",11)}
 }
 function core(){const [g,W,H]=fit(el("Core"));crowd(g,W,H)}
 const depth=z=>max(-1,orbit(D,z));
 function coreWords(){
  const z=many(),q=cloud(D,z).more,m=-most(q),one=-most(cloud(D,1).more),name=NAMES[z-1],where=round(D.see[q.indexOf(most(q))]*FM/5)*5;
  put("ManyOut",z+(name?", "+name:""));put("More",m<1e-5?"almost nothing":num(100*m,m<.001?3:m<.01?2:1)+"%");put("Times",z===1?"1 ×":GB(Number((m/one).toPrecision(2)))+" ×");put("Cube",z===1?"by itself":`as much. (${z} × ${z} × ${z} is ${GB(z**3)})`);
  put("CoreSay",z>=D.meets?`${over>3.4?"Two pairs have come apart":over>1.2?"A pair has come apart":"The innermost place for an electron now lies in the full sea"}. ${over>1.2?"The electron stays with the nucleus and the positron flies off. No more than two electrons fit there, so it happens twice. From outside, the nucleus now looks as if it had "+(over>3.4?z-2:z-1)+" protons.":"Something has to give."} Nobody has seen that yet. The number above leaves out what came apart.`:
   z>118?`Nobody has made a nucleus like this. Its innermost place for an electron has sunk ${num(100*(1-depth(z))/2,0)}% of the way down to the full sea.`:
   z===1?"One proton all by itself. There is a little beyond its share here too, but nobody could ever notice it.":
   m<1e-4?`The pull is still weak. So ${z} protons line up ${z} times as much of the aether as one does, just as Fleming says.`:
   `Close to the ${z} protons the pull is so strong that the pairs lean more than their share. That brings a bit more minus to within about ${where} fm, and leaves just as much plus further out. So from far away nobody can tell.`)
 }
 function cloudPlot(){
  const z=many(),{more}=cloud(D,z),low=-100*most(more),[g,W,H]=fit(el("Cloud")),step=(()=>{const k=10**floor(log10(low/2.5));return [1,2,5,10].map(q=>q*k).find(s=>low/s<=4)})(),tiny=step<.001?10**floor(log10(step)+1e-9):0,a=axes(g,W,H,{x0:0,x1:3.4,y0:-1.18*low,y1:.22*low,yt:[0,1,2,3,4].map(k=>-k*step).filter(v=>v>=-1.12*low),yf:v=>v?(tiny?num(v/tiny,0):num(v,max(0,-floor(log10(step)+1e-9)))+"%"):"0",xt:[0,1,2,3],xf:v=>["1 fm","10","100","1,000"][v],xl:"Distance from the middle"});
  const inner=q=>q*255.93/z,show=z>=40&&z<=118;if(show)for(const n of [4,5]){const x=a.x(log10(inner(n*n)));line(g,[[x,a.T],[x,a.bottom]],css("--line"),1.4);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign=n===4?"right":"left";g.fillText(n===4?"a muon’s orbit 4":"orbit 5",x+(n===4?-4:4),a.T+11)}
  if(tiny){g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="right";g.fillText("in units of "+power(tiny,0)+"%",a.right-4,a.bottom-6)}
  line(g,[[a.L,a.y(0)],[a.right,a.y(0)]],css("--sub"),1.2);line(g,D.see.map((r,i)=>[log10(r*FM),100*more[i]]).filter(q=>q[0]>=0&&q[0]<=3.4).map(q=>[a.x(q[0]),a.y(q[1])]),css("--sea"),2.8)
 }
 function coreAll(){core();coreWords();cloudPlot();sink()}

 // --- A muon falls ----------------------------------------------------------------------------------------
 const FULL={Ba:"Barium",Hg:"Mercury",Tl:"Thallium",Pb:"Lead"},LINES=S.read.map(([m,l,,list],k)=>{const [a,b]=l.split("-"),w=list.map(q=>1/q[1]**2),s=w.reduce((x,y)=>x+y);return {k,m,z:S.metals[m][0],wide:1.29*S.metals[m][2],from:+a[0],to:+b[0],along:+a.slice(2).split("/")[0]>2*"spdfg".indexOf(a[1]),list,read:list.reduce((x,q,i)=>x+q[0]*w[i],0)/s,off:1/sqrt(s)}});
 const round9=(()=>{const r=rand(77);return Array.from({length:210},()=>{const a=TAU*r(),d=.16+1.35*sqrt(r());return {...stick(r),x:[cos(a)*d,sin(a)*d],a,d}})})();
 let how="full",fall=0,needle=null,angle=0;
 const chosen=()=>LINES[value("Line")]??LINES[9],SPAN=100,aim=()=>falls(D,chosen().k,how)-chosen().read;
 function muon(){
  const [g,W,H]=fit(el("Muon"));night(g,W,H);const L=chosen(),X=W*.38,floorY=H-84,Y=floorY/2,R=min(floorY*.43,W*.3),step=R/L.from**2,outer=R,inner=L.to**2*step,fm=255.93/L.z,ball=max(4,L.wide/fm*step);
  if(how!=="none"){if(how==="full")glow(g,X,Y,R*.95,MINUS,.42);for(const s of round9){const o=[cos(s.a),0,-sin(s.a)],q=min(5,(how==="full"?1.5:.75)/(.12+.9*s.d**2)),v=points(s,clock,o.map(k=>k*q)),x=X+s.x[0]*R,y=Y+s.x[1]*R,l=9;if(x>W*.8||y>floorY-6||y<6)continue;g.lineCap="round";g.lineWidth=2.2;for(const [w,rgb] of [[1,PLUS],[-1,MINUS]]){g.strokeStyle=`rgba(${rgb},.62)`;g.beginPath();g.moveTo(x,y);g.lineTo(x+w*l*v[0],y-w*l*v[2]);g.stroke()}g.lineCap="butt"}}
  g.strokeStyle="rgba(255,215,106,.5)";g.lineWidth=1.3;for(const r of [outer,inner]){g.beginPath();g.arc(X,Y,r,0,TAU);g.stroke()}glow(g,X,Y,2.2*ball,PLUS,.9);dot(g,X,Y,ball,"#f4785f");
  // Round it goes, then it falls and lets go of a flash
  const t=fall,down=clamp((t-2.2)/.6,0,1),r=outer+(inner-outer)*down*down*(3-2*down),mx=X+r*cos(angle),my=Y+r*sin(angle);glow(g,mx,my,15,MINUS,1);dot(g,mx,my,5,"#fff");say(g,"muon",mx,my-13,"center",11,"#bfe0ff");
  const bx=W-44,go=(t-2.7)/1.1;g.fillStyle=go>1&&go<1.5?GOLD:"#2f4a5e";g.fillRect(bx-13,Y-24,26,48);say(g,"detector",bx,Y+40,"center",11);
  if(go>0&&go<1){const sx=X+inner+(bx-13-X-inner)*go;g.strokeStyle=GOLD;g.lineWidth=2.4;g.beginPath();for(let i=0;i<=60;i++){const u=i/60*2-1,x=sx+u*30,y=Y+12*exp(-3*u*u)*sin(u*17);i?g.lineTo(x,y):g.moveTo(x,y)}g.stroke()}
  say(g,`${FULL[L.m]}, ${num(fm*L.from**2,0)} fm out, then ${num(fm*L.to**2,0)}`,12,20,"left",12);
  // The scale
  const cx=W/2,hw=W/2-26,sy=H-44,px=v=>cx+v/SPAN*hw;g.fillStyle="rgba(5,14,24,.8)";g.fillRect(0,floorY,W,H-floorY);g.strokeStyle="rgba(207,224,234,.6)";g.lineWidth=1;g.beginPath();g.moveTo(cx-hw,sy);g.lineTo(cx+hw,sy);for(let v=-SPAN;v<=SPAN;v+=25){g.moveTo(px(v),sy);g.lineTo(px(v),sy+(v%50?5:8))}g.stroke();for(const v of [-100,-50,0,50,100])say(g,v?(v>0?"+":"−")+abs(v)+(v===100?" eV":""):"read",clamp(px(v),20,W-24),sy+22,"center",11);
  L.list.forEach(([v,off],i)=>{const y=sy-9-9*i,c=v-L.read;line(g,[[px(c-off),y],[px(c+off),y]],GOLD,3);dot(g,px(c),y,4.5,GOLD)});
  const n=needle??aim();if(n<-SPAN){say(g,`◀ ${GB(-n)} eV too low`,cx-hw,sy-22,"left",13,TEAL)}else{const x=px(clamp(n,-SPAN,SPAN));line(g,[[x,sy-32],[x,sy+4]],TEAL,3);say(g,"should be",clamp(x,34,W-34),floorY+10,"center",11,TEAL)}
 }
 const eV=v=>GB(v)+" eV",away=(d,off)=>`${GB(abs(d))} eV ${d<0?"below":"above"} what was read, or ${num(abs(d)/off,1)} standard errors`;
 function muonWords(){
  const L=chosen(),v=falls(D,L.k,how),d=v-L.read,e=falls(D,L.k,"even")-L.read,f=falls(D,L.k,"full")-L.read,heavy=L.m!=="Ba";pressed("How",how);
  put("Should",eV(v));put("Who",how==="none"?"without any pairs":how==="even"?"if each pair does just its share":"as the pairs really lean");put("Did",eV(L.read));put("Sure",`give or take ${num(L.off,0)}${L.list.length>1?", from two readings":""}`);
  put("MuonSay",how==="none"?`Without pairs the flash should have ${GB(-d)} eV less than was read. Nobody could miss that. So the pairs are there, and they take part.`:
   how==="even"?`If each pair does just its share, that lands ${away(d,L.off)}.${heavy&&abs(e)>abs(f)?" That is a bit too much pull.":abs(d)<1.5*L.off?" That fits.":""}`:
   `The pairs lean more than their share. So they hide a bit more of the nucleus, and the flash loses ${GB(-D.lines[L.k][5])} eV. That lands ${away(d,L.off)}. ${abs(f)<abs(e)?"It fits better than the plain share.":heavy?"Here the plain share fits a bit better.":"Here the plain share fits better, but the two are close."}`)
 }
 function sharesPlot(){
  const [g,W,H]=fit(el("Shares")),a=axes(g,W,H,{x0:-.7,x1:13.7,y0:93.5,y1:102.4,yt:[94,96,98,100,102],yf:v=>v+"%",xt:[2.5,6.5,8.5,11.5],xf:v=>({2.5:"barium",6.5:"mercury",8.5:"thallium",11.5:"lead"})[v],xl:""}),[h,o]=D.heavy,L=chosen();let row=0;
  g.fillStyle=css("--amber");g.globalAlpha=.2;g.fillRect(a.x(5.5),a.y(100*(h+o)),a.x(13.5)-a.x(5.5),a.y(100*(h-o))-a.y(100*(h+o)));g.globalAlpha=1;line(g,[[a.L,a.y(100)],[a.right,a.y(100)]],css("--sub"),1.6,[5,4]);
  for(const x of [5.5,7.5,9.5])line(g,[[a.x(x),a.T],[a.x(x),a.bottom]],css("--line"),1);
  LINES.forEach(q=>q.list.forEach(()=>{const [,v,off,ours]=D.shares[row],x=a.x(row),on=q===L;if(on){g.fillStyle=css("--line");g.globalAlpha=.5;g.fillRect(a.x(row-.5),a.T,a.x(row+.5)-a.x(row-.5),a.bottom-a.T);g.globalAlpha=1}line(g,[[a.x(row-.42),a.y(100*ours)],[a.x(row+.42),a.y(100*ours)]],css("--sea"),3.4);line(g,[[x,a.y(100*(v-off))],[x,a.y(100*(v+off))]],css("--amber"),2.2);dot(g,x,a.y(100*v),on?6:4.5,css("--amber"));row++}));
  g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="right";g.fillText("these eight together",a.right-3,a.y(94.2))
 }
 function muonAll(){muon();muonWords();sharesPlot()}

 // --- Between two plates ----------------------------------------------------------------------------------
 const box=new Plates(16,9),driven=new Driven(),grid=(()=>{const r=rand(5);return Array.from({length:190},()=>({...stick(r),x:[(r()-.5)*15.4,(r()-.5)*8.8,(r()-.5)*8.8]}))})();
 let turnP=.42,tiltP=.22,lookP=null,rest=0,jumped=0;
 const field=()=>value("Field");
 function plates(){
  const [g,W,H]=fit(el("Plates"));night(g,W,H);const f=field(),R=min(W/20.5,H/15.5),view=seen(turnP,tiltP),at=v=>{const [x,y,d]=view(v),k=1/(1-d/44);return [W/2+x*R*k,H/2+y*R*k,d]},items=[],glowing=clamp(f/3,0,1);
  for(const w of [-1,1]){const rgb=w<0?PLUS:MINUS,c=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([a,b])=>at([w*8.2,a*4.9,b*4.9])),d=at([w*8.2,0,0])[2];items.push([d-(d<0?6:-6),()=>{g.beginPath();c.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));g.closePath();g.fillStyle=`rgba(${rgb},${.12+.4*glowing})`;g.fill();g.strokeStyle=`rgba(${rgb},.9)`;g.lineWidth=2;g.stroke();const m=at([w*8.2,0,0]);say(g,w<0?"+":"−",m[0],m[1]+12,"center",34,"rgba(255,255,255,.85)")}])}
  for(const s of grid){const v=points(s,clock,[1.6*f,0,0]),d=at(s.x)[2];items.push([d,()=>pair(g,at,s.x,v,.62,clamp(.4+.045*d,.13,.7),2.2)])}
  for(const q of box.free){const h=at([q.x,q.y,q.z]),b=at([q.x-q.way*min(2.2,1.3*q.p),q.y,q.z]),rgb=q.way>0?PLUS:MINUS,age=box.time-q.born;items.push([h[2],()=>{g.strokeStyle=`rgba(${rgb},.6)`;g.lineWidth=3;g.beginPath();g.moveTo(b[0],b[1]);g.lineTo(h[0],h[1]);g.stroke();if(age<.5)glow(g,h[0],h[1],30*(1-age),"255,240,190",.9*(1-2*age));glow(g,h[0],h[1],15,rgb,1);dot(g,h[0],h[1],4.5,"#fff")}])}
  items.sort((a,b)=>a[0]-b[0]).forEach(q=>q[1]());dot(g,18,20,5,`rgb(${MINUS})`);say(g,"electron",28,24,"left",11);dot(g,96,20,5,`rgb(${PLUS})`);say(g,"positron",106,24,"left",11)
 }
 const power=(v,d=1)=>{const k=floor(log10(v)+1e-9);return `${num(v/10**k,d)} × 10${String(k).replace(/-/,"⁻").replace(/\d/g,q=>"⁰¹²³⁴⁵⁶⁷⁸⁹"[q])}`};
 function platesWords(){
  const f=field(),p=torn(f),often=rate(f)*box.often,wait=S.pm*1e-12/299792458/often;put("FieldOut",f?power(f*S.critical)+" V/m":"none");put("Count",GB(box.count));put("Chance",p>=.001?num(100*p,1)+"%":p>=5e-5?num(100*p,2)+"%":f?"almost none":"none");
  put("PlatesSay",!f?"With no field, nothing leans and nothing comes out.":f<.3?`This field is already far beyond what anyone can make in a wide space. The pairs lean, but hardly one is ever torn out. ${"In this box one comes out about every "+(wait>4e7?num(wait/3.156e7,0)+" years":power(wait,0)+" seconds")+"."}`:
   f<.8?"Now and then a pair is torn out: first the electron and the positron move apart, then the field has paid for both, and they are real. In this box that is still rare.":
   f<1.6?`The field pays for an electron and a positron within ${GB(round(2/f*FM/10)*10)} fm. So pairs keep coming out, and fly to the plates. That turns the energy of the field into matter, half of it plus and half minus.`:
   "Pairs pour out. In a real gap they would soon weaken the field, and it would break down like the air in a thunderstorm. We keep the field going here.")
 }
 function hop(){
  const [g,W,H]=fit(el("Hop")),a=axes(g,W,H,{x0:-6,x1:6,y0:-6.6,y1:6.6,yt:[-5,-1,1,5],yf:v=>v===5||v===-5?num(v,0)+" mc²":num(v,0),xt:[-4,0,4],xf:v=>v?num(v,0)+" mc":"0",xl:"Push along the field"}),pts=s=>Array.from({length:97},(_,i)=>{const p=-6+i/8;return [a.x(p),a.y(s*hypot(1,p))]}),p=clamp(driven.p,-6,6),e=hypot(1,p),h=field()?clamp(driven.high,0,1):0;
  line(g,pts(-1),css("--blue"),2.4);line(g,pts(1),css("--amber"),2.4);dot(g,a.x(p),a.y(-e),3+9*sqrt(1-h),css("--blue"));if(h>1e-3)dot(g,a.x(p),a.y(e),12*sqrt(h),css("--amber"));if(p>1.5&&h>.005){g.font="600 12px system-ui,sans-serif";g.textAlign="right";g.fillStyle=css("--ink");g.fillText(num(100*h,0)+"%",a.x(p)-14,a.y(e)+4)}
 }
 function platesAll(){plates();platesWords();hop()}
 /** So that the wave takes about five seconds, however weak the field is */
 function drive(dt){const f=field();if(!f)return;if(driven.p>=6){rest+=dt;if(rest>1.6){rest=0;driven.begin()}return}driven.advance(min(dt*12/f/5,(6-driven.p)/f+1e-6),f)}

 // --- How deep an electron can sink -----------------------------------------------------------------------
 function sink(){
  const z=many(),[g,W,H]=fit(el("Sink")),a=axes(g,W,H,{x0:0,x1:182,y0:-1.32,y1:1.12,yt:[-1,-.5,0,.5,1],yf:v=>num(v*S.ev/1e3,0),xt:[0,50,100,150],xf:v=>v,xl:"Protons (energy in keV)"}),sea=a.y(-1);
  g.fillStyle=css("--blue");g.globalAlpha=.3;g.fillRect(a.L,sea,a.right-a.L,a.bottom-sea);g.globalAlpha=1;line(g,[[a.L,sea],[a.right,sea]],css("--blue"),2);line(g,[[a.x(118),a.T],[a.x(118),a.bottom]],css("--line"),1.4,[4,4]);g.fillStyle=css("--sub");g.font="600 11px system-ui,sans-serif";g.textAlign="right";g.fillText("the most ever made, 118",a.x(118)-5,a.y(-.72));
  const pts=[];for(let q=1;q<D.meets;q+=1)pts.push([a.x(q),a.y(orbit(D,q))]);pts.push([a.x(D.meets),sea]);line(g,pts,css("--sea"),3);line(g,[[a.x(D.meets),sea],[a.x(D.meets),a.y(-1.2)]],css("--sea"),2,[3,3]);g.fillStyle=css("--ink");g.textAlign="right";g.fillText(num(D.meets,0),a.x(D.meets)-6,a.y(-1.16));dot(g,a.x(z),z>=D.meets?a.y(-1.1):a.y(orbit(D,z)),6.5,css("--amber"))
 }

 // --- The numbers ------------------------------------------------------------------------------------------
 function numbers(){
  const paper=(u,t)=>`<a href="${u}" target="_blank" rel="noopener">${t}</a>`,[h,o,s]=D.heavy;
  el("Line").innerHTML=LINES.map(q=>`<option value="${q.k}">${FULL[q.m]}, from ${q.from} to ${q.to}, spin ${q.along?"along":"against"}</option>`).join("");el("Line").value=9;
  put("Read",`${num(100*h,1)} ± ${num(100*o,1)}%`);put("Ours",num(100*s,1)+"%");put("Slow",num(S.alpha/30/PI*(2.5/4.414e9)**2*1e23,1));
  el("Fine").innerHTML=`We use units in which ħ, light speed and the electron’s weight m are 1. In a field of 1, or ${power(S.critical)} V/m, an electron gains its own weight in energy within ħ/mc, which is ${num(FM,0)} fm. Round a nucleus we followed all waves with up to eight units of turning, from the middle outwards and from far away inwards. ${paper("https://doi.org/10.1103/PhysRev.101.843","Eyvind Wichmann and Norman Kroll")} did that sum first, in 1956. The sizes of the nuclei were ${paper("https://doi.org/10.1016/j.adt.2011.12.006","collected by Angeli and Marinova")}. For the plot of the innermost place we took bare nuclei, each a ball of 1.2 fm times the cube root of its weight, with one and a half neutrons for each proton. The mean of the heavy metals treats the errors as if they had nothing to do with each other. All 14 readings together give ${num(100*D.mean[0],1)} ± ${num(100*D.mean[1],1)}%, and our sum says ${num(100*D.mean[2],1)}%. What Fleming says is from his paper <em>Fine Structure Constant as the Polarization of the Quantum Field</em>, sections 4 and 5.`
 }

 // --- Hands on ---------------------------------------------------------------------------------------------
 const visible=e=>{const r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.width>0};
 /** Without motion: show how it ends. The box runs once for each field, so its count stays put when only the page is drawn again */
 let settled=null;
 function settle(){
  over=9;fall=5;needle=null;angle=.9;const f=field();if(settled===f)return;settled=f;box.clear();driven.begin();
  if(f){for(let i=0;i<160;i++)box.advance(.1,f);driven.advance((6-driven.p)/f,f)}
 }
 function drag(k,get,set){
  const s=el(k),turn=(a,b)=>{set(a,clamp(b,-PI/2,PI/2))};let from=null;
  s.onpointerdown=e=>{s.setPointerCapture(e.pointerId);from=[e.pointerId,e.clientX,e.clientY,...get()]};s.onpointermove=e=>{if(from?.[0]===e.pointerId)turn(from[3]-(e.clientX-from[1])*.008,from[4]+(e.clientY-from[2])*.006)};s.onpointerup=s.onpointercancel=s.onlostpointercapture=()=>{from=null};
  s.onkeydown=e=>{const d={ArrowLeft:[1,0],ArrowRight:[-1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(d){e.preventDefault();const [a,b]=get();turn(a+.1*d[0],b+.08*d[1])}}
 }
 const go=()=>{if(calm())settle();else if(!playing)toggle()};
 function pickHow(k){how=k;fall=0;go();muonAll()}
 function setup(){
  numbers();for(const b of el("How").children)b.onclick=()=>pickHow(b.dataset.k);el("Line").onchange=()=>{fall=0;needle=null;go();muonAll()};
  const soon=f=>{let due=0;return ()=>{cancelAnimationFrame(due);due=requestAnimationFrame(f)}},all=soon(coreAll);el("Many").oninput=()=>{over=0;go();all()};el("Field").oninput=()=>{settled=null;box.clear();driven.begin();rest=0;go();platesAll()};
  drag("Core",()=>[yaw,tilt],(a,b)=>{yaw=a;tilt=b;core()});drag("Plates",()=>[turnP,tiltP],(a,b)=>{turnP=a;tiltP=b;plates()});
  const wake=new IntersectionObserver(q=>{if(playing||halted||calm()||!active&&root.hidden||!q.some(e=>e.isIntersecting))return;toggle()});for(const k of ["Core","Muon","Hop","Plates"])wake.observe(el(k))
 }
 let shown=0;
 function tick(dt){
  clock+=dt;const a=visible(el("Core")),b=visible(el("Muon")),c=visible(el("Plates"))||visible(el("Hop")),words=clock-shown>.2;if(words)shown=clock;
  if(a){if(many()>=D.meets)over+=dt;core();if(words)coreWords()}
  if(b){fall+=dt;angle+=dt*(fall>2.8?3.4:2.2);if(fall>6.5)fall=0;const to=aim();needle=needle===null||abs(needle-to)<.3?to:needle+(to-needle)*min(1,5*dt);muon()}
  if(c){box.advance(dt,field());drive(dt);plates();hop();if(words)platesWords()}return a||b||c
 }
 function show(part){
  if(part in {none:1,even:1,full:1}){el("Muon").scrollIntoView({block:"center"});pickHow(part);return}
  if(part==="plates"){el("Plates").scrollIntoView({block:"center"});go();return}
  const z={one:1,lead:82,torn:172}[part];if(z){el("Many").value=z;over=0;go();coreAll();el("Core").scrollIntoView({block:"center"})}
 }
 function card(g,W,H,s){crowd(g,W,H*.92,{z:82,turn:.5+.12*s,lean:.3,plain:true,t:s})}
 return {data:D,card,draw(){if(calm()&&settled===null)settle();coreAll();muonAll();platesAll()},tick,setup,show}
})();
