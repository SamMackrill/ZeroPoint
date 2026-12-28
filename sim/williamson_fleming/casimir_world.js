/** Mirrors in random light: two plates, worked out as you watch by the same rules as casimir.py, and two balls, by its sums.
 * Between the plates lengths are in λ₀ and times in T₀, and light speed is 1. Between the balls lengths are in fm and energies in MeV. */
export const CasimirWorld=(()=>{
 const TAU=2*Math.PI,STEP=1/32,LENGTH=65536,WAIT=60,wait=hold=>Math.round(WAIT*Math.max(1,(hold/6)**2)),{sin,cos,exp,sqrt,log,tan,abs,min,max,round,floor,PI}=Math;
 /** Random numbers that come out the same for the same seed (mulberry32) */
 const dice=seed=>()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296};
 /** Fourier's sum, in place, for a length that is a power of two */
 const turns=new Map();
 function mix(re,im){
  const n=re.length;let q=turns.get(n);if(!q){q=[new Float64Array(n/2),new Float64Array(n/2)];for(let k=0;k<n/2;k++){q[0][k]=cos(TAU*k/n);q[1][k]=sin(TAU*k/n)}turns.set(n,q)}
  for(let i=1,j=0;i<n;i++){let b=n>>1;for(;j&b;b>>=1)j^=b;j^=b;if(i<j){let t=re[i];re[i]=re[j];re[j]=t;t=im[i];im[i]=im[j];im[j]=t}}
  for(let l=2;l<=n;l<<=1){const h=l>>1,d=n/l;for(let i=0;i<n;i+=l)for(let k=0;k<h;k++){const a=i+k,b=a+h,c=q[0][k*d],s=q[1][k*d],x=re[b]*c-im[b]*s,y=re[b]*s+im[b]*c;re[b]=re[a]-x;im[b]=im[a]-y;re[a]+=x;im[a]+=y}}
 }
 /** The strength of the light at pitch f (in radians), from one side */
 const spectrum=(f,quick)=>f/4/PI*exp(-((f/quick)**2));
 /** Random light from the left and from the right, for as long as we need it */
 function light(quick,seed){
  const r=dice(seed),re=new Float64Array(LENGTH),im=new Float64Array(LENGTH),d=TAU/LENGTH/STEP;
  for(let i=1;i<LENGTH;i++){const f=min(i,LENGTH-i)*d,a=f<6*quick?sqrt(-log(1-r())*spectrum(f,quick)*d):0,p=TAU*r();re[i]=a*cos(p);im[i]=a*sin(p)}
  mix(re,im);return [Float32Array.from(re),Float32Array.from(im)]
 }
 class Plates{
  /** `gap` is how far apart the two films are, `hold` how well they turn light back (G in casimir.py), and `quick` how quick the light is that we let in. Give `lit` to use the same light again. */
  constructor({gap=1,hold=6,quick=8,many=64,seed=1,lit=null}={}){
   const between=round(gap/STEP),row=n=>new Float64Array(n);
   Object.assign(this,{gap,hold,quick,many,seed,between,time:0,count:0,counted:0,lit:lit??[],right:row(between*many),left:row(between*many),u:row(many),v:row(many),was:row(many),had:row(many),out:row(many),into:row(many),sent:[row(256),row(256)]})
  }
  /** Each pair of plates has light of its own. It is made when it is first needed. */
  light(m){return this.lit[m]??=light(this.quick,1000*this.seed+m)}
  /** Go on for some steps. We only count the push once the light has gone to and fro for a while, and between good mirrors it takes longer to build up. */
  advance(steps=1){
   const {many,between:B,hold:g,right,left,u,v,was,had,out,into,sent}=this,a=(1-g*STEP/2)/(1+g*STEP/2),b=STEP/2/(1+g*STEP/2),skip=round(wait(g)*this.gap/STEP);
   for(let m=0;m<many;m++){
    const [P,Q]=this.light(m),o=m*B;let U=u[m],V=v[m],w=was[m],h=had[m],O=0,I=0;
    for(let n=0,k=this.count;n<steps;n++,k++){
     const i=o+k%B,p=P[k%LENGTH],q=Q[k%LENGTH],c=left[i],d=right[i];
     U=a*U+b*(p+c+w);V=a*V+b*(q+d+h);w=p+c;h=q+d;
     const r=p-g*U,l=q-g*V,x=c-g*U,y=d-g*V;right[i]=r;left[i]=l;
     if(k>=skip){O+=p*p+x*x+q*q+y*y;I+=c*c+r*r+d*d+l*l}
     if(!m){sent[0][k%256]=x;sent[1][k%256]=y}
    }
    u[m]=U;v[m]=V;was[m]=w;had[m]=h;out[m]+=O/2;into[m]+=I/2
   }
   this.count+=steps;this.counted=max(0,this.count-skip);this.time=this.count*STEP
  }
  /** How hard the light has pushed on each film so far, from outside and from between them, what that leaves, and how sure we are of it */
  push(){
   const n=this.counted,M=this.many;if(!n)return {outside:0,between:0,push:0,sure:Infinity};
   const all=Array.from(this.out,(x,m)=>(x-this.into[m])/n),mean=all.reduce((s,x)=>s+x,0)/M,sum=q=>q.reduce((s,x)=>s+x,0)/M/n;
   return {outside:sum(this.out),between:sum(this.into),push:mean,sure:M>1?sqrt(all.reduce((s,x)=>s+(x-mean)**2,0)/(M-1)/M):Infinity}
  }
  /** The light of the first pair of plates now, x λ₀ from the middle: what goes right and what goes left */
  at(x){
   const k=this.count-1,[P,Q]=this.light(0),B=this.between,h=B/2,i=round(x/STEP),wrap=j=>(j%LENGTH+LENGTH)%LENGTH;if(k<0)return [0,0];
   if(i<=-h){const d=-h-i;return [P[wrap(k+d)],k>=d&&d<256?this.sent[0][(k-d)%256]:0]}
   if(i>=h){const d=i-h;return [k>=d&&d<256?this.sent[1][(k-d)%256]:0,Q[wrap(k+d)]]}
   const d=i+h,e=h-i;return [k>=d?this.right[(k-d+B)%B]:0,k>=e?this.left[(k-e+B)%B]:0]
  }
 }
 /** How much stronger the light between the plates is than outside, at pitch f in radians */
 const inside=(f,{gap=1,hold=6}={},step=STEP)=>{
  const s=step?2/step*tan(f*step/2):f,n=hold*hold+s*s,x=-hold*hold/n,y=-hold*s/n,R=x*x+y*y,X=x*x-y*y,Y=2*x*y,c=cos(2*f*gap),d=sin(2*f*gap);
  return (1-R*R)/((1-X*c+Y*d)**2+(X*d+Y*c)**2)
 };
 /** How hard the light should push the plates together, by our sum */
 const meant=({gap=1,hold=6,quick=8}={})=>{let sum=0;const n=20000,d=min(PI/STEP,4*quick)/n;for(let i=0;i<n;i++){const f=(i+.5)*d;sum+=2*spectrum(f,quick)*(1-inside(f,{gap,hold}))}return sum*d};
 /** Two balls. `D` is what casimir.py has packed. */
 const balls=D=>{
  const {hbarc,fine,stretch,turn}=D.protons,name=w=>w===null?"mirror":String(w),logs=D.gaps.map(g=>log(g)),far=D.reach.map(g=>log(g)),blend=(a,b,t)=>a.map((x,i)=>x+t*(b[i]-x));
  const lit=D.clear.map(w=>D.balls[name(w)].map(([e,f],i)=>[log(-e),D.gaps[i]*f/e]));
  // The pull of pairs that swing with s by themselves fades as e^(−2 s gap). We take that out here, so that the rest is smooth, and put it back below.
  const held=D.holds.map(w=>D.slow.map((s,k)=>D.pairs[name(w)][k].map(([e,f],i)=>[log(-e)+2*s*D.reach[i],D.reach[i]*(f/e+2*s)])));
  /** The log of the energy, and how fast that goes down with the log of the gap, on a smooth curve through the runs */
  const row=(X,Y,x)=>{
   let i=0;while(i<X.length-2&&x>X[i+1])i++;const h=X[i+1]-X[i],[a,p]=Y[i],[b,q]=Y[i+1],t=(x-X[i])/h;
   if(t<0)return [a+p*(x-X[i]),p];if(t>1)return [b+q*(x-X[i+1]),q];
   return [a+t*(h*p+t*(3*(b-a)-h*(2*p+q)+t*(2*(a-b)+h*(p+q)))),p+t*(6*(b-a)/h-2*(2*p+q)+t*3*(2*(a-b)/h+p+q))]
  };
  /** Between which two sorts of ball this one lies, and where */
  const place=(sorts,radius,through)=>{const S=sorts.map(w=>w===null?Infinity:w),w=through?TAU*radius/through:Infinity;let j=0;while(j<S.length-2&&w<S[j+1])j++;return [j,w===Infinity?0:j?log(S[j]/w)/log(S[j]/S[j+1]):S[1]/w]};
  /** The energy (MeV) and the pull (MeV/fm) of two balls with this radius and this gap, if waves shorter than `through` mostly go through them (all in fm) */
  const pull=(gap,radius,through=0)=>{const x=log(gap/radius),[j,t]=place(D.clear,radius,through),[a,p]=blend(row(logs,lit[j],x),row(logs,lit[j+1],x),min(1,t)),e=exp(a)*hbarc/radius;return {energy:-e,pull:-e*p/gap}};
  /** The same if the balls stop waves of pairs, and not light. `slow` is the least energy of such a wave, in MeV. */
  const pairs=(gap,radius,through=0,slow=0)=>{
   const g=gap/radius,x=log(g),s=min(slow*radius/hbarc,D.slow.at(-1)),[j,t]=place(D.holds,radius,through);let k=0;while(k<D.slow.length-2&&s>D.slow[k+1])k++;
   const u=(s-D.slow[k])/(D.slow[k+1]-D.slow[k]),at=i=>blend(row(far,held[i][k],x),row(far,held[i][k+1],x),u),[a,p]=blend(at(j),at(j+1),t),e=exp(a-2*s*g)*hbarc/radius;
   return {energy:-e,pull:-e*(p-2*s*g)/gap}
  };
  /** Two protons push each other away, as all charges of one kind do */
  const electric=(gap,radius)=>({energy:fine*hbarc/(2*radius+gap),push:fine*hbarc/(2*radius+gap)**2});
  /** The pull by the formula that Fleming used */
  const his=(gap,radius)=>PI**3/720*hbarc*radius**2/gap**3/(2*radius+gap);
  /** The pull of real protons. It is an estimate, from how little a steady field stretches and turns them, and it is only sure when they are far apart. */
  const real=(gap,radius)=>{const d=2*radius+gap,e=hbarc/4/PI/d**7*(23*(stretch**2+turn**2)-14*stretch*turn);return {energy:-e,pull:7*e/d}};
  /** Roderick Reid's fit to how protons and neutrons bounce off each other (1968), for two whose spins cancel out. d is from middle to middle. */
  const nuclear=d=>{const x=.7*d,y=[[-10.463,1],[-1650.6,4],[6484.2,7]];return {energy:y.reduce((s,[v,n])=>s+v*exp(-n*x)/x,0),pull:-y.reduce((s,[v,n])=>s+v*exp(-n*x)*(n*x+1)/x/x,0)*.7}};
  return {pull,pairs,electric,his,real,nuclear}
 };
 /** Two protons thrown at each other. `force` gives the energy they share at a gap, and how hard they are pulled together there. `energy` is what they'd have far apart, in MeV. We go by Einstein's rule for fast things. */
 class Throw{
  constructor(force,{gap=5,energy=.5,close=.05,mass=938.272}={}){
   const own=energy-force(gap).energy;if(!(own>0))throw new RangeError("They can't get to where they start");
   Object.assign(this,{force,gap,start:gap,energy,close,mass,time:0,nearest:gap,over:""});this.p=-sqrt((mass+own/2)**2-mass*mass)
  }
  /** How fast the gap grows, next to light speed. Each of them goes half as fast. */
  get v(){return 2*this.p/Math.hypot(this.mass,this.p)}
  /** The energy they have from moving, both together */
  get moving(){return 2*(Math.hypot(this.mass,this.p)-this.mass)}
  /** Go on for `dt` fm/c, in steps short enough for how fast things change */
  advance(dt){
   for(let left=dt;left>1e-9&&!this.over;){
    const f=this.force(this.gap).pull,h=min(left,.02*this.gap/(abs(this.v)+1e-9),.1*sqrt(this.gap*this.mass/2/(abs(f)+1e-9)));
    this.p-=h/2*f;this.gap+=h*this.v;if(this.gap<=this.close){this.gap=this.close;this.over="held"}
    this.p-=h/2*this.force(this.gap).pull;this.time+=h;left-=h;this.nearest=min(this.nearest,this.gap);if(this.v>0&&this.gap>=this.start)this.over="gone"
   }
  }
 }
 /** Where the pull and the push balance, if they do: the widest gap, in fm */
 const balance=(force,from=8,to=.05)=>{let g=from,was=force(g).pull;for(let i=1;i<=400;i++){const h=from*(to/from)**(i/400),now=force(h).pull;if(was<0&&now>=0){let a=h,b=g;for(let k=0;k<40;k++){const c=(a+b)/2;if(force(c).pull>=0)a=c;else b=c}return (a+b)/2}g=h;was=now}return null};
 return {Plates,inside,meant,spectrum,balls,Throw,balance,wait,STEP,LENGTH}
})();
