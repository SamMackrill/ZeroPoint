import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {NucleiWorld as Solver} from "../sim/williamson_fleming/nuclei_world.js";

interface Pairs{sites:number;h:number;time:number;bare:boolean;count:number;p:Float32Array;v:Float32Array;f:Float32Array;g:Float32Array;inner:Int32Array;by:Int32Array;bys:number;mark:Uint8Array;place(i:number):number[];tie(count?:number):Pairs;put(w:Pairs,how?:{at?:number[];turn?:number;about?:number[];mirror?:boolean;speed?:number}):Pairs;rest(steps:number):Pairs;still():Pairs;swing():Pairs;turned(rate:number):Pairs;shake(much:number,seed?:number):Pairs;energy():number;moving():number;spin():number;dense():Float32Array;near():void;field(go:boolean):number}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Pairs:World}=Solver as unknown as {Pairs:{new(p?:{wide?:number|number[];h?:number;hold?:number;bare?:boolean;soak?:number}):Pairs}};
const runs=JSON.parse(readFileSync("sim/williamson_fleming/output/nuclei.json","utf8")) as {rest:Record<string,{energy:number}>;set:{wide:Record<string,number>}};
const one=new World({wide:7.6}).tie(1).rest(180).still(),count=(s:Pairs)=>{s.dense();return s.count};
const spread=(s:Pairs)=>{const q=s.dense(),m=[0,0,0];let S=0;for(let i=0;i<s.sites;i++){const w=Math.abs(q[i]!);if(w<.02)continue;S+=w;s.place(i).forEach((x,c)=>{m[c]!+=w*x*x})}return m.map(v=>Math.sqrt(v/S))};

test("the push is how the energy changes",()=>{
 for(const bare of [false,true]){
  const s=new World({wide:5,bare}).tie(2);s.near();s.field(false);const was=Float64Array.from(s.p),way=new Float64Array(4*s.sites);let seed=1,says=0;const roll=()=>{seed=seed*16807%2147483647;return seed/2147483647-.5};
  for(const i of s.inner){const o=4*i,w=[roll(),roll(),roll(),roll()],d=w.reduce((a,v,c)=>a+v*was[o+c]!,0),b=s.mark[i]!&2;for(let c=0;c<4;c++){way[o+c]=w[c]!-d*was[o+c]!;says-=2*(s.f[o+c]!+(b?s.g[o+c]!:0))*way[o+c]!*s.h**3}}
  const at=(d:number)=>{for(const i of s.inner){const o=4*i,x=[0,1,2,3].map(c=>was[o+c]!+d*way[o+c]!),l=Math.hypot(...x);for(let c=0;c<4;c++)s.p[o+c]=x[c]!/l}return s.energy()*12*Math.PI**2};
  expect((at(.004)-at(-.004))/.008/says).toBeCloseTo(1,1)
 }
});
// What nuclei.py gives for the same knot
test("with and without a field, the energy is that of the runs",()=>{for(const [bare,energy] of [[false,3.35306],[true,2.35903]] as const)expect(new World({wide:4,h:.2,hold:.7,bare}).tie(1).energy()).toBeCloseTo(energy,4)});
test("the pairs on the edge of a spreading knot are worked out as exactly as the rest",()=>{
 // Turned like this, the part that needs the whole equation grows now and then. What the equation gives must keep every pair as long as it was.
 const s=new World({wide:6}).tie(1).rest(180).still().turned(.3) as Pairs&{old:number;drive():void};const inside=new Set(s.inner);let fresh:number[]=[],worst=0;do{for(let k=0;k<3;k++)s.swing();const had=s.bys;s.old=99;s.drive();fresh=[...s.by.slice(had,Math.max(had,s.bys))].filter(i=>inside.has(i))}while(!fresh.length&&s.time<4);expect(fresh.length).toBeGreaterThan(0);
 for(const i of fresh){const o=4*i;let a=0;for(let c=0;c<4;c++)a+=s.p[o+c]!*s.f[o+c]!+s.v[o+c]!**2;worst=Math.max(worst,Math.abs(a))}expect(worst).toBeLessThan(1e-9)
},60_000);
test("knots settle with the energy that they had in the runs",()=>{for(const n of [1,2,4,7])expect(new World({wide:runs.set.wide[n]!}).tie(n).rest(220).energy()/runs.rest[`0.2/${n}`]!.energy).toBeCloseTo(1,2)},120_000);
test("shaken, a cube comes back",()=>{const s=new World({wide:9.2}).tie(4).rest(150),e=s.energy();s.shake(.45,5);expect(s.energy()).toBeGreaterThan(1.15*e);s.rest(500);expect(s.energy()/e).toBeCloseTo(1,2);const x=spread(s);expect(Math.max(...x)/Math.min(...x)).toBeCloseTo(1,1)},120_000);
test("a knot that turns keeps its energy, its spin and itself",()=>{const s=new World({wide:8}).put(one).turned(.3),e=s.energy()+s.moving(),j=s.spin(),q=count(s);while(s.time<4)s.swing();expect((s.energy()+s.moving())/e).toBeCloseTo(1,3);expect(s.spin()/j).toBeCloseTo(1,2);expect(count(s)/q).toBeCloseTo(1,1)},60_000);
test("two knots that run at each other come out sideways if one is turned half round, and else go back",()=>{
 for(const [turn,sideways] of [[Math.PI,true],[0,false]] as const){const s=new World({wide:[11.6,10.4,7.2],soak:1.2}).put(one,{at:[-2.2,0,0],speed:.35}).put(one,{at:[2.2,0,0],turn,speed:-.35}),q=count(s);while(s.time<12)s.swing();const [x,y]=spread(s) as [number,number];if(sideways)expect(y).toBeGreaterThan(1.5*x);else expect(x).toBeGreaterThan(1.5*y);expect(count(s)/q).toBeCloseTo(1,1)}
},120_000);
test("a knot and its mirror image wipe each other out",()=>{const s=new World({wide:[9.6,8.4,8.4],soak:1.4}).put(one,{at:[-1.2,0,0],speed:.2}).put(one,{at:[1.2,0,0],mirror:true,speed:-.2}),both=()=>s.dense().reduce((a,v)=>a+Math.abs(v),0)*s.h**3,q=both();expect(count(s)).toBeCloseTo(0,2);while(s.time<6)s.swing();expect(both()/q).toBeLessThan(.15);expect(Number.isFinite(s.energy())).toBe(true)},120_000);
test("if a field costs nothing, a knot shrinks until it slips through",()=>{const s=new World({wide:7}).put(one);s.bare=true;while(s.time<1.5)s.swing();expect(Math.abs(count(s))).toBeLessThan(.15)},60_000);
