/** Pairs that random light sets turning. The same rules as spin.py, with fewer pairs.
 * Spin is in units of ℏ, and times are in T₀. A usual pair with a spin of ℏ turns once every T₀. */
export const SpinWorld=(()=>{
 const TAU=2*Math.PI,SHARE=.01,CUT=4,WARM=2/Math.PI*TAU,LENGTH=65536,{sin,cos,exp,sqrt,log,hypot,min,max,PI}=Math;
 /** Random numbers that come out the same for the same seed (mulberry32) */
 const dice=seed=>()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296};
 /** How hard a pair that turns at w is slowed by the light that it gives off, and by matter that takes in light. `slowing` is that for each unit of w, so it is fine for pairs that have all but stopped. */
 const slowing=(w,charge=1,near=0)=>SHARE*charge*charge/TAU**2*(w*w+near*TAU**2)*exp(-((w/TAU/CUT)**2)),drag=(w,charge=1,near=0)=>w*slowing(w,charge,near);
 /** Fourier's sum, in place, for a length that is a power of two */
 function mix(re,im){
  const n=re.length;for(let i=1,j=0;i<n;i++){let b=n>>1;for(;j&b;b>>=1)j^=b;j^=b;if(i<j){let t=re[i];re[i]=re[j];re[j]=t;t=im[i];im[i]=im[j];im[j]=t}}
  for(let l=2;l<=n;l<<=1){const h=l>>1,c=new Float64Array(h),s=new Float64Array(h);for(let k=0;k<h;k++){c[k]=cos(TAU*k/l);s[k]=sin(TAU*k/l)}
   for(let i=0;i<n;i+=l)for(let k=0;k<h;k++){const a=i+k,b=a+h,x=re[b]*c[k]-im[b]*s[k],y=re[b]*s[k]+im[b]*c[k];re[b]=re[a]-x;im[b]=im[a]-y;re[a]+=x;im[a]+=y}}
 }
 /** Eight long stretches of random light. Its strength at each pitch goes with what a pair gives off there: ℏ times the drag for the aether's light, and 2kT/w times the drag for warm light. */
 function light(kind,charge,near,step,r){
  const out=[];
  for(let k=0;k<4;k++){
   const re=new Float64Array(LENGTH),im=new Float64Array(LENGTH);
   if(kind!=="dark")for(let i=1;i<LENGTH;i++){const w=TAU*min(i,LENGTH-i)/LENGTH/step,s=drag(w,charge,near)*(kind==="warm"?2*WARM/w:1),a=sqrt(-2*log(1-r())*s/LENGTH/step),p=TAU*r();re[i]=a*cos(p);im[i]=a*sin(p)}
   mix(re,im);out.push(re,im)
  }
  return out
 }
 class Swarm{
  /** `weight` is how hard the pairs are to turn, `charge` how strong their ends are, `start` the spin they begin with, `near` how much drag matter close by adds, and `back` whether it gives off random light too */
  constructor({weight=1,charge=1,start=0,kind="aether",near=0,back=true,many=120,seed=1}={}){
   const r=dice(seed),n=3*many,step=.0125*max(.5,min(2,weight));
   Object.assign(this,{weight,charge,start,kind,near,back,many,step,inertia:weight/TAU,time:0,count:0,x:new Float64Array(n),spin:new Float64Array(n),push:light(kind,charge,back?near:0,step,r),from:[]});
   const any=()=>{const z=2*r()-1,p=TAU*r(),s=sqrt(1-z*z);return [s*cos(p),s*sin(p),z]};
   for(let m=0;m<many;m++){
    // Each pair gets light of its own: three stretches, each from a place of its own, forwards or backwards, and either way up
    for(let k=0;k<3;k++)this.from.push([r()*8|0,r()*LENGTH|0,r()<.5?1:-1,r()<.5?1:-1]);
    const x=any();let y=any();const d=x[0]*y[0]+x[1]*y[1]+x[2]*y[2];y=y.map((q,k)=>q-d*x[k]);const l=hypot(...y);
    for(let k=0;k<3;k++){this.x[3*m+k]=x[k];this.spin[3*m+k]=start*y[k]/l}
   }
  }
  advance(steps=1){
   const {many,x,spin,push,from,step,inertia,charge,near}=this,E=[0,0,0],mask=LENGTH-1;
   for(let n=0;n<steps;n++){
    const now=this.count;
    for(let m=0;m<many;m++){
     const o=3*m,twist=t=>{
      for(let k=0;k<3;k++){const f=from[o+k];E[k]=f[3]*push[f[0]][f[1]+f[2]*t&mask]}
      const [a,b,c]=[x[o],x[o+1],x[o+2]],[p,q,s]=[spin[o],spin[o+1],spin[o+2]],d=slowing(sqrt(p*p+q*q+s*s)/inertia,charge,near)/inertia,h=step/2;
      spin[o]+=h*(b*E[2]-c*E[1]-d*p);spin[o+1]+=h*(c*E[0]-a*E[2]-d*q);spin[o+2]+=h*(a*E[1]-b*E[0]-d*s)
     };
     twist(now);
     const p=spin[o],q=spin[o+1],s=spin[o+2],angle=step/inertia*sqrt(p*p+q*q+s*s),C=cos(angle),S=step/inertia*(angle>1e-8?sin(angle)/angle:1),a=x[o],b=x[o+1],c=x[o+2];
     x[o]=a*C+(q*c-s*b)*S;x[o+1]=b*C+(s*a-p*c)*S;x[o+2]=c*C+(p*b-q*a)*S;
     twist(now+1);
     if(now%64===63){// Rounding: the stick stays as long, and a thin stick can't spin about itself
      const l=hypot(x[o],x[o+1],x[o+2]);let d=0;for(let k=0;k<3;k++){x[o+k]/=l;d+=x[o+k]*spin[o+k]}for(let k=0;k<3;k++)spin[o+k]-=d*x[o+k]}
    }
    this.count++
   }
   this.time=this.count*step
  }
  /** How much spin pair m has */
  size(m){return hypot(this.spin[3*m],this.spin[3*m+1],this.spin[3*m+2])}
  sizes(){return Array.from({length:this.many},(_,m)=>this.size(m))}
  /** The average spin, whichever way it points */
  mean(){return this.sizes().reduce((s,x)=>s+x,0)/this.many}
 }
 /** What the average spin should settle at, by our sum: ℏ in the aether's light, whatever the pairs are like. Nothing if they don't settle. */
 const should=({kind="aether",weight=1,near=0,back=true}={})=>kind==="dark"||near&&!back?null:kind==="warm"?sqrt(PI/2*weight/TAU*WARM):1;
 /** About how long, in T₀, it takes pairs with a spin of ℏ to lose it. Pairs that start at rest need a few times as long to settle. */
 const lasts=({weight=1,charge=1,near=0}={})=>1/drag(TAU/weight,charge,near);
 /** How often each spin should come up, for each ℏ */
 const often=(j,{kind="aether",weight=1}={})=>kind==="warm"?j*exp(-j*j/(2*weight/TAU*WARM))/(weight/TAU*WARM):4*j*exp(-2*j);
 return {Swarm,drag,should,often,lasts,SHARE,CUT,WARM,LENGTH}
})();
