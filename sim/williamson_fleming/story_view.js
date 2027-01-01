 // --- What we've found: one small drawing for each question, and a way into the lab that answers it ---------------
 const story=(()=>{
  const TAU=2*Math.PI;
  function needle(g,x,y,a,len,alpha=1){
   const c=Math.cos(a)*len/2,s=Math.sin(a)*len/2;g.globalAlpha=alpha;g.lineWidth=2.4;
   for(const [k,color] of [[1,"#ff8f7d"],[-1,"#7fc4ff"]]){g.strokeStyle=color;g.beginPath();g.moveTo(x,y);g.lineTo(x+k*c,y+k*s);g.stroke()}g.globalAlpha=1
  }
  function minus(g,x,y,r,alpha=1){
   g.globalAlpha=alpha;g.fillStyle="#3d7dd8";g.beginPath();g.arc(x,y,r,0,7);g.fill();g.strokeStyle="#fff";g.lineWidth=Math.max(1,r*.22);g.beginPath();g.moveTo(x-r*.45,y);g.lineTo(x+r*.45,y);g.stroke();g.globalAlpha=1
  }
  function plus(g,x,y,r){
   g.fillStyle="#d4543f";g.beginPath();g.arc(x,y,r,0,7);g.fill();g.strokeStyle="#fff";g.lineWidth=Math.max(1,r*.22);g.beginPath();g.moveTo(x-r*.45,y);g.lineTo(x+r*.45,y);g.moveTo(x,y-r*.45);g.lineTo(x,y+r*.45);g.stroke()
  }
  // Light tips the pairs up on one side and down on the other, and the pattern goes round.
  function light(g,x,y,R,turn,alpha){
   if(alpha<.01)return;g.globalCompositeOperation="lighter";
   for(const [k,rgb] of [[1,"255,205,95"],[-1,"150,118,255"]]){
    const X=x+k*Math.cos(turn)*R*.45,Y=y+k*Math.sin(turn)*R*.45,G=g.createRadialGradient(X,Y,0,X,Y,R);
    G.addColorStop(0,`rgba(${rgb},${.8*alpha})`);G.addColorStop(1,`rgba(${rgb},0)`);g.fillStyle=G;g.beginPath();g.arc(X,Y,R,0,7);g.fill()}
   g.globalCompositeOperation="source-over"
  }
  function held(g,x,y,R,turn,alpha=1,lit=1){
   light(g,x,y,R*.8,turn,alpha*lit);
   for(const [r,n] of [[.62,9],[1.05,15]])for(let i=0;i<n;i++){const a=TAU*(i+r)/n;needle(g,x+R*r*Math.cos(a),y+R*r*Math.sin(a),a+Math.PI,R*.3,alpha*(1.3-r*.5))}
   minus(g,x,y,R*.2,alpha)
  }
  const label=(g,text,x,y,align="center")=>{g.fillStyle="#cfe0ea";g.font="12px system-ui,sans-serif";g.textAlign=align;g.fillText(text,x,y)};
  const ease=u=>u<=0?0:u>=1?1:u*u*(3-2*u);

  const CARDS=[
   {q:"Can the aether ring?",chip:"Yes, but too high",tone:"part",to:"chime/aether",
    text:()=>`If pairs that hold each other tipped give things their weight, they can also ring. Such a ring holds on to each thing as hard as the thing is heavy, just as the particle of 125 GeV does. In the simplest sum it lies at ${num(chimes.data.real[0][0],0)} GeV; adding running electricity lowers it only to ${num(reachData.electric.scalar.at(-1),0)} GeV, and even the critical edge stops at ${num(reachData.fixed.at(-1).scalar.at(-1),0)} GeV.`,
    draw(g,W,H,s){chimes.card(g,W,H,s);label(g,"all the pairs, ringing in step",W/2,H*.95)}},
   {q:"Why do two electrons keep apart?",chip:"Perhaps without any force",tone:"part",to:"swap/places",
    text:()=>`Williamson’s electron fits together after two rounds, so after one its wave is upside down. And if pairs hold on to each other, to change places is the same as to turn once. So two that are alike can’t share a place. With that, helium comes out at ${num(swaps.data.levels["2"][0],2)} eV, just where it was found. One step we take on trust: that the wave follows the pairs.`,
    draw(g,W,H,s){swaps.card(g,W,H,s);label(g,"after they changed places",W/2,H*.95)}},
   {q:"Can the pairs turn right round in full space?",chip:"One on each line",tone:"part",to:"wall/magnet",
    text:()=>`They can, as a wall in which their dials go round once. Light that passes it comes out with its swing twisted by 1/137 of a radian, and in crystals that has been read off. In a magnet the wall holds exactly one electron for each line of the field. But one flash of light can’t make such a turn. And if an electron were one, closed to a ring as large as Williamson’s loop, the magnet in it would weigh at least ${num(WallWorld.price(.5,1e-6),0)} times as much as the electron. So its charge must sit in the wave.`,
    draw(g,W,H,s){walls.card(g,W,H,s);label(g,"one electron on each line of a magnet",W/2,H*.95)}},
   {q:"What is inside a flash of light?",chip:"Pairs that go round",tone:"part",to:"flash/right",
    text:()=>`In real light, pairs of an electron and a positron open, go round each other and close again. Which way they go round is which way the light turns. Nothing has to hold them, because they never have the energy to leave. At CERN they were hit, and how they share the light’s energy comes out right with nothing adjusted. But they weigh in light what they weigh outside: ${num(1000*flashData.fit[0],0)} MeV for a muon, and free ones have 106. Fleming says that they have no weight. And all pairs that were counted make up at most half of a flash.`,
    draw(g,W,H,s){glints.card(g,W,H,s);label(g,"right round, as the light turns",W/2,H*.95)}},
   {q:"Are light and an electron the same stuff?",chip:"On a row of pairs, yes",tone:"part",to:"same/pair",
    text:()=>`Fleming says that light is made of pairs of an electron and a positron, and Williamson says that an electron is made of light. On a row of pairs both are right. In a flash the pairs swing out and come back, and in an electron they go right round, once. An electron next to a positron, pushed together, is a flash. A soft whole turn gives exactly one electron, and that has been done in a cold chip: ${num(sameData.set.read.turns[0].electrons[0][0]+sameData.set.read.turns[0].electrons[1][0],2)} electrons for each turn, and hardly any hole. In full space we can’t do it yet.`,
    draw(g,W,H,s){sames.card(g,W,H*.93,s);label(g,"a flash comes back",W*.03,H*.09,"left");label(g,"an electron goes right round",W*.03,H*.5,"left")}},
   {q:"Why does an electron have weight?",chip:"The pairs can do it, but what pulls so hard?",tone:"part",to:"weight/tip",
    text:()=>`Fleming says that weight is energy of the aether that a thing pushes out of its place. If the pairs pull on each other hard enough, they hold each other tipped, and every wave among them keeps turning over between right and left. That is what weight does. An electron then takes the place of one pair, and it weighs just what that pair can no longer give. In cold tin and indium, electrons hold each other this way, and readings fit the sum. But for the aether, the pull between charges is ${num(heavies.data.need.electron*heavies.data.set.edge/heavies.data.set.alpha,0)} times too weak, and we don’t know yet what else pulls.`,
    draw(g,W,H,s){heavies.card(g,W,H,s);label(g,"all pairs hold each other tipped",W/2,H*.95)}},
   {q:"Do 82 charges do 82 times as much?",chip:"Nearly, and a bit more close in",tone:"part",to:"lean/lead",
    text:()=>`Fleming says that each charge lines up the same amount of the aether. Far from the 82 protons in lead that is so. Close to them the pull is strong, and there the pairs lean a bit more than their share. Detectors have read the X-rays that muons let go of when they fall among those pairs. Round mercury, thallium and lead the pairs did ${num(100*leans.data.heavy[0],1)} ± ${num(100*leans.data.heavy[1],1)}% of what the plain rule gives, and our sum says ${num(100*leans.data.heavy[2],1)}%. If the pull is far stronger still, it tears pairs right out of the aether. Round a nucleus that would begin at about ${num(leans.data.meets,0)} protons.`,
    draw(g,W,H,s){leans.card(g,W,H,s);label(g,"close to 82 protons, the pairs lean more than their share",W/2,H*.95)}},
   {q:"How strong is a charge?",chip:"As strong as the pairs let it be",tone:"part",to:"strength/all",
    text:()=>`Fleming calls a charge a “unit polariser”: it always lines up the same amount of the aether. So how strong it is depends only on how easily the pairs line up. Instruments bear that out. Five readings show a charge getting stronger from close by, where fewer pairs are in between, and by just as much as the pairs should make it. If all of the springiness of space comes from them, the pairs that have been counted give ${num(strengths.data.ends.all,0)} of the 137 that a real charge needs. With the heavy family that Fleming expects, it would be ${num(strengths.data.ends.both,0)}. Nobody has seen that one yet.`,
    draw(g,W,H,s){strengths.card(g,W,H,s);label(g,"the more pairs, the less each has to lean",W/2,H*.95)}},
   {q:"Where is Williamson’s loop in a real electron?",chip:"In the beat of its wave",tone:"part",to:"beat/both",
    text:()=>`Nothing that we tried holds a small loop for sure. But perhaps nothing has to. Take a wide cloud of Dirac’s wave, half of it above zero and half below, with all of Fleming’s pairs in step. The pairs keep turning it back, and so its middle goes round a circle at light speed and fits after two rounds. The wider the cloud, the closer the circle comes to ${num(beats.data.set.pm/2,3)} pm in radius, as Williamson and van der Mark drew it. In a full aether an electron can’t tremble like that. There its charge is a cloud round any spot where you find some of it. It has an electron’s spin and charge, and in a hard collision it looks like a point. But its weight is put in, and it isn’t light.`,
    draw(g,W,H,s){beats.card(g,W,H,s);label(g,"its middle goes round, and nothing holds it",W/2,H*.95)}},
   {q:"What could hold Williamson’s loop?",chip:"A line in the pairs, but what holds that?",tone:"part",to:"loop/ring",
    text:()=>`Williamson and van der Mark took it as given that light stays on their loop. Among Fleming’s pairs it leaks away. But if the pairs go once from early to late all round a line, a wave stays on that line. It runs along it at light speed, and only one way. On a ring it fits after two rounds and not after one, and its spin is ½. After four rounds ${pct(rails.data.films.along.rows.at(-1)[2],0)} of it is still there. A thin loop as heavy as an electron would even be the right magnet. So far we held the pairs still. What would hold the loop itself, we don’t know yet.`,
    draw(g,W,H,s){rails.card(g,W,H,s);label(g,"a wave runs round and stays",W/2,H*.95)}},
   {q:"What polarises the aether?",chip:"A wave that turns can",tone:"part",to:"polarise/minus",
    text:()=>`Fleming says that charge is the ability to polarise the aether, but not what does it. Here a wave does it that turns the same way everywhere. It winds the wheels between the pairs, and the pairs line up. So the charge is the wave itself, and it sits in the middle. The whole thing is ${num(polar.data.still.pm,1)} pm in radius, as Fleming expects, has a spin of ½, and is ${pct(polar.data.still.g/2.00232-1,0)} too strong as a magnet. A looser hold can match the magnet, but only by swelling to ${num(looseData.fits[1].radius,0)} pm. An uneven push tears some of it off, and we still choose how much charge there is.`,
    draw(g,W,H,s){polar.card(g,W,H,s);label(g,"a wave that turns lines up the pairs",W/2,H*.95)}},
   {q:"Why is every charge the same?",chip:"A whole turn holds just one",tone:"part",to:"whole/one",
    text:()=>`Paul Dirac said that empty space is full: all places with an energy below zero are taken, everywhere. Fleming points to that sea too. With it, exactly one charge gathers where the pairs turn right round once, or none if they turn too sharply, but never a part of one. Pushes that took a fifth of our last kind of electron tore nothing off this one, and two of them push each other away. That is on a row of pairs. In full space it is one charge as well, but there it looks more like a proton than an electron.`,
    draw(g,W,H,s){wholes.card(g,W,H,s);label(g,"where the pairs turn right round, one charge gathers",W/2,H*.95)}},
   {q:"Can one thing have a charge and an electron’s spin?",chip:"Yes, but we choose its magnet",tone:"part",to:"both/turn",
    text:()=>`Hide a wave in the middle of a charge, one that counts how far the pairs have turned. It stays there and turns on and on. If you walk round the charge, it takes two rounds to fit, and so it has a spin of ½. With an electron’s charge and weight it is about ${num(bothData.spins.at(-1).wide*bothData.set.compton,1)} pm in radius, near to what Fleming expects. It is a magnet too, about ${num(bothData.spins.at(-1).g/2,0)} times too strong with our usual rules, and about right if we hold the wave harder.`,
    draw(g,W,H,s){
     // Field lines of the charge, the ribbon round it with its one edge, and pairs that turn in step
     const S=Math.min(W*.2,H*.36),yaw=.3*Math.sin(s*.13),tip=.55,c=Math.cos(yaw),q=Math.sin(yaw),C=Math.cos(tip),Q=Math.sin(tip),at=([x,y,z])=>{const u=c*x-q*y,v=q*x+c*y;return [W/2+S*u,H*.47-S*(z*C+v*Q),v*C-z*Q]},items=[];
     for(let i=0;i<16;i++){const z=1-(2*i+1)/16,r=Math.sqrt(1-z*z),a=i*Math.PI*(3-Math.sqrt(5)),d=[r*Math.cos(a),r*Math.sin(a),z],p=at(d.map(v=>v*.2)),e=at(d.map(v=>v*2.6));g.strokeStyle="rgba(255,176,116,.3)";g.lineWidth=1.2;g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(e[0],e[1]);g.stroke()}
     const edge=(a,m=1)=>{const t=s*.9-a/2,r=1.35+m*.34*Math.sin(t);return [r*Math.cos(a),r*Math.sin(a),m*.34*Math.cos(t)]},n=80;
     for(let i=0;i<n;i++){const a=TAU*i/n,b=TAU*(i+1)/n,k=[edge(a),edge(b),edge(b,-1),edge(a,-1)].map(at),z=at([1.35*Math.cos(a),1.35*Math.sin(a),0])[2];items.push([z,()=>{g.fillStyle="rgba(150,165,230,.55)";g.beginPath();k.forEach((p,j)=>j?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));g.closePath();g.fill()}])}
     for(let i=0;i<2*n;i++){const p=at(edge(TAU*i/n)),e=at(edge(TAU*(i+1)/n));items.push([p[2]-.03,()=>{g.strokeStyle="#ffd76a";g.lineWidth=S*.045;g.lineCap="round";g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(e[0],e[1]);g.stroke()}])}
     const t=1.8*s,o=[Math.cos(t)*.13,Math.sin(t)*.13];for(const [R,z,m] of [[.68,0,7],[.45,.42,5],[.45,-.42,5]])for(let i=0;i<m;i++){const a=TAU*(i+(z?.5:0))/m,x=[R*Math.cos(a),R*Math.sin(a),z],P=at([x[0]+o[0],x[1]+o[1],z]),N=at([x[0]-o[0],x[1]-o[1],z]),M=at(x);items.push([M[2],()=>{for(const [E,k] of [[P,"#ff9e5c"],[N,"#5cb0ff"]]){g.strokeStyle=g.fillStyle=k;g.lineWidth=S*.045;g.beginPath();g.moveTo(M[0],M[1]);g.lineTo(E[0],E[1]);g.stroke();g.beginPath();g.arc(E[0],E[1],S*.05,0,TAU);g.fill()}}])}
     items.push([0,()=>{const p=at([0,0,0]),r=S*.13;g.fillStyle="#d9482f";g.beginPath();g.arc(p[0],p[1],r,0,TAU);g.fill();g.fillStyle="#fff";g.fillRect(p[0]-r*.55,p[1]-r*.13,r*1.1,r*.26);g.fillRect(p[0]-r*.13,p[1]-r*.55,r*.26,r*1.1)}]);
     const b=at(edge(1.8*s));items.push([b[2]-.05,()=>{const G=g.createRadialGradient(b[0],b[1],0,b[0],b[1],S*.2);G.addColorStop(0,"#fff6cf");G.addColorStop(.35,"rgba(255,215,106,.8)");G.addColorStop(1,"rgba(255,215,106,0)");g.fillStyle=G;g.beginPath();g.arc(b[0],b[1],S*.2,0,TAU);g.fill()}]);
     items.sort((a,b)=>b[0]-a[0]).forEach(i=>i[1]());label(g,"two rounds, one charge",W/2,H*.95)}},
   {q:"Does our electron do what a real one does when you push it?",chip:"Nearly all of it",tone:"part",to:"along/push",
    text:()=>`Push a charge that holds a wave, and let go. It goes on by itself, although no pair goes along with it. The faster it goes, the more energy it has, the slower its clock runs and the shorter it gets, just as Einstein says. And then its wave has stripes, as Louis de Broglie said in 1924 that an electron’s must. But they are about ${pct(sledge.more,0)} too wide.`,
    draw(g,W,H,s){const q=sledge.saved(2),t=(s*5)%400;sledge.scene(g,W,H,{x:q.v*t,v:q.v,own:0,rest:0,q,more:q.pace*t},{dials:false,kept:true,bars:false,ring:false,reach:Math.max(9,11*W/H/1.6)});label(g,"it goes on to the right, the pairs stay",W/2,H*.95)}},
   {q:"Can our electron lose its spin?",chip:"Yes, and a real one can’t",tone:"no",to:"topple/hard",
    text:()=>`After a light knock it wobbles, but it stays upright and keeps nearly all of its spin. A hard one topples it, and then it tumbles end over end, as the first American satellite did. The knock has taken a quarter of its spin or more, for good. If something rubs, it gives up nearly all of it, and is only ${pct(topples.lighter,1)} lighter then. A real electron can’t do that, because its spin comes in steps. Nothing in our rules makes such steps.`,
    draw(g,W,H,s){topples.scene(g,W,H,"hard",topples.from+(s*24)%900,{plain:true,turn:.6+.1*s});label(g,"it tumbles end over end",W/2,H*.95)}},
   {q:"Why are all electrons alike?",chip:"At rest, the aether can see to it",tone:"part",to:"alike/both",
    text:()=>`We simply gave our electron as much of its wave as a real one has. But if the aether gives to a wave that is neither too thin nor too thick, and takes from all others, it no longer matters how much there is at first. A fifth or twice as much, they all end with the same. How much that is, we set with our rule: here it is ${pct(likes.where,0)} of an electron’s wave. If there is far too little, it all goes. Fleming says that the reason must lie in the aether, but not how it does it. Our rule can’t be quite right, because it also slows down whatever moves.`,
    draw(g,W,H,s){likes.pair(g,W,H,["0.2","2"],Math.min(likes.last,(s*700)%(likes.last*1.25)),{plain:true,turn:.6+.1*s});label(g,"a little and a lot become the same",W/2,H*.95)}},
   {q:"What happens when two of our electrons meet?",chip:"Some of it right",tone:"part",to:"meet/wiped",
    text:()=>"A plus and a minus pull each other, meet and vanish, and nearly all of their energy goes off as light and other waves. An electron and its opposite, a positron, do that too. Two strong charges that are alike push each other away. But two with a charge as weak as an electron’s melt into one if they come near, and real electrons never do that.",
    draw(g,W,H,s){const {film}=couple;film.when(()=>{if(mode===10&&!playing)story.draw()});film.scene(g,W,H,"vanish",(s*9)%150,true);label(g,"a plus and a minus wipe each other out",W/2,H*.95)}},
   {q:"What could keep two electrons apart?",chip:"Not a push alone",tone:"no",to:"apart/part",
    text:()=>`Fleming says that there is a second charge: matter pushes matter away. We gave ours one. As strong as the electric charge, it changes nothing, and they still melt into one. If it is hundreds of times stronger, slow ones turn each other back. But only from about a thousand times on do two weigh less apart than as one. At two to three times that, it tears each electron apart from inside. And real electrons don’t show such a push.`,
    draw(g,W,H,s){rivals.scene(g,W,H,"electron/1400/0.2",(s*14)%190,true);label(g,"a second charge pushes them back",W/2,H*.95)}},
   {q:"Can a charge hold light?",chip:"Yes, if it is weak",tone:"yes",to:"pairs",
    text:()=>`Pairs near a charge are lined up, so they are stiffer and swing faster. Light at their rate can’t travel in the open space beyond. Pushed at random, ${pct(pairs.runs["push/96"].rows.at(-1)[PC.wave]/pairs.runs["push/96"].rows[0][PC.wave],0)} of the trapped wave was left after 400 T₀.`,
    draw(g,W,H,s){held(g,W/2,H/2,H*.4,s*2)}},
   {q:"Does the light go with its charge?",chip:"Only if it goes slowly",tone:"part",to:"move",
    text:()=>`Take tiny steps at 2% of light speed, and ${pct(films["tiny/2"].light.at(-1)[1],0)} is still there after 100 T₀. Near ${pct(handover.trade.find(q=>q[0]==="share"&&q[1]===.9)[2],1)}, waves in open space start to keep pace with the light and carry it off.`,
    draw(g,W,H,s){const u=s/7%1,x=v=>W*.12+W*.76*v;
     held(g,x(u*.35),H*.27,H*.17,s*2);label(g,"slow",W-12,H*.3,"right");
     const lost=ease(u*2.2);for(let k=0;k<4;k++)light(g,x(u)-W*(.05+.09*k)*lost,H*.73,H*(.1+.03*k),s*2+k*1.6,.5*lost*(1-u)*(1-k*.2));held(g,x(u),H*.73,H*.17,s*2,1,1-.92*lost);label(g,"fast",W-12,H*.95,"right")}},
   {q:"Can an electron jump a whole wavelength with its light?",chip:"If the new light is in step",tone:"part",to:"move/jump",
    text:()=>"The old light can’t cross in time. But Fleming’s new electron is a different one. If it brings light of its own, in step with the old, everything simply appears further on. If not, the old light is left behind.",
    draw(g,W,H,s){const t=s%5,u=ease((t-1.6)/.7),old=Math.max(0,(t-2)/3);
     for(const [y,out,name] of [[.27,0,"in step"],[.73,1,"out of step"]]){
      if(out&&t>1.6)light(g,W*.24,H*y,H*.17*(.8+2.2*old),s*2,(1-old)*.9*u);
      if(u<1)held(g,W*.24,H*y,H*.17,s*2,1-u);if(u>0)held(g,W*.62,H*y,H*.17,s*2+out*2.5,u);label(g,name,W-10,H*(y+.21),"right")}}},
   {q:"Can light cross to another charge by itself?",chip:"Yes, slowly",tone:"yes",to:"live/alike",
    text:()=>{const r=flatWorld.pairs.alike.rows;return `Put two charges ${num(flatWorld.pairs.alike.gap,1)} λ₀ apart, with light round one. It leaks across, because it fits the other just as well. After ${num(r.at(-1)[0],0)} T₀, ${pct(r.at(-1)[3]/r[0][4],0)} is round the second. We have tried this only in a flat world, live in your browser.`},
    draw(g,W,H,s){const u=.5-.5*Math.cos(s*.6);held(g,W*.3,H*.48,H*.27,s*2,1,1-u);held(g,W*.7,H*.48,H*.27,s*2+1.6,1,u)}},
   {q:"What if opposite charges meet?",chip:"The light is let go",tone:"part",to:"live/unlike",
    text:()=>"Bring a negative and a positive charge together and they cancel. The pairs are no longer lined up, so nothing holds the light and it spreads out. This one is live in the flat world too.",
    draw(g,W,H,s){const t=s%6,u=ease(t/2.6),gone=Math.max(0,(t-2.7)/3.3),x=H*.75*(1-u);
     light(g,W/2-x*(1-gone),H*.5,H*(.22+.9*gone),s*2,(1-gone)**1.5);if(!gone){minus(g,W/2-x,H*.5,H*.075);
      g.fillStyle="#d8553d";g.beginPath();g.arc(W/2+x,H*.5,H*.075,0,7);g.fill();g.strokeStyle="#fff";g.lineWidth=2;const r=H*.034;g.beginPath();g.moveTo(W/2+x-r,H*.5);g.lineTo(W/2+x+r,H*.5);g.moveTo(W/2+x,H*.5-r);g.lineTo(W/2+x,H*.5+r);g.stroke()}}},
   {q:"Can light hold itself, with no charge?",chip:"Not securely",tone:"part",to:"free",
    text:()=>"Weak light spreads out. Strong light stiffens the pairs it passes through, which can shut it in: it lasted all 400 T₀ we ran. But if lined-up pairs also get harder to turn, our main case, it swells or breaks.",
    draw(g,W,H,s){const u=s/6%1;light(g,W*.27,H*.46,H*.3*(1+.08*Math.sin(s*3)),s*2,1);label(g,"strong",W*.27,H-9);light(g,W*.73,H*.46,H*(.24+.75*u),s*2,.75*(1-u)**1.5);label(g,"weak",W*.73,H-9)}},
   {q:"Does Williamson’s loop keep its light in?",chip:"No",tone:"no",to:"williamson",
    text:()=>{const r=loops["free/3"],z=r.rows.at(-1);return `He and van der Mark pictured an electron as light going twice round a loop, and took it as given that it stays there. Launched among the pairs, ${pct(1-z[2]/r.rows[0][1],0)} of it has gone by the time it should have been round ${num(2*z[0]/r.config.wavelength,0)} times.`},
    draw(g,W,H,s){const t=s%6,u=Math.min(1,t/5),R=H*.24,at=a=>{const q=R*(1+.45*Math.cos(a/2));return [W/2+1.5*q*Math.cos(a),H*.5+q*Math.sin(a)]};
     g.globalCompositeOperation="lighter";for(let k=0;k<14;k++){const a=t*2.6-k*.45,[x,y]=at(a),far=1+2.6*u*(k%3+1)/3,X=W/2+(x-W/2)*far,Y=H/2+(y-H/2)*far,r=H*(.1+.22*u),G=g.createRadialGradient(X,Y,0,X,Y,r);G.addColorStop(0,`rgba(255,205,95,${.5*(1-u)**1.2})`);G.addColorStop(1,"rgba(255,205,95,0)");g.fillStyle=G;g.beginPath();g.arc(X,Y,r,0,7);g.fill()}
     g.globalCompositeOperation="source-over";line(g,Array.from({length:121},(_,i)=>at(TAU*i/60)),"#ffffffa0",1.5);const [x,y]=at(t*2.6);g.fillStyle="#fff";g.beginPath();g.arc(x,y,4,0,7);g.fill()}},
   {q:"Could a knot of pairs hold itself together?",chip:"A ring can, the double loop can’t",tone:"part",to:"knots/double",
    text:()=>"Williamson’s light leaks off its loop. But pairs can make a loop too. Those that point one way lie on it, and the loops of any two ways are linked like a chain. If it costs energy to make a field, such a ring keeps its size, and so does a trefoil. The double loop only stands like a pencil on its tip: slide its halves a little sideways, and it falls over into a single ring. And none of them has a charge, so none is an electron.",
    draw(g,W,H,s){if(!this.w){this.w=new KnotsWorld.Pairs({kind:"double",h:.4});this.n=0}
     // It settles while you look, and then only the picture turns. When the overview is paused, scrolling still paints it, so go on only if time has.
     const on=this.s!==s;this.s=s;if(on&&this.n<100){this.w.step();if(this.n++%12===0||this.n===100)this.loops=[.7,3.84].map(t=>this.w.loops(KnotsWorld.toward(1.66,t)))}
     knotted.scene(g,W,H*.94,this.w,{turn:.5+.2*s,tip:.9,loops:this.loops,ways:[.7,3.84].map(t=>KnotsWorld.toward(1.66,t)),size:3.6});g.fillStyle="rgba(5,15,26,.75)";g.fillRect(0,H*.875,W,H*.125);label(g,"each loop goes round twice, and the two are linked",W/2,H*.95)}},
   {q:"Can such a ring go on turning?",chip:"Yes, if it turns slowly enough",tone:"part",to:"keep/held",
    text:()=>"An electron spins for ever. A ring of pairs that turns gives off waves, and they carry its spin away. But if all pairs would rather point up, each has a swing of its own, and waves slower than that can’t get away. Then a ring that turns more slowly keeps its spin, for the same reason that light stays trapped. It is only a small part of an electron’s spin, though.",
    draw(g,W,H,s){if(!this.w){this.w=new KeepWorld.Ring({hold:0,h:.4,wide:17});this.n=0}const w=this.w,on=this.s!==s,was=w.shifts;this.s=s;
     // First it comes to rest. Then it turns, and when most of its spin is gone it starts again. While time stands still, so does the ring.
     if(on){++this.n;if(this.n<60)w.rest(2);else if(this.n===60)this.still=w.p.slice();if(this.n===60||w.time>30){w.p.set(this.still);w.turned(.7)}else if(this.n>60&&this.n%3===0)w.swing();if(this.n===1||this.n%6===0||w.shifts!==was)this.loops=[.7,3.84].map(t=>w.loops(KnotsWorld.toward(1.65,t),{within:3.6}))}
     carousel.scene(g,W,H*.96,w,{turn:.5,tip:.95,size:6.6,loops:this.loops});g.fillStyle="rgba(5,15,26,.75)";g.fillRect(0,H*.875,W,H*.125);label(g,"waves carry its spin away",W/2,H*.95)}},
   {q:"Can a charge slow light and still hold it?",chip:"Yes, but other light",tone:"part",to:"slow/through2",
    text:()=>`Fleming says light goes slower near matter. Under our rule long waves speed up near a charge. Raise the magnetic constant there until none beats light speed, and the light we had been holding gets away. Light that swings in and out from the charge, with two to five crests, still stays.`,
    draw(g,W,H,s){const p=s*1.6,R=H*.42;g.globalCompositeOperation="lighter";for(let i=0;i<2;i++){const a=p/2+Math.PI*i,X=W/2+R*.42*Math.cos(a),Y=H*.5+R*.42*Math.sin(a),G=g.createRadialGradient(X,Y,0,X,Y,R*.5);G.addColorStop(0,"rgba(255,205,95,.75)");G.addColorStop(1,"rgba(255,205,95,0)");g.fillStyle=G;g.beginPath();g.arc(X,Y,R*.5,0,7);g.fill()}
     g.globalCompositeOperation="source-over";for(let k=1;k<=4;k++)for(let i=0;i<6+4*k;i++){const a=TAU*(i+k/2)/(6+4*k),r=R*(.12+.21*k),b=a+.7*Math.sin(2*a-p)*(1.1-.22*k),q=R*.085*(1.35-.17*k),x=W/2+r*Math.cos(a),y=H*.5+r*Math.sin(a);line(g,[[x,y],[x-q*Math.cos(b),y-q*Math.sin(b)]],"#ff8f7d",2);line(g,[[x,y],[x+q*Math.cos(b),y+q*Math.sin(b)]],"#7fc4ff",2)}
     g.fillStyle="#3d7dd8";g.beginPath();g.arc(W/2,H*.5,8,0,7);g.fill()}},
   {q:"Does slowed light last?",chip:"Yes, while it’s weak",tone:"part",to:"slow/lasts",
    text:()=>{const D=slowRuns.runs,r=D["last/1/0.02/128"],z=r.rows.at(-1),near=k=>pct(D[k].rows.at(-1)[3],0);return `Run in full in 3D, weak light with four crests was still there after ${num(z[0],0)} T₀, about ${Math.round(z[0]*r.turns)} turns, with ${pct(z[2],0)} of its shape. When the charge moved at ${pct(D["gentle/1/0.002"].speed,0)} of light speed, ${near("gentle/1/0.002")} of the light went along. Stronger light broke up.`},
    draw(g,W,H,s){for(const [x,strong,name] of [[.27,0,"weak"],[.73,1,"strong"]]){const t=s%8,u=strong?ease((t-2)/3.5):0,X=W*x,Y=H*.45,p=s*1.5;g.globalCompositeOperation="lighter";
      for(let i=0;i<8;i++){const a=(p+Math.PI*i)/4*1.0+u*1.7*Math.sin(i*2.4),R=H*(.2+u*(.16+.5*((i*.618)%1))),q=[X+R*Math.cos(a),Y+R*.8*Math.sin(a)],w=H*(.13+.05*strong)*(1+.6*u),G=g.createRadialGradient(...q,0,...q,w);G.addColorStop(0,`rgba(${i%2?"255,205,95":"150,118,255"},${.85*(1-.9*u)})`);G.addColorStop(1,`rgba(${i%2?"255,205,95":"150,118,255"},0)`);g.fillStyle=G;g.beginPath();g.arc(...q,w,0,7);g.fill()}
      g.globalCompositeOperation="source-over";minus(g,X,Y,H*.06);label(g,name,X,H-9)}}},
   {q:"Can light make its own charge?",chip:"Only as equal plus and minus",tone:"part",to:"make",
    text:()=>`Not in our main equations, where charge can move but never appear. If a pair turned too far may come apart, a ring of light leaves charge behind where it closes in. Our strongest ring left ${pct(makeData.runs.base[0],0)} of a strong charge of each kind. Weaker rings can wipe it away again, and strong light breaks up a charge that was there before. We have tried this only in a flat world.`,
    draw(g,W,H,s){const t=s%6,x=W/2,y=H/2,R=H*(.08+.62*Math.abs(1-t/1.8)),on=ease((t-1.5)/.6)*(1-ease((t-5.4)/.6)),wave=t<5?Math.max(0,1-t/5):0;
     g.lineWidth=H*.075;for(const [k,rgb] of [[0,"255,205,95"],[1,"150,118,255"]]){g.strokeStyle=`rgba(${rgb},${.75*wave})`;for(const half of [0,1]){g.beginPath();g.arc(x,y,R+(k?H*.08:0),Math.PI*half-.95,Math.PI*half+.95);g.stroke()}}
     for(let i=-6;i<=6;i++)for(let j=-2;j<=2;j++){const X=x+i*W/14,Y=y+j*H/5.4;if(Math.hypot(X-x,(Y-y))<H*.11)continue;const near=Math.exp(-(((X-x)/(H*.4))**2+((Y-y)/(H*.4))**2)),a=i*2.3+j*4.1;needle(g,X,Y,a+(Math.PI/2-a)*on*near,14,.35+.65*near*on)}
     for(const [w,rgb] of [[-1,"232,96,74"],[1,"79,155,255"]]){const Y=y+w*H*.13,G=g.createRadialGradient(x,Y,0,x,Y,H*.16);G.addColorStop(0,`rgba(${rgb},${on})`);G.addColorStop(1,`rgba(${rgb},0)`);g.fillStyle=G;g.beginPath();g.arc(x,Y,H*.16,0,7);g.fill()}}},
   {q:"Can light draw a charge in?",chip:"Yes, if the charge stays whole",tone:"part",to:"make/whole",
    text:()=>`Suppose a charge can’t come apart, so pairs that let go beside it move all of it at once. Strong light whose field goes round in circles then draws it in. Our charge started 0.6 λ₀ away and was ${num(Math.hypot(...makeData.whole.after.base[9]),2)} λ₀ from the middle after ten rings. The rule is our own, and so far it is only tried in a flat world.`,
    draw(g,W,H,s){const t=s%9,path=makeData.whole.paths[1][1],x=W/2,y=H*.36,S=H*.85,at=([X,Y])=>[x+S*X,y-S*Y],k=(path.length-1)*ease(t/7.5),i=Math.min(path.length-2,Math.floor(k)),here=path[i].map((v,j)=>v+(path[i+1][j]-v)*(k-i)),[X,Y]=at(here);
     for(let j=0;j<3;j++){const u=(t*.8+j/3)%1,R=H*(.75*(1-u)+.06);g.lineWidth=H*.07;g.strokeStyle=`rgba(${j%2?"150,118,255":"255,205,95"},${.5*u*(1-u)*2.4})`;g.beginPath();g.arc(x,y,R,0,7);g.stroke()}
     for(let a=0;a<18;a++)for(const r of [.3,.62]){const q=TAU*(a+r)/18,p=[x+H*r*1.25*Math.cos(q),y+H*r*1.25*Math.sin(q)];if(Math.hypot(p[0]-X,p[1]-Y)>H*.13)needle(g,...p,q+Math.PI/2*(Math.sin(t*4-r*6)>0?1:-1),12,.55)}
     line(g,path.slice(0,i+1).map(at).concat([[X,Y]]),"#ffe9b0",2);line(g,[[x-6,y],[x+6,y]],"#fff",1.4);line(g,[[x,y-6],[x,y+6]],"#fff",1.4);minus(g,X,Y,H*.075)}},
   {q:"Can light free a whole pair of charges?",chip:"Yes, if it’s strong enough",tone:"part",to:"make/free",
    text:()=>{const D=freedData.runs,up=freedData.shares.find(s=>D["strength/"+s][0]>0);return `Suppose charge only comes in whole charges, all of one size. Ends left by pairs that let go then have to gather until there are enough. The weakest ring that did it here turned pairs ${pct(up,0)} of the way to their limit, and freed one charge of each kind. Rings any weaker freed none. Another ring, upside down, can push the two back together, and they cancel. We chose the size of a charge ourselves, and this is a flat world.`},
    draw(g,W,H,s){const t=(s%9)*8/7.5,x=W/2,y=H/2,S=H*1.05,tracks=freedData.tracks.meet,[born,met]=freedData.events.meet.map(e=>e[0]);
     for(const t0 of [0,4]){const u=t-t0;if(u<0||u>3.4)continue;const R=S*Math.abs(1.1-u*.85),flip=t0?1:0;g.lineWidth=H*.07;for(const k of [0,1]){g.strokeStyle=`rgba(${(k+flip)%2?"150,118,255":"255,205,95"},${(t0?.45:.6)*Math.max(0,1-u/3.4)})`;for(const half of [0,1]){g.beginPath();g.arc(x,y,Math.max(1,R+(k?H*.08:0)),Math.PI*half-.95,Math.PI*half+.95);g.stroke()}}}
     const at=(path)=>{let p=path[0];for(const q of path)if(q[0]<=t)p=q;return [x+S*p[1],y-S*p[2]]},spots=t>=born&&t<met?tracks.map(q=>[q[0],...at(q[2])]):[];
     for(let i=-6;i<=6;i++)for(let j=-2;j<=2;j++){const X=x+i*W/14,Y=y+j*H/5.4;if(spots.some(p=>Math.hypot(X-p[1],Y-p[2])<H*.13))continue;let ex=.0,ey=.0;for(const [q,a,b] of spots){const r2=(X-a)**2+(Y-b)**2+200;ex+=q*(X-a)/r2;ey+=q*(Y-b)/r2}const on=Math.min(1,Math.hypot(ex,ey)*60),a=i*2.3+j*4.1;needle(g,X,Y,on>.1?Math.atan2(-ey,-ex):a,13,.35+.6*on)}
     for(const [q,X,Y] of spots)(q>0?minus:plus)(g,X,Y,H*.08);
     for(const when of [born,met]){const u=(t-when)/.7;if(u>0&&u<1){g.strokeStyle=`rgba(255,255,255,${.8*(1-u)})`;g.lineWidth=2.5;g.beginPath();g.arc(x,y,H*(.1+.4*u),0,7);g.stroke()}}}},
   {q:"What keeps a charge going?",chip:"The pairs it sets turning",tone:"yes",to:"push/go",
    text:()=>`Give a charge no mass at all, and let the pairs round it decide where it goes next. Push it for a while, let go, and it carries on. Pairs that turned to let it by pull it along. How hard it is to get moving is just what its field at rest foretells, to within ${pct(Math.ceil(100*Math.max(...ballData.sizes.map(a=>ballData.runs[a===ballData.ours.align?"base":"size/"+a]).map(q=>Math.abs(q.took/q.foretold-1))))/100,0)}. It works if its jumps come evenly and each keeps the energy.`,
    draw(g,W,H,s){const t=s%6,v=Math.min(1,t/2),x=W*.12+W*.76*(t<2?t*t/4:t-1)/5,y=H/2;
     g.globalCompositeOperation="lighter";for(const [k,rgb] of [[-1,"255,205,95"],[1,"150,118,255"]]){const Y=y+k*H*.17,G=g.createRadialGradient(x,Y,0,x,Y,H*.27);G.addColorStop(0,`rgba(${rgb},${.8*v})`);G.addColorStop(1,`rgba(${rgb},0)`);g.fillStyle=G;g.beginPath();g.arc(x,Y,H*.27,0,7);g.fill()}g.globalCompositeOperation="source-over";
     for(let i=0;i<14;i++)for(let j=0;j<5;j++){const X=W*(i+.5)/14,Y=H*(j+.5)/5,far=Math.hypot(X-x,Y-y);if(far<H*.13)continue;needle(g,X,Y,Math.atan2(y-Y,x-X),14,.3+.7*Math.exp(-far/(H*.35)))}
     line(g,[[W*.12,y],[x,y]],"#ffe9b0",1.8);minus(g,x,y,H*.08);if(t<2){g.strokeStyle=g.fillStyle="#7dffb0";g.lineWidth=3.4;arrow(g,x+H*.12,y,x+H*.38,y,10);label(g,"pushed",x+H*.25,y-10)}else label(g,"nobody is pushing now",Math.min(x,W*.7),H*.93)}},
   {q:"Can it be pushed past light speed?",chip:"Hardly",tone:"no",to:"push/fast",
    text:()=>{const [most,top]=ballData.pushes.at(-1);return `Push harder and it gains less and less. A push that would take it to ${num(most,1)} times light speed gets it to ${num(ballData.runs[top].speed,2)} of light speed. It can go a little past, by ${pct(ballData.runs["long/harder"].top-1,0)} at most in our runs, but it falls back when the push stops. The runs lie close to the curve that relativity gives, and we never put that curve in. Fleming says the pairs are what limits a body’s speed.`},
    draw(g,W,H,s){const D=ballData,far=3.4,x=v=>W*.12+W*.8*v/far,y=v=>H*.84-H*.66*v,u=far*Math.min(1,(s%7)/5.5),f=q=>q/Math.sqrt(1+q*q);
     line(g,[[x(0),y(1)],[x(far),y(1)]],"#bcd1df",1.4,[6,5]);label(g,"light speed",x(far),y(1)-8,"right");line(g,[[x(0),y(0)],[x(1.2),y(1.2)]],"#ffffff50",1.4,[2,5]);
     line(g,Array.from({length:50},(_,i)=>u*i/49).map(q=>[x(q),y(f(q))]),"#ffd36b",3);for(const [q,k] of D.pushes){if(q>u)continue;g.fillStyle="#4ddac8";g.beginPath();g.arc(x(q),y(D.runs[k].speed),4.4,0,7);g.fill()}
     minus(g,x(u),y(f(u)),8);label(g,"push so far →",x(far),H*.96,"right")}},
   {q:"Do opposite charges pull together?",chip:"Yes, the pairs do it",tone:"yes",to:"push/pair",
    text:()=>`The rule that keeps one charge going does this too. Two opposite charges 0.8 λ₀ apart, let go from rest, fall towards each other. They meet after ${num(ballData.met,2)} T₀ and cancel. Two alike fly apart. We wrote no law of force between them, yet the pull falls with the square of the distance, as it should.`,
    draw(g,W,H,s){const D=ballData,end=D.met+.5,t=(s*.28)%(end+.5),rows=D.two.unlike,q=rows.findLast(p=>p[0]<=t)??rows[0],y=H/2,S=W*.8,there=q.length>2,at=there?[W/2+S*q[1],W/2+S*q[2]]:[];
     for(let i=0;i<14;i++)for(let j=0;j<5;j++){const X=W*(i+.5)/14,Y=H*(j+.5)/5;let ex=0,ey=0;at.forEach((a,k)=>{const r2=(X-a)**2+(Y-y)**2+60;ex+=(k?1:-1)*(X-a)/r2;ey+=(k?1:-1)*(Y-y)/r2});if(at.some(a=>Math.hypot(X-a,Y-y)<H*.13))continue;const on=Math.min(1,Math.hypot(ex,ey)*45),a=i*2.3+j*4.1;needle(g,X,Y,there?Math.atan2(ey,ex):a,14,.25+.75*on)}
     if(there){minus(g,at[0],y,H*.08);plus(g,at[1],y,H*.08)}const u=(t-D.met)/.35;if(u>0&&u<1){g.strokeStyle=`rgba(255,255,255,${.85*(1-u)})`;g.lineWidth=3;g.beginPath();g.arc(W/2,y,H*(.06+.5*u),0,7);g.stroke()}}},
   {q:"Why doesn’t an electron fall into its nucleus?",chip:"Random light keeps it up",tone:"part",to:"atom/cloud",
    text:()=>`Going round makes light, so with nothing else it falls in. Give every wave half a quantum of random light, and it is jolted about in a cloud instead. If that light is weak, the cloud comes out as big as quantum mechanics says, to within ${num(Math.ceil(100*Math.abs(atomData.runs["light/"+atomData.ours.quantum].mean/atomData.runs["light/"+atomData.ours.quantum].light-1)),0)}%. Strong light makes it too big, and then the electron gets away.`,
    draw(g,W,H,s){const x=W/2,y=H/2,R=H*.17,spot=k=>{const a=Math.sin(k*12.9898)*43758.5453,b=Math.sin(k*78.233)*12543.123,r=R*Math.sqrt(-1.6*Math.log(1-.985*(a-Math.floor(a))));return [x+r*Math.cos(TAU*b),y+r*Math.sin(TAU*b)]},n=Math.min(260,Math.floor((s%12)*30)),k=Math.floor(s*5),u=s*5-k;
     for(let i=0;i<14;i++)for(let j=0;j<5;j++){const X=W*(i+.5)/14,Y=H*(j+.5)/5,far=Math.hypot(X-x,Y-y);if(far>R*1.9)needle(g,X,Y,Math.atan2(Y-y,X-x),14,.16+.3*Math.exp(-far/(H*.5)))}
     g.globalCompositeOperation="lighter";for(let i=0;i<n;i++){const [X,Y]=spot(i+1),G=g.createRadialGradient(X,Y,0,X,Y,H*.075);G.addColorStop(0,"rgba(77,218,200,.13)");G.addColorStop(1,"rgba(77,218,200,0)");g.fillStyle=G;g.fillRect(X-H*.075,Y-H*.075,H*.15,H*.15)}g.globalCompositeOperation="source-over";
     plus(g,x,y,H*.06);const a=spot(k%997+1),b=spot((k+1)%997+1),q=ease(u);line(g,[a,[a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q]],"#ffe9b0",1.5);minus(g,a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q,H*.07)}},
   {q:"Do two atoms pull on each other?",chip:"In the same random light, yes",tone:"yes",to:"two/pull",
    text:()=>{const q=twoData.runs["gap/0.8"],o=twoData.runs["own/0.8"];return `An atom has as much plus as minus, so two of them should take no notice of each other. But random light that goes past both sets their electrons swaying partly in step, and they pull on each other. At 0.8 λ₀ apart, on our usual springs, the pull is as hard as quantum mechanics says to within ${num(Math.ceil(100*(Math.abs(q.pull/q.says-1)+q.error/q.says)),0)}%. If each has random light of its own, they push instead, ${num(-o.pull/q.pull,0)} times as hard. On looser springs this close, they pull even then.`},
    draw(g,W,H,s){const y=H*.54,X=[W*.32,W*.68],own=s%12>=6,sway=k=>[Math.sin(2.1*s+k)+.6*Math.sin(3.4*s+2*k),.7*Math.sin(2.6*s+1+3*k)],one=sway(0),two=sway(1.7),e=X.map((x,k)=>{const [a,b]=k?own?two:[.6*one[0]+.4*two[0],-.5*one[1]+.5*two[1]]:one;return [x+H*.085*a,y+H*.085*b]});
     for(let i=0;i<14;i++)for(let j=0;j<5;j++){const x=W*(i+.5)/14,Y=H*(j+.5)/5;let ex=0,ey=0;X.forEach((n,k)=>{for(const [c,d,q] of [[n,y,1],[...e[k],-1]]){const r=((x-c)**2+(Y-d)**2+200)**1.5;ex+=q*(x-c)/r;ey+=q*(Y-d)/r}});if(X.some(n=>Math.hypot(x-n,Y-y)<H*.2))continue;needle(g,x,Y,Math.atan2(ey,ex),14,.2+.75*Math.min(1,Math.hypot(ex,ey)*900))}
     X.forEach((x,k)=>{plus(g,x,y,H*.06);minus(g,...e[k],H*.07)});g.strokeStyle=g.fillStyle=own?"#ffb36f":"#7dffb0";g.lineWidth=3.4;const L=W*.07;for(const k of [0,1]){const d=(k?-1:1)*(own?-1:1);arrow(g,X[k]-d*L/2,H*.15,X[k]+d*L/2,H*.15,9)}label(g,own?"light of its own for each: push":"the same light past both: pull",W/2,H*.95)}},
   {q:"Why does light go slower in glass?",chip:"The atoms answer it",tone:"yes",to:"glass/block",
    text:()=>{const q=glassData.runs["colour/1"];return `Light tips the pairs, and in glass the atoms’ electrons take over ${pct(1-q.left,0)} of that tilt. The pairs then pull back less, so the wave moves on more slowly, ${num(q.slower,2)} times slower here. No light is caught on the way. The light also bends as it should, and with the springs cut the glass becomes a mirror.`},
    draw(g,W,H,s){const a=W*.36,b=W*.68,L=W*.115,k=TAU/L,n=1.5,late=x=>x<a?0:x<b?(n-1)*k*(x-a):(n-1)*k*(b-a),wave=(x,glass)=>Math.cos(k*x+(glass?late(x):0)-1.9*s),top=[H*.06,H*.4],low=[H*.5,H*.84];
     for(const [q,[y0,y1]] of [top,low].entries())for(let x=0;x<W;x+=2){const v=wave(x,q===1);g.fillStyle=v>0?"#50e5d3":"#ffb36f";g.globalAlpha=.85*Math.abs(v)**1.4;g.fillRect(x,y0,2.4,y1-y0)}g.globalAlpha=1;
     g.fillStyle="rgba(190,225,255,.12)";g.fillRect(a,low[0]-5,b-a,low[1]-low[0]+10);g.strokeStyle="rgba(210,235,255,.8)";g.lineWidth=1.5;g.strokeRect(a,low[0]-5,b-a,low[1]-low[0]+10);
     for(let i=0;i<9;i++)for(let j=0;j<4;j++){const x=a+(b-a)*(i+.5)/9,y=low[0]+(low[1]-low[0])*(j+.5)/4,z=wave(x,true)*H*.028;g.fillStyle="#d4543f";g.beginPath();g.arc(x,y,1.8,0,7);g.fill();g.fillStyle="#eaf5ff";g.beginPath();g.arc(x,y-z,3.2,0,7);g.fill()}
     label(g,"above: no glass. Below: through a block of atoms",W/2,H*.95)}},
   {q:"Can slow light make things fall?",chip:"Yes, but they must shrink",tone:"part",to:"fall/drop",
    text:()=>{const a=fallData.runs["drop/0"],b=fallData.runs["drop/1"];return `Fleming says light goes slower near anything heavy. Trap light between two mirrors and it can rest like a stone. Let go, and it falls, though we never add a pull. If the gap between its mirrors stays the same, it falls about ${num(a.fell/a.stone,0)} times as far as a stone. If the gap shrinks half as much as light slows, it keeps up with the stone, to within ${num(Math.ceil(100*Math.abs(b.fell/b.stone-1)),0)}%. Fleming would like to do without that shrinking.`},
    draw(g,W,H,s){const t=Math.min(1,(s%6)/4.2),x0=W/2,Y=k=>H*(.16+.47*Math.min(1,k*t*t)),G=g.createRadialGradient(x0,H*1.25,H*.2,x0,H*1.25,H*1.2);G.addColorStop(0,"rgba(141,123,214,.75)");G.addColorStop(1,"rgba(141,123,214,0)");g.fillStyle=G;g.fillRect(0,0,W,H);
     for(let i=0;i<14;i++)for(let j=0;j<5;j++){const x=W*(i+.5)/14,y=H*(j+.5)/5,near=y/H;if([.25,.5,.75].some(v=>Math.abs(x-W*v)<W*.07))continue;needle(g,x,y,i*2.3+j*1.7+s*(1.6-.9*near),16-6*near,.45)}
     for(const [x,k,name] of [[.25,1.7,"keeps its size"],[.5,.85,"a stone"],[.75,.85,"shrinks"]]){const X=W*x,y=Y(k);if(name==="a stone"){const q=g.createRadialGradient(X-3,y-4,1,X,y,H*.075);q.addColorStop(0,"#fff");q.addColorStop(1,"#8d99a6");g.fillStyle=q;g.beginPath();g.arc(X,y,H*.065,0,7);g.fill()}
      else{const size=name==="shrinks"?1-.3*(y/H):1,w=W*.05*size,h=H*.1;g.strokeStyle="#cfe6ff";g.lineWidth=3;for(const d of [-1,1]){g.beginPath();g.moveTo(X+d*w,y-h);g.lineTo(X+d*w,y+h);g.stroke()}const u=(s*(2.2-1.1*y/H))%2,z=(u<1?2*u-1:3-2*u)*w*.8;light(g,X+z,y,H*.07,s*3,1)}
      label(g,name,X,H*.97)}}},
   {q:"Is gravity a push from all sides?",chip:"Only if things keep the light",tone:"part",to:"shade/keep",
    text:()=>{const k=shadeData.runs["keep/4"],e=shadeData.earth;return `Fleming says that random jitter in the aether presses on everything from all sides, and that bodies shade each other from it. In our flat world two bodies are pushed together, and the push goes down as 1/distance, as gravity would in a flat world. But they have to keep the energy of the waves they stop, so they heat up. If they give it back, that fills in the shadows and the push is gone. Held to the Sun like that, the Earth would take in its own worth in energy every ${num(e.days,0)} days or sooner.`},
    draw(g,W,H,s){const R=H*.13,run=Math.hypot(W,H),hot=(s%9)/9,all=[W*.35,W*.65].map(x=>[x,H*.45]),dice=(i,k)=>{const v=Math.sin(i*12.9898+k*78.233)*43758.5453;return v-Math.floor(v)};g.lineWidth=2;g.save();g.beginPath();g.rect(0,0,W,H*.87);g.clip();
     for(let i=0;i<420;i++){const a=TAU*dice(i,1),off=(dice(i,2)-.5)*run,at=((s*.22+dice(i,3))%1-.5)*run,c=Math.cos(a),q=Math.sin(a),x0=W/2-q*off,y0=H*.45+c*off;let stop=1e9;for(const [x,y] of all)if(Math.abs((x-x0)*q-(y-y0)*c)<R){const u=(x-x0)*c+(y-y0)*q;stop=Math.min(stop,u-Math.sqrt(R*R-((x-x0)*q-(y-y0)*c)**2))}
      if(at>stop)continue;g.strokeStyle=i%2?"#50e5d3":"#ffb36f";g.globalAlpha=.75;g.beginPath();g.moveTo(x0+(at-9)*c,y0+(at-9)*q);g.lineTo(x0+at*c,y0+at*q);g.stroke()}g.restore();
     for(const [x,y] of all){const G=g.createRadialGradient(x-R*.3,y-R*.3,R*.1,x,y,R),mix=(a,b)=>a.map((v,k)=>Math.round(v+(b[k]-v)*hot)).join();G.addColorStop(0,`rgb(${mix([150,160,178],[255,226,150])})`);G.addColorStop(1,`rgb(${mix([58,66,82],[225,92,34])})`);g.fillStyle=G;g.beginPath();g.arc(x,y,R,0,7);g.fill();
      const way=x<W/2?1:-1;g.fillStyle="#ffe08a";g.beginPath();g.moveTo(x+way*R*1.75,y);g.lineTo(x+way*R*1.2,y-7);g.lineTo(x+way*R*1.2,y+7);g.closePath();g.fill()}
     label(g,"each stops waves that would have hit the other",W/2,H*.95)}},
   {q:"Do two kinds of pairs push further than one?",chip:"No, each push has its pull",tone:"no",to:"kinds/mix",
    text:()=>{const e=kindsData.balls["1.0"],a=kindsData.ours.apart;return `Fleming hopes that pairs like electrons and pairs like protons push on each other as far as gravity reaches. Their matter charges do push when their electric charges pull. But the two are just as strong, so nothing is left. In a sea of both kinds, bodies are still pushed together, but the energy that holds them gets ${num(e[4]/e[12],0)} times smaller as they go from ${a[4]} to ${a[12]} gaps apart. Gravity’s would halve.`},
    draw(g,W,H,s){const d=W*.21,at=[[W/2-d,H*.45,-1,.7*s+.4],[W/2+d,H*.45,1,-.55*s+1.9]],R=H*.105,L=H*.2,ends=at.map(([x,y,,a])=>[1,-1].map(k=>[x+k*L*Math.cos(a),y+k*L*Math.sin(a)*.8]));
     for(const p of ends[0])for(const q of ends[1]){const r=Math.hypot(q[0]-p[0],q[1]-p[1]),w=Math.min(7,5*(1.6*d/r)**2),n=[-(q[1]-p[1])/r,(q[0]-p[0])/r];for(const [k,c] of [[-1,"#ff9d5c"],[1,"#7fc4ff"]]){g.strokeStyle=c;g.globalAlpha=.75;g.lineWidth=w;g.beginPath();g.moveTo(p[0]+k*n[0]*(w/2+.6),p[1]+k*n[1]*(w/2+.6));g.lineTo(q[0]+k*n[0]*(w/2+.6),q[1]+k*n[1]*(w/2+.6));g.stroke()}}g.globalAlpha=1;
     at.forEach(([x,y,kind],k)=>{const c=kind<0?["#c8fff7","#1f7d72"]:["#efe6ff","#6d55a3"];g.strokeStyle=c[1];g.lineWidth=R*.7;g.beginPath();g.moveTo(...ends[k][0]);g.lineTo(...ends[k][1]);g.stroke();
      ends[k].forEach(([u,v],i)=>{const G=g.createRadialGradient(u-R*.35,v-R*.4,R*.1,u,v,R);G.addColorStop(0,c[0]);G.addColorStop(1,c[1]);g.fillStyle=G;g.beginPath();g.arc(u,v,R,0,7);g.fill();g.fillStyle="#071420";g.font=`700 ${Math.round(R*.85)}px system-ui,sans-serif`;g.textAlign="center";g.textBaseline="middle";g.fillText((i?"a":"m")+((i?-kind:kind)>0?"+":"−"),u,v+1);g.textBaseline="alphabetic"})});
     label(g,"each line is a push and a pull, just as strong",W/2,H*.95)}},
   {q:"Does gravity have to be faster than light?",chip:"Not if pairs hand it on",tone:"yes",to:"pass/two",
    text:()=>{const r=passData.runs,o=r["old/0.15"].at(-1)[0];return `Fleming says it must be, or stars would pull each other to where they were, and fly apart. But he also says that gravity goes from pair to pair. We let each new pair take over from its neighbours, at light speed. The pull then points to where a star is now, or very nearly, and goes down as gravity does. Two stars still go round each other after ${num(r["circle/0.15"].at(-1)[0],0)} turns. Drawn to where they were, they fly apart within ${o<1?"one":"two"}.`},
    draw(g,W,H,s){const cx=W/2,cy=H*.45,A=W*.2,B=H*.23,at=t=>[[cx+A*Math.cos(t),cy+B*Math.sin(t)],[cx-A*Math.cos(t),cy-B*Math.sin(t)]],t=.9*s+.6,now=at(t),was=at(t-.55),paint=["#ffcd6e","#7ec4ff"],R=H*.075;
     // Darker where the pairs are slower
     for(let i=0;i<34;i++)for(let j=0;j<16;j++){const x=(i+.5)*W/34,y=(j+.5)*H/16,u=now.reduce((q,p)=>q+R*1.5/Math.max(R,Math.hypot(x-p[0],(y-p[1])*1.4)),0),f=s*2.4-u*3,l=H*.024;g.strokeStyle=`rgba(${Math.round(110+110*Math.min(1,u))},${Math.round(165-30*Math.min(1,u))},${Math.round(200+40*Math.min(1,u))},${.28+.5*Math.min(1,u)})`;g.lineWidth=1.5;g.beginPath();g.moveTo(x-l*Math.cos(f),y-l*Math.sin(f));g.lineTo(x+l*Math.cos(f),y+l*Math.sin(f));g.stroke()}
     g.strokeStyle="rgba(200,220,235,.35)";g.lineWidth=1.2;g.beginPath();g.ellipse(cx,cy,A,B,0,0,7);g.stroke();
     was.forEach((p,k)=>{g.strokeStyle=paint[k];g.setLineDash([4,4]);g.lineWidth=1.4;g.beginPath();g.arc(p[0],p[1],R,0,7);g.stroke();g.setLineDash([])});
     now.forEach((p,k)=>{const q=now[1-k],d=Math.hypot(q[0]-p[0],q[1]-p[1]),n=[(q[0]-p[0])/d,(q[1]-p[1])/d],e=[p[0]+n[0]*R*2.6,p[1]+n[1]*R*2.6];g.strokeStyle="#ffe08a";g.lineWidth=2.5;g.beginPath();g.moveTo(...p);g.lineTo(...e);g.stroke();g.fillStyle="#ffe08a";g.beginPath();g.moveTo(e[0]+n[0]*8,e[1]+n[1]*8);g.lineTo(e[0]-n[1]*5,e[1]+n[0]*5);g.lineTo(e[0]+n[1]*5,e[1]-n[0]*5);g.fill();
      const G=g.createRadialGradient(p[0]-R*.35,p[1]-R*.4,R*.1,p[0],p[1],R);G.addColorStop(0,"#fff6dd");G.addColorStop(1,paint[k]);g.fillStyle=G;g.beginPath();g.arc(p[0],p[1],R,0,7);g.fill()});
     label(g,"drawn to where the other is, not to where it was",W/2,H*.95)}},
   {q:"Do all things fall alike?",chip:"Only if pairs hand on their swing",tone:"part",to:"drop/alone",
    text:()=>{const f=k=>dropData.runs["fall/"+k].ratio,t=v=>num(v,1);return `Here patches of light hold themselves together, and fall where light and pairs are slower. If each pair keeps its swing to itself, a weak patch falls ${t(f("alone/1.95"))} times as far as a stone and a strong one ${t(f("alone/1.85"))} times. If pairs hand their swing on at light speed, all of them fall as a stone does. They also shrink by themselves, by just the right amount.`},
    draw(g,W,H,s){const t=Math.min(1,(s%6)/4),Y=k=>H*(.15+.5*Math.min(1,k*t*t)),G=g.createLinearGradient(0,0,0,H);G.addColorStop(0,"rgba(80,60,150,0)");G.addColorStop(1,"rgba(110,80,190,.6)");g.fillStyle=G;g.fillRect(0,0,W,H);
     const all=[[.22,1.19,"weak","#ffc46e",.8],[.5,1,"a stone",null],[.78,1.34,"strong","#6ed6e2",1]];
     for(const [x,k,,c,big] of all)if(c)for(let i=-4;i<=4;i++)for(let j=0;j<13;j++){const u=W*x+i*W*.026,v=H*(.05+j*.062),m=Math.exp(-((u-W*x)**2+(v-Y(k*.75))**2)/(H*.115)**2);if(m<.03){g.fillStyle="rgba(150,180,200,.3)";g.fillRect(u-.7,v-.7,1.4,1.4);continue}g.strokeStyle=c;g.globalAlpha=Math.min(1,.25+m)*big;g.lineWidth=2;const f=2.2*s-1.6*t*(v-Y(k*.75))/H*4,l=W*.0125*Math.sqrt(m);g.beginPath();g.moveTo(u-l*Math.cos(f),v-l*Math.sin(f));g.lineTo(u+l*Math.cos(f),v+l*Math.sin(f));g.stroke();g.globalAlpha=1}
     const X=W/2,y=Y(.75),q=g.createRadialGradient(X-3,y-4,1,X,y,H*.07);q.addColorStop(0,"#fff");q.addColorStop(1,"#8d99a6");g.fillStyle=q;g.beginPath();g.arc(X,y,H*.07,0,7);g.fill();for(const [x,,name] of all)label(g,name,W*x,H*.96)}},
   {q:"Could we feel the aether rush by?",chip:"Not if things get shorter",tone:"part",to:"wind/passed",
    text:()=>{const f=k=>windData.rows[k].at(-1);return `Fleming’s aether stays put, so an aether wind blows through a room that rushes along. We let a lamp flash among mirrors. If the room keeps its shape, the flash comes back late and blurred, and at ${pct(f("kept")[0],0)} of light speed it swings only ${pct(f("kept")[5],0)} as far at the lamp. We also made the room shorter, by the rule that our patches of light came close to by themselves when pairs hand their swing on. Then the flash comes back just as it does at rest.`},
    draw(g,W,H,s){const v=.6,R=H*.3,t=(s%6)/5*3.4,y0=H*.44;for(let i=-1;i<14;i++)for(let j=0;j<8;j++){const x=(i+1-(s*.5)%1)*W/12,y=H*(.06+j*.108);g.strokeStyle="rgba(160,200,225,.28)";g.lineWidth=1.6;g.beginPath();g.moveTo(x,y-5);g.lineTo(x,y+5);g.stroke()}
     for(const [x0,long,name] of [[W*.27,1,"keeps its shape"],[W*.73,Math.sqrt(1-v*v),"gets shorter"]]){g.strokeStyle="#dfeaf1";g.lineWidth=3;g.beginPath();g.ellipse(x0,y0,R*long+2,R+2,0,0,TAU);g.stroke();
      for(let i=0;i<72;i++){const a=TAU*(i+.5)/72,n=[Math.cos(a),Math.sin(a)],w=[n[0]-v,n[1]],A=(w[0]/long)**2+w[1]**2,hit=1/Math.sqrt(A);let p=[w[0]*t,w[1]*t];
       if(t>hit){const q=[w[0]*hit,w[1]*hit],m=[q[0]/long/long,q[1]],l=Math.hypot(...m),u=[m[0]/l,m[1]/l],b=v*u[0],c=2*(b-n[0]*u[0]-n[1]*u[1])/(1-b*b),k=[n[0]+c*u[0],n[1]+c*u[1]],z=Math.hypot(...k);p=[q[0]+(k[0]/z-v)*(t-hit),q[1]+k[1]/z*(t-hit)]}
       if(Math.hypot(p[0]/long,p[1])>1.01)continue;g.fillStyle="#ffc46e";g.globalAlpha=.9;g.beginPath();g.arc(x0+p[0]*R,y0+p[1]*R,2.3,0,TAU);g.fill();g.globalAlpha=1}
      g.fillStyle="#fff3c4";g.beginPath();g.arc(x0,y0,4,0,TAU);g.fill();label(g,name,x0,H*.95)}}},
   {q:"Would the aether slow us down?",chip:"Hardly, but it jostles",tone:"yes",to:"drag/race",
    text:()=>{const end=k=>pct(dragData.runs["race/"+k].at(-1)[1],0);return `The aether is full of random light, so shouldn’t it push back at whatever rushes through it? We let atoms race through such light. In our model, atoms that start at 60% of light speed are down to ${end(0)} after 160 T₀ in warm light. If a wave half as long has twice the energy, as in Planck’s zero-point light, they still go at ${end(1)}. But they get knocked about, more and more.`},
    draw(g,W,H,s){const t=Math.min(160,(s%7)/6*160),X=x=>W*.8+x*W*.012;
     for(const [k,y0,c,name] of [["1",.27,"#8fe0ea","in the aether’s light"],["0",.69,"#ffc46e","in warm light"]]){for(let i=-1;i<14;i++)for(const j of [-.12,0,.12]){const x=(i+1-(s*.9)%1)*W/12,y=H*(y0+j);g.strokeStyle="rgba(160,200,225,.25)";g.lineWidth=1.5;g.beginPath();g.moveTo(x,y-5);g.lineTo(x,y+5);g.stroke()}
      const rows=dragData.runs["race/"+k];for(let m=0;m<18;m++){const z=1.9*Math.sin(m*2.4+.7),y=H*(y0-.15+.3*(m+.5)/18);let x=0;for(let i=1;i<rows.length&&rows[i][0]<=t+2.5;i++){const r=rows[i],f=Math.min(1,(t-rows[i-1][0])/2.5);x+=2.5*Math.max(0,f)*(r[1]-.6+z*(r[3]-r[2])/2)}
       g.strokeStyle=c;g.globalAlpha=.2;g.lineWidth=1.2;g.beginPath();g.moveTo(X(0),y);g.lineTo(X(x),y);g.stroke();g.globalAlpha=1;g.fillStyle=c;g.beginPath();g.arc(X(x),y,3,0,TAU);g.fill()}
      label(g,name,W*.22,H*(k==="1"?.13:.93))}
     g.strokeStyle="rgba(255,224,138,.75)";g.lineWidth=1.4;g.setLineDash([5,5]);g.beginPath();g.moveTo(X(0),H*.1);g.lineTo(X(0),H*.86);g.stroke();g.setLineDash([])}},
   {q:"What keeps the pairs turning?",chip:"Random light does",tone:"yes",to:"spin/weight",
    text:()=>{const j=k=>num(spinData.runs[k].spin,2);return `A pair that turns gives off light and should soon stop. We left pairs alone with random light instead. In light with Planck’s zero-point energies they settle at ${j("usual")} ℏ of spin on average. It is ${j("weight/0.5")} ℏ if they are half as hard to turn, and ${j("charge/2")} ℏ with twice the charge. Along any one line that makes ½ ℏ, but only on average.`},
    draw(g,W,H,s){for(let i=0;i<5;i++)for(let j=0;j<2;j++){const x0=W*(.13+.185*i),y0=H*(.27+.42*j),R=Math.min(H*.17,W*.08),k=i+5*j,spin=.35+1.3*(.5+.5*Math.sin(s*.35+k*2.1)),a=(j?2.4:1.2)*s*1.1+k*1.7+.9*Math.sin(s*.35+k*2.1),tip=.35+.5*Math.sin(k*1.9+s*.12),lean=k*1.3+s*.1,e=t=>{const p=Math.cos(t)*R,q=Math.sin(t)*R*tip;return [x0+p*Math.cos(lean)-q*Math.sin(lean),y0+p*Math.sin(lean)+q*Math.cos(lean)]};
      g.strokeStyle=j?"#ffc46e":"#8fe0ea";g.globalAlpha=.2+.3*spin;g.lineWidth=.8+1.6*spin;g.beginPath();for(let t=0;t<=40;t++){const p=e(t*TAU/40);if(t)g.lineTo(...p);else g.moveTo(...p)}g.stroke();g.globalAlpha=1;
      for(const [t,c] of [[a,"#ffaa6e"],[a+Math.PI,"#aae8ff"]]){const p=e(t);g.strokeStyle=g.fillStyle=c;g.lineWidth=2.4;g.beginPath();g.moveTo(x0,y0);g.lineTo(...p);g.stroke();g.beginPath();g.arc(...p,j?3:4.4,0,TAU);g.fill()}}
     label(g,"hard to turn, or easy: the same spin",W/2,H*.96)}},
   {q:"Can a ball keep turning without tearing the aether?",chip:"Yes, two turns at a time",tone:"yes",to:"belt/two",
    text:()=>"A ball holds on to the pairs that touch it, and we turn it. After one turn the aether around it is wound up tight. A little later the pairs tip over sideways, and after two turns they are as they were before. The wave of an electron needs two turns as well. But the ball gives off waves, so somebody has to keep turning it.",
    draw(g,W,H,s){if(!this.ball||s<this.then||s-this.then>8){this.ball=new BeltWorld.Aether("hold",{seed:7});this.ball.advance(30,.1);this.then=s}
     this.ball.advance(Math.min(.12,s-this.then)*11,.1);this.then=s;belted.scene(g,W/2,H*.45,H*.135,this.ball,"threads",.5,.42,10);const t=this.ball.turns%2;label(g,t<.12||t>1.88?"after two turns: free again":`${num(t,1)} turns`,W/2,H*.95)}},
   {q:"Is magnetism spinning pairs?",chip:"Half of it",tone:"part",to:"current/wire",
    text:()=>`Fleming says that a magnetic field is pairs that spin beside moving charges. If charges come past at random gaps, his pairs do keep turning on average, the way he says, and about half as fast at twice the distance. But they turn the same way for plus and minus charges, and a compass doesn’t. With wheels between the pairs, as Maxwell had them in 1861, it comes out right.`,
    draw(g,W,H,s){const T=6,n=Math.floor(s/T),u=s/T-n,q=n%2?-1:1,y=H*.47,k=W/9,row=[0,.5,2.1,3.4,3.9,4.5,6.4,7.2,9,9.6,10.2];g.fillStyle="rgba(120,160,185,.18)";g.fillRect(0,y-H*.055,W,H*.11);
     for(const at of row){const x=((at+s*.55)%12-1.5)*k,r=H*.05;g.fillStyle=q>0?"#d4543f":"#3d7dd8";g.beginPath();g.arc(x,y,r,0,TAU);g.fill();g.fillStyle="#fff";g.fillRect(x-r*.55,y-r*.14,r*1.1,r*.28);if(q>0)g.fillRect(x-r*.14,y-r*.55,r*.28,r*1.1)}
     for(const [j,w] of [[1,2.6],[2,1.3],[-1,-2.6],[-2,-1.3]])for(let i=0;i<8;i++){const x=(i+.5)*k,Y=y-j*H*.165-Math.sign(j)*H*.01,a=w*s+i*1.9+j+(q<0?Math.PI:0),l=H*.062;for(const [e,c] of [[1,"#ffaa6e"],[-1,"#aae8ff"]]){const X=x+e*l*Math.cos(a),Z=Y-e*l*Math.sin(a);g.strokeStyle=g.fillStyle=c;g.lineWidth=2;g.beginPath();g.moveTo(x,Y);g.lineTo(X,Z);g.stroke();g.beginPath();g.arc(X,Z,3,0,TAU);g.fill()}}
     const cx=W-k*.52;for(const up of [1,-1]){const Y=y-up*H*.27,r=H*.062,p=q*up;g.fillStyle="#0a1c2c";g.strokeStyle="#ffe08a";g.lineWidth=2.4;g.beginPath();g.arc(cx,Y,r,0,TAU);g.fill();g.stroke();if(p>0){g.fillStyle="#ffe08a";g.beginPath();g.arc(cx,Y,r*.3,0,TAU);g.fill()}else for(const d of [1,-1]){g.beginPath();g.moveTo(cx-r*.6,Y-d*r*.6);g.lineTo(cx+r*.6,Y+d*r*.6);g.stroke()}}
     label(g,q>0?"plus charges: pairs and compass agree":"minus charges: only the compass turns round",W/2,H*.97)}},
   {q:"Do twin photons need word faster than light?",chip:"In this model, yes",tone:"part",to:"twins/told",
    text:()=>`Some light sources make photons two at a time, with an odd link between them. If two filters stand alike, both always do the same. If they don’t, the two do the same less often than any plan made at the lamp allows. If each of Fleming’s photons goes its own way, they can’t do that. If the first sends word to the other through the aether, and word is fast enough, they can. The two tests we looked at can’t rule out word as fast as he says fields are. But the word is our idea, and nothing we found in his texts would carry it.`,
    draw(g,W,H,s){const T=4.4,n=Math.floor(s/T),u=s/T-n,R=H*.17,y=H*.44,xa=W*.12,xb=W*.88,xm=W*.47,{i,j,x:first,y:ok2,plane,then}=new TwinsWorld.Twins({rule:"told",seed:n+1}).couple(),turn=(d)=>d*Math.PI/180,near=u<.5?u/.5:1,told=u>.53;
     const pair=(x,a,c="#fff")=>{const l=H*.12*Math.cos(s*5),dx=l*Math.sin(turn(a)),dy=-l*Math.cos(turn(a));g.strokeStyle=c;g.lineWidth=2.4;g.beginPath();g.moveTo(x-dx,y-dy);g.lineTo(x+dx,y+dy);g.stroke();for(const [k,q] of [[-1,"#ffaa6e"],[1,"#aae8ff"]]){g.fillStyle=q;g.beginPath();g.arc(x+k*dx,y+k*dy,3.8,0,TAU);g.fill()}};
     g.strokeStyle="rgba(143,176,194,.3)";g.lineWidth=1.4;for(let k=0;k<26;k++){const x=xa+R+(xb-xa-2*R)*(k+.5)/26,word=told&&u<.62&&x<xa+(xb-xa)*(u-.53)/.07,a=word?turn(then):k*2.4+.2*Math.sin(s+k),d=H*.045;g.strokeStyle=word?"#4ddac8":"rgba(143,176,194,.35)";g.beginPath();g.moveTo(x-d*Math.sin(a),y+d*Math.cos(a));g.lineTo(x+d*Math.sin(a),y-d*Math.cos(a));g.stroke()}
     for(const [x,a,on,ok] of [[xa,60*i,u>.5,first],[xb,60*j,u>.68,ok2]]){g.fillStyle="#0a1c2c";g.beginPath();g.arc(x,y,R,0,TAU);g.fill();g.strokeStyle=on?(ok?"#7fe3b0":"#ff9d7a"):"#8fb0c2";g.lineWidth=on?4:2;g.stroke();g.strokeStyle="#ffe08a";g.lineWidth=2.6;g.beginPath();g.moveTo(x-R*.8*Math.sin(turn(a)),y+R*.8*Math.cos(turn(a)));g.lineTo(x+R*.8*Math.sin(turn(a)),y-R*.8*Math.cos(turn(a)));g.stroke()}
     if(u<.5)pair(xm+(xa-xm)*near,plane);if(u<.68)pair(xm+(xb-xm)*u/.68,u>.6?then:plane);g.fillStyle="#fff0be";g.beginPath();g.arc(xm,y,3.6,0,TAU);g.fill();
     if(u>.7){const same=first===ok2;g.fillStyle=same?"#7fe3b0":"#ff9d7a";g.font=`700 ${Math.round(H*.1)}px system-ui,sans-serif`;g.textAlign="center";g.fillText(same?"the same":"not the same",W/2,H*.16)}
     label(g,told&&u<.68?"word goes out: turn to this plane":"two photons, two filters",W/2,H*.93)}},
   {q:"Do two slits need fields faster than light?",chip:"No, light speed will do",tone:"yes",to:"slits/many",
    text:()=>`One photon makes one dot, but many dots make fringes, as if each had gone through both slits. Fleming says that this needs fields much faster than light. We let a wave of pairs go through both slits at light speed, and let the photon’s central pair go where the energy of the wave goes. It goes through one slit, and the dots make the right fringes. If the wave spread sideways one and a half times as fast, they would be more than twice as far apart.`,
    draw(g,W,H,s){const x0=W*.07,xw=W*.3,xs=W*.86,y0=H*.45,d=H*.13,lam=H*.13,phase=s*.8%1,half=H*.4,rand=n=>{const v=Math.sin(n*12.9898)*43758.5453;return v-Math.floor(v)};
     g.lineWidth=1.6;g.save();g.beginPath();g.rect(0,0,xw,H);g.clip();for(let k=0;k<12;k++){g.strokeStyle=k%2?"rgba(255,196,110,.5)":"rgba(143,224,234,.5)";g.beginPath();g.arc(x0,y0,(k+2*phase)*lam/2+2,-1.1,1.1);g.stroke()}g.restore();
     g.save();g.beginPath();g.rect(xw,0,xs-xw,H);g.clip();for(const q of [-1,1])for(let k=0;k<44;k++){const r=(k+2*phase)*lam/2+1;g.strokeStyle=(k%2?"rgba(255,196,110,":"rgba(143,224,234,")+.5/(1+r/(H*.5))+")";g.beginPath();g.arc(xw,y0+q*d,r,-1.25,1.25);g.stroke()}g.restore();
     g.fillStyle="#7c93a3";const slot=H*.045;for(const [a,b] of [[0,y0-d-slot],[y0-d+slot,y0+d-slot],[y0+d+slot,H*.86]])g.fillRect(xw-2.5,a,5,b-a);g.fillStyle="#fff0be";g.beginPath();g.arc(x0,y0,4,0,TAU);g.fill();
     const spread=lam*(xs-xw)/2/d,land=n=>{for(let k=0;k<30;k++){const y=(2*rand(n+k*7.13)-1)*half;if(rand(n*1.7+k*3.31)<Math.cos(Math.PI*y/spread)**2*Math.exp(-((y/half/.75)**2)))return y}return 0},turn=2.2,n=Math.floor(s/turn),u=s/turn-n,shown=Math.min(260,40+n*8);
     g.fillStyle="#cfe0ea";g.fillRect(xs-1,H*.03,2,H*.83);g.fillStyle="#fff3c4";for(let i=0;i<shown;i++){g.globalAlpha=.85;g.fillRect(xs+4+rand(i*5.7+3)*W*.085,y0+land(i+1)-1,2,2)}g.globalAlpha=1;
     const y=land(n+500),q=y<0?-1:1,p=u<.3?[x0+(xw-x0)*u/.3,y0+q*d*u/.3]:[xw+(xs-xw)*Math.min(1,(u-.3)/.6),y0+q*d+(y-q*d)*Math.min(1,(u-.3)/.6)],a=-s*4,l=H*.055;
     if(u<.9){g.strokeStyle="#fff";g.lineWidth=2.4;g.beginPath();g.moveTo(p[0]-l*Math.cos(a),p[1]-l*Math.sin(a));g.lineTo(p[0]+l*Math.cos(a),p[1]+l*Math.sin(a));g.stroke();for(const [k,c] of [[-1,"#ffaa6e"],[1,"#aae8ff"]]){g.fillStyle=c;g.beginPath();g.arc(p[0]+k*l*Math.cos(a),p[1]+k*l*Math.sin(a),3.6,0,TAU);g.fill()}}
     else{g.strokeStyle="#fff";g.lineWidth=1.6;g.beginPath();g.arc(xs+4,y0+y,3+60*(u-.9),0,TAU);g.stroke()}
     label(g,"the wave goes through both, the pair through one",W/2,H*.96)}},
   {q:"Could protons be knots in the pairs?",chip:"Can spin like one, but no charge yet",tone:"part",to:"nuclei/hit",
    text:()=>"Turn each pair about the line that runs from it to one place: not at all far away, and right round in the middle. Nothing can comb that out. Such knots pull at each other and join into hollow shells with holes, as Tony Skyrme found in 1961. Four make a cube. One that is as heavy and as big as a proton can keep the whole of its spin. But it has no electric charge yet, and they hold on to each other much too tightly.",
    draw(g,W,H,s){
     // First one knot comes to rest. Then four copies, each turned to fit the others, join into a cube, and after a while it all starts again.
     const N=NucleiWorld.Pairs,on=this.s!==s,m=this.n=(this.n??-1)+on;this.s=s;if(!this.one)this.one=new N({wide:7.6}).tie(1);if(!on){}else if(m<45)this.one.rest(4);else{const k=(m-45)%1100;if(k===0){const w=this.w=new N({wide:9});for(const [c,about,turn] of [[[1,1,1],[0,0,1],0],[[1,-1,-1],[1,0,0],1],[[-1,1,-1],[0,1,0],1],[[-1,-1,1],[0,0,1],1]])w.put(this.one,{at:c.map(v=>1.4*v),turn:Math.PI*turn,about})}else if(k>40&&k<560)this.w.rest(1)}
     nucleus.scene(g,W,H*.94,this.w??this.one,{turn:.6+m*.006,tip:.42,size:2.9,fine:1.8});g.fillStyle="rgba(5,15,26,.75)";g.fillRect(0,H*.875,W,H*.125);label(g,this.w?"four knots become a cube":"one knot",W/2,H*.95)}},
   {q:"Could light hold a nucleus together?",chip:"Only if protons were mirrors",tone:"part",to:"casimir/balls",
    text:()=>`Fleming says that random waves in the aether push protons together, and that this is the nuclear force. For mirror balls as big as protons we get a pull of ${num(mirrored.pull(1),0)} newtons at a gap of 1 fm, against a push of ${num(mirrored.push(1),0)} from their charges. That is about as strong as he hoped. But real protons let nearly all light through, and then the pull is more than a million times too weak. If they stopped the pairs instead it would come close, but reach too far.`,
    draw(g,W,H,s){const d=.5+.5*Math.cos(s*.5),R=Math.min(H*.2,W*.12),gap=R*(.35+2.1*d),y=H*.46;for(const i of [-1,1]){const x=W/2+i*(R+gap/2),q=g.createRadialGradient(x+i*R*.3,y-R*.4,R*.05,x,y,R);q.addColorStop(0,"#fff");q.addColorStop(.25,"#b9d3df");q.addColorStop(.7,"#5f8296");q.addColorStop(1,"#20394a");
       for(let k=0;k<4;k++){const u=((s*.22+k/4)%1),X=x+i*(R+(1-u)*W*.3),a=.55*Math.sin(Math.PI*u);g.strokeStyle=`rgba(143,224,234,${a})`;g.lineWidth=2;g.beginPath();g.ellipse(X,y,R*.13,R*(.55+.35*(1-u)),0,0,TAU);g.stroke()}
       g.fillStyle=q;g.beginPath();g.arc(x,y,R,0,TAU);g.fill();g.fillStyle="#ffaa6e";g.font=`600 ${Math.round(R*.7)}px system-ui,sans-serif`;g.textAlign="center";g.fillText("+",x,y+R*.24)}
     label(g,"waves in the aether push harder from outside",W/2,H*.93)}},
   {q:"Could one electron’s charge hold one quantum?",chip:"No, far too weak",tone:"no",to:"free/quantum",
    text:()=>"One electron’s charge lines up at most 0.3% of the pairs inside a quantum of this light. When turning gets harder as fast as lining up, it takes between 30 and 60 such charges to stop the light swelling.",
    draw(g,W,H,s){const u=ease((s%6)/4.5);
     for(const [x,n,name] of [[.27,1,"1 charge"],[.73,60,"60 charges"]]){const R=H*.26*(n>1?1+.05*Math.sin(s*3):1+.75*u);light(g,W*x,H*.45,R,s*2,n>1?1:1-.55*u);
      for(let i=0;i<n;i++){const r=n>1?H*.2*Math.sqrt((i+.5)/n):0,a=i*2.4;minus(g,W*x+r*Math.cos(a),H*.45+r*Math.sin(a),n>1?3.2:4)}label(g,name,W*x,H-9)}}},
   {q:"What if a charge is a twist in the pairs?",chip:"It works, in a flat world",tone:"part",to:"twist/lead",
    text:()=>"Here pairs don’t point at a charge. They only want to stand as their neighbours do, and a charge is a place round which they make a whole turn. That one rule gives light, charges that push and pull, and magnetism that can tell plus from minus. Two strong beams of light can even make new charges. But in real space such a twist runs along a line, not round a point.",
    draw(g,W,H,s){if(!this.w||s<this.then||s-this.then>8){this.w=new TwistWorld.World({size:[72,46]}).put(1,0,0);this.then=s}
     const t=this.w.time;this.w.hands=[[7*Math.sin(.09*t),0]];this.w.go(Math.min(.12,s-this.then)*9);this.then=s;larmor.scene(g,W,H,this.w,"all",[52,24],4.6);g.fillStyle="rgba(5,15,26,.75)";g.fillRect(0,H*.875,W,H*.125);label(g,"lead a charge about, and its lines bend",W/2,H*.95)}},
   {q:"Can a charge be nothing but the way that the pairs point?",chip:"Yes, with wheels, but too big",tone:"part",to:"hedgehog/lead",
    text:()=>"In real space, all pairs round a place can point away from it or towards it. If there are wheels between them, as Maxwell drew in 1861, such a place acts as a charge. Its field falls to a quarter when the distance doubles, it pulls and pushes, and it turns the wheels as a magnetic field should. Light that hits light makes new ones. But an electron made like this would be wider than a proton, and real ones show no size.",
    draw(g,W,H,s){if(!this.w){const w=this.w=new HedgehogWorld.World({size:[30,24,22]}).fill([{q:1,x:[-5,0,0]},{q:-1,x:[5,0,0]}]);w.drag=.3;w.hands=w.charges.map(c=>[...c.x])}
     // It settles while you look, and then only the picture turns
     for(let i=0;i<2&&this.w.count<90;i++)this.w.step();hogs.scene(g,W,H*.92,this.w,{turn:.45+.12*s,lean:.6,many:4});g.fillStyle="rgba(5,15,26,.75)";g.fillRect(0,H*.875,W,H*.125);label(g,"pairs point away from plus and towards minus",W/2,H*.95)}},
   {q:"Does a bare charge set the pairs round it turning one way?",chip:"No",tone:"no",to:"turn",
    text:()=>"Fleming says they come to turn one way, and that this is the electron’s spin. In this model, at any moment about as many turn one way as the other.",
    draw(g,W,H,s){for(let i=0;i<22;i++){const a=TAU*i/22,life=(s/3+i*.618)%1,way=i*7%22<11?1:-1,R=H*.36,swing=way*(1-life)*2.6;
      const x=W/2+R*1.5*Math.cos(a),y=H/2+R*Math.sin(a),n=a+Math.PI+swing,c=Math.cos(n)*8,q=Math.sin(n)*8;g.globalAlpha=Math.min(1,6*life,6*(1-life));g.strokeStyle=way>0?"#7fc4ff":"#ffb36f";g.lineWidth=2.6;g.beginPath();g.moveTo(x-c,y-q);g.lineTo(x+c,y+q);g.stroke();g.globalAlpha=1}minus(g,W/2,H/2,H*.08)}},
   {q:"Does it matter that pairs come and go?",chip:"Not if they hand on the turning",tone:"yes",to:"pairs/renew",
    text:()=>"Fleming says a new pair carries on the old one’s rotation. If that is exact, lasting pairs give the same answer. Losing just 0.1% each time would leave a fifth of the light after about 100 turns.",
    draw(g,W,H,s){for(let i=0;i<11;i++)for(let j=0;j<4;j++){const k=i*7+j*13,life=(s/2+k*.618)%1;needle(g,W*(i+.8)/11.6,H*(j+.65)/4.3,s*1.4-i*.55,17,Math.min(1,7*life,7*(1-life)))}}},
   {q:"Must all the pairs be alike?",chip:"No, within limits",tone:"yes",to:"pairs/mix",
    text:()=>"A charge still holds its light when the pairs’ own rates differ by up to about ±40%. But pairs as slow as the light swing in time with it and soak it up.",
    draw(g,W,H,s){const d=.5-.5*Math.cos(s*.7),x=v=>W*(.08+.84*v/9),half=5*(.05+.75*d),low=5-half,bad=Math.max(0,Math.min(1,(2.9-low)/.9));
     g.fillStyle="#6f9fc4";for(let k=-24;k<=24;k++){const v=5+half*k/24;g.globalAlpha=v<2.7?1:.75;g.fillStyle=v<2.7?"#ffb36f":"#6f9fc4";g.fillRect(x(v)-1,H*.42,2,H*.34)}g.globalAlpha=1;
     g.strokeStyle=`rgba(255,224,138,${1-.85*bad})`;g.lineWidth=4;g.beginPath();g.moveTo(x(2.42),H*.2);g.lineTo(x(2.42),H*.8);g.stroke();label(g,"light",x(2.42),H*.14);label(g,"pairs’ own rates →",W*.62,H*.93)}},
   {q:"So is it an electron?",chip:"Not yet",tone:"no",to:"pairs/electron",
    text:()=>"One quantum of light held this way, going round at the electron’s rate, has about a third of its energy and twice its spin. The charge is put in by hand, and nothing here explains it.",
    draw(g,W,H,s){const rise=Math.min(1,s/1.2);for(const [y,name,v,shown] of [[.24,"energy",1/Math.PI,"about a third"],[.6,"spin",2,"twice"]]){const x=W*.24,w=W*.3;label(g,name,x-10,H*y+13,"right");g.fillStyle="#35566b";g.fillRect(x,H*y-6,w,11);g.fillStyle="#4ddac8";g.fillRect(x,H*y+8,w*v*rise,11);label(g,shown,x+w*v+8,H*y+18,"left")}label(g,"dark: a real electron",W*.24,H*.95,"left")}}];
  // Classify the experiment each link opens. Successes in different models cannot be added together.
  const MODELS={
   added:"Charge added",
   wave:"Charge from the wave",
   free:"Free Dirac wave",
   pairs:"Pairs in the aether"
  };
  const NEEDS=[
   {model:"added",q:"Keep turning without a push",chip:"Throughout the run",tone:"yes",to:"both/turn",
    text:()=>"We put a charge in the middle and let a wave settle there. It kept turning for as long as we watched. Light on Williamson’s double loop leaked away in a separate test."},
   {model:"added",q:"Fit together after two rounds, not one",chip:"Two rounds",tone:"yes",to:"both/walk",
    text:()=>"The wave counts half a turn for each turn of the pairs. Walk round the charge once and the wave is upside down. After two rounds it fits again."},
   {model:"pairs",q:"Have the right charge strength",chip:"Too strong",tone:"part",to:"strength/all",
    text:()=>`If all the response comes from pairs, the measured rates give about 1/${num(strengths.data.ends.all,0)} for the coupling, against 1/137. This assumes the rates continue all the way down to Planck’s length.`},
   {model:"wave",q:"Have its spin, and keep it",chip:"An uneven push strips some away",tone:"part",to:"polarise/half",
    text:()=>"We start with a Dirac wave with spin ½. It stays upright under an even push. Push only the upper half and part of the wave breaks away, carrying some of the spin with it."},
   {model:"added",q:"Be just like every other one",chip:"Only at rest",tone:"part",to:"alike/both",
    text:()=>`We let the aether give to the wave and take from it. Start with a fifth or twice the chosen amount and both settle at ${pct(likes.where,0)} of it. The same rule slows a moving charge.`},
   {model:"wave",q:"Be a small magnet",chip:"A little too strong",tone:"part",to:"polarise/minus",
    text:()=>`The turning charge makes a magnet about ${pct(polar.data.still.g/2.00232-1,0)} too strong. When we added the charge separately the magnet was about ${num(bothData.spins.at(-1).g/2,0)} times as strong as an electron’s.`},
   {model:"added",q:"Go on when nobody pushes",chip:"Keeps moving",tone:"yes",to:"along/push",
    text:()=>"After the push stops, the pattern moves on while each pair stays in place. The faster the pattern moves, the more energy it has and the slower its clock runs."},
   {model:"added",q:"Have a wave with stripes when it moves",chip:"The stripes are too wide",tone:"part",to:"along/wave",
    text:()=>`As the charge moves faster the stripes get narrower, as de Broglie predicted. They are still about ${pct(sledge.more,0)} wider than his formula gives.`},
   {model:"added",q:"Vanish with its opposite",chip:"Both disappear",tone:"yes",to:"meet/wiped",
    text:()=>"When the pairs turn opposite ways, a plus and a minus meet and disappear. Their energy travels out as light and other waves."},
   {model:"pairs",q:"Keep two electrons out of the same state",chip:"Depends on an assumption",tone:"part",to:"swap/alike",
    text:()=>"If the wave follows the pairs as the electrons exchange places, it flips sign. That excludes two identical states and gives the observed helium splitting. Opposite spins can still share one orbital."},
   {model:"wave",q:"Have its charge in the middle",chip:"Centred",tone:"yes",to:"polarise/minus",
    text:()=>"The wave carries the charge, so their centres coincide. When we supplied a separate charge it slipped about 3 pm to one side."},
   {model:"free",q:"Have the right size",chip:"Looks like a point",tone:"part",to:"beat/hit",
    text:()=>`We supply the electron’s mass and charge. The loop shrinks as the hit gets harder, so this calculation shows no fixed edge. The trapped wave, by contrast, has a radius of ${num(polar.data.still.pm,1)} pm.`},
   {model:"pairs",q:"Have the right weight",chip:"We still choose the mass",tone:"no",to:"weight/put",
    text:()=>`The pairs can give a wave mass if they pull hard enough. In this model they need about ${num(heavies.data.need.electron*heavies.data.set.edge/heavies.data.set.alpha,0)} times the strength of the electric interaction. What supplies that pull?`},
   {model:"wave",q:"Do all of that at once",chip:"Several properties together",tone:"part",to:"polarise/even",
    text:()=>"One wave carries charge and spin, acts as a magnet and moves when pushed. We still have to give it the right mass, and an uneven push can break it apart."}];
  function setupChecks(){
   const model=$("NeedModel"),filters=[...$("NeedFilters").children];
   for(const [key,name] of Object.entries(MODELS))model.add(new Option(name,key));
   const rows=NEEDS.map(need=>{
    const li=document.createElement("li"),a=document.createElement("a"),mark=document.createElement("span"),h=document.createElement("h3"),chip=document.createElement("strong"),p=document.createElement("p");
    const source=document.createElement("small"),head=document.createElement("div");
    source.textContent=MODELS[need.model];
    a.href="#ball/"+need.to;
    mark.className="blMark "+need.tone;mark.textContent={yes:"✓",part:"½",no:"✗"}[need.tone];mark.setAttribute("aria-hidden","true");
    h.textContent=need.q;chip.textContent=need.chip;chip.className="blChip "+need.tone;p.textContent=need.text();
    head.append(source,h,chip);a.append(mark,head,p);li.append(a);$("Needs").append(li);
    return {li,need};
   });
   function show(tone){
    const matches=need=>model.value==="all"||need.model===model.value;
    const selected=NEEDS.filter(matches);
    for(const button of filters){
     const key=button.dataset.tone;
     const count=selected.filter(need=>key==="all"||need.tone===key).length;
     button.querySelector("b").textContent=count;
     button.disabled=!count;
     button.setAttribute("aria-pressed",String(key===tone));
    }
    let visible=0;
    for(const {li,need} of rows){
     li.hidden=!matches(need)||(tone!=="all"&&tone!==need.tone);
     if(!li.hidden)visible++;
    }
    $("Count").textContent=`Showing ${visible} of ${NEEDS.length} checks. Choose a result to open its experiment.`;
    paint();
   }
   model.onchange=()=>show("all");
   for(const button of filters)button.onclick=()=>show(button.dataset.tone);
   show("all");
  }
  // Williamson and van der Mark's electron: a path that goes twice round before it closes, light that runs along it, and pairs that point at it
  function goal(g,W,H,s){
   const S=Math.min(W*.26,H*.5),yaw=.25*Math.sin(s*.12),tip=.62+.12*Math.sin(s*.17),c=Math.cos(yaw),q=Math.sin(yaw),C=Math.cos(tip),Q=Math.sin(tip),eye=([x,y,z])=>{const u=c*x-q*y,v=q*x+c*y;return [W/2+S*u,H*.5-S*(z*C+v*Q),v*C-z*Q]};
   const path=a=>{const r=1+.34*Math.cos(a/2);return [r*Math.cos(a),r*Math.sin(a),.34*Math.sin(a/2)]},items=[],n=200,now=s*1.5%(2*TAU);
   for(let i=0;i<n;i++){const a=2*TAU*i/n,p=eye(path(a)),r=eye(path(a+2*TAU/n)),lag=((now-a)%(2*TAU)+2*TAU)%(2*TAU),lit=Math.max(0,1-lag/5.5);items.push([p[2]+.02,()=>{g.lineCap="round";g.lineWidth=S*(.05+.07*lit);g.strokeStyle=`rgb(${Math.round(70+185*lit)},${Math.round(120+98*lit)},${Math.round(150-50*lit)})`;g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(r[0],r[1]);g.stroke()}])}
   // Each pair lies along the line to the nearest part of the ring, with its plus end inward, as at a minus charge
   for(const [R,z,m] of [[1.95,0,16],[1.7,.62,14],[1.7,-.62,14],[.75,1.05,8],[.75,-1.05,8],[2.6,.35,18],[2.6,-.35,18]])for(let i=0;i<m;i++){const a=TAU*(i+(z>0?.5:0))/m,x=[R*Math.cos(a),R*Math.sin(a),z],d=[Math.cos(a)-x[0],Math.sin(a)-x[1],-z],l=Math.hypot(...d),e=d.map(v=>v/l*.13),P=eye(x.map((v,k)=>v+e[k])),N=eye(x.map((v,k)=>v-e[k])),M=eye(x);
    items.push([M[2],()=>{g.globalAlpha=Math.max(.25,Math.min(1,.75-.22*M[2]))*(R>2.4?.55:1);for(const [E,color] of [[P,"#ff9e5c"],[N,"#5cb0ff"]]){g.strokeStyle=g.fillStyle=color;g.lineWidth=S*.03;g.beginPath();g.moveTo(M[0],M[1]);g.lineTo(E[0],E[1]);g.stroke();g.beginPath();g.arc(E[0],E[1],S*.032,0,TAU);g.fill()}g.globalAlpha=1}])}
   items.sort((a,b)=>b[0]-a[0]).forEach(i=>i[1]());const h=eye(path(now)),G=g.createRadialGradient(h[0],h[1],0,h[0],h[1],S*.32);G.addColorStop(0,"rgba(255,244,205,.95)");G.addColorStop(.3,"rgba(255,215,120,.5)");G.addColorStop(1,"rgba(255,205,95,0)");g.fillStyle=G;g.beginPath();g.arc(h[0],h[1],S*.32,0,TAU);g.fill()
  }
  let time=0;
  const canvases=[];
  function paint(){canvases.forEach(([canvas,card])=>{const box=canvas.getBoundingClientRect();if(!box.width||box.bottom<-50||box.top>innerHeight+50)return;
   const [g,W,H]=fit(canvas);g.fillStyle="#081928";g.fillRect(0,0,W,H);card.draw(g,W,H,time)})}
  function setup(){
   const s=pairs.shells[0];for(const row of [
    ["Path","One wavelength, twice round a loop before it closes","Round the charge once in each turn of the light"],
    ["Size","The loop’s radius is λ/4π, or about 0.08 λ",`Half of the light is within ${num(s.half*s.f,2)} λ of the charge`],
    ["What keeps it in","They take it as given. In 2015 Williamson added an extra field, the pivot","Pairs near the charge are lined up, so they swing faster than any wave outside"],
    ["Its charge","Comes from the twist, which keeps the electric field pointing in","Put in by hand"],
    ["Its spin","½ ħ","ħ, for one quantum of light"]]){const tr=document.createElement("tr");row.forEach((x,i)=>{const c=document.createElement(i?"td":"th");c.textContent=x;tr.append(c)});$("Williamson").append(tr)}
   canvases.push([$("Goal"),{draw:goal}]);
   setupChecks();
   const calculated=chimes.data.real[0][0],measured=chimes.data.set.read.ring[0];
   $("StoryRing").textContent=`${num(calculated,1)} GeV, ${num(calculated/measured,2)} times the measured ${num(measured,1)} GeV`;
   // The rest is there for those who want it, but folded away
   let back=false;
   for(const chapter of CHAPTERS){const h=document.createElement("h2"),p=document.createElement("p"),grid=document.createElement("div");
    h.textContent=chapter.name;p.className="t";p.textContent=chapter.ask;grid.className="blGrid";chapter.grid=grid;
    if(!chapter.back){$("Cards").append(h,p,grid);continue}
    if(!back){back=true;const h=document.createElement("h2"),p=document.createElement("p");h.textContent="Background: what else would the same pairs do?";p.className="t";p.textContent="These try Fleming’s aether on other things. They show which rules the pairs can and can’t have, but they don’t bring the electron nearer by themselves.";$("Cards").append(h,p)}
    const fold=document.createElement("details"),summary=document.createElement("summary");fold.className="blBack";summary.append(h);fold.append(summary,p,grid);fold.ontoggle=()=>paint();$("Cards").append(fold)}
   for(const card of CARDS){
    const a=document.createElement("a"),canvas=document.createElement("canvas"),h=document.createElement("h3"),chip=document.createElement("strong"),p=document.createElement("p");
    a.href="#ball/"+card.to;a.className="blCard";canvas.setAttribute("aria-hidden","true");h.textContent=card.q;chip.textContent=card.chip;chip.className="blChip "+card.tone;p.className="t";p.textContent=card.text();
    a.append(canvas,h,chip,p);chapterOf(card.to.split("/")[0]).grid.append(a);canvases.push([canvas,card])
   }
  }
  window.addEventListener("scroll",()=>{if(!playing&&mode===10&&!root.hidden)paint()},{passive:true});
  return {draw:paint,setup,tick(dt){time+=dt;paint();return true}}
 })();
