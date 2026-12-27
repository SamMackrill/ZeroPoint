 // --- What keeps a charge going? The flat world again, where nobody moves the charges --------------------------------
 const pushData=/*PUSH*/;
 const push=(()=>{
  const TAU=2*Math.PI,n=64,L=4,WAITS=[.02,.04,.1,.2,.3,.4,.5,.6],D=pushData,ALIGN=D.ours.align,one=D.ours.size,heavy=D.runs.base.foretold,ease=one/heavy,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));   // `ease`: speed for each unit of push, if it just grew evenly
  let worker=null,seen=null,id=0,pair="one",rows=[],aim=null,which=0,key=null,S=1,box=[0,0],apart=false,trail=[];
  const current=()=>seen?.id===id?seen:null,wait=()=>WAITS[$("PushWait").value],keep=()=>$("PushHow").value==="keep",random=()=>$("PushRandom").checked;
  const settings=()=>({kind:"push",pair,align:ALIGN,keep:keep(),wait:wait(),random:random(),pace:+$("PushPace").value});
  // How fast a charge goes now, as [x, y]: the slope of the best line through where it was over the last few jumps. Jumps can be long and
  // short in turn, so take the middle of each.
  function speed(q,t){
   const p=q.path;if(!q.there||p.length<4)return [0,0];const end=p.at(-1)[0],apart=end-p.at(-2)[0];if(t-end>2.5*apart+.05)return [0,0];
   const on=[];for(let k=p.length-1;k>0&&(on.length<4||end-p[k][0]<.4);k--)on.push([p[k][0],(p[k][1]+p[k-1][1])/2,(p[k][2]+p[k-1][2])/2]);
   const mean=i=>on.reduce((s,v)=>s+v[i],0)/on.length,T=mean(0),wide=on.reduce((s,v)=>s+(v[0]-T)**2,0);return [1,2].map(i=>{const m=mean(i);return on.reduce((s,v)=>s+(v[0]-T)*(v[i]-m),0)/wide})
  }
  function begin(){
   if(!worker){
    worker=new Worker(URL.createObjectURL(new Blob([flatSource],{type:"text/javascript"})));
    worker.onmessage=({data})=>{
     worker.postMessage({seen:true});if(data.id!==id)return;seen=data;
     const v=data.tracks.map(q=>speed(q,data.t));if(!rows.length||data.t-rows.at(-1)[0]>.04)rows.push([data.t,...v.map(q=>Math.hypot(...q)),!!data.pull]);if(rows.length>4000)rows.splice(0,rows.length-4000);
     const at=[Math.hypot(...data.pushed)*ease,Math.hypot(...v[0])];if(!trail.length||Math.hypot(at[0]-trail.at(-1)[0],at[1]-trail.at(-1)[1])>.01)trail.push(at);if(trail.length>2000)trail.splice(0,500);
     if(mode!==15)return;
     apart=data.tracks.length===2&&data.tracks.every(q=>q.there)&&gap(data)>2.6;if((data.broke!==null||apart)&&playing)pause();
     if(!playing&&!root.hidden)draw()}
   }
   rows=[];trail=[];aim=null;apart=false;worker.postMessage({set:settings(),begin:++id})
  }
  const ends=d=>d.tracks.map(q=>q.path.at(-1)),gap=d=>{const [a,b]=ends(d);return Math.hypot(a[1]-b[1],a[2]-b[2])};
  const again=()=>{seen=null;controls();begin();if(playing)worker.postMessage({play:true});else toggle()};
  function shove(f){if(!worker||!current()||seen.broke!==null||apart)again();worker.postMessage({pull:{which:0,f:[f,0],lasts:4}});if(!playing)toggle()}

  // --- The stage ---------------------------------------------------------------------------------
  const layer=document.createElement("canvas");layer.width=layer.height=n;const pen=layer.getContext("2d"),picture=pen.createImageData(n,n);
  const see=(x,y)=>[box[0]/2+S*(x-seen.origin[0]),box[1]/2-S*(y-seen.origin[1])],back=(X,Y)=>[(X-box[0]/2)/S+seen.origin[0],(box[1]/2-Y)/S+seen.origin[1]];
  const reach=()=>{                          // the pull towards the finger, stronger the further away it is
   const at=ends(seen)[which];if(!aim||!at||!seen.tracks[which].there)return null;const [x,y]=back(...aim),d=[x-at[1],y-at[2]],far=Math.hypot(...d);return far<.03?[0,0]:d.map(v=>v/far*Math.min(.03,.02*far))};
  function disc(g,x,y,sign,r=12){g.fillStyle=sign>0?"#3d7dd8":"#d4543f";g.beginPath();g.arc(x,y,r,0,7);g.fill();g.strokeStyle="#fff";g.lineWidth=2;line(g,[[x-r*.45,y],[x+r*.45,y]],"#fff",2.2);if(sign<0)line(g,[[x,y-r*.45],[x,y+r*.45]],"#fff",2.2)}
  function stage(){
   const [g,W,H]=fit($("PushStage"));box=[W,H];const sky=g.createLinearGradient(0,0,0,H);sky.addColorStop(0,"#050f1a");sky.addColorStop(1,"#0b2033");g.fillStyle=sky;g.fillRect(0,0,W,H);
   if(!seen){g.fillStyle="#bcd1df";g.font="13px system-ui,sans-serif";g.textAlign="center";g.fillText("Starting…",W/2,H/2);return}
   const [px,py,B]=seen.fields,h=L/n;S=Math.max(W/3.2,H/3.2);const [ox,oy]=seen.origin.map(v=>Math.round(v/h));
   if($("PushGlow").checked){
    const P=picture.data;for(let i=0;i<n;i++)for(let j=0;j<n;j++){const v=B[i*n+j],s=Math.min(1,Math.abs(v)/.3)**.65,q=4*((n-1-j)*n+i),c=v>0?[255,205,95]:[150,118,255];P[q]=c[0];P[q+1]=c[1];P[q+2]=c[2];P[q+3]=225*s}
    pen.putImageData(picture,0,0);g.globalCompositeOperation="lighter";g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(layer,W/2-S*(L/2+h/2),H/2-S*(L/2-h/2),S*L,S*L);g.globalCompositeOperation="source-over"}
   // Lines ½ λ₀ apart and pairs that stay where they are, so you can see what moves and what doesn't
   g.lineWidth=1;for(const a of [0,1]){const mid=seen.origin[a],half=box[a]/S/2;for(let v=Math.ceil((mid-half)*2)/2;v<=mid+half;v+=.5){const [X,Y]=a?see(0,v):see(v,0);line(g,a?[[0,Y],[W,Y]]:[[X,0],[X,H]],"#ffffff14",1)}}
   if($("PushPairs").checked){
    const LEVELS=7,bins=[0,1].map(()=>Array.from({length:LEVELS},()=>[])),len=1.85*h,odd=(a,m)=>((a%m)+m)%m;
    for(let i=0;i<n;i++)for(let j=0;j<n;j++){const I=i+ox,J=j+oy;if(odd(J,2)||odd(I+(odd(J,4)?1:0),2))continue;const at=[W/2+S*(i-n/2)*h,H/2-S*(j-n/2)*h];if(at[0]<-9||at[0]>W+9||at[1]<-9||at[1]>H+9)continue;
     const o=i*n+j,p=Math.hypot(px[o],py[o]),k=p>1e-6?len*(.35+.65*Math.min(1,p*2.2))/p/2:0,x=-px[o]*k,y=-py[o]*k,l=Math.min(LEVELS-1,Math.floor(LEVELS*(.12+.88*Math.min(1,(p/.3)**.7))));
     for(const w of [0,1]){const s=w?1:-1;bins[w][l].push(at,[at[0]+s*S*x,at[1]-s*S*y])}}
    g.lineCap="round";g.lineWidth=clamp(S*h*.24,1.4,4);["#7fc4ff","#ff8f7d"].forEach((color,w)=>bins[w].forEach((v,l)=>{if(!v.length)return;g.globalAlpha=.2+.8*(l+.5)/LEVELS;g.strokeStyle=color;g.beginPath();for(let k=0;k<v.length;k+=2){g.moveTo(...v[k]);g.lineTo(...v[k+1])}g.stroke()}));
    g.globalAlpha=1;g.lineCap="butt"}
   for(const [i,q] of seen.tracks.entries()){
    const ago=q.there?0:seen.t-q.gone;if(ago>4)continue;const p=q.path.slice(-500).map(v=>see(v[1],v[2])),color=seen.tracks.length===1?"#ffe9b0":q.sign>0?"#a9dcff":"#ffc2b3";g.globalAlpha=1-ago/4;
    if(p.length>1)line(g,p,color,1.6);if(wait()>=.1){g.fillStyle=color;for(const [x,y] of p.slice(-60)){g.beginPath();g.arc(x,y,2.6,0,7);g.fill()}}
    if(q.there){const [x,y]=p.at(-1);disc(g,x,y,q.sign);
     const live=i===which&&reach(),f=live||(seen.pull?.which===i?seen.pull.f:null);
     if(f&&Math.hypot(...f)>1e-5){const far=Math.hypot(...f),to=live?aim:[x+f[0]/far*(24+2600*far),y-f[1]/far*(24+2600*far)];g.strokeStyle=g.fillStyle="#7dffb0";g.lineWidth=3;arrow(g,x,y,...to,9)}}
    g.globalAlpha=1}
   for(const e of seen.events){const s=(seen.t-e.t)/.8;if(s<0||s>=1)continue;const [x,y]=see(e.x+seen.origin[0],e.y+seen.origin[1]);g.strokeStyle=`rgba(255,255,255,${.85*(1-s)})`;g.lineWidth=3;g.beginPath();g.arc(x,y,S*(.05+.5*s),0,7);g.stroke()}
   line(g,[[16,H-16],[16+S/2,H-16]],"#bcd1df",2);g.fillStyle="#bcd1df";g.font="11px system-ui,sans-serif";g.textAlign="left";g.fillText("½ λ₀",22+S/2,H-12);
   if(seen.broke!==null){g.fillStyle="#081928e0";g.fillRect(W/2-170,14,340,36);g.fillStyle="#ffb36f";g.textAlign="center";g.font="600 15px system-ui,sans-serif";g.fillText("The pairs broke at "+num(seen.broke,1)+" T₀",W/2,37)}
  }

  // --- What it says ------------------------------------------------------------------------------
  function say(){
   const now=current();if(!now)return "";const v=now.tracks.map(q=>Math.hypot(...speed(q,now.t))),since=now.t-(now.events.at(-1)?.t??0);
   if(now.broke!==null)return "A pull this hard turned some pairs past full alignment, so the model stops here. Start again and pull less hard.";
   if(now.tracks.length>1){
    if(now.events.length)return "They met and cancelled. The energy they had gained is left in the pairs, and flies off as a ripple of light.";
    if(apart)return "They are as far apart as this flat world has room for. Start again to see it once more.";
    if(now.pull)return "You are pulling one of them. The other goes where the pairs pull it.";
    if(now.t<.05)return pair==="unlike"?"Two opposite charges, held still for a moment. Press Play to let them go.":"Two charges of the same kind, held still for a moment. Press Play to let them go.";
    if(v.every(q=>q<.005)&&now.t>1)return "They hardly move. The jumps come too far apart for the pairs to carry them on.";
    return pair==="unlike"?`Nobody is pushing. The pairs between them pull each towards the other, and they are ${num(gap(now),2)} λ₀ apart.`:`Nobody is pushing. The pairs drive them apart, and they are ${num(gap(now),2)} λ₀ from each other now.`
   }
   const went=Math.hypot(...now.pushed)>0,fast=v[0];
   if(now.pull&&keep()&&wait()>=.45)return "You are pushing, but it only creeps along. Each jump sets the pairs swinging, and the rings you see carry the energy away before the next.";
   if(now.pull)return fast>.75?"You are still pushing, but it hardly gains any more speed. The push goes into setting more pairs turning.":"You are pushing, and it speeds up. Bright patches show where pairs are turning as it goes by.";
   if(!went)return "A charge at rest, with the pairs round it pointing at it. Press and hold beside it to pull it that way, then let go.";
   if(fast<.004)return keep()&&wait()<.45&&!random()?"It has stopped.":wait()>=.45&&keep()?"It has stopped. It waits so long between jumps that the pairs have swung back by the next one, and nothing is left to carry it on.":"It has stopped. Each jump lost some of the energy that kept it going.";
   if(!keep())return "Nobody is pushing now, and it slows down. Each jump settles where the energy is lowest, and what it had to spare is lost.";
   if(random())return "Nobody is pushing now, and it slows down. When the jumps come at random, what kept it going turns into jitter.";
   return "Nobody is pushing now, and it carries on. The pairs that turned to let it by pull it along. It slows a little, because the edges of this world soak up what reaches them."
  }
  function chart(){
   const [g,W,H]=fit($("PushChart")),end=Math.max(8,seen?.t??0),from=Math.max(0,end-24),shown=rows.filter(q=>q[0]>=from),most=Math.max(.1,...shown.map(q=>1.12*Math.max(...q.slice(1,-1)))),top=[.1,.2,.4,.6,.8,1.05].find(v=>v>=most)??1.4,step=top>1?.25:top/4,gapt=end-from>12?4:2,xt=[];for(let t=Math.ceil(from/gapt)*gapt;t<=end;t+=gapt)xt.push(t);
   const a=axes(g,W,H,{x0:from,x1:end,y0:0,y1:top,yt:Array.from({length:5},(_,i)=>i*step).filter(v=>v<=top),yf:v=>num(v,top<.2?3:2)+" c",xt,xl:"Time · T₀"});
   g.fillStyle="#7dffb038";for(let i=1;i<shown.length;i++)if(shown[i].at(-1))g.fillRect(a.x(shown[i-1][0]),a.T,a.x(shown[i][0])-a.x(shown[i-1][0])+.6,a.bottom-a.T);
   if(top>1)line(g,[[a.x(from),a.y(1)],[a.x(end),a.y(1)]],css("--sub"),1.4,[5,4]);
   for(const i of [1,2]){if(!shown.length||shown[0].length<i+2)continue;line(g,shown.filter(q=>q.length>i+1).map(q=>[a.x(q[0]),a.y(Math.min(top,q[i]))]),i>1?"#e8604a":seen?.tracks.length>1?css("--blue"):css("--sea"),2.6)}
  }
  function readings(){
   const now=current(),v=now?now.tracks.map(q=>Math.hypot(...speed(q,now.t))):[0],there=!now||now.tracks.some(q=>q.there);
   $("PushSpeedOf").textContent=pair==="one"?"Speed":"Speed of each";$("PushSpeed").textContent=there?(Math.max(...v)<.0005?"0":num(Math.max(...v),Math.max(...v)<.1?3:2))+" c":"None left";
   $("PushClock").textContent=num(now?.t??0,1)+" T₀";const words=say();if($("PushSay").textContent!==words)$("PushSay").textContent=words;chart()
  }
  const tag=(g,s,x,y,color,side="right")=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign=side;g.fillText(s,x,y)},dots=(g,q,color,r=3.6)=>{g.fillStyle=color;for(const [x,y] of q){g.beginPath();g.arc(x,y,r,0,7);g.fill()}};
  function fastChart(){
   const [g,W,H]=fit($("PushFast")),far=3.5,a=axes(g,W,H,{x0:0,x1:far,y0:0,y1:1.1,yt:[0,.25,.5,.75,1],yf:v=>num(v,2)+" c",xt:[0,1,2,3],xl:"Push so far (1 would do for light speed, if speed just kept growing)"}),on=(f,k=60)=>Array.from({length:k+1},(_,i)=>far*i/k).map(x=>[a.x(x),a.y(f(x))]);
   line(g,[[a.x(0),a.y(1)],[a.x(far),a.y(1)]],css("--sub"),1.4,[5,4]);line(g,[[a.x(0),a.y(0)],[a.x(1.1),a.y(1.1)]],css("--sub"),1.6,[2,4]);line(g,on(x=>x/Math.sqrt(1+x*x)),css("--lilac"),2.4);
   tag(g,"relativity",a.x(2.35),a.y(.82),css("--lilac"),"left");const at=D.forces.map(f=>[a.x(f*D.ours.push*ease),D.runs[f===D.ours.force?"base":"force/"+f]]);for(const [x,q] of at)line(g,[[x,a.y(q.speed)],[x,a.y(q.top)]],css("--sea"),1.6);dots(g,at.map(([x,q])=>[x,a.y(q.speed)]),css("--sea"),4.4);
   if(pair==="one"&&trail.length>1){g.save();g.beginPath();g.rect(a.x(0),0,a.x(far)-a.x(0)+6,H);g.clip();line(g,trail.map(([x,y])=>[a.x(x),a.y(Math.min(1.1,y))]),css("--amber"),2);const [x,y]=trail.at(-1);dots(g,[[a.x(x),a.y(Math.min(1.1,y))]],css("--amber"),6);g.restore()}
  }
  function charts(){
   fastChart();
   {const [g,W,H]=fit($("PushMass")),q=D.sizes.map(s=>D.runs[s===ALIGN?"base":"size/"+s]),top=.4,a=axes(g,W,H,{x0:0,x1:1,y0:0,y1:top,yt:[0,.1,.2,.3,.4],yf:v=>num(v,1),xt:[0,.2,.4,.6,.8,1],xf:v=>pct(v,0),xl:"How far the charge lines up the pairs beside it"});
    line(g,[[0,0],...D.sizes.map((s,i)=>[s,q[i].foretold])].map(([x,y])=>[a.x(x),a.y(y)]),css("--lilac"),2.4);dots(g,D.sizes.map((s,i)=>[a.x(s),a.y(q[i].took)]),css("--sea"),4.4);tag(g,"push it took, for each c of speed",a.x(.78),a.y(q.at(-2).took)-14,css("--sea"));tag(g,"foretold from its field at rest",a.x(.985),a.y(.05),css("--lilac"))}
   {const [g,W,H]=fit($("PushJumps")),T=D.jumps,end=T.keep.at(-1)[0],a=axes(g,W,H,{x0:0,x1:end,y0:0,y1:1.6,yt:[0,.4,.8,1.2,1.6],yf:v=>num(v,1)+" λ₀",xt:[0,4,8,12,16,20],xl:"Time · T₀"});g.fillStyle="#7dffb038";g.fillRect(a.x(0),a.T,a.x(D.ours.push)-a.x(0),a.bottom-a.T);tag(g,"pushed",a.x(D.ours.push)-5,a.T+13,css("--sub"));
    for(const [k,color,name,dy] of [["keep","--sea","jumps every 0.02 T₀, energy kept",-9],["slow","--sea","every 0.4 T₀",-8],["stuck","--amber","every 0.5 T₀",-7],["random","--lilac","at random, energy kept",17],["settle","--amber","energy lost each jump",-7]]){const p=T[k].map(([t,x])=>[a.x(t),a.y(x)]);line(g,p,css(color),k==="keep"?3:2.2,k==="slow"||k==="stuck"?[6,4]:[]);tag(g,name,a.right-4,p.at(-1)[1]+dy,css(color))}}
   {const [g,W,H]=fit($("PushTwo")),a=axes(g,W,H,{x0:0,x1:1.6,y0:-1,y1:1,yt:[-1,-.5,0,.5,1],yf:v=>num(v,1),xt:[0,.4,.8,1.2,1.6],xl:"Time · T₀"});g.save();g.beginPath();g.rect(a.x(0),0,a.right-a.x(0)+4,a.bottom);g.clip();
    for(const [k,dash] of [["unlike",[]],["alike",[6,4]]])for(const i of [1,2]){const p=D.two[k].filter(q=>q.length>2&&q[0]<=1.6).map(q=>[a.x(q[0]),a.y(q[i])]);line(g,p,i===2&&k==="unlike"?"#e8604a":css("--blue"),2.6,dash);if(k==="unlike"&&i===1){const [x,y]=[a.x(D.met),a.y(0)];line(g,[[x-6,y-6],[x+6,y+6]],css("--ink"),2.2);line(g,[[x-6,y+6],[x+6,y-6]],css("--ink"),2.2)}}
    g.restore();tag(g,"opposite: they meet and cancel",a.x(D.met)+12,a.y(0)+4,css("--ink"),"left");tag(g,"alike: they fly apart",a.right-6,a.y(.42),css("--blue"))}
  }
  function controls(){
   $("PushWait").min=random()?1:0;      // chance has a say every 0.02 T₀, so jumps that come at random are further apart than that
   press("PushPair",b=>b.dataset.k===pair);const w=num(wait(),2)+" T₀";$("PushWaitOut").textContent=w;$("PushWait").setAttribute("aria-valuetext",(random()?"about ":"")+w)
  }
  function draw(){if(!worker)begin();stage();readings();charts()}
  function tick(){if(!worker)begin();if(aim&&current()){const f=reach();worker.postMessage({pull:f&&Math.hypot(...f)?{which,f}:null})}stage();readings();fastChart();return !(seen&&seen.broke!==null)}
  function start(){if(!worker)begin();if(current()&&(seen.broke!==null||apart)){seen=null;begin()}worker.postMessage({play:true})}
  function stop(){worker?.postMessage({play:false})}
  const look=()=>$("PushStage").scrollIntoView({block:"center",behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"});
  function stand(to,{how="keep",slow=0,chance=false,force=0,pace="1"}={}){pair=to;$("PushHow").value=how;$("PushWait").value=slow;$("PushRandom").checked=chance;$("PushPace").value=pace;again();if(force)worker.postMessage({pull:{which:0,f:[force,0],lasts:4}})}
  function setup(){
   const R=D.runs,b=R.base;
   for(const k of $("PushPair").children)k.onclick=()=>{pair=k.dataset.k;$("PushPace").value=pair==="one"?"1":"0.5";again()};
   $("PushAgain").onclick=again;$("PushGentle").onclick=()=>shove(.004);$("PushHard").onclick=()=>shove(.032);$("PushBack").onclick=()=>shove(-.004);
   for(const k of ["PushHow","PushWait","PushRandom"])$(k).oninput=()=>{controls();worker?.postMessage({set:settings()})};$("PushPace").onchange=()=>worker?.postMessage({set:settings()});for(const k of ["PushPairs","PushGlow"])$(k).onchange=()=>stage();
   $("PushFastShow").onclick=()=>{stand("one",{force:.048});$("PushFast").scrollIntoView({block:"center"})};$("PushLoseShow").onclick=()=>{stand("one",{how:"settle",force:.016});look()};$("PushStuckShow").onclick=()=>{stand("one",{slow:6,force:.016});look()};$("PushMeetShow").onclick=()=>{stand("unlike",{pace:"0.5"});look()};
   const c=$("PushStage"),place=e=>{const r=c.getBoundingClientRect();aim=[e.clientX-r.left,e.clientY-r.top]},drop=()=>{if(!aim)return;aim=null;worker?.postMessage({pull:null})};
   c.onpointerdown=e=>{if(!current())return;if(seen.broke!==null||apart){again();return}place(e);const at=ends(seen).map(q=>see(q[1],q[2]));which=at.length>1&&Math.hypot(aim[0]-at[1][0],aim[1]-at[1][1])<Math.hypot(aim[0]-at[0][0],aim[1]-at[0][1])?1:0;c.setPointerCapture(e.pointerId);if(!playing)toggle()};
   c.onpointermove=e=>{if(aim&&!key)place(e)};c.onpointerup=c.onpointercancel=drop;
   const WAY={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]};
   c.onkeydown=e=>{const d=WAY[e.key];if(!d||!current())return;e.preventDefault();if(e.repeat)return;key=e.key;which=0;if(!playing)toggle();worker.postMessage({pull:{which:0,f:d.map(v=>.012*v)}})};      // starting may begin afresh, which drops any pull
   c.onkeyup=e=>{if(e.key===key){key=null;worker?.postMessage({pull:null})}};c.onblur=()=>{if(key){key=null;worker?.postMessage({pull:null})}};
   $("PushHonest").textContent=`Worked out in your browser as you watch, in the flat world of “Try it live”, on a grid of 64 × 64 that is 4 λ₀ across. The view follows the charge, and the faint lines stay still. The charge lines up ${pct(ALIGN,0)} of the pairs beside it. After a sudden push the jumps come long and short by turns, so the speed shown is over several of them. Our careful runs, which the charts below come from, agree with it.`;
   words();controls()
  }
  function words(){
   const R=D.runs,b=R.base,v=k=>R[k].speed;
   $("PushMassSay").textContent=`How hard is it to get going? Work out how much turning the field round a charge must do as it goes by, from its field at rest and nothing else. For this charge that comes to ${num(b.foretold,4)}, and the push it took was ${num(R["check/still"].took,4)} with nothing soaked up at the edges. The energy of its field at rest is ${num(b.still,4)}, nearly the same, as if the pairs it lines up were what has the inertia. Charges from ${pct(D.sizes[0],0)} to ${pct(D.sizes.at(-1),0)} all follow the line.`;
   const top=D.forces.at(-1);$("PushFastSay").textContent=`Hardly. Gentle pushes add speed evenly. Harder ones add less and less: a push that would take it to ${num(top*D.ours.push*ease,1)} times light speed only gets it to ${num(v("force/"+top),2)} c. The dots are careful runs, and they lie close to the curve that relativity gives, though we put no such rule in. The faster the charge goes, the more pairs it sets turning and the harder they line up beside it. But light speed isn’t a wall here. The speed wavers, and the thin line above each dot goes up to the most it reached. The hardest push took it ${pct(R["force/"+top].top-1,0)} past light speed, twice, for about a T₀ each time, and it fell back. Push a fifth harder still, and pairs beside it would have to line up more than fully, and our model stops there.`;
   $("PushJumpSay").textContent=`Yes. If each jump leaves the energy as it was, the charge keeps going, even with jumps 0.4 T₀ apart, though it then gets up only about half the speed. At 0.5 T₀ it stops as soon as the push does. Pairs can swing back and forth about 2.3 times in a T₀ at most, once every 0.44 T₀. So it looks as if the quickest of them have swung back by the next jump, and no longer pull it on. If instead each jump settles where the energy is lowest, what is left over is lost each time and the charge stops. The same happens if the jumps come at random. In both cases it goes further the closer together the jumps are. So of the rules we tried, only even jumps that keep the energy let it coast.`;
   $("PushTwoSay").textContent=`The rule that keeps one charge going also makes two of them attract or repel. Opposite charges 0.8 λ₀ apart, let go from rest, fall towards each other. They meet after ${num(D.met,2)} T₀ and cancel. Two alike, 0.4 λ₀ apart, fly off from each other. We wrote no law of force between the two. The pairs pull on each, and that is all.`;
   for(const [k,label] of D.checks)fill("PushRows",[label,num(R[k].speed,4)+" c",num(R[k].late,4)+" c",num(R[k].took/R[k].foretold,3)]);
   $("PushRowsSay").textContent="In a wider box the field reaches further, so there is more of it to set turning. It also takes longer for the far part to follow, which is why the push there comes out above what the field foretells."
  }
  function show(part){
   if(part==="fast")stand("one",{force:.048});else if(part==="pair")stand("unlike",{pace:"0.5"});else if(part==="alike")stand("alike",{pace:"0.5"});else if(part==="lose")stand("one",{how:"settle",force:.016});else if(part==="stuck")stand("one",{slow:6,force:.016});else if(part==="go")stand("one",{force:.008})
  }
  return {draw,tick,start,stop,setup,show}
 })();
