/** A charge that holds a wave: the pairs and wheels of hedgehog_world.js, and in their middle a wave of pairs that turn together, by the same rules as both.py.
 * On each corner of the grid the wave is four numbers, s, that count how far pairs have turned: after one whole turn they have changed sign, and only after two are they as they were. v is how fast they change. The wheels turn s as well, by half of what they turn a pair.
 * The wave costs energy where pairs agree, so it stays where they don't. */
export const BothWorld=(()=>{
 const {sqrt,cos,sin,hypot,floor,min,max,PI}=Math;
 class World extends HedgehogWorld.World{
  constructor({hold=1.5,...rest}={}){super(rest);this.hold=hold;this.s=new Float32Array(4*this.sites);this.v=new Float32Array(4*this.sites);this.q=new Float32Array(4*this.sites);this.magnet=null;this.aside=0}
  /** Put in what both.py found. `state` holds, for each height z and each distance -1, 0, 1 ... from the axis, what a place there is like, seen by someone who has walked round the axis to it. */
  load(state){
   const {p,w,u,e,s,v,has,sites,size,half}=this,{wide,rows}=state,at=(k,row,r,o)=>{const l=min(wide-4,floor(r)),f=r-l,a=rows[k].at,g=rows[k].v,n=o.length,A=-f*(f-1)*(f-2)/6*a,B=(f*f-1)*(f-2)/2*a,C=-f*(f+1)*(f-2)/2*a,D=f*(f*f-1)/6*a;for(let c=0;c<n;c++){const i=(row*wide+l)*n+c;o[c]=A*g[i]+B*g[i+n]+C*g[i+2*n]+D*g[i+3*n]}return o};
   const P=[0,0,0],W=[0,0,0],S=[0,0,0,0],V=[0,0,0,0],A=[0,0,0],B=[0,0,0],E=[0,0,0],F=[0,0,0];
   for(let i=0;i<sites;i++){
    const [x,y,z]=this.place(i),row=z+half[2],r=hypot(x,y),c=r>1e-9?x/r:1,d=r>1e-9?y/r:0;
    at("p",row,r,P);at("w",row,r,W);at("s",row,r,S);at("v",row,r,V);const spin=(a,o,t)=>{t[o]=c*a[0]-d*a[1];t[o+1]=d*a[0]+c*a[1];t[o+2]=a[2]};
    spin(P,3*i,p);spin(W,3*i,w);for(const [a,t] of [[S,s],[V,v]]){t[4*i]=a[0];t[4*i+1]=c*a[1]-d*a[2];t[4*i+2]=d*a[1]+c*a[2];t[4*i+3]=a[3]}
    for(let a=0;a<3;a++){
     const l=12*i+4*a,n=9*i+3*a;if(!(has[i]>>a&1)){u[l]=1;u[l+1]=u[l+2]=u[l+3]=0;e[n]=e[n+1]=e[n+2]=0;continue}
     const X=x+(a===0?.5:0),Y=y+(a===1?.5:0),R=hypot(X,Y),C=R>1e-9?X/R:1,D=R>1e-9?Y/R:0,t=[0,0,0],k=[0,0,0];
     if(a===2){at("Az",row,R,A);at("Ez",row,R,E);for(let j=0;j<3;j++){t[j]=A[j];k[j]=E[j]}}
     else{at("Ar",row,R,A);at("Af",row,R,B);at("Er",row,R,E);at("Ef",row,R,F);const [f,g]=a?[D,C]:[C,-D];for(let j=0;j<3;j++){t[j]=f*A[j]+g*B[j];k[j]=f*E[j]+g*F[j]}}
     const tx=C*t[0]-D*t[1],ty=D*t[0]+C*t[1],tz=t[2],h=hypot(tx,ty,tz)/2,q=h>1e-9?sin(h)/h/2:.5;u[l]=cos(h);u[l+1]=q*tx;u[l+2]=q*ty;u[l+3]=q*tz;
     // How fast it turns was worked out halfway along the edge. The wheel keeps it as it looks from the first end.
     const f=h>1e-9?-sin(h/2)/h/2:-.25,w0=cos(h/2),a1=f*tx,a2=f*ty,a3=f*tz,x0=C*k[0]-D*k[1],y0=D*k[0]+C*k[1],z0=k[2],g1=2*(a2*z0-a3*y0),g2=2*(a3*x0-a1*z0),g3=2*(a1*y0-a2*x0);
     e[n]=x0+w0*g1+a2*g3-a3*g2;e[n+1]=y0+w0*g2+a3*g1-a1*g3;e[n+2]=z0+w0*g3+a1*g2-a2*g1
    }
   }
   this.time=0;this.count=0;this.slid=[0,0,0];this.charges=[{q:1,x:[0,0,0],v:[0,0,0]}];this.magnet=state.magnet;this.aside=state.off??0;this.beyond();return this
  }
  /** What the wave does to the pairs and wheels, and they to it. The solver of the pairs calls this in each step. */
  others(f,g){
   const {s,v,q,u,p,off,has,sites,dt,damp}=this,m2=this.m**2,K=this.hold**2;
   for(let i=0;i<sites;i++){const o=3*i,t=4*i,l=K*(p[o]*p[o]+p[o+1]*p[o+1]+p[o+2]*p[o+2]),k=K/m2*(s[t]*s[t]+s[t+1]*s[t+1]+s[t+2]*s[t+2]+s[t+3]*s[t+3]);for(let c=0;c<4;c++)q[t+c]=-l*s[t+c];for(let c=0;c<3;c++)g[o+c]-=k*p[o+c]}
   for(let i=0;i<sites;i++){
    const t=4*i,a=s[t],b=s[t+1],c=s[t+2],d=s[t+3];
    for(let k=0;k<3;k++){
     if(!(has[i]>>k&1))continue;const j=4*(i+off[k]),l=12*i+4*k,U=u[l],A=-u[l+1],B=-u[l+2],C=-u[l+3],a1=s[j],b1=s[j+1],c1=s[j+2],d1=s[j+3];
     // The next one as it looks through the wheel
     const x0=U*a1-A*b1-B*c1-C*d1,x1=U*b1+A*a1+B*d1-C*c1,x2=U*c1+B*a1+C*b1-A*d1,x3=U*d1+C*a1+A*c1-B*b1,y0=x0-a,y1=x1-b,y2=x2-c,y3=x3-d;
     q[t]+=y0;q[t+1]+=y1;q[t+2]+=y2;q[t+3]+=y3;
     q[j]-=U*y0+A*y1+B*y2+C*y3;q[j+1]-=U*y1-A*y0-B*y3+C*y2;q[j+2]-=U*y2-B*y0-C*y1+A*y3;q[j+3]-=U*y3-C*y0-A*y2+B*y1;
     const n=9*i+3*k;f[n]-=(b*x0-a*x1-c*x3+d*x2)/2;f[n+1]-=(c*x0-a*x2-d*x1+b*x3)/2;f[n+2]-=(d*x0-a*x3-b*x2+c*x1)/2
    }
   }
   const slow=1/(1+dt*this.drag);for(let i=0;i<sites;i++){const k=slow/(1+dt*damp[i]);for(let t=4*i;t<4*i+4;t++){v[t]=(v[t]+dt*q[t])*k;s[t]+=dt*v[t]}}
  }
  /** Where the electric field seems to come from, for someone far away. With a weak charge that is off along the spin. */
  source(c){const {aside}=this;if(!aside)return c.x;const j=this.spin(),l=hypot(...j)||1;return c.x.map((v,a)=>v+aside*j[a]/l)}
  /** The edges feel the field of the charge, from where it seems to come, and also that of the magnet in the middle */
  beyond(){
   const one=this.aside&&this.charges?.[0];if(one){const was=one.x;one.x=this.source(one);super.beyond();one.x=was}else super.beyond();if(!this.magnet||!this.charges?.length)return;const {rim,wind,magnet:d}=this,c=this.charges[0].x;
   for(let k=0;k<rim.length;k++){const at=this.place(rim[k]);for(let a=0;a<3;a++){const y=[at[0]-c[0],at[1]-c[1],at[2]-c[2]];y[a]+=.5;const r2=y[0]*y[0]+y[1]*y[1]+y[2]*y[2],n=(d[0]*y[0]+d[1]*y[1]+d[2]*y[2])/r2;wind[3*k+a]+=(3*n*y[a]-d[a])/r2**1.5/4/PI}}
  }
  /** See where the middle of the charge is now: where the pairs agree least. A strong wave keeps them from agreeing in a wide space, so the solver for charges alone wouldn't find it. If it has slid off by most of a step, move the grid along with it. */
  follow(dt){
   if(!this.charges.length)return;const {p,sites,size}=this,[c]=this.charges;let t=0;const o=[0,0,0];for(let i=0;i<sites;i++){const l=1-p[3*i]**2-p[3*i+1]**2-p[3*i+2]**2,q=l>0?l*l:0;if(q<1e-4)continue;const x=this.place(i);t+=q;for(let a=0;a<3;a++)o[a]+=q*x[a]}
   const k=min(1,dt/4);for(let a=0;a<3;a++){o[a]/=t;c.v[a]+=k*((o[a]-c.x[a])/dt-c.v[a]);if(Math.abs(o[a])>.7){const d=o[a]>0?1:-1;this.slide(a,d);o[a]-=d;this.slid[a]+=d}}c.x=o
  }
  /** Move everything one step along a, the other way from d. What comes in at the edge is what was there before. */
  slide(a,d){
   const {off,size,sites}=this,n=size[a],one=off[a],move=(f,c)=>{const w=f.slice();for(let i=0;i<sites;i++){const k=((i/one)|0)%n,j=i+one*(max(0,min(n-1,k+d))-k);for(let b=0;b<c;b++)f[c*i+b]=w[c*j+b]}};
   for(const [f,c] of [[this.p,3],[this.w,3],[this.s,4],[this.v,4]])move(f,c);
   for(const [f,c] of [[this.u,4],[this.e,3]]){const w=f.slice();for(let i=0;i<sites;i++){const k=((i/one)|0)%n;for(let b=0;b<3;b++){if(b===a&&k===n-1)continue;const j=i+one*(max(0,min(b===a?n-2:n-1,k+d))-k);for(let h=0;h<c;h++)f[c*(3*i+b)+h]=w[c*(3*j+b)+h]}}}
   this.seen.fill(-1)
  }
  /** The spin, along x, y and z. The rules keep it as it is. */
  spin(){const {s,v,sites}=this,o=[0,0,0];for(let t=0;t<4*sites;t+=4){const a=s[t],b=s[t+1],c=s[t+2],d=s[t+3],A=v[t],B=v[t+1],C=v[t+2],D=v[t+3];o[0]+=a*B-b*A-c*D+d*C;o[1]+=a*C-c*A-d*B+b*D;o[2]+=a*D-d*A-b*C+c*B}return o.map(x=>x/2)}
  /** Which way the energy runs at each place, and how much of it: three numbers for each site. In one unit of time as much energy crosses a square. */
  flows(){
   const {u,e,p,w,s,v,off,has,sites}=this,m2=this.m**2,out=this.runs??=new Float32Array(3*sites),E=this.near??=new Float32Array(9*sites),B=this.round??=new Float32Array(9*sites),N=this.often??=new Uint8Array(3*sites),t=[0,0,0],k=[0,0,0],f=[0,0,0];out.fill(0);E.fill(0);B.fill(0);N.fill(0);
   // Turn a vector the way that a wheel does, or back
   const through=(l,way,a,o)=>{const U=u[l],A=way*u[l+1],C=way*u[l+2],D=way*u[l+3],x=a[0],y=a[1],z=a[2],X=2*(C*z-D*y),Y=2*(D*x-A*z),Z=2*(A*y-C*x);o[0]=x+U*X+C*Z-D*Y;o[1]=y+U*Y+D*X-A*Z;o[2]=z+U*Z+A*Y-C*X};
   for(let i=0;i<sites;i++)for(let a=0;a<3;a++){
    if(!(has[i]>>a&1))continue;const j=i+off[a],l=12*i+4*a,o=3*i,q=3*j,n=9*i+3*a;
    k[0]=p[q];k[1]=p[q+1];k[2]=p[q+2];through(l,-1,k,t);out[o+a]-=m2/2*(w[o]*(t[0]-p[o])+w[o+1]*(t[1]-p[o+1])+w[o+2]*(t[2]-p[o+2]));
    k[0]=p[o];k[1]=p[o+1];k[2]=p[o+2];through(l,1,k,t);out[q+a]-=m2/2*(w[q]*(p[q]-t[0])+w[q+1]*(p[q+1]-t[1])+w[q+2]*(p[q+2]-t[2]));
    const U=u[l],A=u[l+1],C=u[l+2],D=u[l+3],g=4*i,h=4*j,a0=s[g],a1=s[g+1],a2=s[g+2],a3=s[g+3],b0=s[h],b1=s[h+1],b2=s[h+2],b3=s[h+3];
    out[o+a]-=(v[g]*(U*b0+A*b1+C*b2+D*b3-a0)+v[g+1]*(U*b1-A*b0-C*b3+D*b2-a1)+v[g+2]*(U*b2-C*b0-D*b1+A*b3-a2)+v[g+3]*(U*b3-D*b0-A*b2+C*b1-a3))/2;
    out[q+a]-=(v[h]*(b0-(U*a0-A*a1-C*a2-D*a3))+v[h+1]*(b1-(U*a1+A*a0+C*a3-D*a2))+v[h+2]*(b2-(U*a2+C*a0+D*a1-A*a3))+v[h+3]*(b3-(U*a3+D*a0+A*a2-C*a1)))/2;
    k[0]=-e[n];k[1]=-e[n+1];k[2]=-e[n+2];through(l,1,k,t);for(let c=0;c<3;c++){E[n+c]+=k[c]/2;E[9*j+3*a+c]+=t[c]/2}
   }
   // What is left of the turns round each square, brought to its four corners
   const add=(i,c,a)=>{for(let j=0;j<3;j++)B[9*i+3*c+j]+=a[j];N[3*i+c]++};
   for(let i=0;i<sites;i++)for(let c=0;c<3;c++){
    const a=(c+1)%3,b=(c+2)%3;if(!(has[i]>>a&1)||!(has[i]>>b&1))continue;
    const l=12*i+4*a,g=12*(i+off[a])+4*b,q=12*i+4*b,r=12*(i+off[b])+4*a,a0=u[l],a1=-u[l+1],a2=-u[l+2],a3=-u[l+3],b0=u[g],b1=-u[g+1],b2=-u[g+2],b3=-u[g+3],c0=u[q],c1=-u[q+1],c2=-u[q+2],c3=-u[q+3],d0=u[r],d1=-u[r+1],d2=-u[r+2],d3=-u[r+3];
    const s0=a0*b0-a1*b1-a2*b2-a3*b3,s1=a0*b1+a1*b0+a2*b3-a3*b2,s2=a0*b2+a2*b0+a3*b1-a1*b3,s3=a0*b3+a3*b0+a1*b2-a2*b1,t0=c0*d0-c1*d1-c2*d2-c3*d3,t1=c0*d1+c1*d0+c2*d3-c3*d2,t2=c0*d2+c2*d0+c3*d1-c1*d3,t3=c0*d3+c3*d0+c1*d2-c2*d1;
    f[0]=2*(t0*s1-s0*t1-s2*t3+s3*t2);f[1]=2*(t0*s2-s0*t2-s3*t1+s1*t3);f[2]=2*(t0*s3-s0*t3-s1*t2+s2*t1);add(i,c,f);through(q,1,f,t);add(i+off[b],c,t);through(l,1,f,t);add(i+off[a],c,t);through(g,1,t,k);add(i+off[a]+off[b],c,k)
   }
   for(let i=0;i<sites;i++)for(let a=0;a<3;a++){const b=(a+1)%3,c=(a+2)%3,o=9*i;let g=0;for(let j=0;j<3;j++)g+=E[o+3*c+j]*B[o+3*b+j]/(N[3*i+b]||1)-E[o+3*b+j]*B[o+3*c+j]/(N[3*i+c]||1);out[3*i+a]+=g}
   return out
  }
  /** The spin about the upright line through its middle once more, from how much energy runs round it. It should be the same. */
  around(f=this.flows()){const {sites,size:[,ny,nz],half}=this,[X,Y]=this.charges[0]?.x??[0,0];let t=0;for(let i=0;i<sites;i++){const y=((i-i%nz)/nz)%ny-half[1]-Y,x=((i-i%(ny*nz))/(ny*nz))-half[0]-X;t+=x*f[3*i+1]-y*f[3*i]}return t}
  /** The magnetic field at any place, from how the wheels round it turn */
  magnetism(x,out=[0,0,0]){
   const {size,half,off}=this;
   for(let c=0;c<3;c++){
    let i=0;const f=[0,0,0];for(let a=0;a<3;a++){const g=x[a]+half[a]-(a===c?.5:0),l=max(0,min(size[a]-(a===c?3:2),floor(g)));f[a]=max(0,min(1,g-l));i+=l*off[a]}
    let t=0;for(let k=0;k<8;k++){const g=(k&1?f[0]:1-f[0])*(k&2?f[1]:1-f[1])*(k&4?f[2]:1-f[2]);if(g)t+=g*this.turning(i+(k&1?off[0]:0)+(k&2?off[1]:0)+(k&4?off[2]:0),c)}out[c]=t
   }return out
  }
  /** Which way the pairs at a site point, as the wave there would see it: that turns steadily. `ahead` looks on by a part of a step. */
  pointing(i,ahead=0,out=[0,0,0]){
   const {s,v,p,w}=this,t=4*i,o=3*i,h=ahead,a=s[t]+h*v[t],b=-s[t+1]-h*v[t+1],c=-s[t+2]-h*v[t+2],d=-s[t+3]-h*v[t+3],x=p[o]+h*w[o],y=p[o+1]+h*w[o+1],z=p[o+2]+h*w[o+2],X=2*(c*z-d*y),Y=2*(d*x-b*z),Z=2*(b*y-c*x),q=a*a+b*b+c*c+d*d,e=q*x+a*X+c*Z-d*Y,f=q*y+a*Y+d*X-b*Z,g=q*z+a*Z+b*Y-c*X,l=hypot(e,f,g)||1;out[0]=e/l;out[1]=f/l;out[2]=g/l;return out
  }
  /** Take the charge away and leave the wave: all pairs point up, and the wheels stand still */
  bare(){const {p,w,u,e}=this;p.fill(0);w.fill(0);u.fill(0);e.fill(0);for(let i=0;i<this.sites;i++){p[3*i+2]=1;for(let a=0;a<3;a++)u[12*i+4*a]=1}this.charges=[];this.magnet=null;this.beyond();return this}
  /** Jolt the wave at random, everywhere by about this part of itself */
  jolt(much,seed=1){const {s,sites}=this;let k=seed*48271%2147483647;const roll=()=>{k=k*16807%2147483647;return k/2147483647};for(let i=0;i<9;i++)roll();for(let i=0;i<sites;i++){const q=much*sqrt(this.much(i));for(let c=0;c<4;c++)s[4*i+c]+=q*sqrt(-2*Math.log(1-roll()))*cos(2*PI*roll())}return this}
  /** All of the energy, with that of the wave */
  energy(){
   const {s,v,u,p,sites,has,off,hold}=this;let t=super.energy();
   for(let i=0;i<sites;i++){
    const a=4*i;for(let c=0;c<4;c++)t+=v[a+c]**2/2;t+=hold*hold/2*(p[3*i]**2+p[3*i+1]**2+p[3*i+2]**2)*this.much(i);
    for(let k=0;k<3;k++){
     if(!(has[i]>>k&1))continue;const j=4*(i+off[k]),l=12*i+4*k,U=u[l],A=-u[l+1],B=-u[l+2],C=-u[l+3],x=s[j],y=s[j+1],z=s[j+2],q=s[j+3];
     t+=((U*x-A*y-B*z-C*q-s[a])**2+(U*y+A*x+B*q-C*z-s[a+1])**2+(U*z+B*x+C*y-A*q-s[a+2])**2+(U*q+C*x+A*z-B*y-s[a+3])**2)/2
    }
   }return t
  }
  /** How far from the middle the pairs begin to agree again */
  core(){const {p,sites}=this;let n=0;for(let i=0;i<sites;i++)if(p[3*i]**2+p[3*i+1]**2+p[3*i+2]**2<.25)++n;return Math.cbrt(3*n/4/PI)}
  /** How wide the wave is: how far it is from its own middle on average */
  wide(){const {sites}=this,c=[0,0,0];let t=0,r=0;for(let i=0;i<sites;i++){const q=this.much(i);if(q<1e-9)continue;const x=this.place(i);t+=q;for(let a=0;a<3;a++)c[a]+=q*x[a]}for(let i=0;i<sites;i++){const q=this.much(i);if(q<1e-9)continue;const x=this.place(i);r+=q*hypot(x[0]-c[0]/t,x[1]-c[1]/t,x[2]-c[2]/t)}return r/t}
  /** How much of the wave is at a site */
  much(i){const {s}=this,t=4*i;return s[t]*s[t]+s[t+1]*s[t+1]+s[t+2]*s[t+2]+s[t+3]*s[t+3]}
 }
 return {World}
})();
