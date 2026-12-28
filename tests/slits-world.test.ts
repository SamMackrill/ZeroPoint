import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {SlitsWorld as Solver} from "../sim/williamson_fleming/slits_world.js";

interface Options{apart?:number;shut?:string;glass?:number;side?:number;how?:string;hop?:number;photons?:number;fan?:number;aim?:number|null;seed?:number;leave?:number[]|null;cells?:number}
interface Centre{x:number;y:number;end:string;slit:number;hit:number;when:number;go:number}
interface Shine{time:number;dt:number;fastest:number;over:boolean;done:boolean;centres:Centre[];advance(steps?:number):void;strips(wide?:number):number[];at(x:number,y:number):[number,number,number,number];heads(angle:number,near:number):boolean}
interface World{Shine:{new(p?:Options):Shine};fringe(light:number[],wide?:number):number|null;FROM:number;TO:number;HALF:number}
interface Run{light:number[];hits?:number[];ends?:number[]}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Shine,fringe,FROM,TO,HALF}=Solver as unknown as World;
const data=JSON.parse(readFileSync(new URL("../sim/williamson_fleming/output/slits.json",import.meta.url),"utf8")) as {runs:Record<string,Run>;leave:number[]};
const sum=(a:number[])=>a.reduce((x,y)=>x+y,0),leave=data.leave;
const pass=(p:Options)=>{const s=new Shine({...p,leave});while(!s.over)s.advance(50);return s};
const off=(a:number[],b:number[])=>{const p=sum(a),q=sum(b);return sum(a.map((v,i)=>Math.abs(v/p-b[i]!/q)))/2};
const count=(s:Shine)=>{const n=new Array<number>(72).fill(0);for(const c of s.centres)if(c.end==="screen"&&Math.abs(c.hit)<HALF)n[Math.floor((c.hit+HALF)*4)]!++;return n};

test("as much light gets to each strip of the screen as in the longer runs",()=>{
 for(const [k,p] of Object.entries({flow:{},upper:{shut:"lower"},lower:{shut:"upper"},"glass/0.5":{glass:.5},"apart/2":{apart:2},"side/1.2":{side:1.2}})){
  const light=pass(p).strips();expect(off(light,data.runs[k]!.light),k).toBeLessThan(.06);expect(sum(light)/sum(data.runs[k]!.light),k).toBeCloseTo(1,1)
 }
},60_000);
test("the fringes are where they should be, and further apart if the wave spreads sideways faster",()=>{
 expect(Math.abs(fringe(pass({}).strips())!-fringe(data.runs.flow!.light)!)).toBeLessThan(.05);
 expect(fringe(pass({side:1.5}).strips())!/fringe(pass({}).strips())!).toBeGreaterThan(2);
 expect(fringe(pass({shut:"lower"}).strips())).toBeNull()
},60_000);
test("central pairs go through one slit each, never faster than light, and make fringes",()=>{
 const s=pass({photons:6000,seed:4}),there=s.centres.filter(c=>c.end==="screen"),n=count(s);
 expect(there.length).toBeGreaterThan(1500);expect(s.fastest).toBeLessThanOrEqual(1+1e-6);
 expect(there.every(c=>c.slit===Math.sign(c.hit))).toBe(true);
 expect(there.every(c=>c.when-c.go>Math.hypot(TO,c.hit-1.5*c.slit)+Math.hypot(FROM,1)-1.6)).toBe(true);
 expect(off(n,data.runs.flow!.light)).toBeLessThan(.11);
 // Dark next to the middle, and bright again further out
 expect(n[29]!+n[30]!+n[41]!+n[42]!).toBeLessThan(.2*(n[34]!+n[35]!+n[36]!+n[37]!))
},60_000);
test("central pairs that take no notice of the wave make two stripes",()=>{
 const n=count(pass({photons:3000,how:"straight"}));expect(n[35]!+n[36]!).toBe(0);expect(off(n,data.runs.flow!.light)).toBeGreaterThan(.5)
},60_000);
test("hops of half a turn still show the fringes, and hops of a whole turn blur them",()=>{
 const half=off(count(pass({photons:6000,how:"hop",hop:.5})),data.runs.flow!.light),whole=off(count(pass({photons:6000,how:"hop",hop:1})),data.runs.flow!.light);
 expect(half).toBeLessThan(.22);expect(whole).toBeGreaterThan(.3)
},60_000);
test("if we only follow those that head for a slit, most get there, and they land as the others do",()=>{
 const s=pass({photons:4000,aim:1,seed:9}),n=count(s);expect(sum(n)).toBeGreaterThan(2400);expect(off(n,data.runs.flow!.light)).toBeLessThan(.11);
 expect(s.heads(Math.atan(1.5/6),0)).toBe(true);expect(s.heads(0,0)).toBe(false);
 const one=new Shine({photons:200,aim:0,shut:"upper",leave});expect(one.centres.every(c=>c.y<0)).toBe(true)
},60_000);
test("the same seed sends the same photons",()=>{
 const [a,b,c]=[5,5,6].map(seed=>pass({photons:50,seed}).centres.map(q=>q.hit));expect(a).toEqual(b);expect(a).not.toEqual(c)
},60_000);
