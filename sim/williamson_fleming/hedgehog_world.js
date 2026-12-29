/** Pairs in real space with a wheel between each two neighbours, by the same rules as hedgehog.py. A charge is a place that the pairs all round it point away from (a plus) or towards (a minus).
 * On each corner of a grid stands an average over many pairs, p: its direction is the way that they point, and its length says how well they agree. On each edge there is a wheel u, a turn in space kept as a quaternion. e is how fast a wheel turns, and w how fast the pairs do.
 * A grid step is 1 and light speed is 1. The middle of a charge is about 1/m wide. */
export const HedgehogWorld=(()=>{
 const {sin,cos,sqrt,exp,tanh,hypot,atan2,min,max,abs,round,PI}=Math,RIM=6,TAU=2*PI;
 /** How much of the sky a square takes up as seen from 0, in steradians. That is the flux through it of a charge there. The corners are (x, y, z), then along one, two, and back. */
 const three=(ax,ay,az,bx,by,bz,cx,cy,cz)=>{const a=sqrt(ax*ax+ay*ay+az*az)+1e-12,b=sqrt(bx*bx+by*by+bz*bz)+1e-12,c=sqrt(cx*cx+cy*cy+cz*cz)+1e-12;return 2*atan2(ax*(by*cz-bz*cy)+ay*(bz*cx-bx*cz)+az*(bx*cy-by*cx),a*b*c+(ax*bx+ay*by+az*bz)*c+(bx*cx+by*cy+bz*cz)*a+(cx*ax+cy*ay+cz*az)*b)};
 const stretch=(d,v)=>{const v2=v[0]*v[0]+v[1]*v[1]+v[2]*v[2];if(v2<1e-10)return d;const g=1/sqrt(1-min(v2,.96)),k=(g-1)/v2*(d[0]*v[0]+d[1]*v[1]+d[2]*v[2]);return [d[0]+k*v[0],d[1]+k*v[1],d[2]+k*v[2]]};
 /** The electric field at x of charges that go along steadily */
 const electric=(x,charges)=>{const out=[0,0,0];for(const c of charges){const d=[x[0]-c.x[0],x[1]-c.x[1],x[2]-c.x[2]],r=stretch(d,c.v),v2=min(.96,c.v[0]**2+c.v[1]**2+c.v[2]**2),k=c.q/sqrt(1-v2)/(r[0]**2+r[1]**2+r[2]**2+.25)**1.5;for(let a=0;a<3;a++)out[a]+=k*d[a]}return out};
 const magnetic=(x,charges)=>{const out=[0,0,0];for(const c of charges){const e=electric(x,[c]),v=c.v;out[0]+=v[1]*e[2]-v[2]*e[1];out[1]+=v[2]*e[0]-v[0]*e[2];out[2]+=v[0]*e[1]-v[1]*e[0]}return out};
 const dice=seed=>()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296};
 class World{
  /** `hands` are places where something keeps the pairs from agreeing, so that a charge stays there. `drag` slows everything, to let it settle. Without `wheels` every pair simply wants to point as its neighbours do. */
  constructor({size=[40,28,28],m=.5,h=m,dt=.35,wheels=true}={}){
   const [nx,ny,nz]=size,n=nx*ny*nz;Object.assign(this,{size,m,h,dt,wheels,sites:n,time:0,count:0,owed:0,drag:0,hands:[],charges:[],gone:[],off:[ny*nz,nz,1]});
   for(const [k,c] of [["u",12],["e",9],["f",9],["p",3],["w",3],["g",3]])this[k]=new Float32Array(n*c);
   for(let i=0;i<n;i++){this.p[3*i+2]=1;for(let a=0;a<3;a++)this.u[12*i+4*a]=1}
   this.half=size.map(k=>(k-1)/2);this.damp=new Float32Array(n);this.has=new Uint8Array(n);this.flow=new Float32Array(3*n);this.seen=new Int32Array(3*n).fill(-1);const rim=[];
   for(let i=0,x=0;x<nx;x++)for(let y=0;y<ny;y++)for(let z=0;z<nz;z++,i++){const near=min(x,y,z,nx-1-x,ny-1-y,nz-1-z),f=max(0,min(1,1-near/RIM))**2;this.damp[i]=.5*f;this.has[i]=(x<nx-1?1:0)|(y<ny-1?2:0)|(z<nz-1?4:0);if(f>0)rim.push(i)}
   this.rim=Int32Array.from(rim);this.wind=new Float32Array(3*rim.length);
   // The squares that stick out: which edge each would push on, and its corner
   this.out=[];for(let a=0;a<3;a++)for(let b=0;b<3;b++){if(a===b)continue;const c=3-a-b;for(const side of [0,1])for(let k=0;k<size[a]-1;k++)for(let l=0;l<size[c];l++){const at=[0,0,0];at[a]=k;at[c]=l;at[b]=side?size[b]-1:0;this.out.push([(at[0]*ny+at[1])*nz+at[2],a,b,side,...at])}}
   this.push=new Float32Array(this.out.length);this.beyond()
  }
  place(i){const [,ny,nz]=this.size,z=i%nz,y=(i-z)/nz%ny,x=((i-z)/nz-y)/ny;return [x-this.half[0],y-this.half[1],z-this.half[2]]}
  /** Put in charges {q, x: [x, y, z]}. To begin with all pairs point the same way, and the wheels do the rest. */
  fill(charges,seed=1){
   this.charges=charges.map(c=>({q:c.q,x:[...c.x],v:[0,0,0]}));this.gone=[];this.time=0;const {u,e,p,w,m,sites}=this,k=hypot(.0123,.0317,1),up=[.0123/k,.0317/k,1/k],roll=dice(seed);u.fill(0);e.fill(0);p.fill(0);w.fill(0);this.seen.fill(-1);
   for(let i=0;i<sites;i++){
    const at=this.place(i);let agree=1;const angle=[0,0,0];
    for(const c of this.charges){const d=[at[0]-c.x[0],at[1]-c.x[1],at[2]-c.x[2]],r=hypot(...d);agree*=tanh(.8*m*r);for(let a=0;a<3;a++){const b=[...d];b[a]++;angle[a]+=c.q*three(...d,...b,...up)}}
    p[3*i+2]=agree;for(let a=0;a<3;a++){const there=this.has[i]>>a&1;u[12*i+4*a]=there?cos(angle[a]/2):1;u[12*i+4*a+3]=there?sin(angle[a]/2):0;if(there)for(let j=0;j<3;j++)e[9*i+3*a+j]=.04*(roll()-.5)*(1-agree)}
   }this.beyond();return this
  }
  /** For pairs without wheels: a plus and a minus on the x axis, with the pairs pointing away from one and towards the other */
  fan(apart){
   const {p,sites,m}=this;for(let i=0;i<sites;i++){const [x,y,z]=this.place(i),r=hypot(y,z)+1e-9,t=atan2(r,x+apart/2)-atan2(r,x-apart/2),k=-tanh(.8*m*hypot(r,x+apart/2))*tanh(.8*m*hypot(r,x-apart/2));p[3*i]=k*cos(t);p[3*i+1]=k*sin(t)*y/r;p[3*i+2]=k*sin(t)*z/r}
   this.charges=[1,-1].map(q=>({q,x:[-q*apart/2,0,0],v:[0,0,0]}));return this
  }
  /** Put in a beam of light around (x, 0, 0) that goes to the right (way 1) or left (-1), before anything else is there. `strong` is its electric field where it is strongest. That points along y, and the magnetic field along z. */
  light(strong,x,way=1,{wave=18,long=8,wide=9}={}){
   const {u,has,sites}=this,k=TAU/wave,turned=(i,s)=>{const at=this.place(i),d=at[0]+s-x;return strong/k*sin(k*d)*exp(-((d/long)**2)/2-(hypot(at[1],at[2]+.5)/wide)**4/2)};
   for(let i=0;i<sites;i++)if(has[i]&4){const l=12*i+8,a=2*atan2(u[l+3],u[l])+turned(i,0);u[l]=cos(a/2);u[l+3]=sin(a/2)}
   return this.loops((i,c,v)=>{v[0]=v[1]=0;v[2]=c===1?way*turned(i,.5):0})
  }
  /** Let the wheels round each square turn by v, all the same way round. Magnetic field lines made like that close on themselves. */
  loops(give){
   const {u,e,has,off,sites}=this,v=[0,0,0],add=(n,s,l)=>{const [x,y,z]=v;if(l<0){e[n]+=s*x;e[n+1]+=s*y;e[n+2]+=s*z;return}const U=u[l],A=u[l+1],B=u[l+2],C=u[l+3],X=2*(B*z-C*y),Y=2*(C*x-A*z),Z=2*(A*y-B*x);e[n]+=s*(x+U*X+B*Z-C*Y);e[n+1]+=s*(y+U*Y+C*X-A*Z);e[n+2]+=s*(z+U*Z+A*Y-B*X)};
   for(let i=0;i<sites;i++)for(let c=0;c<3;c++){const a=(c+1)%3,b=(c+2)%3;if(!(has[i]>>a&1)||!(has[i]>>b&1))continue;give(i,c,v);add(9*i+3*a,-1,-1);add(9*i+3*b,1,-1);add(9*(i+off[b])+3*a,1,12*i+4*b);add(9*(i+off[a])+3*b,-1,12*i+4*a)}
   return this
  }
  /** Set the wheels turning at random, a little, when there is nothing but light. The pairs turn a little too, so that no magnetic field line has an end. */
  shake(much,seed=1){
   const {p,w,sites}=this,roll=dice(seed);this.loops((i,c,v)=>{for(let a=0;a<3;a++)v[a]=much/2*sqrt(-2*Math.log(1-roll()))*cos(TAU*roll())});const d=this.ends();
   for(let o=0;o<3*sites;o+=3){const k=1/this.m**2/(p[o]**2+p[o+1]**2+p[o+2]**2);for(let a=0;a<3;a++){const b=(a+1)%3,c=(a+2)%3;w[o+a]+=k*(d[o+b]*p[o+c]-d[o+c]*p[o+b])}}return this
  }
  /** How much magnetic field begins at each place, for each way that a pair can point. The rule keeps it as it is, except at the edges. There should be none, since nothing here could make it. */
  ends(){
   const {u,e,p,w,has,off,sites}=this,m2=this.m**2,out=new Float32Array(3*sites);
   for(let i=0;i<sites;i++){
    const o=3*i;for(let a=0;a<3;a++){const b=(a+1)%3,c=(a+2)%3;out[o+a]-=m2*(p[o+b]*w[o+c]-p[o+c]*w[o+b])}
    for(let a=0;a<3;a++){if(!(has[i]>>a&1))continue;const n=9*i+3*a,l=12*i+4*a,t=3*(i+off[a]),x=e[n],y=e[n+1],z=e[n+2],U=u[l],A=u[l+1],B=u[l+2],C=u[l+3],X=2*(B*z-C*y),Y=2*(C*x-A*z),Z=2*(A*y-B*x);out[o]+=x;out[o+1]+=y;out[o+2]+=z;out[t]-=x+U*X+B*Z-C*Y;out[t+1]-=y+U*Y+C*X-A*Z;out[t+2]-=z+U*Z+A*Y-B*X}
   }return out
  }
  /** Let it come to rest. The charges are held for the first part, and stay about where they are in the rest. */
  settle(time=30,after=0){const h=this.hands;this.drag=.3;this.hands=this.charges.map(c=>[...c.x]);this.run(time);this.hands=h;if(after)this.run(after);this.drag=0;this.time=0;for(const c of this.charges)c.v=[0,0,0];return this}
  /** What the edges would feel from open space, given where the charges are and how they go */
  beyond(){
   if(!this.wheels)return;const {out,push,rim,wind,half}=this,there=[...this.charges,...this.gone];
   for(let k=0;k<out.length;k++){
    const [,a,b,side,x,y,z]=out[k];let f=0;const o=[x-half[0],y-half[1],z-half[2]];if(!side)o[b]--;
    for(const c of there){const p=[o[0]-c.x[0],o[1]-c.x[1],o[2]-c.x[2]],q=[...p];q[a]++;const r=[...q];r[b]++;const s=[...p];s[b]++;const [P,Q,R,S]=[p,q,r,s].map(d=>stretch(d,c.v));f+=c.q*(three(...P,...Q,...R)+three(...P,...R,...S))}
    push[k]=side?f:-f
   }
   const moving=there.filter(c=>hypot(...c.v)>1e-5);if(!moving.length)wind.fill(0);else for(let k=0;k<rim.length;k++){const at=this.place(rim[k]);for(let a=0;a<3;a++){const y=[...at];y[a]+=.5;wind[3*k+a]=magnetic(y,moving)[a]}}
  }
  step(){
   const {wheels,u,e,f,p,w,g,off,has,damp,sites,dt,drag,hands,h}=this,m2=this.m**2,H=h*h/2;f.fill(0);
   for(let i=0;i<sites;i++){const o=3*i,k=H*(1-p[o]*p[o]-p[o+1]*p[o+1]-p[o+2]*p[o+2]);g[o]=k*p[o];g[o+1]=k*p[o+1];g[o+2]=k*p[o+2]}
   for(const y of hands){
    const R=Math.ceil(3/this.m),[nx,ny,nz]=this.size,c=y.map((v,a)=>round(v+this.half[a]));
    for(let a=max(0,c[0]-R);a<=min(nx-1,c[0]+R);a++)for(let b=max(0,c[1]-R);b<=min(ny-1,c[1]+R);b++)for(let d=max(0,c[2]-R);d<=min(nz-1,c[2]+R);d++){const o=3*((a*ny+b)*nz+d),k=-5*H*exp(-((a-this.half[0]-y[0])**2+(b-this.half[1]-y[1])**2+(d-this.half[2]-y[2])**2)*m2/1.2);g[o]+=k*p[o];g[o+1]+=k*p[o+1];g[o+2]+=k*p[o+2]}
   }
   for(let i=0;i<sites;i++){
    const o=3*i,X=p[o],Y=p[o+1],Z=p[o+2],there=has[i];
    for(let a=0;a<3;a++){
     if(!(there>>a&1))continue;
     // What the next pair looks like through the wheel
     const j=i+off[a],t=3*j,l=12*i+4*a,U=u[l],A=u[l+1],B=u[l+2],C=u[l+3],x=p[t],y=p[t+1],z=p[t+2],tx=2*(B*z-C*y),ty=2*(C*x-A*z),tz=2*(A*y-B*x),qx=x-U*tx+B*tz-C*ty,qy=y-U*ty+C*tx-A*tz,qz=z-U*tz+A*ty-B*tx,kx=qx-X,ky=qy-Y,kz=qz-Z,sx=2*(B*kz-C*ky),sy=2*(C*kx-A*kz),sz=2*(A*ky-B*kx);
     g[o]+=kx;g[o+1]+=ky;g[o+2]+=kz;g[t]-=kx+U*sx+B*sz-C*sy;g[t+1]-=ky+U*sy+C*sx-A*sz;g[t+2]-=kz+U*sz+A*sy-B*sx;
     const n=9*i+3*a;f[n]+=m2*(Y*qz-Z*qy);f[n+1]+=m2*(Z*qx-X*qz);f[n+2]+=m2*(X*qy-Y*qx)
    }
    // What is left of the turns round each square
    if(wheels)for(let c=0;c<3;c++){
     const a=(c+1)%3,b=(c+2)%3;if(!(there>>a&1)||!(there>>b&1))continue;
     const l=12*i+4*a,k=12*(i+off[a])+4*b,q=12*i+4*b,r=12*(i+off[b])+4*a,a0=u[l],a1=u[l+1],a2=u[l+2],a3=u[l+3],b0=u[k],b1=u[k+1],b2=u[k+2],b3=u[k+3],c0=u[q],c1=u[q+1],c2=u[q+2],c3=u[q+3],d0=u[r],d1=u[r+1],d2=u[r+2],d3=u[r+3];
     const s0=a0*b0-a1*b1-a2*b2-a3*b3,s1=a0*b1+a1*b0-a2*b3+a3*b2,s2=a0*b2+a2*b0-a3*b1+a1*b3,s3=a0*b3+a3*b0-a1*b2+a2*b1,t0=c0*d0-c1*d1-c2*d2-c3*d3,t1=c0*d1+c1*d0-c2*d3+c3*d2,t2=c0*d2+c2*d0-c3*d1+c1*d3,t3=c0*d3+c3*d0-c1*d2+c2*d1;
     const x=2*(t0*s1-s0*t1+s2*t3-s3*t2),y=2*(t0*s2-s0*t2+s3*t1-s1*t3),z=2*(t0*s3-s0*t3+s1*t2-s2*t1);
     let n=9*i+3*a;f[n]-=x;f[n+1]-=y;f[n+2]-=z;n=9*i+3*b;f[n]+=x;f[n+1]+=y;f[n+2]+=z;
     let tx=2*(c2*z-c3*y),ty=2*(c3*x-c1*z),tz=2*(c1*y-c2*x);n=9*(i+off[b])+3*a;f[n]+=x+c0*tx+c2*tz-c3*ty;f[n+1]+=y+c0*ty+c3*tx-c1*tz;f[n+2]+=z+c0*tz+c1*ty-c2*tx;
     tx=2*(a2*z-a3*y);ty=2*(a3*x-a1*z);tz=2*(a1*y-a2*x);n=9*(i+off[a])+3*b;f[n]-=x+a0*tx+a2*tz-a3*ty;f[n+1]-=y+a0*ty+a3*tx-a1*tz;f[n+2]-=z+a0*tz+a1*ty-a2*tx
    }
   }
   this.others?.(f,g);
   // What the squares that stick out would add, about the way that the pairs there point
   const slow=1/(1+dt*drag);if(wheels){for(let k=0;k<this.out.length;k++){const [i,a]=this.out[k],o=3*i,n=9*i+3*a,q=this.push[k]/sqrt(p[o]*p[o]+p[o+1]*p[o+1]+p[o+2]*p[o+2]);f[n]-=q*p[o];f[n+1]-=q*p[o+1];f[n+2]-=q*p[o+2]}for(let i=0;i<9*sites;i++)e[i]=(e[i]+dt*f[i])*slow}
   if(wheels)for(let k=0;k<this.rim.length;k++){
    const i=this.rim[k],o=3*i,q=dt*damp[i],r=1/(1+q),l=1/sqrt(p[o]*p[o]+p[o+1]*p[o+1]+p[o+2]*p[o+2]);
    for(let a=0;a<3;a++){const s=q*this.wind[3*k+a]*l,n=9*i+3*a;e[n]=(e[n]+s*p[o])*r;e[n+1]=(e[n+1]+s*p[o+1])*r;e[n+2]=(e[n+2]+s*p[o+2])*r}
   }
   for(let i=0;i<sites;i++){
    const o=3*i,k=slow/(1+dt*damp[i]);for(let c=0;c<3;c++){w[o+c]=(w[o+c]+dt*g[o+c])*k;p[o+c]+=dt*w[o+c]}
    if(wheels)for(let a=0;a<3;a++){
     const n=9*i+3*a;if(!(has[i]>>a&1)){e[n]=e[n+1]=e[n+2]=0;continue}
     const x=e[n]*dt/2,y=e[n+1]*dt/2,z=e[n+2]*dt/2,q=x*x+y*y+z*z;if(q<1e-24)continue;const s=q<.01?1-q/6+q*q/120:sin(sqrt(q))/sqrt(q),c=q<.01?1-q/2+q*q/24:cos(sqrt(q)),X=s*x,Y=s*y,Z=s*z,l=12*i+4*a,a0=u[l],a1=u[l+1],a2=u[l+2],a3=u[l+3],r0=c*a0-X*a1-Y*a2-Z*a3,r1=c*a1+X*a0-Y*a3+Z*a2,r2=c*a2+Y*a0-Z*a1+X*a3,r3=c*a3+Z*a0-X*a2+Y*a1,k=1/sqrt(r0*r0+r1*r1+r2*r2+r3*r3);
     u[l]=r0*k;u[l+1]=r1*k;u[l+2]=r2*k;u[l+3]=r3*k
    }
   }
   this.time+=dt;if(++this.count%4===0){this.follow(4*dt);this.beyond()}
  }
  run(t){for(let k=round(t/this.dt);k>0;k--)this.step();return this}
  /** Go on by a time t. What is too short for a whole step is kept for the next time. */
  go(t){this.owed+=t;while(this.owed>this.dt-1e-9){this.step();this.owed-=this.dt}return this}
  /** The way a pair points, as a spinor: two complex numbers. There is one way to write it down for pairs that point up, and another for those that point down. */
  spinor(i,out){const {p}=this,o=3*i,l=max(1e-6,sqrt(p[o]*p[o]+p[o+1]*p[o+1]+p[o+2]*p[o+2])),z=sqrt((1+abs(p[o+2])/l)/2),x=p[o]/l/2/z,y=p[o+1]/l/2/z,up=p[o+2]>=0;out[0]=up?z:x;out[1]=up?0:-y;out[2]=up?x:z;out[3]=up?y:0}
  /** The angle that a wheel adds, once the turning of the pairs themselves is taken out */
  angle(i,a){
   const {u}=this,l=12*i+4*a,U=u[l],A=u[l+1],B=u[l+2],C=u[l+3],S=this._s??=[0,0,0,0],T=this._t??=[0,0,0,0];this.spinor(i,S);this.spinor(i+this.off[a],T);
   const [p,q,r,s]=T,[a0,b0,c0,d0]=S,xr=U*p-C*q+B*r-A*s,xi=U*q+C*p+A*r+B*s,yr=U*r-B*p-A*q+C*s,yi=U*s+A*p-B*q-C*r;return atan2(a0*xi-b0*xr+c0*yi-d0*yr,a0*xr+b0*xi+c0*yr+d0*yi)
  }
  /** The charge in the cube with its first corner at site i. It is always a whole number. */
  whole(i){
   const {off}=this;let sum=0;for(let c=0;c<3;c++){const a=(c+1)%3,b=(c+2)%3;for(const s of [1,0]){const o=i+s*off[c],v=this.angle(o,a)+this.angle(o+off[a],b)-this.angle(o+off[b],a)-this.angle(o,b);sum+=(s?1:-1)*(v-TAU*round(v/TAU))}}return round(sum/TAU)
  }
  outside(x){return x.some((v,a)=>abs(v)>this.half[a]-.5-.7*RIM)}
  /** Every place where there is a charge. Only cubes where the pairs hardly agree are worth a look. */
  find(){
   const {p,sites,has}=this,out=[];for(let i=0;i<sites;i++){const o=3*i;if(has[i]!==7||p[o]*p[o]+p[o+1]*p[o+1]+p[o+2]*p[o+2]>.4)continue;const q=this.whole(i);if(q)out.push({q,x:this.place(i).map(v=>v+.5)})}return out.filter(c=>!this.outside(c.x))
  }
  /** The weighted middle of where the pairs don't agree, around a place */
  middle(c){
   const [nx,ny,nz]=this.size,{half,p,m}=this,R=Math.ceil(3/m),b=c.map((v,a)=>round(v+half[a])),s=[0,0,0];let t=0;
   for(let x=max(0,b[0]-R);x<=min(nx-1,b[0]+R);x++)for(let y=max(0,b[1]-R);y<=min(ny-1,b[1]+R);y++)for(let z=max(0,b[2]-R);z<=min(nz-1,b[2]+R);z++){const o=3*((x*ny+y)*nz+z),X=x-half[0],Y=y-half[1],Z=z-half[2],k=max(0,1-p[o]**2-p[o+1]**2-p[o+2]**2)**2*exp(-((X-c[0])**2+(Y-c[1])**2+(Z-c[2])**2)*m*m/1.5);t+=k;s[0]+=k*X;s[1]+=k*Y;s[2]+=k*Z}
   return s.map(v=>v/t)
  }
  /** See where the charges are now and how fast they go. One that has left through an edge goes on steadily, as far as the edges know. */
  follow(dt){
   const fresh=this.find(),keep=[];for(const c of this.gone)c.x=c.x.map((v,a)=>v+c.v[a]*dt);
   for(const c of this.charges){
    let best=-1,d=3*dt+3;fresh.forEach((t,i)=>{const r=hypot(...t.x.map((v,a)=>v-c.x[a]));if(t.q===c.q&&r<d){d=r;best=i}});
    if(best>=0){const [t]=fresh.splice(best,1),at=this.middle(t.x),k=min(1,dt/4);let v=c.v.map((o,a)=>o+k*((at[a]-c.x[a])/dt-o));const s=hypot(...v);if(s>.97)v=v.map(o=>o*.97/s);c.x=at;c.v=v;keep.push(c);continue}
    c.x=c.x.map((v,a)=>v+c.v[a]*dt);if(this.outside(c.x))this.gone.push(c)
   }
   this.charges=[...keep,...fresh.map(t=>({...t,v:[0,0,0]}))]
  }
  /** The electric field through a square: what is left of the turns round it, about the way the pairs point */
  through(i,c){
   const {u,p,off}=this,a=(c+1)%3,b=(c+2)%3,l=12*i+4*a,k=12*(i+off[a])+4*b,q=12*i+4*b,r=12*(i+off[b])+4*a,o=3*i,X=p[o],Y=p[o+1],Z=p[o+2],a0=u[l],a1=u[l+1],a2=u[l+2],a3=u[l+3],b0=u[k],b1=u[k+1],b2=u[k+2],b3=u[k+3],c0=u[q],c1=u[q+1],c2=u[q+2],c3=u[q+3],d0=u[r],d1=u[r+1],d2=u[r+2],d3=u[r+3];
   const s0=a0*b0-a1*b1-a2*b2-a3*b3,s1=a0*b1+a1*b0-a2*b3+a3*b2,s2=a0*b2+a2*b0-a3*b1+a1*b3,s3=a0*b3+a3*b0-a1*b2+a2*b1,t0=c0*d0-c1*d1-c2*d2-c3*d3,t1=c0*d1+c1*d0-c2*d3+c3*d2,t2=c0*d2+c2*d0-c3*d1+c1*d3,t3=c0*d3+c3*d0-c1*d2+c2*d1;
   return 2*((t0*s1-s0*t1+s2*t3-s3*t2)*X+(t0*s2-s0*t2+s3*t1-s1*t3)*Y+(t0*s3-s0*t3+s1*t2-s2*t1)*Z)/max(1e-6,sqrt(X*X+Y*Y+Z*Z))
  }
  /** The electric field at any place, from the squares around it */
  field(x,out=[0,0,0]){
   const {size,half,off,flow,seen,count}=this;
   for(let c=0;c<3;c++){
    let i=0,ok=true;const f=[0,0,0];for(let a=0;a<3;a++){const v=x[a]+half[a]-(a===c?0:.5),l=max(0,min(size[a]-(a===c?2:3),Math.floor(v)));f[a]=max(0,min(1,v-l));i+=l*off[a]}
    let s=0;for(let k=0;k<8;k++){const w=(k&1?f[0]:1-f[0])*(k&2?f[1]:1-f[1])*(k&4?f[2]:1-f[2]);if(!w)continue;const j=i+(k&1?off[0]:0)+(k&2?off[1]:0)+(k&4?off[2]:0),n=3*j+c;if(seen[n]!==count){seen[n]=count;flow[n]=this.through(j,c)}s+=w*flow[n]}out[c]=s
   }return out
  }
  /** How fast the wheel on an edge turns about the way that the pairs point: the magnetic field along it */
  turning(i,a){const {e,p}=this,o=3*i,n=9*i+3*a;return (e[n]*p[o]+e[n+1]*p[o+1]+e[n+2]*p[o+2])/max(1e-6,hypot(p[o],p[o+1],p[o+2]))}
  energy(){
   const {u,e,p,w,sites,has,off,h}=this,m2=this.m**2;let s=0;const t=[0,0,0];
   for(let i=0;i<sites;i++){
    const o=3*i,l=p[o]**2+p[o+1]**2+p[o+2]**2;s+=m2*((w[o]**2+w[o+1]**2+w[o+2]**2)/2+h*h/8*(l-1)**2);for(let k=0;k<9;k++)s+=e[9*i+k]**2/2;
    for(let a=0;a<3;a++){
     if(!(has[i]>>a&1))continue;const k=12*i+4*a,U=u[k],A=u[k+1],B=u[k+2],C=u[k+3],j=3*(i+off[a]),x=p[j],y=p[j+1],z=p[j+2],tx=2*(B*z-C*y),ty=2*(C*x-A*z),tz=2*(A*y-B*x);t[0]=x-U*tx+B*tz-C*ty-p[o];t[1]=y-U*ty+C*tx-A*tz-p[o+1];t[2]=z-U*tz+A*ty-B*tx-p[o+2];s+=m2*(t[0]**2+t[1]**2+t[2]**2)/2;
     const b=(a+1)%3;if(!(has[i]>>b&1))continue;const g=(i,a)=>u.subarray(12*i+4*a,12*i+4*a+4),q=(a,b)=>[a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3],a[0]*b[1]+a[1]*b[0]-a[2]*b[3]+a[3]*b[2],a[0]*b[2]+a[2]*b[0]-a[3]*b[1]+a[1]*b[3],a[0]*b[3]+a[3]*b[0]-a[1]*b[2]+a[2]*b[1]],r=q(g(i,a),g(i+off[a],b)),c=q(g(i,b),g(i+off[b],a));const d=r[0]*c[0]+r[1]*c[1]+r[2]*c[2]+r[3]*c[3],v=q(r,[c[0],-c[1],-c[2],-c[3]]);s+=4*(v[1]*v[1]+v[2]*v[2]+v[3]*v[3])/max(1e-6,1+d)
    }
   }return s
  }
 }
 return {World,electric,magnetic,TAU}
})();
