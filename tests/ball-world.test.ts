import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {BallWorld as Solver} from "../sim/williamson_fleming/ball_world.js";

type Charge={x:number;y:number;align:number};
interface World{h:number;step:number;time:number;broke:number|null;charges:Charge[];events:{t:number;kind:string}[];
 begin():void;advance():boolean;leap(outside?:number[][],keep?:boolean):number[][];tug():number[][];strength(c:Charge):number;roll(across:number):void;meetUp():void;energy():number;slice():Float32Array[]}
// The solver is plain JavaScript, so say here what the tests use of it.
const BallWorld=Solver as unknown as new(options?:{cells?:number;out?:number;long?:number;step?:number;slow?:number;damp?:number})=>World;
type Run={still:number;foretold:number;speed:number;late:number;top:number};
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/push3d.json","utf8")) as {ours:{align:number;push:number};pushes:[number,string][];slowed:[number,[number,string][]][];runs:Record<string,Run>;law:Record<string,number[]>&{gaps:number[]};
 two:Record<string,number[][]>;met:number};

/** Pushes one charge for 4 T₀, `x` as hard as would do for light speed if speed just grew evenly, and gives where it was every 0.2 T₀. */
function push(x:number,foretold:number,{align=.4,slow=0,until=20,wait=1,keep=true}={}){
 const world=new BallWorld({slow}),f=x*foretold/data.ours.push,at=[0];let gone=0;world.charges=[{x:0,y:0,align}];world.begin();
 for(let k=1;k<=Math.round(until/world.step);k++){
  if(!world.advance())break;
  if(k%wait===0)world.leap([[k*world.step<=data.ours.push+1e-9?f:0,0]],keep);
  const c=world.charges[0]!,by=Math.round(c.x/world.h);if(Math.abs(by)>=3){world.roll(by);gone+=by*world.h}
  if(k%10===0)at.push(world.charges[0]!.x+gone)}
 const speed=(a:number,b:number)=>(at[b*5]!-at[a*5]!)/(b-a);
 return {world,after:speed(4,6),late:speed(until-4,until),top:Math.max(...at.slice(1).map((v,i)=>(v-at[i]!)/.2))}
}

// The slow solver in Python and the quick one in the browser lay out their grids alike but step through time in different ways.
test.each([[.08,"base"],[1.31,"aim/1.31"],[3.27,"aim/3.27"]] as const)("a pushed ball of charge goes as in the careful run: %d",(x,name)=>{
 const run=data.runs[name]!,{world,after,late,top}=push(x,run.foretold);
 expect(world.broke).toBeNull();
 expect(Math.abs(after/run.speed-1)).toBeLessThan(.01);
 expect(Math.abs(late/run.late-1)).toBeLessThan(.01);
 expect(Math.abs(top/run.top-1)).toBeLessThan(.01);
},60_000);

test.each([[.8,.2,20],[.4,1.31,10],[.6,.5,10]] as const)("and so does one that slows light, which lines up %d of the pairs",(align,x,until)=>{
 const foretold=data.runs[`slowed/${align}`]!.foretold,run=data.runs[`slowed/${align}/${x}`]!,{world,after,late}=push(x,foretold,{align,slow:1,until:until>10?10:until});
 expect(world.broke).toBeNull();
 expect(Math.abs(after/run.speed-1)).toBeLessThan(.01);
 expect(Math.abs(late/run.late-1)).toBeLessThan(.02);
},60_000);

test("a strong charge that slows light breaks the pairs once it goes too fast",()=>{
 const {world}=push(.15,data.runs["slowed/0.9"]!.foretold,{align:.9,slow:1,until:6});
 expect(world.broke).not.toBeNull();
 expect(world.broke!).toBeGreaterThan(2.5);
},60_000);

test("it coasts for a long time if it slows light, without the jumps making it ring",()=>{
 // A jump that keeps the energy lands as far beyond the place of least energy as it began short of it, so any slip in the energy grows
 const {world,late}=push(.65,data.runs["slowed/0.4"]!.foretold,{slow:1,until:50});
 expect(world.broke).toBeNull();
 expect(late).toBeGreaterThan(.4);
 expect(late).toBeLessThan(.55);
},120_000);

test("long waits between jumps, or jumps that lose energy, stop it",()=>{
 const m=data.runs.base!.foretold;
 expect(push(.08,m,{wait:20}).late/data.runs["keep/0.4"]!.late).toBeCloseTo(1,1);
 expect(Math.abs(push(.08,m,{wait:25}).late)).toBeLessThan(.001);
 expect(Math.abs(push(.08,m,{keep:false}).late)).toBeLessThan(.001);
},120_000);

test("a charge left alone stays put, and keeps its energy",()=>{
 const world=new BallWorld();world.charges=[{x:.01,y:0,align:.4}];world.begin();const first=world.energy();
 expect(Math.abs(first/data.runs.base!.still-1)).toBeLessThan(1e-4);
 for(let k=0;k<200;k++){world.advance();world.leap()}
 expect(world.charges[0]!.x).toBeCloseTo(.01,6);
 expect(Math.abs(world.energy()/first-1)).toBeLessThan(1e-6);
},60_000);

test("two charges pull on each other as the careful runs say",()=>{
 for(const [kind,other] of [["unlike",-.4],["alike",.4]] as const)for(const gap of [.3,.8]){
  const world=new BallWorld({out:4,long:8});world.charges=[{x:-gap/2,y:0,align:.4},{x:gap/2,y:0,align:other}];world.begin();
  const [[left],[right]]=world.tug() as [[number],[number]],one=world.strength(world.charges[0]!),law=one*one/(4*Math.PI*gap*gap);
  expect(Math.abs(left+right)).toBeLessThan(1e-6*law);
  expect(Math.abs(left)/law).toBeCloseTo(data.law[kind]![data.law.gaps.indexOf(gap)]!,2);
  expect(Math.sign(left)).toBe(kind==="unlike"?1:-1)}
},60_000);

test("two opposite charges fall together and cancel, as in the careful run",()=>{
 const world=new BallWorld({step:.01,out:3,long:8});world.charges=[{x:-.4,y:0,align:.4},{x:.4,y:0,align:-.4}];world.begin();
 const grip=world.tug();
 for(let k=1;k<=200&&world.charges.length;k++){
  world.advance();const t=world.time,fade=t<.5?(1+Math.cos(2*Math.PI*t))/2:0;world.leap(grip.map(g=>[-fade*g[0]!,0]));world.meetUp();
  if(k===80){const [,a,b]=data.two.unlike!.find(q=>Math.abs(q[0]!-.8)<1e-6)!;expect(Math.abs(world.charges[0]!.x-a!)).toBeLessThan(.01);expect(Math.abs(world.charges[1]!.x-b!)).toBeLessThan(.01)}}
 expect(world.events.map(e=>e.kind)).toEqual(["cancel"]);
 expect(Math.abs(world.time-data.met)).toBeLessThan(.03);
},60_000);

test("a slice shows the pairs pointing at the charge, and no magnetic field at rest",()=>{
 const world=new BallWorld();world.charges=[{x:0,y:0,align:.4}];world.begin();const [x,y,B]=world.slice() as [Float32Array,Float32Array,Float32Array],at=(i:number,j:number)=>(32+i)*64+32+j;
 expect(x[at(3,0)]!).toBeGreaterThan(.2);
 expect(x[at(-3,0)]!).toBeCloseTo(-x[at(3,0)]!,5);
 expect(Math.abs(y[at(0,3)]!/x[at(3,0)]!-1)).toBeLessThan(.02);
 expect(y[at(0,-3)]!).toBeCloseTo(-y[at(0,3)]!,6);
 expect(Math.max(...B.map(Math.abs))).toBeLessThan(1e-9);
});

test("a grid of 128 cells can be started too",()=>{
 const world=new BallWorld({cells:128});world.charges=[{x:0,y:0,align:.4}];world.begin();
 expect(world.broke).toBeNull();
 expect(world.energy()).toBeGreaterThan(0);
},60_000);
