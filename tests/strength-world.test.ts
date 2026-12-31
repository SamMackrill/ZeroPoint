import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {StrengthWorld} from "../sim/williamson_fleming/strength_world.js";

interface Pair{n:number[];middle:[number,number];reach:number;set(energy:number):Pair;rest():Pair;leans(field:number):number;advance(dt:number,field:number):Pair}
interface Data{set:unknown;pairs:number[][];sudden:number[][];gentle:number[][];lengths:number[];sums:Record<string,number[]>;ends:Record<string,number>}
// The solver is plain JavaScript, so say here what the tests use of it.
const {total,kinds,Pair}=StrengthWorld as unknown as {total(finest:number,heavy?:number):number;kinds(data:unknown,finest:number,name:string):number;Pair:{new(energy?:number):Pair}};
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/strength.json","utf8")) as Data;

test("all pairs together give the strength that strength.py says",()=>{
 for(const [name,sums] of Object.entries(data.sums))data.lengths.forEach((d,i)=>expect(Math.abs(kinds(data,d,name)-sums[i]!)).toBeLessThan(2e-3*Math.abs(sums[i]!)+1e-6));
 expect(kinds(data,(data.set as {planck:number}).planck,"all")).toBeCloseTo(data.ends.all!,1);
 expect(total(.01)).toBeCloseTo(.9475096496146431,12);
});
test("a pair in a field does what Dirac’s wave does",()=>{
 // Switched on at once, and gently. The archive has them for a weak field, next to that field.
 for(const film of [data.sudden,data.gentle]){const F=.002,p=new Pair(),steps=40;for(let k=1;k<film.length;k++){const [a,f]=film[k-1]!,[b,g]=film[k]!;for(let i=0;i<steps;i++)p.advance((b!-a!)/steps,F*(f!+(g!-f!)*(i+.5)/steps));expect(Math.abs(p.middle[0]/F-film[k]![2]!)).toBeLessThan(.02)}}
});
test("a pair strays by its reach, squared, over the gap, and the finer it is the stiffer",()=>{
 for(const [push,across] of data.pairs as [number,number][]){const e=Math.hypot(1,push),p=new Pair(e);expect(p.reach**2).toBeCloseTo(across,3);expect(p.leans(1e-4)/1e-4).toBeCloseTo(1/(4*e**3),5)}
});
test("it keeps its length, and stays where it is if it begins where it belongs",()=>{
 const p=new Pair(1.5),F=.8,a=F*p.reach,w=Math.hypot(a,1.5);p.n=[a/w,0,-1.5/w];for(let i=0;i<500;i++)p.advance(.03,F);expect(p.middle[0]).toBeCloseTo(p.leans(F),9);expect(p.middle[1]).toBeCloseTo(0,9);
 const q=new Pair();for(let i=0;i<500;i++)q.advance(.03,Math.sin(i/9));expect(Math.hypot(...q.n)).toBeCloseTo(1,9)
});
