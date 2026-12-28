import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {ShadowWorld as Solver} from "../sim/williamson_fleming/shadow_world.js";

interface Kind{takes:number;gives:number;stiff:number}
interface World{time:number;at:[number,number][];speed:[number,number][];sums:[number,number][];taken:number[];energy:Float32Array;gathered:number;weight:number;gap:number;now:Float32Array;advance():void}
interface Maker{new(options?:{kinds?:(Kind|null)[];apart?:number;from?:"round"|"left";seed?:number;weight?:number}):World;BOX:[number,number];ACROSS:number;DOWN:number;POINT:number;STEP:number}
// The solver is plain JavaScript, so say here what the tests use of it.
const Shadow=Solver as unknown as Maker;
const {live,ours}=JSON.parse(readFileSync("sim/williamson_fleming/output/shadow.json","utf8")) as {live:{apart:number[];kinds:Record<string,number[][][]>};ours:{takes:number;stiff:number}};
const keep:Kind={takes:ours.takes,gives:0,stiff:0},even:Kind={...keep,gives:1},mirror:Kind={takes:0,gives:0,stiff:ours.stiff};
const says=(kind:string,apart:number)=>live.kinds[kind]!.at(-1)![live.apart.indexOf(apart)]!;
/** Lets the light spread, then adds up what it does for this long */
function watch(options:ConstructorParameters<Maker>[0],time:number,warm=24){
 const w=new Shadow(options);while(w.time<warm)w.advance();const sums=w.sums.map(s=>[...s]),taken=[...w.taken],from=w.time;w.energy.fill(0);w.gathered=0;while(w.time<from+time)w.advance();const T=w.time-from;
 return {w,push:w.sums.map((s,k)=>(s[0]-sums[k]![0]!)/T),took:w.taken.map((q,k)=>(q-taken[k]!)/T),light:(x:number,y:number,wide=1)=>{let s=0,n=0;for(let j=0;j<Shadow.DOWN;j++)for(let i=0;i<Shadow.ACROSS;i++)if(Math.abs((i+.5)*Shadow.POINT-Shadow.BOX[0]/2-x)<wide/2&&Math.abs((j+.5)*Shadow.POINT-Shadow.BOX[1]/2-y)<wide/2){s+=w.energy[j*Shadow.ACROSS+i]!;n++}return s/n/w.gathered}}
}

test("random light in an empty sheet has an energy of 1 on each λ₀²",()=>{
 const {light}=watch({kinds:[null,null]},160);const spots=[[0,0],[-5,2.5],[5,-2.5],[-5,-2.5],[5,2.5]].map(([x,y])=>light(x!,y!,3)),mean=spots.reduce((a,b)=>a+b)/spots.length;expect(Math.abs(mean-1)).toBeLessThan(.08);for(const s of spots)expect(Math.abs(s/mean-1)).toBeLessThan(.2)
},60_000);
test("bodies that keep light take in what the sum says, and stand in each other's shadow",()=>{
 const {push,took,light}=watch({kinds:[keep,keep],apart:2.5,seed:3},500),f=says("keep",2.5);
 for(const k of [0,1])expect(Math.abs(took[k]!/f[2]!-1)).toBeLessThan(.06);
 const pull=(push[0]!-push[1]!)/2;expect(pull).toBeGreaterThan(.08);expect(Math.abs(pull-f[0]!)).toBeLessThan(.07);
 expect(light(0,0,.6)).toBeLessThan(.75*light(0,4))
},120_000);
test("bodies that give back as much, and mirrors, leave no shadow behind and take nothing on the whole",()=>{
 const a=watch({kinds:[even,even],seed:2},300);for(const q of a.took)expect(Math.abs(q)).toBeLessThan(.12);expect(Math.abs(a.light(0,0,1.5)-1)).toBeLessThan(.15);
 const b=watch({kinds:[mirror,mirror],seed:2},100);expect(b.took).toEqual([0,0])
},120_000);
test("light from the left pushes the first one harder than the one behind it",()=>{
 const {push,light}=watch({from:"left"},60);expect(push[0]).toBeGreaterThan(1);expect(push[1]).toBeLessThan(.5*push[0]!);expect(light(2,0)).toBeLessThan(.3*light(-6,0));expect(light(2,3.4,.8)).toBeGreaterThan(light(2,0))
},60_000);
test("bodies that are free go where the push takes them, as heavy as we say",()=>{
 const w=new Shadow({weight:40,seed:5});for(let i=0;i<800;i++)w.advance();
 for(const k of [0,1]){expect(w.speed[k]![0]*40).toBeCloseTo(w.sums[k]![0],9);expect(w.at[k]![0]).not.toBe([-2,2][k])}
 expect(w.gap).toBeCloseTo(Math.hypot(w.at[0]![0]-w.at[1]![0],w.at[0]![1]-w.at[1]![1]),12);
 const still=new Shadow({seed:5});for(let i=0;i<800;i++)still.advance();expect(still.gap).toBe(4);expect(still.at).toEqual([[-2,0],[2,0]])
},60_000);
test("a body that shines leaves nothing shining behind when it moves",()=>{
 const w=new Shadow({kinds:[even,null],seed:3}) as World&{push:Float32Array;where:Int32Array;put():void};for(let i=0;i<80;i++)w.advance();
 const before=new Set(w.where);w.at[0]![0]+=.25;w.put();w.advance();const now=new Set(w.where),left=[...before].filter(q=>!now.has(q));expect(left.length).toBeGreaterThan(10);for(const q of left)expect(w.push[q]).toBe(0)
});
test("the same seed gives the same light",()=>{
 const run=(seed:number)=>{const w=new Shadow({seed});for(let i=0;i<200;i++)w.advance();return w.now[100*Shadow.ACROSS+100]};expect(run(4)).toBe(run(4));expect(run(4)).not.toBe(run(5))
});
