import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {HedgehogWorld as Solver} from "../sim/williamson_fleming/hedgehog_world.js";

interface Charge{q:number;x:number[];v:number[]}
interface World{size:number[];half:number[];dt:number;time:number;count:number;sites:number;charges:Charge[];gone:Charge[];hands:number[][];p:Float32Array;fill(charges:{q:number;x:number[]}[],seed?:number):World;fan(apart:number):World;light(strong:number,x:number,way?:number,shape?:{wave?:number;long?:number;wide?:number}):World;shake(much:number,seed?:number):World;settle(time?:number,after?:number):World;step():void;run(t:number):World;through(i:number,c:number):number;turning(i:number,a:number):number;field(x:number[]):number[];find():Charge[];energy():number}
// The solver is plain JavaScript, so say here what the tests use of it.
const {World,TAU}=Solver as unknown as {World:{new(p?:{size?:number[];m?:number;wheels?:boolean}):World};TAU:number};
const runs=JSON.parse(readFileSync("sim/williamson_fleming/output/hedgehog.json","utf8")) as {drop:[[number,number],number][];alone:{m:number;at:number[];field:number[]};led:[number,[number,number,number][]][]};
const apart=(s:World)=>Math.hypot(...s.charges[0]!.x.map((v,a)=>v-s.charges[1]!.x[a]!));

test("pairs that all agree stay so, with wheels or without",()=>{for(const wheels of [true,false]){const s=new World({size:[20,18,16],wheels}).run(7);expect(s.charges).toEqual([]);expect(s.energy()).toBeCloseTo(0,9)}});
test("a charge at rest stays, is whole, and has the field that it had in the runs",()=>{
 for(const q of [1,-1]){
  const s=new World({size:[36,36,36]}).fill([{q,x:[0,0,0]}]).settle(20,14);expect(s.charges.map(c=>c.q)).toEqual([q]);expect(Math.hypot(...s.charges[0]!.x)).toBeLessThan(.3);
  for(const r of [5,7,9])for(const a of [0,1,2]){const at=[0,0,0];at[a]=r;const f=s.field(at);expect(f[a]!*q*r*r).toBeCloseTo(1,1);expect(Math.abs(f[(a+1)%3]!)*r*r).toBeLessThan(.03)}
  // The runs give it on a line through the squares, in units of the middle of a charge
  const {m,at,field}=runs.alone;for(const i of [4,8,12]){const x=at[i]!/m;expect(s.field([x,0,0])[0]!*q/m/m/field[i]!).toBeCloseTo(1,1)}
 }
},60_000);
test("the field at the middle of a square is the field through it",()=>{
 const s=new World({size:[24,22,20]}).fill([{q:1,x:[-3,0,0]},{q:-1,x:[3,1,0]}]).run(3.5),[,ny,nz]=s.size as [number,number,number],i=(8*ny+13)*nz+6,x=[8,13,6].map((v,a)=>v-s.half[a]!);
 for(let c=0;c<3;c++)expect(s.field(x.map((v,a)=>v+(a===c?0:.5)))[c]).toBeCloseTo(s.through(i,c),6)
});
test("a plus and a minus meet when they did in the runs, and without wheels far sooner",()=>{
 for(const [[d,wheels],time] of runs.drop.slice(0,2)){
  const s=new World({size:wheels?[52,30,30]:[44,36,36],wheels:!!wheels});if(wheels)s.fill([{q:1,x:[-d/2,0,0]},{q:-1,x:[d/2,0,0]}]).settle(28);else s.fan(d);
  while(s.charges.length&&s.time<60)s.run(1.4);expect(s.charges).toEqual([]);expect(Math.abs(s.time-time)).toBeLessThan(wheels?5:2)
 }
},60_000);
test("two alike push each other apart",()=>{const s=new World().fill([{q:1,x:[-5,0,0]},{q:1,x:[5,0,0]}]).settle(20),d=apart(s);s.run(14);expect(s.charges.length).toBe(2);expect(apart(s)).toBeGreaterThan(d+1)},60_000);
test("wheels round the way of a charge turn as its magnetic field says, and the other way for a minus",()=>{
 for(const q of [1,-1]){
  const R=6,s=new World({size:[50,29,29]}).fill([{q,x:[-15,0,0]}]).settle(28),[nx,ny,nz]=s.size as [number,number,number],i=nx/2-1,m=(ny-1)/2,at=(y:number,z:number)=>(i*ny+y+m)*nz+z+m,plane=i-s.half[0]!;let turned=0,x=-15;
  while(x<12){
   const v=.3*Math.min(1,s.time/20);x+=s.dt*v;s.hands=[[x,0,0]];s.step();
   for(let k=-R;k<R;k++)turned+=s.dt/TAU*(s.turning(at(k,-R),1)+s.turning(at(R,k),2)-s.turning(at(k,R),1)-s.turning(at(-R,k),2))
  }
  // Seen from the charge, the ring fills this much of the sky. In all, the wheels turn by how much that has changed.
  const sky=(d:number)=>4*Math.atan(R*R/(d*Math.sqrt(d*d+2*R*R)));
  expect(turned*TAU/q/(2*TAU-sky((x-plane)/Math.sqrt(1-.09))-sky(15+plane))).toBeCloseTo(1,1)
 }
},120_000);
test("two strong beams of light make charges, and one alone or two weak ones make none",()=>{
 const beams=(e:number,both:boolean)=>{const s=new World({size:[60,28,28]}).light(e,-15,1,{wide:8});if(both)s.light(e,15,-1,{wide:8});s.shake(.02,3);let plus=0,minus=0;while(s.time<30){s.run(1.4);plus=Math.max(plus,s.charges.filter(c=>c.q>0).length);minus=Math.max(minus,s.charges.filter(c=>c.q<0).length)}return [plus,minus]};
 const [plus,minus]=beams(.7,true) as [number,number];expect(plus).toBeGreaterThan(0);expect(Math.abs(plus-minus)).toBeLessThan(3);expect(beams(.8,false)).toEqual([0,0]);expect(beams(.3,true)).toEqual([0,0])
},120_000);
test("light by itself goes at light speed",()=>{
 // A beam without sides, followed along its middle until the edges could make themselves felt there. One with sides spreads, and gets along a little more slowly.
 const s=new World({size:[50,36,36]}).light(.1,-6,1,{wave:12,long:6,wide:1e6}),[nx,ny,nz]=s.size as [number,number,number],where=()=>{let a=0,b=0;for(let x=0;x<nx;x++){const w=s.turning((x*ny+ny/2)*nz+nz/2-1,2)**2;a+=w;b+=w*(x-s.half[0]!)}return b/a};
 const a=where();s.run(9.8);expect((where()-a)/s.time).toBeCloseTo(1,1)
},60_000);
