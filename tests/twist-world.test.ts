import {expect,test} from "vitest";
import {readFileSync} from "node:fs";
import {TwistWorld as Solver} from "../sim/williamson_fleming/twist_world.js";

interface Charge{q:number;x:number;y:number;vx:number;vy:number}
interface World{time:number;charges:Charge[];gone:Charge[];hands:number[][];dt:number;twists():{q:number;x:number;y:number}[];outside(x:number,y:number):boolean;put(q:number,x:number,y:number,vx?:number,vy?:number):World;light(strong:number,x:number,way?:number):World;go(t:number):World;at(x:number,y:number):[number,number,number,number];energy():number}
interface Wire{at(x:number,y:number):[number,number,number];compass(y:number):number;go(t:number):Wire;charges():{x:number;q:number}[];time:number}
interface Options{size?:[number,number];field?:[number,number];open?:boolean}
// The solver is plain JavaScript, so say here what the tests use of it.
const {World,Wire,around,wrap,TAU}=Solver as unknown as {World:{new(p?:Options):World};Wire:{new(p?:{sign?:number;speed?:number;many?:number;seed?:number}):Wire};around(q:number,x:number,y:number,vx:number,vy:number):number[];wrap(a:number):number;TAU:number};
const runs=JSON.parse(readFileSync("sim/williamson_fleming/output/twist.json","utf8")) as {round:[number,number];two:number[][];led:Record<"plus"|"minus",number[][]>;set:{round:[number,number];strong:number[];places:number[];way:number}};
const count=(s:World,q:number)=>s.twists().filter(c=>c.q===q&&!s.outside(c.x,c.y)).length;

test("pairs that all agree stay so",()=>{const s=new World({size:[60,50]}).go(10);expect(s.charges).toEqual([]);expect(s.energy()).toBeCloseTo(0,9)});
test("a charge at rest that is led past some pairs turns them as it did in the runs",()=>{
 const {way,places}=runs.set,s=new World({size:[200,160]}).put(-1,-way,0),turned=places.map(()=>0);
 for(let x=-way;x<way-1e-9;){x+=.5*.3*Math.min(1,(s.time+.5)/20);s.hands=[[x,0]];s.go(.5);places.forEach((y,i)=>{turned[i]!+=.5*s.at(0,y)[3]})}
 turned.forEach((v,i)=>expect(v).toBeCloseTo(runs.led.minus[i]![0]!,2))
},30_000);
test("a plus and a minus that go round each other fall in when they did in the runs, and nothing is left",()=>{
 const [d,v]=runs.set.round,s=new World().put(1,-d/2,0,0,-v).put(-1,d/2,0,0,v);while(s.charges.length===2&&s.time<200)s.go(.5);expect(s.charges).toEqual([]);expect(s.time).toBeCloseTo(runs.round[0],0)
});
test("two strong beams make as many charges as in the runs, and one makes none",()=>{
 const beams=(e:number,both:boolean)=>{const s=new World({size:[120,80]}).light(e,-28);if(both)s.light(e,28,-1);let most=0;while(s.time<45){s.go(s.dt);expect(count(s,1)).toBe(count(s,-1));most=Math.max(most,count(s,1))}return most};
 for(const e of [.3,.8])expect(beams(e,true)).toBe(runs.two[runs.set.strong.indexOf(e)]![0]);expect(beams(1.3,false)).toBe(0)
},30_000);
test("a charge that a hand leads about comes along, and stays if the hand does",()=>{
 const s=new World({size:[80,60]}).put(1,0,0);for(let i=0;i<60;i++){s.hands=[[.15*i,0]];s.go(.5)}expect(Math.hypot(s.charges[0]!.x-8.85,s.charges[0]!.y)).toBeLessThan(1.5);
 const t=new World({size:[80,60]}).put(1,-10,0).put(-1,10,0);t.hands=[[-10,0],[10,0]];t.go(60);expect(t.charges.map(c=>[c.q,Math.abs(c.x+10*c.q)<1.5])).toEqual([[1,true],[-1,true]])
});
test("each charge that goes by along a wire turns the pairs above it by half a turn, and those below the other way",()=>{
 for(const sign of [1,-1])for(const y of [6,-6]){
  const w=new Wire({sign,speed:.4,many:8,seed:3}),angle=()=>{const [a,b]=w.at(0,y);return Math.atan2(b,a)};let turned=0,was=angle();
  // In this time each of the charges goes by once
  for(let i=0;i<1000;i++){w.go(.25);const now=angle();turned+=wrap(now-was);was=now}expect(turned/TAU).toBeCloseTo(sign*Math.sign(y)*4,6);expect(w.compass(y)*w.time).toBeCloseTo(turned,6)
 }
});
test("the wire's pairs turn at the rate that the way they stand says",()=>{
 const w=new Wire({speed:.5,seed:2}),h=1e-4;for(const [x,y] of [[3,4],[-20,-7],[41,2]] as const){const [a,b,rate]=w.at(x,y),[c,d]=w.go(h).at(x,y);expect(wrap(Math.atan2(d,c)-Math.atan2(b,a))/h).toBeCloseTo(rate,3)}
});
test("near one charge of a wire the pairs stand as round that charge alone",()=>{
 const w=new Wire({speed:.5,many:1,seed:5}),c=w.charges()[0]!,r=.05,angle=(t:number)=>{const [a,b]=w.at(c.x+r*Math.cos(t),r*Math.sin(t));return Math.atan2(b,a)},alone=(t:number)=>{const [a,b]=around(1,r*Math.cos(t),r*Math.sin(t),.5,0);return Math.atan2(b!,a!)};
 for(const t of [1,2.5,4])expect(wrap(angle(t)-angle(0)-alone(t)+alone(0))).toBeCloseTo(0,1)
});
