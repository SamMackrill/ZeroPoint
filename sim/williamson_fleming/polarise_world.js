/** A wave that polarises the aether by itself, worked out here and now, by the same rules as polarise.py. And a flat world in which charges wind the wheels between the pairs as they go by. */
export const PolariseWorld=(()=>{
 const {sqrt,exp,abs,min,max,floor,PI,hypot}=Math,PM=.386159,ALPHA=1/137.036;
 /** Solve four equations with `many` right-hand sides, all in `a`: rows of 4+many numbers. The answers end up on the right. */
 function solve(a,many){
  const W=4+many;
  for(let c=0;c<4;c++){
   let k=c;for(let i=c+1;i<4;i++)if(abs(a[i*W+c])>abs(a[k*W+c]))k=i;if(k!==c)for(let j=c;j<W;j++){const t=a[c*W+j];a[c*W+j]=a[k*W+j];a[k*W+j]=t}
   const q=1/a[c*W+c];for(let j=c;j<W;j++)a[c*W+j]*=q;for(let i=0;i<4;i++){if(i===c)continue;const f=a[i*W+c];if(f)for(let j=c;j<W;j++)a[i*W+j]-=f*a[c*W+j]}
  }
 }
 /** One at rest: `Still` in polarise.py. For each place there are four numbers in `x`: u and w, the two parts of the wave times the distance from the middle, and p and v times that distance, how far the pairs agree and what it costs a charge to be there. */
 class Still{
  constructor({pull=6,firm=.25,charge=1,n=240,reach=24,like=null,x=null,rate=.6}={}){
   Object.assign(this,{pull,firm,charge,n,reach,rate,e:ALPHA*charge*charge,dr:reach/n,held:false});const {dr}=this;this.keep=new Float64Array(24*n);this.a=new Float64Array(40);
   if(x){this.x=Float64Array.from(x)}else if(like){this.x=like.x.slice();this.rate=like.rate}
   if(x||like){if(this.finish()&&this.fine())return}
   this.x=new Float64Array(4*n);this.rate=.6;let much=0;for(let i=0;i<n;i++){const r=(i+1)*dr,m=(i+.5)*dr,u=r*exp(-r/1.5),w=.6*m*m*exp(-m/1.5);much+=(u*u+w*w)*dr;this.x.set([u,w,r*(1-1.2*exp(-((r/2.5)**2))),0],4*i)}
   much=sqrt(much);for(let i=0;i<n;i++){this.x[4*i]/=much;this.x[4*i+1]/=much}
   for(let k=0;k<60&&this.newton({hold:true})>1e-6;k++);
   const was=new Float64Array(n);for(let k=0;k<300;k++){for(let i=0;i<n;i++)was[i]=this.x[4*i+2];for(let j=0;j<3;j++)this.newton({slow:2,was});let most=0;for(let i=0;i<n;i++)most=max(most,abs(this.x[4*i+2]-was[i]));if(most<1e-3||!(this.x[2]/dr<.95))break}
   this.finish()
  }
  /** Does the wave hold itself? If not, it would weigh less if it ran free. */
  fine(){const r=this.report();return this.held=r.energy<1&&r.pm<3}
  /** Go on until it hardly changes. `settled` says whether it got there, and `held` whether it then holds itself. */
  finish(){for(let k=0;k<30;k++){const size=this.newton();if(!Number.isFinite(size))return false;if(size<1e-9){this.settled=true;this.fine();return true}}return this.held=this.settled=false}
  /** One step of Newton's rule for everything at once, from the outside in */
  newton({slow=0,was=null,hold=false}={}){
   const {n,dr,x,keep,a,rate}=this,F=this.pull**2/4/PI,E=this.e,k2=this.firm**2/2,d2=1/dr/dr,W=10,step=this.step??=new Float64Array(8*n);
   // Each place has its own four equations. `a` holds them, then how they depend on the place further in, and then the two right-hand sides.
   for(let i=n-1;i>=0;i--){
    const o=4*i,r=(i+1)*dr,m=(i+.5)*dr,u=x[o],w=x[o+1],q=x[o+2],g=x[o+3],p=q/r,v=g/r,up=i?-m/r/dr:0,down=(m+dr)/r/dr,end=i===n-1,w1=end?0:x[o+5],q1=end?r+dr:x[o+6],g1=end?E:x[o+7];
    const rm=i?i*dr:1,um=i?x[o-4]:0,qm=i?x[o-2]:0,gm=i?x[o-1]:0,pm=i?(p+qm/rm)/2:p,vm=i?(v+gm/rm)/2:v,over=i?m/rm/dr:0,W2=(w*w+w1*w1)/2,half=i?.5:1;a.fill(0);
    a[0]=v+p-rate;a[1]=up;a[2]=u/r;a[3]=u/r;a[8]=-((v+p-rate)*u+up*w+(end?0:down*w1));a[9]=u;
    a[W]=up;a[W+1]=vm-pm-rate;a[W+2]=-w/r*half;a[W+3]=w/r*half;if(i){a[W+4]=over;a[W+6]=-w/rm/2;a[W+7]=w/rm/2}a[W+8]=-((vm-pm-rate)*w+up*u+over*um);a[W+9]=w;
    if(hold){a[2*W+2]=1;a[3*W+3]=1}
    else{
     a[2*W]=-2*F*u/r;a[2*W+1]=F*w/r;a[2*W+2]=-2*d2-k2*(3*p*p-1)-(slow?1/slow:0);if(i)a[2*W+6]=d2;a[2*W+8]=-((q1-2*q+qm)*d2-k2*p*(p*p-1)*r-F*(u*u-W2)/r-(slow?(q-was[i])/slow:0));
     a[3*W]=2*E*u/r;a[3*W+1]=E*w/r;a[3*W+3]=-2*d2;if(i)a[3*W+7]=d2;a[3*W+8]=-((g1-2*g+gm)*d2+E*(u*u+W2)/r)
    }
    if(!end){const t=24*(i+1);for(let c=0;c<6;c++){const w_=keep[t+6+c],q_=keep[t+12+c],g_=keep[t+18+c],s=c<4?0:4;a[c+s]-=down*w_;if(!hold){a[2*W+c+s]-=F*w1/r*w_+d2*q_;a[3*W+c+s]-=E*w1/r*w_+d2*g_}}}
    // What was taken from the place further out hangs on this one's own four numbers, not on those further in
    solve(a,6);for(let j=0;j<4;j++){for(let c=0;c<4;c++)keep[24*i+6*j+c]=a[j*W+4+c];keep[24*i+6*j+4]=a[j*W+8];keep[24*i+6*j+5]=a[j*W+9]}
   }
   let much=0,one=0,two=0;for(let i=0;i<n;i++)for(let j=0;j<4;j++){let s=keep[24*i+6*j+4],t=keep[24*i+6*j+5];if(i)for(let c=0;c<4;c++){const k=keep[24*i+6*j+c];s-=k*step[8*(i-1)+2*c];t-=k*step[8*(i-1)+2*c+1]}step[8*i+2*j]=s;step[8*i+2*j+1]=t}
   for(let i=0;i<n;i++){const u=x[4*i],w=x[4*i+1];much+=u*u+w*w;one+=2*(u*step[8*i]+w*step[8*i+2]);two+=2*(u*step[8*i+1]+w*step[8*i+3])}
   const more=-(much*dr-1+one*dr)/(two*dr);let size=0;for(let i=0;i<4*n;i++)size=max(size,abs(step[2*i]+more*step[2*i+1]));const part=min(1,.3/size);
   for(let i=0;i<4*n;i++)x[i]+=part*(step[2*i]+more*step[2*i+1]);this.rate+=part*more;return size
  }
  /** What there is to know about it: energies next to what the wave weighs where all pairs agree, lengths in pm for one that weighs what an electron does. `inside` says how much of the charge is no further out than each place. */
  report(){
   const {n,dr,x}=this;let hole=0,field=0,g=0,size=0,other=0,in_=0,least=9;const inside=new Float64Array(n);
   for(let i=0;i<n;i++){
    const r=(i+1)*dr,u=x[4*i],w=(x[4*i+1]+(i<n-1?x[4*i+5]:0))/2,p=x[4*i+2]/r,next=i<n-1?x[4*i+6]/(r+dr):1,v=x[4*i+3]/r,much=u*u+w*w,slope=(next-p)/dr;
    hole+=(slope*slope/2*(r+dr/2)**2+this.firm**2/8*(p*p-1)**2*r*r)*dr;field+=much*v*dr/2;g+=r*u*w*dr;size+=much*r*r*dr;other+=w*w*dr;least=min(least,p);in_+=much*dr;inside[i]=in_-much*dr/2
   }
   hole*=4*PI/this.pull**2;const energy=this.rate+hole-field;size=sqrt(size);return {energy,rate:this.rate,hole:hole/energy,field:field/energy,g:8/3*energy*g,size,pm:size*energy*PM,unit:energy*PM,least,other,inside}
  }
  /** What it is like at a distance: how much of the wave there is, how fast it runs round the axis (at the equator, next to light), how far the pairs agree, and how much of the charge is further in */
  at(r,inside){
   const {n,dr,x}=this;if(r>=n*dr)return {much:0,runs:0,agree:1,inside:inside?1:0};              // out there the pairs are left to themselves
   const f=min(n-1.001,max(0,r/dr-1)),i=f|0,b=f-i,mix=k=>x[4*i+k]*(1-b)+x[4*i+4+k]*b,R=max(r,dr),u=mix(0),w=(x[4*i+1]+x[4*i+5])/2*(1-b)+(x[4*i+5]+(i<n-2?x[4*i+9]:0))/2*b,much=u*u+w*w;return {much:much/R/R,runs:much>1e-12?2*u*w/much:0,agree:mix(2)/R,inside:inside?r<dr?inside[0]*(r/dr)**3:inside[i]*(1-b)+inside[i+1]*b:0}
  }
 }

 /** A flat world of pairs with wheels between them. `ex` and `ey` say how far the wheel on each link has been wound, and `b` how fast the wheels go round each square. A charge that goes past a wheel winds it by as much as its charge. Between them the wheels pass that on at light speed, and rub a little, so that waves die out. */
 class Flat{
  constructor({nx=150,ny=96,dt=.5,rub=.012}={}){Object.assign(this,{nx,ny,dt,rub,ex:new Float32Array(nx*ny),ey:new Float32Array(nx*ny),b:new Float32Array(nx*ny),charges:[],time:0});this.one=new Float32Array(nx+ny);this.two=new Float32Array(nx+ny)}
  /** A charge is a round blob, eight places wide. Its shape adds up to one wherever its middle is. */
  static shape(d){d=abs(d)/2;return d<1?(2/3-d*d+d*d*d/2)/2:d<2?(2-d)**3/12:0}
  add(q,x,y){const c={q,x,y,vx:0,vy:0,to:null};this.charges.push(c);return c}
  move(c,x,y){
   const {nx,ny,ex,ey,one,two}=this,S=Flat.shape,q=c.q,lo=(v,n)=>max(0,floor(v)-5),hi=(v,n)=>min(n-1,floor(v)+6);
   let a=min(lo(x,nx),lo(c.x,nx)),b=max(hi(x,nx),hi(c.x,nx)),s=lo(c.y,ny),t=hi(c.y,ny);
   for(let i=a;i<=b;i++)one[i]=S(i-x)-S(i-c.x);for(let j=s;j<=t;j++){const k=q*S(j-c.y);let sum=0;for(let i=a;i<b;i++){sum+=one[i];ex[j*nx+i]+=k*sum}}
   s=min(lo(y,ny),lo(c.y,ny));t=max(hi(y,ny),hi(c.y,ny));a=lo(x,nx);b=hi(x,nx);
   for(let j=s;j<=t;j++)two[j]=S(j-y)-S(j-c.y);for(let i=a;i<=b;i++){const k=q*S(i-x);let sum=0;for(let j=s;j<t;j++){sum+=two[j];ey[j*nx+i]+=k*sum}}
   c.x=x;c.y=y
  }
  step(){
   const {nx,ny,ex,ey,b,dt,rub}=this;
   for(const c of this.charges){if(!c.to)continue;const dx=c.to[0]-c.x,dy=c.to[1]-c.y,d=hypot(dx,dy),fast=min(.6,d*.06),k=d>1e-6?fast/d:0;c.vx+=.12*(dx*k-c.vx);c.vy+=.12*(dy*k-c.vy);if(hypot(c.vx,c.vy)>1e-4)this.move(c,min(nx-12,max(12,c.x+dt*c.vx)),min(ny-12,max(12,c.y+dt*c.vy)))}
   for(let j=0;j<ny-1;j++)for(let i=0,k=j*nx;i<nx-1;i++,k++)b[k]=(b[k]-dt*(ey[k+1]-ey[k]-ex[k+nx]+ex[k]))*(1-rub*dt);
   for(let j=0;j<ny;j++)for(let i=0,k=j*nx;i<nx;i++,k++){const here=b[k];if(i<nx-1)ex[k]+=dt*(here-(j?b[k-nx]:0));if(j<ny-1)ey[k]-=dt*(here-(i?b[k-1]:0))}
   this.time+=dt
  }
  run(steps){for(let i=0;i<steps;i++)this.step();return this}
  /** How much comes out through a ring: all that the wheels on the links that cross it are wound */
  through(x,y,r){const {nx,ny,ex,ey}=this,inn=(i,j)=>(i-x)**2+(j-y)**2<r*r;let sum=0;for(let j=max(0,floor(y-r)-1);j<=min(ny-1,y+r+1);j++)for(let i=max(0,floor(x-r)-1);i<=min(nx-1,x+r+1);i++){const a=inn(i,j);if(i<nx-1&&a!==inn(i+1,j))sum+=(a?1:-1)*ex[j*nx+i];if(j<ny-1&&a!==inn(i,j+1))sum+=(a?1:-1)*ey[j*nx+i]}return sum}
  /** The field at a place, and how fast the wheels turn there */
  at(x,y){const {nx,ny,ex,ey,b}=this,i=min(nx-2,max(1,Math.round(x))),j=min(ny-2,max(1,Math.round(y))),k=j*nx+i;return [(ex[k]+ex[k-1])/2,(ey[k]+ey[k-nx])/2,(b[k]+b[k-1]+b[k-nx]+b[k-nx-1])/4]}
 }
 return {Still,Flat,PM,ALPHA}
})();
