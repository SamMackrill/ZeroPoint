import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {SameWorld} from "../sim/williamson_fleming/same_world.js";

type Row=[number,number,number];
interface Data{alone:Record<string,Row[]>;trains:Record<string,Row[]>;pair:Row[];held:Row[];set:{wide:number}}
interface Found{electrons:number;holes:number;energy:number;much:Float64Array}
// The solver is plain JavaScript, so say here what the tests use of it.
const {count,turn,train,soft,held,two,chance,ways}=SameWorld as unknown as {
 count(dials:Float64Array):Found;turn(shape:string,x:number,wide:number):number;train(turns:number,shape:string,wide:number,size?:number):{electrons:number;holes:number};soft(x:number,at?:number,wide?:number):number;
 held(wide:number):{ripples:number;part:number};two(apart:number):number;chance(x:number,y:number,apart:number):number;ways(k:number):[number,number][]};
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/same.json","utf8")) as Data;
const ring=(f:(x:number)=>number,size=4096)=>Float64Array.from({length:size},(_,i)=>f((i+.5)/size-.5));

test("a soft whole turn is one electron, and other whole turns bring pairs along",()=>{
 const one=count(ring(x=>turn("soft",x,.02)));expect(one.electrons).toBeCloseTo(1,9);expect(one.holes).toBeCloseTo(0,9);
 // Every place below zero is still full, and above zero one wave is spread over the lowest places
 expect(Math.min(...one.much.slice(100,2048))).toBeCloseTo(1,6);expect(one.much.slice(2048).reduce((s,v)=>s+v,0)).toBeCloseTo(1,6);
 for(const shape of ["round","hard"]){const q=count(ring(x=>turn(shape,x,.02)));expect(q.electrons-q.holes).toBeCloseTo(1,3);expect(q.holes).toBeGreaterThan(.02);expect(q.holes).toBeLessThan(.09)}
 for(const shape of ["soft","round","hard"])for(const [turns,electrons,holes] of data.trains[shape]!.filter((_,i)=>i%5===0)){const q=train(turns,shape,data.set.wide);expect(q.electrons).toBeCloseTo(electrons,3);expect(q.holes).toBeCloseTo(holes,3)}
});
test("a flash has no charge, and an electron beside a hole is a flash",()=>{
 const flash=count(ring(x=>2*Math.PI*.4*Math.exp(-((x*60)**2)/2)*Math.cos(x*180)));expect(flash.electrons).toBeCloseTo(flash.holes,6);expect(flash.electrons).toBeGreaterThan(.2);
 const pair=(d:number)=>count(ring(x=>soft(x,-d/2,.004)-soft(x,d/2,.004),8192));expect(pair(.3).electrons).toBeGreaterThan(.97);expect(pair(.004).electrons).toBeLessThan(.35);expect(pair(0).electrons).toBeCloseTo(0,9);expect(pair(.05).electrons).toBeCloseTo(pair(.05).holes,2)
});
test("an electron is a whole turn and ripples, and the smallest ripple is one pair",()=>{
 for(const [wide,ripples,part] of data.held){expect(held(wide).ripples).toBeCloseTo(ripples,5);expect(held(wide).part).toBeCloseTo(part,5)}
 const wide=.05,found=count(ring(x=>turn("soft",x,wide)));expect(.5/found.energy).toBeCloseTo(1-held(wide).part,5);
 for(const k of [1,4,9]){expect(ways(k)).toHaveLength(k);for(const [hole,place] of ways(k)){expect(place-hole).toBe(k);expect(hole).toBeLessThan(0);expect(place).toBeGreaterThanOrEqual(0)}}
});
test("two whole turns cost twice as much in one place, and their electrons are never found together",()=>{
 for(const [apart,cost] of data.pair)expect(two(apart)).toBeCloseTo(cost,6);
 for(const apart of [0,2,6]){let sum=0;for(let x=-100;x<100;x+=.25)for(let y=-100;y<100;y+=.25)sum+=chance(x,y,apart)/16;expect(sum).toBeGreaterThan(.95);expect(sum).toBeLessThan(1.01);expect(chance(1.3,1.3,apart)).toBe(0)}
});
