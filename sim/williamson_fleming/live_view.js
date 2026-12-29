 // --- Try it live: a flat world, worked out in the browser as you watch --------------------------------------------
 const live=(()=>{
  const F=flatWorld,TAU=2*Math.PI;
  const CAPS=[.25,.5,1,1.5,2,3,5,8,15],ALIGN=[.5,.6,.7,.8,.85,.9,.95],SIZES=[2,5,10,20,30,40,50];
  const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
  let worker=null,seen=null,kind="one",auto=true,view=.95,cam=[0,0],turned=0,rows=[],reach=0,held=false,which=0,goal=null,jumps=[],id=0;
  const light=()=>{const m=+$("LiveTurn").value,a=ALIGN[$("LiveAlign").value],q=F.lights.find(l=>l.align===a&&l.m===m);return {m,f:q.f,limit:q.limit,shape:q.u.map((u,i)=>[i*F.apart,u])}};
  const cap=()=>CAPS[$("LiveCap").value]/100;
  const settings=()=>({kind,align:ALIGN[$("LiveAlign").value],size:SIZES[$("LiveSize").value]/100,cap:cap(),pace:+$("LivePace").value,way:1,gap:{alike:.6,unlike:1.2}[kind]??0});
  // A picture of an earlier world may still be on show just after a new one is begun. Nothing may be aimed by it.
  const current=()=>seen?.id===id?seen:null;
  function begin(){
   if(!worker){
    worker=new Worker(URL.createObjectURL(new Blob([flatSource],{type:"text/javascript"})));
    worker.onmessage=({data})=>{
     worker.postMessage({seen:true});if(data.id!==id)return;
     seen=data;if(data.share){const s=data.share.length?data.share:[data.all];if(!rows.length||data.t-rows.at(-1)[0]>.15)rows.push([data.t,s[0],s[1]??0,data.speed])}
     if(rows.length>1200)rows.splice(0,rows.length-1200);
     if(mode!==11)return;                    // a late picture mustn't stop another view
     if(data.broke!==null&&playing)pause();
     if(!playing&&!root.hidden)draw()}
   }
   rows=[];jumps=[];cam=[0,0];goal=auto&&kind==="one"?{which:0,x:1e6,y:0}:null;reach=SIZES[$("LiveSize").value]/100;
   worker.postMessage({light:light(),set:settings(),begin:++id,goal})
  }

  // --- The stage ---------------------------------------------------------------------------------
  const n=64,FINE=3,big=document.createElement("canvas");big.width=big.height=n*FINE;
  const picture=big.getContext("2d").createImageData(n*FINE,n*FINE),W4=Array.from({length:FINE},(_,k)=>{const t=k/FINE;return [(1-t)**3/6,(3*t**3-6*t*t+4)/6,(-3*t**3+3*t*t+3*t+1)/6,t**3/6]});
  /** Paints the light, smoothed between the places where it is known. */
  function glow(up){
   const rowsOf=new Float32Array(n*FINE*n),P=picture.data;
   for(let i=0;i<n;i++)for(let k=0;k<FINE;k++){const w=W4[k],o=(i*FINE+k)*n,a=((i+n-1)%n)*n,b=i*n,c=((i+1)%n)*n,d=((i+2)%n)*n;for(let j=0;j<n;j++)rowsOf[o+j]=w[0]*up[a+j]+w[1]*up[b+j]+w[2]*up[c+j]+w[3]*up[d+j]}
   const N=n*FINE;
   for(let I=0;I<N;I++)for(let j=0;j<n;j++)for(let k=0;k<FINE;k++){const w=W4[k],o=I*n,v=w[0]*rowsOf[o+(j+n-1)%n]+w[1]*rowsOf[o+j]+w[2]*rowsOf[o+(j+1)%n]+w[3]*rowsOf[o+(j+2)%n];
    // The picture's rows run from far (large y) to near.
    const q=4*((N-1-(j*FINE+k))*N+I),s=Math.min(1,Math.abs(v));P[q]=v>0?255:150;P[q+1]=v>0?205:118;P[q+2]=v>0?95:255;P[q+3]=235*s**.7}
   big.getContext("2d").putImageData(picture,0,0)
  }
  let S=1,box=[0,0];
  const see=(x,y,z=0)=>[box[0]/2+S*(x-cam[0]),box[1]/2-S*((y-cam[1])*Math.sin(view)+z*Math.cos(view))];
  function stage(){
   const [g,W,H]=fit($("LiveStage"));box=[W,H];const back=g.createLinearGradient(0,0,0,H);back.addColorStop(0,"#050f1a");back.addColorStop(1,"#0b2033");g.fillStyle=back;g.fillRect(0,0,W,H);
   if(!seen){g.fillStyle="#bcd1df";g.font="13px system-ui,sans-serif";g.textAlign="center";g.fillText("Starting…",W/2,H/2);return}
   const {fields:[px,py,a,b],origin,charges}=seen,L=4,h=L/n;
   S=Math.max(W/3.1,H/(3.1*Math.sin(view)));
   const c=Math.cos(TAU*turned),s=Math.sin(TAU*turned),up=new Float32Array(n*n);for(let i=0;i<n*n;i++)up[i]=-(a[i]*c+b[i]*s)/reach;
   if($("LiveGlow").checked){glow(up);const [X,Y]=see(origin[0]-L/2,origin[1]+L/2);g.globalCompositeOperation="lighter";g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(big,X-S*h/2/FINE,Y,S*L,S*L*Math.sin(view));g.globalCompositeOperation="source-over"}
   // A ruler along the way that a charge is carried
   g.font="11px system-ui,sans-serif";g.textAlign="center";const lo=cam[0]-W/2/S,hi=cam[0]+W/2/S,y=cam[1]-(H/2-34)/S/Math.sin(view);
   line(g,[see(lo,y),see(hi,y)],"#6f8a9b",1.2);for(let x=Math.ceil(lo*4);x<=hi*4;x++){const p=see(x/4,y);line(g,[p,[p[0],p[1]+(x%2?4:8)]],"#6f8a9b",1.2);if(x%2===0&&p[0]>24&&p[0]<W-24){g.fillStyle="#bcd1df";g.fillText(x?num(x/4,1)+" λ₀":"start",p[0],p[1]+20)}}
   for(const j of jumps){const p=see(j[0],j[1]),q=see(j[2],j[1]),m=(p[0]+q[0])/2;g.strokeStyle="#ffffff80";g.setLineDash([4,4]);g.lineWidth=1.4;g.beginPath();g.moveTo(...p);g.quadraticCurveTo(m,p[1]-70,...q);g.stroke();g.setLineDash([])}
   if($("LivePairs").checked){
    const LEVELS=7,bins=[0,1].map(()=>Array.from({length:LEVELS},()=>[])),len=.92*h,i0=Math.round(origin[0]/h),j0=Math.round(origin[1]/h);
    for(let i=0;i<n;i++){if((i+i0)&1)continue;for(let j=0;j<n;j++){if((j+j0)&1)continue;const o=i*n+j,X=(i-n/2)*h+origin[0],Y=(j-n/2)*h+origin[1],at=see(X,Y);if(at[0]<-15||at[0]>W+15||at[1]<-15||at[1]>H-26)continue;
     const vx=-px[o],vy=-py[o],lined=Math.hypot(vx,vy),u=up[o],tilt=1.15*Math.sign(u)*Math.sqrt(Math.min(1,Math.abs(u))),k=lined>1e-6?len*Math.cos(tilt)/lined:0,z=len*Math.sin(tilt);
     const level=Math.min(LEVELS-1,Math.floor(LEVELS*(.1+.9*Math.min(1,(lined/.55)**.6))));bins[0][level].push(at,see(X+k*vx,Y+k*vy,z));bins[1][level].push(at,see(X-k*vx,Y-k*vy,-z))}}
    g.lineCap="round";g.lineWidth=clamp(S*h*.24,1.5,4);[["#7fc4ff",1],["#ff8f7d",0]].forEach(([color,half])=>bins[half].forEach((v,l)=>{if(!v.length)return;g.globalAlpha=.22+.78*(l+.5)/LEVELS;g.strokeStyle=color;g.beginPath();for(let k=0;k<v.length;k+=2){g.moveTo(...v[k]);g.lineTo(...v[k+1])}g.stroke()}));
    g.globalAlpha=1;g.lineCap="butt"
   }
   if(goal&&goal.x<1e5){const [X,Y]=see(goal.x,goal.y);g.strokeStyle="#ffffffb0";g.lineWidth=1.5;g.setLineDash([3,4]);g.beginPath();g.ellipse(X,Y,15,15*Math.sin(view),0,0,7);g.stroke();g.setLineDash([])}
   if(charges.length>1&&document.activeElement===$("LiveStage")){const [X,Y]=see(charges[which].x,charges[which].y);g.strokeStyle="#fff";g.lineWidth=1.5;g.beginPath();g.ellipse(X,Y,21,21*Math.sin(view),0,0,7);g.stroke()}
   for(const q of charges){const [X,Y]=see(q.x,q.y),r=clamp(S*.042,9,16),color=q.sign<0?"255,150,130":"120,180,255",G=g.createRadialGradient(X,Y,1,X,Y,r*4);G.addColorStop(0,`rgba(${color},.55)`);G.addColorStop(1,`rgba(${color},0)`);g.fillStyle=G;g.beginPath();g.arc(X,Y,r*4,0,7);g.fill();
    g.fillStyle=q.sign<0?"#d8553d":"#3d7dd8";g.beginPath();g.arc(X,Y,r,0,7);g.fill();g.strokeStyle="#fff";g.lineWidth=2;g.beginPath();g.moveTo(X-r*.45,Y);g.lineTo(X+r*.45,Y);if(q.sign<0){g.moveTo(X,Y-r*.45);g.lineTo(X,Y+r*.45)}g.stroke()}
   if(charges.length&&!held&&seen.t<40){const words=charges.length>1?kind==="unlike"?"Drag one charge to the other":"Drag either charge":"Drag the charge, or press where it should go";g.textAlign="left";g.font="13px system-ui,sans-serif";g.fillStyle="#081928d0";g.beginPath();g.roundRect(8,8,g.measureText(words).width+20,26,13);g.fill();g.fillStyle="#dce8ef";g.fillText(words,18,26)}
   if(seen.broke!==null){g.fillStyle="#081928e0";g.fillRect(W/2-170,14,340,36);g.fillStyle="#ffb36f";g.textAlign="center";g.font="600 15px system-ui,sans-serif";g.fillText("The pairs broke at "+num(seen.broke,0)+" T₀",W/2,37)}
  }

  // --- What it says ------------------------------------------------------------------------------
  function say(){
   const top=light().limit,limit=pct(top,1),v=seen.speed,s=seen.share?.length?seen.share:[seen.all],one=kind==="one";
   if(seen.broke!==null)return seen.charges.length>1?"Some pairs were pushed past full alignment, so the model stops here. The charges line up too many pairs to be this close, or the light is too strong.":"The light pushed some pairs past full alignment, so the model stops here. Try weaker light.";
   if(kind==="none")return "Nothing holds this light, so it spreads out. In 3D, strong light can hold itself for a while.";
   if(kind==="alike")return s[1]>rows[0]?.[2]+.04?`${pct(s[1],0)} of the light is now round the second charge. Nothing carried it there. It leaks across because it fits there just as well, and it crosses faster when they are closer.`:"The light started round the left charge. Watch the right one for a minute or so.";
   if(kind==="unlike")return seen.charges.length?"Pairs between opposite charges point straight from one to the other. The light starts round the negative one. Bring the charges together and see what becomes of it.":"The charges have met and cancelled. Nothing lines up the pairs any more, so nothing holds the light and it spreads out.";
   if(jumps.length&&seen.t-jumps.at(-1)[3]<25){const late=jumps.at(-1)[4];return late===null?"The charge arrived bare. Its light was too far behind to follow, and with nothing to hold it, it spreads out.":late===0?"The new electron brought its own light, in step. The old one and its light were cancelled, and everything simply appears further on.":`The new light came ${late===.5?"half":"a quarter of"} a turn late, so it didn’t cancel the old. The waves have more energy than before now, and that extra energy would have to come from somewhere.`}
   if(v<1e-4)return `At rest, the light stays put. This light should keep up with a charge below ${limit} of light speed.`;
   return v<.6*top?`${pct(v,1)} of light speed. That is well under the limit of ${limit}, so the light keeps up.`:v<top?`${pct(v,1)} of light speed, close to the limit of ${limit}. Some light is being carried off.`:`${pct(v,1)} of light speed, past the limit of ${limit}. Waves in open space can keep pace with the light now, and they carry it off.`
  }
  function readings(){
   if(!seen)return;const s=seen.share?.length?seen.share:[seen.all??1],kept=s[0],second=Math.max(0,s[1]??0),other=Math.max(0,(seen.all??1)-kept-second),most=Math.max(1,seen.all??1);
   $("LiveKept").textContent=pct(Math.max(0,kept),0);$("LiveWith").style.width=100*clamp(kept/most,0,1)+"%";$("LiveTwo").style.width=100*clamp(second/most,0,1)+"%";$("LiveElse").style.width=100*clamp(other/most,0,1)+"%";
   $("LiveClock").textContent=num(seen.t,1)+" T₀";const words=say();if($("LiveSay").textContent!==words)$("LiveSay").textContent=words;
   const [g,W,H]=fit($("LiveChart")),end=Math.max(20,seen.t),from=Math.max(0,end-60),xt=[];for(let t=Math.ceil(from/10)*10;t<=end;t+=10)xt.push(t);
   const a=axes(g,W,H,{x0:from,x1:end,y0:0,y1:1.2,yt:[0,.25,.5,.75,1],yf:v=>pct(v,0),xt,xl:"Time · T₀"}),top=light().limit,shown=rows.filter(q=>q[0]>=from);
   // Shaded while the charge goes faster than its light can
   if(kind==="one"){g.fillStyle=css("--amber");g.globalAlpha=.16;for(let i=1;i<shown.length;i++)if(shown[i][3]>top)g.fillRect(a.x(shown[i-1][0]),a.T,a.x(shown[i][0])-a.x(shown[i-1][0])+.6,a.bottom-a.T);g.globalAlpha=1}
   for(const j of jumps)if(j[3]>=from)line(g,[[a.x(j[3]),a.T],[a.x(j[3]),a.bottom]],css("--sub"),1,[4,4]);
   line(g,shown.map(q=>[a.x(q[0]),a.y(clamp(q[1],0,1.2))]),css("--sea"),2.6);
   if(kind==="alike")line(g,shown.map(q=>[a.x(q[0]),a.y(clamp(q[2],0,1.2))]),css("--lilac"),2.2)
  }
  const pace=()=>Math.min(.7,light().f*(seen?.rate||+$("LivePace").value));
  function controls(){
   press("LiveKind",b=>b.dataset.k===kind);const two=kind==="alike"||kind==="unlike",top=light().limit;
   $("LiveCapOut").textContent=pct(cap(),cap()<.005?2:cap()<.02&&cap()!==.01?1:0);$("LiveCap").setAttribute("aria-valuetext",$("LiveCapOut").textContent+" of light speed");
   // Mark the light's own speed limit on the slider, between the two choices either side of it.
   const above=CAPS.findIndex(c=>c/100>top),at=above<0?1:above?(above-1+(top*100-CAPS[above-1])/(CAPS[above]-CAPS[above-1]))/(CAPS.length-1):0;$("LiveMark").style.left=`calc(8px + ${at} * (100% - 16px))`;$("LiveMark").textContent="▲ "+pct(top,1);$("LiveMark").title="The light should keep up below this speed";
   for(const [k,words] of [["LiveAlign"," of the pairs lined up"],["LiveSize"," of full tilt"]])$(k).setAttribute("aria-valuetext",pct(k==="LiveAlign"?ALIGN[$(k).value]:SIZES[$(k).value]/100,0)+words);$("LiveAlignBar").hidden=kind==="none";
   $("LiveAuto").setAttribute("aria-pressed",String(auto&&kind==="one"));$("LiveAuto").hidden=$("LiveJumpBar").hidden=kind!=="one";$("LiveCarry").hidden=kind==="none";$("LiveMeet").hidden=kind!=="unlike";
   $("LiveAlignOut").textContent=pct(ALIGN[$("LiveAlign").value],0);$("LiveSizeOut").textContent=pct(SIZES[$("LiveSize").value]/100,0);
   $("LiveLabel").textContent=kind==="none"?"Light near the start":kind==="alike"?"Light round the first charge":two?"Light round the charges":"Light still with the charge";$("LiveWithKey").textContent=kind==="none"?"Near the start":kind==="alike"?"Round the first":two?"Round the charges":"With the charge";$("LiveTwoKey").hidden=kind!=="alike";$("LiveCapLabel").textContent=kind==="alike"?"A charge is carried at up to":"at up to";
   $("LiveSide").textContent=view>1.4?"At an angle":"From above";
   const f=light().f;$("LiveHonest").textContent=`Worked out in your browser as you watch, in a flat world where a charge is a rod seen end on. A pair is drawn every ⅛ λ₀ and none leaves its place. Brighter ones are more fully lined up. The light tips them by up to ${SIZES[$("LiveSize").value]} parts in 100, and the tilt is drawn larger. It turns ${num(f,2)} times in each T₀, slowed here so you can follow it. The ceiling for waves in open space is ${num(F.ceiling,2)}.`
  }
  function draw(){
   if(!worker)begin();
   if(seen){const c=kind==="one"&&seen.charges[0]?[seen.charges[0].x,seen.charges[0].y]:[0,0],far=Math.hypot(c[0]-cam[0],c[1]-cam[1]),k=held&&far<.6?.02:far>2?1:.08;cam=[cam[0]+k*(c[0]-cam[0]),cam[1]+k*(c[1]-cam[1])]}
   stage();readings()
  }
  function tick(dt){turned=(turned+dt*pace())%1;draw();return !(seen&&seen.broke!==null)}
  function start(){if(!worker)begin();if(seen&&seen.broke!==null){seen=null;begin()}worker.postMessage({play:true})}
  function stop(){worker?.postMessage({play:false})}
  function send(to){goal=to;worker?.postMessage({goal:to,set:{cap:cap()}});if(to&&!playing)toggle()}

  function setup(){
   for(const b of $("LiveKind").children)b.onclick=()=>{kind=b.dataset.k;which=0;if(kind==="alike"||kind==="unlike")auto=false;$("LiveAlign").value=ALIGN.indexOf(kind==="alike"||kind==="unlike"?.6:.9);again()};
   const again=()=>{controls();begin();if(playing)worker.postMessage({play:true});else toggle()};
   $("LiveAgain").onclick=again;for(const k of ["LiveAlign","LiveSize","LiveTurn"])$(k).onchange=again;for(const k of ["LiveAlign","LiveSize"])$(k).oninput=controls;
   $("LiveCap").oninput=()=>{controls();worker?.postMessage({set:{cap:cap()}})};$("LivePace").onchange=()=>worker?.postMessage({set:{pace:+$("LivePace").value}});
   $("LiveAuto").onclick=()=>{auto=!auto;controls();send(auto?{which:0,x:1e6,y:current()?.charges[0]?.y??0}:null)};
   $("LiveJump").onclick=()=>{const c=current()?.charges[0];if(!c||seen.broke!==null)return;const v=$("LiveLate").value,late=v==="none"?null:+v;jumps.push([c.x,c.y,c.x+1,seen.t,late]);auto=false;goal=null;controls();worker.postMessage({goal:null,jump:{far:1,late}});if(!playing)toggle()};
   $("LiveMeet").onclick=()=>send({which:1,meet:true,x:1e6,y:0});
   $("LiveSide").onclick=()=>{view=view>1.4?.95:Math.PI/2;controls();draw()};for(const k of ["LivePairs","LiveGlow"])$(k).onchange=()=>draw();
   const c=$("LiveStage"),at=e=>{const r=c.getBoundingClientRect(),X=(e.clientX-r.left-box[0]/2)/S+cam[0],Y=-(e.clientY-r.top-box[1]/2)/S/Math.sin(view)+cam[1];return [X,Y]};
   const aim=e=>{let [x,y]=at(e);if(kind!=="one"){x=clamp(x,-1.3,1.3);y=clamp(y,-1.3,1.3)}send({which,x,y})};
   c.onpointerdown=e=>{if(!current()?.charges.length)return;held=true;auto=false;c.setPointerCapture(e.pointerId);const [x,y]=at(e);which=seen.charges.map((q,i)=>[Math.hypot(q.x-x,q.y-y),i]).sort((p,q)=>p[0]-q[0])[0][1];controls();aim(e)};
   c.onpointermove=e=>{if(held&&current())aim(e)};c.onpointerup=c.onpointercancel=()=>{held=false};
   c.onkeydown=e=>{if(e.key==="Enter"&&current()?.charges.length>1){e.preventDefault();which=1-which;goal=null;draw();return}const d={ArrowLeft:[-.25,0],ArrowRight:[.25,0],ArrowUp:[0,.25],ArrowDown:[0,-.25]}[e.key],q=current()?.charges[which];if(!d||!q)return;e.preventDefault();auto=false;controls();const from=goal&&goal.x<1e5?goal:q;let x=from.x+d[0],y=from.y+d[1];if(kind!=="one"){x=clamp(x,-1.3,1.3);y=clamp(y,-1.3,1.3)}send({which,x,y})};
   const F3=handover.trade.find(q=>q[0]==="share"&&q[1]===.9),flat=F.lights.find(l=>l.align===.9&&l.m===1),three=rates.find(q=>q[0]==="share"&&q[1]===.9);
   fill("LiveRows",["Turns of the held light in each T₀",num(flat.f,2),num(three[2],2)]);fill("LiveRows",["Ceiling for waves in open space",num(F.ceiling,2),num(F.ceiling,2)]);fill("LiveRows",["Speed limit, share of light speed",pct(flat.limit,1),pct(F3[2],1)]);
   controls()
  }
  /** From a link: which world to open. */
  function show(part){const b=[...$("LiveKind").children].find(b=>b.dataset.k===part);b?.click()}
  return {draw,tick,start,stop,setup,show}
 })();
