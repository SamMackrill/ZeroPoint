import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {AtomWorld as Solver} from "../sim/williamson_fleming/atom_world.js";

interface World{n:number;time:number;far:number;x:number;y:number;z:number;stiff:number;inertia:number;solved:boolean;spare:number|null;
 a:Float64Array;loud:Float64Array;across:Float64Array[];kx:Float64Array;ky:Float64Array;kz:Float64Array;
 advance():void;put(x:number,y?:number,z?:number,thrown?:number):void;light(q:number):void;pick(short:number):void;every(step:number):void;hold(r:number):number;roundSpeed(r:number):number;energy():number;still(x:number,y:number,z:number):number[];
 quantumCloud():{step:number;chance:Float64Array;mean:number}}
// The solver is plain JavaScript, so say here what the tests use of it.
const AtomWorld=Solver as unknown as new(options?:{nucleus?:number;quantum?:number;any?:boolean;box?:number;short?:number;loss?:number;step?:number;finest?:number;random?:()=>number})=>World;
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/atom.json","utf8")) as {ours:{quantum:number;nucleus:number};inertia:number;amounts:number[];quantum:number[];runs:Record<string,{mean:number;quantum:number}>;track:number[][]};

/** The same numbers every time */
function dice(seed:number){return ()=>{seed=(seed+0x6D2B79F5)|0;let t=Math.imul(seed^seed>>>15,seed|1);t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296}}

test("the waves lie across their own direction, and the electron's inertia is that of the careful runs",()=>{
 const w=new AtomWorld();expect(w.inertia).toBeCloseTo(data.inertia,3);
 for(let o=0;o<w.n;o+=97){const k=[w.kx[o]!,w.ky[o]!,w.kz[o]!],e=w.across.map(q=>q[o]!),f=w.across.map(q=>q[o+w.n]!),dot=(p:number[],q:number[])=>p.reduce((s,v,i)=>s+v*q[i]!,0);
  for(const [p,q,v] of [[k,e,0],[k,f,0],[e,f,0],[e,e,1],[f,f,1]] as const)expect(dot([...p],[...q])).toBeCloseTo(v,9)}
});
test("the nucleus pulls by the inverse-square law outside the blur, and like a spring inside",()=>{
 const w=new AtomWorld();for(const r of [1,1.5])expect(w.hold(r)*r*4*Math.PI*r*r/data.ours.nucleus).toBeCloseTo(1,5);
 expect(w.hold(0)).toBeCloseTo(.125/(4*Math.PI*6*Math.sqrt(Math.PI)*.12**3),6);expect(w.hold(.1201)/w.hold(.1199)).toBeCloseTo(1-.0002*2*.6*.12/.24**2,3);
 w.put(0,0,3);for(const r of [.8,1.2])expect(-w.still(r,0,0)[0]!*4*Math.PI*r*r).toBeCloseTo(data.ours.nucleus-r*r*r/(r*r+9)**1.5,3)
});
test("the electron's jumps keep the energy, with random light about",()=>{
 for(const any of [false,true]){const w=new AtomWorld({quantum:.002,loss:0,any,random:dice(3)}),start=w.energy();for(let i=0;i<600;i++){w.advance();expect(w.solved).toBe(true)}
  // The electron's own share of it is about .009.
  expect(w.far).toBeGreaterThan(0);expect(Math.abs(w.energy()-start)).toBeLessThan(2e-4)}
});
test("thrown round the nucleus with no random light, it falls in just as in the careful run",()=>{
 const w=new AtomWorld(),path=data.track;expect(w.roundSpeed(.6)).toBeCloseTo(.268,2);w.put(.6,0,0,.268);        // as it was thrown there
 for(let i=1;i<=1500;i++){w.advance();if(i%10===0&&i<=900){const [,x,y,z]=path[i/10]!;expect(Math.hypot(w.x-x!,w.y-y!,w.z-z!)).toBeLessThan(1e-3)}}
 expect(w.far).toBeLessThan(.1);expect(Math.abs(w.z)).toBeLessThan(1e-4)
});
test("it can be told to jump more or less often as it goes, and falls in the same way if that is often enough",()=>{
 const fall=(step:number)=>{const w=new AtomWorld();w.put(.6,0,0,.268);w.every(step);while(w.time<10-step/2)w.advance();expect(w.time).toBeCloseTo(10,6);return [w.x,w.y] as const},a=fall(.02),b=fall(.005);
 expect(Math.hypot(a[0]-b[0],a[1]-b[1])).toBeLessThan(.02);
 const w=new AtomWorld({quantum:.002,random:dice(4)});for(const step of [.02,.5,.005]){w.every(step);for(let i=0;i<40;i++){w.advance();expect(w.solved).toBe(true)}}expect(w.far).toBeLessThan(1)
});
test("quantum mechanics gives the same cloud as in the careful runs",()=>{
 const w=new AtomWorld();data.amounts.forEach((q,i)=>{w.light(q);const cloud=w.quantumCloud();expect(cloud.mean/data.quantum[i]!).toBeCloseTo(1,2);expect(cloud.chance.reduce((s,v)=>s+v,0)).toBeCloseTo(1,6)})
});
test("random light holds it up in a cloud of the right size, under both rules",()=>{
 for(const any of [false,true]){let sum=0,count=0;for(const seed of [1,2,3]){const w=new AtomWorld({quantum:data.ours.quantum,any,random:dice(seed)});for(let i=0;i<6000;i++){w.advance();if(i>1000&&i%5===0){sum+=w.far;count++}}}
  expect(Math.abs(sum/count/data.runs[`${any?"any":"pull"}/light/${data.ours.quantum}`]!.mean-1)).toBeLessThan(.15)}
},60_000);
test("turning the random light down lets it sink",()=>{
 const w=new AtomWorld({quantum:.004,random:dice(5)});for(let i=0;i<500;i++)w.advance();w.light(0);let late=0;for(let i=0;i<6000;i++){w.advance();if(i>=5000)late=Math.max(late,w.far)}expect(late).toBeLessThan(.02)
});
