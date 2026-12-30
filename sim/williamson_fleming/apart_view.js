// --- What could keep two electrons apart? ---
const apartData=/*APART*/;
const rivals=(()=>{
 const D=apartData,{min,max,abs,floor,round,hypot,sqrt,log10}=Math,clamp=(v,a,b)=>max(a,min(b,v)),AT=Object.fromEntries(D.set.rows.map((k,i)=>[k,i]));
 const WHO={electron:["Two electrons",-1,-1],positron:["An electron and a positron",-1,1],proton:["An electron and a proton",-1,1]},ONLY=.1,ACROSS=21,LINES=.35;
 let who="electron",strong=1400,push=.2,t=0;
 const reels={},sheet=document.createElement("canvas");
 const put=(k,v)=>{const e=$("Apart"+k);if(e.textContent!==v)e.textContent=v},value=k=>$("Apart"+k).value,name=(w=who,s=strong,p=push)=>[w,s,p].join("/"),run=(k=name())=>D.films[k];
 /** How many pm a unit of length is, and how many keV a unit of energy, for one that weighs what an electron does */
 const pm=r=>D.set.compton*r.start.energy/2/D.set.spin,kev=r=>510.99895/r.start.energy,zs=r=>pm(r)/299.792458*1e3,gap=(r,q)=>hypot(...["x","y","z"].map(a=>q[AT[a+1]]-q[AT[a+0]]))*pm(r);
 const fast=p=>510.99895*(sqrt(1+p*p)-1),last=(r=run())=>r.rows.at(-1)[AT.time]*zs(r),over=()=>t>=last()-1e-6;
 const row=(r=run(),u=t)=>{const {rows}=r,i=clamp(u/zs(r)/rows[1][AT.time],0,rows.length-1),a=min(rows.length-2,floor(i)),f=i-a;return rows[a].map((v,j)=>v+f*(rows[a+1][j]-v))};
 /** How they end: they "part" without touching, they "melt", or they do and that gets drawn out into a "tube" */
 const JOINED=.03,ENDS={part:["part","blOk","they turn round and part"],melt:["melt","blNo","they melt into one"],tube:["melt, long","blMid","they melt into one, and that is drawn out into a long tube"]};
 function ending(r){const g=r.rows.map(q=>gap(r,q));return touch(r)<Infinity?g.at(-1)>g[0]?"tube":"melt":"part"}
 /** When the two touch, in zeptoseconds. From then on they are one lump, the charges wander about in it, and `gap` only says how far apart its two halves are. */
 function touch(r){const q=r.rows.find(p=>p[AT.between]>JOINED);return q?q[AT.time]*zs(r):Infinity}
 const waves=q=>q[AT.wave0]+q[AT.wave1],left=r=>r.rows.at(-1)[AT.energy]/r.rows[0][AT.energy],times=s=>s===1?"as strong as the electric one":`${s} times as strong as the electric one`;

 // --- The film ---------------------------------------------------------------------------------------
 function reel(k){return reels[k]??=unroll({...D.films[k],size:D.set.size,cols:D.set.cols},r=>{smooth(r);if(root.hidden)return;if(!$("View_apart").hidden){if(name()===k)picture()}else if(mode===10&&!playing)story.draw()})}
 /** The field is kept in 256 steps. Even them out, or its lines would be ragged. */
 function smooth(r){
  const [nx,ny]=D.set.size,W=r.wide,H=r.sheets[2].length/W;let q=Float32Array.from(r.sheets[2]);
  for(const [step,n] of [[1,nx],[W,ny],[1,nx],[W,ny],[1,nx],[W,ny]]){const f=new Float32Array(q.length);for(let y=0;y<H;y++)for(let x=0;x<W;x++){const i=y*W+x,k=(step===1?x:y)%n;f[i]=(q[k?i-step:i]+2*q[i]+q[k<n-1?i+step:i])/4}q=f}
  r.sheets[2]=q
 }
 /** The waves are blue or pink, by which way their count goes. The field of the second charge is a haze with lines of equal strength: gold round matter, lilac round antimatter. */
 function paint(r,u){
  const [nx,ny]=D.set.size,Z=2,X=nx*Z,Y=ny*Z,f0=clamp(u/zs(r)/r.rows[1][AT.time],0,r.rows.length-1),a=min(r.rows.length-2,floor(f0)),f=f0-a,o=q=>(floor(q/D.set.cols)*ny)*r.wide+(q%D.set.cols)*nx,A=o(a),B=o(a+1),[M,C,P]=r.sheets,W=r.wide;
  sheet.width=X;sheet.height=Y;const g=sheet.getContext("2d"),d=g.createImageData(X,Y),e=d.data;
  for(let y=0;y<Y;y++){
   const v=clamp((y+.5)/Z-.5,0,ny-1.001),y0=floor(v),b=v-y0;
   for(let x=0;x<X;x++){
    const h=clamp((x+.5)/Z-.5,0,nx-1.001),x0=floor(h),c=h-x0,k=y0*W+x0,w0=(1-b)*(1-c),w1=(1-b)*c,w2=b*(1-c),w3=b*c,at=q=>{const i=A+k,j=B+k;return ((1-f)*(w0*q[i]+w1*q[i+1]+w2*q[i+W]+w3*q[i+W+1])+f*(w0*q[j]+w1*q[j+1]+w2*q[j+W]+w3*q[j+W+1]))/255};
    const m=at(M),n=2*at(C)-1,p=2*at(P)-1,edge=clamp(min(x,y,X-1-x,Y-1-y)/(8*Z),0,1),l=clamp(1.15*m**1.5,0,1)*edge,s=clamp(1.3*n*abs(n)/max(m*m,.02),-1,1),far=abs(p),step=Math.log(max(far,1e-3)/.05)/LINES,near=abs(step-round(step))*far*LINES/.007,z=min(1,.55*far**.7*clamp(far/.03-.5,0,1)+(step>-.5&&near<1?.5*(1-near):0))*edge*(1-.7*l),i=4*((Y-1-y)*X+x),F=p>0?[255,206,96]:[176,140,255],w=s>0?[80,205,255]:[255,120,200],out=l+z*(1-l);
    for(let j=0;j<3;j++){const c=175+abs(s)*(w[j]-175),q=c+(255-c)*.3*m**6;e[i+j]=out?(l*q+z*(1-l)*F[j])/out:0}e[i+3]=255*out
   }
  }g.putImageData(d,0,0);return sheet
 }
 function ball(g,x,y,r,q){const G=g.createRadialGradient(x-r*.35,y-r*.4,r*.1,x,y,r);for(const [k,c] of q>0?[[0,"#ffb09a"],[.55,"#d9482f"],[1,"#7d2214"]]:[[0,"#a9d2ff"],[.55,"#2f74d9"],[1,"#143a7d"]])G.addColorStop(k,c);g.fillStyle=G;g.beginPath();g.arc(x,y,r,0,7);g.fill();g.strokeStyle="#fff";g.lineWidth=max(1.5,r*.2);g.beginPath();g.moveTo(x-r*.5,y);g.lineTo(x+r*.5,y);if(q>0){g.moveTo(x,y-r*.5);g.lineTo(x,y+r*.5)}g.stroke()}
 function scene(g,W,H,k=name(),u=t,plain=false){
  const r=reel(k),film=D.films[k],q=row(film,u),one=pm(film),K=W/ACROSS*one,[nx,ny]=D.set.size.map(n=>n*D.set.m*K),X=v=>W/2+v*K,Y=v=>H/2-v*K,back=g.createRadialGradient(W/2,H/2,10,W/2,H/2,W*.7);
  back.addColorStop(0,"#0b2135");back.addColorStop(1,"#040b15");g.fillStyle=back;g.fillRect(0,0,W,H);
  if(r.ready){g.imageSmoothingEnabled=true;g.imageSmoothingQuality="high";g.drawImage(paint(r,u),X(q[AT.grid_x])-nx/2,Y(q[AT.grid_y])-ny/2,nx,ny)}else if(!plain){g.fillStyle="#cfe0ea";g.font="600 14px system-ui,sans-serif";g.textAlign="center";g.fillText("Getting the film ready …",W/2,H/2)}
  const share=q[AT.share],signs=WHO[k.split("/")[0]].slice(1),seen=signs[0]===signs[1]?1-(u-touch(film))/12:1;g.globalAlpha=clamp(min(share,seen),0,1);if(g.globalAlpha>.02)signs.forEach((c,i)=>ball(g,X(q[AT["x"+i]]),Y(q[AT["y"+i]]),max(6,.011*W),c));g.globalAlpha=1;
  if(!plain){g.strokeStyle=g.fillStyle="#cfe0ea";g.lineWidth=2;g.beginPath();g.moveTo(16,20);g.lineTo(16+2*W/ACROSS,20);g.stroke();g.font="600 11px system-ui,sans-serif";g.textAlign="center";g.fillText("2 pm",16+W/ACROSS,36)}
  return r.ready
 }

 // --- What it says -----------------------------------------------------------------------------------
 const percent=v=>num(100*v,0)+"%";
 function words(){
  const r=run(),q=row(),d=gap(r,q),low=min(...r.rows.filter(p=>p[AT.time]*zs(r)<=t+1e-6).map(p=>gap(r,p))),ends=ending(r),one=touch(r),melted=who==="electron"&&t>one,early=t<16*zs(r),gone=q[AT.share]<.5;
  put("Left",gone?"together":melted?"as one":num(d,1));put("LeftSay",gone?"and their charges have cancelled":melted?"they have melted":"pm apart");put("Right",num(t,0));put("RightSay","zeptoseconds have gone by");
  const same=who!=="positron",field=strong===1?"The second charge is there, but far too weak to see.":same?"The gold haze is the field of the second charge. It piles up between the two and pushes them back.":"Gold is the field of the second charge round matter, lilac round antimatter. Between the two they pull.";
  put("Say",early?`We push ${who==="electron"?"both electrons":"each"} towards the other. ${field}`:
   who==="positron"?(waves(q)/waves(r.rows[0])>.2?"They pull each other in with both charges, and their counts cancel.":`They wipe each other out. By the end of the film ${percent(1-waves(r.rows.at(-1))/waves(r.rows[0]))} of their waves are gone, and ${percent(1-left(r))} of the energy has left as light and other waves.`):
   ends==="tube"?(t<one?"They come nearer and nearer. This time they are too fast for the second charge.":d<9?"They have got through, and melted into one.":"The second charge draws them out into a long tube. The two electric charges wander about in it. But they don’t come apart again: the wave goes all the way from one end to the other."):
   ends==="part"?(d>low+.4?`They came as near as ${num(low,1)} pm, turned round, and part again.`:"They slow down. The nearer they get, the harder the second charge pushes them back."):
   d>9&&t<.5*last()?"They come nearer and nearer. The second charge isn’t strong enough to stop them.":
   who==="proton"?"They melt into one lump, and their electric charges cancel.":"They have melted into one, like two drops of water. Real electrons never do that.");
  put("FilmOut",num(t,0)+" zs");$("ApartFilm").value=String(round(1000*t/last()));graph()
 }
 function graph(){
  const [g,W,H]=fit($("ApartLine")),r=run(),top=26,until=max(D.set.long,last(r)),a=axes(g,W,H,{x0:0,x1:until,y0:0,y1:top,yt:[0,5,10,15,20,25],yf:v=>num(v,0),xt:until>900?[0,250,500,750,1000]:until>250?[0,100,200,300]:[0,50,100,150,200],xf:v=>num(v,0),xl:"Time, zeptoseconds"}),path=(q,upto=1e9)=>q.rows.filter(p=>p[AT.time]*zs(q)<=upto&&p[AT.share]>.5).map(p=>[a.x(min(until,p[AT.time]*zs(q))),a.y(min(top,gap(q,p)))]);
  for(const s of D.set.strengths){const q=D.films[name(who,s)];if(q&&q!==r)line(g,path(q),css("--line"),2)}
  const one=touch(r);line(g,path(r),css("--line"),2);line(g,path(r,min(t,one)),css("--sea"),3);if(t>one)line(g,path(r,t).slice(max(0,path(r,one).length-1)),css("--sea"),2,[2,4]);
  $("ApartKey").innerHTML=`<span>how far apart they are, pm:</span><span style="color:var(--sea)">this film</span>${one<Infinity?"<span>dotted: they are one, and this is how far apart its two halves are</span>":""}<span>grey: the same push with a second charge that is weaker or stronger</span>`
 }
 /** Each film, as a button that says how it ends. One row for each strength, one column for each push. */
 function table(){
  const box=$("ApartTable");if(!box.childElementCount){
   const head=document.createElement("tr");head.innerHTML="<th scope=\"col\">Second charge</th>"+D.set.pushes.map(p=>`<th scope="col">${num(fast(p),fast(p)<1?1:0)} keV</th>`).join("");box.append(head);
   for(const s of D.set.strengths){const tr=document.createElement("tr"),th=document.createElement("th");th.scope="row";th.textContent=s===1?"as Fleming’s":s+" times";tr.append(th);for(const p of D.set.pushes){const td=document.createElement("td"),b=document.createElement("button"),[text,look,end]=ENDS[ending(D.films[name("electron",s,p)])];b.dataset.strong=s;b.dataset.push=p;b.textContent=text;b.className=look;b.setAttribute("aria-label",`Second charge ${times(s)}, each with ${num(fast(p),1)} keV: ${end}`);b.onclick=()=>{who="electron";strong=s;push=p;go()};td.append(b);tr.append(td)}box.append(tr)}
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
 function forward(dt){if(reel(name()).ready)t=min(last(),t+dt*max(18,last()/15)*+value("Pace"))}

 // --- The charts --------------------------------------------------------------------------------------
 /** What the map says: for each reach and strength, how much energy two may bring and still part, and how little makes them melt. In keV, for both together. */
 const holds=D.map,bore=holds.filter(q=>q.bears!==null),plain=holds.find(q=>q.strong===1),wide=q=>q.start.wide*D.set.compton,holdsTogether=q=>q.melted!==null&&q.melted.shares[0]>.9,COLOURS={2.5:"--sub",5:"--amber",10:"--sea",20:"--lilac"};
 const strengths=[100,200,500,1000,2000,4000],across=(id,o)=>{const [g,W,H]=fit($(id));return [g,axes(g,W,H,{x0:2,x1:log10(4000),xt:strengths.map(log10),xf:v=>num(round(10**v),0),xl:"How strong the second charge is, in electric ones",...o})]};
 function chart(){
  const rows=D.set.reaches.map(r=>[r,holds.filter(q=>q.reach===r&&q.strong>1)]),dots=(g,p,c)=>{line(g,p,c,2.6);g.fillStyle=c;for(const [x,y] of p){g.beginPath();g.arc(x,y,3.6,0,7);g.fill()}},far=rows.map(([r])=>`<span style="color:var(${COLOURS[r]})">${num(reach(r),1)} pm</span>`).join("");
  {const low=.92,top=1.02,[g,a]=across("ApartOnePlot",{y0:100*low,y1:100*top,yt:[92,94,96,98,100,102,104,106].filter(v=>v<=100*top),yf:v=>num(v,0)+"%"});line(g,[[a.x(2),a.y(100)],[a.x(log10(4000)),a.y(100)]],css("--ink"),1.4,[5,5]);for(const [r,q] of rows)dots(g,q.filter(holdsTogether).map(v=>[a.x(log10(v.strong)),a.y(100*v.melted.weighs)]),css(COLOURS[r]))}
  $("ApartOneKey").innerHTML='<span>what two weigh as one, next to two apart. The push fades beyond:</span>'+far;
  {const top=1.08*max(...holds.map(q=>q.bears??0)),by=top>150?50:top>60?20:10,[g,a]=across("ApartHold",{y0:0,y1:top,yt:Array.from({length:12},(_,i)=>i*by).filter(v=>v<=top),yf:v=>num(v,0)});
   for(const [r,q] of rows)dots(g,q.filter(v=>v.bears!==null).map(v=>[a.x(log10(v.strong)),a.y(v.bears)]),css(COLOURS[r]))}
  $("ApartHoldKey").innerHTML='<span>the most energy that two may bring and still part, keV. The push fades beyond:</span>'+far;
  {const top=5*Math.ceil(max(...holds.map(wide))/5),[g,a]=across("ApartSize",{y0:0,y1:top,yt:[0,5,10,15,20,25,30].filter(v=>v<=top),yf:v=>num(v,0)});const at=v=>[a.x(log10(v.strong)),a.y(wide(v))];for(const [r,q] of rows){const whole=q.filter(v=>v.bears!==null);dots(g,whole.map(at),css(COLOURS[r]));line(g,q.slice(whole.length-1).map(at),css(COLOURS[r]),1.6,[3,5])}line(g,[[a.x(2),a.y(wide(plain))],[a.x(log10(4000)),a.y(wide(plain))]],css("--ink"),1.4,[5,5])}
  $("ApartSizeKey").innerHTML='<span>radius of the electron, pm, with the same colours</span><span>dotted: it has burst</span><span>dashed: without a second charge</span>'
 }
 const reach=r=>r*pm(holds.find(q=>q.reach===r&&q.strong===1000));
 /** How many times harder than the electric charges the second ones push at a distance of d pm */
 const harder=(q,d)=>{const x=d/pm(q)/q.reach;return q.strong*(q.felt/2/D.set.spin)**2*(1+x)*Math.exp(-x)},some=v=>num(v<30?round(v):v<300?10*round(v/10):50*round(v/50),0),nearest=k=>min(...D.films[k].rows.map(q=>gap(D.films[k],q)));
 function numbers(){
  const at=(r,s)=>holds.find(q=>q.reach===r&&q.strong===s),usual=at(D.set.reach,400),strongest=at(D.set.reach,1400),best=bore.reduce((a,b)=>b.bears>a.bears?b:a),burst=holds.find(q=>q.reach===D.set.reach&&q.bears===null),last=holds[holds.indexOf(burst)-1],keep=(k,v)=>{$("Apart"+k).innerHTML=v};
  const lumps=bore.filter(q=>q.reach===D.set.reach&&holdsTogether(q)),enough=lumps.find(q=>q.melted.weighs>1),short=lumps[lumps.indexOf(enough)-1];
  keep("One",`<strong>So strong that two weigh more as one.</strong> Ours melt because one hole in the aether costs less than two. As one, two of them weigh ${num(100*(1-plain.melted.weighs),0)}% less than apart. A second charge makes it dearer to be in one hole. At ${short.strong} times the electric charge they still weigh a little less as one, and at ${enough.strong} times a little more. That is with a push that is felt out to about ${num(reach(D.set.reach),0)} pm. If it reaches further, less will do. But those that have melted don’t come apart again even so. They only get drawn out into a long tube. If the push is felt out to ${num(reach(20),0)} pm, some do come apart, and are two electrons again.`);
  keep("Needs",`<strong>The more energy they bring, the stronger it has to be.</strong> Each dot is the most that two can bring with them and still part. If the second charge is only as strong as the electric one, they melt even with ${num(plain.tried.find(q=>!q[1])[2],1)} keV. ${usual.strong} times as strong, it can turn back ${num(usual.bears,0)} keV, and ${strongest.strong} times as strong ${num(strongest.bears,0)} keV. The most that any of these turned back was ${num(best.bears,0)} keV. Two that bring more get through and melt.`);
  keep("Cost",`<strong>The push works inside each electron too.</strong> Each part of its wave pushes the rest away. So an electron with a second charge ${last.strong} times as strong is ${num(wide(last),1)} pm in radius, and not ${num(wide(plain),1)}. At ${burst.strong} times it bursts: the push draws it out into a tube with half of the wave at each end. A push that is felt further out breaks it into two or three lumps, and only one of them has the electric charge. So there is only a narrow range in between, where two weigh less apart than as one and each stays whole.`);
  keep("Real",`<strong>And real electrons don’t show such a push.</strong> Let two real electrons set off like ours, ${D.set.begin} pm apart and with ${num(fast(.2),0)} keV each, and they come within ${num(1.44/2/fast(.2),2)} pm before their electric charges turn them round. With a second charge ${strongest.strong} times as strong, ours turn round at ${num(nearest("electron/1400/0.2"),0)} pm. At ${D.set.begin} pm it already pushes ${some(harder(strongest,D.set.begin))} times as hard as their electric charges do. Fleming says that we don’t notice his second charge, as it is already counted in with the electric one. But one like this couldn’t hide there. In 1954 Arthur Ashkin and two others shot electrons at electrons, and positrons at electrons, with about a million electronvolts. Both bounced off as quantum theory says for their electric charges and nothing else, to within 10%.`);
  keep("Learned",`<strong>What we learned.</strong> A push like Fleming’s could do the job in ours, but only one that is hundreds of times stronger than he says in his book, or a thousand times if it must also cost energy to melt. Real electrons must have another reason to stay two. In quantum mechanics it is a rule and not a push: no two of them can be in the same state. Our sums are smooth waves, and have no rule like that.`);
  $("ApartFine").textContent=`The films are from a grid with ${num(D.set.m*pm(D.films["electron/1/0.1"]),2)} pm between places, and the charts from a coarser one with ${num(D.set.rough*pm(plain),2)} pm. We let each electron settle by itself first, with its second charge switched on. Then we put two of them on the grid and pushed them. The one on the right in “An electron and a positron” has the opposite electric charge and turns the other way.`;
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
