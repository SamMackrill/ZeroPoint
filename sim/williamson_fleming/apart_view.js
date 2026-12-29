// --- What could keep two electrons apart? ---
const apartData=/*APART*/;
const rivals=(()=>{
 const D=apartData,{min,max,abs,floor,round,hypot,sqrt,log10}=Math,clamp=(v,a,b)=>max(a,min(b,v)),AT=Object.fromEntries(D.set.rows.map((k,i)=>[k,i]));
 const WHO={electron:["Two electrons",-1,-1],positron:["An electron and a positron",-1,1],proton:["An electron and a proton",-1,1]},ONLY=.1,ACROSS=21;
 let who="electron",strong=1400,push=.2,t=0;
 const reels={},sheet=document.createElement("canvas");
 const put=(k,v)=>{const e=$("Apart"+k);if(e.textContent!==v)e.textContent=v},value=k=>$("Apart"+k).value,name=(w=who,s=strong,p=push)=>[w,s,p].join("/"),run=(k=name())=>D.films[k];
 /** How many pm a unit of length is, and how many keV a unit of energy, for one that weighs what an electron does */
 const pm=r=>D.set.compton*r.start.energy/2/D.set.spin,kev=r=>510.99895/r.start.energy,zs=r=>pm(r)/299.792458*1e3,gap=(r,q)=>hypot(...["x","y","z"].map(a=>q[AT[a+1]]-q[AT[a+0]]))*pm(r);
 const fast=p=>510.99895*(sqrt(1+p*p)-1),last=(r=run())=>r.rows.at(-1)[AT.time]*zs(r),over=()=>t>=last()-1e-6;
 const row=(r=run(),u=t)=>{const {rows}=r,i=clamp(u/zs(r)/rows[1][AT.time],0,rows.length-1),a=min(rows.length-2,floor(i)),f=i-a;return rows[a].map((v,j)=>v+f*(rows[a+1][j]-v))};
 /** Did they come apart again, by the end or on the way there? */
 function parted(r){const g=r.rows.map(q=>gap(r,q)),low=min(...g);return max(...g.slice(g.indexOf(low)))>low+3*pm(r)||g.at(-1)>g[0]+pm(r)}
 const left=r=>r.rows.at(-1)[AT.energy]/r.rows[0][AT.energy],times=s=>s===1?"as strong as the electric one":`${s} times as strong as the electric one`;

 // --- The film ---------------------------------------------------------------------------------------
 function reel(k){return reels[k]??=unroll({...D.films[k],size:D.set.size,cols:D.set.cols},()=>{if(root.hidden)return;if(!$("View_apart").hidden){if(name()===k)picture()}else if(mode===10&&!playing)story.draw()})}
 /** The waves are blue or pink, by which way their count goes. The field of the second charge is a haze with lines of equal strength: gold round matter, lilac round antimatter. */
 function paint(r,u){
  const [nx,ny]=D.set.size,Z=2,X=nx*Z,Y=ny*Z,f0=clamp(u/zs(r)/r.rows[1][AT.time],0,r.rows.length-1),a=min(r.rows.length-2,floor(f0)),f=f0-a,o=q=>(floor(q/D.set.cols)*ny)*r.wide+(q%D.set.cols)*nx,A=o(a),B=o(a+1),[M,C,P]=r.sheets,W=r.wide;
  sheet.width=X;sheet.height=Y;const g=sheet.getContext("2d"),d=g.createImageData(X,Y),e=d.data;
  for(let y=0;y<Y;y++){
   const v=clamp((y+.5)/Z-.5,0,ny-1.001),y0=floor(v),b=v-y0;
   for(let x=0;x<X;x++){
    const h=clamp((x+.5)/Z-.5,0,nx-1.001),x0=floor(h),c=h-x0,k=y0*W+x0,w0=(1-b)*(1-c),w1=(1-b)*c,w2=b*(1-c),w3=b*c,at=q=>{const i=A+k,j=B+k;return ((1-f)*(w0*q[i]+w1*q[i+1]+w2*q[i+W]+w3*q[i+W+1])+f*(w0*q[j]+w1*q[j+1]+w2*q[j+W]+w3*q[j+W+1]))/255};
    const m=at(M),n=2*at(C)-1,p=2*at(P)-1,edge=clamp(min(x,y,X-1-x,Y-1-y)/(8*Z),0,1),l=clamp(1.2*m-.1,0,1)*edge,s=clamp(n*abs(n)/max(m*m,.02),-1,1),far=max(0,abs(p)-.012),step=sqrt(far)*9,near=abs(step-round(step)),z=min(1,1.1*far**.8*.5+(far>.02&&near<.12?.34*(1-near/.12):0))*edge*(1-.55*l),i=4*((Y-1-y)*X+x),F=p>0?[255,206,96]:[176,140,255],w=s>0?[80,205,255]:[255,120,200],out=l+z*(1-l);
    for(let j=0;j<3;j++){const q=200+abs(s)*(w[j]-200);e[i+j]=out?(l*q+z*(1-l)*F[j])/out:0}e[i+3]=255*out
   }
  }g.putImageData(d,0,0);return sheet
 }
 function ball(g,x,y,r,q){const G=g.createRadialGradient(x-r*.35,y-r*.4,r*.1,x,y,r);for(const [k,c] of q>0?[[0,"#ffb09a"],[.55,"#d9482f"],[1,"#7d2214"]]:[[0,"#a9d2ff"],[.55,"#2f74d9"],[1,"#143a7d"]])G.addColorStop(k,c);g.fillStyle=G;g.beginPath();g.arc(x,y,r,0,7);g.fill();g.strokeStyle="#fff";g.lineWidth=max(1.5,r*.2);g.beginPath();g.moveTo(x-r*.5,y);g.lineTo(x+r*.5,y);if(q>0){g.moveTo(x,y-r*.5);g.lineTo(x,y+r*.5)}g.stroke()}
 function scene(g,W,H,k=name(),u=t,plain=false){
  const r=reel(k),film=D.films[k],q=row(film,u),one=pm(film),K=W/ACROSS*one,[nx,ny]=D.set.size.map(n=>n*D.set.m*K),X=v=>W/2+v*K,Y=v=>H/2-v*K,back=g.createRadialGradient(W/2,H/2,10,W/2,H/2,W*.7);
  back.addColorStop(0,"#0b2135");back.addColorStop(1,"#040b15");g.fillStyle=back;g.fillRect(0,0,W,H);
  if(r.ready){g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(paint(r,u),X(q[AT.grid_x])-nx/2,Y(q[AT.grid_y])-ny/2,nx,ny)}else if(!plain){g.fillStyle="#cfe0ea";g.font="600 14px system-ui,sans-serif";g.textAlign="center";g.fillText("Getting the film ready …",W/2,H/2)}
  const share=q[AT.share],signs=WHO[k.split("/")[0]].slice(1);g.globalAlpha=clamp(share,0,1);if(share>.02)signs.forEach((c,i)=>ball(g,X(q[AT["x"+i]]),Y(q[AT["y"+i]]),max(6,.011*W),c));g.globalAlpha=1;
  if(!plain){g.strokeStyle=g.fillStyle="#cfe0ea";g.lineWidth=2;g.beginPath();g.moveTo(16,20);g.lineTo(16+2*W/ACROSS,20);g.stroke();g.font="600 11px system-ui,sans-serif";g.textAlign="center";g.fillText("2 pm",16+W/ACROSS,36)}
  return r.ready
 }

 // --- What it says -----------------------------------------------------------------------------------
 const percent=v=>num(100*v,0)+"%";
 function words(){
  const r=run(),q=row(),d=gap(r,q),low=min(...r.rows.filter(p=>p[AT.time]*zs(r)<=t+1e-6).map(p=>gap(r,p))),ends=parted(r),early=t<16*zs(r),gone=q[AT.share]<.5;
  put("Left",gone?"together":num(d,1));put("LeftSay",gone?"and their charges have cancelled":"pm apart");put("Right",num(t,0));put("RightSay","zeptoseconds have gone by");
  const same=who!=="positron",field=strong===1?"The second charge is there, but far too weak to see.":same?"The gold haze is the field of the second charge. Its lines crowd between the two and push.":"Gold is the field of the second charge round matter, lilac round antimatter. Between the two they pull.";
  put("Say",early?`We push ${who==="electron"?"both electrons":"each"} towards the other. ${field}`:
   who==="positron"?(left(r)>.5||t<.7*last()?"They pull each other in with both charges, and their counts cancel.":`They wipe each other out. By the end of the film ${percent(1-left(r))} of their energy has gone off as light and other waves.`):
   ends?(d>low+.4?`They came as near as ${num(low,1)} pm, turned round, and part again.`:"They slow down. The nearer they get, the harder the second charge pushes them back."):
   d>9&&t<.5*last()?"They come nearer and nearer. The second charge isn’t strong enough to stop them.":
   who==="proton"?"They melt into one lump, and their electric charges cancel.":"They have melted into one, like two drops of water. Real electrons never do that.");
  put("FilmOut",num(t,0)+" zs");$("ApartFilm").value=String(round(1000*t/last()));graph()
 }
 function graph(){
  const [g,W,H]=fit($("ApartLine")),r=run(),top=26,a=axes(g,W,H,{x0:0,x1:D.set.long,y0:0,y1:top,yt:[0,5,10,15,20,25],yf:v=>num(v,0),xt:[0,50,100,150,200],xf:v=>num(v,0),xl:"Time, zeptoseconds"}),path=(q,upto=1e9)=>q.rows.filter(p=>p[AT.time]*zs(q)<=upto&&p[AT.share]>.5).map(p=>[a.x(min(D.set.long,p[AT.time]*zs(q))),a.y(min(top,gap(q,p)))]);
  for(const s of D.set.strengths){const q=D.films[name(who,s)];if(q&&q!==r)line(g,path(q),css("--grid"),2)}
  line(g,path(r),css("--grid"),2);line(g,path(r,t),css("--sea"),3);$("ApartKey").innerHTML='<span>how far apart they are, pm:</span><span style="color:var(--sea)">this film</span><span>grey: the same push with a second charge that is weaker or stronger</span>'
 }
 /** Each film, as a button that says how it ends. One row for each strength, one column for each push. */
 function table(){
  const box=$("ApartTable");if(!box.childElementCount){
   const head=document.createElement("tr");head.innerHTML="<th scope=\"col\">Second charge</th>"+D.set.pushes.map(p=>`<th scope="col">${num(fast(p),fast(p)<1?1:0)} keV</th>`).join("");box.append(head);
   for(const s of D.set.strengths){const tr=document.createElement("tr"),th=document.createElement("th");th.scope="row";th.textContent=s===1?"as Fleming’s":s+" times";tr.append(th);for(const p of D.set.pushes){const td=document.createElement("td"),b=document.createElement("button"),ok=parted(D.films[name("electron",s,p)]);b.dataset.strong=s;b.dataset.push=p;b.textContent=ok?"part":"melt";b.className=ok?"blOk":"blNo";b.setAttribute("aria-label",`Second charge ${times(s)}, each with ${num(fast(p),1)} keV: they ${ok?"part again":"melt into one"}`);b.onclick=()=>{who="electron";strong=s;push=p;go()};td.append(b);tr.append(td)}box.append(tr)}
  }
  for(const b of box.querySelectorAll("button"))b.setAttribute("aria-pressed",String(who==="electron"&&+b.dataset.strong===strong&&+b.dataset.push===push))
 }
 const BUTTONS={electron:"Two",positron:"Anti",proton:"Atom"};
 function controls(){
  for(const [k,b] of Object.entries(BUTTONS))$("Apart"+b+"Show").setAttribute("aria-pressed",String(k===who));$("ApartTableBox").hidden=who!=="electron";$("ApartStrongBox").hidden=who==="electron";$("ApartStrong").value=String(strong);table();
  put("Top",`Second charge ${times(strong)}`);$("ApartStage").setAttribute("aria-label",`A film, seen from above. ${WHO[who][0]}, each with a wave in it, drawn as clouds of light, are pushed together. The second charge is ${times(strong)}. Slide Go to, or press Play.`)
 }
 function picture(){const [g,W,H]=fit($("ApartStage"));scene(g,W,H);words()}
 const go=()=>{if(playing)pause();t=calm()?last():0;controls();picture();if(!calm())toggle()};
 function forward(dt){if(reel(name()).ready)t=min(last(),t+dt*18*+value("Pace"))}

 // --- The charts --------------------------------------------------------------------------------------
 /** What the map says: for each reach and strength, how much energy two may bring and still part, and how little makes them melt. In keV, for both together. */
 const holds=D.map,plain=holds.find(q=>q.strong===1),wide=q=>q.start.wide*D.set.compton,COLOURS={2.5:"--mut",5:"--amber",10:"--sea",20:"--violet"};
 const strengths=[100,200,500,1000,2000,4000],across=(id,o)=>{const [g,W,H]=fit($(id));return [g,axes(g,W,H,{x0:2,x1:log10(4000),xt:strengths.map(log10),xf:v=>num(round(10**v),0),xl:"How strong the second charge is, in electric ones",...o})]};
 function chart(){
  const rows=D.set.reaches.map(r=>[r,holds.filter(q=>q.reach===r&&q.strong>1)]);
  {const top=1.08*max(...holds.map(q=>q.bears??0)),by=top>150?50:top>60?20:10,[g,a]=across("ApartHold",{y0:0,y1:top,yt:Array.from({length:12},(_,i)=>i*by).filter(v=>v<=top),yf:v=>num(v,0)});
   for(const [r,q] of rows){const p=q.filter(v=>v.bears!==null).map(v=>[a.x(log10(v.strong)),a.y(v.bears)]);line(g,p,css(COLOURS[r]),2.6);g.fillStyle=css(COLOURS[r]);for(const [x,y] of p){g.beginPath();g.arc(x,y,3.6,0,7);g.fill()}}}
  $("ApartHoldKey").innerHTML='<span>the most energy that two may bring and still part, keV. The push fades beyond:</span>'+rows.map(([r])=>`<span style="color:var(${COLOURS[r]})">${num(reach(r),1)} pm</span>`).join("");
  {const top=5*Math.ceil(max(...holds.map(wide))/5),[g,a]=across("ApartSize",{y0:0,y1:top,yt:[0,5,10,15,20,25,30].filter(v=>v<=top),yf:v=>num(v,0)});for(const [r,q] of rows)line(g,q.map(v=>[a.x(log10(v.strong)),a.y(wide(v))]),css(COLOURS[r]),2.6);line(g,[[a.x(2),a.y(wide(plain))],[a.x(log10(4000)),a.y(wide(plain))]],css("--ink"),1.4,[5,5])}
  $("ApartSizeKey").innerHTML='<span>radius of the electron, pm, with the same colours</span><span>dashed: without a second charge</span>'
 }
 const reach=r=>r*pm(holds.find(q=>q.reach===r&&q.strong===1000));
 /** How many times harder than the electric charges the second ones push at a distance of d pm */
 const harder=(q,d)=>{const x=d/pm(q)/q.reach;return q.strong*(q.felt/2/D.set.spin)**2*(1+x)*Math.exp(-x)},some=v=>num(v<30?round(v):v<300?10*round(v/10):50*round(v/50),0),nearest=k=>min(...D.films[k].rows.map(q=>gap(D.films[k],q)));
 function numbers(){
  const at=(r,s)=>holds.find(q=>q.reach===r&&q.strong===s),usual=at(D.set.reach,400),strongest=at(D.set.reach,1400),bore=holds.filter(q=>q.bears!==null),best=bore.reduce((a,b)=>b.bears>a.bears?b:a),burst=holds.find(q=>q.reach===D.set.reach&&q.bears===null),last=holds[holds.indexOf(burst)-1],keep=(k,v)=>{$("Apart"+k).innerHTML=v};
  keep("Needs",`<strong>The more energy they bring, the stronger it has to be.</strong> Each dot is the most that two can bring with them and still part. If the second charge is only as strong as the electric one, they melt even with ${num(plain.tried.find(q=>!q[1])[2],1)} keV. ${usual.strong} times as strong, it can turn back ${num(usual.bears,0)} keV, and ${strongest.strong} times as strong ${num(strongest.bears,0)} keV. The most that any of these turned back was ${num(best.bears,0)} keV. Whoever brings more gets through, and melts.`);
  keep("Cost",`<strong>The push works inside each electron too.</strong> Each part of its wave pushes the rest away. So an electron with a second charge ${last.strong} times as strong is ${num(wide(last),1)} pm in radius, and not ${num(wide(plain),1)}. At ${burst.strong} times it bursts: the wave leaves the charge, and spreads out to ${num(wide(burst),0)} pm. So we can’t just make the push stronger until nobody gets through.`);
  keep("Real",`<strong>No.</strong> Let two real electrons set off like ours, ${D.set.begin} pm apart and with ${num(fast(.2),0)} keV each, and they come within ${num(1.44/2/fast(.2),2)} pm before their electric charges turn them round. With a second charge ${strongest.strong} times as strong, ours turn round at ${num(nearest("electron/1400/0.2"),0)} pm. At ${D.set.begin} pm it already pushes ${some(harder(strongest,D.set.begin))} times as hard as their electric charges do. Nobody could miss that. In 1954 Arthur Ashkin and two others shot electrons at electrons, and positrons at electrons, with about a million electronvolts. Both bounced off as they should with nothing but their electric charges, to within about 8%.`);
  keep("Learned",`A push doesn’t take away what makes ours melt. Two waves still pull each other in when they touch, as one hole in the aether costs less than two. The push only puts a hill in front of that, and whoever is fast enough gets over it. Real electrons stay two however hard they are shot at each other. So what is missing is a reason why two waves can’t share one hole at all.`);
  $("ApartFine").textContent=`The films are from a grid with ${num(D.set.m*pm(D.films["electron/1/0.1"]),2)} pm between places, in a box of ${D.set.size.length} … `;
 }
 function show(part){
  const [w,s,p]=(part||"").split("-");if(part==="melts"){who="electron";strong=1;push=.1}else if(part==="part"||!WHO[w]){who="electron";strong=1400;push=.2}else{who=w;strong=[1,1400].includes(+s)||w==="electron"&&D.set.strengths.includes(+s)?+s:1400;push=w==="electron"&&D.set.pushes.includes(+p)?+p:ONLY}
  go()
 }
 function setup(){
  numbers();for(const [k,b] of Object.entries(BUTTONS))$("Apart"+b+"Show").onclick=()=>{who=k;push=k==="electron"?.2:ONLY;if(k!=="electron"&&strong!==1)strong=1400;go()};
  $("ApartAgain").onclick=()=>{go()};$("ApartStrong").onchange=()=>{strong=+value("Strong");go()};$("ApartFilm").oninput=()=>{if(playing)pause();t=+value("Film")/1000*last();picture()}
 }
 return {draw(){controls();picture();chart()},tick(dt){forward(clamp(dt,0,.05));picture();return !over()},start(){if(over())t=0;controls()},setup,show,scene}
})();
