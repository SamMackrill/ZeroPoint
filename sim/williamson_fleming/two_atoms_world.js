// Two atoms in the same random light, and what they do to each other, in open 3D space (two_atoms.py). Many such pairs are followed at once, each in light of its own.
// Lengths are in λ₀ and times in T₀, and everything is for a quantum of 1: how far the electrons swing goes up with its square root, and the pull in proportion to it.
//
// Each electron has no mass and is held to its nucleus by a spring. It feels what is left of its own light, the other electron's jumps once the pairs between them have
// passed them on, and the random light at its own place. That light is made for a stretch of time at once, so that it is alike at the two places by just as much as it should
// be, and one stretch fades into the next. Ways are numbered 0 for z, the line between the atoms, and 1 and 2 for x and y across it.
export const TwoAtoms=(()=>{
 const W0=10*Math.PI,TAU=2*Math.PI,PAIR=.06,TOP=45,GENTLE=3,LATE=10,N=512,HALF=N/2,REST=40,smooth=u=>u<=0?0:u>=1?1:u**3*(10-15*u+6*u*u);
 /** How alike a wave is at two places, averaged over every way it can go, for pulls along the line between them and across it. Then how that changes with the gap, and how that changes. */
 const alike=(k,R)=>{
  const x=k*R;if(x<.05)return [1-x*x/10,1-x*x/5,-k*x/5,-2*k*x/5,-k*k/5,-2*k*k/5];
  const s=Math.sin(x)/x,a=(s-Math.cos(x))/(x*x),b=3*a-s;              // spherical Bessel functions: the first, the second over x, and the third
  return [3*a,1.5*(s-a),-3*k*b/x,1.5*k*(b/x-a*x),3*k*k*(4*b/(x*x)-a),1.5*k*k*(3*a-s-4*b/(x*x))]};
 /** Lengths of wave in open space: 2π over each, how fast it swings, and how much of a jump goes into it */
 const waves=(width,n)=>Array.from({length:n},(_,i)=>{const k=(i+.5)*TOP/n;return [k,k/Math.sqrt(1+k*k*(1+PAIR*PAIR*k*k)/(W0*W0)),Math.exp(-((k*width)**2))*k*k/(3*Math.PI**2)*TOP/n]});
 const COS=Float64Array.from({length:HALF},(_,i)=>Math.cos(TAU*i/N)),SIN=Float64Array.from({length:HALF},(_,i)=>Math.sin(TAU*i/N)),BACK=Uint16Array.from({length:N},(_,i)=>{let v=0;for(let b=1,q=N>>1;b<N;b<<=1,q>>=1)if(i&b)v|=q;return v});
 /** Adds up waves e^(+2πi·kn/N), in place */
 function addUp(re,im){
  for(let i=0;i<N;i++){const j=BACK[i];if(j>i){let v=re[i];re[i]=re[j];re[j]=v;v=im[i];im[i]=im[j];im[j]=v}}
  for(let half=1,gap=HALF;half<N;half*=2,gap>>=1)for(let from=0;from<N;from+=2*half)for(let i=0;i<half;i++){
   const c=COS[i*gap],s=SIN[i*gap],a=from+i,b=a+half,x=re[b]*c-im[b]*s,y=re[b]*s+im[b]*c;re[b]=re[a]-x;im[b]=im[a]-y;re[a]+=x;im[a]+=y}
 }
 return class TwoAtoms{
  constructor({echo,hold=.54,width=.12,apart=.8,shared=true,rod=null,pairs=200,step=.1,random=Math.random}){
   Object.assign(this,{echo,hold,width,apart,shared,rod,pairs,step,random,spare:null});const e=echo.length,all=waves(width,1500);
   this.stiff=2*echo.reduce((s,q)=>s+q[2],0);this.fade=new Float64Array(2*e);echo.forEach(([fade,turn],p)=>{const s=Math.exp(-fade*step);this.fade[2*p]=s*Math.cos(turn*step);this.fade[2*p+1]=-s*Math.sin(turn*step)});
   // What one electron feels after the other has jumped, the latest jump last, less what it settles to: along and across, and how each changes with the gap.
   // What it settles to has to be the field of the two blurs, as the light is. With that of two points the electrons end up jumping to and fro, wilder and wilder.
   const M=this.memory=Math.round((apart+LATE)/step),R=apart,how=all.map(([k])=>alike(k,R));this.settled=[0,1,2,3].map(j=>all.reduce((s,q,i)=>s+how[i][j]*q[2],0));this.felt=[0,1,2,3].map(()=>new Float32Array(M));
   for(let l=1;l<=M;l++){const t=l*step,u=smooth((R+LATE-t)/3),s=[0,0,0,0];for(let i=0;i<all.length;i++){const c=all[i][2]*Math.cos(all[i][1]*t),q=how[i];for(let j=0;j<4;j++)s[j]-=q[j]*c}for(let j=0;j<4;j++)this.felt[j][M-l]=s[j]*u}
   this.past=new Float32Array(pairs*6*2*M);this.x=new Float64Array(pairs*6);this.lone=new Float64Array(pairs*6);for(const k of ["re","im","re1","im1"])this[k]=new Float64Array(pairs*6*e);
   // How strong the random light is at each rate, and how alike at the two places
   const each=TAU/(N*step),bins=HALF,sum=Array.from({length:9},()=>new Float64Array(bins));
   for(const [k,w,g] of waves(width,20000)){const b=Math.round(w/each);if(b<1||b>=bins)continue;const p=g*w/2,q=shared?alike(k,R):[0,0,0,0,0,0];sum[0][b]+=p;for(let j=0;j<6;j++)sum[1+j][b]+=p*q[j];sum[7][b]+=p*k*k/5;sum[8][b]+=2*p*k*k/5}
   // Fading one stretch into the next smears each rate by half a bin, and a bin's own width smears it more, by a third of a bin squared in all. Below the crowd of waves near the top rate
   // the strength goes up smoothly with the rate, so taking off a sixth of its bend puts that right. Without this the pull is up to 8% too strong.
   const sharp=sum.map(s=>s.map((v,b)=>b>0&&b*each<7?v-(s[b-1]-2*v+s[b+1])/6:v));
   const most=Math.max(...sum[0]);this.bins=[];this.loud=[];
   // The sum of the two lights goes with the difference between their slopes, and the other way about: how strong each is, and how much of the second goes with the first
   for(let b=1;b<bins;b++){if(sum[0][b]<1e-6*most)continue;this.bins.push(b);for(const way of [0,1])for(const sign of [1,-1]){
    const strength=s=>[2*(s[0][b]+sign*s[1+way][b]),-2*sign*s[3+way][b],2*(s[7+way][b]+sign*s[5+way][b])];let [whole,both,rest]=strength(sharp);if(!(whole>0&&whole*rest>both*both))[whole,both,rest]=strength(sum);     // the slowest are too weak to matter
    const a=Math.sqrt(Math.max(whole,1e-30));this.loud.push(a/2,both/a/2,Math.sqrt(Math.max(0,rest-both*both/(a*a)))/2)}}
   this.light=[0,1,2].map(()=>new Float32Array(pairs*3*4*N));this.work=[0,1,2,3].map(()=>new Float64Array(N));
   this.fadeIn=Float64Array.from({length:HALF},(_,i)=>Math.sin(Math.PI/2*(i+.5)/HALF));this.put()
  }
  gauss(){if(this.spare!==null){const v=this.spare;this.spare=null;return v}const r=Math.sqrt(-2*Math.log(1-this.random())),a=TAU*this.random();this.spare=r*Math.sin(a);return r*Math.cos(a)}
  /** Starts afresh, with every electron at rest in the middle of its atom */
  put(){
   for(const k of ["past","x","lone","re","im","re1","im1"])this[k].fill(0);Object.assign(this,{time:0,at:0,from:0});const units=3*this.pairs;this.now=this.made=0;for(let u=0;u<units;u++){this.make(this.light[0],u);this.make(this.light[1],u)}this.recount()
  }
  /** Starts counting again */
  recount(wait=REST){this.since=this.time+wait;this.count=0;for(const k of ["pulls","alone","twists","lean"])this[k]=new Float64Array(k==="lean"?4:this.pairs)}
  /** Makes the next stretch of random light for one way of one pair of atoms: the pull on each electron, and how each changes along the line */
  make(light,unit){
   const [a,b,c,d]=this.work,way=unit%3?1:0,{bins,loud}=this;for(const q of this.work)q.fill(0);
   for(let i=0;i<bins.length;i++){
    const n=bins[i],o=12*i+6*way,q=[0,0,0,0,0,0,0,0];
    for(let s=0;s<2;s++){const l=o+3*s,x=this.gauss(),y=this.gauss();q[4*s]=loud[l]*x;q[4*s+1]=loud[l]*y;q[4*s+2]=loud[l+1]*x+loud[l+2]*this.gauss();q[4*s+3]=loud[l+1]*y+loud[l+2]*this.gauss()}
    const [Sr,Si,Dr,Di,Ur,Ui,Lr,Li]=q,f1r=Sr+Ur,f1i=Si+Ui,f2r=Sr-Ur,f2i=Si-Ui,g1r=Lr+Dr,g1i=Li+Di,g2r=Lr-Dr,g2i=Li-Di;
    // Two real series go into one complex one
    a[n]=(f1r-f2i)/2;b[n]=(f1i+f2r)/2;a[N-n]=(f1r+f2i)/2;b[N-n]=(f2r-f1i)/2;c[n]=(g1r-g2i)/2;d[n]=(g1i+g2r)/2;c[N-n]=(g1r+g2i)/2;d[N-n]=(g2r-g1i)/2}
   addUp(a,b);addUp(c,d);this.work.forEach((q,i)=>light.set(q,(4*unit+i)*N))
  }
  advance(){
   const {echo,fade,re,im,re1,im1,x,lone,past,memory:M,felt:[K0,K1,D0,D1],settled,hold,stiff,rod,pairs}=this,P=echo.length,on=this.quiet?0:smooth(this.time/GENTLE),i=this.at,j=this.from,heavy=2/(stiff+hold),[old,fresh,later]=[0,1,2].map(q=>this.light[(this.now+q)%3]),up=this.fadeIn[i],down=this.fadeIn[HALF-1-i],counts=this.time>=this.since;
   const c=rod===null?0:Math.cos(rod*Math.PI/180),s=rod===null?0:Math.sin(rod*Math.PI/180),F=new Float64Array(12),G=new Float64Array(12),O=new Float64Array(12);
   for(let p=0;p<pairs;p++){
    // Pull on each electron: [together or by itself, atom, way]
    for(let atom=0;atom<2;atom++)for(let way=0;way<3;way++){
     const u=(3*p+way)*4*N,f=on*(down*old[u+atom*N+HALF+i]+up*fresh[u+atom*N+i]),g=on*(down*old[u+(2+atom)*N+HALF+i]+up*fresh[u+(2+atom)*N+i]),q=3*atom+way;let own=0,own1=0;
     for(let e=0,o=(6*p+q)*P;e<P;e++,o++){const C=fade[2*e],S=fade[2*e+1],a=re[o]*C-im[o]*S,b=re1[o]*C-im1[o]*S;im[o]=re[o]*S+im[o]*C;re[o]=a;own-=a;im1[o]=re1[o]*S+im1[o]*C;re1[o]=b;own1-=b}
     // The other electron's jumps, as the pairs pass them on
     const K=way?K1:K0,D=way?D1:D0,from=(6*p+3*(1-atom)+way)*2*M+j;let seen=0,change=0;for(let l=0;l<M;l++){const d=past[from+l];seen+=K[l]*d;change+=D[l]*d}
     const other=x[6*p+3*(1-atom)+way];seen+=settled[way?1:0]*other;change+=settled[way?3:2]*other;
     O[q]=f+seen;O[6+q]=f;F[q]=f+seen+2*own;F[6+q]=f+2*own1;G[q]=g+(atom?1:-1)*change;G[6+q]=g}
    if(rod!==null)for(const o of [0,6]){F[o+1]=F[o+2]=0;const along=c*F[o+3]+s*F[o+4];F[o+3]=c*along;F[o+4]=s*along;F[o+5]=0}
    let pull=0,alone=0,twist=0;const lean=this.lean;
    for(let q=0;q<6;q++){
     const o=6*p+q,d=(F[q]-hold*x[o])*heavy,d1=(F[6+q]-hold*lone[o])*heavy,mid=F[q]=x[o]+d/2,mid1=F[6+q]=lone[o]+d1/2,sign=q<3?.5:-.5;pull+=sign*mid*G[q];alone+=sign*mid1*G[6+q];x[o]+=d;lone[o]+=d1;past[o*2*M+j]=past[o*2*M+M+j]=d;
     for(let e=0,r=o*P;e<P;e++,r++){re[r]+=echo[e][2]*d;im[r]+=echo[e][3]*d;re1[r]+=echo[e][2]*d1;im1[r]+=echo[e][3]*d1}}
    if(counts){this.pulls[p]+=pull;this.alone[p]+=alone;if(rod!==null)this.twists[p]+=F[3]*O[4]-F[4]*O[3]-F[9]*O[10]+F[10]*O[9];lean[0]+=F[0]*F[3];lean[1]+=(F[0]**2+F[3]**2)/2;lean[2]+=F[1]*F[4]+F[2]*F[5];lean[3]+=(F[1]**2+F[4]**2+F[2]**2+F[5]**2)/2}}
   if(counts)this.count++;this.time+=this.step;this.from=(j+1)%M;
   // Make the light after next, a bit at every jump
   this.at++;while(this.made<3*pairs*this.at/HALF)this.make(later,this.made++);
   if(this.at===HALF){this.at=this.made=0;this.now=(this.now+1)%3}
  }
  /** Turns the second rod to a new angle, and takes its electron along. The light has to know of that as well, so it counts as part of the electron's last jump. */
  turn(rod){
   const {echo,past,memory:M,pairs}=this,P=echo.length,j=(this.from+M-1)%M,way=a=>[Math.cos(a*Math.PI/180),Math.sin(a*Math.PI/180)],old=way(this.rod),now=way(rod);this.rod=rod;
   for(let p=0;p<pairs;p++)for(const [x,re,im] of [[this.x,this.re,this.im],[this.lone,this.re1,this.im1]]){
    const a=6*p+3,along=x[a]*old[0]+x[a+1]*old[1];
    for(let q=0;q<2;q++){const o=a+q,d=along*now[q]-x[o];x[o]+=d;if(x===this.x){past[o*2*M+j]+=d;past[o*2*M+M+j]+=d}for(let e=0,r=o*P;e<P;e++,r++){re[r]+=echo[e][2]*d;im[r]+=echo[e][3]*d}}}
  }
  /** The average of something counted for every pair of atoms, and how far off that may be */
  average(sums,less=null){const n=this.pairs,v=Float64Array.from(sums,(q,i)=>(q-(less?less[i]:0))/Math.max(1,this.count)),mean=v.reduce((s,q)=>s+q,0)/n;return {mean,error:Math.sqrt(v.reduce((s,q)=>s+(q-mean)**2,0)/n/(n-1))}}
  /** How hard the atoms pull on each other, less what the same light does to each by itself. That comes to nothing on average, and without it the pull shows up sooner. */
  get pull(){return this.average(this.pulls,this.alone)}
  /** The pull with nothing taken off */
  get plain(){return this.average(this.pulls)}
  /** How hard the second rod is twisted away from the line between the atoms */
  get twist(){return this.average(this.twists)}
  /** How much the electrons lean the same way at the same time, along the line and across it: 1 if always, 0 if they take no notice of each other, less than 0 if they lean opposite ways */
  get together(){const [a,b,c,d]=this.lean;return [b?a/b:0,d?c/d:0]}
 }
})();
