/** Patches of light that hold themselves together, let go where light is slower. The same rules as drop.py.
 * Lengths are in λ₀ and times in T₀, so light speed far away is 1. x is how far down it is. A patch looks the same on either side of two planes through its middle, so we only work out a quarter of it. */
export const DropWorld=(()=>{
 const W0=10*Math.PI,SOFT=.85,S=.5,G=W0*W0*(1-S),{sqrt,exp,hypot}=Math;
 /** How a table with even steps goes between its numbers, and 0 beyond them */
 const between=(table,step,r)=>{const m=r/step,i=Math.floor(m);return i>=table.length-1?0:table[i]+(m-i)*(table[i+1]-table[i])};
 class Patch{
  /** `shape` has how fast the patch turns, `turn` in radians for each T₀, how hard it is to get going for each unit of its spin, `heavy`, and how far the pairs are pulled at each `step` out from its middle.
   * `kind`: "alone" if each pair keeps its swing to itself and feels only the light, "passed" if it hands it on to its neighbours.
   * Light is K times slower and pairs turn K^pace times slower. K grows downwards by `slope`, or goes by `slow(time)` everywhere alike. With `round`, what goes out at one end comes in at the other. */
  constructor({kind="passed",shape,pace=.5,slope=.02,slow=null,h=.03,box=[2.4,.6],at=.5,round=false}){
   const nx=Math.round(box[0]/h),ny=Math.round(box[1]/h),row=(ny+2)*(ny+2),many=(nx+2)*row,own=()=>new Float64Array(many);
   Object.assign(this,{kind,pace,slope,slow,h,at,nx,ny,row,round,heavy:shape.heavy,time:0,step:.35*h,p:[own(),own()],q:[own(),own()],a:null,e:null,K:new Float64Array(nx+2),wall:new Float64Array(nx+2),light:new Float64Array(nx+2),pull:new Float64Array(nx+2),stiff:new Float64Array(nx+2),reach:new Float64Array(nx+2)});
   if(kind==="alone"){this.a=[own(),own()];this.e=[own(),own()]}
   this.set();const w=shape.turn,{p,q,a,e}=this;
   for(let i=1;i<=nx;i++)for(let j=1;j<=ny;j++)for(let k=1;k<=ny;k++){
    const m=i*row+j*(ny+2)+k,r=hypot(this.x(i),(j-.5)*h,(k-.5)*h),P=between(shape.far,shape.step,r);
    if(kind==="alone"){const f=P*(w*w-W0*W0*(1-SOFT+SOFT/(1+P*P)))/G;p[0][m]=-P;a[1][m]=f/w;e[0][m]=-this.light[i]*f;q[1][m]=-w*P/this.pull[i]+f/w}
    else{p[0][m]=P;q[1][m]=this.K[i]*w*P}
   }
   this.kick(.5);this.start=this.see();this.angle=this.start.angle;this.turned=0
  }
  /** How far down a layer is from where the patch began */
  x(i){return (i-.5)*this.h-this.at}
  /** How slow light and pairs are in each layer */
  set(){
   const {nx,pace,K}=this;for(let i=0;i<nx+2;i++){const k=K[i]=this.slow?this.slow(this.time):exp(2*this.slope*this.x(i));
    if(this.kind==="alone"){this.light[i]=S*k;this.pull[i]=G*k**(1-2*pace);this.stiff[i]=W0*W0*k**(-2*pace)/this.pull[i];this.reach[i]=k**(4-4*pace)}else{this.stiff[i]=W0*W0*k**(1-2*pace);this.reach[i]=k**(2-2*pace)}}
   for(let i=0;i<nx+1;i++)this.wall[i]=1/sqrt(K[i]*K[i+1])
  }
  /** Cells just outside: the same as their neighbours, so that nothing gets out, unless what goes out at one end comes in at the other */
  rim(u){
   const {nx,ny,row}=this,w=ny+2;if(this.round){u.copyWithin(0,nx*row,(nx+1)*row);u.copyWithin((nx+1)*row,row,2*row)}else{u.copyWithin(0,row,2*row);u.copyWithin((nx+1)*row,nx*row,(nx+1)*row)}
   for(let i=1;i<=nx;i++){const o=i*row;for(let k=1;k<=ny;k++){u[o+k]=u[o+w+k];u[o+(ny+1)*w+k]=u[o+ny*w+k]}for(let j=1;j<=ny;j++){const b=o+j*w;u[b]=u[b+1];u[b+ny+1]=u[b+ny]}}
  }
  /** The pairs pull back and the light, or the pairs' own swing, is drawn to that of its neighbours: `part` of a step */
  kick(part=1){
   const {nx,ny,row,K,wall,stiff,reach,p,q}=this,w=ny+2,d=part*this.step,s=d/this.h/this.h,alone=this.kind==="alone",u=alone?this.a:p,v=alone?this.e:q;
   for(let c=0;c<2;c++){const a=u[c],b=v[c];this.rim(a);for(let i=1;i<=nx;i++){const up=s*wall[i-1],down=s*wall[i],side=s/K[i],all=up+down+4*side;for(let j=1;j<=ny;j++)for(let m=i*row+j*w+1,end=m+ny;m<end;m++)b[m]+=up*a[m-row]+down*a[m+row]+side*(a[m-w]+a[m+w]+a[m-1]+a[m+1])-all*a[m]}}
   const [x,y]=p,[X,Y]=q;for(let i=1;i<=nx;i++){const f=d*stiff[i],o=1/reach[i];for(let j=1;j<=ny;j++)for(let m=i*row+j*w+1,end=m+ny;m<end;m++){const g=f*(1-SOFT+SOFT/(1+(x[m]*x[m]+y[m]*y[m])*o));X[m]-=g*x[m];Y[m]-=g*y[m]}}
  }
  advance(steps=1){
   const {nx,ny,row,K,light,pull,p,q,a,e}=this,w=ny+2,d=this.step;
   for(let n=0;n<steps;n++){
    if(this.slow){this.time+=d/2;this.set();this.time-=d/2}
    for(let c=0;c<2;c++){const P=p[c],Q=q[c];if(a){const A=a[c],E=e[c];for(let i=1;i<=nx;i++){const l=d/2/light[i],g=d*pull[i];for(let j=1;j<=ny;j++)for(let m=i*row+j*w+1,end=m+ny;m<end;m++){const h=A[m]+l*E[m],v=g*(Q[m]-h);P[m]+=v;E[m]+=v;A[m]=h+l*E[m]}}}
     else for(let i=1;i<=nx;i++){const g=d/K[i];for(let j=1;j<=ny;j++)for(let m=i*row+j*w+1,end=m+ny;m<end;m++)P[m]+=g*Q[m]}}
    this.kick();this.time+=d;if(!(n&3)||n===steps-1)this.follow()
   }
  }
  /** Keep count of how far its middle has turned */
  follow(){const t=this.phase(),z=t-this.angle;this.turned+=z-2*Math.PI*Math.round(z/2/Math.PI);this.angle=t}
  /** Push it along, as hard as gives it this much more momentum, next to its mass. All the pairs that swing turn a little, those further along more. That is what a steady push on its spin does. */
  push(much){
   const {nx,ny,row,h}=this,w=ny+2,long=nx*h,mid=(this.mid??0)*h;for(let i=1;i<=nx;i++){let x=this.x(i)-mid;x-=long*Math.round(x/long);const t=-much*this.heavy*x,c=Math.cos(t),s=Math.sin(t);
    for(const u of [this.p,this.q,this.a,this.e])if(u){const [X,Y]=u;for(let j=1;j<=ny;j++)for(let m=i*row+j*w+1,end=m+ny;m<end;m++){const r=X[m];X[m]=c*r-s*Y[m];Y[m]=s*r+c*Y[m]}}}
  }
  /** Soak up what gets away from it for this long, as if there were no end to space: all that is further than `from` from its middle, and most of all from `to` on */
  soak(time,from,to){
   const {nx,ny,row,h}=this,w=ny+2,long=nx*h,mid=(this.mid??0)*h;for(let i=1;i<=nx;i++){let x=this.x(i)-mid;x-=long*Math.round(x/long);for(let j=1;j<=ny;j++)for(let k=1;k<=ny;k++){const r=hypot(x,(j-.5)*h,(k-.5)*h);if(r<=from)continue;const m=i*row+j*w+k,f=exp(-8*time*Math.min(1,(r-from)/(to-from))**2);for(const u of [this.p,this.q,this.a,this.e])if(u){u[0][m]*=f;u[1][m]*=f}}}
  }
  /** Which way the pairs near its middle point */
  phase(){const {row,ny,nx}=this,w=ny+2,u=Math.max(1,Math.min(nx,(this.mid??0)+this.at/this.h+.5)),i=Math.min(nx-1,Math.floor(u)),f=u-i;let x=0,y=0;for(let j=1;j<=3;j++)for(let k=1;k<=3;k++){const m=i*row+j*w+k,n=m+row;x+=(1-f)*this.p[0][m]+f*this.p[0][n];y+=(1-f)*this.p[1][m]+f*this.p[1][n]}return Math.atan2(y,x)}
  /** Where its middle is, how much swing there is in all, and how long and how wide it is */
  see(){
   const {nx,ny,row,h,p}=this,w=ny+2,line=new Float64Array(nx+2);let all=0,mean=0,wide=0,cos=0,sin=0;const long=nx*h,turn=2*Math.PI/long;
   for(let i=1;i<=nx;i++){let s=0;for(let j=1;j<=ny;j++)for(let k=1;k<=ny;k++){const m=i*row+j*w+k,u=p[0][m]**2+p[1][m]**2;s+=u;wide+=u*((j-.5)*h)**2}line[i]=s;all+=s;mean+=s*this.x(i);cos+=s*Math.cos(turn*this.x(i));sin+=s*Math.sin(turn*this.x(i))}
   const at=this.round?Math.atan2(sin,cos)/turn:mean/all;let off=0;for(let i=1;i<=nx;i++){let x=this.x(i)-at;if(this.round)x-=long*Math.round(x/long);off+=line[i]*x*x}
   this.mid=at/h;if(this.start)this.follow();return {at,much:all*h**3,long:sqrt(off/all),wide:sqrt(wide/all),angle:this.phase()}
  }
  /** How far from its middle you have to go to have half of its swing: how far the pairs are pulled, squared */
  half(){
   const {nx,ny,row,h,p}=this,w=ny+2,mid=(this.mid??0)*h,bins=new Float64Array(Math.ceil(3*Math.max(nx,ny))),long=nx*h;let all=0;
   for(let i=1;i<=nx;i++){let x=this.x(i)-mid;if(this.round)x-=long*Math.round(x/long);for(let j=1;j<=ny;j++)for(let k=1;k<=ny;k++){const m=i*row+j*w+k,u=p[0][m]**2+p[1][m]**2,r=2*hypot(x,(j-.5)*h,(k-.5)*h)/h,b=Math.floor(r);if(b+1<bins.length){bins[b]+=u*(b+1-r);bins[b+1]+=u*(r-b)}all+=u}}
   let sum=0;for(let b=0;b<bins.length;b++){if(sum+bins[b]>=all/2)return (b-.5+(all/2-sum)/bins[b])*h/2;sum+=bins[b]}return long
  }
  /** How far a pair is pulled, and which way, at a place on the slice through its middle */
  pair(x,y){const {row,ny,h,p,nx}=this,w=ny+2,u=(x+this.at)/h+.5,v=Math.max(1,Math.abs(y)/h+.5),i=Math.floor(u),j=Math.floor(v);if(i<0||i>nx||j>ny)return [0,0];const f=u-i,g=v-j,m=i*row+j*w+1;return p.map(a=>(1-f)*((1-g)*a[m]+g*a[m+w])+f*((1-g)*a[m+row]+g*a[m+row+w]))}
 }
 /** How far a stone falls from rest: L = −√(1 − K²v²)/√K, with K = e^(2·slope·x) */
 class Stone{
  constructor(slope){Object.assign(this,{slope,x:0,v:0})}
  pull(){const K=exp(2*this.slope*this.x);return this.slope*(3/K**3-2/K**2)}
  advance(time){const n=Math.max(1,Math.ceil(time/.02)),h=time/n;for(let i=0;i<n;i++){this.v+=h/2*this.pull();this.x+=h*this.v;this.v+=h/2*this.pull()}}
 }
 return {Patch,Stone,W0}
})();
