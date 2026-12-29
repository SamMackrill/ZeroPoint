import {readFileSync} from "node:fs";
import {expect,test,vi} from "vitest";
import {FlatWorld as Solver} from "../sim/williamson_fleming/flat_light.js";

type Charge={x:number;y:number;align:number};
type Part={re:Float64Array;im:Float64Array};
interface World{n:number;step:number;time:number;broke:number|null;charges:Charge[];rho:Part;px:Float64Array;py:Float64Array;
 setCharge(out:Part,charges:Charge[]):void;see():void;shine(light:object):void;advance(move?:(c:Charge)=>number[]):boolean;
 jump(c:Charge,cells:number,late:number|null,f:number):void;measure(radius?:number):{near:number[];all:number;own:number;most:number};
 ring(light:object):void;left():{map:Float32Array;plus:number;lean:number;kept:number|null};still(rounds?:number):number;look():void;passed:number;nearest:number;events:{t:number;kind:string;x:number}[];meetUp():void;
 h:number;begin():void;roll(across:number,up:number):void;strength(c:Charge):number;tug():number[][];leap(outside?:number[][],keep?:boolean):number[][]}
// The solver is plain JavaScript, so say here what the tests use of it.
const FlatWorld=Solver as unknown as new(options:{length:number;step?:number;n?:number;limit?:number|null;whole?:boolean;unit?:number})=>World;

type Light={align:number;m:number;f:number;limit:number;u:number[]};
type Row=number[];
const flat=JSON.parse(readFileSync("sim/williamson_fleming/output/flat_light.json","utf8")) as {
 apart:number;ceiling:number;lights:Light[];checks:Record<string,{size:number;m:number;speed:number;align:number;rows:Row[]}>;
 pairs:Record<string,{gap:number;align:number;other:number;speed?:number;rows:Row[]}>};
const lightOf=(align:number,m:number)=>{const l=flat.lights.find(q=>q.align===align&&q.m===m)!;return {f:l.f,m,shape:l.u.map((u,i)=>[i*flat.apart,u])}};

// The slow solver in Python and the quick one in the browser share only the equations. They should tell the same story.
test.each(Object.keys(flat.checks))("the live solver follows the careful one: %s",name=>{
 const c=flat.checks[name]!,world=new FlatWorld({length:4});
 world.charges=[{x:0,y:0,align:c.align}];world.shine({x:0,y:0,...lightOf(c.align,c.m),size:c.size});
 const first=world.measure(),steps=Math.round(c.rows.at(-1)![0]!/world.step);
 for(let i=1;i<=steps;i++)world.advance(()=>[c.speed*world.step,0]);
 const now=world.measure(),begin=c.rows[0]!,end=c.rows.at(-1)!;
 expect(world.broke).toBeNull();
 expect(Math.abs(first.all/begin[2]!-1)).toBeLessThan(.03);
 expect(Math.abs(now.near[0]!/first.all-end[1]!/begin[2]!)).toBeLessThan(.02);
 expect(Math.abs(now.all/first.all-end[2]!/begin[2]!)).toBeLessThan(.02);
});

test("light crosses between two like charges, as fast as in the careful run",()=>{
 const c=flat.pairs.alike!,world=new FlatWorld({length:4});
 world.charges=[{x:-c.gap/2,y:0,align:c.align},{x:c.gap/2,y:0,align:c.other}];world.shine({x:-c.gap/2,y:0,...lightOf(c.align,1),size:.02});
 const first=world.measure(.9).all,[t,,left,right]=c.rows.at(-1)! as [number,number,number,number],all=c.rows[0]![4]!;
 while(world.time<t-1e-9)world.advance();
 const now=world.measure(.9);
 expect(right/all).toBeGreaterThan(.4);
 expect(Math.abs(now.near[0]!/first-left/all)).toBeLessThan(.04);
 expect(Math.abs(now.near[1]!/first-right/all)).toBeLessThan(.04);
},60000);

test("opposite charges line up the pairs between them, and let the light go when they meet",()=>{
 const c=flat.pairs.meet!,all=c.rows[0]![4]!,world=new FlatWorld({length:4});
 world.charges=[{x:-c.gap/2,y:0,align:c.align},{x:c.gap/2,y:0,align:c.other}];world.setCharge(world.rho,world.charges);world.see();
 const middle=world.n*world.n/2+world.n/2,one=new FlatWorld({length:4});one.charges=[world.charges[0]!];one.setCharge(one.rho,one.charges);one.see();
 expect(world.px[middle]!/one.px[middle]!).toBeCloseTo(2,5);
 world.shine({x:-c.gap/2,y:0,...lightOf(c.align,1),size:.02});const first=world.measure().all;
 for(const [t,gap,,,,near] of c.rows){
  while(world.time<t!-1e-9)world.advance(q=>[Math.sign(q.align)*Math.min(c.speed!*world.step,Math.abs(q.x)),0]);
  expect(world.charges[1]!.x-world.charges[0]!.x).toBeCloseTo(gap!,6);
  const light=world.measure().near.reduce((a,b)=>a+b)/first;
  expect(Math.abs(light-near!/all)).toBeLessThan(.05);
 }
 expect(world.broke).toBeNull();
 expect(c.rows[0]![5]!/all).toBeGreaterThan(.7);expect(c.rows.at(-1)![5]!/all).toBeLessThan(.12);
},60000);

test("the live world obeys a lowered speed limit at once, and starts each world afresh",()=>{
 type Seen={id:number;t:number;speed:number;charges:Charge[]};
 const read=(name:string)=>readFileSync(`sim/williamson_fleming/${name}`,"utf8"),seen:Seen[]=[],due:(()=>void)[]=[];
 // Run the worker here, with its messages and its clock in our hands.
 const start=new Function("postMessage","setTimeout",read("flat_light.js").replace("export const","const")+read("live_worker.js").replace("onmessage=","const hear=")+";return hear") as
  (post:(m:Seen)=>void,later:(f:()=>void)=>void)=>(e:{data:object})=>void;
 const hear=start(m=>{seen.push(m)},f=>{due.push(f)}),set=(cap:number)=>({kind:"one",align:.9,size:.02,cap,pace:50,way:1,gap:0});
 const until=(done:()=>boolean)=>{for(let i=0;i<20000&&!done();i++){hear({data:{seen:true}});due.shift()?.()}expect(done()).toBe(true)};
 hear({data:{light:lightOf(.9,1),set:set(.02),begin:1,goal:{which:0,x:1e6,y:0},play:true}});
 until(()=>seen.at(-1)!.speed>.0199);
 const before=seen.length;hear({data:{set:{cap:.0025}}});until(()=>seen.length>before+1);
 for(const m of seen.slice(before+1))expect(m.speed).toBeLessThanOrEqual(.0025+1e-12);
 hear({data:{light:lightOf(.9,1),set:set(.02),begin:2,goal:null}});
 expect(seen.at(-1)!.id).toBe(2);expect(seen.at(-1)!.t).toBeLessThan(.05);expect(seen.at(-1)!.charges[0]!.x).toBe(0);
},30000);

const made=JSON.parse(readFileSync("sim/williamson_fleming/output/letting_go.json","utf8")) as {rows:Row[];wipe:number[];kept:number[];wiping:{rings:number;apart:number;last:number};whole:{after:Record<string,[number,number][]>};runs:Record<string,number[]>};
const closing=(rings:{turn?:number;m?:number;strength?:number}[],{each=3,limit=.8 as number|null,n=64}={})=>{
 const world=new FlatWorld({length:4,limit,n});for(const r of rings){world.ring({strength:.72,...r});const end=world.time+each;while(world.time<end-1e-9&&world.advance());}return world};

test("light leaves as much charge as in the careful run, where pairs let go",()=>{
 const world=new FlatWorld({length:4,limit:.8,n:128}),first=made.rows[0]![4]!;world.ring({strength:.72});
 const most=()=>{world.look();let q=0;for(let i=0;i<world.px.length;i++)q=Math.max(q,Math.hypot(world.px[i]!,world.py[i]!));return q};
 for(const [t,plus,lean,still,energy,passed] of made.rows.filter(q=>q[0]!<=4) as [number,number,number,number,number,number][]){
  while(world.time<t-1e-9&&world.advance());
  const left=world.left(),{own,all}=world.measure();
  expect(Math.abs(left.plus-plus)).toBeLessThan(.012);expect(Math.abs(left.lean-lean)).toBeLessThan(.005);expect(Math.abs(world.still()-still)).toBeLessThan(.03);
  expect(Math.abs(world.passed-passed)).toBeLessThan(.02);expect(Math.abs(own+all-energy)/first).toBeLessThan(.03);
  expect(most()).toBeLessThan(.82);
 }
 expect(world.broke).toBeNull();expect(world.left().plus).toBeGreaterThan(.2);
},60000);

test("letting go moves charge about but never makes any overall",()=>{
 const world=closing([{},{turn:0},{m:2}]),{map}=world.left();
 expect(Math.abs(map.reduce((a,b)=>a+b))).toBeLessThan(1e-3*map.reduce((a,b)=>a+Math.abs(b)));
 // Once the light has gone by, the charge stays as it is.
 const before=world.left().plus;for(let i=0;i<100;i++)world.advance();expect(world.left().plus).toBeCloseTo(before,9);
},60000);

test("light upside down leaves the two kinds of charge the other way round",()=>{
 const a=closing([{turn:90}]).left(),b=closing([{turn:270}]).left();
 expect(b.plus).toBeCloseTo(a.plus,3);expect(b.lean).toBeCloseTo(-a.lean,3);expect(Math.abs(a.lean)).toBeGreaterThan(.08);
},60000);

test("weak light, light that goes round and pairs that never let go leave no charge",()=>{
 const weak=closing([{strength:.16}]);expect(weak.passed).toBe(0);expect(weak.left().plus).toBe(0);
 const never=closing([{strength:.16}],{limit:null});expect(never.left().plus).toBe(0);
 const round=closing([{m:0}],{n:128});expect(round.passed).toBeGreaterThan(.2);expect(round.left().plus).toBeLessThan(.01);
},60000);

test("strong light breaks a charge up, by as much as in the careful run",()=>{
 const pass=(strength:number,align=.4)=>{const world=new FlatWorld({length:4,limit:.8});world.charges=[{x:0,y:-.6,align}];world.ring({strength,m:0});while(world.time<4-1e-9&&world.advance());return world};
 const strong=pass(.72),[plus,lean,passed,still,kept]=made.runs.hit as [number,number,number,number,number],left=strong.left();
 expect(Math.abs(left.plus-plus)).toBeLessThan(.01);expect(Math.abs(left.lean-lean)).toBeLessThan(.01);expect(Math.abs(strong.passed-passed)).toBeLessThan(.02);
 expect(Math.abs(strong.still()-still)).toBeLessThan(.02);expect(Math.abs(left.kept!-kept)).toBeLessThan(.02);expect(kept).toBeLessThan(.6);
 // None is made or lost: the map adds up to nothing, once the even charge that fills the box is counted.
 expect(Math.abs(left.map.reduce((a,b)=>a+b))).toBeLessThan(1e-3*left.map.reduce((a,b)=>a+Math.abs(b)));
 // The other kind of charge goes the same way, and weak light leaves a charge alone.
 expect(pass(.72,-.4).left().kept).toBeCloseTo(left.kept!,6);
 const weak=pass(.16);expect(weak.passed).toBe(0);expect(weak.left().kept).toBeCloseTo(1,9);expect(weak.still()).toBeCloseTo(.4,2);
},60000);

test("strong light that goes round in circles draws a whole charge in, as in the careful run",()=>{
 const send=(rings:number,{align=.4,...ring}:{align?:number;m?:number;strength?:number;turn?:number}={})=>{
  const world=new FlatWorld({length:4,limit:.8,whole:true}),spots:[number,number][]=[];world.charges=[{x:0,y:-.6,align}];
  for(let k=1;k<=rings;k++){world.ring({strength:.72,m:0,...ring});while(world.time<4*k-1e-9&&world.advance());const c=world.charges[0]!;spots.push([c.x,c.y])}return {world,spots}};
 const away=(a:[number,number],b:[number,number])=>Math.hypot(a[0]-b[0],a[1]-b[1]),want=made.whole.after,{world,spots}=send(6);
 expect(world.broke).toBeNull();
 spots.forEach((p,k)=>expect(away(p,want.base![k]!)).toBeLessThan(.03));expect(Math.hypot(...spots[5]!)).toBeLessThan(.15);
 // It is still in one piece, and there are no bits elsewhere.
 const left=world.left();expect(left.plus).toBeLessThan(1e-9);expect(left.kept).toBeCloseTo(1,6);
 // Light upside down sends it in by the mirror way, and so does the other kind of charge.
 const [there]=send(1).spots;for(const q of [send(1,{turn:270}),send(1,{align:-.4})]){expect(q.spots[0]![0]).toBeCloseTo(-there![0],3);expect(q.spots[0]![1]).toBeCloseTo(there![1],3)}
 expect(send(1,{strength:.24}).spots[0]).toEqual([0,-.6]);
 expect(away(send(3,{m:1}).spots[2]!,want.across![2]!)).toBeLessThan(.02);
 // With no charge there to keep whole, nothing is left.
 const empty=new FlatWorld({length:4,limit:.8,whole:true});empty.ring({strength:.72});while(empty.time<2.5&&empty.advance());
 expect(empty.passed).toBeGreaterThan(.1);expect(empty.left().plus).toBe(0);
},60000);

const freed=JSON.parse(readFileSync("sim/williamson_fleming/output/whole_pairs.json","utf8")) as {ours:{unit:number};runs:Record<string,number[]>;tracks:Record<string,[number,boolean,[number,number,number][]][]>;events:Record<string,[number,string,number][]>};
test("strong light frees whole charges in pairs, and brings them back together, as in the careful runs",()=>{
 const send=(rings:{strength?:number;turn?:number;m?:number}[],unit=freed.ours.unit)=>{
  const world=new FlatWorld({length:4,limit:.8,whole:true,unit});
  rings.forEach((q,k)=>{world.ring({strength:.72,...q});while(world.time<4*(k+1)-1e-9&&world.advance());});return world};
 const base=send([{}]),[a,b]=base.charges,want=freed.tracks.base!.map(q=>q[2].at(-1)!);
 expect(base.broke).toBeNull();expect(base.events.map(e=>e.kind)).toEqual(["free"]);expect(base.events[0]!.t).toBeCloseTo(freed.events.base![0]![0],1);
 expect([a!.align,b!.align]).toEqual([.15,-.15]);
 [a!,b!].forEach((c,k)=>expect(Math.hypot(c.x-want[k]![1],c.y-want[k]![2])).toBeLessThan(.05));
 expect(base.left().plus).toBeLessThan(1e-9);           // no bits are left over
 // Weaker light, or light whose field goes round in circles, frees none.
 const weak=send([{strength:.48}]);expect(weak.charges).toEqual([]);expect(Math.abs(weak.nearest-freed.runs["strength/0.6"]![3]!)).toBeLessThan(.08);
 const round=send([{m:0}]);expect(round.passed).toBeGreaterThan(.1);expect(round.nearest).toBeLessThan(.02);
 // Smaller charges come two pairs at a time from strong light, and big ones not at all.
 expect(send([{}],.1).charges.length).toBe(2*freed.runs["small/0.9"]![1]!);expect(send([{}],.4).charges.length).toBe(0);
 // A weaker ring, upside down, brings the two back together.
 const met=send([{},{turn:270,strength:.64}]);expect(met.events.map(e=>e.kind)).toEqual(["free","cancel"]);expect(met.charges).toEqual([]);expect(met.events[1]!.t).toBeCloseTo(freed.events.meet![1]![0],1);
 // Where several are close, the nearest two cancel first, whatever order they come in, and over the edge of the box too.
 for(const flip of [false,true]){const some=new FlatWorld({length:4,limit:.8,whole:true,unit:.15}),row=[{x:0,y:0,align:.15},{x:.04,y:0,align:-.15},{x:.06,y:0,align:.15},{x:1.985,y:1,align:.15},{x:-1.985,y:1,align:-.15}];
  some.charges=flip?row.reverse():row;some.meetUp();expect(some.charges.map(c=>c.x)).toEqual([0]);expect(some.events.map(e=>[Math.abs(e.x).toFixed(2),e.kind])).toEqual([["0.05","cancel"],["2.00","cancel"]])}
 // The charge that has gone leaves nothing behind.
 expect(met.still()).toBeLessThan(1e-6);
},60000);

test("the live world draws a whole charge in with a row of rings, and keeps its path",()=>{
 type Track={sign:number;there:boolean;path:[number,number,number][]};
 type Seen={t:number;coming:number;wiped:number;rings:number[];nearest:number;events:{t:number;kind:string}[];tracks:Track[]|null;fields:Float32Array[]};
 const read=(name:string)=>readFileSync(`sim/williamson_fleming/${name}`,"utf8"),seen:Seen[]=[],due:(()=>void)[]=[];
 const start=new Function("postMessage","setTimeout",read("flat_light.js").replace("export const","const")+read("live_worker.js").replace("onmessage=","const hear=")+";return hear") as
  (post:(m:Seen)=>void,later:(f:()=>void)=>void)=>(e:{data:object})=>void;
 const hear=start(m=>{seen.push(m)},f=>{due.push(f)}),last=()=>seen.at(-1)!,ring={strength:.72,turn:90,m:0};
 const until=(t:number)=>{for(let i=0;i<20000&&last().t<t;i++){hear({data:{seen:true}});due.shift()?.()}expect(last().t).toBeGreaterThanOrEqual(t)};
 hear({data:{set:{kind:"make",pace:50,limit:.8,ring,near:.4,whole:true},begin:1,play:true}});expect(last().tracks).toEqual([{sign:1,there:true,path:[[0,0,-.6]]}]);
 hear({data:{series:{rings:2,apart:4,ring}}});until(11.9);
 expect(last().rings.length).toBe(3);expect(last().coming).toBe(0);expect(last().wiped).toBe(0);
 const [one,...others]=last().tracks!,end=one!.path.at(-1)!,want=made.whole.after.base![2]!;expect(others).toEqual([]);expect(one!.path.length).toBeGreaterThan(20);
 expect(Math.hypot(end[1]-want[0],end[2]-want[1])).toBeLessThan(.03);
 // Without that rule there are no whole charges to follow.
 hear({data:{set:{whole:false},begin:2}});expect(last().tracks).toBeNull();expect(last().fields.length).toBe(5);
 // With no charge to start with, light can free a pair. The page is told, and keeps their paths after they meet.
 hear({data:{set:{whole:true,near:0,unit:.15,ring:{...ring,m:1}},begin:3}});expect(last().tracks).toEqual([]);expect(last().fields.length).toBe(6);
 hear({data:{series:{rings:1,apart:4,ring:{strength:.64,turn:270,m:1}}}});until(3);
 expect(last().tracks!.map(q=>[q.sign,q.there])).toEqual([[1,true],[-1,true]]);expect(last().events.map(e=>e.kind)).toEqual(["free"]);expect(last().nearest).toBeGreaterThanOrEqual(1);
 until(6);expect(last().tracks!.map(q=>q.there)).toEqual([false,false]);expect(last().events.map(e=>e.kind)).toEqual(["free","cancel"]);
 const [p,q]=last().tracks!.map(t=>t.path.at(-1)!);expect(Math.hypot(p![1]-q![1],p![2]-q![2])).toBeLessThan(.06);
},60000);

test("the live world lets a visitor pull a charge along and let go",()=>{
 type Seen={id:number;t:number;pull:{which:number;f:number[]}|null;pushed:number[];origin:number[];broke:number|null;events:{kind:string}[];tracks:{sign:number;there:boolean;path:[number,number,number][]}[];fields:Float32Array[]};
 const read=(name:string)=>readFileSync(`sim/williamson_fleming/${name}`,"utf8"),seen:Seen[]=[],due:(()=>void)[]=[];
 const start=new Function("postMessage","setTimeout",read("flat_light.js").replace("export const","const")+read("live_worker.js").replace("onmessage=","const hear=")+";return hear") as
  (post:(m:Seen)=>void,later:(f:()=>void)=>void)=>(e:{data:object})=>void;
 const hear=start(m=>{seen.push(m)},f=>{due.push(f)}),last=()=>seen.at(-1)!,at=(i=0)=>last().tracks[i]!.path.at(-1)!;
 const until=(t:number)=>{for(let i=0;i<20000&&last().t<t;i++){hear({data:{seen:true}});due.shift()?.()}expect(last().t).toBeGreaterThanOrEqual(t)};
 const set={kind:"push",pair:"one",align:.4,keep:true,wait:.02,random:false,pace:50};
 hear({data:{set,begin:1,play:true}});expect(last().tracks).toEqual([{sign:1,there:true,path:[[0,0,0]]}]);expect(last().fields.length).toBe(3);
 until(1);expect(Math.hypot(at()[1],at()[2])).toBeLessThan(1e-4);
 hear({data:{pull:{which:0,f:[.016,0],lasts:4}}});until(2);expect(last().pull!.which).toBe(0);until(6);
 expect(last().pull).toBeNull();expect(last().pushed[0]).toBeCloseTo(.064,3);expect(last().pushed[1]).toBe(0);
 const from=at();until(8);const v=(at()[1]-from[1])/(at()[0]-from[0]);expect(Math.abs(v/pushed.runs["force/0.016"]!.speed-1)).toBeLessThan(.05);
 expect(last().origin[0]).toBeGreaterThan(1);expect(Math.abs(at()[1]-last().origin[0]!)).toBeLessThan(.25);      // the view goes with it
 // A pull that is held lasts until it is let go.
 hear({data:{pull:{which:0,f:[0,.016]}}});until(20);expect(last().pull).not.toBeNull();hear({data:{pull:null}});until(20.5);expect(last().pull).toBeNull();expect(at()[2]).toBeGreaterThan(1);
 // Two opposite charges meet and cancel, and the page can still tell long afterwards.
 hear({data:{set:{pair:"unlike"},begin:2}});expect(last().tracks.map(q=>[q.sign,q.path[0]![1]])).toEqual([[1,-.4],[-1,.4]]);expect(last().pushed).toEqual([0,0]);
 until(2);expect(last().tracks.map(q=>q.there)).toEqual([false,false]);until(70);expect(last().events.map(e=>e.kind)).toEqual(["cancel"]);expect(last().tracks).toHaveLength(2);
 hear({data:{set:{pair:"alike"},begin:3}});until(1.5);expect(at(1)[1]-at(0)[1]).toBeGreaterThan(.8);expect(last().broke).toBeNull();
},60000);

test("the live world sends rings of light, and says what each has left",()=>{
 type Seen={id:number;t:number;plus:number;passed:number;fields:Float32Array[]};
 const read=(name:string)=>readFileSync(`sim/williamson_fleming/${name}`,"utf8"),seen:Seen[]=[],due:(()=>void)[]=[];
 const start=new Function("postMessage","setTimeout",read("flat_light.js").replace("export const","const")+read("live_worker.js").replace("onmessage=","const hear=")+";return hear") as
  (post:(m:Seen)=>void,later:(f:()=>void)=>void)=>(e:{data:object})=>void;
 const hear=start(m=>{seen.push(m)},f=>{due.push(f)}),last=()=>seen.at(-1)!;
 const until=(t:number)=>{for(let i=0;i<20000&&last().t<t;i++){hear({data:{seen:true}});due.shift()?.()}expect(last().t).toBeGreaterThanOrEqual(t)};
 hear({data:{set:{kind:"make",pace:50,limit:.8,ring:{strength:.72,turn:90,m:1}},begin:1,play:true}});
 expect(last().plus).toBe(0);expect(last().fields.length).toBe(5);until(2.5);
 const one=last();expect(one.plus).toBeGreaterThan(.2);
 // Where pairs let go is reported once and then cleared.
 const gone=(m:Seen)=>m.fields[4]!.reduce((a,b)=>a+b);until(3);expect(gone(last())).toBe(0);
 hear({data:{ring:{strength:.72,turn:270,m:1}}});until(6);expect(last().passed).toBeGreaterThan(one.passed+.1);
 hear({data:{set:{ring:{strength:.16,turn:90,m:1}},begin:2}});expect(last().id).toBe(2);expect(last().plus).toBe(0);expect(last().passed).toBe(0);
},60000);

test("weaker and weaker rings, each upside down to the last, wipe the charge away",()=>{
 type Seen={t:number;plus:number;kept:number|null;coming:number;wiped:number;rings:number[]};
 const read=(name:string)=>readFileSync(`sim/williamson_fleming/${name}`,"utf8"),seen:Seen[]=[],due:(()=>void)[]=[];
 const start=new Function("postMessage","setTimeout",read("flat_light.js").replace("export const","const")+read("live_worker.js").replace("onmessage=","const hear=")+";return hear") as
  (post:(m:Seen)=>void,later:(f:()=>void)=>void)=>(e:{data:object})=>void;
 const hear=start(m=>{seen.push(m)},f=>{due.push(f)}),last=()=>seen.at(-1)!,{rings,apart,last:least}=made.wiping,ring={strength:.72,turn:90,m:1};
 const until=(t:number)=>{for(let i=0;i<20000&&last().t<t;i++){hear({data:{seen:true}});due.shift()?.()}expect(last().t).toBeGreaterThanOrEqual(t)};
 hear({data:{set:{kind:"make",pace:50,limit:.8,ring},begin:1,play:true}});until(1);
 hear({data:{wipe:{rings,apart,last:least,ring}}});expect(last().coming).toBe(rings);
 until(4);const one=last().plus,left=last().coming;expect(left).toBeLessThan(rings);
 hear({data:{wipe:{rings,apart,last:least,ring}}});expect(last().coming).toBe(left);      // asking again doesn't start the wiping over
 expect(one).toBeGreaterThan(.2);expect(last().kept).toBeNull();
 until(4*(rings+1));expect(last().coming).toBe(0);expect(last().wiped).toBe(rings);
 last().rings.forEach((t,k)=>expect(Math.abs(t-4*k)).toBeLessThan(.03));
 expect(last().plus).toBeLessThan(one/2.5);expect(Math.abs(last().plus-made.wipe.at(-1)!)).toBeLessThan(.02);
 // Starting afresh with a charge there forgets the wiping. Every ring still closes in on the same place, not on the charge.
 const round={...ring,m:0};hear({data:{set:{ring:round,near:.4},begin:2}});expect(last().wiped).toBe(0);expect(last().rings).toEqual([0]);expect(last().kept).toBeCloseTo(1,1);
 made.kept.forEach((kept,k)=>{if(k)hear({data:{ring:round}});until(4*(k+1));expect(Math.abs(last().kept!-kept)).toBeLessThan(.02)});
},120000);

test("light is held only above the ceiling for waves in open space",()=>{
 for(const l of flat.lights){expect(l.f).toBeGreaterThan(flat.ceiling);expect(l.limit).toBeGreaterThan(0);expect(l.limit).toBeLessThan(.06)}
});

test("a new electron's light has to be in step with the old",()=>{
 const run=(late:number|null)=>{
  const world=new FlatWorld({length:4}),light=lightOf(.9,1);world.charges=[{x:0,y:0,align:.9}];world.shine({x:0,y:0,...light,size:.02});
  // Let it go some way first, since light that has been carried no longer has quite the shape it began with.
  while(world.time<5)world.advance(()=>[.02*world.step,0]);
  const all=world.measure().all;world.jump(world.charges[0]!,16,late,light.f);while(world.time<8)world.advance();
  const now=world.measure();return {near:now.near[0]!/all,all:now.all/all}};
 const bare=run(null),instep=run(0),late=run(.5);
 expect(bare.near).toBeLessThan(.15);
 expect(instep.near).toBeGreaterThan(.8);expect(instep.all).toBeLessThan(1.05);
 expect(late.near).toBeGreaterThan(.8);expect(late.all).toBeGreaterThan(3);
},30000);

type Pushed={ours:{align:number;size:number;force:number;push:number};met:number;jumps:Record<string,Row[]>;two:Record<string,Row[]>;runs:Record<string,{speed:number;late:number}>};
const pushed=JSON.parse(readFileSync("sim/williamson_fleming/output/inertia.json","utf8")) as Pushed;
/** Pushes a charge with no mass for a while and lets it go. Gives how far it has got after each of `times`. */
function push(times:number[],{force=pushed.ours.force,wait=.02,keep=true,way=0}={}){
 const world=new FlatWorld({length:4}),far:number[]=[],c={x:0,y:0,align:pushed.ours.align};let across=0,up=0;world.charges=[c];world.begin();
 const f=force*world.strength(c),steps=Math.round(wait/world.step);
 for(let k=1;far.length<times.length;k++){
  world.advance();const on=world.time<pushed.ours.push+1e-9?f:0;if(k%steps===0)world.leap([[on*Math.cos(way),on*Math.sin(way)]],keep);
  const i=Math.round(c.x/world.h),j=Math.round(c.y/world.h);if(Math.abs(i)>2||Math.abs(j)>2){world.roll(i,j);across+=i*world.h;up+=j*world.h}
  if(Math.abs(world.time-times[far.length]!)<1e-6)far.push((c.x+across)*Math.cos(way)+(c.y+up)*Math.sin(way))}
 expect(world.broke).toBeNull();return far
}

test.each([["keep",{}],["slow",{wait:.4}],["stuck",{wait:.5}],["settle",{keep:false}]] as const)("a charge with no mass goes as far as in the careful run: %s",(name,how)=>{
 const rows=pushed.jumps[name]!,times=[4,8,12,16],far=push(times,how);
 far.forEach((x,i)=>{const want=rows.find(q=>Math.abs(q[0]!-times[i]!)<1e-6)![1]!;expect(Math.abs(x-want)).toBeLessThan(("wait" in how?.025:.004)*want+.0003)});
},30000);

test("a push the other way or upwards takes it just as far, and a hard one as fast as in the careful runs",()=>{
 const [on]=push([8],{force:.016}) as [number];
 for(const way of [Math.PI,Math.PI/2])expect(push([8],{force:.016,way})[0]).toBeCloseTo(on,4);
 // The view has to be moved along many times on the way. What it has just been through has to move with it, or the charge slows down.
 for(const force of [.032,.064]){const [a,b,c,d]=push([4,6,16,20],{force}) as [number,number,number,number],{speed,late}=pushed.runs[`force/${force}`]!;expect(Math.abs((b-a)/2/speed-1)).toBeLessThan(.01);expect(Math.abs((d-c)/4/late-1)).toBeLessThan(.01)}
},30000);

test("moving the view along between two steps changes nothing",()=>{
 const go=(cells:number)=>{const world=new FlatWorld({length:4}),c={x:0,y:0,align:.4};world.charges=[c];world.begin();
  for(let k=0;k<30;k++){world.advance();world.leap([[.02*world.strength(c),.01*world.strength(c)]]);if(k===20)world.roll(cells,-cells)}
  return [c.x+cells*world.h,c.y-cells*world.h] as const};
 const [x,y]=go(0),[X,Y]=go(3);expect(x).toBeGreaterThan(.02);expect(Math.abs(X/x-1)).toBeLessThan(1e-3);expect(Math.abs(Y/y-1)).toBeLessThan(1e-3)
});

test("jumps at random come as often as asked",()=>{
 type Seen={t:number;tracks:{path:number[][]}[]};
 let dice=1;const chance=vi.spyOn(Math,"random").mockImplementation(()=>(dice=dice*48271%2147483647)/2147483647);
 const read=(name:string)=>readFileSync(`sim/williamson_fleming/${name}`,"utf8"),seen:Seen[]=[],due:(()=>void)[]=[];
 const start=new Function("postMessage","setTimeout",read("flat_light.js").replace("export const","const")+read("live_worker.js").replace("onmessage=","const hear=")+";return hear") as
  (post:(m:Seen)=>void,later:(f:()=>void)=>void)=>(e:{data:object})=>void;
 const hear=start(m=>{seen.push(m)},f=>{due.push(f)}),last=()=>seen.at(-1)!;
 hear({data:{set:{kind:"push",pair:"one",align:.4,keep:true,wait:.04,random:true,pace:50},begin:1}});hear({data:{pull:{which:0,f:[.004,0]}}});hear({data:{play:true}});
 for(let i=0;i<20000&&last().t<12;i++){hear({data:{seen:true}});due.shift()?.()}
 const {t,tracks:[q]}=last();expect(t).toBeGreaterThanOrEqual(12);expect(Math.abs(q!.path.length*.04/t-1)).toBeLessThan(.12);chance.mockRestore()
},60000);

test("a jump takes a charge as far past the balance as it was short of it",()=>{
 const world=new FlatWorld({length:4}),c={x:.3,y:-.2,align:.4};world.charges=[c];world.begin();
 expect(world.leap()[0]!.every(v=>Math.abs(v)<1e-6)).toBe(true);
 world.leap([[.002,.001]]);const before=world.tug()[0]!,at=[c.x,c.y],[dx,dy]=world.leap()[0] as [number,number],after=world.tug()[0]!;
 expect(dx*before[1]!-dy*before[0]!).toBeCloseTo(0,9);expect([c.x-at[0]!,c.y-at[1]!]).toEqual([expect.closeTo(dx,12),expect.closeTo(dy,12)]);
 expect(Math.abs((after[0]!*before[0]!+after[1]!*before[1]!)/(before[0]!**2+before[1]!**2)+1)).toBeLessThan(.02);
 world.leap([],false);const left=world.tug()[0]!;expect(Math.hypot(left[0]!,left[1]!)).toBeLessThan(.02*Math.hypot(before[0]!,before[1]!))
});

test("two opposite charges let go from rest meet when they do in the careful run",()=>{
 const world=new FlatWorld({length:4}),charges=[{x:-.4,y:0,align:.4},{x:.4,y:0,align:-.4}];world.charges=charges;world.begin();const grip=world.tug();
 while(world.time<2&&world.charges.length){world.advance();const fade=world.time<.5?(1+Math.cos(2*Math.PI*world.time))/2:0;world.leap(grip.map(q=>[-fade*q[0]!,-fade*q[1]!]));expect(charges[0]!.x+charges[1]!.x).toBeCloseTo(0,6);world.meetUp()}
 expect(world.charges).toHaveLength(0);expect(Math.abs(world.time-pushed.met)).toBeLessThan(.06);expect(world.events.map(e=>e.kind)).toEqual(["cancel"])
});
