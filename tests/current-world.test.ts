import {expect,test} from "vitest";
import {CurrentWorld as Solver} from "../sim/williamson_fleming/current_world.js";

interface Beside{high:number;length:number;gone:number;turned:Float64Array;push(x:number,y:number):[number,number];sum(x:number,y:number):[number,number];advance(dt:number):Beside;mark():Beside;rates():{y:number;rate:number}[];compass(y:number):number}
interface Through{aside:number;over:boolean;tall:number;wide:number;at:{x:number;y:number}[];trails:[number,number][][];advance(dt:number):Through}
interface Wheels{time:number;mean(r:number):number;compass(r:number):number;wheel(x:number,y:number):{spin:number};lean(x:number,y:number):[number,number];advance(dt:number):Wheels}
type Options=Record<string,number|string|boolean>;
interface World{Beside:{new(p?:Options):Beside};Through:{new(p?:Options):Through};Wheels:{new(p?:Options):Wheels};magnet(sign:number,field:number):[number,number][]}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Beside,Through,Wheels,magnet}=Solver as unknown as World;
/** How fast the rows of pairs turn, from the nearest to the furthest. Above and below are put together, as they turn opposite ways. */
const turning=(p:Options,seeds=[1,2,3])=>{
 const out=[0,0,0];for(const seed of seeds){const s=new Beside({...p,seed}).advance(8).mark().advance(40),q=s.rates(),n=q.length/2;for(let i=0;i<3;i++)out[i]!+=(q[n+i]!.rate-q[n-1-i]!.rate)/2/seeds.length}return out
};

test("a pair turns half round as a slow charge goes by, whatever its sign",()=>{
 for(const sign of [1,-1]){const s=new Beside({one:true,pull:8,sign}).advance(26),n=s.length,k=s.high*n+n/2;for(const [i,want] of [[k,180],[k-n,-180]] as const)expect(Math.abs(s.turned[i]!*180/Math.PI-want)).toBeLessThan(16)}
});
test("beside a wire with gaps by chance the pairs keep turning, and more slowly further off",()=>{
 const q=turning({});expect(q[0]).toBeGreaterThan(1.4);expect(q[0]).toBeLessThan(2.2);expect(q[1]).toBeGreaterThan(.4);expect(q[1]).toBeLessThan(.8);expect(q[2]).toBeGreaterThan(.2);expect(q[2]).toBeLessThan(.55)
},30_000);
test("the sign of the charges makes no difference to the pairs, but it does to a compass",()=>{
 const [a,b]=[1,-1].map(sign=>turning({sign}));for(let i=0;i<3;i++)expect(b![i]!).toBeCloseTo(a![i]!,1);
 expect(new Beside({sign:-1}).compass(1)).toBe(-new Beside().compass(1))
},30_000);
test("four times as many charges don't make the pairs turn four times as fast",()=>{
 const a=turning({}),b=turning({crowd:4});expect(b[0]!/a[0]!).toBeLessThan(1.5);expect(new Beside({crowd:4}).compass(1)/new Beside().compass(1)).toBe(4)
},30_000);
test("with even gaps, or neighbours that twist hard, the pairs don't keep turning",()=>{
 for(const v of turning({gaps:"even"}))expect(Math.abs(v)).toBeLessThan(.1);const q=turning({twist:4},[1,2]);expect(q[0]).toBeLessThan(.9);expect(Math.abs(q[2]!)).toBeLessThan(.2)
},30_000);
test("the push of a row comes from a table that moves along with it",()=>{
 const s=new Beside({seed:7});s.gone=3.37;for(const [x,y] of [[10.5,.5],[40.5,1.5],[1.5,-2.5]] as const){const a=s.push(x,y),b=s.sum(x-3.37,Math.abs(y));expect(a[0]).toBeCloseTo(b[0],2);expect(a[1]).toBeCloseTo(b[1]*Math.sign(y),2)}
});
test("spinning pairs sweep plus and minus charges to the same side, and a magnet doesn't",()=>{
 // Left of their way is −x
 const go=(p:Options)=>new Through({many:120,seed:3,...p}).advance(18).aside;expect(go({spin:1})).toBeLessThan(-.6);expect(go({spin:1,sign:-1})).toBeLessThan(-.6);expect(go({spin:-1})).toBeGreaterThan(.6);
 expect(magnet(1,.02).at(-1)![0]).toBeGreaterThan(1);expect(magnet(-1,.02).at(-1)![0]).toBeLessThan(-1)
},30_000);
test("wheels between the pairs spin as a compass says",()=>{
 for(const p of [{},{sign:-1},{crowd:2},{gaps:"even"}] as Options[]){const s=new Wheels(p).advance(24);for(const r of [.55,1.05,2.05,3.05])expect(s.mean(r)/s.compass(r)).toBeCloseTo(1,1);expect(s.wheel(3,1).spin*s.wheel(3,-1).spin).toBeLessThan(0)}
},30_000);
test("news of the current spreads from wheel to wheel at light speed",()=>{
 const s=new Wheels().advance(2);expect(Math.abs(s.mean(1))).toBeGreaterThan(1e-3);expect(Math.abs(s.mean(3))).toBeLessThan(1e-4)
});
test("the tracks of charges stay short, and it ends even if one is stuck",()=>{
 const s=new Through({seed:6});for(let t=0;t<61;t+=.5)s.advance(.5);const was=s.trails.map(q=>q.length);expect(Math.max(...was)).toBeLessThanOrEqual(500);expect(s.over).toBe(true);
 s.trails.forEach((q,m)=>{expect(q[0]).toEqual([0,-4]);const l=q.at(-1)!,c=s.at[m]!,out=l[1]>s.tall+3||Math.abs(l[0])>s.wide;if(!out)expect(Math.hypot(l[0]-c.x,l[1]-c.y)).toBeLessThan(.2)});
 s.advance(1);s.trails.forEach((q,m)=>{const l=q.at(-1)!;if(l[1]>s.tall+3||Math.abs(l[0])>s.wide)expect(q.length).toBe(was[m])})
},30_000);
