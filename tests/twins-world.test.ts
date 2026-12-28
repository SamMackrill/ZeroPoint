import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {TwinsWorld as Solver} from "../sim/williamson_fleming/twins_world.js";

interface Options{rule?:string;deck?:number[];speed?:number;late?:number;seed?:number}
interface Couple{plane:number;card:number;i:number;j:number;x:boolean;y:boolean;then:number;caught:number|null}
interface Tally{n:number;part:number|null}
interface Twins{needed:number;inTime:boolean;sent:number;through:number[];meant:{same:number;other:number};couple():Couple;many(n:number):Twins;tally(alike:boolean):Tally}
interface Day{minute:number;days:number;count:number[];same:number[];inTime:boolean;advance(minutes:number,each?:number):Day}
interface World{
 Twins:{new(p?:Options):Twins};Day:{new(p?:{speed?:number;wind?:number;seed?:number}):Day};needed(minute:number,wind?:number,tilt?:number):number;tooLate(speed:number,wind?:number,tilt?:number):number;
 says(card:number,i:number):number;cardsAgree(deck:number[]):number;AWAY:number
}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Twins,Day,needed,tooLate,says,cardsAgree,AWAY}=Solver as unknown as World;
const data=JSON.parse(readFileSync(new URL("../sim/williamson_fleming/output/twins.json",import.meta.url),"utf8")) as {rules:Record<string,{same:number;other:number}>;late:Record<string,number[]>;set:{speeds:number[]}};

test("the two photons do the same as often as in the longer runs",()=>{
 for(const [k,p] of Object.entries({chance:{},best:{rule:"cards"},cards:{rule:"cards",deck:[0,1,2,3,4,5,6,7]},told:{rule:"told"},late:{rule:"told",speed:5}})){
  const s=new Twins({...p,seed:3}).many(120000),want=data.rules[k]!;
  for(const [alike,v,m] of [[true,want.same,s.meant.same],[false,want.other,s.meant.other]] as const){expect(Math.abs(s.tally(alike).part!-v),k).toBeLessThan(.01);expect(Math.abs(v-m),k).toBeLessThan(.005)}
  // Neither end can tell what the other one does
  for(const t of s.through)expect(Math.abs(t/s.sent-.5),k).toBeLessThan(.01)
 }
});
test("no choice of cards gets below a third",()=>{
 for(let pick=1;pick<256;pick++)expect(cardsAgree([0,1,2,3,4,5,6,7].filter(c=>pick>>c&1))).toBeGreaterThanOrEqual(1/3-1e-12);
 expect([0,1,2].map(i=>says(6,i))).toEqual([1,1,0])
});
test("word is in time if it is fast enough to catch the other photon before its filter",()=>{
 const s=new Twins({rule:"told",late:2,speed:12});expect(s.needed).toBe((2*AWAY+2)/2);expect(s.inTime).toBe(true);
 for(let k=0;k<40;k++){const c=s.couple();expect(c.caught!).toBeGreaterThan(AWAY);expect(c.caught!).toBeLessThanOrEqual(AWAY+2);expect(c.then).toBe(60*c.i+(c.x?0:90));if(c.i===c.j)expect(c.x).toBe(c.y);
  // Where word and the photon meet, they have been under way for as long as it takes each
  expect((c.caught!+AWAY)/12).toBeCloseTo(c.caught!-AWAY,9)}
 for(const p of [{speed:10,late:2},{speed:1,late:6},{speed:1000,late:0}]){const q=new Twins({rule:"told",...p});expect(q.inTime).toBe(false);expect(q.couple().caught).toBeNull()}
});
test("word is late for as long each day as the longer runs say",()=>{
 for(const [w,q] of Object.entries(data.late))q.forEach((m,i)=>expect(tooLate(data.set.speeds[i]!,+w)/m).toBeCloseTo(1,2));
 expect(needed(360)).toBeGreaterThan(1e12);expect(needed(0)).toBeCloseTo(needed(720),6)
});
test("through the day the photons only do the same too often while word is late",()=>{
 const d=new Day({speed:1e3,seed:4}).advance(1440*3+1,60),at=(b:number)=>d.same[b]!/d.count[b]!;expect(d.days).toBe(3);
 const mean=(q:number[])=>q.reduce((s,b)=>s+at(b),0)/q.length,late=[20,22,24,26,28,68,70,72,74],early=[0,1,2,3,46,47,48,49,94,95];
 expect(late.every(b=>needed(15*b)>1e3&&needed(15*b+15)>1e3)).toBe(true);expect(Math.abs(mean(late)-.375)).toBeLessThan(.02);expect(Math.abs(mean(early)-.25)).toBeLessThan(.02)
});
test("the same seed sends the same photons",()=>{
 const [a,b,c]=[5,5,6].map(seed=>JSON.stringify(Array.from({length:9},(_,k)=>k).map(()=>new Twins({seed}).couple())));expect(a).toBe(b);expect(a).not.toBe(c)
});
