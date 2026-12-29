/** Pairs that point, in three dimensions, without charges and without wheels, by the same rules as knots.py. Far away they all point up.
 * It costs energy if neighbours differ, and if the four pairs round a small square take in much of the sky. The places where pairs point one way make closed loops, and those of any two ways are linked. */
export const KnotsWorld=(()=>{
 const {sin,cos,sqrt,exp,hypot,atan2,min,max,abs,round,floor,PI}=Math,TAU=2*PI,UNIT=32*PI*PI*sqrt(2),STEP=.3;
 const KINDS={one:{a:1,b:1,wide:[11,11,11]},two:{a:2,b:1,wide:[12,12,12]},double:{a:1,b:2,wide:[12,12,12]},three:{a:3,b:1,size:1.7,wide:[13,13,13]},seven:{knot:[2,1,3,2],size:2.2,wide:[16,16,16]},join:{rings:4,wide:[12,12,16]}};
 const dice=seed=>()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296};
 const mul=(a,b)=>[a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]],add=(a,b)=>[a[0]+b[0],a[1]+b[1]],power=(a,n)=>{let o=[1,0];for(;n>0;n--)o=mul(o,a);return o};
 /** Two complex numbers for each place. Their ratio says which way the pair there points. */
 const start=(x,y,z,{a=1,b=1,knot,size=1.4})=>{const r=hypot(x,y,z)+1e-9,f=PI*exp(-((r/size/1.6)**1.5)),one=[x/r*sin(f),y/r*sin(f)],two=[cos(f),z/r*sin(f)];return knot?[mul(power(one,knot[0]),power(two,knot[1])),add(power(one,knot[2]),power(two,knot[3]))]:[power(one,a),power(two,b)]};
 class Pairs{
  /** If they are `bare`, what the squares take in costs nothing. */
  constructor({kind="one",h=.3,bare=false,wide=KINDS[kind].wide}={}){
   const k=KINDS[kind],size=wide.map(w=>round(w/h)+1),[nx,ny,nz]=size,n=nx*ny*nz;Object.assign(this,{kind,h,bare,free:false,size,sites:n,off:[ny*nz,nz,1],half:size.map(v=>(v-1)/2),dt:STEP*h,time:0,last:Infinity,energy:0,near:0});
   for(const c of ["p","v","g"])this[c]=new Float32Array(3*n);this.has=new Uint8Array(n);
   for(let i=0,x=0;x<nx;x++)for(let y=0;y<ny;y++)for(let z=0;z<nz;z++,i++){
    this.has[i]=(x<nx-1?1:0)|(y<ny-1?2:0)|(z<nz-1?4:0)|(x&&y&&z&&x<nx-1&&y<ny-1&&z<nz-1?8:0);const at=this.place(i).map(v=>v+.013);let w;
    if(k.rings){const [a,b]=start(at[0],at[1],at[2]-k.rings/2,{}),[c,d]=start(at[0],at[1],at[2]+k.rings/2,{});w=[add(mul(a,d),mul(c,b)),mul(b,d)]}else w=start(...at,k);
    const [[a,b],[c,d]]=w,over=a*a+b*b,under=c*c+d*d,m=over+under,o=3*i;if(!(this.has[i]&8)){this.p[o+2]=1;continue}this.p[o]=2*(a*c+b*d)/m;this.p[o+1]=2*(b*c-a*d)/m;this.p[o+2]=(under-over)/m
   }
  }
  place(i){const [,ny,nz]=this.size,{half,h}=this,z=i%nz,y=(i-z)/nz%ny,x=((i-z)/nz-y)/ny;return [(x-half[0])*h,(y-half[1])*h,(z-half[2])*h]}
  /** Turn the pairs at random by about `much`, in patches about 1 wide */
  shake(much,seed=1){
   const {p,has,sites,h}=this,roll=dice(seed),waves=[];for(let k=0;k<3*24;k++){const g=()=>sqrt(-2*Math.log(1-roll()))*cos(TAU*roll())/.6/sqrt(2);waves.push([g(),g(),g(),TAU*roll()])}
   for(let i=0;i<sites;i++){if(!(has[i]&8))continue;const [x,y,z]=this.place(i),o=3*i,far=much*sqrt(2/24)*exp(-(x*x+y*y+z*z)/16);if(far<1e-4)continue;for(let c=0;c<3;c++){let s=0;for(let k=0;k<24;k++){const w=waves[24*c+k];s+=cos(w[0]*x+w[1]*y+w[2]*z+w[3])}p[o+c]+=far*s}const l=1/hypot(p[o],p[o+1],p[o+2]);for(let c=0;c<3;c++)p[o+c]*=l}
   this.v.fill(0);this.last=Infinity;return this
  }
  /** Shift the upper half by `much` one way and the lower half the other way, all smoothly and less further out. `turn` says which way. */
  slide(much,turn=0){
   const {p,has,sites,h,half}=this,out=p.slice(),q=[0,0,0];
   for(let i=0;i<sites;i++){if(!(has[i]&8))continue;const x=this.place(i),far=much*Math.tanh(x[2])*exp(-(x[0]*x[0]+x[1]*x[1]+x[2]*x[2])/12);if(abs(far)<1e-5)continue;this.at(max(0,min(this.size[0]-1.001,(x[0]-far*cos(turn))/h+half[0])),max(0,min(this.size[1]-1.001,(x[1]-far*sin(turn))/h+half[1])),x[2]/h+half[2],q);const l=1/hypot(...q);for(let c=0;c<3;c++)out[3*i+c]=q[c]*l}
   p.set(out);this.v.fill(0);this.last=Infinity;return this
  }
  /** What the three squares at a place take in, squared, and how that pushes their corners */
  squares(i){
   const {p,g,has,off,h}=this,B=4/h**4,o=3*i,there=has[i],X=p[o],Y=p[o+1],Z=p[o+2];let sky=0;
   for(let c=0;c<3;c++){
    const a=(c+1)%3,b=(c+2)%3;if(!(there>>a&1)||!(there>>b&1))continue;
    // The square's corners are P, Q, R and S. We cut it into the triangles P Q R and P R S.
    const q=o+3*off[a],r=q+3*off[b],s=o+3*off[b],q0=p[q],q1=p[q+1],q2=p[q+2],r0=p[r],r1=p[r+1],r2=p[r+2],s0=p[s],s1=p[s+1],s2=p[s+2];
    const e0=q1*r2-q2*r1,e1=q2*r0-q0*r2,e2=q0*r1-q1*r0,f0=r1*s2-r2*s1,f1=r2*s0-r0*s2,f2=r0*s1-r1*s0,N=X*e0+Y*e1+Z*e2,M=X*f0+Y*f1+Z*f2,pr=X*r0+Y*r1+Z*r2,D=1+X*q0+Y*q1+Z*q2+q0*r0+q1*r1+q2*r2+pr,E=1+pr+r0*s0+r1*s1+r2*s2+s0*X+s1*Y+s2*Z;if(abs(N)+abs(M)<1e-6&&D>.1&&E>.1)continue;
    // atan2, quickly where it is small
    let u=N/D,w=M/E;if(D>0&&abs(u)<.3){const k=u*u;u*=1-k*(1/3-k*(.2-k/7))}else u=atan2(N,D);if(E>0&&abs(w)<.3){const k=w*w;w*=1-k*(1/3-k*(.2-k/7))}else w=atan2(M,E);
    const all=2*(u+w);sky+=all*all;const k=-B*all/(N*N+D*D+1e-9),l=-B*all/(M*M+E*E+1e-9),kD=k*D,kN=k*N,lE=l*E,lM=l*M;
    const h0=Y*r2-Z*r1,h1=Z*r0-X*r2,h2=X*r1-Y*r0;                 // P × R
    g[o]+=kD*e0-kN*(q0+r0)+lE*f0-lM*(r0+s0);g[o+1]+=kD*e1-kN*(q1+r1)+lE*f1-lM*(r1+s1);g[o+2]+=kD*e2-kN*(q2+r2)+lE*f2-lM*(r2+s2);
    g[q]+=-kD*h0-kN*(r0+X);g[q+1]+=-kD*h1-kN*(r1+Y);g[q+2]+=-kD*h2-kN*(r2+Z);
    g[r]+=kD*(Y*q2-Z*q1)-kN*(X+q0)+lE*(s1*Z-s2*Y)-lM*(s0+X);g[r+1]+=kD*(Z*q0-X*q2)-kN*(Y+q1)+lE*(s2*X-s0*Z)-lM*(s1+Y);g[r+2]+=kD*(X*q1-Y*q0)-kN*(Z+q2)+lE*(s0*Y-s1*X)-lM*(s2+Z);
    g[s]+=lE*h0-lM*(X+r0);g[s+1]+=lE*h1-lM*(Y+r1);g[s+2]+=lE*h2-lM*(Z+r2)
   }
   return sky
  }
  /** Which way each pair is pushed, and the energy */
  push(){
   const {p,g,has,off,sites,h,bare}=this,A=2/h/h;let near=0,sky=0;g.fill(0);
   for(let i=0;i<sites;i++){
    const o=3*i,there=has[i],X=p[o],Y=p[o+1],Z=p[o+2];
    for(let a=0;a<3;a++)if(there>>a&1){const t=o+3*off[a],x=p[t]-X,y=p[t+1]-Y,z=p[t+2]-Z;near+=x*x+y*y+z*z;g[o]+=A*x;g[o+1]+=A*y;g[o+2]+=A*z;g[t]-=A*x;g[t+1]-=A*y;g[t+2]-=A*z}
    if(bare)continue;
    sky+=this.squares(i)
   }
   this.near=near*h/UNIT;return this.energy=this.near+sky/h/UNIT
  }
  /** One step. If they are `free`, they just swing on. If not: if the pairs have begun to swing against what drives them, stop them all first. Where a knot comes undone the pairs jump, and the energy with them, so then take shorter steps for a while. */
  step(){
   const {p,v,g,has,off,sites,h,bare}=this,e=this.push(),k=1/2/h,[ox,oy,oz]=off.map(o=>3*o),jump=e>this.last*1.0002;if(!this.free){let along=0;for(let o=0;o<3*sites;o++)along+=v[o]*g[o];if(along<0||jump)v.fill(0)}this.dt=jump?max(this.dt/2,STEP*h/64):min(1.1*this.dt,STEP*h);this.last=e;const dt=this.dt,most=.3/dt;
   for(let i=0;i<sites;i++){
    if(!(has[i]&8))continue;const o=3*i,X=p[o],Y=p[o+1],Z=p[o+2];let x=g[o],y=g[o+1],z=g[o+2],s=x*X+y*Y+z*Z;x-=s*X;y-=s*Y;z-=s*Z;
    if(!bare){
     // Where neighbours differ much the pairs are heavier, just so that nothing goes faster than light
     let a=1,b=0,c=0,d=1,e=0,f=1;for(const t of [ox,oy,oz]){const x=k*(p[o+t]-p[o-t]),y=k*(p[o+t+1]-p[o-t+1]),z=k*(p[o+t+2]-p[o-t+2]),l=y*Z-z*Y,m=z*X-x*Z,n=x*Y-y*X;a+=l*l;b+=l*m;c+=l*n;d+=m*m;e+=m*n;f+=n*n}
     const A=d*f-e*e,B=c*e-b*f,C=b*e-c*d,D=a*f-c*c,E=b*c-a*e,F=a*d-b*b,q=1/(a*A+b*B+c*C);[x,y,z]=[q*(A*x+B*y+C*z),q*(B*x+D*y+E*z),q*(C*x+E*y+F*z)]
    }
    x=v[o]+dt/2*x;y=v[o+1]+dt/2*y;z=v[o+2]+dt/2*z;s=x*X+y*Y+z*Z;x-=s*X;y-=s*Y;z-=s*Z;const fast=hypot(x,y,z),l=fast>most?most/fast:1;v[o]=l*x;v[o+1]=l*y;v[o+2]=l*z
   }
   for(let o=0;o<3*sites;o+=3){const x=p[o]+dt*v[o],y=p[o+1]+dt*v[o+1],z=p[o+2]+dt*v[o+2],l=1/sqrt(x*x+y*y+z*z);p[o]=x*l;p[o+1]=y*l;p[o+2]=z*l}
   this.time+=dt;return e
  }
  run(steps){for(;steps>0;steps--)this.step();return this}
  /** How many pairs point down rather than up. If none does, the knot is gone. */
  down(){let n=0;for(let o=2;o<3*this.sites;o+=3)if(this.p[o]<0)n++;return n}
  /** Every charge: a small cube of the grid round which the pairs point every way there is, outwards (a plus) or inwards (a minus). There a line of pairs that point one way can end, so nothing ties the loops any more. */
  charges(){
   const {p,has,off,sites,h}=this,out=[],P=i=>[p[3*i],p[3*i+1],p[3*i+2]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],three=(a,b,c)=>2*atan2(a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]),1+dot(a,b)+dot(b,c)+dot(c,a)),corners=[1,2,3,4,5,6,7].map(k=>(k&1?off[0]:0)+(k&2?off[1]:0)+(k&4?off[2]:0));
   for(let i=0;i<sites;i++){
    if((has[i]&7)!==7)continue;const o=3*i;let any=false;for(const k of corners){const n=o+3*k;if(p[o]*p[n]+p[o+1]*p[n+1]+p[o+2]*p[n+2]<0){any=true;break}}if(!any)continue;
    let q=0;for(let c=0;c<3;c++){const a=off[(c+1)%3],b=off[(c+2)%3];for(const e of [0,1]){const j=i+e*off[c],A=P(j),B=P(j+a),C=P(j+a+b),D=P(j+b);q+=(e?1:-1)*(three(A,B,C)+three(A,C,D))}}q=round(q/2/TAU);if(q)out.push({q,x:this.place(i).map(v=>v+h/2)})
   }return out
  }
  /** The way that a pair would point at any place, in grid steps from the first corner */
  at(x,y,z,out){
   const {p,off}=this,i=floor(x),j=floor(y),k=floor(z),a=x-i,b=y-j,c=z-k,o=3*(i*off[0]+j*off[1]+k),X=3*off[0],Y=3*off[1];
   for(let q=0;q<3;q++){const n=o+q,m=(1-b)*((1-c)*p[n]+c*p[n+3])+b*((1-c)*p[n+Y]+c*p[n+Y+3]),l=(1-b)*((1-c)*p[n+X]+c*p[n+X+3])+b*((1-c)*p[n+X+Y]+c*p[n+X+Y+3]);out[q]=m+a*(l-m)}return out
  }
  /** All loops of pairs that point the way `way`. Each is a list of places x, y, z, one after another, with the middle of the world at 0. Where pairs are torn there are also lines from a plus to a minus. Those come along if you ask for `open` ones, with `open` set on each. `within` says how far from the middle to look. */
  loops(way,{step=.5,most=900,open=false,within=1e3}={}){
   const {p,size,half,off,h,has,sites}=this,[nx,ny,nz]=size,l=abs(way[2])>.9?[1,0,0]:[0,0,1],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>{const n=hypot(...a);return a.map(v=>v/n)},s=unit(cross(way,l)),t=cross(way,s),out=[],tried=[],P=[0,0,0],Q=[0,0,0],R=[0,0,0],ds=[0,0,0],dt=[0,0,0];
   const slopes=(x,y,z)=>{for(let a=0;a<3;a++){const u=a===0?.5:0,v=a===1?.5:0,w=a===2?.5:0;this.at(x+u,y+v,z+w,Q);this.at(x-u,y-v,z-w,R);const X=Q[0]-R[0],Y=Q[1]-R[1],Z=Q[2]-R[2];ds[a]=s[0]*X+s[1]*Y+s[2]*Z;dt[a]=t[0]*X+t[1]*Y+t[2]*Z}};
   const inside=q=>q[0]>1&&q[1]>1&&q[2]>1&&q[0]<nx-2&&q[1]<ny-2&&q[2]<nz-2;
   /** Go to the nearest place where they point just that way */
   const back=(q,times)=>{for(;times>0;times--){if(!inside(q))return false;this.at(...q,P);slopes(...q);const u=s[0]*P[0]+s[1]*P[1]+s[2]*P[2],v=t[0]*P[0]+t[1]*P[1]+t[2]*P[2],a=ds[0]**2+ds[1]**2+ds[2]**2+1e-9,b=ds[0]*dt[0]+ds[1]*dt[1]+ds[2]*dt[2],c=dt[0]**2+dt[1]**2+dt[2]**2+1e-9,d=a*c-b*b+1e-12,k=(c*u-b*v)/d,m=(a*v-b*u)/d,x=[0,1,2].map(i=>k*ds[i]+m*dt[i]),far=min(1,1/max(1e-9,hypot(...x)));for(let i=0;i<3;i++)q[i]-=far*x[i];if(hypot(...x)<1e-3)break}return inside(q)&&this.at(...q,P)[0]*way[0]+P[1]*way[1]+P[2]*way[2]>.4};
   const trace=(q,side=1)=>{
    if(!back(q,25))return null;slopes(...q);let d=unit(cross(ds,dt)).map(v=>side*v);const path=[...q],first=[...q],end=()=>{path.open=true;return path};
    for(let i=0,far=0;i<most;i++){
     // Shorter steps where the way bends sharply, so that we don't change over to another loop that comes near
     let next,e,k=step;for(;;k/=2){next=q.map((v,a)=>v+k*d[a]);if(!back(next,2)){if(k<step/6)return end();continue}slopes(...next);e=unit(cross(ds,dt)).map(v=>side*v);if(k<step/6||e[0]*d[0]+e[1]*d[1]+e[2]*d[2]>.8&&hypot(next[0]-q[0],next[1]-q[1],next[2]-q[2])<1.5*k)break}
     q=next;d=e;far+=k;if(far>4&&hypot(q[0]-first[0],q[1]-first[1],q[2]-first[2])<.75*k)return path;path.push(...q)
    }return end()};
   const close=(path,q,d)=>{for(let i=0;i<path.length;i+=3)if((path[i]-q[0])**2+(path[i+1]-q[1])**2+(path[i+2]-q[2])**2<d*d)return true;return false};
   // Only a cube whose corners point to either side of that way, both up and down and left and right, can have such a pair in it.
   const from=half.map(v=>max(1,floor(v-within/h))),to=size.map((v,a)=>min(v-2,half[a]+within/h));for(let x=from[0];x<to[0];x+=2)for(let y=from[1];y<to[1];y++)for(let z=from[2];z<to[2];z++){
    const i=(x*ny+y)*nz+z,o=3*i;if(p[o]*way[0]+p[o+1]*way[1]+p[o+2]*way[2]<.3)continue;
    let a=1,b=-1,c=1,d=-1;for(let k=0;k<8;k++){const n=o+3*((k&1?off[0]:0)+(k&2?off[1]:0)+(k&4?1:0)),u=s[0]*p[n]+s[1]*p[n+1]+s[2]*p[n+2],v=t[0]*p[n]+t[1]*p[n+1]+t[2]*p[n+2];if(u<a)a=u;if(u>b)b=u;if(v<c)c=v;if(v>d)d=v}if(a>0||b<0||c>0||d<0)continue;
    const q=[x+.5,y+.5,z+.5];if(out.some(l=>close(l,q,2))||tried.some(t=>hypot(t[0]-q[0],t[1]-q[1],t[2]-q[2])<3))continue;if(tried.length>40)break;tried.push([...q]);let path=trace(q);if(path?.open){if(!open)continue;const more=trace(path.slice(0,3),-1)??[],all=[];for(let i=more.length-3;i>0;i-=3)all.push(more[i],more[i+1],more[i+2]);all.push(...path);if(all.length<24)continue;path=all;path.open=true}if(path&&!out.some(l=>close(l,path.slice(0,3),.8)))out.push(path)
   }
   return out.map(path=>Object.assign(path.map((v,i)=>(v-half[i%3])*h),{open:!!path.open}))
  }
 }
 /** How often two closed loops are linked, by the formula of Gauss */
 const link=(a,b)=>{let s=0;const n=a.length,m=b.length;for(let i=0;i<n;i+=3){const k=(i+3)%n,x=(a[i]+a[k])/2,y=(a[i+1]+a[k+1])/2,z=(a[i+2]+a[k+2])/2,X=a[k]-a[i],Y=a[k+1]-a[i+1],Z=a[k+2]-a[i+2];for(let j=0;j<m;j+=3){const l=(j+3)%m,u=b[l]-b[j],v=b[l+1]-b[j+1],w=b[l+2]-b[j+2],p=x-(b[j]+b[l])/2,q=y-(b[j+1]+b[l+1])/2,r=z-(b[j+2]+b[l+2])/2;s+=((Y*w-Z*v)*p+(Z*u-X*w)*q+(X*v-Y*u)*r)/(p*p+q*q+r*r)**1.5}}return s/2/TAU};
 /** How often a closed loop goes round the upright line through the middle */
 const rounds=a=>{let s=0;const n=a.length;for(let i=0;i<n;i+=3){const k=(i+3)%n;s+=atan2(a[i]*a[k+1]-a[i+1]*a[k],a[i]*a[k]+a[i+1]*a[k+1])}return round(s/TAU)};
 /** A whole number that tells knots apart, as in knots.py: 1 for a loop that isn't knotted, and 3 for a trefoil */
 const colours=a=>{
  // Look at it from somewhere odd
  const n=a.length/3,[u,v,w]=[[.62,.55,.56],[-.66,.75,0],[-.42,-.37,.83]],q=Array.from({length:n},(_,i)=>[u,v,w].map(d=>d[0]*a[3*i]+d[1]*a[3*i+1]+d[2]*a[3*i+2])),hits=[];
  for(let i=0;i<n;i++)for(let j=i+2;j<n;j++){
   if(!i&&j===n-1)continue;const A=q[i],B=q[(i+1)%n],C=q[j],D=q[(j+1)%n],x=B[0]-A[0],y=B[1]-A[1],X=D[0]-C[0],Y=D[1]-C[1],m=x*Y-y*X;if(!m)continue;
   const e=C[0]-A[0],f=C[1]-A[1],s=(e*Y-f*X)/m,t=(e*y-f*x)/m;if(s<0||s>=1||t<0||t>=1)continue;const top=A[2]+s*(B[2]-A[2])>C[2]+t*(D[2]-C[2]);hits.push(top?[j+t,i+s]:[i+s,j+t])
  }
  const k=hits.length;if(k<3)return 1;const cuts=hits.map(h=>h[0]).sort((a,b)=>a-b),strand=x=>{const c=cuts.findIndex(v=>v>=x);return c<0?0:c},M=hits.map(([a,b])=>{const r=new Float64Array(k);r[strand(b)]+=2;r[strand(a)]--;r[(strand(a)+1)%k]--;return r});
  let det=1;for(let c=1;c<k;c++){let p=c;for(let r=c+1;r<k;r++)if(abs(M[r][c])>abs(M[p][c]))p=r;if(abs(M[p][c])<1e-9)return 0;[M[c],M[p]]=[M[p],M[c]];det*=M[c][c];for(let r=c+1;r<k;r++){const f=M[r][c]/M[c][c];for(let i=c;i<k;i++)M[r][i]-=f*M[c][i]}}return abs(round(det))
 };
 const toward=(lean,turn)=>[sin(lean)*cos(turn),sin(lean)*sin(turn),cos(lean)];
 return {Pairs,KINDS,link,rounds,colours,toward,TAU}
})();
