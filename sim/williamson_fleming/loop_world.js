/** A wave of two parts on a flat sheet of pairs, worked out here and now by the same rules as `Flat` in loop.py. The pairs agree one way outside a loop and the other way round inside it. Right at the loop nothing turns the wave back, so it runs along it at light speed, and one way only: with the inside on its left.
 * The units are such that ħ, light speed and the weight of a wave where all pairs are in step are 1. */
export const LoopWorld=(()=>{
 const {PI,cos,sin,sqrt,hypot,tanh,exp,log,cosh,max,min,abs,atan2,round}=Math,TAU=2*PI;

 /** Take a sheet of n×n complex numbers apart into waves, and put it together again. In between, the waves are in an order of their own: `order[i]` is the wave that we find at place i. */
 function fourier(n){
  const C=new Float64Array(n/2),S=new Float64Array(n/2),order=new Int32Array(n),bits=round(Math.log2(n));if(2**bits!==n)throw new Error("The number of places has to be a power of two");
  for(let i=0;i<n/2;i++){C[i]=cos(TAU*i/n);S[i]=-sin(TAU*i/n)}for(let i=0;i<n;i++){let r=0;for(let b=0;b<bits;b++)if(i>>b&1)r|=1<<(bits-1-b);order[i]=r}
  const N=n*n;
  function apart(re,im){
   for(let z=n;z>1;z>>=1){const h=z>>1,q=n/z;
    for(let s=0;s<n;s+=z)for(let k=0;k<h;k++){const c=C[k*q],d=S[k*q];for(let a=(s+k)*n,b=a+h*n,e=a+n;a<e;a++,b++){const u=re[a]-re[b],v=im[a]-im[b];re[a]+=re[b];im[a]+=im[b];re[b]=u*c-v*d;im[b]=u*d+v*c}}
    for(let s=0;s<N;s+=z)for(let k=0;k<h;k++){const c=C[k*q],d=S[k*q],a=s+k,b=a+h,u=re[a]-re[b],v=im[a]-im[b];re[a]+=re[b];im[a]+=im[b];re[b]=u*c-v*d;im[b]=u*d+v*c}
   }
  }
  function together(re,im){
   for(let z=2;z<=n;z<<=1){const h=z>>1,q=n/z;
    for(let s=0;s<N;s+=z)for(let k=0;k<h;k++){const c=C[k*q],d=-S[k*q],a=s+k,b=a+h,u=re[b]*c-im[b]*d,v=re[b]*d+im[b]*c;re[b]=re[a]-u;im[b]=im[a]-v;re[a]+=u;im[a]+=v}
    for(let s=0;s<n;s+=z)for(let k=0;k<h;k++){const c=C[k*q],d=-S[k*q];for(let a=(s+k)*n,b=a+h*n,e=a+n;a<e;a++,b++){const u=re[b]*c-im[b]*d,v=re[b]*d+im[b]*c;re[b]=re[a]-u;im[b]=im[a]-v;re[a]+=u;im[a]+=v}}
   }
   for(let i=0;i<N;i++){re[i]/=N;im[i]/=N}
  }
  return {apart,together,order}
 }

 class Flat{
  constructor({n=128,dx=.25,dt=.25}={}){
   Object.assign(this,{n,dx,dt,time:0,loop:null});const N=n*n;this.x=Float64Array.from({length:n},(_,i)=>(i-n/2+.5)*dx);
   for(const k of ["a","b","c","d","much","stay","gr","gi","hr","hi","soak"])this[k]=new Float64Array(N);this.p=new Float64Array(N).fill(1);this.off=new Float64Array(N).fill(99);this.along=new Float64Array(N);
   this.fft=fourier(n);const {order}=this.fft,k=i=>TAU*(order[i]<n/2?order[i]:order[i]-n)/(n*dx);
   for(let i=0;i<n;i++)for(let j=0;j<n;j++){const m=i*n+j,u=k(i),v=k(j),q=hypot(u,v),s=sin(q*dt)/max(q,1e-12);this.stay[m]=cos(q*dt);this.gr[m]=s*v;this.gi[m]=-s*u;this.hr[m]=-s*v;this.hi[m]=-s*u;const w=min(1,max(0,(3-(n*dx/2-max(abs(this.x[i]),abs(this.x[j]))))/3));this.soak[m]=1-.12*w*w}
  }
  /** All pairs in step, everywhere */
  still(){this.p.fill(1);return this}
  /** A loop through these places. `off` is how far each place is from it, with a minus inside, and `along` how far round the nearest place on it is, from 0 to 1. */
  lay(path,soft=.5){
   const {n,x}=this,L=[0],m=path.length;for(let i=0;i<m;i++){const [a,b]=path[i],[c,d]=path[(i+1)%m];L.push(L[i]+hypot(c-a,d-b))}const all=L[m];
   for(let i=0;i<n;i++)for(let j=0;j<n;j++){
    const X=x[i],Y=x[j];let best=1e9,at=0,inside=false;
    for(let k=0;k<m;k++){const [a,b]=path[k],[c,d]=path[(k+1)%m],u=c-a,v=d-b,l=u*u+v*v,t=l?min(1,max(0,((X-a)*u+(Y-b)*v)/l)):0,q=(X-a-t*u)**2+(Y-b-t*v)**2;if(q<best){best=q;at=(L[k]+t*(L[k+1]-L[k]))/all}if((b>Y)!==(d>Y)&&X<a+(Y-b)/(d-b)*u)inside=!inside}
    const o=i*n+j;this.off[o]=(inside?-1:1)*sqrt(best);this.along[o]=at;this.p[o]=tanh(this.off[o]/soft)
   }
   this.loop=path;this.long=all;return this
  }
  ring(size,soft=.5){return this.lay(circle(size),soft).exactly(size,soft)}
  /** A true circle, and not one with corners */
  exactly(size,soft){const {n,x}=this;for(let i=0;i<n;i++)for(let j=0;j<n;j++){const o=i*n+j;this.off[o]=hypot(x[i],x[j])-size;this.p[o]=tanh(this.off[o]/soft)}return this}
  /** A short wave at (x, y) that sets off along `angle` */
  put(x,y,angle,wide=2,turn=.3){
   const {n,dx,a,b,c,d}=this,C=cos(angle),S=sin(angle);let all=0;
   for(let i=0;i<n;i++)for(let j=0;j<n;j++){const o=i*n+j,u=this.x[i]-x,v=this.x[j]-y,s=u*C+v*S,t=-u*S+v*C,q=exp(-s*s/(2*wide*wide))/(2*cosh(min(300,abs(t))));a[o]=q*cos(turn*s);b[o]=q*sin(turn*s);c[o]=q*cos(turn*s+angle);d[o]=q*sin(turn*s+angle);all+=2*q*q}
   const f=1/sqrt(all*dx*dx);for(const q of [a,b,c,d])for(let i=0;i<n*n;i++)q[i]*=f;this.time=0;return this
  }
  /** Start on the loop, `at` of the way round. The wave that belongs there has the inside on its left. */
  start(at=0,back=false){
   const m=this.loop.length,i=round(at*m)%m,[x,y]=this.loop[i],[p,q]=this.loop[(i+m-2)%m],[r,s]=this.loop[(i+2)%m];let angle=atan2(s-q,r-p);
   const n=this.n,f=(X,Y)=>this.p[min(n-1,max(0,round(X/this.dx+n/2-.5)))*n+min(n-1,max(0,round(Y/this.dx+n/2-.5)))];if(f(x-sin(angle),y+cos(angle))>f(x+sin(angle),y-cos(angle)))angle+=PI;
   return this.put(x,y,back?angle+PI:angle)
  }
  run(steps=1){
   const {n,dt,a,b,c,d,p,soak,stay,gr,gi,hr,hi,fft}=this,N=n*n;
   const turn=(t,wet)=>{for(let i=0;i<N;i++){const q=t*p[i],C=cos(q),S=-sin(q),w=wet?soak[i]:1,A=a[i],B=b[i],D=c[i],E=d[i];a[i]=w*(C*A-S*B);b[i]=w*(C*B+S*A);c[i]=w*(C*D+S*E);d[i]=w*(C*E-S*D)}};
   for(let k=0;k<steps;k++){
    turn(.5*dt,false);fft.apart(a,b);fft.apart(c,d);
    for(let i=0;i<N;i++){const A=a[i],B=b[i],D=c[i],E=d[i],s=stay[i];a[i]=s*A+hr[i]*D-hi[i]*E;b[i]=s*B+hr[i]*E+hi[i]*D;c[i]=s*D+gr[i]*A-gi[i]*B;d[i]=s*E+gr[i]*B+gi[i]*A}
    fft.together(a,b);fft.together(c,d);turn(.5*dt,true);this.time+=dt
   }return this
  }
  /** How much of the wave is at each place. [all of it, what is within `room` of the loop, how far round the loop the middle of that is] */
  count(room=2){
   const {a,b,c,d,much,off,along,dx}=this,q=dx*dx;let all=0,on=0,u=0,v=0;for(let i=0;i<much.length;i++){const m=q*(a[i]*a[i]+b[i]*b[i]+c[i]*c[i]+d[i]*d[i]);much[i]=m;all+=m;if(abs(off[i])<room){on+=m;u+=m*cos(TAU*along[i]);v+=m*sin(TAU*along[i])}}return [all,on,(atan2(v,u)/TAU+1)%1]
  }
 }
 const circle=(size,m=120)=>Array.from({length:m},(_,i)=>[size*cos(TAU*i/m),size*sin(TAU*i/m)]);
 /** The same loop with `m` places at even steps, and with its sharpest corners rounded off */
 function smooth(path,m=160,times=6){
  const L=[0];for(let i=0;i<path.length;i++){const [a,b]=path[i],[c,d]=path[(i+1)%path.length];L.push(L[i]+hypot(c-a,d-b))}
  let k=0,out=Array.from({length:m},(_,i)=>{const s=i*L.at(-1)/m;while(L[k+1]<s)k++;const [a,b]=path[k],[c,d]=path[(k+1)%path.length],t=(s-L[k])/(L[k+1]-L[k]||1);return [a+t*(c-a),b+t*(d-b)]});
  for(let t=0;t<times;t++)out=out.map(([x,y],i)=>{const [a,b]=out[(i+m-1)%m],[c,d]=out[(i+1)%m];return [(a+2*x+c)/4,(b+2*y+d)/4]});return out
 }
 return {Flat,circle,smooth,fourier}
})();
