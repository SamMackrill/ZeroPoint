import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {WholeWorld} from "../sim/williamson_fleming/whole_world.js";

interface Dials{sig:ArrayLike<number>;pi:ArrayLike<number>}
interface Row{n:number;dx:number;dt:number;x:Float64Array;sig:Float64Array;pi:Float64Array;levels:Float64Array;many:number;time:number;twist(turns?:number,wide?:number,at?:number):Row;set(q:Dials):Row;two(q:Dials,gap:number,alike?:boolean):Row;fill():Row;run(steps?:number,o?:{push?:Float64Array|null;rub?:number|Float64Array;soak?:Float64Array|null}):Row;charge():Float64Array;near(at?:number,room?:number):number;middle():number;turns():number;energy():number}
interface World{Row:{new(o?:object):Row};levels(a:Float64Array,n:number):{e:Float64Array;wave(k:number):Float64Array}}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Row,levels}=WholeWorld as unknown as World;
const data=JSON.parse(readFileSync("sim/williamson_fleming/output/whole.json","utf8")) as {set:{rules:object;hole:object};one:Dials&{weighs:number};hole:Dials&{weighs:number};gaps:{gap:number;alike:{weighs:number};other:{weighs:number}}[]};
const empty=new Row(data.set.rules).fill().energy();

test("energies and waves of a small symmetric matrix",()=>{
 const n=12,a=new Float64Array(n*n);for(let i=0;i<n;i++)for(let j=0;j<=i;j++)a[i*n+j]=a[j*n+i]=Math.sin(3*i+7*j+i*j);
 const q=levels(a,n);for(let k=0;k<n;k++){const w=q.wave(k);for(let i=0;i<n;i++){let s=0;for(let j=0;j<n;j++)s+=a[i*n+j]*w[j];expect(s).toBeCloseTo(q.e[k]*w[i],9)}if(k)expect(q.e[k]).toBeGreaterThanOrEqual(q.e[k-1])}
});
test("a part of a turn holds that part of a charge, and a sharp one none",()=>{
 const r=new Row({n:240});for(const t of [-1,.25,.5,1,2])expect(r.twist(t,3).fill().near(0,20)).toBeCloseTo(t,4);
 expect(r.twist(1,.5).fill().near(0,20)).toBeCloseTo(0,9);expect(Math.min(...r.levels.map(Math.abs))).toBeCloseTo(.4511,3)
});
test("one at rest weighs what whole.py says, and stays at rest",()=>{
 const r=new Row(data.set.rules).set(data.one).fill();expect(r.many).toBe(161);expect(r.energy()-empty).toBeCloseTo(data.one.weighs,3);const was=r.near();
 r.run(200);expect(r.time).toBeCloseTo(10,9);expect(r.near()).toBeCloseTo(was,1);expect(Math.abs(r.middle())).toBeLessThan(.01);expect(r.turns()).toBeCloseTo(1,9);expect(r.energy()-empty).toBeCloseTo(data.one.weighs,2)
});
test("two that are alike weigh more when they are close, and one and its opposite less",()=>{
 for(const q of data.gaps.filter(q=>q.gap===6||q.gap===12))for(const k of ["alike","other"] as const)expect(new Row(data.set.rules).two(data.one,q.gap,k==="alike").fill().energy()-empty).toBeCloseTo(q[k].weighs,2);
 const r=new Row(data.set.rules).two(data.one,6,true).fill(),far=()=>{const q=r.charge();let s=0,m=0;for(let i=0;i<r.n;i++)if(r.x[i]>0){s+=q[i];m+=q[i]*r.x[i]}return m/s};const was=far();r.run(300);expect(far()).toBeGreaterThan(was+2)
});
test("an uneven push tears some of a wave from its hole, but nothing from a whole turn",()=>{
 const turn=new Row(data.set.rules).set(data.one).fill(),hole=new Row(data.set.hole).set(data.hole).fill(),steps=240,V=new Float64Array(turn.n);expect(hole.energy()).toBeCloseTo(data.hole.weighs,3);
 for(let k=0;k<steps;k++){const f=.2*Math.sin(Math.PI*(k+.5)/steps)**2;for(let i=0;i<V.length;i++){const x=turn.x[i];V[i]=f*x*Math.tanh(x)*Math.exp(-((x/12)**8))}for(const r of [turn,hole])r.run(1,{push:V})}
 for(const r of [turn,hole])r.run(1200,{rub:.1});expect(turn.turns()).toBeCloseTo(1,9);expect(turn.near(turn.middle(),16)).toBeGreaterThan(.94);expect(hole.near(hole.middle(),10)).toBeLessThan(.9)
});
