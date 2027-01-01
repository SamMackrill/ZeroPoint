import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {WallWorld} from "../sim/williamson_fleming/wall_world.js";

interface Data{light:[number,number,number,number][];walls:[number,number,number][];rungs:[number,number,number][];ring:number[][];tip:Record<string,number[][]>;set:{alpha:number;finest:number;electron:number;read:{half:number;index:number}}}
type Fields=[number[],number[]];
// The solver is plain JavaScript, so say here what the tests use of it.
const {twist,film,dial,steep,rung,held,flash,lined,through,own,full,price,weighs}=WallWorld as unknown as {
 twist(turns:number):number;film(turns:number,index:number):number;dial(x:number,wide:number):number;steep(x:number,wide:number):number;rung(level:number,push:number,field:number,slope?:number):number[];
 held(data:Data,wide:number):{energy:number;charge:number};flash(way:number[],swing:number[],much?:number):Fields;lined(...all:Fields[]):number;through(thin:number):number;own(radius:number,thin:number):number;full(thin:number):number;price(radius:number,thin:number):number;weighs(rows:number[][],apart:number,hidden?:boolean):{weight:number;over:number}};
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/wall.json","utf8")) as Data;

test("a wall twists light as wall.py finds by following the light through it",()=>{
 for(const [turns,,angle] of data.light)expect(angle/twist(turns)).toBeCloseTo(1,3);
 expect(Math.abs(1e3*film(.5,data.set.read.index)-data.set.read.half)).toBeLessThan(.05);
 expect(dial(-30,1)).toBeCloseTo(0,9);expect(dial(30,1)).toBeCloseTo(2*Math.PI,9);for(const x of [-1,0,.4])expect((dial(x+1e-4,.7)-dial(x-1e-4,.7))/2e-4).toBeCloseTo(steep(x,.7),5)
});
test("on the higher rungs all waves come in twos, and only the lowest one is lifted by a turn",()=>{
 for(const level of [1,2,3])for(const slope of [0,.8]){const e=rung(level,.6,1.3,slope);expect(e).toHaveLength(4);e.forEach((v,i)=>expect(v+e[3-i]!).toBeCloseTo(0,12))}
 // One of them, checked against the sum with all four parts of the wave: the four energies squared add up to 4(push² + rung² + 1 + slope²/4)
 const e=rung(1,.6,1.3,.8);expect(e.reduce((s,v)=>s+v*v,0)).toBeCloseTo(4*(.36+2.6+1+.16),9);
 const low=rung(0,.6,1.3,.8);expect(low[0]!+low[1]!).toBeCloseTo(.8,12);expect(rung(0,0,5)).toEqual([-1,1])
});
test("a line holds one charge unless the wall is too sharp",()=>{
 for(const [wide,charge,energy] of data.walls){expect(held(data,wide).energy).toBeCloseTo(energy,9);expect(held(data,wide).charge).toBe(Math.abs(Math.round(charge)))}
 expect(held(data,.45).charge).toBe(0);expect(held(data,.55).charge).toBe(1);expect(held(data,9).charge).toBe(1)
});
test("one flash never turns the dials, and two do it if they swing crosswise",()=>{
 const one=flash([1,0,0],[0,0,1]);expect(lined(one)).toBe(0);
 for(const a of [0,.5,Math.PI/2])expect(Math.abs(lined(one,flash([-1,0,0],[0,Math.sin(a),Math.cos(a)])))).toBeCloseTo(2*Math.sin(a),12)
});
test("a ring has the magnet that wall.py finds, and one whole line weighs far more than an electron",()=>{
 for(const [thin,t,o,p,f,w] of data.ring as [number,number,number,number,number,number][]){expect(full(thin)/f).toBeCloseTo(1,5);expect(price(f,thin)/w).toBeCloseTo(1,5);expect(through(thin)/t).toBeCloseTo(1,5);expect(own(.5,thin)/o).toBeCloseTo(1,5);expect(price(.5,thin)/p).toBeCloseTo(1,5)}
 expect(price(5,.1)*10).toBeCloseTo(price(.5,.1),6)
});
test("the weight in a magnet is read off between the rows, and only protons bring it up to an electron's",()=>{
 const real=Math.log10(data.set.electron),{finest}=data.set;
 for(const [name,rows] of Object.entries(data.tip)){
  for(const [apart,over,,lined,free] of rows as [number,number,number,number,number][]){expect(weighs(rows,apart).weight).toBeCloseTo(lined,9);expect(weighs(rows,apart,false).weight).toBeCloseTo(free,9);expect(weighs(rows,apart).over).toBeCloseTo(over,9)}
  expect(weighs(rows,0).weight).toBeCloseTo(rows[0]![3]!,9);expect(weighs(rows,1).weight).toBeCloseTo(rows.at(-1)![3]!,9);
  expect(weighs(rows,finest).weight>real).toBe(name==="both")
 }
 expect(Math.abs(weighs(data.tip.both!,9.6*finest).weight-real)).toBeLessThan(.1)
});
