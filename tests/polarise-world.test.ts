import {expect,test} from "vitest";
import {PolariseWorld as Solver} from "../sim/williamson_fleming/polarise_world.js";

interface Report{energy:number;rate:number;hole:number;field:number;g:number;pm:number;unit:number;least:number;inside:Float64Array}
interface Still{x:Float64Array;held:boolean;settled:boolean;n:number;dr:number;report():Report;at(r:number,inside?:Float64Array):{much:number;runs:number;agree:number;inside:number}}
interface Charge{q:number;x:number;y:number;to:[number,number]|null}
interface Flat{ex:Float32Array;ey:Float32Array;b:Float32Array;nx:number;ny:number;add(q:number,x:number,y:number):Charge;move(c:Charge,x:number,y:number):void;run(steps:number):Flat;through(x:number,y:number,r:number):number;at(x:number,y:number):number[]}
interface World{Still:{new(options?:{pull?:number;firm?:number;charge?:number;n?:number;reach?:number;like?:Still}):Still};Flat:{new(options?:{nx?:number;ny?:number;rub?:number}):Flat;shape(d:number):number}}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Still,Flat}=Solver as unknown as World;
const usual=new Still(),is=usual.report();

test("one at rest is the one that polarise.py finds",()=>{
 expect(usual.held&&usual.settled).toBe(true);expect(is.energy).toBeCloseTo(.92394,4);expect(is.rate).toBeCloseTo(.75413,4);expect(is.pm).toBeCloseTo(1.2054,3);expect(is.g).toBeCloseTo(2.3059,3);expect(is.field).toBeCloseTo(.00116,5)
});
test("other rules give what polarise.py gives, from scratch or from one that we have",()=>{
 for(const [o,energy,g] of [[{pull:20,firm:1},.5767,2.389],[{pull:10,firm:.5},.7886,2.493],[{charge:8},.987,2.381]] as [object,number,number][])for(const like of [undefined,usual]){const r=new Still({...o,like}).report();expect(Math.abs(r.energy-energy)).toBeLessThan(.0012);expect(Math.abs(r.g-g)).toBeLessThan(.004)}
});
test("it knows when nothing holds the wave",()=>{
 for(const o of [{pull:4},{pull:7,firm:1},{charge:12}]){expect(new Still({...o,like:usual}).held).toBe(false);expect(new Still(o).held).toBe(false)}
});
test("one that would weigh less if it ran free is still there, but isn’t held",()=>{
 const s=new Still({charge:9,like:usual}),r=s.report();expect(s.settled).toBe(true);expect(s.held).toBe(false);expect(r.energy).toBeCloseTo(1.0022,3);expect(r.pm).toBeCloseTo(1.626,2)
});
test("far beyond the last place there is no wave, and the pairs agree",()=>{
 const s=new Still({pull:20,firm:.1}),r=s.report(),reach=s.n*s.dr*r.unit;expect(reach).toBeLessThan(5);const p=s.at(5/r.unit,r.inside);expect(p.agree).toBe(1);expect(p.much).toBe(0);expect(p.inside).toBe(1);expect(Math.abs(s.at(s.n*s.dr-1e-6,r.inside).agree-1)).toBeLessThan(.002)
});
test("all of the charge is inside a ball that is wide enough, and the pairs agree out there",()=>{
 const near=usual.at(1,is.inside),far=usual.at(20,is.inside);expect(near.inside).toBeGreaterThan(0);expect(near.inside).toBeLessThan(.1);expect(near.agree).toBeLessThan(.4);expect(far.inside).toBeCloseTo(1,4);expect(far.agree).toBeCloseTo(1,2);
 for(let r=0;r<23;r+=.31){const p=usual.at(r,is.inside);expect(p.runs).toBeGreaterThanOrEqual(0);expect(p.runs).toBeLessThanOrEqual(1);expect(Number.isFinite(p.much+p.agree+p.inside)).toBe(true)}
});
test("a charge winds the wheels as it goes, and every ring round it counts the same",()=>{
 const w=new Flat(),minus=w.add(-1,75,48),plus=w.add(1,75,48);expect(w.through(75,48,20)).toBe(0);
 minus.to=[45,40];plus.to=[105,60];for(let i=0;i<8;i++){w.run(100);expect(w.through((minus.x+plus.x)/2,(minus.y+plus.y)/2,Math.hypot(minus.x-plus.x,minus.y-plus.y)/2+8)).toBeCloseTo(0,4)}
 for(const r of [9,14,20])expect(w.through(minus.x,minus.y,r)).toBeCloseTo(-1,4);for(const r of [9,14,20])expect(w.through(plus.x,plus.y,r)).toBeCloseTo(1,4);
 // Between them the field goes from the plus to the minus
 expect(w.at(75,50)[0]).toBeLessThan(-.005);
 minus.to=[75,48];plus.to=[75,48];w.run(3000);expect(Math.max(...w.ex.map(Math.abs),...w.ey.map(Math.abs))).toBeLessThan(2e-3)
});
test("the news of a charge goes no faster than light",()=>{
 const w=new Flat({rub:0}),c=w.add(1,40,48),d=w.add(-1,40,48);w.move(c,40.5,48);w.run(60);let ahead=0,near=0;
 // After 60 steps of a half, light has gone 30 places. The blob itself is four places wide each way.
 for(let j=0;j<w.ny;j++)for(let i=0;i<w.nx;i++){const far=Math.hypot(i-40,j-48),v=Math.abs(w.ex[j*w.nx+i])+Math.abs(w.ey[j*w.nx+i]);if(far>40)ahead=Math.max(ahead,v);else if(far>20)near=Math.max(near,v)}
 expect(near).toBeGreaterThan(1e-3);expect(ahead).toBeLessThan(.02*near);expect(d.x).toBe(40)
});
test("wherever a charge is, its shape adds up to one",()=>{
 for(let x=0;x<1;x+=.13){let sum=0;for(let i=-9;i<10;i++)sum+=Flat.shape(i-x);expect(sum).toBeCloseTo(1,12)}
});
