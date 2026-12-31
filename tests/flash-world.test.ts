import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {FlashWorld} from "../sim/williamson_fleming/flash_world.js";

interface Data{size:[number,number][];real:number[][];off:number;fit:number[];set:{muon:number;shares:number[];weights:number[]}}
interface Pair{wide:number;part:number;way:number;x:number;turn:number;age:number;life:number}
interface Swarm{all:Pair[];fill(many:number,finest:number,way:number):Swarm;advance(dt:number,finest:number,way:number):Swarm}
// The solver is plain JavaScript, so say here what the tests use of it.
const {sideways,share,pairs,rounds,wider,aslant,curve,off,Swarm,halves}=FlashWorld as unknown as {
 sideways(x:number):number;share(u:number):number;pairs(fine:number):number;rounds(x:number):number;wider(width:number):[number,number];aslant(u:number,angle:number):number;curve(data:Data,sharp:number,weight:number):number[];off(data:Data,lines:number[][]):number;Swarm:{new(seed?:number):Swarm};halves(p:Pair):[[number,number],[number,number]]};
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/flash.json","utf8")) as Data;

test("pairs open as wide as flash.py says, and share the energy so that all of it is used",()=>{
 for(const [x,much] of data.size)expect(sideways(x)/much).toBeCloseTo(1,2);
 let sum=0;for(let i=0;i<100;i++)sum+=share((i+.5)/100)/100;expect(sum).toBeCloseTo(1,3);expect(share(.5)).toBeCloseTo(.75,9);expect(share(0)/share(.5)).toBeCloseTo(2,9);
 // Ten times finer adds the same amount each time
 expect((pairs(1e4)-pairs(1e3))/(pairs(1e3)-pairs(1e2))).toBeCloseTo(1,3);
 // Counted by width or by push, the same part of the pairs goes round
 const [all,round]=wider(.01),fine=2*Math.exp(-.577216)/.01,a=fine*fine/(1+fine*fine);expect(all/pairs(fine)).toBeCloseTo(1,1);expect(round).toBeCloseTo(1-a/(2/3*Math.log(1+fine*fine)+a/3),1);expect(wider(1e-5)[1]).toBeGreaterThan(.9);expect(rounds(.01)).toBeGreaterThan(.99);expect(rounds(1)).toBeCloseTo(.577,2)
});
test("the readings fit pairs that weigh as much as a muon does, and not pairs without weight",()=>{
 const far=(w:number)=>off(data,[0,1,2].map(k=>curve(data,k,w)));
 expect(far(data.set.muon)).toBeCloseTo(data.off,0);curve(data,0,data.set.muon).forEach((v,i)=>expect(v).toBeCloseTo(data.real[0]![i]!,1));
 for(const w of [0,.05,.16,.2])expect(far(w)).toBeGreaterThan(far(data.fit[0]!)+15);expect(far(data.fit[0]!)).toBeCloseTo(data.fit[3]!,0)
});
test("the pairs in the picture come as often as the sums say, and go round as the light turns",()=>{
 const swarm=new Swarm().fill(4000,.01,1);expect(swarm.all).toHaveLength(4000);expect(swarm.all.every(p=>p.way>=0&&p.wide>=.01&&p.wide<=4)).toBe(true);
 const go=swarm.all.filter(p=>p.way);expect(Math.abs(go.length/4000-wider(.01)[1])).toBeLessThan(.04);const near=go.filter(p=>p.part>.4&&p.part<.6).length/go.length,wide=swarm.all.filter(p=>p.wide>1).length/swarm.all.filter(p=>p.wide<.1).length;
 expect(near).toBeGreaterThan(.13);expect(near).toBeLessThan(.17);let a=0,b=0;for(let i=0;i<400;i++){const x=.01*400**((i+.5)/400);if(x>1)a+=sideways(x);if(x<.1)b+=sideways(x)}expect(Math.abs(wide/(a/b)-1)).toBeLessThan(.2);
 // The half with more energy stays nearer to the middle, and the two are always on opposite sides
 const p={...go[0]!,part:.8,age:.5,life:1,wide:1},[e,q]=halves(p);expect(Math.hypot(...e)).toBeCloseTo(.2,9);expect(Math.hypot(...q)).toBeCloseTo(.8,9);expect(e[0]*q[0]+e[1]*q[1]).toBeLessThan(0);
 const later=halves({...p,age:.51})[1];expect(q[0]*later[1]-q[1]*later[0]).toBeGreaterThan(0);const back=halves({...p,way:-1,age:.51})[1],from=halves({...p,way:-1})[1];expect(from[0]*back[1]-from[1]*back[0]).toBeLessThan(0);
 const one=swarm.fill(50,.01,0);for(let i=0;i<200;i++)one.advance(.05,.01,0);expect(one.all).toHaveLength(50);expect(new Set(one.all.map(p=>p.way)).size).toBe(1);
 const flat=new Swarm(3).fill(6000,.01,0).all,part=wider(.01)[1];expect(Math.abs(flat.filter(p=>Math.abs(Math.cos(p.turn))>Math.SQRT1_2).length/6000-.5-part/2/Math.PI)).toBeLessThan(.02);expect(aslant(.5,0)).toBe(0);expect(aslant(0,1)).toBeCloseTo(1,9)
});
