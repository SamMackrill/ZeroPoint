// Runs the flat world beside the page and sends it a picture whenever it is ready for one.
let world,light,id=0,met=[0,0],set={},play=false,origin=[0,0],goal=null,hurry=[0,0],now=null,first=1,owed=0,last=0,seen=true,sent=0,read=0,rate=0,since=[0,0],rings=[],coming=[],wiped=0,tracks=null,pull=null,due=0,grip=[],pushed=[0,0];
const spin=()=>({shape:light.shape,f:light.f,m:light.m*set.way});
function begin(){
 if(set.kind==="push"){
  // Charges with no mass, which nobody moves. Two are let go gently: what holds them still at first fades over half a T₀.
  world=set.round?new BallWorld({step:.02,slow:set.slow?1:0}):new FlatWorld({length:4,step:.02});origin=[0,0];goal=null;hurry=[0,0];owed=0;pull=null;due=set.wait;pushed=[0,0];const d=(set.gap??(set.pair==="alike"?.4:.8))/2;
  world.charges=set.pair==="one"?[{x:0,y:0,align:set.align}]:[{x:-d,y:0,align:set.align},{x:d,y:0,align:set.pair==="unlike"?-set.align:set.align}];
  world.begin();grip=world.charges.length>1?world.tug():[];tracks=[];track();show(true);return
 }
 if(set.kind==="make"){
  // Where charge only comes whole, every charge is as big as one that is there from the start.
  world=new FlatWorld({n:128,length:4,step:.02,limit:set.limit,whole:!!set.whole,unit:set.whole?set.near||set.unit:0});origin=[0,0];goal=null;hurry=[0,0];owed=0;coming=[];wiped=0;
  if(set.near)world.charges=[{x:0,y:-.6,align:set.near}];tracks=world.whole?[]:null;track();
  world.ring(set.ring);rings=[0];measure();show(true);return
 }
 world=new FlatWorld({length:4,step:set.size>.25?.01:.02});origin=[0,0];met=[0,0];goal=null;hurry=[0,0];owed=0;
 const d=set.gap/2;
 world.charges=set.kind==="none"?[]:set.kind==="one"?[{x:0,y:0,align:set.align}]:[{x:-d,y:0,align:set.align},{x:d,y:0,align:set.kind==="unlike"?-set.align:set.align}];
 world.shine({...world.charges[0]||{x:0,y:0},...spin(),size:set.size});world.advance();first=1;first=measure().whole;measure();show(true)
}
function measure(){
 if(set.kind==="make"){const m=world.measure(),{map,...left}=world.left();return now={energy:m.own+m.all,passed:world.passed,still:world.still(),...left}}
 const bare=!world.charges.length;if(bare)world.charges=[{x:met[0],y:met[1],align:0}];
 const m=world.measure(set.kind==="alike"?.9:.45);if(bare)world.charges=[];
 // Light can sit between two opposite charges, so count what is round either of them.
 const near=set.kind==="unlike"?[m.near.reduce((a,b)=>a+b)]:m.near;
 return now={whole:m.all,share:near.map(e=>e/first),all:m.all/first,most:m.most}
}
// Which way the chosen charge goes in the next step. It speeds up and slows down gently, and never passes its limit.
function onward(charge){
 const chosen=world.charges[goal?.which??0];if(charge!==chosen)return null;
 let want=[0,0];
 if(goal){const to=goal.meet?world.charges[1-goal.which]:{x:goal.x-origin[0],y:goal.y-origin[1]},x=to.x-charge.x,y=to.y-charge.y,far=Math.hypot(x,y);if(far>.002){const v=Math.min(set.cap,goal.meet?9:far/2);want=[x/far*v,y/far*v]}}
 const most=set.cap/2*world.step,dx=want[0]-hurry[0],dy=want[1]-hurry[1],d=Math.hypot(dx,dy),k=d>most?most/d:1;
 hurry=[hurry[0]+k*dx,hurry[1]+k*dy];
 const fast=Math.hypot(...hurry);if(fast>set.cap)hurry=hurry.map(v=>v*set.cap/fast);    // the limit may just have been lowered
 return [hurry[0]*world.step,hurry[1]*world.step]
}
// Two opposite charges in one place cancel. Nothing is left to hand on.
function cancel(){
 if(set.kind!=="unlike"||world.charges.length!==2)return;const [p,q]=world.charges,far=Math.hypot(q.x-p.x,q.y-p.y);
 if(far<.03&&!goal?.meet)goal={which:goal?.which??1,meet:true};
 if(far<=Math.max(.003,Math.hypot(...hurry)*world.step)){met=[(p.x+q.x)/2,(p.y+q.y)/2];world.charges=[];goal=null;hurry=[0,0]}
}
function jump({far,late}){
 const c=world.charges[0];if(!c||world.broke!==null)return;
 world.jump(c,Math.round(far/world.h),late,light.f);
 goal=null;hurry=[0,0];follow();measure();show(true)
}
// If it is time for a jump, all charges make one together. `pull` is a pull from outside on one of them, for each unit of its charge.
function leaps(){
 const {charges,time,step}=world;if(pull&&time>pull.until)pull=null;
 if(pull&&charges.length)pushed=[pushed[0]+pull.f[0]*step,pushed[1]+pull.f[1]*step];
 // At random, chance decides at every step, so that the jumps are `wait` apart on average.
 if(set.random?Math.random()>=step/set.wait:time<due-1e-9)return;due=set.random?time+set.wait:Math.max(due+set.wait,time);
 const fade=time<.5?(1+Math.cos(2*Math.PI*time))/2:0;
 world.leap(charges.map((c,i)=>{const f=pull?.which===i?pull.f.map(v=>v*Math.abs(world.strength(c))):[0,0];return grip[i]?f.map((v,k)=>v-fade*grip[i][k]):f}),set.keep);world.meetUp()
}
// Keep a lone charge near the middle of the box, unless rings of light are aimed at the middle. Where charges move by themselves, keep their middle there.
function follow(){
 if(!world.charges.length||set.kind==="make"||world.charges.length!==1&&set.kind!=="push")return;
 const all=world.charges.length,c={x:0,y:0};for(const q of world.charges){c.x+=q.x/all;c.y+=q.y/all}const i=Math.round(c.x/world.h),j=Math.round(c.y/world.h);
 if(Math.abs(i)<3&&Math.abs(j)<3)return;world.roll(i,j);origin[0]+=i*world.h;origin[1]+=j*world.h
}
// Where each whole charge has been, as [t, x, y], and whether it is still there
function track(){
 if(!tracks)return;for(const c of world.charges)if(!tracks.some(q=>q.c===c))tracks.push({c,sign:Math.sign(c.align),there:true,path:[]});
 for(const q of tracks){if(!q.there)continue;const x=q.c.x+origin[0],y=q.c.y+origin[1],e=q.path.at(-1);if(!e||Math.abs(x-e[1])+Math.abs(y-e[2])>1e-9)q.path.push([world.time,x,y]);if(q.path.length>(set.kind==="push"?700:4000))q.path.shift();q.there=world.charges.includes(q.c);if(!q.there)q.gone=world.time}
 // The page draws the last 40 T₀ and tells what the last ring did, so let go of anything older than both. Pushed charges are two at most.
 if(set.kind==="push")return;const old=Math.min(world.time-60,rings.at(-1)??0);tracks=tracks.filter(q=>!(q.gone<old));world.events=world.events.filter(e=>e.t>=old)
}
function ring(q){world.nearest=0;world.ring(q);track();rings.push(world.time);measure();show(true)}
function show(must){
 if(!seen&&!must)return;seen=false;sent=performance.now();
 if(set.kind==="make"){world.look();const out=[Float32Array.from(world.px),Float32Array.from(world.py),world.magnetic(),world.left().map,world.gone??new Float32Array(world.N)];if(world.unit)out.push(world.gathered());if(world.gone)world.gone=new Float32Array(world.N);
  postMessage({id,t:world.time,broke:world.broke,rate,rings,coming:coming.length,wiped,tracks:tracks?.map(({sign,there,path,gone})=>({sign,there,path,gone}))??null,events:world.events,nearest:world.nearest,...now,fields:out},out.map(v=>v.buffer));return}
 if(set.kind==="push"){world.look();const out=world.slice?world.slice():[Float32Array.from(world.px),Float32Array.from(world.py),world.magnetic()];
  postMessage({id,t:world.time,origin:[...origin],broke:world.broke,rate,pull,pushed,events:world.events,tracks:tracks.map(({sign,there,path,gone})=>({sign,there,path,gone})),fields:out},out.map(v=>v.buffer));return}
 const N=world.N,a=new Float64Array(N),b=new Float64Array(N);world.light(light.f,a,b);
 const out=[world.px,world.py,a,b].map(v=>Float32Array.from(v));
 postMessage({id,t:world.time,origin:[...origin],charges:world.charges.map(c=>({x:c.x+origin[0],y:c.y+origin[1],sign:Math.sign(c.align)})),
  speed:Math.hypot(...hurry),goal,broke:world.broke,top:world.top,rate,...now,fields:out},out.map(v=>v.buffer))
}
function run(){
 if(!play)return;const start=performance.now(),dt=Math.min(.1,(start-last)/1000);last=start;owed=Math.min(owed+dt*set.pace,.4+set.pace*.1);
 let n=0;while(owed>0&&performance.now()-start<14){if(!world.advance(set.kind==="push"?null:onward))break;owed-=world.step;n++;if(set.kind==="push")leaps();follow();cancel();track();if(coming[0]?.at<=world.time)ring(coming.shift());if(set.kind!=="push"&&(world.time-read>.2||world.time<read)){read=world.time;measure()}}
 since[0]+=n*world.step;since[1]+=dt;if(since[1]>.5){rate=since[0]/since[1];since=[0,0]}
 if(world.broke!==null){play=false;show(true);return}
 if(performance.now()-sent>(set.kind==="make"?32:15))show();
 setTimeout(run,owed>0?0:6)
}
// How hard two still charges pull on each other, over the product of their strengths, in a box wide enough not to matter much
function weigh({id,gap,kind,align}){
 const w=new BallWorld({out:4,long:8});w.charges=[{x:-gap/2,y:0,align},{x:gap/2,y:0,align:kind==="unlike"?-align:align}];w.begin();
 postMessage({pulled:{id,gap,kind,pull:w.broke===null?Math.abs(w.tug()[0][0])/w.strength({align})**2:null}})
}
onmessage=({data})=>{
 if(data.weigh){weigh(data.weigh);return}
 if(data.seen){seen=true;return}
 if(data.light)light=data.light;
 if(data.set){set={...set,...data.set}}
 if(data.begin){id=data.begin;begin()}
 if("goal" in data)goal=data.goal;
 if("pull" in data)pull=data.pull&&{...data.pull,until:data.pull.lasts?world.time+data.pull.lasts:Infinity};
 if(data.jump)jump(data.jump);
 if(data.ring&&world.broke===null){coming=[];wiped=0;ring(data.ring)}
 // Weaker and weaker rings, each half a turn later than the last and none too soon after it. A wipe under way carries on.
 if(data.wipe&&world.broke===null&&!(wiped&&coming.length)){const {rings:many,apart,last}=data.wipe,from=Math.max(world.time,rings.at(-1)+apart);wiped=many;
  coming=Array.from({length:many},(_,k)=>({...data.wipe.ring,strength:data.wipe.ring.strength*(1-(1-last)*(k+1)/many),turn:data.wipe.ring.turn+180*((k+1)%2),at:from+k*apart}));measure();show(true)}
 // More rings like the first, one after another
 if(data.series&&world.broke===null){const {rings:many,apart}=data.series;wiped=0;coming=Array.from({length:many},(_,k)=>({...data.series.ring,at:rings.at(-1)+(k+1)*apart}))}
 if("play" in data&&data.play!==play){play=data.play&&world.broke===null;if(play){last=performance.now();since=[0,0];run()}}
};
