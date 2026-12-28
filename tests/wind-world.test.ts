import {readFileSync} from "node:fs";
import {expect,test} from "vitest";
import {WindWorld as Solver} from "../sim/williamson_fleming/wind_world.js";

interface Room{time:number;step:number;own:number;pace:number;n:number;seen:number[][];advance(steps?:number):void;light(x:number,y:number):number}
interface World{Room:{new(options?:{v?:number;shape?:number[];arms?:number[]|null;h?:number}):Room};trip(v:number,shape:number[],turn?:number):number;ROOM:number;START:number}
// The solver is plain JavaScript, so say here what the tests use of it.
const {Room,trip,ROOM,START}=Solver as unknown as World;
const data=JSON.parse(readFileSync(new URL("../sim/williamson_fleming/output/wind.json",import.meta.url),"utf8")) as {shapes:Record<string,number[]>;rows:Record<string,number[][]>;seen:Record<string,number[][]>};
const shape=(name:string)=>name==="rest"?[1,1,1]:data.shapes[name]!;
/** Let the lamp flash, and wait until the light is back. When its middle comes back by the room's own clock, and how strong it is. */
const flash=(name:string,arms:number[]|null=null)=>{
 const v=name==="rest"?0:+name.split("/")[1]!,room=new Room({v,shape:shape(name),arms}),ways=(arms??[0,Math.PI/2]).map(a=>trip(v,shape(name),a)*room.pace);while(room.own<Math.max(...ways)+START+1.68)room.advance(4);
 const back=room.seen.filter(q=>q[0]!>Math.min(...ways)+START-1.12),all=back.reduce((s,q)=>s+q[1]!**2,0);return {at:back.reduce((s,q)=>s+q[0]!*q[1]!**2,0)/all,high:Math.max(...back.map(q=>Math.abs(q[1]!))),seen:room.seen}
};
const rest=flash("rest");

test("in a room that shrinks by itself the flash comes back as it does at rest",()=>{
 for(const v of [.3,.6]){const q=flash("passed/"+v);expect(Math.abs(q.at-rest.at)).toBeLessThan(.03);expect(Math.abs(q.high/rest.high-1)).toBeLessThan(.02)}
},60_000);
test("in a room that keeps its shape it comes back blurred, as much as in the archive",()=>{
 for(const [k,v] of [["kept",.3],["kept",.6],["alone",.3]] as const)expect(Math.abs(flash(`${k}/${v}`).high/rest.high-data.rows[k]!.find(r=>r[0]===v)![5]!)).toBeLessThan(.03)
},60_000);
test("light from the arm along the wind is late only if the room keeps its shape",()=>{
 const late=(name:string)=>flash(name,[0]).at-flash(name,[Math.PI/2]).at,row=data.rows.kept!.find(r=>r[0]===.5)!;
 expect(Math.abs(late("passed/0.5"))).toBeLessThan(.03);expect(Math.abs(late("kept/0.5")-(row[1]!-row[3]!)*Math.sqrt(.75))).toBeLessThan(.03)
},60_000);
test("what is seen at rest is what the archive says",()=>{
 const at=(t:number)=>{const i=rest.seen.findIndex(q=>q[0]!>=t),[b,y]=rest.seen[i] as [number,number],[a,x]=(rest.seen[i-1]??[0,0]) as [number,number];return x+(y-x)*(t-a)/(b-a)};for(const [t,u] of data.seen["rest/all"]!)if(t!<8.7)expect(Math.abs(at(t!)-u!)).toBeLessThan(.08)
});
test("in a room that shrinks by itself light takes as long whichever way it goes",()=>{
 for(const turn of [0,.4,1.1,2,3])expect(trip(.6,shape("passed/0.6"),turn)*.8).toBeCloseTo(2*ROOM,9);expect(trip(.6,[1,1,.8],0)*.8).toBeCloseTo(7.5,9);expect(trip(.6,[1,1,.8],Math.PI/2)*.8).toBeCloseTo(6,9)
});
test("the light is the same on both sides of the way the room goes",()=>{
 const r=new Room({v:.6,shape:shape("kept/0.6")});while(r.time<4)r.advance(4);for(const [x,y] of [[-2,1],[.5,2],[1.4,.3]] as const)expect(r.light(x,y)).toBeCloseTo(r.light(x,-y),9);expect(Math.abs(r.light(-2,0)-r.light(2,0))).toBeGreaterThan(.01)
},30_000);
