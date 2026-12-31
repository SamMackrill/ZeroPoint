import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {WeightWorld} from "../sim/williamson_fleming/weight_world.js";

interface Data{edge:[number,number][];far:[number,number][];need:Record<string,number>;flights:[number,number,number][];pion:number;set:{planck:number;weights:Record<string,number>;read:{light:number;pion:[number,number]}}}
interface Wave{cells:number;h:number;time:number;ahead:number;begin(how:{heavy?:number;speed?:number;flash?:boolean;at?:number}):Wave;step():Wave;look():{right:Float64Array;left:Float64Array}}
interface Pairs{count:number;gone:number;sticks:{p:number;s:number[]}[];shake():Pairs;take(push:number):Pairs;weight(pull:number):number;energy(pull:number):number;advance(dt:number,pull:number):Pairs;settle(pull:number):Pairs}
// The solver is plain JavaScript, so say here what the tests use of it.
const {weight,ahead,pion,reach,Flight,Sea}=WeightWorld as unknown as {
 weight(pull:number):number;ahead(speed:number):number;pion(set:Data["set"],electron:number):number;reach(data:Data,above:number):number;Flight:{new(cells?:number,h?:number):Wave};Sea:{new(count?:number,seed?:number):Pairs}};
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/weight.json","utf8")) as Data;
const middle=(w:Wave)=>{const {right,left}=w.look();return right.reduce((s,q,i)=>s+(q+left[i]!)*i*w.h*w.h,0)};

test("a wave with weight flies at the speed that its two parts make, and without weight only light's speed is left",()=>{
 for(const [speed] of data.flights){
  const w=new Flight(900).begin({speed,at:.35}),from=middle(w);let part=0;for(let i=0;i<200;i++)part+=w.step().ahead/200;
  expect(Math.abs((middle(w)-from)/w.time-speed)).toBeLessThan(.03);expect(Math.abs(part-ahead(speed))).toBeLessThan(.02);expect(w.look().right.reduce((s,q,i)=>s+(q+w.look().left[i]!)*w.h,0)).toBeCloseTo(1,8);if(speed)break
 }
 const light=new Flight(900).begin({heavy:0,flash:true,at:.3}),from=middle(light);for(let i=0;i<200;i++)light.step();expect((middle(light)-from)/light.time).toBeCloseTo(1,6);expect(light.ahead).toBeCloseTo(1,9);
 // With weight, half of a flash that ran one way soon runs the other way, and on average it hardly goes anywhere
 const flash=new Flight(900).begin({flash:true}),start=middle(flash);let part=0;for(let i=0;i<300;i++)part+=flash.step().ahead/300;expect(part).toBeGreaterThan(.6);expect(part).toBeLessThan(.85);expect((middle(flash)-start)/flash.time).toBeLessThan(.6)
});
test("sticks come to rest where weight.py says, each time tipped another way, and only above the edge",()=>{
 for(const [pull,want] of data.edge)expect(weight(pull)).toBeCloseTo(want,5);
 const sea=new Sea(420);for(const pull of [1.2,1.5,2]){
  sea.shake();for(let i=0;i<1200;i++)sea.advance(.1,pull);expect(Math.abs(sea.weight(pull)/weight(pull)-1)).toBeLessThan(.02);const m=sea.weight(pull);sea.settle(pull);expect(sea.weight(pull)).toBeCloseTo(m,4)
 }
 sea.shake();for(let i=0;i<4000;i++)sea.advance(.1,.7);expect(sea.weight(.7)).toBeLessThan(1e-3)
});
test("an electron in a pair's place costs just its weight, and more if it runs",()=>{
 const pull=1.5;for(const push of [.02,.3,.7]){
  const sea=new Sea(3000).settle(pull),before=sea.energy(pull),m=sea.weight(pull);sea.take(push).settle(pull);const p=sea.sticks[sea.gone]!.p;expect(Math.abs((sea.energy(pull)-before)/Math.hypot(p,m)-1)).toBeLessThan(2e-3)
 }
});
test("a pull like a charge's gives the electron its weight just above the edge",()=>{
 for(const [x,ln] of data.far)expect(reach(data,x)).toBeCloseTo(ln,6);
 // The slider in the lab begins at a tenth of a percent, and so do the sums
 expect(data.far[0]![0]).toBeCloseTo(.001,9);expect(reach(data,.001)).toBeCloseTo(97.7178,2);
 for(const [k,energy] of Object.entries(data.set.weights))expect(Math.abs(reach(data,data.need[k]!-1)/Math.log(data.set.planck/energy)-1)).toBeLessThan(2e-3);
 const [read,off]=data.set.read.pion;expect(Math.abs(pion(data.set,data.set.weights.electron!)-read)).toBeLessThan(2*off);expect(pion(data.set,0)).toBe(0)
});
