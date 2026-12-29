import {beforeAll,expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {HedgehogWorld} from "../sim/williamson_fleming/hedgehog_world.js";

interface World{sites:number;size:number[];half:number[];time:number;dt:number;m:number;count:number;given:number;plates:number[];slid:number[];charges:{q:number;x:number[];v:number[]}[];s:Float32Array;place(i:number):number[];load(state:State):World;run(t:number):World;pushed(field:number[],t:number):World;spin():number[];flows():Float32Array;where():number[];clock():{turn:number;lag:number[]};width(a:number):number;much(i:number):number}
interface Rows{at:number;v:string|Int16Array}
interface State{size:number[];m:number;h:number;hold:number;spin:number;rate:number;rows:Record<string,Rows>}
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/both.json","utf8")) as {states:Record<string,State>;spins:{spin:number;energy:number}[]};
let World:new(p:{size:number[];m:number;h:number;hold:number;dt?:number})=>World,wrap:(a:number)=>number;
// Each solver builds on the one before it in the page. So give them that here.
beforeAll(async()=>{const all=globalThis as Record<string,unknown>;all.HedgehogWorld=HedgehogWorld;all.BothWorld=(await import("../sim/williamson_fleming/both_world.js")).BothWorld;const {AlongWorld}=await import("../sim/williamson_fleming/along_world.js");({World,wrap}=AlongWorld as unknown as {World:typeof World;wrap:typeof wrap})});
const made=(name="small")=>{const s=data.states[name]!,rows:Record<string,Rows>={};for(const [k,{at,v}] of Object.entries(s.rows)){const b=Buffer.from(v as string,"base64");rows[k]={at,v:new Int16Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))}}return new World({size:s.size,m:s.m,h:s.h,hold:s.hold,dt:Math.min(.3,.6/s.rate)}).load({...s,rows})};
const weight=(name="small")=>data.spins.find(r=>r.spin===data.states[name]!.spin)!.energy*data.states[name]!.m,along=(w:World,a:number)=>{const f=w.flows();let t=0;for(let i=a;i<f.length;i+=3)t+=f[i]!;return t};
/** Let it go on, and count the turns of its clock */
const watch=(w:World,t:number,a:number)=>{let turns=0,was=w.clock().turn;const from=w.time,x=w.where()[a]!;while(w.time<from+t){w.run(2*w.dt);const now=w.clock().turn;turns-=wrap(now-was);was=now}const T=w.time-from;return {speed:(w.where()[a]!-x)/T,rate:turns/T}};

test("the plates give it as much as their field says, and it goes on by itself",()=>{
 const w=made(),q=data.states.small!,spin=w.spin()[2]!,still=watch(w,12,0);expect(Math.abs(still.speed)).toBeLessThan(.01);expect(still.rate/q.rate).toBeCloseTo(1,1);
 w.pushed([.02*w.m**2,0,0],56);
 w.run(16);const p=w.given/weight(),says=p/Math.sqrt(1+p*p),a=watch(w,36,0),b=watch(w,36,0);const inside=along(w,0)/w.given;expect(inside).toBeGreaterThan(.85);expect(inside).toBeLessThan(1.05);expect(a.speed/says).toBeGreaterThan(.93);expect(a.speed/says).toBeLessThan(1.05);expect(b.speed/a.speed).toBeGreaterThan(.95);expect(w.spin()[2]!/spin).toBeCloseTo(1,2);
 // Its clock runs slow as Einstein says, and those in front are behind
 const slow=Math.sqrt(1-((a.speed+b.speed)/2)**2);expect((a.rate+b.rate)/2/still.rate).toBeGreaterThan(slow-.012);expect((a.rate+b.rate)/2/still.rate).toBeLessThan(slow+.012);
 const [x,y,z]=w.clock().lag as [number,number,number];expect(-x/(a.speed*q.rate/slow)).toBeGreaterThan(.95);expect(-x/(a.speed*q.rate/slow)).toBeLessThan(1.3);expect(Math.hypot(y,z)).toBeLessThan(.2*Math.abs(x));
 // The grid has gone along with it
 expect(w.slid[0]).toBeGreaterThan(5);expect(Math.hypot(...w.charges[0]!.x)).toBeLessThan(1.5)
},120_000);
test("pushed along its spin it does the same",()=>{const w=made(),q=data.states.small!;w.pushed([0,0,.03*w.m**2],40);w.run(16);const {speed,rate}=watch(w,40,2),p=w.given/weight();expect(speed/(p/Math.sqrt(1+p*p))).toBeGreaterThan(.88);expect(rate/q.rate).toBeLessThan(1-.4*speed**2);const {lag}=w.clock();expect(-lag[2]!).toBeGreaterThan(5*Math.hypot(lag[0]!,lag[1]!))},120_000);
test("the clock is found again when we turn the wave ourselves",()=>{
 const w=made(),before=w.clock(),tilt=.21,{s}=w;expect(Math.hypot(...before.lag)).toBeLessThan(.01);
 // The pairs have turned by more the further along x and z they are. The wave counts that by halves.
 for(let i=0;i<w.sites;i++){const [x,,z]=w.place(i) as [number,number,number],a=tilt*(x-z/2)/2,c=Math.cos(a),d=Math.sin(a),t=4*i,[p,q,r,u]=[s[t]!,s[t+1]!,s[t+2]!,s[t+3]!];s[t]=c*p-d*u;s[t+3]=c*u+d*p;s[t+1]=c*q+d*r;s[t+2]=c*r-d*q}
 const {lag}=w.clock();expect(Math.abs(lag[0]!)).toBeCloseTo(tilt,2);expect(lag[2]!/lag[0]!).toBeCloseTo(-.5,1);expect(Math.abs(lag[1]!)).toBeLessThan(.01)
});
