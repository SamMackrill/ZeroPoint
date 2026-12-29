import {beforeAll,expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {HedgehogWorld} from "../sim/williamson_fleming/hedgehog_world.js";

interface Charge{q:number;x:number;turns?:number;round?:number}
interface World{sites:number;time:number;m:number;charges:{q:number;x:number[];v:number[]}[];s:Float32Array;p:Float32Array;load(state:State):World;bring(state:State,charges:Charge[]):World;run(t:number):World;spin():number[];energy():number;much(i:number):number;pointing(i:number):number[];find():{q:number;x:number[]}[];field(x:number[]):number[];place(i:number):number[]}
interface Rows{at:number;v:string|Int16Array}
interface State{size:number[];m:number;h:number;hold:number;spin:number;rate:number;rows:Record<string,Rows>}
type Make=new(p:{size:number[];m:number;h:number;hold:number;dt?:number})=>World;
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/both.json","utf8")) as {states:Record<string,State>;spins:{spin:number;energy:number}[]};
let Two:Make,One:Make;
// Each solver builds on the one before it in the page. So give them that here.
beforeAll(async()=>{const all=globalThis as Record<string,unknown>;all.HedgehogWorld=HedgehogWorld;const {BothWorld}=await import("../sim/williamson_fleming/both_world.js");all.BothWorld=BothWorld;One=(BothWorld as unknown as {World:Make}).World;Two=((await import("../sim/williamson_fleming/meet_world.js")).MeetWorld as unknown as {World:Make}).World});
const opened=(name:string):State=>{const s=data.states[name]!,rows:Record<string,Rows>={};for(const [k,{at,v}] of Object.entries(s.rows)){const b=Buffer.from(v as string,"base64");rows[k]={at,v:new Int16Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))}}return {...s,rows}};
const made=(charges:Charge[],size=[44,28,28],name="small")=>{const s=opened(name);return new Two({size,m:s.m,h:s.h,hold:s.hold,dt:Math.min(.3,.6/s.rate,.24/s.m)}).bring(s,charges)};
const weight=(name="small")=>data.spins.find(r=>r.spin===data.states[name]!.spin)!.energy*data.states[name]!.m,apart=(w:World)=>w.charges[1]!.x[0]!-w.charges[0]!.x[0]!;

test("written with all pairs pointing up far away, one of them is still the same",()=>{
 const s=opened("small"),plain=new One({size:s.size,m:s.m,h:s.h,hold:s.hold}).load(s),count=plain.spin()[2]!;
 for(const [q,turns,round] of [[1,1,0],[-1,1,.3],[1,-1,0],[-1,-1,1]] as [number,number,number][]){
  const w=made([{q,x:0,turns,round}],s.size),n=s.size[0]!;expect(w.energy()/weight()).toBeGreaterThan(.93);expect(w.energy()/weight()).toBeLessThan(1.02);expect(w.spin()[2]!/count).toBeCloseTo(turns,2);expect(w.find().map(c=>c.q)).toEqual([q]);
  // Its field points out from a plus and in to a minus, and there is as much of its wave everywhere as before
  expect(w.field([9,0,0])[0]!*81*q).toBeGreaterThan(.8);for(const i of [(n/2*n+n/2)*n+n/2+2,((n/2+2)*n+n/2)*n+n/2-1])expect(w.much(i)/plain.much(i)).toBeCloseTo(1,2)
 }
},60_000);
test("each has to stand a whole number of steps from the middle, so that its field is where we say",()=>{
 expect(()=>made([{q:1,x:-8.5},{q:1,x:8.5}])).toThrow(/whole number/);
 // Where the pairs agree least is where the charge is said to be, before the first step
 const w=made([{q:1,x:-9},{q:1,x:9}],[52,32,32],"middle"),o=[[0,0],[0,0]];for(let i=0;i<w.sites;i++){const l=1-w.p[3*i]!**2-w.p[3*i+1]!**2-w.p[3*i+2]!**2,k=l>.05?l*l:0,x=w.place(i)[0]!,t=o[x<0?0:1]!;t[0]!+=k;t[1]!+=k*x}
 expect(Math.abs(o[0]![1]!/o[0]![0]!+9)).toBeLessThan(.2);expect(Math.abs(o[1]![1]!/o[1]![0]!-9)).toBeLessThan(.2)
},60_000);
test("two far enough from each other begin with the energy of each by itself, and Coulomb's share on top",()=>{
 const alone=made([{q:1,x:8}]).energy(),alike=made([{q:1,x:-8},{q:1,x:8}]).energy()-2*alone,other=made([{q:1,x:-8},{q:-1,x:8,turns:-1}]).energy()-2*alone;expect(alike-other).toBeGreaterThan(.2);expect(alike-other).toBeLessThan(2*4*Math.PI/16);expect(Math.abs(alike+other)/2/alone).toBeLessThan(.02)
},60_000);
test("two alike push each other apart, and keep all their count",()=>{const w=made([{q:1,x:-7},{q:1,x:7}]),j=w.spin()[2]!;w.run(20);const a=apart(w);expect(a).toBeGreaterThan(14.5);w.run(15);expect(apart(w)-a).toBeGreaterThan(2);expect(w.spin()[2]!/j).toBeCloseTo(1,2)},60_000);
test("a plus and a minus pull, meet, and lose their charge and much of their energy",()=>{
 const w=made([{q:1,x:-7},{q:-1,x:7,turns:-1}]),all=w.energy();expect(all/weight()/2).toBeGreaterThan(.9);expect(Math.abs(w.spin()[2]!)).toBeLessThan(1e-3);w.run(14);expect(apart(w)).toBeLessThan(13.6);expect(w.charges.map(c=>c.q)).toEqual([1,-1]);
 w.run(30);expect(w.find()).toEqual([]);w.run(80);expect(w.energy()/all).toBeLessThan(.4);expect(Math.abs(w.spin()[2]!)).toBeLessThan(.05)
},60_000);
test("if their counts add up, stronger waves stay together without a charge",()=>{
 const w=made([{q:1,x:-8},{q:-1,x:8}],[48,32,32],"middle"),j=w.spin()[2]!,all=w.energy();w.run(130);expect(w.charges.reduce((t,c)=>t+c.q,0)).toBe(0);expect(Math.abs(w.charges.reduce((t,c)=>t+c.q*c.x[0]!,0))).toBeLessThan(4);expect(w.spin()[2]!/j).toBeGreaterThan(.97);expect(w.energy()/all).toBeGreaterThan(.8)
},120_000);
test("a wave that has turned by one whole turn has changed sign, and by two it is the same again",()=>{
 const x=made([{q:1,x:0}],[28,28,28]).s,y=made([{q:1,x:0,round:1}],[28,28,28]).s,z=made([{q:1,x:0,round:2}],[28,28,28]).s;let most=0,one=0,two=0;for(let i=0;i<x.length;i++){most=Math.max(most,Math.abs(x[i]!));one=Math.max(one,Math.abs(x[i]!+y[i]!));two=Math.max(two,Math.abs(x[i]!-z[i]!))}expect(one/most).toBeLessThan(1e-5);expect(two/most).toBeLessThan(1e-5)
},60_000);
