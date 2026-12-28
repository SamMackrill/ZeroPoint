import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {FallWorld as Solver} from "../sim/williamson_fleming/fall_world.js";

interface Ball{heavy:number;radius:number;trap:number;shrink:number;at:[number,number];speed:[number,number];turns:number}
interface World extends Ball{time:number;tick:number;k:[number,number];now:Float64Array;advance():void;look():{x:number;y:number;much:number;k:[number,number];time:number}}
interface Kind{new(options?:Partial<Ball>&{wide?:number;step?:number}):World;BOX:[number,number];slow(c:Pick<Ball,"heavy"|"radius">,r:number):[number,number];rate(c:Pick<Ball,"trap"|"shrink">,K:number,k2:number):number;ray(c:Ball,q:number[],time:number,step?:number):number[];stone(c:Ball,q:number[],time:number,step?:number):number[];thrown(c:Ball):number[];launch(c:Ball):[number,number]}
// The solver is plain JavaScript, so say here what the tests use of it.
const Fall=Solver as unknown as Kind;
const {runs}=JSON.parse(readFileSync("sim/williamson_fleming/output/fall.json","utf8")) as {runs:Record<string,{seen:number[][];says:number[][]}>};
const ball=(o:Partial<Ball>={}):Ball=>({heavy:.2,radius:1.2,trap:40,shrink:1,at:[5,0],speed:[0,0],turns:10,...o});
const sent=(c:Ball)=>[...c.at,...Fall.launch(c)],out=(q:number[])=>Math.hypot(q[0]!,q[1]!);
/** Runs the waves until this time, with the ray that goes with them */
function let_go(o:Partial<Ball>&{wide?:number},time:number){const w=new Fall(o),a=w.look();while(w.time<time)w.advance();const b=w.look();return {w,a,b,ray:Fall.ray(w,Fall.ray(w,[...w.at,...w.k],a.time),b.time-a.time)}}

test("its rays are those of the careful runs",()=>{
 for(const [name,o] of [["ball/1",{trap:60}],["ball/0",{trap:60,shrink:0}]] as const){
  // Those are the middle of many rays, so they differ a little from one
  const says=runs[name]!.says.find(r=>r[0]!>12)!,q=Fall.ray(ball(o),sent(ball(o)),says[0]!);expect(Math.abs(q[0]!-says[1]!)).toBeLessThan(.05)}
});
test("waves go where rays do, and no light is lost",()=>{
 for(const [o,time] of [[{at:[-5,0]},20],[{at:[-5,0],shrink:0},14],[{at:[-4.5,0],speed:[0,-.18]},20]] as [Partial<Ball>,number][]){
  const {a,b,ray}=let_go(o,time);expect(Math.hypot(b.x-ray[0]!,b.y-ray[1]!)).toBeLessThan(.15);expect(Math.abs(b.much/a.much-1)).toBeLessThan(.01)}
},60_000);
test("with sizes that shrink as much as light slows, it stays where it is",()=>{
 const {a,b}=let_go({at:[-5,0],shrink:2},25);expect(Math.abs(b.x-a.x)).toBeLessThan(.02);expect(Math.abs(b.y)).toBeLessThan(1e-3)
},60_000);
test("light that goes past turns towards the ball, twice as far as if it were slowed half as much",()=>{
 const {b,ray}=let_go({trap:0,at:[-6,3],wide:.7,heavy:.1},11),turned=(k:number[])=>-Math.atan2(k[1]!,k[0]!);
 expect(turned(ray.slice(2))).toBeGreaterThan(.1);
 // A wide patch turns a little further than a tiny one, because its nearer side turns more than its farther side turns less
 const more=turned(b.k)/turned(ray.slice(2));expect(more).toBeGreaterThan(1.05);expect(more).toBeLessThan(1.2);
 const c=ball({trap:0,heavy:.02,at:[-6.2,4]}),half=ball({...c,heavy:.01});expect(turned(Fall.ray(c,sent(c),12).slice(2))/turned(Fall.ray(half,sent(half),12).slice(2))).toBeCloseTo(2,1)
},60_000);
test("a stone falls as Newton says when the pull is weak",()=>{
 const c=ball({heavy:.0005}),t=30,fell=5-Fall.stone(c,Fall.thrown(c),t)[0]!;expect(fell/(c.heavy/25*t*t/2)).toBeCloseTo(1,2)
});
test("a stone thrown round goes on as general relativity says",()=>{
 // From one closest point to the next. The formula is exact to first order beyond Newton.
 const c=ball({heavy:.0004,radius:.5,at:[4,0]}),near=4,far=6,v=Math.sqrt(c.heavy*2*far/near/(near+far));let q=Fall.thrown({...c,speed:[0,v]}),turned=0,was=0,before=-1,last=0,all=NaN;const h=1;
 for(let i=0;i<20_000;i++){q=Fall.stone(c,q,h,h);const now=Math.atan2(q[1]!,q[0]!);turned+=(now-was+3*Math.PI)%(2*Math.PI)-Math.PI;const go=q[0]!*q[2]!+q[1]!*q[3]!;if(i>2&&before<0&&go>=0){all=turned-(turned-last)*go/(go-before);break}was=now;before=go;last=turned}
 const ahead=all-2*Math.PI;expect(ahead/(6*Math.PI*c.heavy/(2*near*far/(near+far)))).toBeCloseTo(1,1)
});
test("trapped light that shrinks keeps up with the stone, and what keeps its size gets there first",()=>{
 const c=ball(),t=22,stone=out(Fall.stone(c,Fall.thrown(c),t)),shrinks=out(Fall.ray(c,sent(c),t)),stays=ball({shrink:0});
 expect(Math.abs(stone-shrinks)).toBeLessThan(.1);expect(out(Fall.ray(stays,sent(stays),t-6))).toBeLessThan(stone)
});
test("a stone and a ray keep their energy all the way through the ball",()=>{
 const c=ball({at:[3,0],speed:[0,.05]}),energy=(q:number[])=>{const K=Math.exp(Fall.slow(c,out(q))[0]);return Fall.rate(c,K,q[2]!**2+q[3]!**2)},q=sent(c);let p=q;
 for(let i=0;i<40;i++){p=Fall.ray(c,p,1);expect(Math.abs(energy(p)/energy(q)-1)).toBeLessThan(1e-5)}
 const worth=(q:number[])=>{const f=Fall.slow(c,out(q))[0]/2,A=(1+f/2)**4,B=((1-f/2)/(1+f/2))**2;return Math.sqrt(B*(1+(q[2]!**2+q[3]!**2)/A))},s=Fall.thrown(c);let r=s;
 for(let i=0;i<40;i++){r=Fall.stone(c,r,1);expect(Math.abs(worth(r)/worth(s)-1)).toBeLessThan(1e-5)}
});
