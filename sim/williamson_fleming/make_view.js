 // --- Can light make its own charge? The flat world again, where a pair turned too far lets go -----------------------
 const makeData=/*MAKE*/,freedData=/*FREED*/;
 const make=(()=>{
  const TAU=2*Math.PI,n=128,L=4,SHARES=makeData.shares,R=makeData.runs,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
  let worker=null,seen=null,id=0,shape=1,view=.95,rows=[],last=90,flash=new Float32Array(n*n);
  const limit=()=>+$("MakeLimit").value||null,near=()=>+$("MakeNear").value,whole=()=>$("MakeWhole").value==="1",size=()=>near()||freedData.ours.unit,away=d=>Math.hypot(...d.tracks[0].path.at(-1).slice(1)),lone=d=>!!d.tracks&&near()>0&&d.tracks.length===1,          // just the charge we put there
   gap=(a,b)=>Math.hypot(...[1,2].map(i=>{const d=a[i]-b[i];return d-L*Math.round(d/L)})),strength=()=>SHARES[$("MakeSize").value]*(limit()??.8),turn=()=>45*$("MakeTurn").value;
  const ring=(more=0)=>({strength:strength(),turn:(turn()+more)%360,m:shape}),current=()=>seen?.id===id?seen:null;
  function begin(){
   if(!worker){
    worker=new Worker(URL.createObjectURL(new Blob([flatSource],{type:"text/javascript"})));
    worker.onmessage=({data})=>{
     worker.postMessage({seen:true});if(data.id!==id)return;seen=data;
     const gone=data.fields[4];for(let i=0;i<n*n;i++)flash[i]=Math.max(flash[i],Math.min(1,gone[i]*8));
     if(!rows.length||data.t-rows.at(-1)[0]>.04)rows.push([data.t,data.plus,data.kept,lone(data)?away(data):0]);if(rows.length>4000)rows.splice(0,rows.length-4000);
     if(mode!==14)return;                    // a late picture mustn't stop another view
     if(data.broke!==null&&playing)pause();
     if(!playing&&!root.hidden)draw()}
   }
   rows=[];last=turn();flash.fill(0);worker.postMessage({set:{kind:"make",pace:+$("MakePace").value,limit:limit(),near:near(),whole:whole(),unit:freedData.ours.unit,ring:ring()},begin:++id})
  }
  function send(more){
   if(!worker||current()?.broke!==null){again();return}
   last=(turn()+more)%360;worker.postMessage({ring:ring(more)});if(!playing)toggle()
  }
  const WIPE=makeData.wiping;
  function wipe(){
   if(!worker||(current()?.broke??null)!==null)again();
   worker.postMessage({wipe:{...WIPE,ring:{...ring(),turn:last}}});quicker();if(!playing)toggle()
  }

  // --- The stage ---------------------------------------------------------------------------------
  const layer=document.createElement("canvas");layer.width=layer.height=n;const pen=layer.getContext("2d"),picture=pen.createImageData(n,n);
  function paint(map,color){                // rows of the picture run from far (large y) to near
   const P=picture.data;for(let i=0;i<n;i++)for(let j=0;j<n;j++){const [r,g,b,a]=color(map[i*n+j]),q=4*((n-1-j)*n+i);P[q]=r;P[q+1]=g;P[q+2]=b;P[q+3]=a}
   pen.putImageData(picture,0,0)
  }
  let S=1,box=[0,0];
  const see=(x,y)=>[box[0]/2+S*x,box[1]/2-S*y*Math.sin(view)];
  function lay(g,mode){const h=L/n,[X,Y]=see(-L/2-h/2,L/2-h/2);g.globalCompositeOperation=mode;g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(layer,X,Y,S*L,S*L*Math.sin(view));g.globalCompositeOperation="source-over"}
  function stage(){
   const [g,W,H]=fit($("MakeStage"));box=[W,H];const back=g.createLinearGradient(0,0,0,H);back.addColorStop(0,"#050f1a");back.addColorStop(1,"#0b2033");g.fillStyle=back;g.fillRect(0,0,W,H);
   if(!seen){g.fillStyle="#bcd1df";g.font="13px system-ui,sans-serif";g.textAlign="center";g.fillText("Starting…",W/2,H/2);return}
   const [px,py,B,laid]=seen.fields,h=L/n;S=Math.max(W/3,H/(3*Math.sin(view)));
   if($("MakeGlow").checked){paint(B,v=>{const s=Math.min(1,Math.abs(v)/.45);return v>0?[255,205,95,200*s**.8]:[150,118,255,200*s**.8]});lay(g,"lighter")}
   if($("MakeCharge").checked){paint(laid,v=>{const s=Math.min(1,Math.abs(v)/2.2);return v<0?[232,80,58,235*s**.75]:[62,140,255,235*s**.75]});lay(g,"source-over")}
   if($("MakePairs").checked){
    const LEVELS=7,bins=[0,1].map(()=>Array.from({length:LEVELS},()=>[])),len=3.6*h;
    for(let i=2;i<n;i+=4)for(let j=2+(i>>2&1)*2;j<n;j+=4){const o=i*n+j,at=see((i-n/2)*h,(j-n/2)*h);if(at[0]<-9||at[0]>W+9||at[1]<-9||at[1]>H+9)continue;
     const p=Math.hypot(px[o],py[o]),k=p>1e-6?len*(.35+.65*Math.min(1,p*1.4))/p/2:0,x=-px[o]*k,y=-py[o]*k,l=Math.min(LEVELS-1,Math.floor(LEVELS*(.12+.88*Math.min(1,(p/.6)**.7))));
     for(const w of [0,1]){const s=w?1:-1;bins[w][l].push(at,[at[0]+s*S*x,at[1]-s*S*y*Math.sin(view)])}}
    g.lineCap="round";g.lineWidth=clamp(S*h*.62,1.4,4);["#7fc4ff","#ff8f7d"].forEach((color,w)=>bins[w].forEach((v,l)=>{if(!v.length)return;g.globalAlpha=.2+.8*(l+.5)/LEVELS;g.strokeStyle=color;g.beginPath();for(let k=0;k<v.length;k+=2){g.moveTo(...v[k]);g.lineTo(...v[k+1])}g.stroke()}));
    g.globalAlpha=1;g.lineCap="butt"
   }
   if(seen.fields[5]&&$("MakeCharge").checked){paint(seen.fields[5],v=>{const s=Math.min(1,Math.abs(v)/2.2);return v<0?[255,179,138,215*s**.75]:[138,216,255,215*s**.75]});lay(g,"source-over")}
   paint(flash,v=>[255,255,255,210*v]);lay(g,"lighter");
   if(seen.tracks){                         // where the light closes in, and the way each charge has come
    const [X,Y]=see(0,0);line(g,[[X-7,Y],[X+7,Y]],"#fff",1.6);line(g,[[X,Y-7],[X,Y+7]],"#fff",1.6);
    for(const [i,{sign,there,path}] of seen.tracks.entries()){
     const q=path.map(v=>see(v[1],v[2])),[x,y]=q.at(-1),color=lone(seen)?"#ffe9b0":sign>0?"#a9dcff":"#ffc2b3",ago=there?0:seen.t-seen.tracks[i].gone;
     if(!there&&ago>6)continue;g.globalAlpha=there?1:1-ago/6;       // the paths of charges that have met fade away
     if(q.length>1)line(g,q,color,2.4);g.strokeStyle=color;g.lineWidth=2;for(const [p,r] of there?[[q[0],4],[q.at(-1),13]]:[[q[0],4]]){g.beginPath();g.ellipse(p[0],p[1],r,r*Math.sin(view),0,0,7);g.stroke()}
     if(there){line(g,[[x-5,y],[x+5,y]],"#fff",2);if(sign<0)line(g,[[x,y-5],[x,y+5]],"#fff",2)}g.globalAlpha=1}
    for(const e of seen.events){const s=(seen.t-e.t)/.8;if(s<0||s>=1)continue;const [x,y]=see(e.x,e.y),r=S*(.08+.5*s);g.strokeStyle=`rgba(255,255,255,${.85*(1-s)})`;g.lineWidth=3;g.beginPath();g.ellipse(x,y,r,r*Math.sin(view),0,0,7);g.stroke()}
   }
   line(g,[[16,H-16],[16+S/2,H-16]],"#bcd1df",2);g.fillStyle="#bcd1df";g.font="11px system-ui,sans-serif";g.textAlign="left";g.fillText("½ λ₀",22+S/2,H-12);
   if(seen.broke!==null){g.fillStyle="#081928e0";g.fillRect(W/2-170,14,340,36);g.fillStyle="#ffb36f";g.textAlign="center";g.font="600 15px system-ui,sans-serif";g.fillText("The pairs broke at "+num(seen.broke,1)+" T₀",W/2,37)}
  }

  // --- What it says ------------------------------------------------------------------------------
  const COUNT=["","","two","three","four","five","six"];
  const count=here=>{const minus=here.filter(q=>q.sign>0).length,plus=here.length-minus;return !here.length?"None":minus===plus?minus+" of each kind":[[minus,"negative"],[plus,"positive"]].filter(q=>q[0]).map(q=>q.join(" ")).join(", ")};
  // Whole charges that light frees in pairs. `since` is the time since the last ring.
  function freed(now,since){
   const here=now.tracks.filter(q=>q.there),ends=here.map(q=>q.path.at(-1)),lately=now.events.filter(e=>e.t>=now.rings.at(-1)),met=lately.some(e=>e.kind==="cancel"),made=lately.some(e=>e.kind==="free"),minus=here.filter(q=>q.sign>0).length,plus=here.length-minus,first=near()>0;
   if(!now.passed)return limit()?"No pair was turned past the limit, so no ends were left to gather.":"Pairs never let go here, so no charge can come free.";
   if(first){                               // there was a charge to start with
    const kept=now.tracks[0]?.there&&now.tracks[0].path[0][0]===0;
    return `The light has freed charges as well as the one that was here. Now there ${here.length===1?"is one":"are "+(COUNT[here.length]??here.length)}: ${count(here)}. ${kept?"The one that was here first is still there.":"The one that was here first has met an opposite one, and the two cancelled."}`
   }
   if(met&&made)return here.length?"The two charges met and cancelled. Then enough ends gathered for a new pair, the other way round. Try a weaker ring upside down, to bring a pair together and no more.":"A pair of charges came free, but the light pushed them straight back together and they cancelled. The timing of the wave decides that.";
   if(met)return "The light pushed the two charges together. They met and cancelled, and nothing is left of them.";
   if(here.length){
    const pairs=here.length/2,apart=here.length===2?`They are ${num(gap(...ends),2)} λ₀ apart`:"The light has pushed them about";
    return `${pairs>1?`There are ${COUNT[pairs]??pairs} pairs of whole charges here now.`:"There is one whole charge of each kind."} ${apart}, and nothing here moves them but more light.${now.coming||pairs>1?"":" Send a ring upside down to push them back together."}`
   }
   return now.nearest<.02?"Plenty of pairs let go, but each handed its ends to the next one round the circle. No ends were left to gather, so no charge can come free.":`Ends for ${pct(now.nearest,0)} of a whole charge gathered. That isn’t enough, so none came free, and the ends pair up again.`
  }
  function say(){
   const now=current();if(!now)return "";
   const sent=now.rings,since=now.t-sent.at(-1),some=now.plus>.004;
   if(now.broke!==null)return "With no limit, the light pushed some pairs past full alignment, so the model stops here. Try weaker light, or let the pairs let go.";
   if(now.wiped&&(now.coming||since<2.4))return `Wiping. ${now.wiped-now.coming} of ${now.wiped} rings sent, each weaker than the last and upside down to it.`;
   if(now.wiped)return `All ${now.wiped} rings have gone by, and ${pct(now.plus,now.plus<.1?1:0)} is left of each kind. Weaker rings that point the other way each time leave less and less behind.`;
   if(since<.5&&sent.length<2)return "A ring of light is closing in on the middle. It gets stronger as it shrinks.";
   if(since<2.4)return now.passed>0?"White marks where pairs have been turned too far and let go. "+(!now.tracks?"Their ends join the neighbours’ ends.":near()?"What those beside the charge give up moves all of it.":"Their ends wait there, to come free if enough of them gather."):"The light is passing through the middle.";
   if(now.tracks&&!lone(now))return freed(now,since);
   if(now.tracks){
    const [,x,y]=now.tracks[0].path[0],[,X,Y]=now.tracks[0].path.at(-1),gone=Math.hypot(X-x,Y-y),so=sent.length>1?`These ${COUNT[sent.length]??sent.length} rings have`:"One ring has";
    if(!now.passed)return limit()?"No pair was turned past the limit, so the light went by and left the charge where it was.":"Pairs never let go here, so the charge stays where it was.";
    return gone<.005?"Pairs let go, but not enough of them beside the charge to move it.":`${so} moved the charge ${num(gone,2)} λ₀, all in one piece. It has gone from ${num(Math.hypot(x,y),2)} λ₀ to ${num(Math.hypot(X,Y),2)} λ₀ from the middle.${now.coming||sent.length>5?"":" Send some more."}`
   }
   if(now.kept!==null){
    if(!now.passed)return limit()?"No pair was turned past the limit, so the light went by and left the charge as it was.":"Pairs never let go here, so the charge stays as it was.";
    const some=sent.length>1?`These ${COUNT[sent.length]??sent.length} rings have`:"One ring has";
    return now.kept>.97?"Pairs let go, but the charge is still in its place.":`${some} taken ${pct(1-now.kept,0)} of that charge out of its place. Pairs that let go beside it handed their ends on, so charge has spread round the light’s path. Over the whole box there is as much as before.`
   }
   if(!now.passed)return limit()?"No pair was turned past the limit, so the light left nothing behind.":"Pairs never let go here, so no charge can appear.";
   if(shape===0&&!some)return "Plenty of pairs let go, but each handed its ends to the next one round the circle. No ends are left over, so there is no charge.";
   if(sent.length>1)return `That is ${COUNT[sent.length]??sent.length} rings. Each one makes pairs let go afresh, so it can add to the charge or undo some of it. In our careful runs, rings sent every 6 T₀ built it up to about ${pct(makeData.again.at(-1)[0],0)} and then hardly added more.`;
   return `The light has gone by and the charge has stayed. It keeps the pairs near it lined up by up to ${pct(now.still,0)}. Nothing here can move it but more light.`
  }
  function readings(){
   if(!seen)return;$("MakeLeft").textContent=pct(seen.plus,seen.plus<.1&&seen.plus>=.0005?1:0);const one=lone(seen),many=!!seen.tracks&&!one;$("MakeKeptBox").hidden=!!seen.tracks||seen.kept===null;$("MakeFarBox").hidden=!one;if(one)$("MakeFar").textContent=num(away(seen),2)+" λ₀";$("MakePairsBox").hidden=$("MakeChartSay").hidden=$("MakeWaitKey").hidden=!many;if(many)$("MakeCount").textContent=count(seen.tracks.filter(q=>q.there));$("MakeLeftBox").hidden=!!seen.tracks||seen.kept!==null;if(seen.kept!==null)$("MakeKept").textContent=pct(seen.kept,0);$("MakeClock").textContent=num(seen.t,1)+" T₀";const words=say();if($("MakeSay").textContent!==words)$("MakeSay").textContent=words;
   const [g,W,H]=fit($("MakeChart")),end=Math.max(8,seen.t),from=Math.max(0,end-40),there=seen.kept!==null,far=one,most=far?.7:there?1.05:Math.max(.3,...rows.map(q=>q[1]*1.1)),gap=end-from>20?10:2,xt=[];for(let t=Math.ceil(from/gap)*gap;t<=end;t+=gap)xt.push(t);
   $("MakeChart").setAttribute("aria-label",far?"How far the charge is from the middle of the light, against time":many?"How far up the picture each whole charge is, against time":there?"Share of the charge still in its place, against time":"Charge left behind, against time");
   if(many){worldLines(g,W,H,{from,end,now:seen.t,xt,rings:seen.rings,tracks:seen.tracks.map(q=>[q.sign,q.there,q.path]),met:seen.events.filter(e=>e.kind==="cancel").map(e=>[e.t,e.y])});return}
   const a=axes(g,W,H,{x0:from,x1:end,y0:0,y1:most,yt:far?[0,.2,.4,.6]:there?[0,.25,.5,.75,1]:[0,.1,.2,.3,.4,.5].filter(v=>v<=most),yf:v=>far?num(v,1)+" λ₀":pct(v,0),xt,xl:"Time · T₀"});
   for(const t of seen.rings)if(t>=from)line(g,[[a.x(t),a.T],[a.x(t),a.bottom]],css("--sub"),1,[4,4]);
   line(g,rows.filter(q=>q[0]>=from).map(q=>[a.x(q[0]),a.y(q[far?3:there?2:1])]),css("--sea"),2.6)
  }
  // How far up the picture each charge is, against time. A cross marks where two met.
  function worldLines(g,W,H,{from=0,end,now=end,xt,rings,tracks,met}){
   const a=axes(g,W,H,{x0:from,x1:end,y0:-.6,y1:.6,yt:[-.5,-.25,0,.25,.5],yf:v=>num(v,2),xt,xl:"Time · T₀"});
   g.save();g.beginPath();g.rect(a.x(from),0,a.x(end)-a.x(from)+8,H);g.clip();
   for(const t of rings)if(t>=from)line(g,[[a.x(t),a.T],[a.x(t),a.bottom]],css("--sub"),1,[4,4]);
   for(const [sign,there,path] of tracks){
    const color=sign>0?css("--blue"):"#e8604a",q=[];path.forEach(([t,,y],i)=>{if(i)q.push([a.x(t),a.y(path[i-1][2])]);q.push([a.x(t),a.y(y)])});if(there)q.push([a.x(now),a.y(path.at(-1)[2])]);
    line(g,q,color,2.8);const [x,y]=q[0];g.fillStyle=color;g.beginPath();g.arc(x,y,4.5,0,7);g.fill()}
   for(const [t,y] of met){const X=a.x(t),Y=a.y(y);line(g,[[X-6,Y-6],[X+6,Y+6]],css("--ink"),2.2);line(g,[[X-6,Y+6],[X+6,Y-6]],css("--ink"),2.2)}
   g.restore()
  }
  const tag=(g,s,x,y,color)=>{g.fillStyle=color;g.font="600 12px system-ui,sans-serif";g.textAlign="right";g.fillText(s,x,y)};
  function charts(){
   const main=shape===1&&limit()===.8&&!near()&&!whole(),dot=(g,x,y)=>{g.strokeStyle=css("--ink");g.lineWidth=2;g.beginPath();g.arc(x,y,6,0,7);g.stroke()};
   {const [g,W,H]=fit($("MakeStrong")),a=axes(g,W,H,{x0:0,x1:1,y0:0,y1:.3,yt:[0,.1,.2,.3],yf:v=>pct(v,0),xt:[0,.2,.4,.6,.8,1],xf:v=>pct(v,0),xl:"How far the light turns the pairs at the start, over the limit"}),q=[[0,0],...SHARES.map(s=>[s,R["strength/"+s][0]])];
    line(g,q.map(([x,y])=>[a.x(x),a.y(y)]),css("--sea"),2.6);g.fillStyle=css("--sea");for(const [x,y] of q.slice(1)){g.beginPath();g.arc(a.x(x),a.y(y),3.2,0,7);g.fill()}if(main&&turn()===90){const s=SHARES[$("MakeSize").value];dot(g,a.x(s),a.y(R["strength/"+s][0]))}}
   {const top=.12,[g,W,H]=fit($("MakeWay")),a=axes(g,W,H,{x0:0,x1:360,y0:-top,y1:top,yt:[-.1,0,.1],yf:v=>num(v,1),xt:[0,90,180,270,360],xf:v=>v?["","¼","½","¾","1"][v/90]:"0",xl:"How much later the wave starts, in turns"}),q=Array.from({length:9},(_,i)=>[45*i,R["turn/"+45*(i%8)][1]]);
    line(g,[[a.x(0),a.y(0)],[a.x(360),a.y(0)]],css("--sub"),1.2);line(g,q.map(([x,y])=>[a.x(x),a.y(y)]),css("--lilac"),2.6);g.fillStyle=css("--lilac");for(const [x,y] of q){g.beginPath();g.arc(a.x(x),a.y(y),3.2,0,7);g.fill()}
    if(main&&+$("MakeSize").value===SHARES.indexOf(.9))dot(g,a.x(turn()),a.y(R["turn/"+turn()][1]))}
  }
  function chargeCharts(){
   const plot=(g,a,q,color)=>{line(g,q.map(([x,y])=>[a.x(x),a.y(y)]),color,2.6);g.fillStyle=color;for(const [x,y] of q){g.beginPath();g.arc(a.x(x),a.y(y),3.2,0,7);g.fill()}};
   {const [g,W,H]=fit($("MakeHit")),a=axes(g,W,H,{x0:0,x1:1,y0:0,y1:1.05,yt:[0,.25,.5,.75,1],yf:v=>pct(v,0),xt:[0,.2,.4,.6,.8,1],xf:v=>pct(v,0),xl:"How far the light turns the pairs at the start, over the limit"});
    plot(g,a,SHARES.map(s=>[s,R["hit/strength/"+s][4]]),css("--lilac"));tag(g,"still in its place",a.x(.9),a.y(R["hit/strength/0.9"][4])+22,css("--lilac"))}
   {const w=makeData.wipe,s=makeData.again.map(q=>q[0]),[g,W,H]=fit($("MakeWipes")),a=axes(g,W,H,{x0:1,x1:w.length,y0:0,y1:.45,yt:[0,.1,.2,.3,.4],yf:v=>pct(v,0),xt:w.map((_,i)=>i+1),xf:v=>v,xl:"Rings sent"}),on=q=>q.map((y,i)=>[i+1,y]);
    plot(g,a,on(s),css("--sea"));plot(g,a,on(w),css("--lilac"));tag(g,"each like the first",a.x(s.length),a.y(s.at(-1))-9,css("--sea"));tag(g,"each weaker and upside down",a.x(w.length),a.y(w.at(-1))-12,css("--lilac"))}
  }
  // The ways three whole charges went, from above
  function paths(){
   const [g,W,H]=fit($("MakePath")),s=Math.min(W/1.5,H/1.4),at=([x,y])=>[W/2+s*x,H*.3-s*y],[X,Y]=at([0,0]);
   g.font="11px system-ui,sans-serif";g.textAlign="left";
   for(const r of [.3,.6,.9]){g.strokeStyle=css("--line");g.lineWidth=1;g.beginPath();g.arc(X,Y,r*s,0,7);g.stroke();g.fillStyle=css("--sub");const [x,y]=at([r*.64,-r*.77]);g.fillText(num(r,1)+" λ₀",x+3,y+3)}
   line(g,[[X-7,Y],[X+7,Y]],css("--ink"),1.6);line(g,[[X,Y-7],[X,Y+7]],css("--ink"),1.6);g.fillStyle=css("--ink");g.fillText("middle of the light",X+11,Y-9);
   makeData.whole.paths.forEach(([name,path],i)=>{const color=css(["--amber","--sea","--lilac"][i]);line(g,path.map(at),color,2.4);g.fillStyle=color;for(const p of makeData.whole.after[name]){g.beginPath();g.arc(...at(p),3.4,0,7);g.fill()}
    const [x,y]=at(path[0]);g.strokeStyle=color;g.lineWidth=2;g.beginPath();g.arc(x,y,6,0,7);g.stroke();g.font="600 12px system-ui,sans-serif";g.fillText("starts here",x+11,y+4)})
  }
  function freeCharts(){
   {const [g,W,H]=fit($("MakeStairs")),D=freedData.runs,big=freedData.ours.unit/.9,small=.1/.9,a=axes(g,W,H,{x0:.5,x1:1,y0:0,y1:.32,yt:[0,.1,.2,.3],yf:v=>pct(v,0),xt:[.5,.6,.7,.8,.9,1],xf:v=>pct(v,0),xl:"How far the light turns the pairs at the start, over the limit"});
    const bits=SHARES.filter(s=>s>=.5).map(s=>[a.x(s),a.y(R["strength/"+s][0])]);line(g,bits,css("--sub"),2,[3,4]);
    for(const [row,one,color] of [["small",small,"--lilac"],["strength",big,"--sea"]]){const q=freedData.shares.map(s=>[a.x(s),a.y(D[row+"/"+s][1]*one)]);q.slice(1).forEach((p,i)=>line(g,[q[i],p],css(color),p[1]===q[i][1]?3:2,p[1]===q[i][1]?[]:[3,4]));g.fillStyle=css(color);for(const s of freedData.shares){g.beginPath();g.arc(a.x(s),a.y(D[row+"/"+s][1]*one),3,0,7);g.fill()}}
    tag(g,"any amount",a.x(.76),a.y(.19),css("--sub"));tag(g,"smaller whole charges",a.x(1)-4,a.y(2*small)-9,css("--lilac"));tag(g,"whole charges",a.x(1)-4,a.y(big)+18,css("--sea"));
    if(whole()&&!near()&&shape===1&&limit()===.8&&turn()===90&&SHARES[$("MakeSize").value]>=.5){g.strokeStyle=css("--ink");g.lineWidth=2;g.beginPath();g.arc(a.x(SHARES[$("MakeSize").value]),a.y(D["strength/"+SHARES[$("MakeSize").value]][1]*big),7,0,7);g.stroke()}}
   {const [g,W,H]=fit($("MakeLines")),k=$("MakeLinesPick").value,end=freedData.ends[k],xt=[];for(let t=0;t<=end;t+=end>8?4:2)xt.push(t);worldLines(g,W,H,{end,xt,rings:xt.filter(t=>t%4===0&&t<end),tracks:freedData.tracks[k],met:freedData.events[k].filter(e=>e[1]==="cancel").map(e=>[e[0],e[2]])})}
  }
  function linesSay(){
   const k=$("MakeLinesPick").value,E=freedData.events[k],free=num(E[0][0],1)+" T₀",apart=num(freedData.runs.base[2],1)+" λ₀";
   $("MakeLinesSay").textContent=`One charge of each kind comes free at ${free}, as the light closes in on the middle. The rest of the ring pushes them apart. `+{
    base:`They end ${apart} apart.`,
    meet:`A weaker ring sent at 4 T₀, upside down, pushes them back. They meet at ${num(E.at(-1)[0],1)} T₀ and cancel. A cross marks the place.`,
    again:`Each ring after that is like the first and pushes them a little further. The last frees another pair, at ${num(E.at(-1)[0],1)} T₀.`,
    round:`Light whose field goes round in circles then draws both of them in, as it drew in one charge above. They meet at ${num(E.at(-1)[0],1)} T₀ and cancel.`}[k]
  }
  const TURNS=["on time","⅛ turn","¼ turn","⅜ turn","½ turn","⅝ turn","¾ turn","⅞ turn"];
  function controls(){
   press("MakeShape",b=>+b.dataset.k===shape);$("MakeWipe").disabled=whole();
   // A charge can only stay whole if the limit is well above what it lines up by itself.
   for(const o of $("MakeLimit").options)o.disabled=whole()&&!!o.value&&+o.value<size()+.15;if($("MakeLimit").selectedOptions[0].disabled)$("MakeLimit").value="0.8";const s=pct(strength(),0);$("MakeSizeOut").textContent=s;$("MakeSize").setAttribute("aria-valuetext",s+" of full alignment");
   const w=TURNS[$("MakeTurn").value];$("MakeTurnOut").textContent=w;$("MakeTurn").setAttribute("aria-valuetext",w+($("MakeTurn").value==="0"?"":" later"));$("MakeSide").textContent=view>1.4?"At an angle":"From above"
  }
  const again=()=>{seen=null;$("MakeClock").textContent=num(0,1)+" T₀";controls();charts();freeCharts();begin();if(playing)worker.postMessage({play:true});else toggle()};
  function draw(){if(!worker)begin();stage();readings();charts();chargeCharts();paths();freeCharts()}
  function tick(dt){for(let i=0;i<n*n;i++)flash[i]*=Math.exp(-5*dt);if(!worker)begin();stage();readings();return !(seen&&seen.broke!==null)}
  function start(){if(!worker)begin();if(seen&&seen.broke!==null){seen=null;begin()}worker.postMessage({play:true})}
  function stop(){worker?.postMessage({play:false})}
  // Sets the world up as a careful run did, with light of this shape and this much charge that comes apart or stays in one piece.
  function stand(to,charge,one=""){shape=to;$("MakeWhole").value=one;$("MakeSize").value=SHARES.length-1;$("MakeTurn").value=2;$("MakeLimit").value="0.8";$("MakeNear").value=charge;again()}
  const quicker=()=>{if(+$("MakePace").value<1){$("MakePace").value="1";$("MakePace").onchange()}};
  const look=()=>$("MakeStage").scrollIntoView({block:"center",behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"});
  function drawIn(){stand(0,"0.4","1");worker.postMessage({series:{rings:5,apart:4,ring:ring()}});quicker();look()}
  // One strong ring frees a pair. A weaker one upside down can then bring it back together.
  function release(back){stand(1,"0","1");if(back)worker.postMessage({series:{rings:1,apart:4,ring:{...ring(180),strength:.8*limit()}}});look()}
  function setup(){
   for(const b of $("MakeShape").children)b.onclick=()=>{shape=+b.dataset.k;again()};
   $("MakeAgain").onclick=again;$("MakeSame").onclick=()=>send(0);$("MakeFlip").onclick=()=>send(180);
   for(const k of ["MakeSize","MakeTurn","MakeLimit","MakeNear","MakeWhole"])$(k).onchange=again;$("MakeWipe").onclick=wipe;
   $("MakeHitShow").onclick=()=>{stand(0,"0.4");look()};$("MakeWholeShow").onclick=drawIn;$("MakeFreeShow").onclick=()=>release();$("MakeMeetShow").onclick=()=>release(true);$("MakeLinesPick").onchange=()=>{linesSay();freeCharts()};$("MakeWipeShow").onclick=()=>{stand(1,"0");look();wipe()};
   for(const k of ["MakeSize","MakeTurn"])$(k).oninput=()=>{controls();charts();freeCharts()};
   $("MakePace").onchange=()=>worker?.postMessage({set:{pace:+$("MakePace").value}});$("MakeSide").onclick=()=>{view=view>1.4?.95:Math.PI/2;controls();draw()};for(const k of ["MakePairs","MakeGlow","MakeCharge"])$(k).onchange=()=>stage();
   const c=$("MakeStage");c.onclick=()=>send(0);c.onkeydown=e=>{if(e.key!==" "&&e.key!=="Enter")return;e.preventDefault();send(0)};
   $("MakeUnit").textContent="100% would be the charge that lines up 90% of the pairs beside it, as in the other views.";
   $("MakeHonest").textContent="Worked out in your browser as you watch, in the same flat world as “Try it live”, so a charge is a rod seen end on. The light’s field lies in the picture here and its magnetic field points out of it. The grid is 128 × 128, 4 λ₀ across, with steps of 0.02 T₀. Charge is added up after a blur of 0.05 λ₀.";
   const first=SHARES.find(s=>R["strength/"+s][2]>0),quiet=SHARES.filter(s=>s<first).at(-1),top=R["strength/0.9"];
   $("MakeStrongSay").textContent=`Light that starts at ${pct(quiet,0)} of the limit leaves nothing, because no pair is ever turned past it. At ${pct(first,0)} some are, in the middle. The strongest light here left ${pct(top[0],0)} of each kind, which lines up the pairs by up to ${pct(top[3],0)}.`;
   const all=makeData.kept,past=R["hit/strength/0.9"],ends=makeData.wipe;
   $("MakeHitSay").textContent=`Light whose field goes round in circles leaves almost nothing in an empty world. Send it past a charge and it’s another story. One strong ring takes ${pct(1-past[4],0)} of the charge out of its place, and ${COUNT[all.length]} take ${pct(1-all.at(-1),0)}. Pairs that let go hand their ends on, so the patch of charge fades and spreads round the light’s path. Over the whole box there is as much as before. Light that starts at ${pct(quiet,0)} of the limit or less hardly touches it.`;
   $("MakeWipeSay").textContent=`Rings that are all alike build charge up. Send ones that get weaker and weaker, each upside down to the last, and most of it goes: from ${pct(ends[0],0)} down to ${pct(ends.at(-1),0)} here. Turning them over matters. Without that, fading rings left ${pct(R["wipe/same"][0],0)}. A magnet is wiped in a similar way, by a field that swings back and forth as it fades. The rings are 4 T₀ apart when they fade and 6 T₀ apart when they don’t.`;
   {const w=makeData.whole.after,off=(k,i=2)=>Math.hypot(...w[k][i]),d=(k,i)=>num(off(k,i),2)+" λ₀";
    $("MakeWholeSay").textContent=`Strong light whose field goes round in circles then draws the charge in. One that starts 0.6 λ₀ away spirals towards the middle of the light, a little nearer with every ring. After six rings it is ${d("base",5)} away and after ten ${d("base",9)}. The hops need no push of their own. Over the first three rings they gave back ${pct(makeData.whole.freed,0)} of the energy we sent in, on balance. Light that points one way across the middle hardly moves it, and nor does weak light.`;
    $("MakeWholeOurs").textContent=`This rule is ours too, and how fast the charge goes depends on a choice in it: how near a pair must be to count. We let its say fade over 0.2 λ₀. After three rings the charge is then ${d("base")} from the middle. With 0.3 λ₀ it is ${d("check/wide")} away, and with 0.1 λ₀ it has hardly moved in, at ${d("check/near")}. So how fast it comes in tells us about our rule, not about nature. That it comes in at all held up each time, except where hardly any pairs counted. `}
   {const D=freedData.runs,up=k=>freedData.shares.find(s=>D[`${k}/${s}`][0]>0),under=freedData.shares.filter(s=>s<up("strength")).at(-1),b=freedData.budget;
    $("MakeStairsSay").textContent=`If charge can come in any amount, it grows smoothly with the light. If it only comes whole, light that starts at ${pct(under,0)} of the limit frees nothing, though ends for ${pct(D["strength/"+under][3],0)} of a charge gather. At ${pct(up("strength"),0)} one pair comes free, and stronger light still frees just one. So the step lies somewhere between, where the line is dotted. Smaller charges come free sooner, and strong light frees two pairs of them. Light whose field goes round in circles frees none, because it leaves no ends over.`;
    $("MakeFreeOurs").textContent=`This rule is ours. We chose the size of a charge, so that one alone lines up ${pct(freedData.ours.unit,0)} of the pairs beside it. The smaller ones line up 10%. Ends fade over ${num(freedData.ours.life,0)} T₀ and gather from about ${num(freedData.ours.reach,2)} λ₀ round a place. Halving or doubling the wait, or gathering from a little nearer or further, still frees one pair. We don’t make the light pay for the charges. When pairs let go the ring gives up ${pct(b.spent,0)} of the energy it brought, and the field of the two charges takes only ${pct(b.birth,0)}, but nothing in the rule passes one to the other. What the two electrons themselves would weigh isn’t counted at all. Nor do the two charges pull each other back together here, as real ones would. Only light moves them.`;
    for(const [k,label] of freedData.checks)fill("MakeFreeRows",[label,D[k][0],num(D[k][2],2)+" λ₀"]);linesSay()}
   for(const q of makeData.long)fill("MakeLongRows",[num(q[0],1)+" waves",num(q[1],1),pct(q[2],0),num(q[3],2)]);
   $("MakeLongSay").textContent="Longer trains are more like steady light, so we sent some in. They make more pairs let go and still leave charge, but in patches of both kinds. By two and a half waves hardly any of it lies to one side. We haven’t tried longer ones, or his loop itself.";
   for(const [k,label] of makeData.checks){const hit=R[k==="base"?"hit":k.replace("check","hit")];fill("MakeRows",[label,pct(R[k][0],1),pct(R[k][3],1),k.startsWith("law")?"not tried":pct(hit[4],1),k.startsWith("law")?"not tried":num(Math.hypot(...makeData.whole.after[k][2]),2)+" λ₀"])}
   const b=makeData.budget;const h=makeData.holds;$("MakeHold").textContent=`Only loosely. The charge from one strong ring keeps the pairs near it lined up, so weak light there could turn ${num(h[0],3)} times in each T₀. That is just faster than the ceiling of ${num(flatWorld.ceiling,3)}, the quickest any wave can go in open space, so it shouldn’t get away. A lone charge that lines up 90% of the pairs holds light at ${num(h[2],2)}. We worked this out for light put there afterwards. The ring itself mostly leaves.`;
   $("MakeBudget").textContent=`Of the energy the main ring starts with, ${pct(b.spent,0)} goes in letting go and ${pct(b.still,0)} stays in the field of the charge it leaves. The rest flies off as light or still shakes the pairs when the run ends.`;
   controls()
  }
  function show(part){if(part==="whole"){drawIn();return}if(part==="free"){release(true);return}if(!["0","1","2"].includes(part))return;shape=+part;controls();if(worker)again()}
  return {draw,tick,start,stop,setup,show}
 })();
