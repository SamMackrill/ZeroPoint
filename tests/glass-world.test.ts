import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {GlassWorld as Solver} from "../sim/williamson_fleming/glass_world.js";

interface Sheet{u:Float64Array;v:Float64Array;every(step:number,rim?:number):void;flow():void;energy():number}
interface World{time:number;count:number;step:number;at:[number,number][];w_:Float64Array;re:Float64Array;im:Float64Array;re0:Float64Array;im0:Float64Array;sheet:Sheet;empty:Sheet;k:number;shine(t:number):number;advance():void;jump():void;energy():number;slower(rows?:number[]):number|null}
interface Options{colour?:number;hold?:number;inside?:(x:number,y:number)=>boolean;atoms?:[number,number][]|null;beam?:number;middle?:number;flash?:number|false;rim?:number}
interface Kind{new(options:Options):World;Sheet:new(nx:number,ny:number,h:number)=>Sheet;BOX:[number,number];POINT:number;ACROSS:number;DOWN:number;swing(k2:number):number}
// The solver is plain JavaScript, so say here what the tests use of it.
const Glass=Solver as unknown as Kind,{POINT:P,ACROSS:X,DOWN:Y}=Glass,[LONG,WIDE]=Glass.BOX,DEG=Math.PI/180;
const {live}=JSON.parse(readFileSync("sim/williamson_fleming/output/glass.json","utf8")) as {live:{holds:number[];colours:number[];slower:number[][]}};
const says=(hold:number,colour:number)=>live.slower[live.holds.indexOf(hold)]![live.colours.indexOf(colour)]!;
const block=(x:number,y:number)=>Math.abs(x)<1.6&&Math.abs(y)<1.9,most=(a:Float64Array)=>a.reduce((s,v)=>Math.max(s,Math.abs(v)),0);
function shine(options:Options,time:number){const w=new Glass(options);while(w.time<time)w.advance();return w}
/** How strong the light is at a place, with the atoms there and with none */
const strong=(w:World,x:number,y:number)=>{const q=Math.round((y+WIDE/2)/P)*X+Math.round((x+LONG/2)/P);return [w.re[q]!**2+w.im[q]!**2,w.re0[q]!**2+w.im0[q]!**2] as const};

test("among pairs alone each wave swings at its own rate, whatever the size of the sheet",()=>{
 for(const [nx,ny] of [[96,48],[64,32]] as const){
  const h=.04,s=new Glass.Sheet(nx,ny,h),k=2*Math.PI*3/(nx*h),q=2*Math.PI*2/(ny*h),w=Glass.swing(k*k+q*q);s.every(.05,0);
  for(let j=0;j<ny;j++)for(let i=0;i<nx;i++)s.u[j*nx+i]=Math.cos(k*i*h+q*j*h);
  const before=s.energy();for(let n=0;n<200;n++)s.flow();
  let off=0;for(let j=0;j<ny;j++)for(let i=0;i<nx;i++)off=Math.max(off,Math.abs(s.u[j*nx+i]!-Math.cos(10*w)*Math.cos(k*i*h+q*j*h)));
  expect(off).toBeLessThan(1e-11);expect(before).toBeCloseTo(nx*ny*h*h/4,10);expect(s.energy()).toBeCloseTo(before,10)}
});
test("the jumps keep the energy the same, even with the springs cut or the atoms on top of each other",()=>{
 const pile=Array.from({length:40},(_,i)=>[-1+.05*(i%7),.05*Math.floor(i/7)] as [number,number]);
 for(const o of [{inside:block},{inside:block,hold:0},{atoms:pile}]){
  const w=new Glass({...o,rim:0});for(let i=0;i<180;i++)w.advance();expect(most(w.w_)).toBeGreaterThan(.005);
  w.shine=()=>0;const before=w.energy();for(let i=0;i<60;i++)w.advance();expect(Math.abs(w.energy()/before-1)).toBeLessThan(1e-7)}
},60_000);
test("with no atoms the two sheets show the same light",()=>{
 const w=shine({},20);expect(w.at.length).toBe(0);let off=0;for(let j=0;j<Y;j++)for(let i=0;i<X;i++)off=Math.max(off,Math.abs(w.sheet.u[4*j*X+2*i]!-w.empty.u[j*X+i]!));
 expect(most(w.empty.u)).toBeGreaterThan(.9);expect(off).toBeLessThan(1e-3)
},60_000);
test("in a block light goes as much slower as the sum says",()=>{
 for(const [hold,colour] of [[26,1],[60,1],[18,1.3],[26,.7]] as const){const n=shine({hold,colour,inside:block},34).slower([-.96,-.64,-.32,0,.32,.64,.96])!;expect(Math.abs(n/says(hold,colour)-1)).toBeLessThan(.015)}
},120_000);
test("with the springs cut the block is a mirror",()=>{
 const w=shine({hold:0,inside:block},30),[there,clear]=strong(w,3,0);expect(there/clear).toBeLessThan(.03);
 // In front, the light that comes back adds to the light going in, so in places it is far stronger
 let best=0;for(let x=-4;x<-2;x+=P){const [a,b]=strong(w,x,0);best=Math.max(best,a/b)}expect(best).toBeGreaterThan(3)
},60_000);
test("a prism bends light by about what Snell’s law says",()=>{
 for(const hold of [26,60]){
  const w=shine({hold,beam:3.4,middle:.7,inside:(x,y)=>y>-1.6&&y<3.2&&x>-2&&x<-2+(3.2-y)*Math.tan(30*DEG)},34),{re,im}=w;let a=0,b=0,c=0,d=0;
  for(let j=Math.round(1.5/P);j<Y-Math.round(1.5/P);j++)for(let i=Math.round((LONG/2+1.2)/P);i<(LONG/2+3.5)/P;i++){const q=j*X+i;a+=re[q]!*re[q+1]!+im[q]!*im[q+1]!;b+=re[q]!*im[q+1]!-im[q]!*re[q+1]!;c+=re[q]!*re[q+X]!+im[q]!*im[q+X]!;d+=re[q]!*im[q+X]!-im[q]!*re[q+X]!}
  const bent=-Math.atan2(Math.atan2(d,c),Math.atan2(b,a))/DEG,snell=Math.asin(says(hold,1)*.5)/DEG-30;expect(Math.abs(bent-snell)).toBeLessThan(1)}
},60_000);
test("one atom hardly changes the light, and a flash passes",()=>{
 const w=shine({atoms:[[-2,0]]},24),[a,b]=strong(w,3,0);expect(w.at.length).toBe(1);expect(Math.abs(a/b-1)).toBeLessThan(.1);expect(Math.abs(a/b-1)).toBeGreaterThan(1e-4);
 const f=shine({flash:18},7),there=most(f.empty.u);while(f.time<17.5)f.advance();expect(there).toBeGreaterThan(.4);expect(most(f.empty.u)).toBeLessThan(.3*there)
},60_000);
