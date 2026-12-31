/** Pairs inside a flash of real light. The same rules as in flash.py: an electron and a positron that are there for a while, share the flash's energy and go round each other. Lengths are next to hbar/mc. */
export const FlashWorld=(()=>{
 const {PI,exp,log,cosh,sqrt,min,max,floor}=Math,ALPHA=1/137.035999;
 function bessel(n,x){let s=.5;const h=.02;for(let t=h;t<12;t+=h){const q=exp(-x*(cosh(t)-1))*cosh(n*t);s+=q;if(q<1e-12)break}return s*h*exp(-x)}
 /** How many pairs there are for each step in how wide they open, in powers of e */
 const sideways=x=>ALPHA/PI*x*x*(2/3*bessel(1,x)**2+bessel(0,x)**2);
 /** How often the electron gets the part u of the energy, if light is free and the pair opens little. On a row it would be the same for each part. */
 const share=u=>1.5*(u*u+(1-u)**2);
 /** How much of a flash is pairs of one kind, if you can see pushes to the side up to `fine`, next to their weight */
 const pairs=fine=>ALPHA/(2*PI)*(2/3*log(1+fine*fine)+fine*fine/(1+fine*fine)/3);
 /** In how many of the pairs of this width the two go round each other. In the rest both spins turn with the light, and they just open and close. */
 const rounds=x=>{const a=2/3*bessel(1,x)**2;return a/(a+bessel(0,x)**2)};
 /** All pairs that open this wide or wider: how much of the flash they are, and in how many of them the two go round */
 function wider(width){const n=80,h=log(9/width)/n;let all=0,round=0;for(let i=0;i<n;i++){const x=width*exp((i+.5)*h),v=sideways(x);all+=v;round+=v*rounds(x)}return [all*h,round/all]}
 /** Light that swings straight is right and left at once. Then the two don't go round but open along a line. How often that line is at this angle to the swing, for each share, if the two spins cancel. */
 const aslant=(u,angle)=>(1-2*u)**2*Math.cos(angle)**2+Math.sin(angle)**2;
 /** What a hit finds, for each share of the energy, if the pairs have this weight in GeV: from the curves that flash.py worked out. `sharp` says which of the three. */
 function curve(data,sharp,weight){const w=data.set.weights,n=w.length-2,s=max(0,min(n+1,weight/(w[1]-w[0]))),i=min(n,floor(s)),a=data.table[i][sharp],b=data.table[i+1][sharp];return a.map((v,k)=>v+(s-i)*(b[k]-v))}
 function at(data,line,u){const x=data.set.shares;let i=0;while(i<x.length-2&&x[i+1]<u)i++;return line[i]+(max(x[0],min(x.at(-1),u))-x[i])/(x[i+1]-x[i])*(line[i+1]-line[i])}
 /** How far curves are from what was read, in squares of the errors */
 function off(data,lines){let sum=0;data.set.read.held.forEach(([,rows],k)=>{for(const [a,b,v,p,q] of rows){let m=0;for(let i=0;i<40;i++)m+=at(data,lines[k],a+(b-a)*(i+.5)/40)/40;sum+=(m-v)**2/(p*p+q*q)}});return sum}
 /** Pairs that open, go round and close again, for the picture. How wide they open and how they share the energy is drawn by lot, as often as the sums say. */
 class Swarm{
  constructor(seed=7){this.s=seed;this.all=[]}
  lot(){return (this.s=this.s*16807%2147483647)/2147483647}
  /** `finest` is the smallest width that you can see, `way` is 1, -1 or 0 for light that swings straight up and down. A pair whose own `way` is 0 opens along a line. */
  born(finest,way){
   let wide,part;do wide=finest*(4/finest)**this.lot();while(this.lot()*sideways(min(finest,.25))*1.12>sideways(wide));const spin=this.lot()<rounds(wide);do part=this.lot();while(spin&&this.lot()>part*part+(1-part)**2);let turn;do turn=2*PI*this.lot();while(spin&&!way&&this.lot()>aslant(part,turn-PI/2));
   return {wide,part,way:spin?way:0,x:2*this.lot()-1,turn,age:0,life:1.6+1.6*this.lot()}
  }
  fill(many,finest,way){while(this.all.length<many){const p=this.born(finest,way);p.age=p.life*this.lot();this.all.push(p)}this.all.length=many;return this}
  advance(dt,finest,way){this.all=this.all.map(p=>(p.age+=dt)<p.life?p:this.born(finest,way));return this}
 }
 /** Where the two halves are, across the flash. The one with more of the energy stays nearer to the middle. */
 function halves(p){const s=p.age/p.life,open=p.wide*Math.sin(PI*s),a=p.turn+p.way*1.5*PI*s,c=Math.cos(a),d=Math.sin(a);return [[(1-p.part)*open*c,(1-p.part)*open*d],[-p.part*open*c,-p.part*open*d]]}
 return {sideways,share,pairs,rounds,wider,aslant,curve,at,off,Swarm,halves};
})();
