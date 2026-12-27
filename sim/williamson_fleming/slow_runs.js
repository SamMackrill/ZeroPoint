 // --- Does slowed light last? Films and readings of the runs in 3D, from slow_pairs.py --------------------------
 const slowRuns=/*SLOWRUNS*/;
 const lasting=(()=>{
  const TAU=2*Math.PI,{runs,films}=slowRuns,clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),lerp=(a,b,u)=>a+u*(b-a);
  const SIZES=[.02,.03,.05],SPEEDS=[.01,.02,.04,.06,.1],REACH=.41;
  let way="still",clock=0,turned=0,yaw=-.5,pitch=.95,opened="";
  const ready=new Map(),waiting=new Set();
  // The finest grid on which light of this strength was run, and every grid
  const grids=size=>Object.entries(runs).filter(([k,r])=>k.startsWith("last/1/")&&r.config.amplitude===size).sort((p,q)=>p[1].config.n-q[1].config.n);
  const best=size=>grids(size).at(-1)[0],size=()=>SIZES[$("LastSize").value],speed=()=>SPEEDS[$("LastSpeed").value];
  const trip=(v,slows)=>`glide/${slows?1:0}/${Object.values(runs).find(r=>r.speed===v).config.jump}`;
  const name=()=>way==="still"?best(size()):trip(speed(),$("LastSlow").checked);
  const cols=r=>r.speed===undefined?{near:1}:{place:1,light:2,near:3},end=r=>r.failed??r.rows.at(-1)[0];
  const filmed=key=>films[key]?.t.at(-1)??0,until=()=>Math.max(filmed(name()),.01);

  // --- Reading a film ---------------------------------------------------------
  async function open(key){
   if(ready.has(key)||waiting.has(key)||!films[key])return;waiting.add(key);
   const film=films[key],one=film.side**2,T=film.t.length,n=T*one,bytes=Uint8Array.from(atob(film.blob),c=>c.charCodeAt(0));
   const q=new Int8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
   // Each frame after the first holds the change from the one before, wrapped to a byte. The light is kept as its square root.
   const parts=[0,1,2,3,4,5].map(c=>{const v=new Float32Array(n);for(let i=0;i<one;i++)for(let k=0,s=0;k<T;k++){s=(s+q[c*n+k*one+i])<<24>>24;const u=s/127;v[k*one+i]=c<2?u:film.top*u*Math.abs(u)}return v});
   let most=0;for(let i=0;i<one;i++)most=Math.max(most,Math.hypot(parts[2][i],parts[3][i],parts[4][i],parts[5][i]));
   // Drawn round an electron, so positive ends turn towards it. The model works the same either way.
   const m=(film.side-1)/2,sign=parts[0][(m+4)*film.side+m]>0?-1:1;
   ready.set(key,{parts,most,sign});waiting.delete(key);if(!root.hidden)draw()
  }
  const between=(rows,t)=>{let i=0;while(i<rows.length-2&&rows[i+1][0]<=t)i++;const j=Math.min(i+1,rows.length-1),u=j>i?clamp((t-rows[i][0])/(rows[j][0]-rows[i][0]),0,1):0;return rows[i].map((v,k)=>lerp(v,rows[j][k],u))};

  // --- The stage --------------------------------------------------------------
  const glow=document.createElement("canvas");
  function stage(){
   const key=name(),r=runs[key],[g,W,H]=fit($("LastStage")),back=g.createLinearGradient(0,0,0,H),got=ready.get(key),film=films[key];
   back.addColorStop(0,"#050f1a");back.addColorStop(1,"#0b2033");g.fillStyle=back;g.fillRect(0,0,W,H);g.textAlign="center";g.font="13px system-ui,sans-serif";g.fillStyle="#bcd1df";
   if(!film){g.fillText(r.failed===null?"This run wasn’t filmed.":`The pairs broke after ${num(r.failed,2)} T₀, so there is no film to show.`,W/2,H/2);return}
   if(!got){open(key);g.fillText("Opening the film…",W/2,H/2);return}
   const {side:N,apart,first,t}=film,{parts:P,most,sign}=got,one=N*N,m=(N-1)/2;
   let i=0;while(i<t.length-2&&t[i+1]<=clock)i++;const j=Math.min(i+1,t.length-1),u=j>i?clamp((clock-t[i])/(t[j]-t[i]),0,1):0,shift=first[j]-first[i];
   const gone=way==="moving"?r.speed*Math.min(clock,r.config.hops*r.config.fade):0,sight=gone,S=.47*Math.min(W,H*1.35)/REACH;
   const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch),see=(x,y)=>{const X=(x-sight)*cy-y*sy,Y=(x-sight)*sy+y*cy;return [W/2+S*X,H/2-S*Y*sp]};
   const cos=Math.cos(TAU*turned),sin=Math.sin(TAU*turned);
   const at=(c,a,b)=>lerp(P[c][a],P[c][b],u),cell=(p,q)=>{const a=i*one+p*N+q,d=p-shift,b=d>=0&&d<N?j*one+d*N+q:a;return [sign*at(0,a,b),sign*at(1,a,b),sign*(at(2,a,b)*cos+at(4,a,b)*sin),sign*(at(3,a,b)*cos+at(5,a,b)*sin)]};
   // How hard each place swings at this moment, as a smooth glow
   glow.width=glow.height=N;const G=glow.getContext("2d"),px=G.createImageData(N,N),cells=[];
   for(let p=0;p<N;p++)for(let q=0;q<N;q++){
    const c=cell(p,q),x=(first[i]+p)*apart,y=(q-m)*apart,rim=clamp((REACH-Math.hypot(x-gone,y))/.06,0,1),v=Math.min(1,Math.hypot(c[2],c[3])/most*1.1),o=4*(N*q+p);
    px.data[o]=255;px.data[o+1]=150+80*v;px.data[o+2]=50+70*v*v;px.data[o+3]=230*v**.8*rim;cells.push([x,y,rim,(first[i]+p)%2||(q-m)%2,...c])}
   G.putImageData(px,0,0);
   const lo=(first[i]-.5)*apart,edge=(m+.5)*apart,o=see(lo,-edge),a=see(lo+N*apart,-edge),b=see(lo,edge);
   g.save();g.globalCompositeOperation="lighter";g.transform((a[0]-o[0])/N,(a[1]-o[1])/N,(b[0]-o[0])/N,(b[1]-o[1])/N,o[0],o[1]);g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(glow,0,0);g.restore();
   // Pairs stay where they are. Each turns with the charge's own field and the light, whose part is drawn far larger than it is.
   const more=.55/most,L=apart*.95;g.lineCap="round";g.lineWidth=clamp(S*apart*.16,1.6,3.4);
   for(const [x,y,rim,odd,ox,oy,lx,ly] of cells){
    if(odd||rim<=0)continue;
    const vx=ox+more*lx,vy=oy+more*ly,s=Math.hypot(vx,vy),k=L*Math.min(1,.45+s)/Math.max(s,1e-9),e=see(x,y);g.globalAlpha=rim*clamp(.22+.9*s,0,1);
    for(const [w,color] of [[1,"#ff8f7d"],[-1,"#7fc4ff"]]){g.strokeStyle=color;g.beginPath();g.moveTo(...e);g.lineTo(...see(x+w*k*vx,y+w*k*vy));g.stroke()}
   }
   g.globalAlpha=1;g.lineCap="butt";
   if(way==="moving"){const s=see(0,0),z=see(gone,0);line(g,[s,z],"#ffffff70",1.4,[3,5]);g.strokeStyle="#ffffff90";g.lineWidth=1.4;g.beginPath();g.arc(...s,5,0,7);g.stroke()}
   const [X,Y]=see(gone,0);g.fillStyle="#3d7dd8";g.beginPath();g.arc(X,Y,11,0,7);g.fill();g.strokeStyle="#fff";g.lineWidth=2;g.beginPath();g.moveTo(X-5,Y);g.lineTo(X+5,Y);g.stroke();
   g.fillStyle="#bcd1df";g.font="11px system-ui,sans-serif";g.textAlign="left";line(g,[[16,H-18],[16+.25*S,H-18]],"#bcd1df",2);g.fillText("¼ λ₀",22+.25*S,H-14)
  }

  // --- How many crests go round ------------------------------------------------
  // The swing on each ring round the charge, out from it and along the ring, sorted into parts with a whole number of crests.
  const BARS=[["back",-8,-1],["0",0,0],["1",1,1],["2",2,2],["3",3,3],["4",4,4],["5",5,5],["6",6,6],["7",7,7]],counted=new Map();
  function crests(){
   const key=name(),got=ready.get(key),film=films[key];if(!got)return null;
   let i=0;while(i<film.t.length-1&&film.t[i+1]<=clock+1e-9)i++;
   const id=key+"/"+i;if(counted.has(id))return counted.get(id);
   const {side:N,apart}=film,r=runs[key],m=(N-1)/2,P=got.parts,x0=film.first[i]*apart-(way==="moving"?r.speed*film.t[i]:0),rings=Array.from({length:Math.floor(.36/apart)},()=>[]);let all=0;
   for(let p=0;p<N;p++)for(let q=0;q<N;q++){
    const x=x0+p*apart,y=(q-m)*apart,R=Math.hypot(x,y),ring=rings[Math.floor(R/apart)];if(!ring||R<apart)continue;
    const a=i*N*N+p*N+q,c=x/R,s=y/R,v=[c*P[2][a]+s*P[3][a],c*P[4][a]+s*P[5][a],c*P[3][a]-s*P[2][a],c*P[5][a]-s*P[4][a]];ring.push([Math.atan2(y,x),v]);all+=v[0]**2+v[1]**2+v[2]**2+v[3]**2}
   const share=k=>rings.reduce((sum,ring)=>{
    if(ring.length<4)return sum;const z=[0,0,0,0];
    for(const [f,v] of ring){const c=Math.cos(k*f),s=-Math.sin(k*f);for(const o of [0,2]){z[o]+=v[o]*c-v[o+1]*s;z[o+1]+=v[o]*s+v[o+1]*c}}
    return sum+z.reduce((t,q)=>t+q*q,0)/ring.length},0)/all,out=BARS.map(([,a,b])=>{let v=0;for(let k=a;k<=b;k++)v+=share(k);return v});
   out.push(Math.max(0,1-out.reduce((p,q)=>p+q,0)));        // finer ripples, too fine to sort on so few places
   counted.set(id,out);return out
  }
  function bars(){
   const got=crests(),[g,W,H]=fit($("LastCrestBars"));if(!got)return;
   const wide=W/got.length,floor=H-30,tall=floor-16;g.font="11px system-ui,sans-serif";g.textAlign="center";
   line(g,[[4,floor],[W-4,floor]],css("--line"),1);
   got.forEach((v,i)=>{const x=(i+.5)*wide,h=Math.max(1,tall*Math.min(1,v)),k=BARS[i]?.[0]??"more",lost=k==="0"||k==="1";g.fillStyle=css(k==="4"?"--sea":lost?"--amber":"--sub");g.globalAlpha=k==="4"||lost?1:.6;g.fillRect(x-wide*.32,floor-h,wide*.64,h);g.globalAlpha=1;
    g.fillStyle=css("--sub");if(v>=.045)g.fillText(pct(v,0),x,floor-h-4);g.fillText(k,x,floor+13)});
   g.fillText("Crests going round",W/2,H-3)
  }

  // --- The readings beside it ---------------------------------------------------
  const COLOURS=["--sea","--amber","--lilac"];
  function chart(){
   const [g,W,H]=fit($("LastChart")),here=name(),still=way==="still",T=still?300:110,top=still?1.1:1.8;
   const a=axes(g,W,H,{x0:0,x1:T,y0:0,y1:top,yt:still?[0,.25,.5,.75,1]:[0,.5,1,1.5],yf:v=>pct(v,0),xt:still?[0,50,100,150,200,250,300]:[0,25,50,75,100],xl:"Time · T₀"});
   const drawn=still?SIZES.map((s,i)=>[best(s),COLOURS[i],[]]):SPEEDS.flatMap(v=>[[trip(v,true),"--sea",[]],[trip(v,false),"--amber",[]]]);
   for(const [k,color,dash] of [...drawn].sort((p,q)=>(p[0]===here)-(q[0]===here))){
    const r=runs[k],n=cols(r).near,on=k===here,mate=!still&&r.speed===speed();g.globalAlpha=on?1:still||mate?.55:.18;
    line(g,r.rows.map(q=>[a.x(q[0]),a.y(Math.min(top,q[n]))]),css(color),on?3.2:1.5,dash);
    if(r.failed!==null){const X=a.x(r.failed),Y=a.y(Math.min(top,r.rows.at(-1)[n]));g.strokeStyle=css(color);g.lineWidth=2.4;g.beginPath();g.moveTo(X-5,Y-5);g.lineTo(X+5,Y+5);g.moveTo(X-5,Y+5);g.lineTo(X+5,Y-5);g.stroke()}
   }
   g.globalAlpha=1;const r=runs[here],now=between(r.rows,Math.min(clock,end(r)));
   line(g,[[a.x(clock),a.T],[a.x(clock),a.bottom]],css("--ink"),1);g.fillStyle=css("--ink");g.beginPath();g.arc(a.x(clock),a.y(Math.min(top,now[cols(r).near])),4.5,0,7);g.fill()
  }
  const cellsPer=r=>r.config.n/r.config.length,turns=(r,t)=>Math.round(t*r.f).toLocaleString("en-GB");
  function verdict(){
   const r=runs[name()],z=r.rows.at(-1);
   if(way==="still"){
    if(!r.tenth_gone)return `It stays. After ${num(z[0],0)} T₀, about ${turns(r,z[0])} turns, ${pct(z[1],0)} of the light is still near the charge, and it has kept ${pct(z[2],0)} of its shape.`;
    return `It holds its shape for a while. Then fine ripples grow, it breaks up and much of it flies off. A tenth has gone by ${num(r.tenth_gone,0)} T₀, about ${turns(r,r.tenth_gone)} turns. By ${num(z[0],0)} T₀ ${pct(z[1],0)} is left. What is left is weaker, and leaves more slowly.`
   }
   const other=runs[trip(speed(),!$("LastSlow").checked)],slows=$("LastSlow").checked;
   if(r.failed!==null)return `Too fast. After ${num(r.failed,2)} T₀ some pairs are pushed past full alignment, and the model stops making sense.${slows&&other.failed===null?" Without the slowing, the charge can go at this speed.":""}`;
   const kept=z[3];
   return kept>=.95?`The light goes along with the charge, handed from pair to pair. The charge has gone ${num(z[1],1)} λ₀ by the end, and none of the light’s energy is missing.${kept>1.1?" There is even more than at the start. The pairs give it some as they pass the charge on.":""} But its first shape doesn’t last. The motion shakes it into others.`:
    `The charge gets away from part of its light. By the end ${pct(kept,0)} is near the charge${other.failed===null?`, against ${pct(other.rows.at(-1)[3],0)} ${slows?"without":"with"} the slowing`:""}.`
  }
  function readings(){
   const r=runs[name()],now=between(r.rows,Math.min(clock,end(r)))[cols(r).near];
   $("LastLeft").textContent=pct(now,0);$("LastClock").textContent=num(clock,clock<10&&until()<40?1:0)+" T₀";chart();bars()
  }
  function controls(){
   const key=name(),r=runs[key],film=films[key];press("LastWay",b=>b.dataset.k===way);$("Last_still").hidden=way!=="still";$("Last_moving").hidden=way!=="moving";
   $("LastSizeOut").textContent=pct(size(),0)+" of full alignment";$("LastSize").setAttribute("aria-valuetext",$("LastSizeOut").textContent);
   $("LastSpeedOut").textContent=pct(speed(),0)+" of light speed";$("LastSpeed").setAttribute("aria-valuetext",$("LastSpeedOut").textContent);
   $("LastSeek").max=until();$("LastSay").textContent=verdict();
   $("LastHonest").textContent=film?`Recorded in 3D, on a grid of ${r.config.n}³. The pairs drawn are ${num(2*film.apart,3)} λ₀ apart and keep their places. The light really swings them by ${pct(film.top,0)} of full alignment at most, so its part is drawn far larger. It turns ${num(r.f,1)} times in each T₀, slowed here so you can follow it.${way==="moving"?` The film shows the first ${num(until(),0)} T₀.`:""}`:"";
   $("LastKey").replaceChildren(...(way==="still"?SIZES.map((s,i)=>[COLOURS[i],`Swing of ${pct(s,0)}`]):[["--sea","The charge slows light"],["--amber","It doesn’t"]]).map(([c,label])=>{const s=document.createElement("span"),i=document.createElement("i");i.style.background=`var(${c})`;s.append(i,label);return s}))
  }
  function grid(){
   const [g,W,H]=fit($("LastGrids")),a=axes(g,W,H,{x0:25,x1:85,y0:5,y1:400,log:true,yt:[10,30,100,300],yf:v=>v+" T₀",xt:[30,40,50,60,70,80],xl:"Grid cells in each λ₀"});
   SIZES.forEach((s,i)=>{const pts=grids(s).map(([,r])=>[a.x(cellsPer(r)),a.y(r.shape_tenth_gone??r.rows.at(-1)[0]),r.shape_tenth_gone===null]),c=css(COLOURS[i]);line(g,pts,c,2);
    for(const [x,y,on] of pts){g.fillStyle=c;g.beginPath();g.arc(x,y,4.5,0,7);g.fill();if(on)line(g,[[x,y],[x,y-15],[x-4,y-9],[x,y-15],[x+4,y-9]],c,2)}})
  }
  function draw(){controls();stage();readings();grid()}
  const wait=()=>way==="still"?until()/24:1.25;        // T0 of film a second
  function choose(){const key=name();if(key!==opened){opened=key;clock=0;$("LastSeek").value=0}open(key);if(!root.hidden)draw()}
  function setup(){
   for(const b of $("LastWay").children)b.onclick=()=>{way=b.dataset.k;choose()};
   for(const id of ["LastSize","LastSpeed","LastSlow"])$(id).oninput=choose;
   $("LastSeek").oninput=()=>{clock=+$("LastSeek").value;stage();readings()};
   const c=$("LastStage");let from=null;c.onpointerdown=e=>{from=[e.clientX,e.clientY,yaw,pitch];c.setPointerCapture(e.pointerId)};
   c.onpointermove=e=>{if(!from)return;yaw=from[2]+(e.clientX-from[0])*.008;pitch=clamp(from[3]+(e.clientY-from[1])*.006,.05,1.57);if(!playing)stage()};c.onpointerup=c.onpointercancel=()=>{from=null};
   c.onkeydown=e=>{const d={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,.1],ArrowDown:[0,-.1]}[e.key];if(!d)return;e.preventDefault();yaw+=d[0];pitch=clamp(pitch+d[1],.05,1.57);stage()};
   const says=SIZES.map(s=>[s,grids(s).map(([,r])=>[r.config.n,r.shape_tenth_gone])]);
   $("LastGrid").textContent=GRID_SAY(says);
   $("LastGridKey").replaceChildren(...SIZES.map((s,i)=>{const e=document.createElement("span"),k=document.createElement("i");k.style.background=`var(${COLOURS[i]})`;e.append(k,`Swing of ${pct(s,0)}`);return e}));
   for(const [k,label] of [["bare","4 crests, but no charge there"],["crests/1","1 crest"],["crests/2","2 crests"],["crests/3","3 crests"],["finer","4 crests"],["crests/5","5 crests"]])fill("LastCrests",[label,pct(runs[k].rows.at(-1)[1],1)]);
   $("LastLoop").textContent=LOOP_SAY();
  }
  const GRID_SAY=says=>{const at=(i,j)=>num(says[i][1].at(j)[1],0),[weak,mid,strong]=says.map(q=>pct(q[0],0));return `A grid with cells too big for the light shakes it apart by itself. So we ran each strength on finer and finer grids, and marked when the light had lost a tenth of its shape. At ${strong} the two finest agree, on ${at(2,-2)} and ${at(2,-1)} T₀, so that break-up is the light’s own. At ${mid} it comes later on each finer grid, ${at(1,-2)} T₀ and then ${at(1,-1)}, so the last is only rough. At ${weak} the finest grid shows no sign of it in ${num(runs[best(SIZES[0])].rows.at(-1)[0],0)} T₀.`};
  const LOOP_SAY=()=>{const left=k=>pct(runs["loop/"+k].rows.at(-1)[1],0);return `This doesn’t keep Williamson’s loop together either. With a charge spread along its path, ${left(0)} of its light was still near after ${num(runs["loop/0"].rows.at(-1)[0],0)} turns of the light if the charge didn’t slow it, and only ${left(1)} if it did.`};
  return {draw,setup,choose,tick(dt){if(!ready.has(name())&&films[name()])return true;turned+=dt*.45;const last=until();clock=Math.min(last,clock+dt*wait());$("LastSeek").value=clock;stage();readings();return clock<last},
   start(){if(clock>=until()-1e-6){clock=0;$("LastSeek").value=0}},show(part){way=part==="moving"?"moving":"still";choose()}}
 })();
