// The pairs in ordinary space, round a line that charges move along (push3d.py), quick enough to run as you watch. Lengths are in λ₀
// and times in T₀. Everything is the same all round the line, so p has a part away from it and a part along it, and one number H at each
// distance from the line and place along it says how the pairs turn: dp/dt = curl H.
//
// On the staggered grid, row i and column k hold: p's part away from the line and H at distance i·h, p's part along it and the energy at
// (i + ½)·h. H and p's part along the line are half a cell further along. It is asked the same things as FlatWorld, and answers with a slice through the line.
export const BallWorld=(()=>{
 const W0=10*Math.PI,TAU=2*Math.PI,TOP=1.3688;
 const erf=x=>{let sum=x,term=x;if(Math.abs(x)>5)return Math.sign(x);for(let n=1;n<200;n++){term*=-x*x/n;const add=term/(2*n+1);sum+=add;if(Math.abs(add)<1e-17)break}return 2/Math.sqrt(Math.PI)*sum};
 const REACH=erf(TOP/Math.SQRT2)-Math.sqrt(2/Math.PI)*TOP*Math.exp(-TOP*TOP/2);
 // How hard a pair is to line up further, F = artanh(p)/p, and (dF/dq)/F with q = p²
 const FINE=4096,TF=new Float64Array(FINE+2),TD=new Float64Array(FINE+2);
 for(let i=0;i<=FINE+1;i++){const p=Math.min(i/FINE,.99999),q=p*p,F=q<1e-8?1+q/3:Math.atanh(p)/p;TF[i]=F;TD[i]=q<1e-4?1/3+q*(2/5-1/9):(1/(1-q)-F)/(2*q*F)}

 /** Fourier transforms of n = 2^m rows of `many` numbers each, column by column. */
 function transformer(n,many){
  let ar=new Float64Array(n*many),ai=new Float64Array(n*many);
  return (re,im,sign)=>{
   let xr=re,xi=im,yr=ar,yi=ai;
   for(let m=n/2,s=1;m>=1;m/=2,s*=2){
    for(let p=0;p<m;p++){const c=Math.cos(Math.PI*p/m),d=-sign*Math.sin(Math.PI*p/m),w=s*many;
     for(let q=0,i=p*w,j=(p+m)*w,k=2*p*w,l=k+w;q<w;q++,i++,j++,k++,l++){const a=xr[i],b=xi[i],e=xr[j],f=xi[j],u=a-e,v=b-f;yr[k]=a+e;yi[k]=b+f;yr[l]=u*c-v*d;yi[l]=u*d+v*c}}
    [xr,xi,yr,yi]=[yr,yi,xr,xi]}
   if(xr!==re){re.set(xr);im.set(xi)}
  }
 }

 return class BallWorld{
  constructor({cells=32,out=2,long=4,a=.06,step=.02,edge=.45,damp=20,width=.12,slow=0,meet=.05}={}){
   const m=Math.round(out*cells),n=long*cells,h=1/cells,N=(m+1)*n;if(n&n-1)throw new Error("The box must be 2^k cells long");
   Object.assign(this,{m,n,mid:n/2,N,h,a,step,width,slow,meet,g:W0*W0,time:0,rounds:0,broke:null,charges:[],events:[],nearest:0});
   for(const k of ["pr","pz","H","H1","H2","Pi","F","G","D","M","T","T1","T2","Hn","Pn","vn","un","Gr","Gz","Gc","Mc","vr","vz","xr","xz","w","r","d","y","Wr","Wz","turn","twist"])this[k]=new Float64Array(N);
   const off=(x,last)=>{const v=Math.max(0,1-(last-Math.abs(x))/edge);return v*v*damp*(1+2*a*W0)/this.g},half=n*h/2,far=(m+.5)*h;
   this.sr=new Float64Array(N);this.sz=new Float64Array(N);
   for(let i=0,o=0;i<=m;i++)for(let k=0;k<n;k++,o++){const z=(k-n/2)*h;this.sr[o]=Math.max(off(i*h,far),off(z,half));this.sz[o]=Math.max(off((i+.5)*h,far),off(z+h/2,half))}
   // What curl curl does to a wave along the line: a band matrix in the distance from it, made even by weighing row i with √i
   this.main=new Float64Array(m+1);this.beside=new Float64Array(m+1);this.root=Float64Array.from({length:m+1},(_,i)=>Math.sqrt(i));this.wave=Float64Array.from({length:n/2+1},(_,k)=>(2*Math.sin(Math.PI*k/n)/h)**2);
   for(let i=1;i<=m;i++){this.main[i]=(i/(i-.5)+(i<m?i/(i+.5):0))/(h*h);this.beside[i]=i<m?-Math.sqrt(i*(i+1))/(i+.5)/(h*h):0}
   this.pairs=Math.ceil(m/2);this.zr=new Float64Array(n*this.pairs);this.zi=new Float64Array(n*this.pairs);this.fft=transformer(n,this.pairs);
   this.bands=[0,1,2].map(()=>new Float64Array((n/2+1)*(m+3)));this.still=[0,1,2].map(()=>new Float64Array((n/2+1)*(m+3)));this.split(this.still,0,0);this.line=new Float64Array(m+3);this.line2=new Float64Array(m+3);
   this.guess=1+2*Math.cos(TAU*2.4*step);
   const q=TAU*4.8*step;     // see FlatWorld: how to tell a square now from half a step back, 1½ and 2½
   this.weights=(()=>{const rows=[1,3,5].map(j=>[1,Math.cos(j*q/2),Math.sin(j*q/2)]),D=(a,b,c)=>a[0]*(b[1]*c[2]-b[2]*c[1])-b[0]*(a[1]*c[2]-a[2]*c[1])+c[0]*(a[1]*b[2]-a[2]*b[1]),[a,b,c]=rows,now=[1,1,0],all=D(a,b,c);return [D(now,b,c)/all,D(a,now,c)/all,D(a,b,now)/all]})()
  }
  /** Gets even + curl curl + a2 (curl curl)² ready to be undone, for every wave along the line at once: L D Lᵀ with two bands. */
  split([d,e,f],even,a2){
   const {m,main,beside:b,wave}=this;
   for(let k=0;k<wave.length;k++)for(let i=1,o=k*(m+3)+1;i<=m;i++,o++){
    const x=main[i]+wave[k],y=i<m?main[i+1]+wave[k]:0,l1=i>1?e[o-1]:0,l2=i>2?f[o-2]:0,d1=i>1?d[o-1]:0,d2=i>2?d[o-2]:0,before=i>1?b[i-1]:0;
    d[o]=even+x+a2*(x*x+before*before+b[i]*b[i])-l1*l1*d1-l2*l2*d2;
    e[o]=(b[i]+a2*b[i]*(x+y)-(i>1?l1*d1*f[o-1]:0))/d[o];f[o]=i<m-1?a2*b[i]*b[i+1]/d[o]:0}
  }
  /** Undoes it, from x to out, `by` times over. */
  undo([d,e,f],x,out,by){
   const {m,n,pairs:P,zr,zi,root,line:u,line2:v}=this;
   for(let b=0;b<P;b++){const i=2*b+1,j=i+1,s=root[i],t=j<=m?root[j]:0;for(let k=0,o=b;k<n;k++,o+=P){zr[o]=s*x[i*n+k];zi[o]=t?t*x[j*n+k]:0}}
   this.fft(zr,zi,1);
   for(let k=0;k<=n/2;k++){const l=(n-k)%n,A=k*P,B=l*P,o=k*(m+3);
    // The two rows in each transform, and so u and v: the two halves of each wave
    for(let part=0;part<2;part++){
     for(let b=0;b<P;b++){const p=A+b,q=B+b,i=2*b+1;if(part===0){u[i]=(zr[p]+zr[q])/2;u[i+1]=(zi[p]+zi[q])/2}else{v[i]=(zi[p]-zi[q])/2;v[i+1]=(zr[q]-zr[p])/2}}}
    for(const w of [u,v]){
     for(let i=2;i<=m;i++)w[i]-=e[o+i-1]*w[i-1]+(i>2?f[o+i-2]*w[i-2]:0);
     for(let i=1;i<=m;i++)w[i]/=d[o+i];
     for(let i=m-1;i>=1;i--)w[i]-=e[o+i]*w[i+1]+(i<m-1?f[o+i]*w[i+2]:0)}
    if(m%2)u[m+1]=v[m+1]=0;
    for(let b=0;b<P;b++){const p=A+b,q=B+b,i=2*b+1,ar=u[i],ai=v[i],br=u[i+1],bi=v[i+1];zr[p]=ar-bi;zi[p]=ai+br;zr[q]=ar+bi;zi[q]=br-ai}}
   this.fft(zr,zi,-1);
   for(let k=0;k<n;k++)out[k]=0;
   for(let b=0;b<P;b++){const i=2*b+1,j=i+1,s=by/(n*root[i]),t=j<=m?by/(n*root[j]):0;for(let k=0,o=b;k<n;k++,o+=P){out[i*n+k]=s*zr[o];if(t)out[j*n+k]=t*zi[o]}}
  }
  curl(H,r,z){
   const {m,n,h}=this;
   for(let i=0;i<=m;i++){const a=i/((i+.5)*h),b=(i+1)/((i+.5)*h),q=i*n;for(let k=0;k<n;k++){const o=q+k;r[o]=(H[k?o-1:o+n-1]-H[o])/h;z[o]=i<m?b*H[o+n]-a*H[o]:0}}
  }
  whirl(r,z,out){
   const {m,n,h}=this;for(let k=0;k<n;k++)out[k]=0;
   for(let i=1;i<=m;i++){const q=i*n;for(let k=0;k<n;k++){const o=q+k;out[o]=(r[k<n-1?o+1:q]-r[o]-z[o]+z[o-n])/h}}
  }
  /** Squares at whole cells out (r) and half cells along (z), brought to the middles of the cells and added to `out` */
  gather(r,z,out,by=1){
   const {m,n}=this;
   for(let i=0;i<=m;i++){const a=by*i/(i+.5)/2,b=by*(i+1)/(i+.5)/2,q=i*n;for(let k=0;k<n;k++){const o=q+k,p=k?o-1:o+n-1,x=r[o],y=i<m?r[o+n]:0,s=z[o],t=z[p];out[o]+=a*x*x+b*y*y+by*(s*s+t*t)/2}}
  }
  /** The same for squares of something at the corners, times by */
  corners(x,out,by=1){
   const {m,n}=this;
   for(let i=0;i<=m;i++){const a=by*i/(i+.5)/4,b=by*(i+1)/(i+.5)/4,q=i*n;for(let k=0;k<n;k++){const o=q+k,p=k?o-1:o+n-1,s=x[o],t=x[p],u=i<m?x[o+n]:0,v=i<m?x[p+n]:0;out[o]+=a*(s*s+t*t)+b*(u*u+v*v)}}
  }
  /** F, G, dG/dq over G, and M, with p taken `ahead` further on as it goes now. `quiet` is for looking, which can't break anything. */
  stiffen(ahead,quiet,pr=this.pr,pz=this.pz){
   const {N,vr,vz,xr,xz,F,G,D,M,w,slow}=this;let r=pr,z=pz,top=0;
   if(ahead){r=xr;z=xz;for(let o=0;o<N;o++){r[o]=pr[o]+ahead*vr[o];z[o]=pz[o]+ahead*vz[o]}}
   w.fill(0);this.gather(r,z,w);
   for(let o=0;o<N;o++){const q=w[o];if(q>top)top=q;const at=Math.min(Math.sqrt(q),.9999)*FINE,j=at|0,f=at-j;F[o]=G[o]=TF[j]+f*(TF[j+1]-TF[j]);D[o]=TD[j]+f*(TD[j+1]-TD[j]);if(slow)M[o]=1/(1-Math.min(q,.9998))}
   if(quiet)return;this.top=Math.sqrt(top);if(!(top<.9998)&&this.broke===null)this.broke=this.time
  }
  /** From the middles to where p's two parts are, and to the corners */
  spread(x,r,z,c){
   const {m,n}=this;
   for(let i=0;i<=m;i++){const q=i*n;for(let k=0;k<n;k++){const o=q+k,j=k<n-1?o+1:q;z[o]=(x[o]+x[j])/2;r[o]=i?(x[o]+x[o-n])/2:x[o];if(c)c[o]=i?(x[o]+x[o-n]+x[j]+x[j-n])/4:z[o]}}
  }
  /** The momentum that goes with H */
  momentum(H,out){
   const {m,n,N,h,g,slow,Gr,Gz,Gc,Mc,xr:r,xz:z,y:c}=this,a2=this.a**2;
   this.curl(H,r,z);this.whirl(r,z,c);
   for(let o=0;o<N;o++){r[o]*=Gr[o];z[o]*=Gz[o];c[o]*=a2*Gc[o]}
   for(let i=0;i<=m;i++){const a=i/((i+.5)*h),b=(i+1)/((i+.5)*h),q=i*n;for(let k=0;k<n;k++){const o=q+k;r[o]+=(c[k?o-1:o+n-1]-c[o])/h;if(i<m)z[o]+=b*c[o+n]-a*c[o]}}
   this.whirl(r,z,out);for(let o=n;o<N;o++)out[o]=out[o]/g+(slow?Mc[o]*H[o]:H[o])
  }
  /** Finds the H whose momentum is Pi, by conjugate gradients */
  solve(Pi,H,tolerance=1e-4){
   const {m,n,N,g,slow,G,M,r,d,w,Gr,Gz,Gc,Mc}=this,z=this.Wr;let low=1e9,high=0,least=1e9,most=0;
   for(let o=0;o<N;o++){if(G[o]<low)low=G[o];if(G[o]>high)high=G[o];if(slow){if(M[o]<least)least=M[o];if(M[o]>most)most=M[o]}}
   const mid=(low+high)/2/g,even=slow?(least+most)/2:1,dot=(x,y)=>{let s=0;for(let i=1;i<=m;i++){let t=0;for(let o=i*n,e=o+n;o<e;o++)t+=x[o]*y[o];s+=i*t}return s};
   this.spread(G,Gr,Gz,Gc);if(slow)this.spread(M,this.xr,this.xz,Mc);this.split(this.bands,even/mid,this.a**2);
   this.momentum(H,w);for(let o=n;o<N;o++)r[o]=Pi[o]-w[o];
   this.undo(this.bands,Pi,z,1/mid);const enough=tolerance**2*dot(Pi,z);
   this.undo(this.bands,r,z,1/mid);d.set(z);let left=dot(r,z),k=0;
   for(;k<60&&left>enough&&left>1e-40;k++){
    this.momentum(d,w);const by=left/dot(d,w);for(let o=n;o<N;o++){H[o]+=by*d[o];r[o]-=by*w[o]}
    this.undo(this.bands,r,z,1/mid);const now=dot(r,z),on=now/left;left=now;for(let o=n;o<N;o++)d[o]=z[o]+on*d[o]}
   this.rounds=k
  }
  /** How hard each pair pulls back, in Wr and Wz, with the turning worked out for now. The momentum is known half a step ago. Where a charge
   *  slows light, how hard the magnetic field pulls matters too much to guess it from the last few half steps, as is done otherwise. */
  pull(){
   const {N,g,step,slow,M,T,T1,T2,turn,twist,pr,pz,Wr,Wz,H,H1,Hn,Pi,Pn}=this,[t0,t1,t2]=this.weights;
   if(!slow)for(let o=0;o<N;o++)turn[o]=Math.max(0,t0*T[o]+t1*T1[o]+t2*T2[o])/g;
   else if(!this.now){
    const {vn,un}=this,see=()=>{this.curl(Hn,vn,un);turn.fill(0);twist.fill(0);this.turning(turn,vn,un);this.corners(Hn,twist);for(let o=0;o<N;o++){turn[o]/=g;twist[o]*=M[o]*M[o]}};
    for(let o=0;o<N;o++)Hn[o]=1.5*H[o]-.5*H1[o];see();this.back(pr,pz,Wr,Wz);
    for(let o=0;o<N;o++){Wr[o]+=this.sr[o]*vn[o];Wz[o]+=this.sz[o]*un[o]}this.whirl(Wr,Wz,Pn);for(let o=0;o<N;o++)Pn[o]=Pi[o]-step/2*Pn[o];
    this.solve(Pn,Hn);see();this.now=true}
   this.back(pr,pz,Wr,Wz)
  }
  /** The same for any p, from its F, G and D and the turning last worked out. A jump leaves the momentum as it is, not H, and so it leaves
   *  `twist`, M²H², as it is too. */
  back(pr,pz,r,z){
   const {N,F,G,D,turn,twist,w}=this;for(let o=0;o<N;o++)w[o]=F[o]-G[o]*D[o]*turn[o]-twist[o];
   this.spread(w,r,z);for(let o=0;o<N;o++){r[o]*=pr[o];z[o]*=pz[o]}
  }
  advance(){
   if(this.broke!==null)return false;
   const {N,n,step,pr,pz,vr,vz,sr,sz,H,H1,H2,Pi,Wr,Wz,xr,xz,w,T,T1,T2}=this,c=this.guess;
   this.stiffen(0);this.pull();
   // A jump comes in the middle of this push on the momenta, so half of it is what it was before the jump.
   if(this.before){const [r,z]=this.before;for(let o=0;o<N;o++){Wr[o]=(Wr[o]+r[o])/2;Wz[o]=(Wz[o]+z[o])/2}this.before=null}
   for(let o=0;o<N;o++){xr[o]=Wr[o]+sr[o]*vr[o];xz[o]=Wz[o]+sz[o]*vz[o]}
   this.whirl(xr,xz,w);for(let o=n;o<N;o++){Pi[o]-=step*w[o];const next=c*(H[o]-H1[o])+H2[o];H2[o]=H1[o];H1[o]=H[o];H[o]=next}
   this.curl(H,vr,vz);this.stiffen(step/2);this.solve(Pi,H);this.curl(H,vr,vz);
   T2.set(T1);T1.set(T);T.fill(0);this.turning(T);
   for(let o=0;o<N;o++){pr[o]+=step*vr[o];pz[o]+=step*vz[o]}
   this.time+=step;this.now=false;return true
  }
  /** |v|² + a²|curl v|² at the middles, added to `out` */
  turning(out,vr=this.vr,vz=this.vz){const {w}=this;this.gather(vr,vz,out);this.whirl(vr,vz,w);this.corners(w,out,this.a**2)}

  // --- Charges, as {x, y, align}. Their y stays 0.
  strength(c){return c.align*4*Math.PI*(TOP*this.width)**2/REACH}
  /** How a charge at x is spread: [away from the line, along it], whose products are its density. At half cells along, or over each whole cell. */
  shape(c,x,whole=false){
   const {m,n,mid,h,width:s}=this,away=new Float64Array(m+1),along=new Float64Array(n);let all=0;
   for(let i=0;i<m;i++){away[i]=Math.exp(-(((i+.5)*h)**2)/(2*s*s));all+=away[i]*TAU*(i+.5)*h*h}const by=this.strength(c)/all;for(let i=0;i<m;i++)away[i]*=by;
   const end=k=>erf(((k-mid-.5)*h-x)/(Math.SQRT2*s));for(let k=0;k<n;k++)along[k]=whole?(end(k+1)-end(k))/(2*h):Math.exp(-(((k-mid+.5)*h-x)**2)/(2*s*s))/(Math.sqrt(TAU)*s);
   return [away,along]
  }
  /** Any field with these charges, less what swirls: at rest if the pairs were all equally stiff */
  settle(charges,pr,pz){
   const {m,n,N,h,w,y:H,xr,xz}=this,rho=new Float64Array(N);pr.fill(0);pz.fill(0);
   for(const c of charges){const [a,b]=this.shape(c,c.x,true);for(let i=0;i<m;i++)for(let k=0;k<n;k++)rho[i*n+k]+=a[i]*b[k]}
   let out=0;
   for(let i=0;i<=m;i++){let mean=0,sum=0,all=0;for(let k=0;k<n;k++)mean+=rho[i*n+k]/n;for(let k=0;k<n;k++){sum+=(rho[i*n+k]-mean)*h;pz[i*n+k]=sum;all+=sum/n}for(let k=0;k<n;k++){pz[i*n+k]=i<m?pz[i*n+k]-all:0;pr[i*n+k]=i?out/i:0}out+=(i+.5)*mean*h}
   this.whirl(pr,pz,w);this.undo(this.still,w,H,1);this.curl(H,xr,xz);for(let o=0;o<N;o++){pr[o]-=xr[o];pz[o]-=xz[o]}
  }
  /** The field of the charges once all is still. */
  begin(){
   const {N,F,D,w,y:H,xr,xz,Wr,Wz,pr,pz}=this;for(const k of ["H","H1","H2","Pi","T","T1","T2","vr","vz","turn","twist"])this[k].fill(0);this.before=null;this.now=true;
   this.settle(this.charges,pr,pz);
   for(let k=0;k<400&&this.charges.length;k++){
    this.stiffen(0,true);if(!(Math.max(...w)<.9998)){this.broke=this.time;return}
    let stiffest=1;for(let o=0;o<N;o++)stiffest=Math.max(stiffest,F[o]*(1+2*w[o]*D[o]));
    this.spread(F,Wr,Wz);for(let o=0;o<N;o++){Wr[o]*=pr[o];Wz[o]*=pz[o]}
    this.whirl(Wr,Wz,w);this.undo(this.still,w,H,2/(1+stiffest));this.curl(H,xr,xz);let most=0;for(let o=0;o<N;o++){pr[o]-=xr[o];pz[o]-=xz[o];most=Math.max(most,Math.abs(H[o]))}
    if(most<1e-11)break}
  }
  look(){}
  /** How the pairs pull each charge, as [x, y, how stiffly they would meet a jump] */
  tug(){
   const {m,n,h,F,Wz,xr,xz}=this;this.stiffen(0,true);this.pull();this.spread(F,xr,xz);
   return this.charges.map(c=>{const [a,b]=this.shape(c,c.x);let x=0,stiff=0;for(let i=0;i<m;i++){const A=a[i]*TAU*(i+.5)*h**3;for(let k=0,o=i*n;k<n;k++,o++){const s=A*b[k];x+=s*Wz[o];stiff+=s*a[i]*b[k]*xz[o]}}return [x,0,stiff]})
  }
  /** Every charge jumps at once, along the line and the way it is pulled, just so far that the energy is what it was. `outside` is any other
   *  pull on each. Without `keep` they go half as far, to where the energy is least. */
  leap(outside=[],keep=true){
   const {charges,m,n,N,h,pr,pz,Wr,Wz,vr,d:X,y:R,xr,r:Z,xz:P}=this;let pull=0,work=0;
   const way=this.tug().map(([x,,stiff],i)=>{const a=outside[i]?.[0]??0,f=x+a,d=f/stiff;pull+=f*d;work+=a*d;return d}),from=[Wr.slice(),Wz.slice()];
   this.before??=from;if(!(pull>1e-26))return way.map(()=>[0,0]);
   const ahead=far=>{X.fill(0);charges.forEach((c,q)=>{const e=far*way[q],[a,b]=this.shape(c,c.x+e/2);for(let i=0;i<m;i++)for(let k=0,o=i*n;k<n;k++,o++)X[o]-=a[i]*b[k]*e});for(let o=0;o<N;o++)Z[o]=pz[o]+X[o]};
   let far=1;
   for(let k=0;k<5;k++){        // the energy it takes, for each bit of the way, rises evenly from -pull and should come to nothing
    ahead(far);this.stiffen(0,true,pr,Z);this.back(pr,Z,Wr,Wz);let takes=0;for(let i=0;i<m;i++){let row=0;for(let o=i*n,e=o+n;o<e;o++)row+=(from[1][o]+Wz[o])*X[o];takes+=row*(i+.5)}
    const off=(takes*TAU*h**3/2-work*far)/far;if(Math.abs(off)<1e-5*pull)break;far*=pull/Math.max(pull/4,pull+off)}
   if(!keep)far/=2;
   ahead(far);pz.set(Z);charges.forEach((c,q)=>c.x+=far*way[q]);return way.map(v=>[far*v,0])
  }
  /** Two unlike charges that have met cancel. */
  meetUp(){
   const [a,b]=this.charges;if(!b||a.align!==-b.align||Math.abs(a.x-b.x)>=this.meet)return;
   const r=new Float64Array(this.N),z=new Float64Array(this.N);this.settle([a,b],r,z);for(let o=0;o<this.N;o++){this.pr[o]-=r[o];this.pz[o]-=z[o]}
   this.events.push({t:this.time,kind:"cancel",x:(a.x+b.x)/2,y:0});this.charges=[]
  }
  /** Moves the view on by whole cells along the line */
  roll(across){
   const {n,m,h}=this,by=((across%n)+n)%n;if(!by)return;const row=new Float64Array(n);
   for(const x of [this.pr,this.pz,this.H,this.H1,this.H2,this.Pi,this.T,this.T1,this.T2,this.vr,this.vz,this.turn,this.twist,...(this.before??[])])
    for(let i=0;i<=m;i++){const q=i*n;row.set(x.subarray(q,q+n));for(let k=0;k<n;k++)x[q+k]=row[(k+by)%n]}
   for(const c of this.charges)c.x-=across*h
  }
  /** A slice through the line, as FlatWorld lays out its fields: [p along x, p along y, magnetic field towards you], `size` places each way, 4 λ₀ across if `size` is 64 */
  slice(size=64,apart=1/16){
   const {m,n,mid,h,pr,pz,H}=this,out=[0,1,2].map(()=>new Float32Array(size*size)),wide=Math.round(apart/h);
   for(let I=0;I<size;I++){const k=mid+wide*(I-size/2);if(k<0||k>=n)continue;const b=k?k-1:n-1;
    for(let J=0;J<size;J++){const y=J-size/2,i=wide*Math.abs(y),o=i*n+k,p=i*n+b,q=I*size+J;if(i>m)continue;const up=Math.sign(y),in1=i?o-n:o,in2=i?p-n:p;
     out[0][q]=(pz[o]+pz[p]+pz[in1]+pz[in2])/4;out[1][q]=up*pr[o];out[2][q]=up*(H[o]+H[p])/2}}
   return out
  }
  /** The energy, worked out as push3d.py does. For checks. */
  energy(){
   const {m,n,N,h,H,Pi,w}=this;w.fill(0);this.gather(this.pr,this.pz,w);let all=0;
   for(let i=0;i<=m;i++){let lie=0,turn=0;for(let o=i*n,e=o+n;o<e;o++){const q=Math.min(w[o],.99998),p=Math.sqrt(q);lie+=p*Math.atanh(p)+Math.log1p(-q)/2;turn+=H[o]*Pi[o]/2}all+=(lie*(i+.5)+turn*i)*TAU*h**3}
   return all
  }
 }
})();
