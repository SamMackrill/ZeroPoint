// The flat world of flat_light.py, quick enough to run as you watch. Lengths are in λ₀ and times in T₀.
//
// Everything is kept in Fourier space: the light u and its momentum s, and for the charge's own field the swirl ψ, with
// p = (field of the charges) + curl(ψ z), and its momentum S. Two real fields share each complex transform.
export const FlatWorld=(()=>{
 const W0=10*Math.PI,TAU=2*Math.PI,TOP=1.5852010652,SPREAD=TOP/(1-Math.exp(-TOP*TOP/2));
 const field=n=>({re:new Float64Array(n),im:new Float64Array(n)});

 /** Stockham transforms of n columns side by side, for n = 2^k. The result is transposed. */
 function transformer(n){
  const N=n*n,stages=[];let spare=field(N);
  for(let m=n,s=n;m>1;){
   const r=m%4===0?4:2,w=[];for(let p=0;p<m/r;p++)for(let j=1;j<r;j++)w.push(Math.cos(TAU*p*j/m),-Math.sin(TAU*p*j/m));
   stages.push([r,m/r,s,Float64Array.from(w)]);m/=r;s*=r
  }
  function pass(x,y,[r,m,s,w],sign){
   const a=x.re,b=x.im,c=y.re,d=y.im;
   if(r===2){for(let p=0;p<m;p++){const wr=w[2*p],wi=sign*w[2*p+1];let i=s*p,j=s*(p+m),k=2*s*p,l=k+s;
     for(let q=0;q<s;q++,i++,j++,k++,l++){const ar=a[i],ai=b[i],br=a[j],bi=b[j],dr=ar-br,di=ai-bi;c[k]=ar+br;d[k]=ai+bi;c[l]=dr*wr-di*wi;d[l]=dr*wi+di*wr}}return}
   for(let q=0,i0=0,i1=s*m,i2=2*s*m,i3=3*s*m;q<s;q++,i0++,i1++,i2++,i3++){          // p = 0, where every factor is 1
    const ar=a[i0],ai=b[i0],br=a[i1],bi=b[i1],cr=a[i2],ci=b[i2],dr=a[i3],di=b[i3];
    const er=ar+cr,ei=ai+ci,fr=ar-cr,fi=ai-ci,gr=br+dr,gi=bi+di,hr=sign*(di-bi),hi=sign*(br-dr);
    c[q]=er+gr;d[q]=ei+gi;c[q+s]=fr-hr;d[q+s]=fi-hi;c[q+2*s]=er-gr;d[q+2*s]=ei-gi;c[q+3*s]=fr+hr;d[q+3*s]=fi+hi
   }
   for(let p=1;p<m;p++){
    const w1=w[6*p],v1=sign*w[6*p+1],w2=w[6*p+2],v2=sign*w[6*p+3],w3=w[6*p+4],v3=sign*w[6*p+5];
    let i0=s*p,i1=i0+s*m,i2=i1+s*m,i3=i2+s*m,o0=4*s*p,o1=o0+s,o2=o1+s,o3=o2+s;
    for(let q=0;q<s;q++,i0++,i1++,i2++,i3++,o0++,o1++,o2++,o3++){
     const ar=a[i0],ai=b[i0],br=a[i1],bi=b[i1],cr=a[i2],ci=b[i2],dr=a[i3],di=b[i3];
     const er=ar+cr,ei=ai+ci,fr=ar-cr,fi=ai-ci,gr=br+dr,gi=bi+di,hr=sign*(di-bi),hi=sign*(br-dr);   // h = ±i(b - d)
     c[o0]=er+gr;d[o0]=ei+gi;
     let xr=fr-hr,xi=fi-hi;c[o1]=xr*w1-xi*v1;d[o1]=xr*v1+xi*w1;
     xr=er-gr;xi=ei-gi;c[o2]=xr*w2-xi*v2;d[o2]=xr*v2+xi*w2;
     xr=fr+hr;xi=fi+hi;c[o3]=xr*w3-xi*v3;d[o3]=xr*v3+xi*w3
    }}
  }
  function turn(x,y){for(let I=0;I<n;I+=16)for(let J=0;J<n;J+=16)for(let i=I;i<I+16&&i<n;i++)for(let j=J;j<J+16&&j<n;j++){y.re[j*n+i]=x.re[i*n+j];y.im[j*n+i]=x.im[i*n+j]}}
  /** Transforms z in place; sign is 1 for forward and -1 for back. */
  return (z,sign)=>{
   let x={re:z.re,im:z.im},y=spare;const swap=()=>{const t=x;x=y;y=t};
   for(let axis=0;axis<2;axis++){for(const stage of stages){pass(x,y,stage,sign);swap()}if(axis===0){turn(x,y);swap()}}
   if(sign<0){const a=x.re,b=x.im,f=1/N;for(let i=0;i<N;i++){a[i]*=f;b[i]*=f}}
   z.re=x.re;z.im=x.im;spare={re:y.re,im:y.im}
  }
 }

 /** F, how much harder pairs are to line up any further at |p|² = q, and (dF/dq)/F. */
 function harder(q){
  if(q<1e-4)return [1+q/3+q*q/5,1/3+q*(2/5-1/9)];
  const p=Math.sqrt(q),F=.5*Math.log((1+p)/(1-p))/p;return [F,(1/(1-q)-F)/(2*q*F)]
 }
 // The same from a table in |p|, since this is needed everywhere at every step.
 const FINE=4096,TF=new Float64Array(FINE+2),TD=new Float64Array(FINE+2);
 for(let i=0;i<=FINE+1;i++){const p=Math.min(i/FINE,.99999);[TF[i],TD[i]]=harder(p*p)}
 function energyOf(q){if(q<1e-6)return q/2+q*q/12;const p=Math.sqrt(q);return p*.5*Math.log((1+p)/(1-p))+.5*Math.log(1-q)}

 /** Reads [[r, u], ...] at any r, and as nothing past its end. */
 const reader=shape=>r=>{let i=0;while(i<shape.length-1&&shape[i+1][0]<r)i++;if(i===shape.length-1)return 0;const a=shape[i],b=shape[i+1];return a[1]+(b[1]-a[1])*Math.max(0,(r-a[0])/(b[0]-a[0]))};

 return class FlatWorld{
  constructor({n=64,length=3,a=.06,step=.02,edge=.45,damp=20,width=.12,limit=null,whole=false,heed=.2,hop=.01,unit=0,life=1,reach=.25,meet=.05}={}){
   const N=n*n;Object.assign(this,{n,N,length,h:length/n,a,step,width,g:W0*W0,time:0,rounds:0,charges:[],broke:null,limit,passed:0,whole,heed,hop,unit,life,reach,meet,events:[],nearest:0});
   this.waiting=unit?field(N):null;       // ends that wait to come free as whole charges
   this.laid=field(N);this.some=false;this.gone=limit?new Float32Array(N):null;   // charge left where pairs let go, whether there is any, and how much let go
   this.fft=transformer(n);
   const wave=i=>TAU/length*(i<=n/2?i:i-n);
   // Fourier arrays are transposed: [ky][kx]. A first derivative leaves out the shortest wave.
   this.kx=new Float64Array(N);this.ky=new Float64Array(N);this.k2=new Float64Array(N);this.q2=new Float64Array(N);this.mirror=new Int32Array(N);
   for(let j=0;j<n;j++)for(let i=0;i<n;i++){const o=j*n+i,x=wave(i),y=wave(j);this.kx[o]=i===n/2?0:x;this.ky[o]=j===n/2?0:y;this.k2[o]=x*x+y*y;this.q2[o]=this.kx[o]**2+this.ky[o]**2;this.mirror[o]=(n-j)%n*n+(n-i)%n}
   this.sigma=new Float64Array(N);
   const ramp=i=>{const away=Math.min(length/2-Math.abs((i-n/2)*this.h),edge);return away<edge?damp*(1+2*a*W0)/this.g*(1-away/edge)**2:0};
   for(let i=0;i<n;i++)for(let j=0;j<n;j++)this.sigma[i*n+j]=Math.max(ramp(i),ramp(j));
   for(const k of ["u","s","psi","S","v","B","v1","B1","v2","B2","rho","r1","r2","d1","d2","w1","w2"])this[k]=field(N);
   this.pack=[0,1,2].map(()=>field(N));this.work=[0,1,2].map(()=>field(N));this.keep=[0,1,2].map(()=>field(N));this.keep1=[0,1,2].map(()=>field(N));this.keep2=[0,1,2].map(()=>field(N));this.near1=new Float64Array(N);this.near2=new Float64Array(N);
   this.row=99;this.known=0;      // steps since `keep` was last worked out afresh, and how much of px, py and uz is up to date
   this.F=new Float64Array(N);this.G=new Float64Array(N);this.D=new Float64Array(N);this.T=new Float64Array(N);this.T1=new Float64Array(N);this.T2=new Float64Array(N);
   this.px=new Float64Array(N);this.py=new Float64Array(N);this.uz=new Float64Array(N);
   this.guess=1+2*Math.cos(TAU*2.4*step)      // light and the ringing of a charge's field both turn about 2.4 times a T₀
   // Its square, T, is known half a step back, then 1½ and 2½. These weights give it now, exact for a steady part and one that turns twice as fast.
   const q=TAU*4.8*step;
   this.weights=(()=>{const rows=[1,3,5].map(j=>[1,Math.cos(j*q/2),Math.sin(j*q/2)]),D=(a,b,c)=>a[0]*(b[1]*c[2]-b[2]*c[1])-b[0]*(a[1]*c[2]-a[2]*c[1])+c[0]*(a[1]*b[2]-a[2]*b[1]),[a,b,c]=rows,now=[1,1,0],all=D(a,b,c);return [D(now,b,c)/all,D(a,now,c)/all,D(a,b,now)/all]})();
  }
  /** Splits a transform of two real fields a + ib. */
  split(z,a,b){
   const {re,im}=z,m=this.mirror;
   for(let i=0;i<this.N;i++){const j=m[i],x=re[i],y=im[i],X=re[j],Y=im[j];a.re[i]=(x+X)/2;a.im[i]=(y-Y)/2;b.re[i]=(y+Y)/2;b.im[i]=(X-x)/2}
  }
  /** Makes sure z is still the transform of a real field. Rounding slowly spoils that, and then the solver stalls. */
  real({re,im}){
   for(let i=0;i<this.N;i++){const j=this.mirror[i];if(j<i)continue;const a=(re[i]+re[j])/2,b=(im[i]-im[j])/2;re[i]=re[j]=a;im[i]=b;im[j]=-b}
  }
  /** Σ of the charges' densities, less the average, with each charge {x, y, align}. */
  setCharge(out,charges){
   const {n,kx,ky,width,h,length}=this,ex=this.d1.re,ey=this.d1.im,A=1/(h*h);out.re.fill(0);out.im.fill(0);
   // A round Gaussian is a product of one in x and one in y, and so is its place.
   for(const c of charges){const size=c.align*width*SPREAD*TAU*A;
    for(let i=0;i<n;i++){const x=kx[i],y=ky[i*n],X=x*(c.x+length/2),Y=y*(c.y+length/2),short=i===n/2?0:1,p=short*Math.exp(-x*x*width*width/2),q=short*Math.exp(-y*y*width*width/2);
     ex[i]=p*Math.cos(X);ex[n+i]=-p*Math.sin(X);ey[i]=q*Math.cos(Y);ey[n+i]=-q*Math.sin(Y)}
    for(let j=0;j<n;j++){const yr=size*ey[j],yi=size*ey[n+j];if(Math.hypot(yr,yi)<1e-9*Math.abs(size))continue;
     for(let i=0,o=j*n;i<n;i++,o++){const xr=ex[i],xi=ex[n+i];out.re[o]+=xr*yr-xi*yi;out.im[o]+=xr*yi+xi*yr}}}
   out.re[0]=out.im[0]=0
  }
  /** Brings px, py and uz up to date, if anything but a plain step has changed them. */
  look(){if(this.known===2)return;this.setCharge(this.rho,this.charges);
   if(this.some){const {rho,laid}=this;for(let i=1;i<this.N;i++){rho.re[i]+=laid.re[i];rho.im[i]+=laid.im[i]}}
   this.see(this.known===1);this.known=2}
  get charges(){return this.list}
  set charges(list){this.list=list;this.known=0}
  /** Real p and u, from the charges, the swirl and the light. */
  see(lightKnown){
   const {kx,ky,k2,N,rho,psi,u}=this,[z,w]=this.work;
   for(let i=0;i<N;i++){const f=k2[i]?1/k2[i]:0,rr=rho.re[i]*f,ri=rho.im[i]*f,x=kx[i],y=ky[i];
    // p = -grad φ + curl(ψ z), with φ = -ρ/k² ... so p̂ = -i k ρ̂/k² + i (ky, -kx) ψ̂
    const xr=x*ri-y*psi.im[i],xi=-x*rr+y*psi.re[i],yr=y*ri+x*psi.im[i],yi=-y*rr-x*psi.re[i];
    z.re[i]=xr-yi;z.im[i]=xi+yr;w.re[i]=u.re[i];w.im[i]=u.im[i]}
   this.fft(z,-1);this.px.set(z.re);this.py.set(z.im);
   if(!lightKnown){this.fft(w,-1);this.uz.set(w.re)}
  }
  /** F, G and dG/dq over G at p + ahead × (last velocities). `quiet` is for looking back, which can't break anything. Pairs that can let go
   *  never pull harder than they do at the limit. */
  stiffen(ahead,quiet){
   const {N,px,py,uz,F,G,D,keep}=this,vz=keep[0].re,Bx=keep[1].im,By=keep[2].re,most=(this.limit||1)**2;let top=0;
   for(let i=0;i<N;i++){const x=px[i]+ahead*By[i],y=py[i]-ahead*Bx[i],z=uz[i]+ahead*vz[i],q=Math.min(x*x+y*y+z*z,most);if(q>top)top=q;
    const at=Math.min(Math.sqrt(q),.9999)*FINE,j=at|0,f=at-j;F[i]=G[i]=TF[j]+f*(TF[j+1]-TF[j]);D[i]=TD[j]+f*(TD[j+1]-TD[j])}
   if(quiet)return;this.top=Math.sqrt(top);if(!(top<.9998)&&!this.broke)this.broke=this.time
  }
  /** Real v, its slopes, and the slopes and curl of the own field's B, in out: [v + i ∂x v, ∂y v + i ∂x B, ∂y B + i ∇²B].
   *  `half` is 1 for v alone, 2 for B alone and 3 for both. */
  spread(v,B,out,half=3){
   const {kx,ky,k2,N}=this,[a,b,c]=out,V=half&1?1:0,W=half&2?1:0;
   if(V)for(let i=0;i<N;i++){const x=kx[i],vr=v.re[i],vi=v.im[i];a.re[i]=vr-x*vr;a.im[i]=vi-x*vi}
   for(let i=0;i<N;i++){const x=W*kx[i],y=V*ky[i];b.re[i]=-y*v.im[i]-x*B.re[i];b.im[i]=y*v.re[i]-x*B.im[i]}
   if(W)for(let i=0;i<N;i++){const y=ky[i],q=k2[i],br=B.re[i],bi=B.im[i];c.re[i]=-y*bi+q*bi;c.im[i]=y*br-q*br}
   if(V)this.fft(a,-1);this.fft(b,-1);if(W)this.fft(c,-1)
  }
  /** The momenta of velocities whose real fields are in z. Overwrites z. */
  gather(z,v,B,s,S,half=3){
   const {N,G,kx,ky,k2,g,mirror:m}=this,a2=this.a*this.a,[a,b,c]=z;
   for(let k=0;k<3;k++){if(half!==3&&k===(half===1?2:0))continue;const {re,im}=z[k];for(let i=0;i<N;i++){re[i]*=G[i];im[i]*=G[i]}this.fft(z[k],1)}
   if(half&1){for(let i=0;i<N;i++){const j=m[i],x=kx[i],y=ky[i],q=k2[i]?1/k2[i]:0;
    const vr=(a.re[i]+a.re[j])/2,vi=(a.im[i]-a.im[j])/2,vxr=(a.im[i]+a.im[j])/2,vxi=(a.re[j]-a.re[i])/2,vyr=(b.re[i]+b.re[j])/2,vyi=(b.im[i]-b.im[j])/2;
    s.re[i]=v.re[i]*q+(vr+a2*(x*vxi+y*vyi))/g;s.im[i]=v.im[i]*q+(vi-a2*(x*vxr+y*vyr))/g}
    s.re[0]=s.im[0]=0}
   if(half&2)for(let i=0;i<N;i++){const j=m[i],x=kx[i],y=ky[i],q=k2[i];
    const bxr=(b.im[i]+b.im[j])/2,bxi=(b.re[j]-b.re[i])/2,byr=(c.re[i]+c.re[j])/2,byi=(c.im[i]-c.im[j])/2,lr=(c.im[i]+c.im[j])/2,li=(c.re[j]-c.re[i])/2;
    S.re[i]=B.re[i]+(x*bxi+y*byi-a2*q*lr)/g;S.im[i]=B.im[i]+(-x*bxr-y*byr-a2*q*li)/g}
  }
  /** Finds the velocities v and B with momenta s and S half a step on, by conjugate gradients on each half of the problem. */
  solve(tolerance=3e-4){
   const {N,k2,q2,g,G,v,B,s,S,r1,r2,d1,d2,w1,w2,keep,work,near1,near2}=this,a2=this.a*this.a;
   // Guess the next in a row of values that mix a steady part with one that turns at a known rate. Their real fields go the same way.
   const c=this.guess,on=(x,x1,x2)=>{for(const k of ["re","im"]){const a=x[k],b=x1[k],e=x2[k];for(let i=0;i<N;i++){const next=c*(a[i]-b[i])+e[i];e[i]=b[i];b[i]=a[i];a[i]=next}}};
   on(v,this.v1,this.v2);on(B,this.B1,this.B2);this.real(v);this.real(B);
   if(this.row<64){for(let k=0;k<3;k++)on(keep[k],this.keep1[k],this.keep2[k]);this.row++}
   else{this.spread(v,B,keep);this.spread(this.v1,this.B1,this.keep1);this.spread(this.v2,this.B2,this.keep2);this.row=0}
   this.stiffen(this.step/2);
   let low=1e9,high=0;for(let i=0;i<N;i++){if(G[i]<low)low=G[i];if(G[i]>high)high=G[i]}
   const mid=(low+high)/2/g;for(let i=0;i<N;i++){near1[i]=k2[i]?1/(1/k2[i]+mid*(1+a2*q2[i])):0;near2[i]=1/(1+mid*(q2[i]+a2*k2[i]*k2[i]))}
   work.forEach((z,j)=>{z.re.set(keep[j].re);z.im.set(keep[j].im)});
   this.gather(work,v,B,w1,w2);
   let z1=0,z2=0,all1=1e-60,all2=1e-60;
   for(let i=0;i<N;i++){const p=near1[i],q=near2[i];
    r1.re[i]=s.re[i]-w1.re[i];r1.im[i]=s.im[i]-w1.im[i];r2.re[i]=S.re[i]-w2.re[i];r2.im[i]=S.im[i]-w2.im[i];
    d1.re[i]=p*r1.re[i];d1.im[i]=p*r1.im[i];d2.re[i]=q*r2.re[i];d2.im[i]=q*r2.im[i];
    z1+=p*(r1.re[i]**2+r1.im[i]**2);z2+=q*(r2.re[i]**2+r2.im[i]**2);all1+=p*(s.re[i]**2+s.im[i]**2);all2+=q*(S.re[i]**2+S.im[i]**2)}
   const t=tolerance*tolerance;all2=Math.max(all2,1e-3*all1);all1=Math.max(all1,1e-6*all2);      // a half with next to nothing in it needs less care
   const [A,b,C]=keep,copy=this.pack,[x,y,z]=copy;
   let round=0;
   for(;round<40;round++){
    const half=(z1>t*all1?1:0)|(z2>t*all2?2:0);if(!half)break;
    this.spread(d1,d2,work,half);
    // Keep the real fields of the answer up to date too, since they are linear in it.
    work.forEach((z,j)=>{copy[j].re.set(z.re);copy[j].im.set(z.im)});
    this.gather(work,d1,d2,w1,w2,half);
    for(const [on,d,w,r,near,out] of [[half&1,d1,w1,r1,near1,v],[half&2,d2,w2,r2,near2,B]]){if(!on)continue;
     let e=0;for(let i=0;i<N;i++)e+=d.re[i]*w.re[i]+d.im[i]*w.im[i];
     const old=on===1?z1:z2,f=old/e;let now=0;
     for(let i=0;i<N;i++){out.re[i]+=f*d.re[i];out.im[i]+=f*d.im[i];const p=r.re[i]-=f*w.re[i],q=r.im[i]-=f*w.im[i];now+=near[i]*(p*p+q*q)}
     if(on===1)for(let i=0;i<N;i++){A.re[i]+=f*x.re[i];A.im[i]+=f*x.im[i];b.re[i]+=f*y.re[i]}
     else for(let i=0;i<N;i++){b.im[i]+=f*y.im[i];C.re[i]+=f*z.re[i];C.im[i]+=f*z.im[i]}
     const go=now/old;for(let i=0;i<N;i++){d.re[i]=near[i]*r.re[i]+go*d.re[i];d.im[i]=near[i]*r.im[i]+go*d.im[i]}
     if(on===1)z1=now;else z2=now}}
   this.rounds=round
  }
  /** |v|² + a²|curl v|² at each place, for the light alone or for everything. */
  turning(out,lightOnly){
   const [A,b,C]=this.keep,a2=this.a*this.a;
   for(let i=0;i<this.N;i++){out[i]=A.re[i]**2+a2*(A.im[i]**2+b.re[i]**2);if(!lightOnly)out[i]+=b.im[i]**2+C.re[i]**2+a2*C.im[i]**2}
   return out
  }
  /** Goes on by one step. `move(charge)` may give the distance [dx, dy] that a charge is handed on in it. */
  advance(move){
   if(this.broke!==null)return false;
   const {N,g,step,kx,ky,k2,F,G,D,T,T1,T2,px,py,uz,sigma,keep,s,S,u,psi,v,B}=this,[z,w]=this.work,[t0,t1,t2]=this.weights;
   this.look();this.stiffen(0);const force=i=>G[i]*D[i]*Math.max(0,t0*T[i]+t1*T1[i]+t2*T2[i])/g-F[i],pulled=(i,q)=>force(i)*q[i];
   for(let i=0;i<N;i++){const f=force(i),l=sigma[i];
    z.re[i]=f*px[i]-l*keep[2].re[i];z.im[i]=f*py[i]+l*keep[1].im[i];w.re[i]=f*uz[i]-l*keep[0].re[i];w.im[i]=0}
   // A jump comes in the middle of this push on the momenta, so half of it is what it was before the jump.
   if(this.before){const {x,y,u}=this.before;for(let i=0;i<N;i++){z.re[i]+=(x[i]-pulled(i,px))/2;z.im[i]+=(y[i]-pulled(i,py))/2;w.re[i]+=(u[i]-pulled(i,uz))/2}this.before=null}
   this.fft(z,1);this.fft(w,1);
   const {r1:X,r2:Y}=this;this.split(z,X,Y);
   for(let i=1;i<N;i++){S.re[i]+=step*(ky[i]*X.im[i]-kx[i]*Y.im[i]);S.im[i]+=step*(kx[i]*Y.re[i]-ky[i]*X.re[i]);s.re[i]+=step*w.re[i];s.im[i]+=step*w.im[i]}
   this.solve();
   T2.set(T1);T1.set(T);this.turning(T);
   for(let i=0;i<N;i++){psi.re[i]+=step*B.re[i];psi.im[i]+=step*B.im[i];u.re[i]+=step*v.re[i];u.im[i]+=step*v.im[i];
    px[i]+=step*keep[2].re[i];py[i]-=step*keep[1].im[i];uz[i]+=step*keep[0].re[i]}
   if(!this.row)this.known=0;
   if(this.unit){const f=Math.exp(-step/this.life),{waiting:q}=this;for(let i=0;i<N;i++){q.re[i]*=f;q.im[i]*=f}}
   this.time+=step;if(this.limit)this.letGo();
   if(move)for(const c of this.charges){const [dx,dy]=move(c)||[0,0];if(dx||dy)this.handOn(c,dx,dy)}
   return true
  }
  /** Hands a charge on from one place to the next, through a line of pairs along the step. */
  handOn(c,dx,dy){
   const {N,kx,ky,k2,psi}=this,hat=this.w1;this.known=Math.min(this.known,1);this.setCharge(hat,[{x:c.x+dx/2,y:c.y+dy/2,align:c.align}]);c.x+=dx;c.y+=dy;
   for(let i=1;i<N;i++){const f=(kx[i]*dy-ky[i]*dx)/k2[i];psi.re[i]+=f*hat.im[i];psi.im[i]-=f*hat.re[i]}
  }
  /** How strong a charge is: its density added up. */
  strength(c){return TAU*c.align*this.width*SPREAD}
  /** A charge's density at (x, y) and everywhere else, less its average, added to `out` as many times over as `by`. */
  lump(c,x,y,by,out){const {n,width}=this,[X,Y]=this.round(x,y,width),one=by*this.strength(c),top=one/(TAU*width*width),mean=one/(this.length*this.length);for(let i=0,o=0;i<n;i++)for(let j=0;j<n;j++,o++)out[o]+=X[i]*Y[j]*top-mean}
  /** How the pairs pull each charge, as [x, y, how stiffly they would meet a jump]. Leaves how hard each pair pulls back in w1, and how much
   *  of that comes from turning in w2.re. */
  tug(){
   this.look();this.stiffen(0,true);
   const {N,h,g,F,G,D,T,T1,T2,px,py}=this,[t0,t1,t2]=this.weights,Wx=this.w1.re,Wy=this.w1.im,turn=this.w2.re,rho=this.w2.im,A=h*h;
   for(let i=0;i<N;i++){turn[i]=Math.max(0,t0*T[i]+t1*T1[i]+t2*T2[i])/g;const k=F[i]-G[i]*D[i]*turn[i];Wx[i]=k*px[i];Wy[i]=k*py[i]}
   return this.charges.map(c=>{rho.fill(0);this.lump(c,c.x,c.y,1,rho);let x=0,y=0,stiff=0;for(let i=0;i<N;i++){x+=rho[i]*Wx[i];y+=rho[i]*Wy[i];stiff+=rho[i]*rho[i]*F[i]}return [x*A,y*A,stiff*A]})
  }
  /** Charges with no mass all jump at once, each the way the pairs and an `outside` pull on it draw it: just so far that the energy is what it
   *  was, or, if not `keep`, to where the energy is least. Gives the jumps. See inertia.py. */
  leap(outside=[],keep=true){
   const {charges,N,h,F,G,D,px,py,uz}=this,Wx=this.w1.re,Wy=this.w1.im,turn=this.w2.re,A=h*h,X=this.r1.re,Y=this.r1.im,part=this.r2.re;let pull=0,work=0;
   const way=this.tug().map(([x,y,stiff],i)=>{const [a,b]=outside[i]??[0,0],fx=x+a,fy=y+b,d=[fx/stiff,fy/stiff];pull+=fx*d[0]+fy*d[1];work+=a*d[0]+b*d[1];return d});
   this.before??={x:Wx.map(v=>-v),y:Wy.map(v=>-v),u:uz.map((v,i)=>-v*(F[i]-G[i]*D[i]*turn[i]))};
   if(!(pull>1e-26))return way.map(()=>[0,0]);
   let far=1;
   for(let k=0;k<5;k++){                      // the energy taken, for each bit of the way, rises evenly from -pull and should come to nothing
    X.fill(0);Y.fill(0);charges.forEach((c,i)=>{const [dx,dy]=way[i];part.fill(0);this.lump(c,c.x+far*dx/2,c.y+far*dy/2,1,part);for(let o=0;o<N;o++){X[o]-=part[o]*dx;Y[o]-=part[o]*dy}});
    let takes=0;for(let o=0;o<N;o++){const x=px[o]+far*X[o],y=py[o]+far*Y[o],at=Math.min(Math.sqrt(x*x+y*y+uz[o]*uz[o]),.9999)*FINE,j=at|0,f=at-j,stiff=TF[j]+f*(TF[j+1]-TF[j]),w=stiff*(1-(TD[j]+f*(TD[j+1]-TD[j]))*turn[o]);
     takes+=(Wx[o]+w*x)*X[o]+(Wy[o]+w*y)*Y[o]}
    const off=takes*A/2-work;if(Math.abs(off)<1e-5*pull)break;far*=pull/Math.max(pull/4,pull+off)}
   if(!keep)far/=2;
   return charges.map((c,i)=>{const [dx,dy]=way[i].map(v=>v*far);this.handOn(c,dx,dy);return [dx,dy]})
  }
  /** Adds light turning about (x, y), given its shape [[r, u], ...] with peak 1, its turns per T₀ and how many crests. */
  shine({x,y,shape,f,m=1,size=.02,phase=0}){
   const {n,N,h,length,step}=this,z=this.work[0],w=TAU*f,wrap=d=>((d+length/2)%length+length)%length-length/2;
   const at=reader(shape);
   for(let i=0;i<n;i++)for(let j=0;j<n;j++){const X=wrap(i*h-length/2-x),Y=wrap(j*h-length/2-y),r=Math.hypot(X,Y),turn=m*Math.atan2(Y,X)+phase,q=size*at(r);
    z.re[i*n+j]=q*Math.cos(turn);z.im[i*n+j]=q*w*Math.sin(turn+w*step/2)}
   this.fft(z,1);this.split(z,this.r1,this.r2);
   const {u,v,v1,v2,r1,r2}=this;
   for(let i=1;i<N;i++){u.re[i]+=r1.re[i];u.im[i]+=r1.im[i];for(const q of [v,v1,v2]){q.re[i]+=r2.re[i];q.im[i]+=r2.im[i]}}
   this.begin()
  }
  /** A pair turned past the limit comes apart, and one turned by just the limit starts in its place. The ends left over are charge.
   *  In a world where charge stays `whole`, no ends are left over. What the pairs beside a charge would have handed on moves all of it
   *  instead. That needs a limit well above what the charge itself lines up.
   *  Needs px, py and uz up to date. See letting_go.py. */
  letGo(){
   const {whole}=this;let any=false;
   // Taking away the ends turns some pairs past the limit again, so go round until all are within 1% of it.
   for(let k=0;k<(whole?20:1)&&this.back(k?1.01*this.limit:this.limit);k++){any=true;if(whole)this.look()}
   if(!whole||!any)return;
   for(const c of this.charges)for(let far;(far=Math.hypot(...c.owed))>=this.hop;){const [dx,dy]=c.owed.map(v=>v*this.hop/far);this.handOn(c,dx,dy);c.owed=[c.owed[0]-dx,c.owed[1]-dy]}
   if(this.unit){this.meetUp();while(this.free())this.meetUp()}
  }
  /** Brings every pair back to the limit if any is turned past `most`, and says whether there was one. */
  back(most){
   const {n,N,px,py,uz,limit,kx,ky,k2,psi,u,laid,whole}=this,[z,w]=this.work;let any=false;
   for(let i=0;!any&&i<N;i++)any=px[i]*px[i]+py[i]*py[i]+uz[i]*uz[i]>most*most;
   if(!any)return false;
   for(let i=0;i<N;i++){const q=Math.sqrt(px[i]*px[i]+py[i]*py[i]+uz[i]*uz[i]),k=q>limit?limit/q-1:0;
    z.re[i]=k*px[i];z.im[i]=k*py[i];w.re[i]=k*uz[i];w.im[i]=0;if(k){this.passed-=k*q*this.h*this.h;this.gone[i]-=k*q}}
   if(whole)this.owe(z);
   this.fft(z,1);this.fft(w,1);const {r1:X,r2:Y}=this;this.split(z,X,Y);
   for(let i=1;i<N;i++){if(i%n===n/2||Math.floor(i/n)===n/2)continue;const x=kx[i],y=ky[i],f=1/k2[i];     // the shortest waves have no slope, so can't carry charge
    if(!whole){laid.re[i]-=x*X.im[i]+y*Y.im[i];laid.im[i]+=x*X.re[i]+y*Y.re[i]}
    psi.re[i]+=f*(y*X.im[i]-x*Y.im[i]);psi.im[i]-=f*(y*X.re[i]-x*Y.re[i]);u.re[i]+=w.re[i];u.im[i]+=w.im[i]}
   this.known=0;if(!whole)this.some=true;return true
  }
  /** A Gaussian round (x, y) as a product of one in x and one in y. */
  round(x,y,width){
   const {n,h,length}=this,fall=o=>Float64Array.from({length:n},(_,i)=>Math.exp(-(this.wrap(i*h-length/2-o)**2)/(2*width*width)));return [fall(x),fall(y)]
  }
  wrap(d){const L=this.length;return ((d+L/2)%L+L)%L-L/2}
  /** Adds up how far each whole charge should go for what the pairs beside it have just `given` up. Two that are near share it. If charges can
   *  come free, the ends of what is given up elsewhere wait. */
  owe(given){
   const {n,N,h,heed,charges,waiting}=this,A=charges.map(c=>this.round(c.x,c.y,heed)),sum=charges.map(()=>[0,0]),rest=waiting?this.w2:null;
   let all=0,up=0;for(let o=0;o<N;o++){all+=given.re[o];up+=given.im[o]}all/=N;up/=N;
   for(let i=0,o=0;i<n;i++)for(let j=0;j<n;j++,o++){
    const p=given.re[o]-all,q=given.im[o]-up;let say=0;for(const [X,Y] of A)say+=X[i]*Y[j];const share=1/Math.max(1,say);
    A.forEach(([X,Y],k)=>{const b=X[i]*Y[j]*share;sum[k][0]+=p*b;sum[k][1]+=q*b});
    if(rest){rest.re[o]=p*(1-say*share);rest.im[o]=q*(1-say*share)}}
   charges.forEach((c,k)=>{const f=h*h/(TAU*c.align*this.width*SPREAD);c.owed??=[0,0];c.owed=[c.owed[0]-f*sum[k][0],c.owed[1]-f*sum[k][1]]});
   if(!rest)return;
   const {kx,ky,d1:X,d2:Y}=this;this.fft(rest,1);this.split(rest,X,Y);
   for(let i=1;i<N;i++){if(i%n===n/2||Math.floor(i/n)===n/2)continue;waiting.re[i]-=kx[i]*X.im[i]+ky[i]*Y.im[i];waiting.im[i]+=kx[i]*X.re[i]+ky[i]*Y.re[i]}
  }
  /** Two unlike charges that meet cancel, the closest first. */
  meetUp(){
   for(;;){let best=null,near=this.meet;
    for(const a of this.charges)for(const b of this.charges){if(!(a.align>0&&b.align<0))continue;const d=Math.hypot(this.wrap(a.x-b.x),this.wrap(a.y-b.y));if(d<near){near=d;best=[a,b]}}
    if(!best)return;this.happen("cancel",...best);this.charges=this.charges.filter(c=>!best.includes(c))}
  }
  /** Notes when and where two charges came free or cancelled. */
  happen(kind,a,b){this.events.push({t:this.time,kind,x:this.wrap(a.x+this.wrap(b.x-a.x)/2),y:this.wrap(a.y+this.wrap(b.y-a.y)/2)})}
  /** Frees a charge of each kind if a whole one's worth of ends is waiting, each where the most is. Says whether it did. `nearest` is the most
   *  of a whole charge that has gathered. */
  free(){
   const {n,N,h,k2,reach,waiting,unit,length}=this,z=this.w2,one=TAU*unit*this.width*SPREAD,wide=TAU*reach*reach/one;
   for(let i=0;i<N;i++){const f=wide*Math.exp(-k2[i]*reach*reach/2);z.re[i]=f*waiting.re[i]-waiting.im[i];z.im[i]=f*waiting.im[i]+waiting.re[i]}    // what is within reach, and i × what waits
   this.fft(z,-1);let hi=0,lo=0;for(let i=0;i<N;i++){if(z.re[i]>z.re[hi])hi=i;if(z.re[i]<z.re[lo])lo=i}
   const near=Math.min(z.re[hi],-z.re[lo]);this.nearest=Math.max(this.nearest,near);if(!(near>=1))return false;
   const used=this.w1;used.re.fill(0);used.im.fill(0);const made=[];
   for(const [sign,o] of [[1,hi],[-1,lo]]){
    const x=Math.floor(o/n)*h-length/2,y=o%n*h-length/2,[X,Y]=this.round(x,y,reach);let sum=0,dx=0,dy=0;const part=new Float64Array(N);
    for(let i=0,k=0;i<n;i++)for(let j=0;j<n;j++,k++){const v=part[k]=Math.max(0,sign*z.im[k])*X[i]*Y[j];sum+=v;dx+=v*this.wrap(i*h-length/2-x);dy+=v*this.wrap(j*h-length/2-y)}
    for(let k=0;k<N;k++)used.re[k]+=sign*part[k]*one/(sum*h*h);
    made.push({x:this.wrap(x+dx/sum),y:this.wrap(y+dy/sum),align:sign*unit,owed:[0,0]})}
   this.fft(used,1);for(let i=1;i<N;i++){waiting.re[i]-=used.re[i];waiting.im[i]-=used.im[i]}
   this.charges=[...this.charges,...made];this.happen("free",...made);return true
  }
  /** Adds a ring of light closing in on (x, y), with its pairs turned in the plane by `strength` at most. `turn` is in degrees. */
  ring({x=0,y=0,strength,turn=90,m=1,wavelength=1.5,radius=1.1,thick=.25}){
   const {n,N,h,length,step,a,g,kx,ky,k2,px,py,F,psi,B,B1,B2}=this,z=this.work[0],{r1,r2,d1}=this,k=TAU/wavelength,w=k/Math.sqrt(1+k*k/g+(a*k*k)**2/g),on=turn*Math.PI/180;
   const wrap=d=>((d+length/2)%length+length)%length-length/2;
   for(let i=0;i<n;i++)for(let j=0;j<n;j++){const X=wrap(i*h-length/2-x),Y=wrap(j*h-length/2-y),r=Math.hypot(X,Y),s=Math.exp(-((r-radius)**2)/(2*thick*thick))*Math.min(r/.2,1)**2*Math.cos(m*Math.atan2(Y,X));
    z.re[i*n+j]=-s*Math.sin(k*(r-radius)+on);z.im[i*n+j]=-w*s*Math.cos(k*(r-radius)+on)}
   this.fft(z,1);this.split(z,r1,r2);
   const p=this.work[1];for(let i=0;i<N;i++){p.re[i]=-ky[i]*r1.im[i]+kx[i]*r1.re[i];p.im[i]=ky[i]*r1.re[i]+kx[i]*r1.im[i]}      // ∂y ψ - i ∂x ψ
   this.fft(p,-1);let most=0;for(let i=0;i<N;i++)most=Math.max(most,p.re[i]**2+p.im[i]**2);
   const f=strength/Math.sqrt(most),pull=sign=>{this.look();this.stiffen(0,true);for(let i=0;i<N;i++){d1.re[i]+=sign*F[i]*px[i];d1.im[i]+=sign*F[i]*py[i]}};
   d1.re.fill(0);d1.im.fill(0);pull(-1);
   for(let i=0;i<N;i++){psi.re[i]+=f*r1.re[i];psi.im[i]+=f*r1.im[i];r2.re[i]*=f;r2.im[i]*=f}
   r2.re[0]=r2.im[0]=0;                   // a magnetic field even all over the box moves nothing and could never leave
   this.known=0;pull(1);
   // Swirls are kept half a step behind, so take the ring's back by what the pairs' pull does to it in that time.
   const back=this.w2;this.fft(d1,1);this.split(d1,back,this.w1);
   for(let i=0;i<N;i++){const X=back,Y=this.w1,q=step/2/(1+(k2[i]+a*a*k2[i]*k2[i])/g),re=r2.re[i]+q*(ky[i]*X.im[i]-kx[i]*Y.im[i]),im=r2.im[i]+q*(kx[i]*Y.re[i]-ky[i]*X.re[i]);
    for(const b of [B,B1,B2]){b.re[i]+=re;b.im[i]+=im}}
   if(this.limit)this.letGo();this.begin()
  }
  /** The charge left behind, blurred by 0.05 λ₀ so that specks as small as the grid don't count: {map, plus, lean, kept}. `plus` is how much of
   *  either kind there is, and `lean` how far it points along y, both against the charge that lines up 90% of the pairs beside it. The map also
   *  shows any charge that was there from the start, and `kept` is how much of the first of those is still within `near` of its place. */
  left(near=.4){
   this.look();const {n,N,h,k2,laid,rho,width,length}=this,z=this.work[0],one=TAU*.9*width*SPREAD/(h*h),c=this.charges[0];
   for(let i=0;i<N;i++){const soft=Math.exp(-k2[i]*.05**2/2),re=soft*laid.re[i],im=soft*laid.im[i],Re=soft*rho.re[i]-re,Im=soft*rho.im[i]-im;z.re[i]=re-Im;z.im[i]=im+Re}
   this.fft(z,-1);let plus=0,lean=0,first=0,now=0;
   for(let i=0;i<N;i++){const r=z.re[i];if(r>0)plus+=r;lean+=r*(i%n-n/2)*h;
    if(c&&Math.hypot(Math.floor(i/n)*h-length/2-c.x,i%n*h-length/2-c.y)<near){first+=z.im[i];now+=r+z.im[i]}}
   return {map:Float32Array.from(z.re,(r,i)=>r+z.im[i]),plus:plus/one,lean:lean/one,kept:c?now/first:null}
  }
  /** The most the charge will line up the pairs once all is still. The pairs' pull F p then swirls nowhere. */
  still(rounds=3){
   if(!this.some&&!this.charges.length)return 0;
   this.look();const {N,kx,ky,k2,rho,r1:X,r2:Y,d1:swirl}=this,[z]=this.work;swirl.re.fill(0);swirl.im.fill(0);let most=0;
   for(let k=0;;k++){
    for(let i=0;i<N;i++){const f=k2[i]?1/k2[i]:0,x=kx[i]*f,y=ky[i]*f,r=rho.re[i],q=rho.im[i],a=swirl.re[i],b=swirl.im[i];
     const xr=x*q-ky[i]*b,xi=-x*r+ky[i]*a,yr=y*q+kx[i]*b,yi=-y*r-kx[i]*a;z.re[i]=xr-yi;z.im[i]=xi+yr}
    this.fft(z,-1);most=0;let low=9,high=0;for(let i=0;i<N;i++)most=Math.max(most,z.re[i]**2+z.im[i]**2);
    if(k===rounds||!(most<1))return Math.sqrt(most);
    for(let i=0;i<N;i++){const at=Math.min(Math.hypot(z.re[i],z.im[i]),.9999)*FINE,j=at|0,F=TF[j]+(at-j)*(TF[j+1]-TF[j]);if(F<low)low=F;if(F>high)high=F;z.re[i]*=F;z.im[i]*=F}
    this.fft(z,1);this.split(z,X,Y);
    for(let i=1;i<N;i++){const f=2/(low+high)/k2[i];swirl.re[i]-=f*(ky[i]*X.im[i]-kx[i]*Y.im[i]);swirl.im[i]-=f*(kx[i]*Y.re[i]-ky[i]*X.re[i])}}
  }
  /** The ends that wait to come free, blurred like the charge in `left`. */
  gathered(){const {N,h,k2,waiting}=this,z=this.work[0];for(let i=0;i<N;i++){const soft=Math.exp(-k2[i]*.05**2/2);z.re[i]=soft*waiting.re[i];z.im[i]=soft*waiting.im[i]}this.fft(z,-1);return Float32Array.from(z.re)}
  /** The real field of the swirl's magnetic part, half a step ago. */
  magnetic(){const {B}=this,z=this.work[0];z.re.set(B.re);z.im.set(B.im);this.fft(z,-1);return Float32Array.from(z.re)}
  /** Works out the momenta afresh from the velocities, after something was put in. */
  begin(){
   const {v,B,s,S}=this;this.known=0;this.row=99;this.look();this.stiffen(0);
   this.spread(v,B,this.keep);this.keep.forEach((q,j)=>{this.work[j].re.set(q.re);this.work[j].im.set(q.im)});
   this.gather(this.work,v,B,s,S);this.turning(this.T);this.T1.set(this.T);this.T2.set(this.T)
  }
  /** Moves the view along by whole cells, so that a charge which has gone far is back in the middle of the box. */
  roll(across,up){
   const {n,N,h}=this,x=((across%n)+n)%n,y=((up%n)+n)%n;if(!x&&!y)return;
   const c=new Float64Array(n),s=new Float64Array(n);for(let i=0;i<n;i++){c[i]=Math.cos(TAU*i/n);s[i]=Math.sin(TAU*i/n)}
   for(const k of ["u","s","psi","S","v","B","v1","B1","v2","B2","laid",...(this.unit?["waiting"]:[])]){const {re,im}=this[k];
    for(let j=0;j<n;j++)for(let i=0;i<n;i++){const o=j*n+i,a=(i*x+j*y)%n,p=re[o],q=im[o];re[o]=p*c[a]-q*s[a];im[o]=p*s[a]+q*c[a]}}
   const moved=from=>{const to=new Float64Array(N);for(let i=0;i<n;i++)for(let j=0;j<n;j++)to[i*n+j]=from[(i+x)%n*n+(j+y)%n];return to};
   for(const k of ["T","T1","T2"])this[k]=moved(this[k]);if(this.before)for(const k of ["x","y","u"])this.before[k]=moved(this.before[k]);
   for(const q of this.charges){q.x-=across*h;q.y-=up*h}
   this.spread(this.v,this.B,this.keep);this.known=0;this.row=99
  }
  /** Moves a charge on by whole cells, all at once. If `late` is null it comes bare. Otherwise it brings a copy of the light round
   *  the old place, so much of a turn behind, and takes the same away from there. */
  jump(charge,cells,late,f){
   const {n,N,h,length,step,uz,keep,u,v,v1,v2,r1,r2}=this;this.look();
   const z=this.w2,w=TAU*f,c=Math.cos(TAU*late),s=Math.sin(TAU*late),hc=Math.cos(w*step/2),hs=Math.sin(w*step/2),wrap=d=>((d+length/2)%length+length)%length-length/2;
   z.re.fill(0);z.im.fill(0);
   if(late!==null)for(let i=0;i<n;i++)for(let j=0;j<n;j++){
    const r=Math.hypot(wrap(i*h-length/2-charge.x),wrap(j*h-length/2-charge.y)),e=Math.max(0,Math.min(1,(.75-r)/.3)),part=e*e*(3-2*e);if(!part)continue;
    // u is known now and du/dt half a step ago, so turn both back at that time, then bring u forward.
    const o=i*n+j,V=keep[0].re[o],q=uz[o]-step/2*V,y=V/w,Q=q*c-y*s,Y=y*c+q*s,U=late?Q*hc+Y*hs:uz[o],to=(i+cells+n)%n*n+j;
    z.re[o]-=part*U;z.im[o]-=part*w*Y;z.re[to]+=part*U;z.im[to]+=part*w*Y}
   charge.x+=cells*h;this.known=0;if(late===null)return;
   this.fft(z,1);this.split(z,r1,r2);
   for(let i=1;i<N;i++){u.re[i]+=r1.re[i];u.im[i]+=r1.im[i];for(const q of [v,v1,v2]){q.re[i]+=r2.re[i];q.im[i]+=r2.im[i]}}
   this.begin()
  }
  /** The light as slowly changing [a, b] on the grid, where u is a cos wt + b sin wt and w is 2π × f turns per T₀. */
  light(f,a,b){
   const {N,uz,keep,step,time}=this,w=TAU*f;this.look();
   // u is known now and du/dt half a step ago, so take u back to match.
   const c=Math.cos(w*(time-step/2)),s=Math.sin(w*(time-step/2));
   for(let i=0;i<N;i++){const v=keep[0].re[i],x=uz[i]-step/2*v,y=v/w;a[i]=x*c-y*s;b[i]=x*s+y*c}
  }
  /** Energy of the light near each charge (each place counts for the nearest charge within `radius`), of all the light, and of the charges'
   *  own field, all less what a settled field would have. */
  measure(radius=.45){
   const {n,N,g,h,k2,kx,ky,px,py,uz,keep,v,step,G,length}=this,z=this.work[0],own=this.turning(this.w1.re,false),lit=this.turning(this.w1.im,true);
   this.look();this.stiffen(-step/2,true);
   for(let i=0;i<N;i++){const f=k2[i]?1/k2[i]:0,vr=v.re[i]*f,vi=v.im[i]*f;z.re[i]=-kx[i]*vi-ky[i]*vr;z.im[i]=kx[i]*vr-ky[i]*vi}   // ∂x + i ∂y of A⁻¹v
   this.fft(z,-1);
   const near=this.charges.map(()=>0),wrap=d=>((d+length/2)%length+length)%length-length/2;let all=0,still=0,most=0;
   for(let i=0;i<N;i++)still+=(this.B.re[i]**2+this.B.im[i]**2)/(2*N);
   for(let i=0;i<n;i++)for(let j=0;j<n;j++){const o=i*n+j,x=px[o]-step/2*keep[2].re[o],y=py[o]+step/2*keep[1].im[o],w=uz[o]-step/2*keep[0].re[o],q=x*x+y*y;
    const V=energyOf(Math.min(q,.9999)),e=(z.re[o]**2+z.im[o]**2)/2+G[o]*lit[o]/(2*g)+energyOf(Math.min(q+w*w,.9999))-V;
    all+=e;still+=V+G[o]*(own[o]-lit[o])/(2*g);most=Math.max(most,Math.abs(w));
    let mine=-1,least=radius;this.charges.forEach((c,k)=>{const far=Math.hypot(wrap(i*h-length/2-c.x),wrap(j*h-length/2-c.y));if(far<least){least=far;mine=k}});if(mine>=0)near[mine]+=e}
   const a=h*h;return {near:near.map(e=>e*a),all:all*a,own:still*a,most}
  }
 }
})();
