// An electron with no mass near a nucleus that is held still, in 3D, among pairs that line up only a little (atom.py). Lengths are in λ₀ and
// times in T₀. The field is a sum of plain waves, and each swings by itself between the electron's jumps. That makes it quick enough to watch.
//
// Wave k is Re[(a + ib)·e^{ikx}] along each of two directions across k, and (c + id) is what it swings into. Directions one and two follow
// each other in the arrays: number o lies along one, and o + n along two.
export const AtomWorld=(()=>{
 const W0=10*Math.PI,TAU=2*Math.PI,PAIR=.06,ROOT=Math.sqrt(Math.PI);
 // The error function, to about 1 part in 10⁷ (Numerical Recipes' erfc)
 const erf=x=>{const t=1/(1+.5*x),q=[1.00002368,.37409196,.09678418,-.18628806,.27886807,-1.13520398,1.48851587,-.82215223,.17087277];let s=0;for(let i=8;i>=0;i--)s=s*t+q[i];return 1-t*Math.exp(-x*x-1.26551223+t*s)};
 // How much of a round blur's charge lies within u of its middle (in units of √2 times its width), over u³. Close in, erf's small error would show, so use a series there.
 const within=u=>{const q=u*u;return u<.5?4/(3*ROOT)*(1-q*(3/5-q*(3/14-q*(1/18-q*(1/88-q/520))))):(erf(u)-2/ROOT*u*Math.exp(-q))/u**3};
 return class AtomWorld{
  constructor({nucleus=.125,quantum=0,any=false,start=.2,box=5,width=.12,finest=16,short=1.25,loss=.1,step=.02,random=Math.random}={}){
   const unit=TAU/box,m=Math.floor(finest/unit),list=[];
   for(let i=0;i<=m;i++)for(let j=-m;j<=m;j++)for(let l=-m;l<=m;l++){const k2=(i*i+j*j+l*l)*unit*unit;if((i>0||j>0||j===0&&l>0)&&k2<=finest*finest)list.push([i,j,l,Math.sqrt(k2)])}
   const n=list.length,room=box**3;Object.assign(this,{n,m,unit,room,box,width,finest,loss,random,nucleus,any,time:0,count:0,quantum:0});
   for(const k of ["a","b","c","d"])this[k]=new Float64Array(2*n);for(const k of ["kx","ky","kz","shape","w","co","si","loud","damp"])this[k]=new Float64Array(n);
   this.across=Array.from({length:3},()=>new Float64Array(2*n));this.at=[new Int16Array(n),new Int16Array(n),new Int16Array(n)];this.turn=[m+1,2*m+1,2*m+1].map(q=>[new Float64Array(q),new Float64Array(q)]);this.re=new Float64Array(n);this.im=new Float64Array(n);
   let stiff=0,inertia=0;
   list.forEach(([i,j,l,k],o)=>{
    const w=k/Math.sqrt(1+k*k*(1+PAIR*PAIR*k*k)/(W0*W0)),s=Math.exp(-((k*width)**2)/2),K=[i*unit,j*unit,l*unit];this.at[0][o]=i;this.at[1][o]=j+m;this.at[2][o]=l+m;[this.kx[o],this.ky[o],this.kz[o]]=K;
    const u=Math.abs(K[2])<.9*k?[K[1],-K[0],0]:[0,K[2],-K[1]],far=Math.hypot(...u),e=u.map(v=>v/far),f=[0,1,2].map(q=>(K[(q+1)%3]*e[(q+2)%3]-K[(q+2)%3]*e[(q+1)%3])/k);for(let q=0;q<3;q++){this.across[q][o]=e[q];this.across[q][o+n]=f[q]}
    this.shape[o]=s;this.w[o]=w;stiff+=4/3*s*s/room;inertia+=4/3*s*s/(w*w*room)});
   this.stiff=stiff;this.inertia=inertia;this.spare=null;this.pick(short);this.quantum=quantum;this.every(step);this.put(start)
  }
  gauss(){if(this.spare!==null){const v=this.spare;this.spare=null;return v}const r=Math.sqrt(-2*Math.log(1-this.random())),a=TAU*this.random();this.spare=r*Math.sin(a);return r*Math.cos(a)}
  /** How long it waits between jumps. The waves swing by themselves meanwhile, which is worked out exactly however long that is. */
  every(step){this.step=step;for(let o=0;o<this.n;o++){this.co[o]=Math.cos(this.w[o]*step);this.si[o]=Math.sin(this.w[o]*step)}this.keep=Math.exp(-this.loss*5*step);this.light(this.quantum)}
  /** Random waves shorter than this are faded out. */
  pick(short){this.short=short;for(let o=0;o<this.n;o++){const k=Math.hypot(this.kx[o],this.ky[o],this.kz[o]);this.loud[o]=Math.sqrt(this.w[o]*this.room/4)*Math.exp(-((k*short/TAU)**4)/2)}}
  /** Sets how much random light there is, by Planck's constant over 2π. The waves get used to it bit by bit. */
  light(quantum){this.quantum=quantum;this.gain=Math.sqrt(quantum*(1-this.keep**2))}
  /** Starts afresh with the electron at rest here, or thrown along y at this speed, and with all the random light there will be. */
  put(x,y=0,z=0,thrown=0){
   Object.assign(this,{x,y,z,thrown,time:0,count:0,far:Math.hypot(x,y,z)});const q=Math.sqrt(this.quantum);
   for(let o=0;o<2*this.n;o++){const s=q*this.loud[o%this.n];for(const k of [this.a,this.b,this.c,this.d])k[o]=s?s*this.gauss():0}
  }
  /** How hard the nucleus pulls on the electron, over how far off it is. Both are round blurs. */
  hold(r){const wide=2*this.width;return this.nucleus/(4*Math.PI*wide**3)*within(r/wide)}
  /** The speed that would keep it going round at r, if it shed no light */
  roundSpeed(r){return r*Math.sqrt(this.hold(r)/this.inertia)}
  /** cos and sin of k·x for every wave */
  phases(x,y,z){
   const {n,m,unit:u,turn:[[cx,sx],[cy,sy],[cz,sz]],at:[I,J,L],re,im}=this;for(let i=0;i<=m;i++){cx[i]=Math.cos(i*u*x);sx[i]=Math.sin(i*u*x)}
   for(let j=-m;j<=m;j++){cy[j+m]=Math.cos(j*u*y);sy[j+m]=Math.sin(j*u*y);cz[j+m]=Math.cos(j*u*z);sz[j+m]=Math.sin(j*u*z)}
   for(let o=0;o<n;o++){const i=I[o],j=J[o],l=L[o],p=cx[i]*cy[j]-sx[i]*sy[j],q=cx[i]*sy[j]+sx[i]*cy[j];re[o]=p*cz[l]-q*sz[l];im[o]=p*sz[l]+q*cz[l]}
  }
  advance(){
   const {n,a,b,c,d,co,si,re,im,kx,ky,kz,across:[ex,ey,ez],shape,room,step,loud,keep,gain,stiff}=this;this.count++;this.time+=step;
   for(let o=0,k=0;o<2*n;o++,k=k+1===n?0:k+1){const f=co[k],g=si[k],p=a[o],q=c[o],r=b[o],s=d[o];a[o]=p*f+q*g;c[o]=q*f-p*g;b[o]=r*f+s*g;d[o]=s*f-r*g}
   const held=this.thrown&&this.time<2+step/2,way=this.any?[this.gauss(),this.gauss(),this.gauss()]:null;if(way){const s=Math.hypot(...way);for(let q=0;q<3;q++)way[q]/=s}
   // What pulls it is taken half way along the jump, so the jump has to be solved for. This is Newton's way, and each round squares the error.
   let dx=0,dy=0,dz=0;this.solved=false;
   for(let round=0;round<30;round++){
    const X=this.x+dx/2,Y=this.y+dy/2,Z=this.z+dz/2;this.phases(X,Y,Z);let fx=0,fy=0,fz=0,xx=0,xy=0,xz=0,yx=0,yy=0,yz=0,zx=0,zy=0,zz=0;
    for(let o=0;o<n;o++){const s=shape[o],R=s*re[o],S=s*im[o],h=o+n,u=a[o]*R-b[o]*S,v=a[h]*R-b[h]*S,U=-(a[o]*S+b[o]*R),V=-(a[h]*S+b[h]*R),px=u*ex[o]+v*ex[h],py=u*ey[o]+v*ey[h],pz=u*ez[o]+v*ez[h],qx=U*ex[o]+V*ex[h],qy=U*ey[o]+V*ey[h],qz=U*ez[o]+V*ez[h],k=kx[o],l=ky[o],j=kz[o];
     fx+=px;fy+=py;fz+=pz;xx+=qx*k;xy+=qx*l;xz+=qx*j;yx+=qy*k;yy+=qy*l;yz+=qy*j;zx+=qz*k;zy+=qz*l;zz+=qz*j}
    const s=2/room,F=[fx*s,fy*s,fz*s],G=[[xx*s,xy*s,xz*s],[yx*s,yy*s,yz*s],[zx*s,zy*s,zz*s]];
    if(held)F[1]+=this.inertia*this.thrown/2;else{const at=[X,Y,Z],r=Math.max(1e-9,Math.hypot(X,Y,Z)),h=this.hold(r),slope=(this.hold(r+1e-4)-this.hold(Math.abs(r-1e-4)))/2e-4/r;for(let p=0;p<3;p++){F[p]-=h*at[p];for(let q=0;q<3;q++)G[p][q]-=slope*at[p]*at[q]+(p===q?h:0)}}
    let D=[dx,dy,dz],go;
    if(way){let f=0,g=0,far=0;for(let p=0;p<3;p++){f+=way[p]*F[p];far+=way[p]*D[p];for(let q=0;q<3;q++)g+=way[p]*G[p][q]*way[q]}const t=-(2*f-stiff*far)/(g-stiff);go=way.map(v=>v*t)}
    else{for(let p=0;p<3;p++)for(let q=0;q<3;q++)G[p][q]-=p===q?stiff:0;const [[A,B,C],[E,H,K],[M,N,O]]=G,r=F.map((f,p)=>stiff*D[p]-2*f),t=A*(H*O-K*N)-B*(E*O-K*M)+C*(E*N-H*M);
     go=[(r[0]*(H*O-K*N)-B*(r[1]*O-K*r[2])+C*(r[1]*N-H*r[2]))/t,(A*(r[1]*O-K*r[2])-r[0]*(E*O-K*M)+C*(E*r[2]-r[1]*M))/t,(A*(H*r[2]-r[1]*N)-B*(E*r[2]-r[1]*M)+r[0]*(E*N-H*M))/t]}
    const size=Math.hypot(...go),less=Math.min(1,.1/Math.max(size,1e-30));dx+=go[0]*less;dy+=go[1]*less;dz+=go[2]*less;if(size<1e-4){this.solved=true;break}}
   this.phases(this.x+dx/2,this.y+dy/2,this.z+dz/2);
   for(let o=0;o<n;o++){const s=shape[o],h=o+n,u=s*(dx*ex[o]+dy*ey[o]+dz*ez[o]),v=s*(dx*ex[h]+dy*ey[h]+dz*ez[h]);a[o]-=u*re[o];b[o]+=u*im[o];a[h]-=v*re[o];b[h]+=v*im[o]}
   this.x+=dx;this.y+=dy;this.z+=dz;this.far=Math.hypot(this.x,this.y,this.z);
   // A tenth of the waves lose some light at each step, and get some back at random
   for(let o=this.count%10;o<2*n;o+=10){a[o]*=keep;b[o]*=keep;c[o]*=keep;d[o]*=keep;const s=gain*loud[o%n];if(s>1e-12){a[o]+=s*this.gauss();b[o]+=s*this.gauss();c[o]+=s*this.gauss();d[o]+=s*this.gauss()}}
  }
  /** The energy in the waves, and of the pull between the two */
  energy(){let s=0;for(const k of [this.a,this.b,this.c,this.d])for(let o=0;o<2*this.n;o++)s+=k[o]*k[o];let pull=0;const h=this.far/400;for(let i=0;i<400;i++)pull+=this.hold((i+.5)*h)*(i+.5)*h*h;return s/this.room+pull}
  /** How the pairs line up at a place, in the fields of the electron and the nucleus. The random light isn’t in it. */
  still(x,y,z){
   const wide=Math.SQRT2*this.width,out=[0,0,0],add=(X,Y,Z,by)=>{const f=by*within(Math.hypot(X,Y,Z)/wide)/(4*Math.PI*wide**3);out[0]+=f*X;out[1]+=f*Y;out[2]+=f*Z};
   add(x-this.x,y-this.y,z-this.z,1);add(x,y,z,-this.nucleus);return out
  }
  /** What quantum mechanics gives for this pull, inertia and Planck's constant: how far off on average, and how likely each distance is */
  quantumCloud(n=700){
   const {quantum:h,inertia:M,nucleus:Z,width}=this,d=7*Math.max(1.5*width,4*Math.PI*h*h/(M*Z))/n,V=new Float64Array(n),low=new Float64Array(n),diag=new Float64Array(n),t=h*h/(2*M*d*d);let sum=0;
   for(let i=0;i<n;i++){const r=(i+.5)*d;sum+=this.hold(r)*r*d;V[i]=sum}
   // Solve H x = (last x) over and over, which leaves the lowest state. x is r times the usual wave, so its square is the chance of each distance.
   const x=Float64Array.from({length:n},(_,i)=>(i+1)*d*Math.exp(-(i+1)*d/width));
   for(let go=0;go<60;go++){
    let all=0;for(let i=0;i<n;i++){const l=i?t/diag[i-1]:0;diag[i]=2*t+V[i]-l*(i?t:0);low[i]=x[i]+(i?l*low[i-1]:0)}
    for(let i=n-1;i>=0;i--){x[i]=(low[i]+(i<n-1?t*x[i+1]:0))/diag[i];all+=x[i]*x[i]}for(let i=0;i<n;i++)x[i]/=Math.sqrt(all)}
   const chance=x.map(v=>v*v);return {step:d,chance,mean:chance.reduce((s,v,i)=>s+v*(i+1)*d,0)}
  }
 }
})();
