import {beforeAll,expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {HedgehogWorld} from "../sim/williamson_fleming/hedgehog_world.js";

interface World{sites:number;size:number[];half:number[];time:number;dt:number;hold:number;m:number;count:number;charges:{q:number;x:number[]}[];p:Float32Array;w:Float32Array;u:Float32Array;e:Float32Array;s:Float32Array;v:Float32Array;q:Float32Array;f:Float32Array;g:Float32Array;off:number[];place(i:number):number[];load(state:State):World;others(f:Float32Array,g:Float32Array):void;run(t:number):World;spin():number[];around():number;magnetism(x:number[]):number[];pointing(i:number,ahead?:number):number[];bare():World;jolt(much:number,seed?:number):World;wide():number;much(i:number):number;find():{q:number}[];energy():number}
interface Rows{at:number;v:string|Int16Array}
interface State{off:number;size:number[];m:number;h:number;hold:number;spin:number;rate:number;g:number;magnet:number[];wave:number;rows:Record<string,Rows>}
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/both.json","utf8")) as {states:Record<string,State>;spins:{spin:number;energy:number}[]};
let World:new(p:{size:number[];m:number;h:number;hold:number;dt?:number})=>World;
// The solver builds on hedgehog_world.js, which comes just before it in the page. So give it that here.
beforeAll(async()=>{(globalThis as Record<string,unknown>).HedgehogWorld=HedgehogWorld;const {BothWorld}=await import("../sim/williamson_fleming/both_world.js");World=(BothWorld as unknown as {World:typeof World}).World});
const opened=(name:string):State=>{const s=data.states[name]!,rows:Record<string,Rows>={};for(const [k,{at,v}] of Object.entries(s.rows)){const b=Buffer.from(v as string,"base64");rows[k]={at,v:new Int16Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))}}return {...s,rows}};
const made=(name="small")=>{const s=opened(name);return new World({size:s.size,m:s.m,h:s.h,hold:s.hold,dt:Math.min(.3,.6/s.rate)}).load(s)};

test("what the wave does to the rest is how the energy changes",()=>{
 const w=made(),K=w.hold**2,{s,p,u,off,sites}=w,has=(w as unknown as {has:Uint8Array}).has;
 const energy=()=>{let t=0;for(let i=0;i<sites;i++){const a=4*i,o=3*i;t+=K/2*(p[o]!**2+p[o+1]!**2+p[o+2]!**2)*w.much(i);for(let k=0;k<3;k++){if(!(has[i]!>>k&1))continue;const j=4*(i+off[k]!),l=12*i+4*k,U=u[l]!,A=-u[l+1]!,B=-u[l+2]!,C=-u[l+3]!,[x,y,z,q]=[s[j]!,s[j+1]!,s[j+2]!,s[j+3]!];t+=((U*x-A*y-B*z-C*q-s[a]!)**2+(U*y+A*x+B*q-C*z-s[a+1]!)**2+(U*z+B*x+C*y-A*q-s[a+2]!)**2+(U*q+C*x+A*z-B*y-s[a+3]!)**2)/2}}return t};
 const f=new Float32Array(9*sites),g=new Float32Array(3*sites),v=w.v.slice(),was=s.slice();(w as unknown as {damp:Float32Array}).damp.fill(0);w.others(f,g);w.v.set(v);s.set(was);
 const n=w.size[0]!,i=((n/2+1)*n+n/2)*n+n/2+1,h=2e-3,slope=(set:(d:number)=>void)=>{set(h);const a=energy();set(-h);const b=energy();set(0);return (a-b)/2/h};
 for(let c=0;c<4;c++){const o=s[4*i+c]!;expect(w.q[4*i+c]!).toBeCloseTo(-slope(d=>{s[4*i+c]=o+d}),1)}
 for(let c=0;c<3;c++){const o=p[3*i+c]!;expect(g[3*i+c]!*w.m**2).toBeCloseTo(-slope(d=>{p[3*i+c]=o+d}),1)}
 // A wheel turns by e: u becomes u times half of that
 for(let a=0;a<3;a++)for(let c=0;c<3;c++){const l=12*i+4*a,o=Array.from(u.slice(l,l+4)) as [number,number,number,number];expect(f[9*i+3*a+c]!).toBeCloseTo(-slope(d=>{const x=[Math.cos(d/2),0,0,0];x[c+1]=Math.sin(d/2);const [q,X,Y,Z]=x as [number,number,number,number],[a0,a1,a2,a3]=o;u[l]=q*a0-X*a1-Y*a2-Z*a3;u[l+1]=q*a1+X*a0-Y*a3+Z*a2;u[l+2]=q*a2+Y*a0-Z*a1+X*a3;u[l+3]=q*a3+Z*a0-X*a2+Y*a1}),1)}
});
test("it stays together, turns steadily and keeps its charge and spin",()=>{
 const w=made(),s=data.states.small!,j=w.spin(),r=w.wide(),i=((w.half[0]!+2.5|0)*w.size[1]!+(w.half[1]!+.5|0))*w.size[2]!+(w.half[2]!+.5|0),way=()=>{const [x,y]=w.pointing(i) as [number,number];return Math.atan2(y,x)};
 expect(j[2]!/s.spin).toBeCloseTo(1,1);expect(w.around()/s.spin).toBeGreaterThan(.88);let turned=0,was=way();const T=30;while(w.time<T){w.run(w.dt);const a=way(),d=a-was;turned+=d-2*Math.PI*Math.round(d/2/Math.PI);was=a}
 expect(-turned/T/s.rate).toBeCloseTo(1,1);expect(w.spin()[2]!/j[2]!).toBeCloseTo(1,3);expect(w.wide()/r).toBeCloseTo(1,1);expect(w.around()/s.spin).toBeGreaterThan(.85);expect(w.find().map(c=>c.q)).toEqual([1])
},60_000);
test("its energy counts the wave, comes to what the careful runs say, and stays the same",()=>{
 const w=made() as World&{energy():number},{m,spin}=data.states.small!,all=w.energy(),{s,v}=w,was=[s.slice(),v.slice()] as const;expect(all/m/data.spins.find(r=>r.spin===spin)!.energy).toBeGreaterThan(.93);expect(all/m/data.spins.find(r=>r.spin===spin)!.energy).toBeLessThan(1.02);
 v.fill(0);const still=w.energy();expect(all-still).toBeCloseTo(was[1].reduce((t,x)=>t+x*x/2,0),3);s.fill(0);expect(w.energy()).toBeLessThan(still-1);s.set(was[0]);v.set(was[1]);w.run(20);expect(w.energy()/all).toBeGreaterThan(.97);expect(w.energy()/all).toBeLessThan(1.03)
},60_000);
test("it starts out even, so that nothing moves it to one side",()=>{const w=made().run(6),n=w.size[0]!,at=(x:number,y:number,z:number)=>w.much((x*n+y)*n+z);let off=0,most=0;for(let x=0;x<n;x++)for(let y=0;y<n;y++)for(let z=0;z<n;z++){const a=at(x,y,z);most=Math.max(most,a);off=Math.max(off,Math.abs(a-at(n-1-y,x,z)))}expect(off/most).toBeLessThan(.02);expect(Math.hypot(...w.charges[0]!.x.slice(0,2))).toBeLessThan(.02)},60_000);
test("the magnet is as strong as in the careful runs, with its north end up",()=>{const w=made(),d=data.states.small!.magnet[2]!;for(const r of [8,9]){const [x,y,z]=w.magnetism([0,0,r]) as [number,number,number];expect(z*2*Math.PI*r**3/d).toBeGreaterThan(.8);expect(z*2*Math.PI*r**3/d).toBeLessThan(1.2);expect(Math.hypot(x,y)).toBeLessThan(.05*z);expect(w.magnetism([r,0,0])[2]!).toBeLessThan(0)}});
test("without the charge the pairs turn as much, but no energy runs round",()=>{const w=made(),j=w.spin()[2]!,a=w.around();w.bare();expect(w.spin()[2]!/j).toBeCloseTo(1,6);expect(Math.abs(w.around()/a)).toBeLessThan(.005);w.run(12);expect(w.spin()[2]!/j).toBeCloseTo(1,2);expect(Math.abs(w.around()/a)).toBeLessThan(.005);expect(w.find()).toEqual([])},60_000);
test("jolted, it still keeps its spin",()=>{const w=made().jolt(.15,1),j=w.spin()[2]!,a=w.around();w.run(30);expect(w.spin()[2]!/j).toBeCloseTo(1,2);expect(w.around()/a).toBeGreaterThan(.9);expect(w.find().map(c=>c.q)).toEqual([1])},60_000);
test("the walls take the field of a weak charge to come from one end of its wave",()=>{
 const w=made("electron") as World&{source(c:{x:number[]}):number[];field(x:number[]):number[]},{off}=data.states.electron!,c=w.charges[0]!,[x,y,z]=w.source(c) as [number,number,number];expect(Math.abs(off)).toBeGreaterThan(3);expect(z-c.x[2]!).toBeCloseTo(off,1);expect(Math.hypot(x-c.x[0]!,y-c.x[1]!)).toBeLessThan(.2);
 // Near the walls the field is about that of one charge (their mean), off by that much (the rest)
 const far=16,at=(s:number)=>w.field([0,0,s*far])[2]!*s*far**2,way=Math.sign(off),one=(at(way)+at(-way))/2,rest=(at(way)-at(-way))*far/4;expect(Math.abs(one-1)).toBeLessThan(.2);expect(Math.abs(rest/Math.abs(off)-1)).toBeLessThan(.25)
});
test("one as weakly charged as an electron lasts too",()=>{const w=made("electron"),j=w.spin()[2]!,r=w.wide();w.run(8);expect(w.spin()[2]!/j).toBeCloseTo(1,2);expect(w.wide()/r).toBeCloseTo(1,1);expect(w.charges.map(c=>c.q)).toEqual([1]);expect(Math.hypot(...w.charges[0]!.x)).toBeLessThan(1.3)},120_000);
