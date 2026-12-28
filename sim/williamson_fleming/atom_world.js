// Many atoms at once: each an electron with no mass near a nucleus that is held still, in open 3D space, among pairs that line up only a little (atom.py).
// Lengths are in λ₀ and times in T₀. The atoms don't feel each other. They are the same atom over again, each in random light of its own.
//
// Three things pull on an electron: the nucleus, the light it gave off itself in earlier jumps, and random light. What is left of its own light is a few fading
// swings, which atom.py works out from the waves of open space. The random light is waves from every side. All the atoms have the same waves, but meet them at
// different moments: `co` and `si` are the cosine and sine of where each electron is in each wave.
export const AtomWorld=(()=>{
 const W0=10*Math.PI,TAU=2*Math.PI,PAIR=.06,TOP=45,ROOT=Math.sqrt(Math.PI),GENTLE=3;
 // The error function, to about 1 part in 10⁷ (Numerical Recipes' erfc)
 const erf=x=>{const t=1/(1+.5*x),q=[1.00002368,.37409196,.09678418,-.18628806,.27886807,-1.13520398,1.48851587,-.82215223,.17087277];let s=0;for(let i=8;i>=0;i--)s=s*t+q[i];return 1-t*Math.exp(-x*x-1.26551223+t*s)};
 // How much of a round blur's charge lies within u of its middle (in units of √2 times its width), over u³. Close in, erf's small error would show, so use a series there.
 const within=u=>{const q=u*u;return u<.5?4/(3*ROOT)*(1-q*(3/5-q*(3/14-q*(1/18-q*(1/88-q/520))))):(erf(u)-2/ROOT*u*Math.exp(-q))/u**3};
 const smooth=u=>u<=0?0:u>=1?1:u**3*(10-15*u+6*u*u),coming=u=>u<=0||u>=1?0:30*u*u*(1-u)**2;
 /** Every length of wave in open space: 2π over it, how fast it swings, and how much of a jump goes into it */
 const waves=(width,n=20000)=>Array.from({length:n},(_,i)=>{const k=(i+.5)*TOP/n;return [k,k/Math.sqrt(1+k*k*(1+PAIR*PAIR*k*k)/(W0*W0)),Math.exp(-((k*width)**2))*k*k/(3*Math.PI**2)*TOP/n]});
 return class AtomWorld{
  constructor({echo,nucleus=.125,quantum=0,any=false,even=false,short=0,atoms=60,width=.12,step=.02,many=800,out=2,random=Math.random}){
   Object.assign(this,{echo,nucleus,any,even,short,atoms,width,many,out,random,spare:null,quantum:0});const n=atoms,e=echo.length;
   for(const k of ["x","y","z","dx","dy","dz","far","gone"])this[k]=new Float64Array(n);for(const k of ["re","im"])this[k]=new Float64Array(3*e*n);for(const k of ["co","si"])this[k]=new Float64Array(many*n);
   this.fade=new Float64Array(2*e);this.stiff=2*echo.reduce((s,q)=>s+q[2],0);const all=waves(width);this.inertia=all.reduce((s,[,w,g])=>s+g/(w*w),0);
   // Few waves swing as slowly as the electron, and most of the light is in the short ones, so take half from each, spread evenly
   const loud=all.map(([k,w,g])=>g*w*Math.exp(-((k*short/TAU)**4))),total=loud.reduce((s,v)=>s+v,0),slow=all.filter(q=>q[1]<4).length,chance=loud.map((v,i)=>.5*v/total+(all[i][1]<4?.5/slow:0));
   for(const k of ["kx","ky","kz","ex","ey","ez","w"])this[k]=new Float64Array(many);let at=0,sum=chance[0];
   for(let j=0;j<many;j++){
    const want=(j+random())/many;while(sum<want&&at<all.length-1)sum+=chance[++at];const [k,w]=all[at],size=Math.sqrt(3*loud[at]/chance[at]/many),a=[0,1,2].map(()=>this.gauss()),b=[0,1,2].map(()=>this.gauss()),u=a.map(v=>v/Math.hypot(...a)),c=[0,1,2].map(q=>u[(q+1)%3]*b[(q+2)%3]-u[(q+2)%3]*b[(q+1)%3]),s=size/Math.hypot(...c);
    this.w[j]=w;[this.kx[j],this.ky[j],this.kz[j]]=u.map(v=>v*k);[this.ex[j],this.ey[j],this.ez[j]]=c.map(v=>v*s)}
   this.every(step);this.quantum=quantum;this.put()
  }
  gauss(){if(this.spare!==null){const v=this.spare;this.spare=null;return v}const r=Math.sqrt(-2*Math.log(1-this.random())),a=TAU*this.random();this.spare=r*Math.sin(a);return r*Math.cos(a)}
  /** How long an electron waits between jumps. The light swings by itself meanwhile, which is worked out exactly however long that is. */
  every(step){this.step=step;this.echo.forEach(([fade,turn],p)=>{const s=Math.exp(-fade*step);this.fade[2*p]=s*Math.cos(turn*step);this.fade[2*p+1]=-s*Math.sin(turn*step)})}
  /** Sets how much random light there is, by Planck's constant over 2π. It changes smoothly, over 3 T₀. */
  light(quantum){this.from=this.loudness();this.changed=this.time;this.quantum=quantum}
  /** How strong the random light is just now */
  loudness(){return this.from+(Math.sqrt(this.quantum)-this.from)*smooth((this.time-this.changed)/GENTLE)}
  /** Starts afresh, with every electron at rest at this distance. The pull, the light and any push come on smoothly over 3 T₀. They set out from different sides, or with `line` all from the
      same place along x. A push sideways gives them this speed. */
  put(far=0,thrown=0,line=false){
   Object.assign(this,{thrown,time:0,from:0,changed:0});for(const k of ["dx","dy","dz","gone","re","im"])this[k].fill(0);this.far.fill(far);this.push=[];
   for(let a=0;a<this.atoms;a++){
    let u=[1,0,0],v=[0,1,0];if(!line){u=[0,1,2].map(()=>this.gauss());let s=Math.hypot(...u);u=u.map(q=>q/s);v=[0,1,2].map(()=>this.gauss());const d=u[0]*v[0]+u[1]*v[1]+u[2]*v[2];v=v.map((q,i)=>q-d*u[i]);s=Math.hypot(...v);v=v.map(q=>q/s)}
    [this.x[a],this.y[a],this.z[a]]=u.map(q=>q*far);this.push.push(v)}
   for(let o=0;o<this.co.length;o++){const s=TAU*this.random();this.co[o]=Math.cos(s);this.si[o]=Math.sin(s)}
  }
  /** Puts one electron here, at rest, with the pull already on */
  place(a,x,y,z){this.x[a]=x;this.y[a]=y;this.z[a]=z;this.far[a]=Math.hypot(x,y,z);this.dx[a]=this.dy[a]=this.dz[a]=this.gone[a]=0;const e=3*this.echo.length;this.re.fill(0,a*e,a*e+e);this.im.fill(0,a*e,a*e+e)}
  /** How many electrons are still there */
  get here(){let n=0;for(const t of this.gone)if(!t)n++;return n}
  /** How hard the nucleus pulls on the electron, over how far off it is. Both are round blurs. */
  hold(r){const wide=2*this.width;return this.nucleus/(4*Math.PI*wide**3)*within(r/wide)}
  /** The speed that would keep it going round at r, if it shed no light */
  roundSpeed(r){return r*Math.sqrt(this.hold(r)/this.inertia)}
  advance(){
   this.time+=this.step;const {echo,fade,re,im,co,si,kx,ky,kz,ex,ey,ez,w,many,even,step,stiff,any}=this,P=echo.length,on=smooth(this.time/GENTLE),push=this.thrown*this.inertia*coming(this.time/GENTLE)/GENTLE,loud=this.loudness();this.solved=true;
   for(let a=0;a<this.atoms;a++){
    if(this.gone[a])continue;let fx=0,fy=0,fz=0,xx=0,xy=0,xz=0,yx=0,yy=0,yz=0,zx=0,zy=0,zz=0;
    // What is left of its own light
    for(let p=0,o=3*P*a;p<P;p++){const c=fade[2*p],s=fade[2*p+1];for(let q=0;q<3;q++,o++){const u=re[o]*c-im[o]*s;im[o]=re[o]*s+im[o]*c;re[o]=u;if(q===0)fx-=u;else if(q===1)fy-=u;else fz-=u}}
    fx*=2;fy*=2;fz*=2;
    if(loud){
     // The random light has swung on, and the electron has moved in it. Where it is `even`, moving makes no difference.
     const dx=even?0:this.dx[a],dy=even?0:this.dy[a],dz=even?0:this.dz[a],exact=step>.04||Math.abs(dx)+Math.abs(dy)+Math.abs(dz)>.02;let X=0,Y=0,Z=0;
     for(let j=0,o=a*many;j<many;j++,o++){
      const u=kx[j]*dx+ky[j]*dy+kz[j]*dz-w[j]*step,v=u*u,C=exact?Math.cos(u):1-v*(.5-v*(1/24-v/720)),S=exact?Math.sin(u):u*(1-v*(1/6-v*(1/120-v/5040))),c=co[o]*C-si[o]*S,s=si[o]*C+co[o]*S,p=ex[j]*c,q=ey[j]*c,r=ez[j]*c;co[o]=c;si[o]=s;X+=p;Y+=q;Z+=r;
      if(!even){const P=-ex[j]*s,Q=-ey[j]*s,R=-ez[j]*s;xx+=P*kx[j];xy+=P*ky[j];xz+=P*kz[j];yx+=Q*kx[j];yy+=Q*ky[j];yz+=Q*kz[j];zx+=R*kx[j];zy+=R*ky[j];zz+=R*kz[j]}}
     const s=loud*on;fx+=X*s;fy+=Y*s;fz+=Z*s;xx*=s;xy*=s;xz*=s;yx*=s;yy*=s;yz*=s;zx*=s;zy*=s;zz*=s}
    if(push){const v=this.push[a];fx+=push*v[0];fy+=push*v[1];fz+=push*v[2]}
    // What pulls it is taken half way along the jump, so the jump has to be solved for. This is Newton's way, and each round squares the error.
    let way=null,dx=0,dy=0,dz=0,done=false;if(any){way=[this.gauss(),this.gauss(),this.gauss()];const s=Math.hypot(...way);way=way.map(v=>v/s)}
    for(let round=0;round<300;round++){
     const X=this.x[a]+dx/2,Y=this.y[a]+dy/2,Z=this.z[a]+dz/2,r=Math.max(1e-9,Math.hypot(X,Y,Z)),h=on*this.hold(r),m=on*(this.hold(r+1e-4)-this.hold(Math.abs(r-1e-4)))/2e-4/r;
     const F=2*(fx+(xx*dx+xy*dy+xz*dz)/2-h*X)-stiff*dx,G=2*(fy+(yx*dx+yy*dy+yz*dz)/2-h*Y)-stiff*dy,H=2*(fz+(zx*dx+zy*dy+zz*dz)/2-h*Z)-stiff*dz;
     const A=xx-h-m*X*X-stiff,B=xy-m*X*Y,C=xz-m*X*Z,D=yx-m*Y*X,E=yy-h-m*Y*Y-stiff,I=yz-m*Y*Z,J=zx-m*Z*X,K=zy-m*Z*Y,L=zz-h-m*Z*Z-stiff;let p,q,s;
     if(way){const [u,v,w]=way,t=-(u*F+v*G+w*H)/(u*(A*u+B*v+C*w)+v*(D*u+E*v+I*w)+w*(J*u+K*v+L*w));p=t*u;q=t*v;s=t*w}
     else{const t=-1/(A*(E*L-I*K)-B*(D*L-I*J)+C*(D*K-E*J));p=t*(F*(E*L-I*K)-B*(G*L-I*H)+C*(G*K-E*H));q=t*(A*(G*L-I*H)-F*(D*L-I*J)+C*(D*H-G*J));s=t*(A*(E*H-G*K)-B*(D*H-G*J)+F*(D*K-E*J))}
     const size=Math.hypot(p,q,s),less=Math.min(1,.1/Math.max(size,1e-30));dx+=p*less;dy+=q*less;dz+=s*less;if(size<1e-6){done=true;break}}
    // A few take many rounds, far out in strong light. If there is still no answer, stay put this time, as that keeps the energy the same too.
    if(!done)dx=dy=dz=0;this.solved&&=done;for(let p=0,o=3*P*a;p<P;p++){const c=echo[p][2],s=echo[p][3];re[o]+=c*dx;im[o++]+=s*dx;re[o]+=c*dy;im[o++]+=s*dy;re[o]+=c*dz;im[o++]+=s*dz}
    this.x[a]+=dx;this.y[a]+=dy;this.z[a]+=dz;this.dx[a]=dx;this.dy[a]=dy;this.dz[a]=dz;if((this.far[a]=Math.hypot(this.x[a],this.y[a],this.z[a]))>this.out)this.gone[a]=this.time}
  }
  /** How the pairs line up at a place, in the fields of one electron and the nucleus. The random light isn’t in it. */
  still(x,y,z,a=0){
   const wide=Math.SQRT2*this.width,out=[0,0,0],add=(X,Y,Z,by)=>{const f=by*within(Math.hypot(X,Y,Z)/wide)/(4*Math.PI*wide**3);out[0]+=f*X;out[1]+=f*Y;out[2]+=f*Z};
   if(!this.gone[a])add(x-this.x[a],y-this.y[a],z-this.z[a],1);add(x,y,z,-this.nucleus);return out
  }
  /** What quantum mechanics gives for this pull, inertia and Planck's constant, with light left out: how far off on average, and how likely each distance is */
  quantumCloud(n=700){
   const {quantum:h,inertia:M,nucleus:Z}=this,own=Math.sqrt(h/Math.sqrt(this.hold(0)*M)),d=Math.max(10*own,28*Math.PI*h*h/(M*Z))/n,V=new Float64Array(n),low=new Float64Array(n),diag=new Float64Array(n),t=h*h/(2*M*d*d);let sum=0;
   for(let i=0;i<n;i++){const r=(i+.5)*d;sum+=this.hold(r)*r*d;V[i]=sum}
   // Solve H x = (last x) over and over, which leaves the lowest state. x is r times the usual wave, so its square is the chance of each distance.
   const x=Float64Array.from({length:n},(_,i)=>(i+1)*d*Math.exp(-(i+1)*d/own));
   for(let go=0;go<60;go++){
    let all=0;for(let i=0;i<n;i++){const l=i?t/diag[i-1]:0;diag[i]=2*t+V[i]-l*(i?t:0);low[i]=x[i]+(i?l*low[i-1]:0)}
    for(let i=n-1;i>=0;i--){x[i]=(low[i]+(i<n-1?t*x[i+1]:0))/diag[i];all+=x[i]*x[i]}for(let i=0;i<n;i++)x[i]/=Math.sqrt(all)}
   const chance=x.map(v=>v*v);return {step:d,chance,mean:chance.reduce((s,v,i)=>s+v*(i+1)*d,0)}
  }
 }
})();
