import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {SwapWorld} from "../sim/williamson_fleming/swap_world.js";

type Quad=[number,number,number,number];
interface Row{round:number;gap:number;q:Quad[];move(places?:number,left?:number):Row;settle(dice:()=>number):Row;shake(much:number,dice:()=>number):Row;step(times:number):Row;held():number;wave():number;places():number[][]}
interface Cloud{p:number[][];step(times:number):Cloud;set(rows?:Quad[],sign?:number,first?:number[]):void}
interface Data{moves:[number,number,number,number,number][];waves:Record<"bottom"|"alike"|"opposite",Quad[]>;gaps:Record<string,number[]>}
// The solver is plain JavaScript, so say here what the tests use of it.
const {mul,turn,along,across,Row,MANY,SPAN,wave,Cloud,both,nearer}=SwapWorld as unknown as {
 mul(p:number[],q:number[]):number[];turn(axis:number[],angle:number):number[];along(q:number[]):number[];across(q:number[]):number[];Row:new()=>Row;MANY:number;SPAN:number;
 wave(rows:Quad[],sign:number,r:number,s:number,d:number):number;Cloud:new(rows:Quad[],sign:number,first:number[],many:number,dice:()=>number)=>Cloud;both(rows:Quad[],sign:number,r:number,s:number):number;nearer(gaps:number[],d:number):number};
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/swap.json","utf8")) as Data;
const lots=(seed:number)=>()=>{seed=seed+0x6d2b79f5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296};

test("a whole turn is minus itself, and two are as nothing",()=>{
 const whole=turn([0,0,1],2*Math.PI);expect(whole[0]).toBeCloseTo(-1,12);expect(mul(whole,whole)[0]).toBeCloseTo(1,12);
 along(turn([0,1,0],Math.PI/2)).forEach((v,i)=>expect(v).toBeCloseTo([1,0,0][i]!,12));across(turn([0,0,1],Math.PI/2)).forEach((v,i)=>expect(v).toBeCloseTo([0,1,0][i]!,12))
});
test("changing places leaves the same in a row as one whole turn, as in swap.py",()=>{
 for(const [places,left,just,rest,sign] of data.moves){
  const row=new Row().move(places).move(0,left);expect(row.held()).toBeCloseTo(just,4);row.settle(lots(3));
  expect(row.held()).toBeCloseTo(rest,4);expect(row.wave()).toBe(sign);expect(row.gap).toBeLessThan(1e-4);
  const end=row.places()[MANY]!;expect(Math.hypot(end[0]!,end[1]!,end[2]!)).toBeCloseTo(SPAN,3)
 }
},60_000);
test("shaking never undoes a single change of places",()=>{
 const row=new Row().move(1),dice=lots(9);for(let i=0;i<20;i++)row.shake(.4,dice).step(300);row.step(8000);expect(row.held()).toBeCloseTo(data.moves[1]![3],3)
});
test("two with spins alike are never in the same place, and the points of the cloud keep away from it",()=>{
 for(const r of [.4,1,3])expect(wave(data.waves.alike,-1,r,r,0)).toBeCloseTo(0,12);
 expect(wave(data.waves.alike,-1,1,2,1.5)+wave(data.waves.alike,-1,2,1,1.5)).toBeCloseTo(0,12);expect(wave(data.waves.opposite,1,1,2,1.5)).toBeCloseTo(wave(data.waves.opposite,1,2,1,1.5),12);
 const near=(name:"alike"|"opposite",sign:number)=>{const cloud=new Cloud(data.waves[name],sign,[.3,.2],1500,lots(4)).step(150);let n=0;for(let k=0;k<20;k++){cloud.step(5);n+=cloud.p.filter(q=>Math.hypot(q[0]!-.3,q[1]!-.2)<.7).length}return n/30000};
 const alike=near("alike",-1),opposite=near("opposite",1);expect(alike).toBeLessThan(opposite/8);expect(opposite).toBeGreaterThan(.02);
 // With spins alike, they are never equally far from the nucleus, whichever way they lie. Over all places it adds up to one.
 expect(both(data.waves.alike,-1,1.3,1.3)).toBeCloseTo(0,12);expect(both(data.waves.opposite,1,.5,.5)).toBeGreaterThan(.01);
 for(const [name,sign] of [["bottom",1],["alike",-1]] as const){let s=0;for(let i=0;i<120;i++)for(let j=0;j<120;j++)s+=both(data.waves[name],sign,(i+.5)/6,(j+.5)/6)/36;expect(s).toBeCloseTo(1,1)}
 expect(nearer(data.gaps.alike!,1)*8).toBeLessThan(nearer(data.gaps.opposite!,1));expect(nearer(data.gaps.bottom!,12)).toBeCloseTo(1,2)
});
