/** An aether that rings. The same rules as in chime.py. In a sea of pairs the finest energy is 1. */
export const ChimeWorld=(()=>{
 const {PI,hypot,sqrt,atan2,atanh,asin,acosh,log,abs,max,min}=Math;
 /** All waves up to the finest one. Each is an arrow that turns round (weight, 0, energy), and all of them together give the weight. */
 class Sea{
  constructor(kind="aether",heavy=.15,waves=600){
   this.kind=kind;this.heavy=heavy;this.n=waves;this.k=Float64Array.from({length:waves},(_,i)=>(i+.5)/waves);this.w=this.k.map(k=>(kind==="aether"?3*k*k:1)/waves);
   let sum=0;for(let i=0;i<waves;i++)sum+=this.w[i]/hypot(this.k[i],heavy);this.pull=1/sum;this.time=0;this.x=new Float64Array(waves);this.y=new Float64Array(waves);this.z=new Float64Array(waves);this.tip(1)
  }
  /** Tip all pairs so that they give `start` times the weight that they like to give */
  tip(start){const m=start*this.heavy;for(let i=0;i<this.n;i++){const e=hypot(this.k[i],m);this.x[i]=-m/e;this.y[i]=0;this.z[i]=-this.k[i]/e}this.time=0;return this}
  weight(){let s=0;for(let i=0;i<this.n;i++)s-=this.w[i]*this.x[i];return s*this.pull}
  step(times=1,h=.1){
   const {n,k,w,x,y,z,pull}=this,X=this.X??=new Float64Array(n),Y=this.Y??=new Float64Array(n),Z=this.Z??=new Float64Array(n),A=this.A??=new Float64Array(n),B=this.B??=new Float64Array(n),C=this.C??=new Float64Array(n);
   for(let t=0;t<times;t++){
    X.set(x);Y.set(y);Z.set(z);A.fill(0);B.fill(0);C.fill(0);
    for(let r=0;r<4;r++){
     let m=0;for(let i=0;i<n;i++)m-=w[i]*X[i];m*=pull;const part=r===0||r===3?h/6:h/3,next=r<2?h/2:h;
     for(let i=0;i<n;i++){const a=-2*k[i]*Y[i],b=2*(k[i]*X[i]-m*Z[i]),c=2*m*Y[i];A[i]+=part*a;B[i]+=part*b;C[i]+=part*c;X[i]=x[i]+next*a;Y[i]=y[i]+next*b;Z[i]=z[i]+next*c}
    }
    for(let i=0;i<n;i++){x[i]+=A[i];y[i]+=B[i];z[i]+=C[i]}this.time+=h
   }return this
  }
 }
 /** What holds a ring back, and what is lost because a pair can be torn out */
 function leak(ring,heavy,top){const a=heavy*heavy-ring*ring/4,q=2*sqrt(abs(a))/ring,l=log(2*top/heavy);return a>0?[(l-q*atan2(1,q))/4,0]:[(l-(q?q*atanh(q):0))/4,PI/8*q]}
 /** How far the weight swings if one pushes at `rate` times twice the weight, next to a very slow push */
 function answer(kind,rate,top=1/.15){
  if(kind==="aether"){const [a,b]=leak(2*rate,1,top);return (log(2*top)/4-.25)/abs(1-rate*rate)/hypot(a,b)}
  const q=sqrt(abs(1-rate*rate));return 1/abs(1-rate*rate)/(rate<1?asin(rate)/rate/q:hypot(acosh(rate),PI/2)/rate/q)
 }
 /** At which energy several kinds of pairs ring together. Each kind is [weight, how many weigh that]. */
 function several(kinds,top){
  const back=r=>kinds.reduce((s,[m,n])=>s+n*m*m*(4*m*m-r*r)*leak(r,m,top)[0],0);let lo=2*min(...kinds.map(q=>q[0])),hi=2*max(...kinds.map(q=>q[0]));
  for(let i=0;i<80;i++){const mid=(lo+hi)/2;if(back(mid)>0)lo=mid;else hi=mid}return (lo+hi)/2
 }
 return {Sea,leak,answer,several};
})();
