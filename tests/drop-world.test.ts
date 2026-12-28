import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {DropWorld as Solver} from "../sim/williamson_fleming/drop_world.js";

interface Shape{turn:number;heavy:number;step:number;far:number[]}
interface Look{at:number;long:number;wide:number;angle:number;much:number}
interface Patch{time:number;step:number;start:Look;turned:number;advance(steps?:number):void;push(much:number):void;soak(time:number,from:number,to:number):void;see():Look;half():number;pair(x:number,y:number):number[]}
interface Stone{x:number;advance(time:number):void}
interface World{Patch:{new(options:{kind:string;shape:Shape;pace?:number;slope?:number;slow?:((t:number)=>number)|null;h?:number;box?:number[];at?:number;round?:boolean}):Patch};Stone:{new(slope:number):Stone};W0:number}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Patch,Stone}=Solver as unknown as World;
const data=JSON.parse(readFileSync(new URL("../sim/williamson_fleming/output/drop.json",import.meta.url),"utf8")) as {shapes:Record<string,Shape>;runs:Record<string,{ratio:number}>;sums:Record<string,number[]>};
const shape=(name:string)=>data.shapes[name]!;
const drop=(name:string,pace=.5,down=.5)=>{const kind=name.split("/")[0]!,p=new Patch({kind,shape:shape(name),pace,slope:.02}),s=new Stone(.02);while(p.see().at<down&&p.time<7.2){p.advance(20);s.advance(20*p.step)}return p.see().at/s.x};

test("among pairs that hand their swing on, weak and strong patches fall as a stone does",()=>{
 for(const n of ["passed/0.7","passed/0.3"])expect(Math.abs(drop(n)-1)).toBeLessThan(.02)
},30_000);
test("among pairs that keep it to themselves, a strong patch beats a weak one, and both beat the stone",()=>{
 const weak=drop("alone/1.95"),strong=drop("alone/1.85");expect(weak).toBeGreaterThan(1.12);expect(strong).toBeGreaterThan(weak+.1);for(const [r,n] of [[weak,"alone/1.95"],[strong,"alone/1.85"]] as const)expect(Math.abs(r/data.runs["fall/"+n]!.ratio-1)).toBeLessThan(.04)
},30_000);
test("how much pairs slow sets how hard a patch is drawn down",()=>{
 expect(Math.abs(drop("passed/0.5",0))).toBeLessThan(.02);expect(Math.abs(drop("passed/0.5",1)-2)).toBeLessThan(.06);expect(Math.abs(drop("alone/1.9",0))).toBeLessThan(.02)
},30_000);
test("lowered slowly, a patch shrinks and slows by the rule",()=>{
 for(const kind of ["passed/0.5","alone/1.9"])for(const pace of [0,.5,1]){const p=new Patch({kind:kind.split("/")[0]!,shape:shape(kind),pace,h:.025,box:[1.2,.6],at:.6,slow:t=>1+Math.min(1,t/16)});while(p.time<16)p.advance(20);let size=0,n=0;const a=p.turned,t=p.time;while(p.time<18){p.advance(10);const s=p.see();size+=Math.cbrt(s.long*s.wide**2)/Math.cbrt(p.start.long*p.start.wide**2);n++}
  expect(Math.abs(size/n/2**(pace-1)-1)).toBeLessThan(pace?.05:.08);expect(Math.abs((p.turned-a)/(p.time-t)/shape(kind).turn*2**pace-1)).toBeLessThan(.02)}
},60_000);
/** Push a patch from rest, always just as hard, then let it coast. How fast it goes, and how long and how fast turning it is, next to when it was at rest. */
const push=(name:string,speed:number)=>{
 const p=new Patch({kind:name.split("/")[0]!,shape:shape(name),h:.02,box:[1.6,.5],at:.8,slope:0,round:true}),steps=Math.round(speed/Math.sqrt(1-speed**2)/.1/p.step/4);for(let i=0;i<steps;i++){p.advance(4);p.see();p.push(speed/Math.sqrt(1-speed**2)/steps)}
 let long=0,n=0,gone=0,last=p.see().at;const turned=p.turned,time=p.time;while(p.time<time+3){p.advance(4);const s=p.see(),d=s.at-last;gone+=d-1.6*Math.round(d/1.6);last=s.at;long+=s.long;n++}
 return {speed:gone/(p.time-time),long:long/n/p.start.long,turn:(p.turned-turned)/(p.time-time)/shape(name).turn}
};
test("pushed along, a patch that is handed on gets shorter and turns more slowly",()=>{
 const q=push("passed/0.5",.6);expect(Math.abs(q.speed-.6)).toBeLessThan(.03);expect(Math.abs(q.long-.8)).toBeLessThan(.035);expect(Math.abs(q.turn-.8)).toBeLessThan(.02)
},60_000);
test("among pairs that keep their swing it gets longer",()=>{
 const q=push("alone/1.9",.15);expect(Math.abs(q.speed-.15)).toBeLessThan(.01);expect(q.long).toBeGreaterThan(1.05);expect(q.long).toBeLessThan(1.2)
},60_000);
test("pushed past where its pairs can hold it, a patch loses its light, and below that it doesn't",()=>{
 const left=(speed:number)=>{const p=new Patch({kind:"alone",shape:shape("alone/1.9"),h:.03,box:[1.8,.6],at:.9,slope:0,round:true}),want=speed/Math.sqrt(1-speed**2);let had=0;while(p.time<18){p.advance(4);const t=4*p.step,more=Math.min(.05*t,want-had);p.see();p.soak(t,.55,.85);if(more>0){p.push(more);had+=more}}return p.see().much/p.start.much};
 expect(left(.2)).toBeGreaterThan(.9);expect(left(.4)).toBeLessThan(.5)
},120_000);
test("a steady shift of its phase does nothing but push it, also when it goes round the box",()=>{
 // It goes round 1.6 times, and turns as it should all the way.
 const p=new Patch({kind:"passed",shape:shape("passed/0.5"),h:.025,box:[1.2,.5],at:.6,slope:0,round:true}),half=p.half();p.push(.3/Math.sqrt(1-.09));let gone=0,last=0;while(p.time<6.5){p.advance(4);const s=p.see(),d=s.at-last;gone+=d-1.2*Math.round(d/1.2);last=s.at}
 expect(Math.abs(gone/p.time-.3)).toBeLessThan(.015);expect(Math.abs(p.turned/p.time/shape("passed/0.5").turn-Math.sqrt(.91))).toBeLessThan(.02);expect(Math.abs(p.half()/half-1)).toBeLessThan(.08)
},30_000);
test("the pairs in the middle swing furthest, and none far out",()=>{
 const p=new Patch({kind:"passed",shape:shape("passed/0.5")}),far=(x:number,y:number)=>Math.hypot(...p.pair(x,y));expect(far(0,0)).toBeCloseTo(shape("passed/0.5").far[0]!,0);expect(far(0,.1)).toBeLessThan(far(0,0));expect(far(0,.1)).toBeCloseTo(far(0,-.1),12);expect(far(.5,.3)).toBeLessThan(.02)
});
