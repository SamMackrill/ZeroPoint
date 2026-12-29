import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {KnotsWorld as Solver} from "../sim/williamson_fleming/knots_world.js";

interface Pairs{size:number[];off:number[];sites:number;h:number;p:Float32Array;v:Float32Array;g:Float32Array;has:Uint8Array;bare:boolean;energy:number;near:number;place(i:number):number[];push():number;step():number;run(steps:number):Pairs;shake(much:number,seed?:number):Pairs;slide(much:number,turn?:number):Pairs;charges():{q:number;x:number[]}[];down():number;loops(way:number[],how?:{step?:number;most?:number;open?:boolean}):(number[]&{open:boolean})[]}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Pairs:World,link,rounds,colours,toward}=Solver as unknown as {Pairs:{new(p?:{kind?:string;h?:number;bare?:boolean}):Pairs};link(a:number[],b:number[]):number;rounds(a:number[]):number;colours(a:number[]):number;toward(lean:number,turn:number):number[]};
const runs=JSON.parse(readFileSync("sim/williamson_fleming/output/knots.json","utf8")) as {live:Record<string,{energy:number}>;rest:Record<string,{energy:number}>;shape:Record<string,{link:number}>};
const tied=(s:Pairs,lean=1.75)=>{const [a,b]=[.7,3.84].map(t=>s.loops(toward(lean,t))) as unknown as [number[][],number[][]];let l=0;for(const p of a)for(const q of b)l+=link(p,q);return {l,a}};

test("the push is how the energy changes",()=>{
 for(const bare of [false,true]){
  const s=new World({kind:"double",h:.5,bare}).run(3);s.push();const g=Float64Array.from(s.g),was=Float64Array.from(s.p);let seed=1;const roll=()=>{seed=seed*16807%2147483647;return seed/2147483647-.5},way=new Float64Array(3*s.sites);let says=0;
  for(let i=0;i<s.sites;i++){if(!(s.has[i]!&8))continue;const o=3*i,w=[roll(),roll(),roll()],d=w[0]!*was[o]!+w[1]!*was[o+1]!+w[2]!*was[o+2]!;for(let c=0;c<3;c++){way[o+c]=w[c]!-d*was[o+c]!;says-=g[o+c]!*way[o+c]!*s.h**3}}
  const at=(d:number)=>{for(let i=0;i<s.sites;i++){const o=3*i,x=[0,1,2].map(c=>was[o+c]!+d*way[o+c]!),l=Math.hypot(...x);for(let c=0;c<3;c++)s.p[o+c]=x[c]!/l}return s.push()*32*Math.PI**2*Math.SQRT2};
  expect((at(.01)-at(-.01))/.02/says).toBeCloseTo(1,2)
 }
});
test("the energy is right where the pairs round a square point nearly opposite ways too",()=>{
 const s=new World({kind:"one",h:1}),[ox,oy,oz]=s.off as [number,number,number],n=s.sites,i=((n-1)/2)|0,P=(k:number)=>[0,1,2].map(c=>s.p[3*k+c]!),dot=(a:number[],b:number[])=>a.reduce((v,x,c)=>v+x*b[c]!,0);
 // Three of them 120 degrees apart, and only just off one plane
 for(const [k,a] of [[i,0],[i+oy,120],[i+oy+oz,240],[i+oz,0]] as const){const t=a*Math.PI/180,l=Math.hypot(1,3e-8);s.p[3*k]=3e-8/l;s.p[3*k+1]=Math.cos(t)/l;s.p[3*k+2]=Math.sin(t)/l}
 const takes=(a:number[],b:number[],c:number[])=>2*Math.atan2(a[0]!*(b[1]!*c[2]!-b[2]!*c[1]!)+a[1]!*(b[2]!*c[0]!-b[0]!*c[2]!)+a[2]!*(b[0]!*c[1]!-b[1]!*c[0]!),1+dot(a,b)+dot(b,c)+dot(c,a));
 let sky=0;for(let k=0;k<n;k++)for(let c=0;c<3;c++){const a=(c+1)%3,b=(c+2)%3;if(!(s.has[k]!>>a&1)||!(s.has[k]!>>b&1))continue;const A=[ox,oy,oz][a]!,B=[ox,oy,oz][b]!;sky+=(takes(P(k),P(k+A),P(k+A+B))+takes(P(k),P(k+A+B),P(k+B)))**2}
 s.push();expect((s.energy-s.near)*32*Math.PI**2*Math.SQRT2/sky).toBeCloseTo(1,3);expect(sky).toBeGreaterThan(30)
});
test("a ring and the double loop settle with the energy that they had in the runs, and stay linked",()=>{
 const one=new World({kind:"one"}).run(150);expect(one.push()).toBeCloseTo(runs.live["0.3"]!.energy,2);expect(Math.abs(tied(one).l)).toBeCloseTo(1,1);
 const s=new World({kind:"double"}).run(170);expect(s.push()/runs.rest.double!.energy).toBeCloseTo(1,1);const {l,a}=tied(s);expect(Math.abs(l)).toBeCloseTo(runs.shape.double!.link,1);expect(a.map(p=>Math.abs(rounds(p)))).toEqual([2]);
 // Pairs that point nearly straight down lie on two loops
 expect(s.loops(toward(2.88,.7)).map(p=>Math.abs(rounds(p)))).toEqual([1,1]);
 // Shaken, it comes back
 const e=s.energy;s.shake(.25,4);expect(s.charges()).toEqual([]);expect(s.push()).toBeGreaterThan(1.1*e);s.run(250);expect(s.push()/e).toBeCloseTo(1,2);expect(tied(s).a.map(p=>Math.abs(rounds(p)))).toEqual([2]);
 // But if its halves slide apart it falls over into a ring with two twists, and nothing tears. A ring comes back.
 s.slide(2,Math.PI/4);expect(s.push()).toBeGreaterThan(1.2*e);for(let i=0;i<9;i++)expect(s.run(100).charges()).toEqual([]);expect(s.push()/runs.rest.two!.energy).toBeCloseTo(1,1);expect(Math.abs(tied(s).l)).toBeCloseTo(2,1);expect(tied(s).a.map(p=>Math.abs(rounds(p)))).toEqual([1]);
 one.slide(2,Math.PI/4).run(300);expect(one.push()).toBeCloseTo(runs.live["0.3"]!.energy,2)
},120_000);
test("two rings, one above the other, become a double loop",()=>{
 const s=new World({kind:"join"});expect(tied(s).a.map(p=>Math.abs(rounds(p)))).toEqual([1,1]);s.run(260);const {l,a}=tied(s);expect(Math.abs(l)).toBeCloseTo(2,1);expect(a.map(p=>Math.abs(rounds(p)))).toEqual([2]);expect(s.push()/runs.rest.double!.energy).toBeCloseTo(1,1)
},120_000);
test("the loops of a trefoil are trefoils and linked seven times",()=>{const s=new World({kind:"seven",h:.4}).run(150);expect(tied(s).a.map(colours)).toEqual([3]);expect(s.loops(toward(.6,.7)).map(colours)).toEqual([1,1]);expect(Math.abs(tied(s).l)).toBeCloseTo(7,0);expect(s.push()/runs.rest.seven!.energy).toBeCloseTo(1,1)},120_000);
test("a line that can only be followed one way doesn't stop the picture",()=>{const s=new World({kind:"double"}).run(150).shake(.6,5);expect(()=>s.loops(toward(35*Math.PI/180,.7+Math.PI),{open:true})).not.toThrow()},60_000);
test("where pairs are torn, as many plus as minus come up, with lines from one to another",()=>{
 const s=new World({kind:"double"}).run(60);expect(s.loops(toward(1.75,.7),{open:true}).map(p=>p.open)).toEqual([false]);
 const q=s.shake(.9,1).run(40).charges();expect(q.length).toBeGreaterThan(1);expect(q.reduce((s,c)=>s+c.q,0)).toBe(0);
 const open=s.loops(toward(1.75,.7),{open:true}).filter(p=>p.open),near=(x:number[])=>q.reduce((m,c)=>Math.hypot(...c.x.map((v,a)=>v-x[a]!))<Math.hypot(...m.x.map((v,a)=>v-x[a]!))?c:m); // A line from one charge to its neighbour may be too short to follow
 const close=q.filter(c=>c.q>0&&q.some(d=>d.q<0&&Math.hypot(...c.x.map((v,a)=>v-d.x[a]!))<.45)).length;expect(open.length).toBeLessThanOrEqual(q.length/2);expect(open.length).toBeGreaterThanOrEqual(q.length/2-close);
 for(const p of open){const [a,b]=[p.slice(0,3),p.slice(-3)].map(x=>{const c=near(x);expect(Math.hypot(...c.x.map((v,i)=>v-x[i]!))).toBeLessThan(.7);return c.q}) as [number,number];expect(a+b).toBe(0)}
});
test("if a field costs nothing, a ring shrinks until it is gone",()=>{const s=new World({kind:"one"}).run(60);s.bare=true;s.v.fill(0);s.run(60);expect(s.down()).toBe(0);expect(s.loops(toward(1.75,.7))).toEqual([])},60_000);
