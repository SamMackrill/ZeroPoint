/** A row of places in a full aether, worked out here and now by the same rules as `Row` in whole.py. Every place with an energy below zero is taken, and we follow each wave.
 * Each pair has a dial: `sig` says how far it is in step with the rest, `pi` how far it is early. Pairs in step make every other hop easier for a wave, and pairs that are early make every other place cheaper.
 * Where the dials go right round once along the row, one whole charge gathers. The units are such that ħ, light speed and the weight of a wave where all pairs are in step are 1. */
export const WholeWorld=(()=>{
 const {abs,sqrt,hypot,max,cos,sin,PI,tanh,atan2,round}=Math,known=new Map();

 /** All energies and waves of a symmetric matrix, lowest first: v[i*n+k] is wave k at place i. (Householder, then QL, as in EISPACK) */
 function levels(a,n){
  const v=Float64Array.from(a),d=new Float64Array(n),e=new Float64Array(n);
  for(let j=0;j<n;j++)d[j]=v[(n-1)*n+j];
  for(let i=n-1;i>0;i--){
   let scale=0,h=0;for(let k=0;k<i;k++)scale+=abs(d[k]);
   if(scale===0){e[i]=d[i-1];for(let j=0;j<i;j++){d[j]=v[(i-1)*n+j];v[i*n+j]=0;v[j*n+i]=0}}
   else{
    for(let k=0;k<i;k++){d[k]/=scale;h+=d[k]*d[k]}
    let f=d[i-1],g=f>0?-sqrt(h):sqrt(h);e[i]=scale*g;h-=f*g;d[i-1]=f-g;for(let j=0;j<i;j++)e[j]=0;
    for(let j=0;j<i;j++){f=d[j];v[j*n+i]=f;g=e[j]+v[j*n+j]*f;for(let k=j+1;k<i;k++){g+=v[k*n+j]*d[k];e[k]+=v[k*n+j]*f}e[j]=g}
    f=0;for(let j=0;j<i;j++){e[j]/=h;f+=e[j]*d[j]}
    const hh=f/(h+h);for(let j=0;j<i;j++)e[j]-=hh*d[j];
    for(let j=0;j<i;j++){f=d[j];g=e[j];for(let k=j;k<i;k++)v[k*n+j]-=f*e[k]+g*d[k];d[j]=v[(i-1)*n+j];v[i*n+j]=0}
   }
   d[i]=h
  }
  // From here on the waves lie along the rows (w[k*n+i]), which is far quicker
  for(let i=0;i<n-1;i++){
   v[(n-1)*n+i]=v[i*n+i];v[i*n+i]=1;const h=d[i+1];
   if(h!==0){for(let k=0;k<=i;k++)d[k]=v[k*n+i+1]/h;const g=new Float64Array(i+1);for(let k=0;k<=i;k++){const q=v[k*n+i+1];if(q)for(let j=0;j<=i;j++)g[j]+=q*v[k*n+j]}for(let k=0;k<=i;k++){const q=d[k];if(q)for(let j=0;j<=i;j++)v[k*n+j]-=g[j]*q}}
   for(let k=0;k<=i;k++)v[k*n+i+1]=0
  }
  for(let j=0;j<n;j++){d[j]=v[(n-1)*n+j];v[(n-1)*n+j]=0}v[(n-1)*n+n-1]=1;e[0]=0;
  const w=new Float64Array(n*n);for(let i=0;i<n;i++)for(let k=0;k<n;k++)w[k*n+i]=v[i*n+k];
  for(let i=1;i<n;i++)e[i-1]=e[i];e[n-1]=0;let f=0,most=0;const eps=2**-52;
  for(let l=0;l<n;l++){
   most=max(most,abs(d[l])+abs(e[l]));let m=l;while(m<n-1&&abs(e[m])>eps*most)m++;
   if(m>l)do{
    let g=d[l],p=(d[l+1]-g)/(2*e[l]),r=hypot(p,1);if(p<0)r=-r;d[l]=e[l]/(p+r);d[l+1]=e[l]*(p+r);const dl1=d[l+1];let h=g-d[l];for(let i=l+2;i<n;i++)d[i]-=h;f+=h;
    p=d[m];let c=1,c2=c,c3=c;const el1=e[l+1];let s=0,s2=0;
    for(let i=m-1;i>=l;i--){
     c3=c2;c2=c;s2=s;g=c*e[i];h=c*p;r=hypot(p,e[i]);e[i+1]=s*r;s=e[i]/r;c=p/r;p=c*d[i]-s*g;d[i+1]=h+s*(c*g+s*d[i]);
     const A=(i+1)*n,B=i*n;for(let k=0;k<n;k++){const q=w[A+k],u=w[B+k];w[A+k]=s*u+c*q;w[B+k]=c*u-s*q}
    }
    p=-s*s2*c3*el1*e[l]/dl1;e[l]=s*p;d[l]=c*p
   }while(abs(e[l])>eps*most);
   d[l]+=f;e[l]=0
  }
  const order=Array.from(d.keys()).sort((p,q)=>d[p]-d[q]);return {e:Float64Array.from(order,k=>d[k]),wave:k=>w.subarray(order[k]*n,order[k]*n+n)}
 }

 class Row{
  /** `pull` is how strongly waves and pairs act on each other, `firm` how firmly pairs hold their swing, and `lean` how much they’d rather be in step with all others. Without a sea (`taken` false) there is one wave only, and without a `dial` no pair can be early or late. */
  constructor({n=320,dx=.25,pull=3,firm=2,lean=.6,taken=true,dial=true}={}){
   if(n%4)throw new Error("The number of places has to be a multiple of four");
   Object.assign(this,{n,dx,pull,firm,lean,taken,dial,dt:.2*dx,time:0,c:0,k:0});for(const k of ["sig","pi","vs","vp","fs","fp","d","hop","much","t1","t2","t3"])this[k]=new Float64Array(n);
   this.x=Float64Array.from({length:n},(_,i)=>(i-(n-1)/2)*dx);
   // What the sea does to pairs that are all alike is taken off, so that those stay as they are, wherever their dials point
   if(taken){const key=n+"/"+dx;if(!known.has(key)){const at=turn=>{this.point(()=>turn).fill();this.drag();return mean(turn?this.fp:this.fs)};known.set(key,[at(0),at(.25)])}[this.c,this.k]=known.get(key)}
   this.point(()=>0)
  }
  /** Set every dial, in turns */
  point(turns){for(let i=0;i<this.n;i++){const a=2*PI*turns(this.x[i],i);this.sig[i]=cos(a);this.pi[i]=sin(a)}return this.rest()}
  /** `turns` turns in all, spread over about `wide` to both sides of `at` */
  twist(turns=1,wide=2,at=0){return this.point(x=>turns*(1+tanh((x-at)/wide))/2)}
  /** Take over dials that we have */
  set({sig,pi}){this.sig.set(sig);this.pi.set(pi);return this.rest()}
  rest(){this.vs.fill(0);this.vp.fill(0);this.time=0;return this}
  /** Two that are alike, or one and its opposite, `gap` apart: their dials add up */
  two({sig,pi},gap,alike=true){const {n,dx}=this,g=round(gap/2/dx),s=alike?1:-1;for(let i=0;i<n;i++){const j=(i+g)%n,k=(i-g+n)%n;this.sig[i]=sig[j]*sig[k]-s*pi[j]*pi[k];this.pi[i]=s*sig[j]*pi[k]+pi[j]*sig[k]}return this.rest()}
  rules(push){
   const {n,dx,sig,pi,d,hop}=this,S=soft(sig,this.t1),P=soft(pi,this.t2);
   for(let i=0;i<n;i++){const s=i%2?-1:1,j=i+1<n?i+1:0;d[i]=(push?push[i]:0)-s*P[i];hop[i]=.5/dx+s*.25*(S[i]+S[j])}
  }
  /** Work out the energies of all places and take those below zero. Without a sea, take the first one above zero. */
  fill(){
   const {n,d,hop}=this,h=new Float64Array(n*n);this.rules();for(let i=0;i<n;i++){const j=(i+1)%n;h[i*n+i]=d[i];h[i*n+j]+=hop[i];h[j*n+i]+=hop[i]}
   const q=levels(h,n);this.levels=q.e;this.wave=q.wave;let to=0,from=0;while(q.e[to]<0)to++;if(!this.taken)from=to++;
   const M=this.many=to-from;this.a=new Float64Array(n*M);this.b=new Float64Array(n*M);for(let k=0;k<M;k++){const w=q.wave(from+k);for(let i=0;i<n;i++)this.a[i*M+k]=w[i]}
   this.count();return this
  }
  count(){const {n,many:M,a,b,much}=this;for(let i=0;i<n;i++){let s=0;for(let k=i*M,e=k+M;k<e;k++)s+=a[k]*a[k]+b[k]*b[k];much[i]=s}}
  /** What the waves do to the pairs, for each length of row: into `fs` and `fp` */
  drag(){
   const {n,many:M,a,b,much,dx,t1:q,t2:p,t3:r}=this;this.count();
   for(let i=0;i<n;i++){const j=i+1<n?i+1:0;let w=0;for(let k=0,A=i*M,B=j*M;k<M;k++,A++,B++)w+=a[A]*a[B]+b[A]*b[B];q[i]=(i%2?-1:1)*w;p[i]=(i%2?1:-1)*much[i]/dx}
   for(let i=0;i<n;i++)r[i]=.5*(q[i]+q[i?i-1:n-1])/dx;soft(r,this.fs);soft(p,this.fp)
  }
  force(){
   const {n,sig,pi,fs,fp,dx,pull,firm,lean,c,k,dial}=this,D=1/dx**2,Y=pull*pull,m=lean*lean;this.drag();
   for(let i=0;i<n;i++){const l=i?i-1:n-1,r=i+1<n?i+1:0,q=.5*firm*firm*(sig[i]**2+pi[i]**2-1);fs[i]=(sig[l]-2*sig[i]+sig[r])*D-Y*(fs[i]-c*sig[i])-q*sig[i]+m*(1-sig[i]);fp[i]=dial?(pi[l]-2*pi[i]+pi[r])*D-Y*(fp[i]-k*pi[i])-q*pi[i]-m*pi[i]:0}
  }
  /** A phase at each place, and hops across every other gap, then across the rest. That loses none of any wave. */
  waves(push,t){
   const {n,many:M,a,b,d,hop}=this;this.rules(push);
   const phase=()=>{for(let i=0;i<n;i++){const c=cos(.5*t*d[i]),s=-sin(.5*t*d[i]);for(let k=i*M,e=k+M;k<e;k++){const p=a[k],q=b[k];a[k]=c*p-s*q;b[k]=c*q+s*p}}};
   const across=(first,t)=>{for(let i=first;i<n;i+=2){const j=i+1<n?i+1:0,c=cos(t*hop[i]),s=sin(t*hop[i]);for(let k=0,A=i*M,B=j*M;k<M;k++,A++,B++){const p=a[A],q=b[A],u=a[B],v=b[B];a[A]=c*p+s*v;b[A]=c*q-s*u;a[B]=c*u+s*q;b[B]=c*v-s*p}}};
   phase();across(0,.5*t);across(1,t);across(0,.5*t);phase()
  }
  /** Some steps in time. `push` says what each place costs a charge. With `rub` the swinging of the pairs dies down, everywhere alike or as much as it says for each place. `soak` swallows waves, as walls that don’t throw them back. */
  run(steps=1,{push=null,rub=0,soak=null}={}){
   const {n,many:M,dt,sig,pi,vs,vp,fs,fp,a,b}=this,kick=()=>{for(let i=0;i<n;i++){vs[i]+=.5*dt*fs[i];vp[i]+=.5*dt*fp[i]}},go=()=>{for(let i=0;i<n;i++){sig[i]+=.5*dt*vs[i];pi[i]+=.5*dt*vp[i]}};
   this.force();for(let k=0;k<steps;k++){
    kick();go();this.waves(push,dt);if(soak)for(let i=0;i<n;i++)for(let k=i*M,e=k+M;k<e;k++){a[k]*=soak[i];b[k]*=soak[i]}
    go();this.force();kick();if(rub)for(let i=0;i<n;i++){const f=1-(rub.length?rub[i]:rub)*dt;vs[i]*=f;vp[i]*=f}this.time+=dt
   }return this
  }
  /** How many waves there are at each place beyond what the sea has where all pairs are alike. One more is an electron, and one too few a positron. Neighbours are averaged, since waves here sit on every other place. */
  charge(){const {n,much}=this,q=new Float64Array(n),e=this.taken?.5:0;for(let i=0;i<n;i++)q[i]=.25*much[i?i-1:n-1]+.5*much[i]+.25*much[i+1<n?i+1:0]-e;return q}
  /** How far a place is from `at`, the short way round */
  away(i,at){const L=this.n*this.dx,r=(this.x[i]-at+1.5*L)%L-L/2;return r}
  near(at=0,room=16){const q=this.charge();let s=0;for(let i=0;i<this.n;i++)if(abs(this.away(i,at))<=room)s+=q[i];return s}
  /** Where most of the charge is, on a row that closes on itself */
  middle(){const q=this.charge(),L=this.n*this.dx;let a=0,b=0;for(let i=0;i<this.n;i++){const w=q[i]**2,t=2*PI*this.x[i]/L;a+=w*sin(t);b+=w*cos(t)}return atan2(a,b)*L/2/PI}
  /** How often the dials go round on the way round */
  turns(){let s=0;for(let i=0;i<this.n;i++){const j=(i+1)%this.n,a=atan2(this.pi[j],this.sig[j])-atan2(this.pi[i],this.sig[i]);s+=a-2*PI*round(a/(2*PI))}return s/(2*PI)}
  energy(push){
   const {n,many:M,a,b,d,hop,sig,pi,vs,vp,dx,pull,firm,lean,c,k}=this;this.rules(push);let E=0,G=0,V=0;
   for(let i=0;i<n;i++){const j=i+1<n?i+1:0,q=sig[i]**2+pi[i]**2;let s=0,w=0;for(let l=0,A=i*M,B=j*M;l<M;l++,A++,B++){s+=a[A]*a[A]+b[A]*b[A];w+=a[A]*a[B]+b[A]*b[B]}E+=d[i]*s+2*hop[i]*w-.5*(c*sig[i]**2+k*pi[i]**2)*dx;G+=((sig[j]-sig[i])**2+(pi[j]-pi[i])**2)/dx;V+=(.5*(vs[i]**2+vp[i]**2)+firm*firm/8*(q-1)**2+lean*lean*(.5*q-sig[i]+.5))*dx}
   return E+(.5*G+V)/(pull*pull)
  }
 }
 const mean=f=>f.reduce((a,b)=>a+b,0)/f.length;
 function soft(f,to){const n=f.length;for(let i=0;i<n;i++)to[i]=.25*f[i?i-1:n-1]+.5*f[i]+.25*f[i+1<n?i+1:0];return to}
 return {Row,levels}
})();
