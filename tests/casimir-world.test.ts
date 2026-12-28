import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {CasimirWorld as Solver} from "../sim/williamson_fleming/casimir_world.js";

interface Films{gap?:number;hold?:number;quick?:number;many?:number;seed?:number;lit?:Float32Array[][]}
interface Push{outside:number;between:number;push:number;sure:number}
interface Plates{time:number;count:number;between:number;lit:Float32Array[][];light(m:number):Float32Array[];advance(steps?:number):void;push():Push;at(x:number):[number,number]}
interface Share{energy:number;pull:number}
interface Data{gaps:number[];clear:(number|null)[];balls:Record<string,[number,number][]>;holds:(number|null)[];slow:number[];reach:number[];pairs:Record<string,[number,number][][]>;protons:Record<string,number>}
interface Balls{pull(gap:number,radius:number,through?:number):Share;electric(gap:number,radius:number):{energy:number;push:number};his(gap:number,radius:number):number;real(gap:number,radius:number):Share;pairs(gap:number,radius:number,through?:number,slow?:number):Share;nuclear(d:number):Share}
interface Thrown{gap:number;v:number;moving:number;time:number;nearest:number;over:string;advance(dt:number):void}
interface World{
 Plates:{new(p?:Films):Plates};inside(f:number,p?:Films,step?:number):number;meant(p?:Films):number;spectrum(f:number,quick:number):number;balls(d:Data):Balls;
 Throw:{new(force:(gap:number)=>Share,p?:{gap?:number;energy?:number;close?:number}):Thrown};balance(force:(gap:number)=>{pull:number}):number|null;STEP:number;LENGTH:number
}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Plates,inside,meant,spectrum,balls,Throw,balance,STEP,LENGTH}=Solver as unknown as World;
const data=JSON.parse(readFileSync(new URL("../sim/williamson_fleming/output/casimir.json",import.meta.url),"utf8")) as Data&{plates:Record<string,{sum:number}>};
const two=balls(data),R=data.protons.radius!,NEWTON=160.218;
const net=(through=0)=>(gap:number)=>{const a=two.pull(gap,R,through),b=two.electric(gap,R);return {energy:a.energy+b.energy,pull:a.pull-b.push}};

test("the sum for plates is the same as in the longer runs",()=>{
 for(const [k,p] of Object.entries({usual:{},"gap/0.5":{gap:.5},"gap/2":{gap:2},"film/20":{hold:20},"quick/16":{quick:16}}))expect(meant(p)/data.plates[k]!.sum,k).toBeCloseTo(1,2)
});
test("light pushes the plates together as hard as the sum says, however quick the light that is let in",()=>{
 for(const p of [{},{gap:.5},{hold:3},{quick:14}]){
  const s=new Plates({...p,many:48,seed:3});s.advance(LENGTH-1);const q=s.push(),quick=(p as Films).quick??8;
  expect(Math.abs(q.push-meant(p)),JSON.stringify(p)).toBeLessThan(4*q.sure);expect(q.push).toBeGreaterThan(2*q.sure);
  expect(q.outside/(quick**2/4/Math.PI)).toBeCloseTo(1,1);expect(q.outside-q.between).toBeCloseTo(q.push,6)
 }
},60_000);
test("the random light is as strong at each pitch as it should be",()=>{
 const s=new Plates({many:12}),d=2*Math.PI/LENGTH/STEP;
 for(const k of [400,1200,2600]){let got=0,want=0;for(let i=k;i<k+10;i++){want+=spectrum(i*d,8)*d*24;for(let m=0;m<12;m++)for(const q of s.light(m)){let a=0,b=0;for(let t=0;t<LENGTH;t++){const f=2*Math.PI*((i*t)%LENGTH)/LENGTH;a+=q[t]!*Math.cos(f);b+=q[t]!*Math.sin(f)}got+=2*(a*a+b*b)/LENGTH**2}}expect(Math.abs(got/want-1),String(k)).toBeLessThan(.3)}
},60_000);
test("the picture shows the light that the films meet: it joins up, and goes on as light does",()=>{
 const s=new Plates({many:1,seed:5});s.advance(5000);const h=.5;
 // Next to a film, what goes in on one side and what comes out on the other differ by what the film sends out, the same both ways
 const [a,b]=s.at(-h-STEP),[c,d]=s.at(-h+STEP);expect(Math.abs((a+b)-(c+d))).toBeLessThan(.6);
 const before=[-2,-1.2,1.3,2].map(x=>s.at(x));s.advance(8);
 expect(s.at(-2+.25)[0]).toBeCloseTo(before[0]![0],9);expect(s.at(-1.2-.25)[1]).toBeCloseTo(before[1]![1],9);expect(s.at(1.3+.25)[0]).toBeCloseTo(before[2]![0],9);expect(s.at(2-.25)[1]).toBeCloseTo(before[3]![1],9)
});
test("light that fits builds up between the plates, and the rest is weaker",()=>{
 expect(inside(Math.PI*1.45,{},0)).toBeLessThan(.5);let most=0;for(let f=2;f<3.4;f+=.001)most=Math.max(most,inside(f,{},0));expect(most).toBeGreaterThan(5)
});
test("between the balls that were worked out, the pull is a smooth curve through them",()=>{
 const H=data.protons.hbarc!;
 data.clear.forEach((w,j)=>data.gaps.forEach((g,i)=>{const through=w===null?0:2*Math.PI*R/w,q=two.pull(g*R,R,through),[e,f]=data.balls[w===null?"mirror":String(w)]![i]!;expect(q.energy/(e*H/R),`${j}/${i}`).toBeCloseTo(1,3);expect(q.pull/(f*H/R/R),`${j}/${i}`).toBeCloseTo(1,3)}));
 // The pull is how fast the energy changes, and it only grows as they get closer
 for(const through of [0,.05,.7,40,3000]){let last=0;for(let gap=8;gap>.05;gap*=.97){const q=two.pull(gap,R,through),h=1e-4*gap,slope=(two.pull(gap+h,R,through).energy-two.pull(gap-h,R,through).energy)/2/h;expect(slope/q.pull).toBeCloseTo(1,3);expect(q.pull).toBeGreaterThan(last);last=q.pull}}
});
test("mirrors win close up, by about as much as Fleming hoped, and real protons never do",()=>{
 expect(two.pull(1,R).pull*NEWTON).toBeGreaterThan(200);expect(two.pull(1,R).pull*NEWTON).toBeLessThan(350);expect(two.electric(1,R).push*NEWTON).toBeCloseTo(32.1,0);
 expect(two.his(1,data.protons.his!)*NEWTON).toBeCloseTo(381,0);expect(balance(net())).toBeGreaterThan(1.7);expect(balance(net())).toBeLessThan(1.9);
 expect(balance(gap=>({pull:two.real(gap,R).pull-two.electric(gap,R).push}))).toBeNull();expect(two.pull(1,R).pull/two.real(1,R).pull).toBeGreaterThan(1e6);
 expect(two.nuclear(1.4).energy).toBeLessThan(-20);expect(two.nuclear(.5).pull).toBeLessThan(0)
});
test("a throw goes over the hill if it is hard enough, keeps its energy, and stays slower than light",()=>{
 const f=net(),top=f(balance(f)!).energy;let fastest=0;
 for(const [energy,ends] of [[top-.02,"gone"],[top+.02,"held"]] as const){const s=new Throw(f,{energy});for(let i=0;i<20000&&!s.over;i++){s.advance(1);fastest=Math.max(fastest,Math.abs(s.v));if(s.over!=="held")expect(Math.abs(f(s.gap).energy+s.moving-energy)).toBeLessThan(s.gap>.6?.01:.003*s.moving)}expect(s.over).toBe(ends)}
 // The pull is huge close up. Each of them goes at half this speed, and never faster than light.
 expect(fastest).toBeGreaterThan(1);expect(fastest).toBeLessThan(2);
 expect(()=>new Throw(f,{energy:.2})).toThrow(RangeError);for(const r of [.6,1.2])expect(two.electric(5,r).energy).toBeLessThan(.25)
});
test("the light that builds up between the films is where the page says, and not where it would be between perfect mirrors",()=>{
 // It fits if it goes to and fro and comes back in step, and each film turns it a little: f gap + atan(f/G) is a whole number of half turns
 let peak=0,most=0;for(let f=2;f<3.4;f+=.0005){const v=inside(f,{});if(v>most){most=v;peak=f}}
 const slow=2/STEP*Math.tan(peak*STEP/2);expect(peak+Math.atan(slow/6)).toBeCloseTo(Math.PI,1);expect(peak/2/Math.PI).toBeCloseTo(.432,2);expect(inside(Math.PI,{})).toBeLessThan(1)
});
test("balls that stop the pairs pull as the runs say, and as gently far out as they should",()=>{
 const H=data.protons.hbarc!;
 data.holds.forEach(w=>data.slow.forEach((s,k)=>data.reach.forEach((g,i)=>{const q=two.pairs(g*R,R,w===null?0:2*Math.PI*R/w,s*H/R),[e,f]=data.pairs[w===null?"mirror":String(w)]![k]![i]!;expect(q.energy/(e*H/R),`${w}/${s}/${g}`).toBeCloseTo(1,3);expect(q.pull/(f*H/R/R),`${w}/${s}/${g}`).toBeCloseTo(1,3)})));
 // The pull is how fast the energy changes, more so the closer they are
 for(const through of [0,.7,1.1,20])for(const slow of [0,1,15,120]){let last=0;for(let gap=20;gap>.05;gap*=.95){const q=two.pairs(gap,R,through,slow),h=1e-4*gap,slope=(two.pairs(gap+h,R,through,slow).energy-two.pairs(gap-h,R,through,slow).energy)/2/h;expect(slope/q.pull,`${through}/${slow}/${gap}`).toBeCloseTo(1,3);expect(q.pull).toBeGreaterThan(last);last=q.pull}}
 const beside=(gap:number)=>two.pairs(gap,R,.7,1).pull/two.nuclear(2*R+gap).pull;
 for(const gap of [.5,1,2,3,4,5]){expect(beside(gap)).toBeGreaterThan(.75);expect(beside(gap)).toBeLessThan(1.3)}
 expect(beside(.2)).toBeGreaterThan(3.5);expect(beside(10)).toBeGreaterThan(5);expect(two.pairs(10,R,.7,1).pull/two.electric(10,R).push).toBeCloseTo(.15,2)
});
