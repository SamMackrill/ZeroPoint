import {expect,test} from "vitest";
import {KindsWorld as Solver} from "../sim/williamson_fleming/kinds_world.js";

type Point=number[];
interface Forces{electric:Point;matter:Point;all:Point;push:number;pull:number;strands:{i:number;j:number;electric:number;matter:number}[]}
interface Sea{many:number;at:Point[];kind:number[];bodies:Point[];x:Float32Array;v:Float32Array;f:Float32Array;T:Float32Array;energy:number;time:number;power(y:Float32Array,p:number):Float32Array;pull():void;advance():void}
interface World{ends(turn:number,tilt:number,at?:Point,size?:number):[Point,Point];forces(left:Point[],right:Point[],kinds:number[],matter?:number):Forces;Sea:{new(options?:{apart?:number;matter?:number;ease?:number;seed?:number;holes?:boolean}):Sea;LONG:number;WIDE:number;HIGH:number}}
// The solver is plain JavaScript, so say here what the tests use of it.
const {ends,forces,Sea}=Solver as unknown as World;
const size=(v:Point)=>Math.hypot(...v);

test("one of each kind don't feel each other, however they turn",()=>{
 for(let i=0;i<30;i++){const f=forces(ends(i,.3*i%1.5),ends(2.1*i,-.4*i%1.5,[1.2+i*.1,.2,0]),[-1,1]);expect(size(f.all)).toBeLessThan(1e-12);expect(f.push).toBeGreaterThan(0);expect(f.push).toBeCloseTo(f.pull,12);for(const s of f.strands)expect(s.electric).toBeCloseTo(-s.matter,12)}
});
test("side by side the electric ends pull and the matter ends push, or the other way round",()=>{
 const f=forces(ends(Math.PI/2,0),ends(Math.PI/2,0,[1.5,0,0]),[-1,1]);expect(f.electric[0]).toBeLessThan(0);expect(f.matter[0]).toBeGreaterThan(0);
 const g=forces(ends(Math.PI/2,0),ends(-Math.PI/2,0,[1.5,0,0]),[-1,1]);expect(g.electric[0]).toBeGreaterThan(0);expect(g.matter[0]).toBeLessThan(0)
});
test("the push alone goes as 1/distance², and what is left as 1/distance⁴",()=>{
 const at=(d:number,matter:number,kinds:number[])=>forces(ends(.4,.2),ends(1.3,-.5,[d,0,0]),kinds,matter);
 for(const [matter,kinds] of [[1,[1,1]],[.5,[-1,1]],[0,[-1,1]]] as [number,number[]][]){const a=at(20,matter,kinds),b=at(40,matter,kinds);expect(a.push/b.push).toBeCloseTo(4,1);expect(size(a.all)/size(b.all)).toBeGreaterThan(15.8);expect(size(a.all)/size(b.all)).toBeLessThan(16.2)}
});
test("the sea keeps its energy, and starts with the least it can have",()=>{
 const s=new Sea({apart:6,seed:2}),start=s.energy;
 // The least is half of each rate. Random leaning finds the average rate.
 const y=s.x.map((_,i)=>i*7919%2?1:-1),least=s.power(y,.5).reduce((q,v,i)=>q+v*y[i]!,0)/2;expect(Math.abs(start/least-1)).toBeLessThan(.06);for(let i=0;i<400;i++)s.advance();expect(Math.abs(s.energy/start-1)).toBeLessThan(.005)
},60_000);
test("powers of the pull are what they should be",()=>{
 for(const matter of [0,1]){const s=new Sea({matter}),y=s.x.slice();let z:Float32Array=y;for(let i=0;i<4;i++)z=s.power(z,.25);s.pull();let most=0;for(let i=0;i<y.length;i++)most=Math.max(most,Math.abs(z[i]!+s.f[i]!));expect(most).toBeLessThan(2e-3);const one=s.power(s.power(y,.25),-.25);for(let i=0;i<y.length;i++)expect(Math.abs(one[i]!-y[i]!)).toBeLessThan(2e-3)}
},60_000);
test("two bodies take the place of as many pairs of each kind",()=>{
 for(const apart of [4,5,8]){const s=new Sea({apart});expect(s.many).toBe(Sea.LONG*Sea.WIDE*Sea.HIGH-64);expect(s.kind.reduce((a,b)=>a+b,0)).toBe(0);expect(s.bodies[1]![0]!-s.bodies[0]![0]!).toBe(apart)}
});
test("with both forces as strong, moving one kind leaves the other alone",()=>{
 for(const [matter,alone] of [[1,true],[.5,false]] as [number,boolean][]){
  const s=new Sea({matter,seed:4});s.pull();const before=Float32Array.from(s.f);s.kind.forEach((k,i)=>{if(k>0)s.x[3*i]!+=.5});s.pull();
  const moved=Math.max(...s.kind.flatMap((k,i)=>k<0?[0,1,2].map(c=>Math.abs(s.f[3*i+c]!-before[3*i+c]!)):[]));if(alone)expect(moved).toBeLessThan(1e-6);else expect(moved).toBeGreaterThan(1e-3)}
});
test("the pull between two pairs is that between two dipoles",()=>{
 const s=new Sea({matter:0,ease:.08,holes:false}),n=s.many,i=0,j=s.at.findIndex(p=>p[0]===s.at[0]![0]!+3&&p[1]===s.at[0]![1]&&p[2]===s.at[0]![2]);
 const T=(a:number,b:number)=>s.T[3*n*(3*i+a)+3*j+b]!;expect(T(0,0)).toBeCloseTo(-2*.08/27,8);expect(T(1,1)).toBeCloseTo(.08/27,8);expect(T(0,1)).toBeCloseTo(0,12)
});
