import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {LoopWorld} from "../sim/williamson_fleming/loop_world.js";

type Path=[number,number][];
interface Flat{n:number;time:number;p:Float64Array;off:Float64Array;soak:Float64Array;ring(size:number,soft?:number):Flat;lay(path:Path,soft?:number):Flat;still():Flat;put(x:number,y:number,angle:number,wide?:number,turn?:number):Flat;start(at?:number,back?:boolean):Flat;run(steps?:number):Flat;count(room?:number):[number,number,number]}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Flat,circle,smooth}=LoopWorld as unknown as {Flat:{new(o?:object):Flat};circle(size:number,m?:number):Path;smooth(path:Path,m?:number,times?:number):Path};
const {flat}=JSON.parse(readFileSync("sim/williamson_fleming/output/loop.json","utf8")) as {flat:{runs:Record<string,number[][]>}};

test("the live sheet does what loop.py says, to four digits",()=>{
 for(const [way,back] of [["along",false],["against",true],["step",false]] as const){
  const s=new Flat().ring(7);if(way==="step")s.still();s.put(7,0,Math.PI/2*(back?-1:1));
  for(const row of flat.runs[way]!.slice(0,5)){const [all,on]=s.count();expect(all).toBeCloseTo(row[1]!,3);expect(on).toBeCloseTo(row[2]!,3);s.run(20)}
 }
});
test("nothing is lost where no wall soaks it up",()=>{const s=new Flat({n:64}).ring(4).start();s.soak.fill(1);expect(s.run(40).count()[0]).toBeCloseTo(1,10)});
test("a wave follows a crooked loop, whichever way round it was drawn",()=>{
 const crooked:Path=smooth([[-8,-6],[0,-3],[8,-7],[7,5],[0,2],[-7,6]],160,10);
 for(const path of [crooked,[...crooked].reverse()]){const s=new Flat().lay(path).start(.1);const was=s.count();s.run(80);const [,on,where]=s.count();expect(on).toBeGreaterThan(.85);expect(Math.abs(where-was[2])).toBeGreaterThan(.1);
  expect(new Flat().lay(path).start(.1,true).run(120).count()[1]).toBeLessThan(.4)}
});
test("inside a loop the pairs stand the other way up",()=>{
 const s=new Flat().lay(circle(6)),at=(x:number,y:number)=>s.p[Math.round(x/.25+63.5)*s.n+Math.round(y/.25+63.5)]!;expect(at(0,0)).toBeCloseTo(-1,6);expect(at(12,3)).toBeCloseTo(1,6);const exact=new Flat().ring(6);expect(Math.max(...s.off.map((v,i)=>Math.abs(v-exact.off[i]!)))).toBeLessThan(.01)
});
test("smoothing keeps places at even steps",()=>{const p=smooth([[0,0],[10,0],[10,10],[0,10]],80,0),d=p.map((a,i)=>Math.hypot(a[0]-p[(i+1)%80]![0],a[1]-p[(i+1)%80]![1]));expect(Math.max(...d)-Math.min(...d)).toBeLessThan(1e-9)});
