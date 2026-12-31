import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {BeatWorld} from "../sim/williamson_fleming/beat_world.js";
import {LoopWorld} from "../sim/williamson_fleming/loop_world.js";

interface Cloud{n:number;middle:[number,number];fits:number;much:Float64Array;put(wide?:number,above?:boolean):Cloud;at(time:number):Cloud;runs(o:number):[number,number]}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Cloud,within,speed,filled}=BeatWorld as unknown as {Cloud:{new(fourier:unknown,o?:object):Cloud};within(r:number):number;speed(r:number):number;filled(r:number,full:number):[number,number]};
const {fourier}=LoopWorld as unknown as {fourier:unknown};
interface Film{wide:number;above:boolean;rows:number[][]}
const {flat,sea}=JSON.parse(readFileSync("sim/williamson_fleming/output/beat.json","utf8")) as {flat:Film[];sea:{rows:number[][];filled:[number,number[][]][]}};

test("the live cloud does what beat.py says",()=>{
 for(const {wide,above,rows} of flat){const c=new Cloud(fourier).put(wide,above);for(const [k,[,x,y,fits]] of (rows.slice(0,24) as [number,number,number,number][]).entries()){c.at(k*Math.PI/4);expect(Math.abs(c.middle[0]-x)).toBeLessThan(.002);expect(Math.abs(c.middle[1]-y)).toBeLessThan(.002);expect(Math.abs(c.fits-fits)).toBeLessThan(.002)}}
});
test("every part of it runs at light speed, and all of them turn together",()=>{
 const c=new Cloud(fourier).put(4),mid=32*c.n+32;for(const [t,x,y] of [[0,1,0],[Math.PI/4,0,1],[Math.PI/2,-1,0],[Math.PI,1,0]] as const){c.at(t);for(const o of [mid,mid+4,mid-3*c.n]){const v=c.runs(o);expect(Math.hypot(v[0]-x,v[1]-y)).toBeLessThan(.2);expect(Math.hypot(...v)).toBeGreaterThan(.95)}}
});
test("after one round it is upside down, and after two it fits",()=>{const c=new Cloud(fourier).put(4);expect(c.at(Math.PI).fits).toBeLessThan(-.99);expect(c.at(2*Math.PI).fits).toBeGreaterThan(.98)});
test("the cloud round a spot is the one from beat.py, and a sea that is nearly full comes near to it",()=>{
 for(const [r,much,fast] of sea.rows as [number,number,number][]){expect(within(r)).toBeCloseTo(much,2);expect(speed(r)/fast).toBeCloseTo(1,3)}
 for(const [full,rows] of sea.filled)for(const [r,much] of rows as [number,number][])expect(Math.abs(filled(r,full)[0]-much)).toBeLessThan(.01);
 for(const r of [.3,1,2.5]){const [much,runs]=filled(r,60);expect(much).toBeCloseTo(within(r),2);expect(runs).toBeCloseTo(1,1)}
 expect(filled(1,.01)[0]).toBeCloseTo(1,6);expect(filled(1,.01)[1]).toBeCloseTo(0,4)
});
