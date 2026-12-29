import {KnotsWorld} from "./knots_world.js";
/** A ring of pairs that turns, by the same rules as keep.py: the pairs of KnotsWorld, but each would rather point up, and `hold` says how strongly. It is also the rate at which a pair swings by itself.
 * The field of the pairs matters only near the ring. So we work it out no further than `reach` from the middle, and beyond that a pair only minds its neighbours and the hold. The world is a ball, and near its edge waves die away. `core` are the places within reach, and `by` those and their neighbours.
 * A ring that we set turning drifts along its axis. If it came out of reach, nothing would hold it up there and it would shrink away. So the world goes along with it. */
export const KeepWorld=(()=>{
 const {sin,cos,sqrt,exp,hypot,atan2,min,max,abs,PI}=Math,UNIT=32*PI*PI*sqrt(2),STEP=.55,NEAR=3.5;
 class Ring extends KnotsWorld.Pairs{
  constructor({hold=.4,h=.33,wide=19,reach=4.5}={}){
   super({kind:"one",h,wide:[wide,wide,wide]});const {sites,has,off}=this;Object.assign(this,{hold,reach,dt:STEP*h,middle:[0,0,0],gone:[0,0,0],shifts:0});
   for(const k of ["f","p0","v0","ps","vs"])this[k]=new Float32Array(3*sites);this.m=new Float32Array(6*sites);this.soak=new Float32Array(sites);this.away=new Float32Array(sites);const mark=new Uint8Array(sites),core=[],near=[],inner=[],edge=[],[SOAK,often]=hold<.2?[6,1]:[4,2]; // Without a hold waves are longer, and need more room to die away in
   for(let i=0;i<sites;i++){const x=this.place(i),r=this.away[i]=hypot(...x);if(has[i]&8&&r<wide/2){inner.push(i);if(r<reach){core.push(i);mark[i]=1;for(const a of off){mark[i+a]=1;for(const b of off)mark[i+a+b]=1}}const deep=max(0,r-(wide/2-SOAK))/SOAK;if(deep){this.soak[i]=exp(-often*this.dt*deep*deep);edge.push(i)}}}
   for(let i=0;i<sites;i++)if(mark[i])near.push(i);Object.assign(this,{core:Int32Array.from(core),by:Int32Array.from(near),inner:Int32Array.from(inner),edge:Int32Array.from(edge)})
  }
  /** How fast each pair speeds up. It puts that into f. */
  drive(){
   const {p,v,f,g,m,h,off,inner,core,by,hold}=this,k=1/h/h,up=hold*hold,[a,b,c]=off.map(o=>3*o);
   for(let n=0;n<by.length;n++){const o=3*by[n],q=2*o;g[o]=g[o+1]=g[o+2]=0;m[q]=m[q+3]=m[q+5]=1;m[q+1]=m[q+2]=m[q+4]=0}
   for(let n=0;n<core.length;n++){
    const i=core[n],o=3*i;this.squares(i);
    // How the way of pointing turns from this pair to each of three neighbours, and what that does to pairs that turn
    const X=p[o],Y=p[o+1],Z=p[o+2],x=v[o],y=v[o+1],z=v[o+2];
    for(const d of [a,b,c]){
     const t=o+d,P=p[t],Q=p[t+1],R=p[t+2],r=v[t],s=v[t+1],w=v[t+2],u0=(Q*Z-R*Y)/h,u1=(R*X-P*Z)/h,u2=(P*Y-Q*X)/h,A=x*u0+y*u1+z*u2,B=r*u0+s*u1+w*u2,w0=(s*Z-w*Y+Q*z-R*y)/h,w1=(w*X-r*Z+R*x-P*z)/h,w2=(r*Y-s*X+P*y-Q*x)/h,b0=(A*x+B*r)/h,b1=(A*y+B*s)/h,b2=(A*z+B*w)/h,C=w0*x+w1*y+w2*z,D=w0*r+w1*s+w2*w;
     g[o]+=b1*R-b2*Q-w0*A-u0*C;g[o+1]+=b2*P-b0*R-w1*A-u1*C;g[o+2]+=b0*Q-b1*P-w2*A-u2*C;g[t]+=Y*b2-Z*b1-w0*B-u0*D;g[t+1]+=Z*b0-X*b2-w1*B-u1*D;g[t+2]+=X*b1-Y*b0-w2*B-u2*D;
     const U=u0/2,V=u1/2,W=u2/2;for(const q of [2*o,2*t]){m[q]+=U*u0;m[q+1]+=U*u1;m[q+2]+=U*u2;m[q+3]+=V*u1;m[q+4]+=V*u2;m[q+5]+=W*u2}
    }
   }
   for(let n=0;n<inner.length;n++){
    const o=3*inner[n],X=p[o],Y=p[o+1],Z=p[o+2],x=k*(p[o-3]+p[o+3]+p[o-b]+p[o+b]+p[o-a]+p[o+a]),y=k*(p[o-2]+p[o+4]+p[o-b+1]+p[o+b+1]+p[o-a+1]+p[o+a+1]),z=k*(p[o-1]+p[o+5]+p[o-b+2]+p[o+b+2]+p[o-a+2]+p[o+a+2])+up,s=x*X+y*Y+z*Z+v[o]*v[o]+v[o+1]*v[o+1]+v[o+2]*v[o+2];f[o]=x-s*X;f[o+1]=y-s*Y;f[o+2]=z-s*Z
   }
   for(let n=0;n<by.length;n++){
    const i=by[n],o=3*i,q=2*o,X=p[o],Y=p[o+1],Z=p[o+2],fast=v[o]*v[o]+v[o+1]*v[o+1]+v[o+2]*v[o+2];let x=f[o]+g[o]/2+fast*X,y=f[o+1]+g[o+1]/2+fast*Y,z=f[o+2]+g[o+2]/2+fast*Z;const s=x*X+y*Y+z*Z;x-=s*X;y-=s*Y;z-=s*Z;
    const d=m[q],e=m[q+1],l=m[q+2],r=m[q+3],t=m[q+4],w=m[q+5],A=r*w-t*t,B=l*t-e*w,C=e*t-l*r,D=d*w-l*l,E=e*l-d*t,F=d*r-e*e,j=1/(d*A+e*B+l*C);f[o]=j*(A*x+B*y+C*z)-fast*X;f[o+1]=j*(B*x+D*y+E*z)-fast*Y;f[o+2]=j*(C*x+E*y+F*z)-fast*Z
   }
  }
  /** One step by the whole equation, as in keep.py */
  swing(){
   const {p,v,f,p0,v0,ps,vs,inner,edge,soak,dt}=this;p0.set(p);v0.set(v);
   for(const [n,part,weight] of [[0,.5,1],[1,.5,2],[2,1,2],[3,0,1]]){
    this.drive();const a=part*dt,b=weight*dt/6;
    if(n<3)for(let k=0;k<inner.length;k++){const i=3*inner[k];for(let o=i;o<i+3;o++){const x=v[o],y=f[o];ps[o]=(n?ps[o]:p0[o])+b*x;vs[o]=(n?vs[o]:v0[o])+b*y;p[o]=p0[o]+a*x;v[o]=v0[o]+a*y}}
    else for(let k=0;k<inner.length;k++){const o=3*inner[k];let X=ps[o]+b*v[o],Y=ps[o+1]+b*v[o+1],Z=ps[o+2]+b*v[o+2],x=vs[o]+b*f[o],y=vs[o+1]+b*f[o+1],z=vs[o+2]+b*f[o+2];const l=1/sqrt(X*X+Y*Y+Z*Z);X*=l;Y*=l;Z*=l;const s=x*X+y*Y+z*Z;p[o]=X;p[o+1]=Y;p[o+2]=Z;v[o]=x-s*X;v[o+1]=y-s*Y;v[o+2]=z-s*Z}
   }
   for(let k=0;k<edge.length;k++){const i=edge[k],o=3*i;v[o]*=soak[i];v[o+1]*=soak[i];v[o+2]*=soak[i]}
   this.time+=dt;return this.follow()
  }
  /** Where the middle of the ring is, from the pairs that lean furthest from up. If that is most of a step away from the middle of the world, move everything by one step. `gone` is how far the world has moved, and `shifts` how often. */
  follow(){
   const {p,v,h,off,half,size,core,inner,p0,v0,middle,gone}=this,[,ny,nz]=size;let w=0,x=0,y=0,z=0;
   for(let n=0;n<core.length;n++){const i=core[n],s=(1-p[3*i+2])**2,c=i%nz,b=(i-c)/nz%ny;w+=s;x+=s*(((i-c)/nz-b)/ny-half[0]);y+=s*(b-half[1]);z+=s*(c-half[2])}
   if(w)[x,y,z].forEach((s,a)=>{const far=s/w;middle[a]=far*h;if(abs(far)<.7)return;const way=far>0?1:-1,d=3*way*off[a];p0.set(p);v0.set(v);for(let k=0;k<inner.length;k++){const o=3*inner[k];for(let c=o;c<o+3;c++){p[c]=p0[c+d];v[c]=v0[c+d]}}middle[a]-=way*h;gone[a]+=way*h;++this.shifts});return this
  }
  /** Let it come to rest: let the pairs swing, and stop them all whenever they swing against what drives them */
  rest(steps=1){
   const {p,v,f,inner}=this,was=new Float32Array(v.length),dt=.5*this.dt;
   for(;steps>0;steps--){was.set(v);v.fill(0);this.drive();let along=0;for(let o=0;o<v.length;o++)along+=was[o]*f[o];const keep=along<0?0:1;for(let k=0;k<inner.length;k++){const o=3*inner[k];let x=0;for(let c=o;c<o+3;c++){v[c]=keep*was[c]+dt*f[c];x+=v[c]*p[c]}for(let c=o;c<o+3;c++)v[c]-=x*p[c];const X=p[o]+dt*v[o],Y=p[o+1]+dt*v[o+1],Z=p[o+2]+dt*v[o+2],l=1/sqrt(X*X+Y*Y+Z*Z);p[o]=X*l;p[o+1]=Y*l;p[o+2]=Z*l}}return this
  }
  /** Set the pairs turning about the upright, once in 2π/rate units of time, and those further off than `near` ever slower */
  turned(rate,near=4){const {p,v,away,sites}=this;v.fill(0);for(let i=0;i<sites;i++){const o=3*i,s=rate*exp(-((away[i]/near)**4));v[o]=-s*p[o+1];v[o+1]=s*p[o]}this.time=this.shifts=0;this.gone.fill(0);return this.follow()}
  /** The spin within a distance of the middle */
  spin(within=NEAR){
   const {p,v,h,off,away,core,sites}=this,far=within*within;let s=0;for(let i=0;i<sites;i++)if(away[i]<within){const o=3*i;s+=v[o+1]*p[o]-v[o]*p[o+1]}
   for(let n=0;n<core.length;n++){const i=core[n],o=3*i;for(const d of off){const t=o+3*d,x=(p[t+1]*p[o+2]-p[t+2]*p[o+1])/h,y=(p[t+2]*p[o]-p[t]*p[o+2])/h,z=(p[t]*p[o+1]-p[t+1]*p[o])/h;for(const j of [i,i+d])if(away[j]<within){const q=3*j;s+=(v[q]*x+v[q+1]*y+v[q+2]*z)*(p[q]*y-p[q+1]*x)/2}}}
   return 2*s*h**3/UNIT
  }
  /** All the energy: of the pairs' ways of pointing, and of their turning */
  whole(){
   const {p,v,h,off,core,sites,hold}=this;let up=0,go=0;for(let o=0;o<3*sites;o+=3){up+=1-p[o+2];go+=v[o]*v[o]+v[o+1]*v[o+1]+v[o+2]*v[o+2]}
   for(let n=0;n<core.length;n++){const o=3*core[n];for(const d of off){const t=o+3*d,x=(p[t+1]*p[o+2]-p[t+2]*p[o+1])/h,y=(p[t+2]*p[o]-p[t]*p[o+2])/h,z=(p[t]*p[o+1]-p[t+1]*p[o])/h;for(const q of [o,t])go+=(v[q]*x+v[q+1]*y+v[q+2]*z)**2/2}}
   return this.push()+(2*hold*hold*up+go)*h**3/UNIT
  }
  /** By which angle the ring has turned, from the pairs in the middle */
  facing(){const {p,by,away,middle:[a,b]}=this;let x=0,y=0;for(let n=0;n<by.length;n++){const i=by[n],o=3*i;if(away[i]>2.45)continue;const q=this.place(i),X=q[0]-a,Y=q[1]-b;x+=p[o]*X+p[o+1]*Y;y+=p[o+1]*X-p[o]*Y}return atan2(y,x)}
 }
 return {Ring,NEAR,UNIT}
})();
