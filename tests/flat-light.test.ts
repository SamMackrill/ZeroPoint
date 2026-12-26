import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {FlatWorld as Solver} from "../sim/williamson_fleming/flat_light.js";

type Charge={x:number;y:number;align:number};
type Part={re:Float64Array;im:Float64Array};
interface World{n:number;step:number;time:number;broke:number|null;charges:Charge[];rho:Part;px:Float64Array;
 setCharge(out:Part,charges:Charge[]):void;see():void;shine(light:object):void;advance(move?:(c:Charge)=>number[]):boolean;
 jump(c:Charge,cells:number,late:number|null,f:number):void;measure(radius?:number):{near:number[];all:number;own:number;most:number}}
// The solver is plain JavaScript, so say here what the tests use of it.
const FlatWorld=Solver as unknown as new(options:{length:number;step?:number})=>World;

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
