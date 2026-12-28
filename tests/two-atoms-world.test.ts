import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {TwoAtoms as Solver} from "../sim/williamson_fleming/two_atoms_world.js";

interface Sure{mean:number;error:number}
interface World{pairs:number;time:number;count:number;quiet?:boolean;rod:number|null;x:Float64Array;lone:Float64Array;past:Float32Array;memory:number;pull:Sure;plain:Sure;twist:Sure;together:number[];advance():void;put():void;turn(rod:number):void}
interface Options{echo:number[][];hold?:number;width?:number;apart?:number;shared?:boolean;rod?:number|null;pairs?:number;step?:number;random?:()=>number}
// The solver is plain JavaScript, so say here what the tests use of it.
const TwoAtoms=Solver as unknown as new(options:Options)=>World;
const read=(name:string)=>JSON.parse(readFileSync(`sim/williamson_fleming/output/${name}.json`,"utf8")) as unknown;
const {echo}=read("atom") as {echo:number[][]},{runs}=read("two_atoms") as {runs:Record<string,{pull:number;jumps:number;square:number[];alike:number[];turns:number}>};

/** The same numbers every time */
function dice(seed:number){return ()=>{seed=(seed+0x6D2B79F5)|0;let t=Math.imul(seed^seed>>>15,seed|1);t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296}}
function follow(options:Omit<Options,"echo">,time:number){const w=new TwoAtoms({echo,random:dice(1),...options});while(w.time<time)w.advance();return w}
const near=(got:Sure,want:number)=>{expect(Math.abs(got.mean-want)).toBeLessThan(4*got.error);expect(Math.abs(got.mean)).toBeGreaterThan(5*got.error)};

test("with no random light nothing moves and nothing pulls",()=>{
 const w=new TwoAtoms({echo,pairs:3,random:dice(1)});w.quiet=true;while(w.time<50)w.advance();expect(w.count).toBeGreaterThan(50);expect(Math.max(...w.x.map(Math.abs))).toBe(0);expect(w.pull).toEqual({mean:0,error:0})
});
test("in the same light the atoms pull on each other, as hard as they should",()=>{
 const w=follow({apart:.8},700),q=runs["gap/0.8"]!;near(w.pull,q.jumps);expect(w.pull.error).toBeLessThan(.03);
 // What is taken off comes to nothing on average, but makes the pull harder to see
 expect(Math.abs(w.plain.mean-q.jumps)).toBeLessThan(4*w.plain.error);expect(w.plain.error).toBeGreaterThan(w.pull.error);
 // They lean the same way along the line and opposite ways across it
 expect(w.together[0]).toBeCloseTo(q.alike[0]!,1);expect(w.together[1]).toBeCloseTo(q.alike[1]!,1);expect(w.together[0]).toBeGreaterThan(.15);expect(w.together[1]).toBeLessThan(-.08)
},60_000);
test("further apart they pull less",()=>{near(follow({apart:1},700).pull,runs["gap/1"]!.jumps)},60_000);
test("held more loosely they sway further, and pull harder",()=>{near(follow({apart:.8,hold:.4},700).pull,runs["hold/0.4"]!.jumps)},60_000);
test("in light of their own they push each other away, unless they are close and held loosely",()=>{for(const [hold,name] of [[.54,"own/0.8"],[.4,"loose/0.8"]] as const)near(follow({apart:.8,hold,shared:false,step:.05},400).pull,runs[name]!.jumps)},60_000);
test("the electrons never start jumping to and fro",()=>{
 // Each jump would undo the last, so nothing would damp that. Any slip in the sums makes it grow, slowly at first.
 const w=follow({apart:.8,pairs:2},40_000),at=[0,1,2].map(()=>{w.advance();return Float64Array.from(w.x)}) as [Float64Array,Float64Array,Float64Array];for(let i=0;i<w.x.length;i++)expect(Math.abs(at[0][i]!-2*at[1][i]!+at[2][i]!)).toBeLessThan(2)
},60_000);
test("a rod is twisted towards the line, whichever side of it it points",()=>{
 for(const side of [1,-1]){const w=follow({apart:.8,rod:45*side},1500);near(w.twist,side*runs["rod/45"]!.turns);
  // Each electron has stayed on its rod
  for(let p=0;p<w.pairs;p++){const [a,b,c,d,e,f]=w.x.subarray(6*p,6*p+6);expect([b,c,f]).toEqual([0,0,0]);expect(e!-side*d!).toBeCloseTo(0,9);expect(a).not.toBe(0)}}
},60_000);
test("turning a rod takes its electron along, and the light knows of it",()=>{
 // Few enough jumps for the solver still to remember them all, so together they must have taken each electron to where it is
 const w=new TwoAtoms({echo,rod:30,pairs:4,random:dice(1)}),M=w.memory;for(let i=0;i<100;i++){w.advance();w.turn(30+i)}expect(M).toBeGreaterThan(100);expect(w.rod).toBe(129);
 const slope=Math.tan(129*Math.PI/180);for(let p=0;p<w.pairs;p++)for(const x of [w.x,w.lone]){expect(x[6*p+3]).not.toBe(0);expect(x[6*p+4]!/x[6*p+3]!).toBeCloseTo(slope,9)}
 for(let o=0;o<w.x.length;o++)expect(w.past.subarray(2*o*M,(2*o+1)*M).reduce((s,v)=>s+v,0)).toBeCloseTo(w.x[o]!,5)
});
test("it starts afresh when asked",()=>{const w=follow({pairs:5},60);expect(w.count).toBeGreaterThan(0);w.put();expect([w.time,w.count]).toEqual([0,0]);expect(Math.max(...w.x)).toBe(0);w.advance();expect(Number.isFinite(w.x[0]!)).toBe(true)});
