/** Knots in pairs that hold on to their neighbours, by the same rules as nuclei.py. Each pair has four numbers: the cosine of half the angle that it is turned by, and its sine times the line that it is turned about.
 * The field matters only where neighbours differ, so we work it out only there: `core` are the places from which we do, and `by` those and their neighbours. `mind` finds them again every few steps. */
export const NucleiWorld=(()=>{
 const {sin,cos,sqrt,exp,hypot,atan,min,max,abs,round,PI}=Math,UNIT=12*PI*PI,STEP=.5,LEAST=.02,STIFF=1,B7=7/sqrt(5),S3=sqrt(3);
 // Which way round the pairs are turned in each direction from the middle: one number over another, each a sum of [real, imaginary, power]
 const MAPS={1:[[[1,0,1]],[[1,0,0]]],2:[[[1,0,2]],[[1,0,0]]],3:[[[1,0,3],[0,-S3,1]],[[0,S3,2],[-1,0,0]]],4:[[[1,0,4],[0,2*S3,2],[1,0,0]],[[1,0,4],[0,-2*S3,2],[1,0,0]]],5:[[[1,0,5],[3.94,0,3],[3.07,0,1]],[[3.07,0,4],[-3.94,0,2],[1,0,0]]],6:[[[1,0,4],[0,.16,0]],[[0,.16,6],[1,0,2]]],7:[[[B7,0,6],[-7,0,4],[-B7,0,2],[-1,0,0]],[[1,0,7],[B7,0,5],[7,0,3],[-B7,0,1]]],8:[[[1,0,6],[-.14,0,0]],[[.14,0,8],[1,0,2]]]};
 const sum=(q,x,y)=>{const most=q.reduce((m,t)=>max(m,t[2]),0),pow=[[1,0]];for(let i=1;i<=most;i++){const [a,b]=pow[i-1];pow.push([a*x-b*y,a*y+b*x])}let r=0,s=0;for(const [a,b,n] of q){const [c,d]=pow[n];r+=a*c-b*d;s+=a*d+b*c}return [r,s]};
 /** First turned as b says, and then as a says */
 const times=(a,b)=>[a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3],a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2],a[0]*b[2]+a[2]*b[0]+a[3]*b[1]-a[1]*b[3],a[0]*b[3]+a[3]*b[0]+a[1]*b[2]-a[2]*b[1]];
 const turning=(angle,[x,y,z])=>{const l=hypot(x,y,z),s=sin(angle/2)/l;return [cos(angle/2),s*x,s*y,s*z]};
 class Pairs{
  constructor({wide=8,h=.2,hold=.7,bare=false,soak=0}={}){
   const n=(Array.isArray(wide)?wide:[wide,wide,wide]).map(w=>2*round(w/2/h)+1),sites=n[0]*n[1]*n[2],off=[n[1]*n[2],n[2],1];Object.assign(this,{n,h,hold,bare,sites,off,time:0,dt:STEP*h,half:n.map(k=>(k-1)/2),old:0});
   for(const k of ["p","v","f","g","p0","v0","ps","vs"])this[k]=new Float32Array(4*sites);this.m=new Float32Array(10*sites);this.c=new Float32Array(sites);this.mark=new Uint8Array(sites);
   const inner=[];for(let x=1;x<n[0]-1;x++)for(let y=1;y<n[1]-1;y++)for(let z=1;z<n[2]-1;z++)inner.push(x*off[0]+y*off[1]+z);this.inner=Int32Array.from(inner);this.core=new Int32Array(sites);this.by=new Int32Array(sites);this.cores=this.bys=0;for(let i=0;i<sites;i++)this.p[4*i]=1;
   // Waves die away within `soak` of the edges, so that few of them come back
   this.edge=[];if(soak)for(const i of inner){const x=this.place(i),deep=max(0,...x.map((v,c)=>1-(this.half[c]*h-abs(v))/soak));if(deep)this.edge.push([4*i,deep*deep])}
  }
  place(i){const [a,b]=this.off,x=(i/a)|0,y=((i-x*a)/b)|0;return [x,y,i-x*a-y*b].map((k,c)=>(k-this.half[c])*this.h)}
  /** Tie a knot, or several in one, on top of what is there */
  tie(count=1,{size=1.15*count**.4,at=[0,0,0],turn=0,about=[0,0,1],mirror=false}={}){
   const {p,inner}=this,t=turning(turn,about),u=[t[0],-t[1],-t[2],-t[3]],[A,B]=MAPS[count];
   for(const i of inner){const [X,Y,Z]=this.place(i),x=X-at[0],y=Y-at[1],z=Z-at[2],r=hypot(x,y,z)+1e-6,w=r+z+1e-6,[a,b]=sum(A,x/w,y/w),[c,d]=sum(B,x/w,y/w),P=a*a+b*b,Q=c*c+d*d,f=2*atan((size/r)**2)*exp(-.7*max(0,r-size)),s=(mirror?-1:1)*sin(f)/(P+Q),q=[cos(f),2*s*(a*c+b*d),2*s*(b*c-a*d),s*(Q-P)],o=4*i;this.set(o,times(times(times(t,q),u),p.subarray(o,o+4)))}
   this.mind();return this
  }
  set(o,q){const l=1/hypot(...q);for(let c=0;c<4;c++)this.p[o+c]=l*q[c]}
  /** Put a copy of what is in another, smaller world here, turned about an axis and on its way along x */
  put(w,{at=[0,0,0],turn=0,about=[0,0,1],mirror=false,speed=0}={}){
   const {p,v,n,off,h}=this,t=turning(turn,about),u=[t[0],-t[1],-t[2],-t[3]],s=mirror?-1:1,from=at.map((x,c)=>this.half[c]-w.half[c]+round(x/h)),D=4*w.off[0];
   for(const i of w.inner){const X=(i/w.off[0])|0,Y=((i-X*w.off[0])/w.off[1])|0,Z=i-X*w.off[0]-Y*w.off[1],k=[X,Y,Z].map((x,c)=>x+from[c]);if(k.some((x,c)=>x<1||x>n[c]-2))continue;
    const q=o=>times(times(t,[w.p[o],s*w.p[o+1],s*w.p[o+2],s*w.p[o+3]]),u),o=4*(k[0]*off[0]+k[1]*off[1]+k[2]),a=q(4*i),b=q(4*i+D),c=q(4*i-D),go=a.map((_,e)=>-speed*(b[e]-c[e])/2/h),was=Array.from(p.subarray(o,o+4)),y=Array.from(v.subarray(o,o+4)),A=times(go,was),B=times(a,y);this.set(o,times(a,was));let l=0;for(let e=0;e<4;e++)l+=(A[e]+B[e])*p[o+e];for(let e=0;e<4;e++)v[o+e]=A[e]+B[e]-l*p[o+e]}
   this.mind();return this
  }
  /** Find where neighbours differ enough for the field to matter */
  mind(){
   const {p,inner,off,mark,core,by,h}=this,[a,b,c]=off,far=LEAST*h*h;let n=0,m=0;mark.fill(0);this.old=0;
   for(let k=0;k<inner.length;k++){const i=inner[k],o=4*i;let s=0;for(const d of off){const t=o+4*d,x=p[t]-p[o],y=p[t+1]-p[o+1],z=p[t+2]-p[o+2],w=p[t+3]-p[o+3];s=max(s,x*x+y*y+z*z+w*w)}if(s>far)for(const e of [i,i-a,i-b,i-c])mark[e]|=1}
   for(let i=0;i<this.sites-a-b-c;i++)if(mark[i]&1){core[n++]=i;for(const e of [i,i+a,i+b,i+c,i+a+b,i+a+c,i+b+c])mark[e]|=2}
   for(let i=0;i<this.sites;i++)if(mark[i]&2)by[m++]=i;this.cores=n;this.bys=m
  }
  /** What the field does to each pair, in g, and its energy. With `go`, also how the pairs' turning makes others turn, and how hard each is to set going. */
  field(go){
   const {p,v,g,m,c,off,core,cores,by,bys,h}=this,k=1/2/h,j=1/h;let e=0;
   for(let n=0;n<bys;n++){const i=by[n],o=4*i;g[o]=g[o+1]=g[o+2]=g[o+3]=0;c[i]=1;if(go)m.fill(0,10*i,10*i+10)}
   // Without a field there is still the correction for neighbours that differ a lot
   if(this.bare){for(let n=0;n<cores;n++){const i=core[n],o=4*i;for(const d of off){const q=o+4*d;let G=0;for(let t=0;t<4;t++)G+=(p[q+t]-p[o+t])**2;const H=j*j*G*(1/6+3*STIFF*G);e+=j*j*G*G*(1/12+STIFF*G);for(let t=0;t<4;t++){const x=H*(p[q+t]-p[o+t]);g[o+t]+=x;g[q+t]-=x}}}return e}
   for(let n=0;n<cores;n++){
    const i=core[n],o=4*i;
    for(let a=0;a<3;a++){const A=4*off[a],B=4*off[(a+1)%3],q=o+A,r=o+B,s=q+B;
     const a0=p[q]-p[o],a1=p[q+1]-p[o+1],a2=p[q+2]-p[o+2],a3=p[q+3]-p[o+3],b0=p[s]-p[r],b1=p[s+1]-p[r+1],b2=p[s+2]-p[r+2],b3=p[s+3]-p[r+3];
     const u0=k*(a0+b0),u1=k*(a1+b1),u2=k*(a2+b2),u3=k*(a3+b3),w0=k*(p[r]-p[o]+p[s]-p[q]),w1=k*(p[r+1]-p[o+1]+p[s+1]-p[q+1]),w2=k*(p[r+2]-p[o+2]+p[s+2]-p[q+2]),w3=k*(p[r+3]-p[o+3]+p[s+3]-p[q+3]);
     const U=u0*u0+u1*u1+u2*u2+u3*u3,W=w0*w0+w1*w1+w2*w2+w3*w3,X=u0*w0+u1*w1+u2*w2+u3*w3;e+=U*W-X*X;
     const s0=k*(W*u0-X*w0),s1=k*(W*u1-X*w1),s2=k*(W*u2-X*w2),s3=k*(W*u3-X*w3),t0=k*(U*w0-X*u0),t1=k*(U*w1-X*u1),t2=k*(U*w2-X*u2),t3=k*(U*w3-X*u3);
     g[o]+=s0+t0;g[o+1]+=s1+t1;g[o+2]+=s2+t2;g[o+3]+=s3+t3;g[q]+=t0-s0;g[q+1]+=t1-s1;g[q+2]+=t2-s2;g[q+3]+=t3-s3;g[r]+=s0-t0;g[r+1]+=s1-t1;g[r+2]+=s2-t2;g[r+3]+=s3-t3;g[s]-=s0+t0;g[s+1]-=s1+t1;g[s+2]-=s2+t2;g[s+3]-=s3+t3;
     // The same for how hard it is to set a pair going, by the difference between two neighbours
     const G=a0*a0+a1*a1+a2*a2+a3*a3,D=j*j*G/2,H=j*j*G*(1/6+3*STIFF*G);c[i]+=D;c[i+off[a]]+=D;e+=j*j*G*G*(1/12+STIFF*G);g[o]+=H*a0;g[o+1]+=H*a1;g[o+2]+=H*a2;g[o+3]+=H*a3;g[q]-=H*a0;g[q+1]-=H*a1;g[q+2]-=H*a2;g[q+3]-=H*a3;if(!go)continue;
     const x0=j*a0,x1=j*a1,x2=j*a2,x3=j*a3,p0=v[o],p1=v[o+1],p2=v[o+2],p3=v[o+3],q0=v[q],q1=v[q+1],q2=v[q+2],q3=v[q+3],y0=j*(q0-p0),y1=j*(q1-p1),y2=j*(q2-p2),y3=j*(q3-p3);
     const xy=x0*y0+x1*y1+x2*y2+x3*y3,P=x0*p0+x1*p1+x2*p2+x3*p3,Q=x0*q0+x1*q1+x2*q2+x3*q3,R=(y0*p0+y1*p1+y2*p2+y3*p3)/2,S=(y0*q0+y1*q1+y2*q2+y3*q3)/2,V=p0*p0+p1*p1+p2*p2+p3*p3+q0*q0+q1*q1+q2*q2+q3*q3,I=P/2,J=Q/2;
     const z0=k*(x0*V-P*p0-Q*q0),z1=k*(x1*V-P*p1-Q*q1),z2=k*(x2*V-P*p2-Q*q2),z3=k*(x3*V-P*p3-Q*q3);
     g[o]-=z0+xy*p0-y0*I-x0*R;g[o+1]-=z1+xy*p1-y1*I-x1*R;g[o+2]-=z2+xy*p2-y2*I-x2*R;g[o+3]-=z3+xy*p3-y3*I-x3*R;g[q]+=z0-xy*q0+y0*J+x0*S;g[q+1]+=z1-xy*q1+y1*J+x1*S;g[q+2]+=z2-xy*q2+y2*J+x2*S;g[q+3]+=z3-xy*q3+y3*J+x3*S;
     const h0=x0/2,h1=x1/2,h2=x2/2,h3=x3/2,N=10*i,M=10*(i+off[a]),l0=h0*x0,l1=h0*x1,l2=h0*x2,l3=h0*x3,l4=h1*x1,l5=h1*x2,l6=h1*x3,l7=h2*x2,l8=h2*x3,l9=h3*x3;
     m[N]+=l0;m[N+1]+=l1;m[N+2]+=l2;m[N+3]+=l3;m[N+4]+=l4;m[N+5]+=l5;m[N+6]+=l6;m[N+7]+=l7;m[N+8]+=l8;m[N+9]+=l9;m[M]+=l0;m[M+1]+=l1;m[M+2]+=l2;m[M+3]+=l3;m[M+4]+=l4;m[M+5]+=l5;m[M+6]+=l6;m[M+7]+=l7;m[M+8]+=l8;m[M+9]+=l9
    }
   }
   return e
  }
  /** What the neighbours and the hold do to each pair, in f, less what goes along the pair's own four numbers */
  near(){const {p,f,inner,off,h,hold}=this,k=1/h/h,up=hold*hold,a=4*off[0],b=4*off[1];for(let n=0;n<inner.length;n++){const o=4*inner[n],x=k*(p[o+a]+p[o-a]+p[o+b]+p[o-b]+p[o+4]+p[o-4])+up,y=k*(p[o+a+1]+p[o-a+1]+p[o+b+1]+p[o-b+1]+p[o+5]+p[o-3]),z=k*(p[o+a+2]+p[o-a+2]+p[o+b+2]+p[o-b+2]+p[o+6]+p[o-2]),w=k*(p[o+a+3]+p[o-a+3]+p[o+b+3]+p[o-b+3]+p[o+7]+p[o-1]),s=x*p[o]+y*p[o+1]+z*p[o+2]+w*p[o+3];f[o]=x-s*p[o];f[o+1]=y-s*p[o+1];f[o+2]=z-s*p[o+2];f[o+3]=w-s*p[o+3]}}
  /** How fast each pair speeds up, by the whole equation. It puts that into f. */
  drive(){
   if(++this.old>16)this.mind();const {p,v,f,g,m,c,inner,by,bys,mark}=this;this.near();this.field(true);
   for(let n=0;n<bys;n++){
    const i=by[n],o=4*i,q=10*i,d=c[i];if(!this.in(i))continue;
    // Solve (d - m) x = f + g and (d - m) y = p, for four numbers each
    const a=d-m[q],b=-m[q+1]/a,e=-m[q+2]/a,r=-m[q+3]/a,A=d-m[q+4]+b*m[q+1],B=(-m[q+5]+b*m[q+2])/A,C=(-m[q+6]+b*m[q+3])/A,D=d-m[q+7]+e*m[q+2]-B*B*A,E=(-m[q+8]+e*m[q+3]-B*C*A)/D,F=d-m[q+9]+r*m[q+3]-C*C*A-E*E*D;
    const sol=(x0,x1,x2,x3)=>{x1-=b*x0;x2-=e*x0+B*x1;x3-=r*x0+C*x1+E*x2;x3/=F;x2=x2/D-E*x3;x1=x1/A-B*x2-C*x3;x0=x0/a-b*x1-e*x2-r*x3;X[0]=x0;X[1]=x1;X[2]=x2;X[3]=x3};
    sol(p[o],p[o+1],p[o+2],p[o+3]);const y0=X[0],y1=X[1],y2=X[2],y3=X[3];sol(f[o]+g[o],f[o+1]+g[o+1],f[o+2]+g[o+2],f[o+3]+g[o+3]);
    const l=(v[o]*v[o]+v[o+1]*v[o+1]+v[o+2]*v[o+2]+v[o+3]*v[o+3]+p[o]*X[0]+p[o+1]*X[1]+p[o+2]*X[2]+p[o+3]*X[3])/(p[o]*y0+p[o+1]*y1+p[o+2]*y2+p[o+3]*y3);f[o]=X[0]-l*y0;f[o+1]=X[1]-l*y1;f[o+2]=X[2]-l*y2;f[o+3]=X[3]-l*y3
   }
   for(let n=0;n<inner.length;n++){const i=inner[n];if(mark[i]&2)continue;const o=4*i,s=v[o]*v[o]+v[o+1]*v[o+1]+v[o+2]*v[o+2]+v[o+3]*v[o+3];for(let t=o;t<o+4;t++)f[t]-=s*p[t]}
  }
  in(i){const [a,b]=this.off,n=this.n,x=(i/a)|0,r=i-x*a,y=(r/b)|0,z=r-y*b;return x>0&&y>0&&z>0&&x<n[0]-1&&y<n[1]-1&&z<n[2]-1}
  /** One step by the whole equation, a shorter one while any pair turns fast */
  swing(){
   const {p,v,f,p0,v0,ps,vs,inner}=this;let fast=1;for(let o=0;o<v.length;o+=4)fast=max(fast,v[o]*v[o]+v[o+1]*v[o+1]+v[o+2]*v[o+2]+v[o+3]*v[o+3]);const dt=this.dt=STEP*this.h/sqrt(fast);p0.set(p);v0.set(v);
   for(const [n,part,weight] of [[0,.5,1],[1,.5,2],[2,1,2],[3,0,1]]){
    this.drive();const a=part*dt,b=weight*dt/6;
    if(n<3)for(let k=0;k<inner.length;k++){const i=4*inner[k];for(let o=i;o<i+4;o++){const x=v[o],y=f[o];ps[o]=(n?ps[o]:p0[o])+b*x;vs[o]=(n?vs[o]:v0[o])+b*y;p[o]=p0[o]+a*x;v[o]=v0[o]+a*y}}
    else for(let k=0;k<inner.length;k++){const o=4*inner[k];let l=0,s=0;for(let t=o;t<o+4;t++){p[t]=ps[t]+b*v[t];v[t]=vs[t]+b*f[t];l+=p[t]*p[t]}l=1/sqrt(l);for(let t=o;t<o+4;t++){p[t]*=l;s+=p[t]*v[t]}for(let t=o;t<o+4;t++)v[t]-=s*p[t]}
   }
   for(const [o,deep] of this.edge){const keep=exp(-2*dt*deep);for(let t=o;t<o+4;t++)v[t]*=keep}
   this.time+=dt;return this
  }
  /** Let it come to rest: let the pairs swing, and stop them all whenever they swing against what drives them */
  rest(steps=1){
   const {p,v,f,g,c,inner,mark}=this,dt=.18*this.h;for(;steps>0;steps--){if(++this.old>16)this.mind();this.near();this.field(false);let along=0;for(let n=0;n<inner.length;n++){const i=inner[n],o=4*i,b=mark[i]&2;let s=0;for(let t=o;t<o+4;t++){f[t]=2*(f[t]+(b?g[t]:0));s+=f[t]*p[t]}for(let t=o;t<o+4;t++){f[t]-=s*p[t];along+=v[t]*f[t];if(b)f[t]/=c[i]}}
    const keep=along<0?0:1;for(let n=0;n<inner.length;n++){const o=4*inner[n];let s=0,l=0;for(let t=o;t<o+4;t++){v[t]=keep*v[t]+dt*f[t];s+=v[t]*p[t]}for(let t=o;t<o+4;t++){v[t]-=s*p[t];p[t]+=dt*v[t];l+=p[t]*p[t]}l=1/sqrt(l);for(let t=o;t<o+4;t++)p[t]*=l}}
   return this
  }
  /** Turn pairs at random, in patches about 1 wide */
  shake(much,seed=1){
   let k=seed*7919+1;const roll=()=>{k=k*16807%2147483647;return k/2147483647},{p,n,h,inner}=this,room=n.map(m=>(m-1)*h),spots=Array.from({length:round(room[0]*room[1]*room[2]/2)},()=>[...room.map(w=>(roll()-.5)*w),...[0,0,0].map(()=>2.6*much*(roll()-.5))]);
   for(const i of inner){const X=this.place(i),q=[1,0,0,0];for(const s of spots){const d=(X[0]-s[0])**2+(X[1]-s[1])**2+(X[2]-s[2])**2;if(d<4){const w=exp(-1.5*d);q[1]+=w*s[3];q[2]+=w*s[4];q[3]+=w*s[5]}}const l=1/hypot(...q),o=4*i;this.set(o,times(q.map(v=>v*l),p.subarray(o,o+4)))}
   this.mind();return this
  }
  still(){this.v.fill(0);this.time=0;return this}
  /** Set all pairs going as if the lines that they are turned about went round the upright. For one knot it looks as if the whole of it went round. */
  turned(rate){const {p,v,sites}=this;for(let o=0;o<4*sites;o+=4){v[o]=v[o+3]=0;v[o+1]=-rate*p[o+2];v[o+2]=rate*p[o+1]}this.time=0;return this}
  /** What we sum for the energy of turning, or for the spin if `round` */
  both(round){
   const {p,v,off,core,sites,h}=this,cores=this.bare?0:this.cores,go=(o,W)=>{if(round){W[0]=W[3]=0;W[1]=-p[o+2];W[2]=p[o+1]}else for(let c=0;c<4;c++)W[c]=v[o+c]},W=[0,0,0,0];let s=0;for(let o=0;o<4*sites;o+=4){go(o,W);s+=v[o]*W[0]+v[o+1]*W[1]+v[o+2]*W[2]+v[o+3]*W[3]}
   for(let n=0;n<cores;n++)for(const d of off){const o=4*core[n],t=o+4*d,x=(p[t]-p[o])/h,y=(p[t+1]-p[o+1])/h,z=(p[t+2]-p[o+2])/h,w=(p[t+3]-p[o+3])/h,U=x*x+y*y+z*z+w*w;for(const q of [o,t]){go(q,W);s+=(U*(v[q]*W[0]+v[q+1]*W[1]+v[q+2]*W[2]+v[q+3]*W[3])-(x*v[q]+y*v[q+1]+z*v[q+2]+w*v[q+3])*(x*W[0]+y*W[1]+z*W[2]+w*W[3]))/2}}
   return s*h**3/UNIT
  }
  spin(){return 2*this.both(true)}
  moving(){return this.both(false)}
  energy(){const {p,off,sites,h,hold,inner}=this,[a,b]=off;let s=0,up=0;const e=this.field(false);for(let i=0;i<sites;i++){const o=4*i;up+=1-p[o];const x=(i/a)|0,r=i-x*a,y=(r/b)|0,z=r-y*b;for(let c=0;c<3;c++){if([x,y,z][c]>=this.n[c]-1)continue;const t=o+4*off[c];s+=(p[t]-p[o])**2+(p[t+1]-p[o+1])**2+(p[t+2]-p[o+2])**2+(p[t+3]-p[o+3])**2}}return (s/h/h+e+2*hold*hold*up)*h**3/UNIT}
  /** How many knots there are in one unit of space, at each place */
  dense(out=this.thick??=new Float32Array(this.sites)){
   const {p,off,by,bys,h}=this,[a,b]=off.map(d=>4*d),k=-1/(2*h)**3/2/PI/PI;out.fill(0);let sum=0;
   for(let n=0;n<bys;n++){const i=by[n];if(!this.in(i))continue;const o=4*i,P=p[o],Q=p[o+1],R=p[o+2],S=p[o+3],x0=p[o+a]-p[o-a],x1=p[o+a+1]-p[o-a+1],x2=p[o+a+2]-p[o-a+2],x3=p[o+a+3]-p[o-a+3],y0=p[o+b]-p[o-b],y1=p[o+b+1]-p[o-b+1],y2=p[o+b+2]-p[o-b+2],y3=p[o+b+3]-p[o-b+3],z0=p[o+4]-p[o-4],z1=p[o+5]-p[o-3],z2=p[o+6]-p[o-2],z3=p[o+7]-p[o-1];
    const A=y2*z3-y3*z2,B=y1*z3-y3*z1,C=y1*z2-y2*z1,D=y0*z3-y3*z0,E=y0*z2-y2*z0,F=y0*z1-y1*z0;sum+=out[i]=k*(P*(x1*A-x2*B+x3*C)-Q*(x0*A-x2*D+x3*E)+R*(x0*B-x1*D+x3*F)-S*(x0*C-x1*E+x2*F))}
   this.count=sum*h**3;return out
  }
 }
 const X=new Float64Array(4);
 return {Pairs,times,turning,UNIT,STEP}
})();
