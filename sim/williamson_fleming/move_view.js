 // --- On the move: films of a charge handed from place to place, and why its light does or doesn't follow -----------
 const GC=Object.fromEntries(gradual.columns.map((c,i)=>[c,i])),CC=Object.fromEntries(handover.columns.map((c,i)=>[c,i]));
 // The light's own share can't be told where shaking has traded energy with it, or where the answer hasn't settled.
 const stays=(name,set=gradual)=>{const r=set.runs[name];if(!r)return"–";if(r.failed!==null)return"pairs broke";
  const own=p=>p[GC.energy]-p[GC.bare_energy],a=r.rows[0],z=r.rows.at(-1);return r.held>1.01*own(z)?"mixed up":Math.abs(r.held-r.rough)>.05*own(a)?"can’t tell":pct(r.held/own(a),0)};
 const {films,rates}=/*FILMS*/;
 const move=(()=>{
  const SPEEDS=[.5,1,2,3,4,6],LATE=[0,.0625,.125,.25,.5,.75],LATE_SAY=["in step","1/16 turn","1/8 turn","1/4 turn","1/2 turn","3/4 turn"];
  const TAU=2*Math.PI,REACH=.06,TOPSPEED=100*handover.trade.find(q=>q[0]==="share"&&q[1]===.9)[2];
  const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),lerp=(a,b,u)=>a+u*(b-a);
  let way="tiny",clock=0,turned=0,yaw=-.42,pitch=.62,sight=0,opened="",dragged=false;
  const ready=new Map(),waiting=new Set();

  // --- Which film -----------------------------------------------------------
  function name(){
   if(way==="tiny")return "tiny/"+SPEEDS[$("MoveSpeed").value];
   if(way==="long")return `long/${$("MoveStep").value}/${$("MovePace").value}`;
   if(way==="four")return "four/"+$("MoveOrder").value;
   const light=$("MoveLight").value;return "jump/"+(light==="new"?LATE[$("MoveLate").value]:light)
  }
  const now=()=>films[name()],end=r=>r.film.t.at(-1);
  // Others like this one, with a short label for the end of the line.
  function family(){
   if(way==="tiny")return SPEEDS.map(v=>["tiny/"+v,v+"%"]);
   if(way==="long")return [["0.05","1"],["0.1","1"],["0.2","1"],["0.05","2"],["0.1","2"]].map(([d,v])=>[`long/${d}/${v}`,`${d} λ₀, ${v}%`]);
   if(way==="four")return [["four/follow","in step"],["four/random","random turn"]];
   return [["jump/old","must follow"],["jump/follow","builds up in step"],["jump/"+LATE[$("MoveLate").value],"all at once"]]
  }

  // --- Reading a film ---------------------------------------------------------
  async function open(key){
   if(ready.has(key)||waiting.has(key))return;waiting.add(key);
   const {film}=films[key],n=film.t.length*film.columns*film.rows;
   const bytes=Uint8Array.from(atob(film.blob),c=>c.charCodeAt(0));
   const q=new Int8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
   // Each frame after the first holds the change from the one before, wrapped to a byte.
   const one=film.columns*film.rows,parts=[0,1,2,3].map(c=>{const v=new Float32Array(n);for(let i=0;i<one;i++)for(let k=0,s=0;k<film.t.length;k++){s=(s+q[c*n+k*one+i])<<24>>24;v[k*one+i]=s/127}return v});
   for(const c of [2,3])for(let i=0;i<n;i++)parts[c][i]*=film.top*Math.abs(parts[c][i]);
   let most=0;for(let i=0;i<one;i++)most=Math.max(most,Math.hypot(parts[2][i],parts[3][i]));
   // Drawn round an electron, so positive ends turn towards it. The model works the same either way.
   const beside=(Math.round(.125/film.apart)-film.first[0])*film.rows+(film.rows-1)/2,sign=parts[0][beside]>0?-1:1;
   ready.set(key,{parts,most,sign});waiting.delete(key);if(!root.hidden)draw()
  }
  // A whole charge at one place in one frame and at another in the next went over in a single step, and that step is the
  // later frame. So nothing between the two may be drawn halfway.
  const atOnce=(r,i)=>{const [a,b]=[r.places[i],r.places[i+1]];return r.kind!=="handover"&&a.length===1&&b?.length===1&&a[0][0]!==b[0][0]};
  function frameAt(r,t){const T=r.film.t;let i=0;while(i<T.length-2&&T[i+1]<=t)i++;const u=T.length<2?0:clamp((t-T[i])/(T[i+1]-T[i]),0,1);return [i,u<1&&atOnce(r,i)?0:u]}
  function shares(r,i,u){
   const a=r.places[i],b=r.places[Math.min(i+1,r.places.length-1)];
   if(r.kind==="handover")return [[lerp(a[0][0],b[0][0],u),1]];      // steps too short to see one by one
   const out=new Map(a.map(([x,s])=>[x,s*(1-u)]));for(const [x,s] of b)out.set(x,(out.get(x)||0)+s*u);
   return [...out].filter(q=>q[1]>.004).sort((p,q)=>p[0]-q[0])
  }
  const centre=q=>q.reduce((s,[x,w])=>s+x*w,0)/q.reduce((s,[,w])=>s+w,0);
  function measured(r,t){const L=r.light;let i=0;while(i<L.length-2&&L[i+1][0]<=t)i++;let u=L.length<2?0:clamp((t-L[i][0])/(L[i+1][0]-L[i][0]),0,1);if(u<1&&atOnce(r,frameAt(r,t)[0]))u=0;return L[i].map((v,k)=>lerp(v,L[Math.min(i+1,L.length-1)][k],u))}

  // --- The stage --------------------------------------------------------------
  const spot=(rgb)=>{const c=document.createElement("canvas");c.width=c.height=64;const g=c.getContext("2d"),G=g.createRadialGradient(32,32,0,32,32,32);
   G.addColorStop(0,`rgba(${rgb},.85)`);G.addColorStop(.45,`rgba(${rgb},.32)`);G.addColorStop(1,`rgba(${rgb},0)`);g.fillStyle=G;g.fillRect(0,0,64,64);return c};
  const UP=spot("255,205,95"),DOWN=spot("150,118,255"),LEVELS=7;
  function stage(){
   const r=now(),key=name(),[g,W,H]=fit($("MoveStage")),got=ready.get(key);
   const back=g.createLinearGradient(0,0,0,H);back.addColorStop(0,"#050f1a");back.addColorStop(1,"#0b2033");g.fillStyle=back;g.fillRect(0,0,W,H);
   if(!got){open(key);g.fillStyle="#bcd1df";g.font="13px system-ui,sans-serif";g.textAlign="center";g.fillText("Opening the film…",W/2,H/2);return}
   const {columns:C,rows:R,apart,first}=r.film,[i,u]=frameAt(r,clock),j=Math.min(i+1,r.film.t.length-1),here=shares(r,i,u),mid=centre(here);
   const whole=Math.max(...r.places.at(-1).map(q=>q[0])),wide=W<560?1.7:2.15,S=Math.min(W/wide,.56*H/Math.max(.6,Math.sin(pitch)));
   sight=whole<=1.3?whole/2:mid;                 // short trips fit in one view
   const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch),D=4.2;
   const see=(x,y,z=0)=>{const a=x-sight,X=a*cy-y*sy,Y=a*sy+y*cy,far=Y*cp-z*sp,k=D/(D+far);return [W/2+S*X*k,H*.47-S*(Y*sp+z*cp)*k,far,k]};
   const px=(v,dash=[],w=1,c="#ffffff30")=>{line(g,v,c,w,dash)};
   // Ruler and path, fixed to the sheet
   const lo=first[i]*apart,hi=(first[i]+C-1)*apart,edge=(R-1)/2*apart;
   px([see(lo,0).slice(0,2),see(hi,0).slice(0,2)],[3,6]);
   const near=Math.cos(yaw)>0?-1:1,y0=near*(edge+.05);px([see(lo,y0).slice(0,2),see(hi,y0).slice(0,2)],[],1.2,"#6f8a9b");
   g.font="11px system-ui,sans-serif";g.fillStyle="#bcd1df";g.textAlign="center";
   for(let x=Math.ceil(lo*4)/4;x<=hi+1e-9;x+=.25){const half=Math.abs(x*2-Math.round(x*2))<1e-6,a=see(x,y0),b=see(x,y0+near*(half?.05:.025));px([a.slice(0,2),b.slice(0,2)],[],1.2,"#6f8a9b");
    if(half){const c=see(x,y0+near*.12);if(c[0]>20&&c[0]<W-20)g.fillText(num(x,1)+(Math.abs(x)<1e-6?" start":" λ₀"),c[0],c[1]+4)}}
   // Every pair, between the two nearest frames. The light is a cos + b sin of its own fast turning.
   const [PX,PY,A,B]=got.parts,cos=Math.cos(TAU*turned),sin=Math.sin(TAU*turned),shift=first[j]-first[i],one=C*R;
   const gap=S*apart,thin=gap<13?2:1,L=apart*thin*.43,mean=see(mid,0)[2];
   const bins=[0,1].map(()=>[0,1].map(()=>Array.from({length:LEVELS},()=>[]))),glow=[],rings=[];
   for(let c=0;c<C;c++){
    const place=first[i]+c;if(thin>1&&(place&1))continue;
    const d=c-shift,both=d>=0&&d<C;
    for(let q=0;q<R;q++){
     const m=q-(R-1)/2;if(thin>1&&(m&1))continue;
     const a=i*one+c*R+q,b=both?j*one+d*R+q:a,at=k=>lerp(k[a],k[b],u);
     const x=place*apart,y=m*apart,vx=got.sign*at(PX),vy=got.sign*at(PY),lined=Math.hypot(vx,vy),up=got.sign*(at(A)*cos+at(B)*sin)/got.most;
     const o=see(x,y);if(o[0]<-20||o[0]>W+20||o[1]<-20||o[1]>H+20)continue;
     const fade=clamp(Math.min(c,C-1-c)/3+.15,0,1),tilt=1.15*Math.sign(up)*Math.sqrt(Math.min(1,Math.abs(up)));
     if(Math.abs(up)>.015)glow.push([o,up*fade]);
     const n=lined>1e-6?1/lined:0,h=L*Math.cos(tilt),dx=vx*n*h,dy=vy*n*h,dz=L*Math.sin(tilt);
     const p=see(x+dx,y+dy,dz),s=see(x-dx,y-dy,-dz),level=Math.min(LEVELS-1,Math.floor(LEVELS*fade*(.1+.9*Math.min(1,(lined/.55)**.6))));
     bins[o[2]>mean?0:1][0][level].push(o,p);bins[o[2]>mean?0:1][1][level].push(o,s);
     if(m===(thin>1?4:3)&&place%8===0)rings.push([o,x])
    }
   }
   if($("MoveGlow").checked){
    g.globalCompositeOperation="lighter";const size=gap*thin*4.4;
    for(const [o,up] of glow){g.globalAlpha=.55*Math.min(1,Math.abs(up))**.75;const w=size*o[3],h=w*Math.max(.35,sp);g.drawImage(up>0?UP:DOWN,o[0]-w/2,o[1]-h/2,w,h)}
    g.globalAlpha=1;g.globalCompositeOperation="source-over"
   }
   const needles=side=>{if(!$("MovePairs").checked)return;g.lineCap="round";
    for(const [half,color] of [[1,"#7fc4ff"],[0,"#ff8f7d"]])bins[side][half].forEach((v,l)=>{
     if(!v.length)return;g.globalAlpha=.22+.78*(l+.5)/LEVELS;g.strokeStyle=color;g.lineWidth=clamp(gap*thin*.13,1.5,4);g.beginPath();
     for(let k=0;k<v.length;k+=2){g.moveTo(v[k][0],v[k][1]);g.lineTo(v[k+1][0],v[k+1][1])}g.stroke()});
    g.globalAlpha=1;g.lineCap="butt"};
   needles(0);
   const ends=here.map(q=>see(q[0],0)),split=here.length>1&&Math.hypot(ends[0][0]-ends.at(-1)[0],ends[0][1]-ends.at(-1)[1])>44;
   for(const [x,s] of here){
    const [X,Y,,k]=see(x,0),q=clamp(S*.05,9,18)*k*Math.sqrt(s),G=g.createRadialGradient(X,Y,1,X,Y,q*4);
    G.addColorStop(0,`rgba(120,180,255,${.55*s})`);G.addColorStop(1,"rgba(120,180,255,0)");g.fillStyle=G;g.beginPath();g.arc(X,Y,q*4,0,7);g.fill();
    g.globalAlpha=.25+.75*s;g.fillStyle="#3d7dd8";g.beginPath();g.arc(X,Y,q,0,7);g.fill();g.strokeStyle="#fff";g.lineWidth=2;g.beginPath();g.moveTo(X-q*.45,Y);g.lineTo(X+q*.45,Y);g.stroke();g.globalAlpha=1;
    if(split){g.fillStyle="#fff";g.font="600 12px system-ui,sans-serif";g.textAlign="center";g.fillText(pct(s,0),X,Y-q-9)}
   }
   needles(1);
   g.strokeStyle="#ffffffd0";g.lineWidth=1.5;for(const [o] of rings){g.beginPath();g.arc(o[0],o[1],gap*thin*.62*o[3],0,7);g.stroke()}
   g.textAlign="left";g.font="600 12px system-ui,sans-serif";
   if(!dragged){g.fillStyle="#8fa9b8";g.font="11px system-ui,sans-serif";g.fillText("Drag to look from another side",14,22)}
   if(r.failed!==null&&clock>=end(r)-1e-6){g.fillStyle="#081928d8";g.fillRect(W/2-150,14,300,34);g.fillStyle="#ffb36f";g.textAlign="center";g.font="600 15px system-ui,sans-serif";g.fillText("The pairs broke at "+num(r.failed,0)+" T₀",W/2,36)}
  }

  // --- The readings beside it ---------------------------------------------------
  const kept=key=>films[key].light.at(-1)[1];
  // Energy of the charge's own field at rest, and of the light at the start. Every film has the same charge and light.
  const RUN=gradual.runs["timed/2.3"],LIGHT=RUN.rows[0][GC.energy]-RUN.rows[0][GC.bare_energy],OWN=RUN.rest/LIGHT;
  const times=v=>v<9.5?num(Math.max(0,v),1):Number(v.toPrecision(2)).toLocaleString("en-GB");
  function verdict(){
   const key=name(),r=films[key],left=pct(kept(key),0);
   if(r.failed!==null)return "These steps keep time with the ringing of the charge’s own field, so each one adds to the last. After "+num(r.failed,0)+" T₀ some pairs are pushed past full alignment, and the model stops making sense.";
   if(way==="tiny"){
    const v=SPEEDS[$("MoveSpeed").value],limit=num(TOPSPEED,1)+"%";
    return v<.7*TOPSPEED?`${left} of the light is still there at the end. No pair has left its place. Each one only turned, and the pattern formed again further on.`:
     v<TOPSPEED?`Only ${left} is still there at the end. The predicted limit is ${limit} of light speed, and this is close enough for much of the light to be carried off.`:
     `Too fast. Above ${limit} of light speed, waves in open space can keep pace with the light and carry it off. Only ${left} is still there at the end.`
   }
   if(way==="long"){
    return `The charge drains from one place as it builds up at the next. Halfway, neither has enough to hold the light firmly, so each step loses some. ${left} is still there at the end, against ${pct(kept("tiny/"+$("MovePace").value),0)} with tiny steps at the same speed.`
   }
   if(way==="four")return $("MoveOrder").value==="follow"?`Four jumps of a whole wavelength, one every 5 T₀. ${left} of the light is there after all four, about the same as after one, because each new electron brings its own.`:
    "The jumps come every 5 T₀, but each new electron’s light starts at a random point in its turn, so it is usually out of step with the old. The charge always has its full light, but some is left behind at each jump and drifts away.";
   const light=$("MoveLight").value;
   if(light==="old")return "The charge arrives without its light. The two places are too far apart for the light to cross in the 2 T₀ that the jump takes, and with no charge to hold it, it spreads out and is gone.";
   if(light==="follow")return `The new pair’s light builds up with it, in step with the old. ${left} is there at the end. The jolt leaves the charge’s own field shaking, and you can see the ripples run out.`;
   const late=+$("MoveLate").value;
   return late?`The new light arrives in full, but it doesn’t cancel the old. About ${num(spare(r),1)}× the light it started with is left behind, and drifts off with nothing to hold it.`:
    "A pair arrives with its whole field and its light already in place, exactly in step. The old electron and its light are cancelled, and everything simply appears one wavelength further on."
  }
  function readings(){
   const r=now(),m=measured(r,clock),[i,u]=frameAt(r,clock),q=shares(r,i,u);
   // Light can't grow by itself. More than there was means that shaking pairs have traded energy with it.
   const known=m[1]<=1.08,most=Math.max(1,...r.light.map(p=>p[2])),scale=known?100/most:0;$("MoveKept").textContent=known?pct(m[1],0):"can’t tell";
   $("MoveWith").style.width=scale*clamp(m[1],0,most)+"%";$("MoveElse").style.width=scale*clamp(m[2]-m[1],0,most)+"%";
   $("MoveClock").textContent=num(clock,1)+" T₀";$("MoveGone").textContent=num(centre(q),2)+" λ₀";
   $("MoveShake").textContent=q.length>1?"being handed on":m[3]*OWN<.05?"none":`${m[3]<.0005?"under 0.1%":pct(m[3],m[3]<.1?1:0)} of its energy, ${times(m[3]*OWN)}× the light’s`;
   const [g,W,H]=fit($("MoveChart")),all=family(),T=Math.max(...all.map(([k])=>end(films[k]))),step=T>60?25:T>40?10:5,xt=[];for(let t=0;t<=T+1e-6;t+=step)xt.push(t);
   const a=axes(g,W,H,{x0:0,x1:T*LABELS[way],y0:0,y1:1.15,yt:[0,.25,.5,.75,1],yf:v=>pct(v,0),xt,xl:"Time · T₀"}),here=name();
   g.save();g.beginPath();g.rect(a.L,a.T-4,W-a.L,a.bottom-a.T+8);g.clip();
   const ends=[];
   for(const [k,label] of [...all].sort((p,q)=>(p[0]===here)-(q[0]===here))){
    const L=films[k].light,on=k===here,z=L.at(-1);line(g,L.map(p=>[a.x(p[0]),a.y(p[1])]),css(on?"--sea":"--sub"),on?3:1.2);
    if(films[k].failed!==null){g.strokeStyle=css("--amber");g.lineWidth=2.4;const X=a.x(z[0]),Y=clamp(a.y(z[1]),a.T+5,a.bottom);g.beginPath();g.moveTo(X-5,Y-5);g.lineTo(X+5,Y+5);g.moveTo(X-5,Y+5);g.lineTo(X+5,Y-5);g.stroke()}
    ends.push([a.y(clamp(z[1],0,1.1)),label,on])
   }
   g.restore();
   // Labels at the ends of the lines, pushed apart where they would touch
   ends.sort((p,q)=>p[0]-q[0]);for(let k=1;k<ends.length;k++)ends[k][0]=Math.max(ends[k][0],ends[k-1][0]+12);
   const past=ends.length?ends.at(-1)[0]-a.bottom+6:0;if(past>0)for(const q of ends)q[0]-=past;
   g.textAlign="left";for(const [y,label,on] of ends){g.font=(on?"700":"400")+" 11px system-ui,sans-serif";g.fillStyle=css(on?"--sea":"--sub");g.fillText(label,a.x(T)+5,y+4)}
   line(g,[[a.x(clock),a.T],[a.x(clock),a.bottom]],css("--ink"),1);g.fillStyle=css("--ink");g.beginPath();g.arc(a.x(clock),a.y(clamp(m[1],0,1.15)),4.5,0,7);g.fill();
   chartSpan=T*LABELS[way]
  }
  let chartSpan=100;const LABELS={tiny:1.09,long:1.42,jump:1.52,four:1.36};    // room on the right of the chart for them
  function controls(){
   for(const k of ["tiny","long","jump","four"])$("Move_"+k).hidden=k!==way;press("MoveWay",b=>b.dataset.k===way);
   $("MoveSpeedOut").textContent=SPEEDS[$("MoveSpeed").value]+"% of light speed";$("MoveSpeed").setAttribute("aria-valuetext",$("MoveSpeedOut").textContent);
   $("MoveLateBox").hidden=$("MoveLight").value!=="new";$("MoveLateOut").textContent=LATE_SAY[$("MoveLate").value];$("MoveLate").setAttribute("aria-valuetext",LATE_SAY[$("MoveLate").value]);
   $("MoveSeek").max=end(now());$("MoveSide").textContent=pitch>1.3?"At an angle":"From above";
   $("MoveVerdict").textContent=verdict();
   const f=now().f,shown=pace();
   $("MoveHonest").textContent=`Recorded in 3D. This is the sheet of pairs the charge moves in, with one drawn every 1/16 λ₀. Brighter ones are more fully lined up. The light really tips them by ${num(100*ready.get(name())?.most||2,0)} parts in 100 at most, so the tilt is drawn far larger, and weak light more so. It turns ${num(f,1)} times in each T₀${shown<f*rate()-1e-6?`, slowed here to ${num(shown,1)} turns a second so you can follow it`:""}.${way==="jump"||way==="four"?" The ringing of the charge’s own field is sampled twice in each T₀, so its ripples look slower than they are.":""}`
  }
  const rate=()=>+$("MoveRate").value,pace=()=>Math.min(now().f*rate(),.7);
  function choose(){
   const none=$("MoveStep").value==="0.2";$("MovePace").options[1].disabled=none;if(none)$("MovePace").value="1";     // not run
   const key=name();if(key!==opened){opened=key;clock=0;$("MoveSeek").value=0}
   open(key);controls();clock=Math.min(clock,end(now()));if(!root.hidden)draw()
  }
  function draw(){stage();readings();controls();limits();beats();inStep()}
  function tick(dt){
   if(!ready.has(name()))return true;           // wait for the film
   turned+=dt*pace();const last=end(now());clock=Math.min(last,clock+dt*rate());$("MoveSeek").value=clock;stage();readings();return clock<last
  }
  function start(){if(clock>=end(now())-1e-6){clock=0;$("MoveSeek").value=0}}

  // --- What limits the speed ------------------------------------------------------
  const wave=k=>M.w0*k/Math.sqrt(M.w0**2+k*k+(REACH*k*k)**2)/TAU;     // turns per T0 of a wave in open space
  const heldRate=(law,align)=>rates.find(q=>q[0]===law&&q[1]===align)[2];
  const colour=({config:c})=>!c.beta?"--amber":c.align<.9?"--lilac":c.law==="barrier"?"--blue":"--sea";
  const TINY=Object.values(handover.runs).filter(r=>!r.config.jump&&!r.config.flip&&r.failed===null).map(r=>({over:r.config.speed/r.limit,limit:r.limit,left:r.rows.at(-1)[CC.near]/r.rows[0][CC.near],
   color:colour(r)})).sort((p,q)=>(p.color==="--lilac")-(q.color==="--lilac"));
  function limits(){
   const v=$("LimitSpeed").value/100,law=$("LimitLaw").value,align=+$("LimitAlign").value,f=heldRate(law,align),limit=handover.trade.find(q=>q[0]===law&&q[1]===align)[2];
   $("LimitSpeedOut").textContent=pct(v,1);
   const [g,W,H]=fit($("LimitWaves")),top=Math.max(2.8,f+.25),a=axes(g,W,H,{x0:0,x1:60,y0:1,y1:top,yt:[1,1.5,2,2.5,3,3.5].filter(t=>t<=top),yf:t=>t,xt:[0,2,4,6,8].map(t=>t*TAU),xf:t=>num(t/TAU,0),xl:"Waves per λ₀"});
   const ks=Array.from({length:241},(_,i)=>i/4),need=k=>f-v*k/TAU,curve=ks.filter(k=>wave(k)>=1);
   g.fillStyle=css("--blband");g.beginPath();g.moveTo(a.x(curve[0]),a.bottom);for(const k of curve)g.lineTo(a.x(k),a.y(wave(k)));g.lineTo(a.x(60),a.bottom);g.fill();
   line(g,curve.map(k=>[a.x(k),a.y(wave(k))]),css("--blue"),2.6);
   const below=ks.filter(k=>need(k)>=1);line(g,below.map(k=>[a.x(k),a.y(need(k))]),css("--sea"),2.6);
   const crossing=ks.filter(k=>k>0&&wave(k)>=need(k));
   if(crossing.length)line(g,crossing.filter(k=>wave(k)>=1).map(k=>[a.x(k),a.y(wave(k))]),css("--amber"),5);
   g.fillStyle=css("--sea");g.textAlign="left";g.font="600 11px system-ui,sans-serif";g.fillText("held light",a.x(0)+6,a.y(f)-7);
   $("LimitNote").textContent=v<limit-5e-4?`Limit for this charge: ${pct(limit,1)} of light speed. At ${pct(v,1)} the line stays clear of the curve, so the light has no way out.`:
    v<limit+5e-4?`The line has just reached the curve. ${pct(limit,1)} of light speed is the limit for this charge.`:
    `Above the limit of ${pct(limit,1)}. The waves marked in amber keep pace with the light, so it leaks away.`;
   const [h,w,t]=fit($("LimitKept")),b=axes(h,w,t,{x0:0,x1:1.8,y0:0,y1:1.05,yt:[0,.25,.5,.75,1],yf:q=>pct(q,0),xt:[0,.5,1,1.5],xl:"Speed ÷ predicted limit"});
   line(h,[[b.x(1),b.T],[b.x(1),b.bottom]],css("--sub"),1.4,[4,4]);h.fillStyle=css("--sub");h.textAlign="left";h.font="11px system-ui,sans-serif";h.fillText("limit",b.x(1)+5,b.T+10);
   h.strokeStyle=css("--blpaper");h.lineWidth=1.2;for(const q of TINY){h.fillStyle=css(q.color);h.beginPath();h.arc(b.x(q.over),b.y(q.left),5,0,7);h.fill();h.stroke()}
   const x=v/limit;if(x<=1.8){line(h,[[b.x(x),b.bottom-8],[b.x(x),b.bottom]],css("--ink"),3)}
  }

  // --- Steps in time with the ringing: the same sum as builds_up() in gradual.py -------------------
  const PUSH=400;
  function jolts(jump,times){
   // For each swing: the energy one full jolt would leave, and every jolt as an arrow, turned to match the swing it meets.
   const [whole,near,far]=gradual.ringing;
   return [1,3].map(i=>{
    const f=whole[i],a=near[i],slowed=(f-a)*(jump/near[0])**Math.log2((f-far[i])/(f-a)),turns=new Float64Array(PUSH+1),known=new Map();
    const speed=u=>f-slowed*4*(3*u*u-2*u**3)*(1-3*u*u+2*u**3);
    for(let k=1;k<=PUSH;k++)turns[k]=turns[k-1]+(speed((k-1)/PUSH)+speed(k/PUSH))/2/PUSH;
    const all=turns[PUSH],arrows=[];let angle=0;
    for(const t of times){
     if(!known.has(t)){let x=0,y=0;for(let k=1;k<PUSH;k++){const u=k/PUSH,c=6*u*(1-u)/PUSH,p=-TAU*(all-turns[k])*t;x+=c*Math.cos(p);y+=c*Math.sin(p)}known.set(t,[x,y])}
     angle+=TAU*all*t;const [x,y]=known.get(t),c=Math.cos(angle),s=Math.sin(angle);arrows.push([x*c-y*s,x*s+y*c])
    }
    return {f,energy:whole[i+1]*jump*jump/LIGHT,arrows}
   })
  }
  function most(swings){const n=swings[0].arrows.length,at=swings.map(()=>[0,0]);let top=0;
   for(let k=0;k<n;k++){let e=0;swings.forEach((s,i)=>{at[i][0]+=s.arrows[k][0];at[i][1]+=s.arrows[k][1];e+=s.energy*(at[i][0]**2+at[i][1]**2)});top=Math.max(top,e)}return top}
  const hops=t=>Math.round(2/(.02*t));             // 2 wavelengths in all, at 2% of light speed
  const EXPECT=Array.from({length:181},(_,i)=>2.2+i*.005).map(t=>[t,most(jolts(.02*t,Array(hops(t)).fill(t)))]);
  const BEATS=["timed/2.3","timed/2.46","walk/0.05/2.5","timed/2.7","timed/2.87","timed/2.9"].map(k=>{const r=gradual.runs[k];return [r.config.fade,r.failed===null?r.rows.at(-1)[GC.bare_energy]/LIGHT:null,stays(k)]});
  let seed=1;
  function shuffled(t,n){let s=seed*7919;const roll=()=>(s=Math.imul(s^s>>>15,0x2c1b3c6d)+0x9e3779b9|0,((s^s>>>13)>>>0)/2**32),v=Array.from({length:n},()=>.5+roll()),k=n/v.reduce((a,b)=>a+b);return v.map(x=>t*x*k)}
  function beats(){
   const t=+$("BeatTime").value,random=$("BeatRandom").checked,n=hops(t),swings=jolts(.02*t,random?shuffled(t,n):Array(n).fill(t)),top=most(swings);
   $("BeatTimeOut").textContent=num(t,2)+" T₀";$("BeatShuffle").hidden=!random;
   const [g,W,H]=fit($("BeatChain"));g.fillStyle="#081928";g.fillRect(0,0,W,H);
   swings.forEach((q,i)=>{
    const pts=[[0,0]];for(const v of q.arrows){const p=pts.at(-1);pts.push([p[0]+v[0],p[1]+v[1]])}
    // Turn the chain so that its end lies to the right, and keep it in its own half
    const z=pts.at(-1),angle=Math.atan2(z[1],z[0]),c=Math.cos(-angle),s=Math.sin(-angle),flat=pts.map(([x,y])=>[x*c-y*s,x*s+y*c]);
    // Each chain is drawn as large as its half of the box allows
    const size=q.arrows.reduce((m,v)=>m+Math.hypot(...v),0)/n,span=k=>Math.max(...flat.map(p=>p[k]))-Math.min(...flat.map(p=>p[k])),zoom=Math.min((W-60)/span(0),H*.27/span(1),26/size);
    for(const p of flat){p[0]*=zoom;p[1]*=zoom}
    const xs=flat.map(p=>p[0]),ys=flat.map(p=>p[1]),X=W/2-(Math.min(...xs)+Math.max(...xs))/2,Y=H*(.31+.48*i)-(Math.min(...ys)+Math.max(...ys))/2;
    g.fillStyle="#bcd1df";g.font="12px system-ui,sans-serif";g.textAlign="left";g.fillText(`${i?"Faster":"Slower"} ringing, ${num(q.f,2)} turns per T₀: adds up to ${num(Math.hypot(...z)/size,1)} jolts`,14,H*(.06+.47*i)+8);
    g.strokeStyle=g.fillStyle=i?"#ffb36f":"#7fe0d2";g.lineWidth=2;for(let m=1;m<flat.length;m++)arrow(g,X+flat[m-1][0],Y+flat[m-1][1],X+flat[m][0],Y+flat[m][1],4);
    g.strokeStyle="#fff";g.lineWidth=1.4;g.setLineDash([4,4]);g.beginPath();g.moveTo(X,Y);g.lineTo(X+flat.at(-1)[0],Y+flat.at(-1)[1]);g.stroke();g.setLineDash([])
   });
   $("BeatNote").textContent=`${n} jolts, one arrow each. ${top>3?"Many point the same way, so the ringing builds up":top>.3?"Some point the same way, so the ringing builds a little":"They curl round and cancel, so little ringing builds up"}: ${top<.01?"under 0.01":"at most "+(top<.095?num(top,2):num(top,top<9.5?1:0))}× the light’s energy.${random?" At random times no swing is fed for long.":""}`;
   const [h,w1,h1]=fit($("BeatChart")),y0=.005,a=axes(h,w1,h1,{x0:2.2,x1:3.1,y0,y1:200,log:true,yt:[.01,.1,1,10,100],yf:v=>v+"×",xt:[2.2,2.4,2.6,2.8,3],xl:"Time between steps · T₀"});
   line(h,EXPECT.map(([x,e])=>[a.x(x),a.y(clamp(e,y0,200))]),css("--line"),2.6);
   for(const [x,left] of BEATS){
    if(left===null){h.strokeStyle=css("--amber");h.lineWidth=3;const X=a.x(x),Y=a.T+8;h.beginPath();h.moveTo(X-6,Y-6);h.lineTo(X+6,Y+6);h.moveTo(X-6,Y+6);h.lineTo(X+6,Y-6);h.stroke();h.fillStyle=css("--amber");h.textAlign="center";h.font="600 11px system-ui,sans-serif";h.fillText("broke",X,Y+20)}
    else{h.fillStyle=css("--sea");h.beginPath();h.arc(a.x(x),a.y(Math.max(left,y0)),5.5,0,7);h.fill()}
   }
   line(h,[[a.x(t),a.T],[a.x(t),a.bottom]],css("--ink"),1);h.fillStyle=css("--ink");h.beginPath();h.arc(a.x(t),a.y(clamp(top,y0,200)),4,0,7);h.fill()
  }

  // --- New light, old light ------------------------------------------------------------
  const spare=r=>Math.max(0,...r.light.map(p=>p[2]-p[1])),SEEN=LATE.map(q=>[q,spare(films["jump/"+q])]);
  function inStep(){
   const late=+$("StepLate").value,left=4*Math.sin(Math.PI*late)**2;$("StepLateOut").textContent=num(late,2)+" turns";
   const [g,W,H]=fit($("StepWaves")),a=axes(g,W,H,{x0:0,x1:2,y0:-2.1,y1:2.1,yt:[-1,0,1],yf:v=>v===0?"0":"",xt:[0,.5,1,1.5,2],xl:"Turns of the light"}),X=Array.from({length:161},(_,i)=>i/80);
   const old=x=>Math.sin(TAU*x),opposite=x=>-Math.sin(TAU*(x-late));
   g.fillStyle=css("--amber");g.globalAlpha=.2;g.beginPath();g.moveTo(a.x(0),a.y(0));for(const x of X)g.lineTo(a.x(x),a.y(old(x)+opposite(x)));g.lineTo(a.x(2),a.y(0));g.fill();g.globalAlpha=1;
   line(g,X.map(x=>[a.x(x),a.y(old(x))]),css("--sea"),2);line(g,X.map(x=>[a.x(x),a.y(opposite(x))]),css("--lilac"),2,[6,4]);line(g,X.map(x=>[a.x(x),a.y(old(x)+opposite(x))]),css("--amber"),3.4);
   const [h,w,t]=fit($("StepCurve")),b=axes(h,w,t,{x0:0,x1:1,y0:0,y1:4.4,yt:[0,1,2,3,4],yf:v=>v+"×",xt:[0,.25,.5,.75,1],xl:"Out of step by · turns"});
   line(h,Array.from({length:101},(_,i)=>[b.x(i/100),b.y(4*Math.sin(Math.PI*i/100)**2)]),css("--amber"),2.4);
   for(const [q,seen] of SEEN){h.fillStyle=css("--sea");h.beginPath();h.arc(b.x(q),b.y(clamp(seen,0,4.4)),5.5,0,7);h.fill()}
   line(h,[[b.x(late),b.T],[b.x(late),b.bottom]],css("--ink"),1);h.fillStyle=css("--ink");h.beginPath();h.arc(b.x(late),b.y(left),4.5,0,7);h.fill();
   $("StepNote").textContent=(left<.05?"The two cancel. Nothing is left behind, so the electron seems to jump “without absorbing or emitting photons”, as Fleming says it can.":`The light left behind carries ${num(left,1)}× the energy the electron held.`)+" The dots are the most seen in 3D runs, at samples taken after the jump."
  }

  // --- Setting up -------------------------------------------------------------------------
  function setup(){
   for(const b of $("MoveWay").children)b.onclick=()=>{way=b.dataset.k;$("MoveRate").value=way==="tiny"||way==="long"?"8":way==="four"?"2":"1";choose()};
   for(const k of ["MoveSpeed","MoveStep","MovePace","MoveLight","MoveLate","MoveOrder"])$(k).oninput=()=>{
    if(k==="MoveSpeed"){$("LimitSpeed").value=SPEEDS[$(k).value];$("LimitLaw").value="share";$("LimitAlign").value="0.9"}
    if(k==="MoveLate")$("StepLate").value=LATE[$(k).value];
    choose()};
   $("MoveSeek").oninput=()=>{clock=+$("MoveSeek").value;turned=now().f*clock%1;draw()};
   $("MoveRate").onchange=controls;for(const k of ["MovePairs","MoveGlow"])$(k).onchange=()=>stage();
   $("MoveSide").onclick=()=>{if(pitch>1.3){pitch=.62;yaw=-.42}else{pitch=Math.PI/2;yaw=0}stage();controls()};
   $("MoveChart").onpointerdown=e=>{const r=e.target.getBoundingClientRect();clock=clamp((e.clientX-r.left-46)/(r.width-58)*chartSpan,0,end(now()));$("MoveSeek").value=clock;draw()};
   const c=$("MoveStage");let from=null;
   const turn=(dx,dy)=>{dragged=true;yaw+=dx;pitch=clamp(pitch+dy,.12,Math.PI/2);stage();$("MoveSide").textContent=pitch>1.3?"At an angle":"From above"};
   c.onpointerdown=e=>{from=[e.clientX,e.clientY];c.setPointerCapture(e.pointerId)};c.onpointerup=c.onpointercancel=()=>{from=null};
   c.onpointermove=e=>{if(!from)return;turn((e.clientX-from[0])*.006,(e.clientY-from[1])*.006);from=[e.clientX,e.clientY]};
   c.onkeydown=e=>{const d={ArrowLeft:[-.08,0],ArrowRight:[.08,0],ArrowUp:[0,.08],ArrowDown:[0,-.08]}[e.key];if(d){e.preventDefault();turn(...d)}};
   for(const v of [.3,.5,.6,.7,.8,.9,.95])$("LimitAlign").add(new Option(pct(v,0),String(v),v===.9,v===.9));
   for(const k of ["LimitSpeed","LimitAlign","LimitLaw"])$(k).oninput=limits;
   for(const k of ["BeatTime","BeatRandom"])$(k).oninput=beats;$("BeatShuffle").onclick=()=>{seed++;beats()};$("StepLate").oninput=inStep;
   $("LimitLow").textContent=pct(Math.min(...TINY.map(q=>q.limit)),1);$("LimitHigh").textContent=pct(Math.max(...TINY.map(q=>q.limit)),0);
   $("MoveRate").value="8";choose()
  }
  // From a link: "jump" opens a jump with new light in step
  function show(part){const b=[...$("MoveWay").children].find(b=>b.dataset.k===part);if(!b)return;if(part==="jump"){$("MoveLight").value="new";$("MoveLate").value="0"}b.click()}
  return {draw,tick,start,setup,show}
 })();
