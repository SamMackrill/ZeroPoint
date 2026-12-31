// How strong is a charge? The sums of strength.py, for the browser. ħ, light speed and the weight of the electron are 1.
export const StrengthWorld=(()=>{
 const {asinh,sqrt,sin,cos,hypot,log,PI,max,min,floor}=Math;
 /** One over the strength of a charge, if only pairs as heavy as this give the aether its springiness, and none is finer than `finest` */
 const total=(finest,heavy=1)=>{const p=1/(finest*heavy),e=sqrt(1+p*p);return (2*asinh(p)-2*p/e+(p/e)**3/3)/(3*PI)};
 /** What the heavier matter adds, from how often it was counted. `data` is strength.json. */
 const heavier=(data,finest)=>{
  const {notes,first,last,electron,alpha}=data.set,far=2*hypot(1,1/finest)*electron/1e6,n=data.heavy.length-1,s=max(0,min(n,n*log(far/first)/log(last/first))),i=min(n-1,floor(s));
  return data.heavy[i]+(s-i)*(data.heavy[i+1]-data.heavy[i])+notes.reduce((sum,[,e,w])=>sum+(e<far?3*w*1e-6/(alpha*alpha*e):0),0)+data.level*2/(3*PI)*max(0,log(far/last))
 };
 /** All pairs of these kinds together: "electrons", "light" (muons and taus as well), "all" (and everything heavier that has been counted), or "both" (and the same again for protons, as Fleming expects) */
 const kinds=(data,finest,name)=>name==="both"?kinds(data,finest,"all")+kinds(data,finest*data.set.proton,"all")-total(finest*data.set.proton):data.set.kinds.slice(0,data.set.sets[name]).reduce((n,[,heavy,q])=>n+q*total(finest,heavy*1e3/data.set.electron),0)+(name==="all"?heavier(data,finest):0);
 /** One pair: a wave below zero and the empty place above. They mix as something does that can be in two states, and `n` says how, as an arrow of length 1. It points down if the wave is all below. */
 class Pair{
  constructor(energy=1){this.set(energy)}
  set(energy){this.energy=energy;this.reach=1/(2*energy);return this.rest()}
  rest(){this.n=[0,0,-1];return this}
  /** How far its middle has strayed along the field, and across it */
  get middle(){return [this.reach*this.n[0],this.reach*this.n[1]]}
  /** Where it would stay if the field came on slowly */
  leans(field){const a=field*this.reach;return this.reach*a/hypot(a,this.energy)}
  advance(dt,field){
   const x=-2*field*this.reach,z=2*this.energy,w=hypot(x,z),a=x/w,c=z/w,s=sin(w*dt),k=1-cos(w*dt),[p,q,r]=this.n,d=(a*p+c*r)*k,o=cos(w*dt);
   this.n=[p*o-c*q*s+a*d,q*o+(c*p-a*r)*s,r*o+a*q*s+c*d];return this
  }
 }
 return {total,heavier,kinds,Pair};
})();
