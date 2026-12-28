import {expect,test} from "vitest";
import {BeltWorld as Solver} from "../sim/williamson_fleming/belt_world.js";

type Kind="flat"|"line"|"hold";
interface Aether{at:number;turns:number;time:number;d:number;n:number;r:Float64Array;u:Float64Array;pull():number;energy():number;strain():number;aside():number;turning(r:number):number[];advance(dt:number,pace?:number):Aether}
interface World{Aether:{new(kind?:Kind,p?:{shake?:number;seed?:number}):Aether};turn(q:number[],p:number[]):[number,number,number];lowest(kind:Kind,turns:number):number;TAU:number}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Aether,turn,lowest,TAU}=Solver as unknown as World,KINDS:Kind[]=["flat","line","hold"];
/** Turns a ball so far, with its rim at a fifth of light speed */
const wind=(kind:Kind,turns:number,p={})=>new Aether(kind,p).advance(TAU*turns/.2,.2);

test("the least twist there can be",()=>{
 expect(KINDS.map(k=>lowest(k,1))).toEqual([1,0,1]);expect(KINDS.map(k=>lowest(k,2))).toEqual([4,0,0]);expect(KINDS.map(k=>lowest(k,1.5))).toEqual([2.25,.25,.25])
});
test("a small turn costs all three kinds the same, and pulls the ball back",()=>{
 for(const k of KINDS){const s=wind(k,.3,{shake:0});expect(s.turns).toBeCloseTo(.3,2);s.advance(40,0);expect(s.energy()/s.turns**2).toBeCloseTo(1,1);expect(s.pull()/s.at).toBeCloseTo(-1,1)}
});
test("flat pairs wind up, and pairs that hold on come free after two turns but not after one",()=>{
 const after=(k:Kind,t:number)=>wind(k,t,{seed:4}).advance(60,0).energy();
 expect(after("flat",2)).toBeCloseTo(4,1);expect(after("hold",1)).toBeGreaterThan(.95);expect(after("hold",2)).toBeLessThan(.06);expect(after("line",1)).toBeLessThan(.12)
});
test("let go, a ball goes to where its pairs are free",()=>{
 const end=(k:Kind,t:number)=>wind(k,t,{seed:5}).advance(60,0).advance(100).turns;
 for(const [k,t,want] of [["flat",1.25,0],["line",.75,1],["hold",.75,0],["hold",1.25,2]] as const)expect(Math.abs(end(k,t)-want)).toBeLessThan(.06)
});
test("without any shaking pairs never tip over",()=>{const s=wind("hold",1.8,{shake:0});expect(s.energy()).toBeGreaterThan(3);expect(s.aside()).toBe(0)});
test("with a little shaking they swing out sideways, and neighbours stay close to each other",()=>{
 const s=new Aether("hold",{seed:3});let most=0,wide=0;while(s.turns<2){s.advance(1,.1);most=Math.max(most,s.aside());wide=Math.max(wide,s.strain())}expect(most).toBeGreaterThan(.9);expect(wide).toBeLessThan(.5)
});
test("it says when neighbours are turned too differently for the grid",()=>{expect(new Aether("line",{shake:0}).advance(TAU*3/.4,.4).strain()).toBeGreaterThan(1)});
test("next to the ball pairs are turned as the ball is, and far away not at all",()=>{
 for(const k of KINDS){const s=wind(k,.3),p=turn(s.turning(1),[1,0,0]),far=turn(s.turning(1e4),[1,0,0]);expect(p[0]).toBeCloseTo(Math.cos(s.at),5);expect(p[1]).toBeCloseTo(Math.sin(s.at),5);expect(far[0]).toBeGreaterThan(.99)}
});
test("pairs that can turn any way keep their length",()=>{
 for(const k of ["line","hold"] as const){const s=wind(k,1.6,{seed:2});for(let i=0;i<s.n;i++){let q=0;for(let j=0;j<s.d;j++)q+=s.u[i*s.d+j]!**2;expect(q).toBeCloseTo(1,9)}}
});
