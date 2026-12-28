import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {DragWorld as Solver} from "../sim/williamson_fleming/drag_world.js";

interface Swarm{time:number;many:number;eta:Float64Array;x:Float64Array;q:Float64Array;u:Float64Array;advance(steps?:number):void;speed(m:number):number;quarters():number[];half():number;middle():number;round(m:number):number[][]}
interface World{Swarm:{new(options?:{power?:number;v?:number;many?:number;waves?:number;high?:number;seed?:number}):Swarm};rate(power:number,v:number,high?:number):number;meets(power:number,v:number,way:number,high?:number):number;STEP:number;OWN:number}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Swarm,rate,meets,STEP,OWN}=Solver as unknown as World;
const data=JSON.parse(readFileSync(new URL("../sim/williamson_fleming/output/drag.json",import.meta.url),"utf8")) as {runs:Record<string,number[][]&number[]>};
const mean=(q:ArrayLike<number>)=>Array.from(q).reduce((s,x)=>s+x,0)/q.length;

test("the brake is what the archive's sum says",()=>{
 for(const [name,power,high] of [["0",0,5],["1",1,5],["2",2,5],["cut",1,2]] as const)for(const v of [.3,.75]){const [go,,,sum]=data.runs[`brake/${name}/${v}`] as number[];expect(Math.abs(rate(power,go!,high)-sum!)).toBeLessThan(5e-5)}
 // Next to the front, what is left out is high in the atom's own pitch, so the sum has to go far enough up.
 for(const [high,left] of [[5,.325],[10,.144],[20,.069]] as const)expect(-1000*rate(1,.6,high)).toBeCloseTo(left,2)
});
test("a few swarms go as the archive's do: warm light slows them, and the aether's own doesn't",()=>{
 for(const power of [0,1]){
  const end=(data.runs["race/"+power] as number[][]).find(r=>r[0]===40)!,eta=[1,2,3,4].flatMap(seed=>{const s=new Swarm({power,seed});s.advance(1000);expect(s.time).toBeCloseTo(40,9);return [...s.eta]});
  expect(Math.abs(Math.tanh(mean(eta))-end[1]!)).toBeLessThan(.04)
 }
},60_000);
test("the aether's own light is as strong from every side at any speed, and warm light is stronger from ahead",()=>{
 for(const v of [0,.4,.8])for(const way of [0,1,2,3])expect(meets(1,v,way,99)).toBeCloseTo(1,12);
 expect(meets(0,.6,0)).toBeCloseTo(2,12);expect(meets(0,.6,Math.PI)).toBeCloseTo(.5,12);expect(meets(2,.6,0)).toBeCloseTo(.5,12);expect(meets(1,.6,Math.PI,1.9)).toBe(0)
});
test("the light round an atom adds up to the light at the atom, and all goes at light speed for it too",()=>{
 const s=new Swarm({v:.6});s.advance(50);const all=s.round(7);expect(all.reduce((t,[,,a,p])=>t+a!*Math.cos(p!),0)).toBeCloseTo(s.u[7]!,9);
 // By the atom's own rulers a wave from straight ahead is squeezed. Its pitch by the atom's clock is as much higher.
 const w=Math.max(...all.map(([x,y])=>Math.hypot(x!,y!)));expect(w/OWN).toBeGreaterThan(5)
});
test("the same seed gives the same race",()=>{
 const [a,b,c]=[3,3,4].map(seed=>{const s=new Swarm({seed,many:5});s.advance(60);return [...s.eta]});expect(a).toEqual(b);expect(a).not.toEqual(c);expect(STEP).toBe(.04)
});
test("the quarters are speeds in order, with the middle atom between",()=>{
 const s=new Swarm({v:.3,many:31});s.advance(100);const [a,b,c]=s.quarters() as [number,number,number],all=[...s.eta].map(Math.tanh).sort((p,q)=>p-q);expect(a<b&&b<c).toBe(true);expect(b).toBeCloseTo(all[15]!,12)
});
test("half of the atoms go slower than the speed it gives, whichever way they go, and the middle of an even swarm is between two atoms",()=>{
 const s=new Swarm({v:0,many:40});s.advance(300);const h=s.half(),m=s.middle();
 expect([...s.eta].filter(e=>Math.abs(Math.tanh(e))<h)).toHaveLength(20);expect([...s.x].filter(x=>x<m)).toHaveLength(20);expect(s.eta.some(e=>e<0)&&s.eta.some(e=>e>0)).toBe(true)
});
