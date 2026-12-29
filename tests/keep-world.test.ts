import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {KeepWorld as Solver} from "../sim/williamson_fleming/keep_world.js";

interface Ring{sites:number;h:number;hold:number;time:number;p:Float32Array;v:Float32Array;f:Float32Array;soak:Float32Array;away:Float32Array;core:Int32Array;inner:Int32Array;edge:Int32Array;middle:number[];gone:number[];shifts:number;swing():Ring;drive():void;rest(steps:number):Ring;turned(rate:number,near?:number):Ring;spin(within?:number):number;whole():number;facing():number;charges():unknown[]}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Ring:World,NEAR}=Solver as unknown as {Ring:{new(p?:{hold?:number;h?:number;wide?:number;reach?:number}):Ring};NEAR:number};
const runs=JSON.parse(readFileSync("sim/williamson_fleming/output/keep.json","utf8")) as {rest:Record<string,{energy:number}[]>;spun:Record<string,{spin:number[]}>};
const until=(s:Ring,time:number)=>{while(s.time<time)s.swing();return s};

test("a ring settles with the energy that it had in the runs",()=>{
 const s=new World({hold:.4}).rest(160);expect(s.whole()/runs.rest["0.4"]![0]!.energy).toBeCloseTo(1,1);expect(s.charges()).toEqual([])
},60_000);
test("a small wave swings as fast as it should",()=>{
 const s=new World({hold:.5,h:.4,wide:9,reach:2}),R=4.5;let top=0;
 for(let i=0;i<s.sites;i++){const r=s.away[i]!,x=r<R?.01*(r?Math.sin(Math.PI*r/R)/(Math.PI*r/R):1):0,o=3*i;s.p[o]=x;s.p[o+1]=0;s.p[o+2]=Math.sqrt(1-x*x);s.v.fill(0,o,o+3);if(r===Math.min(...[r,s.away[top]!]))top=i}
 s.edge=new Int32Array(0);const at=s.p[3*top]!;until(s,1.5);expect(s.p[3*top]!/at).toBeCloseTo(Math.cos(Math.hypot(.5,Math.PI/R)*s.time),1)
});
test("no energy and no spin get lost before a wave comes to the edge",()=>{
 const s=new World({hold:.4,wide:21,reach:6}).rest(120).turned(.4,2.5),e=s.whole(),j=s.spin(99);until(s,3);expect(s.whole()/e).toBeCloseTo(1,2);expect(s.spin(99)/j).toBeCloseTo(1,2)
},60_000);
test("a ring keeps its spin only if pairs are held, and only if it turns slowly",()=>{
 const left=(hold:number,rate:number)=>{const s=new World({hold}).rest(160).turned(rate),j=s.spin(),e=s.whole();until(s,22);expect(s.whole()).toBeLessThan(1.01*e);return s.spin()/j};
 for(const [hold,rate] of [[0,.5],[.4,.3],[.4,.8]] as const){const v=runs.spun[`${hold?hold:"0.0"}/${rate}`]!.spin;expect(Math.abs(left(hold,rate)-v[22]!/v[0]!)).toBeLessThan(.1)}
},180_000);
test("the world goes along with a ring that drifts, so it stays whole for as long as the lab runs",()=>{
 const s=new World({hold:0}).rest(160).turned(1),e=s.whole();for(let n=0,shifts=0;s.time<80;n++){s.swing();if(s.shifts!==shifts||n%40===0){shifts=s.shifts;expect(Math.hypot(...s.middle)).toBeLessThan(1.3*s.h);expect(s.whole()).toBeLessThan(1.001*e)}}
 expect(s.whole()/e).toBeGreaterThan(.75);expect(s.gone[2]).toBeLessThan(-3);expect(Math.abs(s.gone[0]!)+Math.abs(s.gone[1]!)).toBe(0);expect(s.charges()).toEqual([])
},120_000);
test("the spin near the ring is what is left of the whole",()=>{const s=new World().rest(60).turned(.3);expect(s.spin(NEAR)).toBeGreaterThan(0);expect(s.spin(NEAR)).toBeLessThan(s.spin(99));s.turned(-.3);expect(s.spin(NEAR)).toBeLessThan(0)},60_000);
