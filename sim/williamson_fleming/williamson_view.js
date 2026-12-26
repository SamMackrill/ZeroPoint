 // --- Williamson's loop: his double loop launched among the pairs -------------------------------------------------
 const {runs:loops,spin:loopSpin,left:loopLeft,slowed:loopSlowed}=/*LOOPS*/;
 const williamson=(()=>{
  const TAU=2*Math.PI,LC={t:0,energy:1,near:2},clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),ready=new Map(),waiting=new Set();
  let heart="none",clock=0,yaw=-.5,pitch=.72,held=false;
  const HEARTS=["none","charge","ring"],NAMES={"3":["free/3","charge/3","ring"],"2":["free/2","charge/2"],"1":["free/1","charge/1"],strong:["strong","strong/charge","ring/strong"],back:["back","back/charge"],held:[null,"held"]};
  const name=()=>NAMES[$("LoopLight").value][HEARTS.indexOf(heart)],now=()=>loops[name()];
  // One turn of the light, in T₀. The held light has a rate of its own. Its later pictures are over half a turn apart, too few to show it turning, so its film stops before them.
  const own=r=>r.config.kind==="held",turn=r=>own(r)?1/r.f:r.config.wavelength,end=r=>own(r)?2:r.failed??r.rows.at(-1)[LC.t],share=(r,row)=>row[LC.near]/r.rows[0][LC.energy];
  function at(rows,t){let i=0;while(i<rows.length-2&&rows[i+1][0]<=t)i++;const u=rows.length<2?0:clamp((t-rows[i][0])/(rows[i+1][0]-rows[i][0]),0,1);return [i,u]}
  const value=(r,t)=>{const [i,u]=at(r.rows,t),a=share(r,r.rows[i]),b=share(r,r.rows[Math.min(i+1,r.rows.length-1)]);return a+u*(b-a)};
  async function open(key){
   if(ready.has(key)||waiting.has(key))return;waiting.add(key);const {film}=loops[key];
   const unpack=async text=>new Uint8Array(await new Response(new Blob([Uint8Array.from(atob(text),c=>c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
   const [light,pairs]=await Promise.all([unpack(film.light),unpack(film.pairs)]);ready.set(key,{light,pairs:new Int8Array(pairs.buffer),images:new Map()});waiting.delete(key);if(!root.hidden)draw()
  }
  // One sheet of one frame as a small picture. Thin light is drawn stronger than it is, or it couldn't be seen.
  function sheet(film,got,which,i){
   const key=which+"/"+i;let c=got.images.get(key);if(c)return c;const n=film.fine;c=document.createElement("canvas");c.width=c.height=n;const g=c.getContext("2d"),p=g.createImageData(n,n),o=(which*film.t.length+i)*n*n,scale=film.top[i]/Math.max(...film.top);
   for(let x=0;x<n;x++)for(let y=0;y<n;y++){const v=(got.light[o+x*n+y]/255)**2*scale,s=v**.4,q=4*(y*n+x);p.data[q]=255;p.data[q+1]=140+90*s*s;p.data[q+2]=45+120*s**5;p.data[q+3]=235*s}
   g.putImageData(p,0,0);got.images.set(key,c);return c
  }
  const curve=r=>{const A=r.radius,b=A/2,out=[];let s=0,last=null;for(let i=0;i<=240;i++){const u=TAU*i/240,R=A+b*Math.cos(u),p=[R*Math.cos(2*u),R*Math.sin(2*u),b*Math.sin(u)];if(last)s+=Math.hypot(...p.map((v,k)=>v-last[k]));out.push([...p,s]);last=p}return out};
  function stage(){
   const r=now(),{film}=r,[g,W,H]=fit($("LoopStage")),got=ready.get(name()),back=g.createLinearGradient(0,0,0,H);back.addColorStop(0,"#050f1a");back.addColorStop(1,"#0b2033");g.fillStyle=back;g.fillRect(0,0,W,H);
   if(!got){open(name());g.fillStyle="#bcd1df";g.font="13px system-ui,sans-serif";g.textAlign="center";g.fillText("Opening the film…",W/2,H/2);return}
   const span=film.span,S=.46*Math.min(W,H*1.15)/span,cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
   const see=(x,y,z)=>{const X=x*cy-y*sy,Y=x*sy+y*cy;return [W/2+S*X,H*.5-S*(Y*sp+z*cp),Y*cp-z*sp]};
   const [i,u]=at(film.t.map(t=>[t]),clock),n=film.fine,d=2*span/(n-1);
   const plane=(which,a,b)=>{      // a and b are the directions of a picture's columns and rows
    const o=see(...a.map((v,k)=>-(span+d/2)*(v+b[k]))),z=see(0,0,0),p=see(...a),q=see(...b);
    for(const [k,w] of [[i,1-u],[Math.min(i+1,film.t.length-1),u]]){if(w<.01)continue;g.save();g.globalAlpha=w*(which?.3:.95);g.globalCompositeOperation="lighter";g.transform((p[0]-z[0])*d,(p[1]-z[1])*d,(q[0]-z[0])*d,(q[1]-z[1])*d,o[0],o[1]);g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(sheet(film,got,which,k),0,0);g.restore()}
    const e=[[-1,-1],[1,-1],[1,1],[-1,1],[-1,-1]].map(([s,t])=>see(...a.map((v,k)=>span*(s*v+t*b[k]))).slice(0,2));line(g,e,"#ffffff20",1)};
   plane(1,[1,0,0],[0,0,1]);
   if($("LoopPairs").checked){
    const m=film.coarse,e=2*span/(m-1),one=3*m*m,len=.45*e,v=[0,0,0];g.lineCap="round";g.lineWidth=2;
    for(let a=0;a<m;a++)for(let b=0;b<m;b++){let size=0;for(let k=0;k<3;k++){const f=j=>{const q=got.pairs[j*one+(k*m+a)*m+b]/127;return q*Math.abs(q)*film.size};v[k]=f(i)*(1-u)+f(Math.min(i+1,film.t.length-1))*u;size+=v[k]**2}
     size=Math.sqrt(size);const s=(size/film.size)**.5;if(s<.05)continue;const x=-span+a*e,y=-span+b*e,c=see(x,y,0);
     for(const [w,color] of [[-1,"#ff8f7d"],[1,"#7fc4ff"]]){const q=see(x+w*len*v[0]/size,y+w*len*v[1]/size,w*len*v[2]/size);g.globalAlpha=.12+.8*s;g.strokeStyle=color;g.beginPath();g.moveTo(c[0],c[1]);g.lineTo(q[0],q[1]);g.stroke()}}
    g.globalAlpha=1;g.lineCap="butt"
   }
   plane(0,[1,0,0],[0,1,0]);
   if(r.config.align&&r.config.kind!=="ring"){const [x,y]=see(0,0,0),R=11;g.fillStyle="#3d7dd8";g.beginPath();g.arc(x,y,R,0,7);g.fill();g.strokeStyle="#fff";g.lineWidth=2;g.beginPath();g.moveTo(x-R*.45,y);g.lineTo(x+R*.45,y);g.stroke()}
   if($("LoopPath").checked&&!own(r)){
    const p=curve(r),whole=p.at(-1)[3],s=clock/turn(r)%1*whole;
    if(r.config.kind==="ring"){g.lineCap="round";line(g,p.map(q=>see(...q)),"#3d7dd8a0",7);g.lineCap="butt"}
    g.lineWidth=1.6;
    for(let k=1;k<p.length;k++){const a=see(...p[k-1]),b=see(...p[k]);g.strokeStyle=`rgba(255,255,255,${clamp(.5-.9*b[2]/r.radius,.18,.85)})`;g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.stroke()}
    let k=1;while(k<p.length-1&&p[k][3]<s)k++;const w=(s-p[k-1][3])/(p[k][3]-p[k-1][3]),q=see(...[0,1,2].map(c=>p[k-1][c]+w*(p[k][c]-p[k-1][c]))),G=g.createRadialGradient(q[0],q[1],0,q[0],q[1],14);G.addColorStop(0,"#fff");G.addColorStop(.3,"#ffffffc0");G.addColorStop(1,"#ffffff00");g.fillStyle=G;g.beginPath();g.arc(q[0],q[1],14,0,7);g.fill()}
   // A ruler a quarter of the loop's wavelength long. The held light has no wavelength of its own.
   const long=r.config.wavelength/4*S;g.fillStyle="#bcd1df";g.font="11px system-ui,sans-serif";g.textAlign="left";line(g,[[16,H-18],[16+long,H-18]],"#bcd1df",2);g.fillText(own(r)?"¼ λ of their loop":"¼ λ",22+long,H-14)
  }
  function draw(){
   const r=now();stage();slowed();$("LoopClock").textContent=num(clock/turn(r),2)+" turns";const v=value(r,clock);$("LoopKept").textContent=pct(clamp(v,0,1),0);
   $("LoopSeek").value=Math.round(1000*clock/end(r));$("LoopSeek").setAttribute("aria-valuetext",num(clock/turn(r),1)+" turns");
   const words=say(r);if($("LoopSay").textContent!==words)$("LoopSay").textContent=words;
   const [g,W,H]=fit($("LoopChart")),last=end(r)/turn(r),a=axes(g,W,H,{x0:0,x1:last,y0:0,y1:1.05,yt:[0,.25,.5,.75,1],yf:q=>pct(q,0),xt:Array.from({length:Math.floor(last)+1},(_,k)=>k),xl:"Turns of the light"}),plot=(q,color,w,dash)=>line(g,q.rows.filter(p=>p[0]<=end(r)+1e-6).map(p=>[a.x(p[0]/turn(r)),a.y(share(q,p))]),color,w,dash);
   if(r!==loops.held)plot(loops.held,css("--lilac"),2,[5,4]);plot(r,css("--sea"),2.6);g.fillStyle=css("--ink");g.beginPath();g.arc(a.x(clock/turn(r)),a.y(v),4.5,0,7);g.fill()
  }
  const COMMON="Waves in open space can turn at any rate up to "+num(flatWorld.ceiling,2)+" times in each T₀";
  function say(r){
   const u=clock/turn(r),v=value(r,clock),gone=pct(clamp(1-v,0,1),0),done=clock>=end(r)-1e-6;
   if(own(r)){const z=r.rows.at(-1);return `This light was shaped to fit the charge. It has nowhere to go, so it stays. The film shows its first ${num(end(r)/turn(r),1)} turns. After ${num(z[LC.t]/turn(r),1)} turns ${pct(share(r,z),1)} is still there.`}
   if(r.failed!==null&&done)return "The light pushed some pairs past full alignment, and the model stops making sense there.";
   if(u<.02)return "The light is on their path, heading round it. The white dot shows where it would be if it stayed on.";
   const round=`The dot has been round ${num(2*u,1)} times, and ${gone} of the light has gone.`;
   if(u<1.6)return round;
   if(v<.005)return round;
   const lost=1-v/value(r,clock-.5*turn(r));return round+(lost<.03?" What is left is hardly changing.":` What is left is still draining away. It lost ${pct(lost,0)} in the last half turn.`)
  }
  function why(r){
   const f=num(r.f,2),a=pct(r.config.align,0);
   if(own(r))return `${COMMON}. This light turns ${f} times, which is faster, so no wave out there can carry it off. It isn’t their loop. It goes round the charge once in each turn.`;
   const loop=`Their light turns ${f} times in each T₀. ${COMMON}, so there are always some that can carry it off.`;
   if(heart==="none")return loop+" Nothing about the path itself holds it.";
   const left=loopLeft[name()]?` What stays mostly turns ${num(loopLeft[name()][2],2)} times in each T₀, not ${f}. It is light that suits the lined-up pairs, and no longer their loop.`:"";
   return (heart==="ring"?`From outside, their loop looks charged, because its electric field always points inward, or always outward. Here a charge spread along the path plays that part. It lines up the pairs round it by up to ${a}. `:"")+loop+left
  }
  function table(){
   const at=(key,turns)=>{const r=loops[key];return !r?"–":r.failed!==null?`broke after ${num(r.failed,1)} T₀`:pct(value(r,Math.min(end(r),turns*turn(r))),0)},both=key=>loops[key]?.failed===null?at(key,2)+" → "+at(key,4):at(key,2);
   for(const [label,a,b,c] of [["Their loop","free/3","charge/3","ring"],["Two thirds the size","free/2","charge/2"],["A third the size","free/1","charge/1"],["Strong light, and a charge that lines up 60%","strong","strong/charge","ring/strong"],["Twisted the other way","back","back/charge"],["Twisted twice as much","double","double/charge"],
    ["Set off as a wave of its length","wave","wave/charge"],["Pairs no harder to turn as they line up (β = 0)","light","light/charge"],["Their loop, on a finer grid","fine","fine/charge","fine/ring"],["Their loop, in a wider box","wide","wide/charge","wide/ring"]])fill("LoopRows",[label,at(a,2),both(b),c?both(c):"–"]);
   $("LoopOwn").textContent=`The field as they describe it can’t start here without charges for its lines to end on, as much plus as minus. With only those put back, ${both("own")} stays. With them as strong beside the light as in the drawing, it is ${both("own/strong")}.`;
   const [drawn,real,bare]=loopSpin.find(q=>q[0]===1).slice(1);$("LoopSpin").textContent=`As we drew it, their loop carries ${num(drawn,2)} ħ for each quantum of light, close to the ½ they wanted. But the magnetic field in the drawing has ends, which no magnetic field can have. Without those it is ${num(real,2)} ħ. Take the ends off the electric field too, so that there is no charge anywhere, and only ${num(Math.abs(bare),3)} ħ is left. In this model the loop owes its spin to its charge.`
  }
  // A slower path, drawn by hand
  function slowed(){
   const k=+$("LoopSlow").value,rows=loopSlowed.both,[times,...shares]=rows[k],other=loopSlowed.electric[k].slice(1),last=shares.at(-1),words=times===1?"as fast as outside":`${times}× slower`,few=v=>v<.001?"none":v<.01?"under 1%":pct(v,0);
   $("LoopSlowOut").textContent=words;$("LoopSlow").setAttribute("aria-valuetext",words);$("LoopSlowKept").textContent=few(last);
   const say=(last<.01?"This isn’t slow enough. The light is soon gone.":`${pct(1-shares[1],0)} of the light leaves in the first turn, partly because it doesn’t quite fit the path. The rest leaks more slowly, and loses ${pct(1-last/shares.at(-2),0)} in the last turn shown.`)+(times>1?` If only the electric constant rose, enough to slow light as much, it would be ${few(other.at(-1))}.`:"");
   if($("LoopSlowSay").textContent!==say)$("LoopSlowSay").textContent=say;
   const [g,W,H]=fit($("LoopSlowChart")),a=axes(g,W,H,{x0:0,x1:shares.length-1,y0:0,y1:1.05,yt:[0,.25,.5,.75,1],yf:q=>pct(q,0),xt:shares.map((_,i)=>i),xl:"Turns of the light on the path"}),plot=(q,color,w,dash)=>line(g,q.map((v,i)=>[a.x(i),a.y(v)]),color,w,dash);
   g.globalAlpha=.4;for(const q of rows)if(q[0]!==times)plot(q.slice(1),css("--sub"),1.3);g.globalAlpha=1;
   if(times>1)plot(other,css("--amber"),2,[5,4]);plot(shares,css("--sea"),2.8);g.fillStyle=css("--sea");shares.forEach((v,i)=>{g.beginPath();g.arc(a.x(i),a.y(v),3.5,0,7);g.fill()})
  }
  function controls(){press("LoopHeart",b=>b.dataset.k===heart);$("LoopWhy").textContent=why(now())}
  function choose(){clock=0;controls();draw();if(!playing)toggle()}
  function tick(dt){const r=now(),T=turn(r);clock+=dt*T*(clock<T?.16:.5);if(clock>=end(r)){clock=end(r);draw();return false}draw();return true}
  function start(){if(clock>=end(now())-1e-6)clock=0}
  function setup(){
   for(const b of $("LoopHeart").children)b.onclick=()=>{heart=b.dataset.k;if(!name())$("LoopLight").value="3";choose()};
   $("LoopLight").onchange=()=>{if(!name())heart="charge";choose()};
   $("LoopSeek").oninput=()=>{pause();clock=$("LoopSeek").value/1000*end(now());draw()};for(const k of ["LoopPath","LoopPairs"])$(k).onchange=draw;
   const c=$("LoopStage");let from=null;c.onpointerdown=e=>{from=[e.clientX,e.clientY,yaw,pitch];c.setPointerCapture(e.pointerId)};c.onpointermove=e=>{if(!from)return;yaw=from[2]+(e.clientX-from[0])*.008;pitch=clamp(from[3]+(e.clientY-from[1])*.006,.05,1.57);if(!playing)draw()};c.onpointerup=c.onpointercancel=()=>{from=null};
   c.onkeydown=e=>{const d={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,.1],ArrowDown:[0,-.1]}[e.key];if(!d)return;e.preventDefault();yaw+=d[0];pitch=clamp(pitch+d[1],.05,1.57);draw()};
   $("LoopSlow").oninput=slowed;table();controls()
  }
  function show(part){heart=HEARTS.includes(part)?part:"none";$("LoopLight").value="3";choose()}
  return {draw,tick,start,setup,show}
 })();
