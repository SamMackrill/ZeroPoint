import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {AtomWorld as Solver} from "../sim/williamson_fleming/atom_world.js";

interface World{atoms:number;time:number;far:Float64Array;x:Float64Array;y:Float64Array;z:Float64Array;gone:Float64Array;here:number;stiff:number;inertia:number;solved:boolean;
 advance():void;put(far?:number,thrown?:number,line?:boolean):void;light(q:number):void;every(step:number):void;hold(r:number):number;roundSpeed(r:number):number;still(x:number,y:number,z:number,a?:number):number[];
 quantumCloud():{step:number;chance:Float64Array;mean:number}}
interface Options{echo:number[][];nucleus?:number;quantum?:number;any?:boolean;even?:boolean;short?:number;atoms?:number;many?:number;step?:number;random?:()=>number}
// The solver is plain JavaScript, so say here what the tests use of it.
const AtomWorld=Solver as unknown as new(options:Options)=>World;
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/atom.json","utf8")) as {ours:{quantum:number;nucleus:number;short:number};inertia:number;echo:number[][];adds:number[][];runs:Record<string,{mean:number;plain:number;light:number;gone:number}>;track:number[][]};
const echo=data.echo,usual=data.ours.quantum;

/** The same numbers every time */
function dice(seed:number){return ()=>{seed=(seed+0x6D2B79F5)|0;let t=Math.imul(seed^seed>>>15,seed|1);t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296}}
/** How far off the electrons are on average, from 20 T₀ on, and how many are left */
function cloud(options:Omit<Options,"echo">,time=60){const w=new AtomWorld({echo,random:dice(1),...options});let sum=0,count=0,solved=true;while(w.time<time){w.advance();solved&&=w.solved;if(w.time>20)for(let a=0;a<w.atoms;a++)if(!w.gone[a]){sum+=w.far[a]!;count++}}return {mean:sum/count,here:w.here,solved}}

test("the electron's inertia is that of the careful runs",()=>{expect(new AtomWorld({echo,atoms:1}).inertia).toBeCloseTo(data.inertia,4)});
test("the nucleus pulls by the inverse-square law outside the blur, and like a spring inside",()=>{
 const w=new AtomWorld({echo,atoms:1});for(const r of [1,1.5])expect(w.hold(r)*r*4*Math.PI*r*r/data.ours.nucleus).toBeCloseTo(1,5);
 expect(w.hold(0)).toBeCloseTo(.125/(4*Math.PI*6*Math.sqrt(Math.PI)*.12**3),6);expect(w.hold(.1201)/w.hold(.1199)).toBeCloseTo(1-.0002*2*.6*.12/.24**2,3);
 w.put(3,0,true);for(const r of [.8,1.2])expect(-w.still(0,r,0)[1]!*4*Math.PI*r*r).toBeCloseTo(data.ours.nucleus-r*r*r/(r*r+9)**1.5,3)
});
test("thrown round the nucleus with no random light, it falls in just as in the careful run",()=>{
 const w=new AtomWorld({echo,atoms:1}),path=data.track;expect(w.roundSpeed(.6)).toBeCloseTo(.251,3);w.put(.6,.251,true);        // as it was thrown there
 for(let i=1;i<=1500;i++){w.advance();if(i%10===0){const [,x,y,z]=path[i/10]!;expect(Math.hypot(w.x[0]!-x!,w.y[0]!-y!,w.z[0]!-z!)).toBeLessThan(1e-3)}}
 expect(w.far[0]).toBeLessThan(.02)
});
test("thrown from every side, they all fall in alike, and as often as they jump",()=>{
 const w=new AtomWorld({echo,atoms:8,random:dice(2)});w.put(.6,.251);const sides=new Set(Array.from(w.x,v=>v.toFixed(3)));expect(sides.size).toBe(8);
 while(w.time<10-1e-6)w.advance();for(const r of w.far)expect(r).toBeCloseTo(w.far[0]!,6);
 const often=new AtomWorld({echo,atoms:1,step:.005});often.put(.6,.251);while(often.time<10-1e-6)often.advance();expect(often.far[0]).toBeCloseTo(w.far[0]!,2)
});
test("quantum mechanics gives the same cloud as in the careful runs",()=>{
 const w=new AtomWorld({echo,atoms:1});for(const q of [2e-5,1e-4,1e-3]){w.light(q);const c=w.quantumCloud();expect(c.mean/data.runs[`light/${q}`]!.plain).toBeCloseTo(1,2);expect(c.chance.reduce((s,v)=>s+v,0)).toBeCloseTo(1,6)}
});
test("random light holds them up in clouds as big as in the careful runs",()=>{
 for(const [options,name] of [[{quantum:usual},"light/0.00005"],[{quantum:.0005},"light/0.0005"],[{quantum:.0005,even:true},"even/0.0005"],[{quantum:.0005,short:data.ours.short},"long/0.0005"]] as const){
  const {mean,here,solved}=cloud({...options,atoms:60,many:500});expect(solved).toBe(true);expect(here).toBe(60);expect(Math.abs(mean/data.runs[name]!.mean-1)).toBeLessThan(.07)}
},60_000);
test("if chance picks the way, the cloud is wider, and less so the more often they jump",()=>{
 const pull=data.runs["even/0.00005"]!.mean,[seldom,often]=[.02,.005].map(step=>cloud({quantum:usual,any:true,even:true,atoms:40,many:300,step},50).mean/pull);expect(often).toBeGreaterThan(1.02);expect(seldom!).toBeGreaterThan(often!)
},60_000);
test("strong light knocks them out, unless it is the same all over the atom",()=>{
 expect(cloud({quantum:.004,atoms:20,many:300},40).here).toBeLessThan(20);expect(cloud({quantum:.002,even:true,atoms:20,many:300},40).here).toBe(20)
},60_000);
test("every jump is solved, even far out in strong light",()=>{
 const w=new AtomWorld({echo,quantum:.004,atoms:60,many:500,random:dice(1)});while(w.time<6){w.advance();expect(w.solved).toBe(true)}
},60_000);
test("turning the random light down lets them sink",()=>{
 const w=new AtomWorld({echo,quantum:usual,atoms:10,many:300,random:dice(5)});while(w.time<30)w.advance();w.light(0);while(w.time<80)w.advance();expect(Math.max(...w.far)).toBeLessThan(.002)
});
