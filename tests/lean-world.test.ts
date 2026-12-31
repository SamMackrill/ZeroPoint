import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {LeanWorld} from "../sim/williamson_fleming/lean_world.js";

interface Data{see:number[];clouds:Record<string,[number[],number[]]>;dive:[number,number][];lines:[string,string,number,number,number,number][];set:{alpha:number;read:[string,string,number,[number,number][]][];volt:number}}
interface Free{way:number;x:number;p:number}
// The solver is plain JavaScript, so say here what the tests use of it.
const {torn,rate,cloud,orbit,falls,Plates,Driven}=LeanWorld as unknown as {
 torn(field:number):number;rate(field:number):number;cloud(data:Data,z:number):{even:number[];more:number[]};orbit(data:Data,z:number):number;falls(data:Data,k:number,how:string):number;
 Plates:{new(wide?:number,high?:number,seed?:number):{time:number;count:number;often:number;free:Free[];advance(dt:number,field:number,most?:number):unknown}};
 Driven:{new(start?:number):{p:number;high:number;a:number[];b:number[];advance(dt:number,field:number):unknown}}};
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/lean.json","utf8")) as Data;

test("a wave that a field drives past its home jumps up as often as lean.py says",()=>{
 for(const field of [.5,1,2,4]){const w=new Driven(-40);expect(w.high).toBeLessThan(1e-9);while(w.p<40)w.advance(.05,field);expect(Math.abs(w.high-torn(field))).toBeLessThan(6e-3);expect(Math.hypot(...w.a,...w.b)).toBeCloseTo(1,8)}
});
test("plates pull pairs out at the real rate, and the two halves fly apart",()=>{
 const field=1.2,box=new Plates(16,9,3);let most=0;for(let i=0;i<40000;i++){box.advance(.05,field);most=Math.max(most,...box.free.map(q=>q.p/Math.hypot(1,q.p)))}
 const right=rate(field)*box.often*box.time;expect(right).toBeGreaterThan(300);expect(Math.abs(box.count-right)).toBeLessThan(4*Math.sqrt(right));expect(most).toBeLessThan(1);expect(most).toBeGreaterThan(.9);
 const calm=new Plates();for(let i=0;i<2000;i++)calm.advance(.05,.1);expect(calm.count).toBe(0)
});
test("clouds and orbits in between follow the sums",()=>{
 for(const [z,[even,more]] of Object.entries(data.clouds)){const c=cloud(data,+z);data.see.forEach((_,i)=>{expect(Math.abs(c.even[i]!-even[i]!)).toBeLessThan(1e-6*Math.abs(even[i]!)+1e-12);expect(Math.abs(c.more[i]!-more[i]!)).toBeLessThan(1e-6*Math.abs(more[i]!)+1e-12)})}
 // Leave uranium out, and what lies between its neighbours has to be close to it
 const {"92":uranium,...rest}=data.clouds,guess=cloud({...data,clouds:rest},92),deep=Math.min(...uranium![1]);expect(Math.abs(Math.min(...guess.more)/deep-1)).toBeLessThan(.06);
 for(const [z,e] of data.dive)expect(orbit(data,z)).toBeCloseTo(e,9);expect(orbit(data,59.999)).toBeCloseTo(orbit(data,60),3);expect(orbit(data,169)).toBeGreaterThan(-1);expect(orbit(data,170)).toBeLessThan(-1);expect(orbit(data,145)).toBeCloseTo(.044,1)
});
test("no single reading decides it, but all from the heavy metals together do",()=>{
 const off={none:0,even:0,full:0};
 for(const [k,[metal,,,reads]] of data.set.read.entries())for(const [e,sure] of reads){
  expect(Math.abs(falls(data,k,"none")-e)/sure).toBeGreaterThan(60);expect(Math.abs(falls(data,k,"full")-e)/sure).toBeLessThan(2.2);
  if(metal!=="Ba")for(const how of ["none","even","full"] as const)off[how]+=((falls(data,k,how)-e)/sure)**2
 }
 expect(off.full).toBeLessThan(14);expect(off.even).toBeGreaterThan(30);expect(off.none).toBeGreaterThan(1e4)
});
