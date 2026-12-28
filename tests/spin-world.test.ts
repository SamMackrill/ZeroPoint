import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {SpinWorld as Solver} from "../sim/williamson_fleming/spin_world.js";

interface Pairs{weight?:number;charge?:number;start?:number;kind?:string;near?:number;back?:boolean;many?:number;seed?:number}
interface Swarm{time:number;step:number;many:number;x:Float64Array;spin:Float64Array;push:Float64Array[];advance(steps?:number):void;size(m:number):number;sizes():number[];mean():number}
interface World{Swarm:{new(options?:Pairs):Swarm};drag(w:number,charge?:number,near?:number):number;should(p?:Pairs):number|null;often(j:number,p?:Pairs):number;lasts(p?:Pairs):number;SHARE:number;WARM:number;LENGTH:number}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Swarm,drag,should,often,lasts,SHARE,WARM,LENGTH}=Solver as unknown as World;
const data=JSON.parse(readFileSync(new URL("../sim/williamson_fleming/output/spin.json",import.meta.url),"utf8")) as {sums:Record<string,number|null>};
/** The average spin between two times */
const settled=(p:Pairs,from=150,to=400)=>{const s=new Swarm(p),n=Math.round(5/s.step);let sum=0,k=0;while(s.time<to-1e-6){s.advance(n);if(s.time>from){sum+=s.mean();k++}}return sum/k};

test("pairs in the aether's light settle at the same spin, whatever they are like and however they start",()=>{
 for(const p of [{},{weight:.5},{charge:2},{near:4},{start:3}])expect(Math.abs(settled({...p,many:200})-1),JSON.stringify(p)).toBeLessThan(.1)
},60_000);
test("in warm light pairs that are easy to turn get less spin, and matter that only takes leaves hardly any",()=>{
 expect(Math.abs(settled({kind:"warm",weight:.5,many:200})-Math.SQRT1_2)).toBeLessThan(.07);expect(settled({near:4,back:false})).toBeLessThan(.35)
},60_000);
test("the sums are those of the archive",()=>{
 for(const [name,p] of [["usual",{}],["weight/2",{weight:2}],["warm/0.5",{kind:"warm",weight:.5}],["warm/2",{kind:"warm",weight:2}],["near",{near:4}],["near/takes",{near:4,back:false}],["dark",{kind:"dark"}]] as const){const a=should(p),b=data.sums[name]!;if(b===null)expect(a).toBeNull();else expect(a).toBeCloseTo(b,3)}
 for(const p of [{},{kind:"warm",weight:.5}]){let all=0,mean=0;for(let j=.005;j<12;j+=.01){all+=.01*often(j,p);mean+=.01*j*often(j,p)}expect(all).toBeCloseTo(1,3);expect(mean).toBeCloseTo(should(p)!,3)}
});
test("the push is as strong at each pitch as what a pair gives off there",()=>{
 for(const [p,more] of [[{},()=>1],[{kind:"warm"},(w:number)=>2*WARM/w]] as const){
  const s=new Swarm({...p,many:1});
  for(const k of [300,1500,4000]){let got=0,want=0;for(let i=k;i<k+12;i++){const w=2*Math.PI*i/LENGTH/s.step;want+=drag(w)*more(w)*8;for(const q of s.push){let a=0,b=0;for(let t=0;t<LENGTH;t++){const f=2*Math.PI*((i*t)%LENGTH)/LENGTH;a+=q[t]!*Math.cos(f);b+=q[t]!*Math.sin(f)}got+=(a*a+b*b)*s.step/LENGTH}}expect(Math.abs(got/want-1)).toBeLessThan(.35)}
 }
},60_000);
test("a pair in the dark slows as its drag says, stays as long, and turns about an axis across itself",()=>{
 const s=new Swarm({kind:"dark",start:2,many:3});let j=2;for(let t=0;t<40;t+=.01)j-=.01*drag(j*2*Math.PI);s.advance(3200);expect(s.time).toBeCloseTo(40,9);
 for(let m=0;m<3;m++){expect(Math.abs(s.size(m)/j-1)).toBeLessThan(.01);const x=[0,1,2].map(k=>s.x[3*m+k]!),a=[0,1,2].map(k=>s.spin[3*m+k]!);expect(Math.hypot(...x)).toBeCloseTo(1,6);expect(x.reduce((q,v,k)=>q+v*a[k]!,0)).toBeCloseTo(0,6)}
 expect(drag(2*Math.PI)).toBeCloseTo(SHARE*2*Math.PI*Math.exp(-1/16),9)
});
test("pairs that have all but stopped are no trouble, and pairs at rest in the dark stay so",()=>{
 for(const start of [0,3]){const s=new Swarm({kind:"dark",weight:.5,charge:2,near:4,start,many:4});s.advance(Math.round(400/s.step));expect([...s.spin,...s.x].every(Number.isFinite)).toBe(true);expect(s.mean()).toBeLessThan(1e-9)}
},60_000);
test("harder to turn means slower to settle, and more charge quicker",()=>{
 expect(lasts({weight:2})/lasts()).toBeGreaterThan(7);expect(lasts()/lasts({charge:2})).toBeCloseTo(4,9);
 const s=new Swarm({kind:"dark",start:1,many:2}),t=.1*lasts();s.advance(Math.round(t/s.step));expect(Math.abs((1-s.mean())/.1-1)).toBeLessThan(.15)
});
test("the same seed gives the same pairs",()=>{
 const [a,b,c]=[5,5,6].map(seed=>{const s=new Swarm({seed,many:4});s.advance(200);return [...s.spin]});expect(a).toEqual(b);expect(a).not.toEqual(c)
});
