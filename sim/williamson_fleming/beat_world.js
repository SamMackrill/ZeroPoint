/** Dirac's wave where all pairs are in step, looked at closely, and what is round a spot of its charge if the places below zero are taken. The same sums as in beat.py.
 * The units are such that ħ, light speed and the weight of the wave are 1. */
export const BeatWorld=(()=>{
 const {PI,cos,sin,sqrt,hypot,exp,cosh,max,ceil}=Math,TAU=2*PI;

 /** A round cloud in a flat world, where the wave has two parts. `fourier` is the one from LoopWorld. Any time can be asked for at once, as each of its waves only turns at its own pace. */
 class Cloud{
  constructor(fourier,{n=64,dx=.5}={}){
   Object.assign(this,{n,dx,time:0});const N=n*n;this.x=Float64Array.from({length:n},(_,i)=>(i-n/2+.5)*dx);this.fft=fourier(n);for(const k of ["a","b","c","d","A","B","C","D","e","much"])this[k]=new Float64Array(N);
   const k=i=>TAU*(this.fft.order[i]<n/2?this.fft.order[i]:this.fft.order[i]-n)/(n*dx);this.k=Float64Array.from({length:n},(_,i)=>k(i));for(let i=0;i<n;i++)for(let j=0;j<n;j++)this.e[i*n+j]=sqrt(1+this.k[i]**2+this.k[j]**2)
  }
  /** `wide` from its middle. With `above` it has only waves with an energy above zero. Otherwise half of it is above and half below, and all of it sets off to the right. */
  put(wide=3,above=false){
   const {n,x,k,e,a,b,c,d,A,B,C,D}=this;for(let i=0;i<n;i++)for(let j=0;j<n;j++){const o=i*n+j;a[o]=exp(-(x[i]**2+x[j]**2)/(4*wide*wide));c[o]=above?0:a[o];b[o]=d[o]=0}
   this.fft.apart(a,b);this.fft.apart(c,d);let all=0;
   for(let i=0;i<n;i++)for(let j=0;j<n;j++){
    const o=i*n+j,u=k[i],v=k[j],q=1/e[o];let p=a[o],r=b[o],s=c[o],t=d[o];
    // What the energy makes of it, over how much there is
    const go=()=>[q*(p+u*s+v*t),q*(r+u*t-v*s),q*(u*p-v*r-s),q*(u*r+v*p-t)];let g=go();if(above){p+=g[0];r+=g[1];s+=g[2];t+=g[3];a[o]=p;b[o]=r;c[o]=s;d[o]=t;g=go()}
    [A[o],B[o],C[o],D[o]]=g;all+=p*p+r*r+s*s+t*t}
   const f=1/sqrt(all);for(const q of [a,b,c,d,A,B,C,D])for(let o=0;o<n*n;o++)q[o]*=f;this.start=[a,b,c,d].map(q=>q.slice());return this.at(0)
  }
  at(time){
   const {n,e,A,B,C,D,much,x}=this,[a,b,c,d]=this.start,N=n*n,w=[this.a,this.b,this.c,this.d];let fits=0;this.time=time;
   for(let o=0;o<N;o++){const u=cos(e[o]*time),v=sin(e[o]*time);w[0][o]=u*a[o]+v*B[o];w[1][o]=u*b[o]-v*A[o];w[2][o]=u*c[o]+v*D[o];w[3][o]=u*d[o]-v*C[o];fits+=a[o]*w[0][o]+b[o]*w[1][o]+c[o]*w[2][o]+d[o]*w[3][o]}
   this.fft.together(w[0],w[1]);this.fft.together(w[2],w[3]);let all=0,X=0,Y=0;
   for(let i=0;i<n;i++)for(let j=0;j<n;j++){const o=i*n+j,m=w[0][o]**2+w[1][o]**2+w[2][o]**2+w[3][o]**2;much[o]=m;all+=m;X+=m*x[i];Y+=m*x[j]}
   /** Where its middle is, and how well it fits onto what it was at the start: 1 if it is the same, -1 if it is upside down */
   this.middle=[X/all,Y/all];this.fits=fits;return this
  }
  /** Which way it runs at a place, and how fast (1 is light speed) */
  runs(o){const {a,b,c,d,much}=this,m=max(much[o],1e-300);return [2*(a[o]*c[o]+b[o]*d[o])/m,2*(a[o]*d[o]-b[o]*c[o])/m]}
 }

 /** The functions K_n, from their integral */
 const bessel=(n,x)=>{let s=.5*exp(-x);for(let i=1,t;i<=240;i++){t=i*.04;const q=x*cosh(t);if(q>700)break;s+=exp(-q)*cosh(n*t)}return s*.04};
 /** How much of an electron's charge is no further than `r` from a spot where some of it is, if the sea is full */
 const within=(r,n=400)=>{let s=0;for(let i=0;i<n;i++){const x=(i+.5)/n*r;s+=x*bessel(1,x)}return 2/PI*s*r/n};
 /** How fast it seems to run round that spot */
 const speed=r=>bessel(2,r)/bessel(1,r);
 /** The same two if only the places with a momentum up to about `full` are taken: how much is within `r`, and how much of the current of a full sea there is */
 const filled=(r,full,top=5)=>{let s=0,c=0;const n=max(500,ceil(5*top*full*r)),h=top*full/n;for(let i=0;i<n;i++){const p=(i+.5)*h,t=exp(-((p/full)**2)),q=p*r,e=sqrt(1+p*p),w=(sin(q)-q*cos(q))/p;s+=t*(1-1/e)*w;c+=t*p*p*w/e}return [1-2/PI*s*h,c*h/(r*bessel(2,r))]};
 return {Cloud,bessel,within,speed,filled}
})();
