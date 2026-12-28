import {expect,test} from "vitest";
import {PassingWorld as Solver} from "../sim/williamson_fleming/passing_world.js";

type Point=[number,number];
interface Well{at:Point;moved:number;time:number;heavy:number;now:Float32Array;feel(x:number,y:number):{slow:number;pull:Point};was(x:number,y:number):Point;advance(to?:Point):void;follow():void}
interface World{STEP:number;Well:{new(options?:{size?:number[];heavy?:number;at?:Point;path?:(t:number)=>Point;rule?:string;reach?:number;settled?:boolean}):Well};towards(heavy:number,from:Point,to:Point):Point}
// The solver is plain JavaScript, so say here what the tests use of it.
const {STEP,Well,towards}=Solver as unknown as World;
const run=(w:Well,time:number,speed=0)=>{const end=w.time+time;while(w.time<end){w.advance([w.at[0]+speed*STEP,0]);w.follow()}return w};
const crosses=(w:Well,r:number)=>{const f=w.feel(w.at[0],r).pull;return -f[0]/f[1]*r};

test("a star that stays put keeps a dent that goes down as 1/distance",()=>{
 const w=run(new Well({heavy:1}),60);for(const r of [8,12,20,28]){expect(w.feel(r,0).slow*r).toBeCloseTo(1,1);expect(Math.abs(w.feel(r,0).slow*r-1)).toBeLessThan(.01);expect(Math.abs(-w.feel(0,r).pull[1]*r*r-1)).toBeLessThan(.03)}
});
test("a star that appears is felt as soon as light gets there, and no sooner",()=>{
 const w=run(new Well({heavy:1,settled:false}),20);expect(w.feel(12,0).slow*12).toBeGreaterThan(.95);expect(Math.abs(w.feel(27,0).slow)*27).toBeLessThan(.01);
});
test("taken away, it is still felt further out",()=>{
 const w=new Well({heavy:1});w.heavy=0;run(w,20);expect(Math.abs(w.feel(10,0).slow)*10).toBeLessThan(.05);expect(w.feel(28,0).slow*28).toBeGreaterThan(.95);
});
test("the pull points to where a moving star is, not to where it was",()=>{
 for(const v of [.1,.3,-.3]){const w=run(new Well({heavy:1,path:t=>[v*t,0]}),60,v);expect(w.at[0]+w.moved).toBeCloseTo(v*w.time,6);for(const r of [10,20]){expect(Math.abs(crosses(w,r))).toBeLessThan(.12);expect(w.was(w.at[0],r)[0]-w.at[0]).toBeCloseTo(-v*r/Math.sqrt(1-v*v),2)}}
});
test("when it stops, the pull goes on to where it would have been until the news comes",()=>{
 const w=run(new Well({heavy:1,path:t=>[.3*t,0]}),30,.3);run(w,12);expect(crosses(w,24)).toBeGreaterThan(3.3);expect(Math.abs(crosses(w,6))).toBeLessThan(.1);run(w,30);expect(Math.abs(crosses(w,24))).toBeLessThan(.25);
});
test("with averages alone the news creeps, and the dent trails behind",()=>{
 const w=run(new Well({heavy:1,rule:"average",settled:false}),60);expect(w.feel(12,0).slow*12).toBeLessThan(.2);const m=run(new Well({heavy:1,rule:"average"}),200,.05);expect(crosses(m,16)).toBeLessThan(-3);
});
test("forgetting makes the reach finite",()=>{
 const w=run(new Well({heavy:1,reach:10}),60);for(const r of [8,16,24])expect(Math.abs(w.feel(r,0).slow*r*Math.exp(r/10)-1)).toBeLessThan(.06);
});
test("a star never pulls itself, wherever it is on the grid",()=>{
 for(const at of [[0,0],[.3,.1],[.45,-.2]] as Point[]){const w=run(new Well({heavy:1,at,size:[40,40,20]}),20);const f=w.feel(...w.at).pull;expect(Math.hypot(...f)).toBeLessThan(2e-5)}
});
test("two stars drawn to slow pairs keep going round, and to where the other was they fly apart",()=>{
 const a=10,v=.15,heavy=4*a*v*v,way=(s:number,t:number):Point=>[s*a*Math.cos(v/a*t),s*a*Math.sin(v/a*t)],size=[72,72,26];
 const w=[1,-1].map(s=>new Well({size,heavy,path:t=>way(s,t)})),at=w.map(q=>[...q.at] as Point),pulls=()=>at.map(p=>w.reduce((s,q)=>{const f=q.feel(...p).pull;return [s[0]+f[0],s[1]+f[1]] as Point},[0,0] as Point));
 let f=pulls();const speed=at.map((p,k)=>{const r=Math.hypot(...p),s=Math.sqrt(-(f[k]![0]*p[0]+f[k]![1]*p[1]));return [-p[1]/r*s,p[0]/r*s] as Point});const gaps:number[]=[];
 for(let n=0;n<1800;n++){for(const k of [0,1])for(const c of [0,1] as const){speed[k]![c]+=f[k]![c]*STEP/2;at[k]![c]+=speed[k]![c]*STEP}w.forEach((q,k)=>q.advance(at[k]));f=pulls();for(const k of [0,1])for(const c of [0,1] as const)speed[k]![c]+=f[k]![c]*STEP/2;gaps.push(Math.hypot(at[0]![0]-at[1]![0],at[0]![1]-at[1]![1]))}
 expect(Math.max(...gaps)).toBeLessThan(20.6);expect(gaps.at(-1)!).toBeLessThan(20);expect(gaps.at(-1)!).toBeGreaterThan(18.5);
},60_000);
test("Newton’s pull towards a place",()=>{const [x,y]=towards(2,[3,4],[0,0]);expect(Math.hypot(x,y)).toBeCloseTo(2/25,12);expect(x/y).toBeCloseTo(.75,12);expect(x).toBeLessThan(0)});
