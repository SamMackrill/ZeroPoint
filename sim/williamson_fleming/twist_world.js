/** A flat world of pairs that only want to stand as their neighbours do, by the same rules as twist.py. A charge is a place round which the pairs make a whole turn: anticlockwise for a plus, clockwise for a minus.
 * At each place there is an average over many pairs, ψ = a + ib. Its direction is the way that they stand, and its length says how well they agree.
 * Lengths are in units of about the size of the middle of a twist, and light speed is 1. Angles grow anticlockwise, with y up. */
export const TwistWorld=(()=>{
 const {sin,cos,sqrt,exp,hypot,atan2,min,max,abs,floor,round,PI}=Math,TAU=2*PI,RIM=10,wrap=a=>a-TAU*round(a/TAU);
 /** How well the pairs agree at a distance r from the middle of a twist */
 const core=r=>{const q=r*r;return sqrt(q*(.34+.07*q)/(1+.41*q+.07*q*q))};
 /** How the pairs stand at (x, y) from a charge that goes steadily (cosine, sine), how fast they turn, and how far off the charge is, stretched along its way */
 const around=(q,x,y,vx,vy)=>{
  const v2=vx*vx+vy*vy;if(v2<1e-12){const r=sqrt(x*x+y*y+1e-9);return [x/r,q*y/r,0,r]}
  const v=sqrt(v2),g=1/sqrt(1-min(v2,.98)),l=g*(x*vx+y*vy)/v,c=(y*vx-x*vy)/v,r=sqrt(l*l+c*c+1e-9);return [(l*vx-c*vy)/v/r,q*(l*vy+c*vx)/v/r,q*g*v*c/r/r,r]
 };
 class World{
  /** `field` is how much the pairs turn from place to place because of far-off plates. `hands` are places where something loosens the pairs, so that a twist stays there. If `open` is false, nothing gets out at the edges. */
  constructor({size=[110,80],field=[0,0],step=.5,open=true}={}){
   const nx=round(size[0]/step),ny=round(size[1]/step),n=nx*ny;Object.assign(this,{size,field,step,nx,ny,x0:-(nx-1)/2*step,y0:-(ny-1)/2*step,dt:.5*step,time:0,n:0,owed:0,charges:[],gone:[],hands:[]});
   for(const k of ["a","b","u","v","fa","fb"])this[k]=new Float64Array(n);const edge=[],much=[];
   for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const x=this.x0+i*step,y=this.y0+j*step,o=j*nx+i,t=field[0]*x+field[1]*y,near=min(size[0]/2-abs(x),size[1]/2-abs(y)),f=max(0,min(1,1-near/RIM))**2;this.a[o]=cos(t);this.b[o]=sin(t);if(open&&f>0){edge.push(o);much.push(f)}}
   this.edge=Int32Array.from(edge);this.much=Float64Array.from(much);for(const k of ["oa","ob","ow"])this[k]=new Float64Array(edge.length);this.beyond()
  }
  X(i){return this.x0+i*this.step} Y(j){return this.y0+j*this.step}
  /** What the pairs at the edges would do in open space */
  beyond(){
   const {edge,oa,ob,ow,nx,field:[ex,ey]}=this,all=[...this.charges,...this.gone].map(c=>{const v2=min(.98,c.vx*c.vx+c.vy*c.vy),v=sqrt(v2);return {...c,v,g:1/sqrt(1-v2),ux:v>1e-6?c.vx/v:1,uy:v>1e-6?c.vy/v:0}});
   for(let e=0;e<edge.length;e++){
    const o=edge[e],x=this.X(o%nx),y=this.Y(floor(o/nx)),t=ex*x+ey*y;let a=cos(t),b=sin(t),w=0;
    for(const c of all){const dx=x-c.x,dy=y-c.y,l=c.g*(dx*c.ux+dy*c.uy),s=dy*c.ux-dx*c.uy,r2=l*l+s*s+1e-9,r=sqrt(r2),p=(l*c.ux-s*c.uy)/r,q=c.q*(l*c.uy+s*c.ux)/r,h=a*p-b*q;b=a*q+b*p;a=h;w+=c.q*c.g*c.v*s/r2}
    oa[e]=a;ob[e]=b;ow[e]=w
   }
  }
  /** Turn every pair by t(x, y) at a rate w(x, y), and multiply how well they agree by f, which changes at a rate g */
  mix(f){
   const {nx,ny,a,b,u,v}=this;for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const o=j*nx+i,[c,s,w,m,dm]=f(this.X(i),this.Y(j)),A=a[o],B=b[o],U=u[o],V=v[o],p=A*c-B*s,q=A*s+B*c;a[o]=p*m;b[o]=q*m;u[o]=(U*c-V*s)*m+p*dm-w*q*m;v[o]=(U*s+V*c)*m+q*dm+w*p*m}
  }
  /** Put in a twist that goes steadily, as if it had always done so */
  put(q,x,y,vx=0,vy=0){
   this.mix((X,Y)=>{const [c,s,w,r]=around(q,X-x,Y-y,vx,vy),m=core(r),later=vx||vy?core(around(q,X-x-vx*1e-3,Y-y-vy*1e-3,vx,vy)[3]):m;return [c,s,w,m,(later-m)/1e-3]});this.charges.push({q,x,y,vx,vy});this.beyond();return this
  }
  /** Put in a beam of light around (x, 0) that goes to the right (way 1) or left (−1). `strong` is how much the pairs turn from place to place where it is strongest. */
  light(strong,x,way=1,{wave=TAU/.5,long=8,wide=9}={}){
   const k=TAU/wave,t=(d,y)=>strong/k*sin(k*d)*exp(-((d/long)**2)/2-(y/wide)**4/2);this.mix((X,Y)=>{const d=X-x,h=t(d,Y);return [cos(h),sin(h),-way*(t(d+1e-3,Y)-t(d-1e-3,Y))/2e-3,1,0]});return this
  }
  stepOn(){
   const {a,b,u,v,fa,fb,nx,ny,dt,edge,much,oa,ob,ow}=this,h=1/6/this.step**2;
   for(let j=0;j<ny;j++){
    const o=j*nx,d=j?-nx:0,t=j<ny-1?nx:0;
    for(let i=0;i<nx;i++){const m=o+i,l=i?-1:0,r=i<nx-1?1:0,A=a[m],B=b[m],s=1-A*A-B*B;
     fa[m]=h*(4*(a[m+l]+a[m+r]+a[m+d]+a[m+t])+a[m+d+l]+a[m+d+r]+a[m+t+l]+a[m+t+r]-20*A)+s*A;
     fb[m]=h*(4*(b[m+l]+b[m+r]+b[m+d]+b[m+t])+b[m+d+l]+b[m+d+r]+b[m+t+l]+b[m+t+r]-20*B)+s*B}
   }
   for(const [x,y] of this.hands){const i0=max(0,floor((x-6-this.x0)/this.step)),i1=min(nx-1,floor((x+6-this.x0)/this.step)),j0=max(0,floor((y-6-this.y0)/this.step)),j1=min(ny-1,floor((y+6-this.y0)/this.step));
    for(let j=j0;j<=j1;j++)for(let i=i0;i<=i1;i++){const m=j*nx+i,w=1.5*exp(-((this.X(i)-x)**2+(this.Y(j)-y)**2)/3);fa[m]-=w*a[m];fb[m]-=w*b[m]}}
   for(let m=0;m<a.length;m++){u[m]+=dt*fa[m];v[m]+=dt*fb[m]}
   for(let e=0;e<edge.length;e++){const m=edge[e],f=dt*much[e],k=1/(1+.6*f);u[m]=(u[m]+f*(-.6*ow[e]*ob[e]+.3*(oa[e]-a[m])))*k;v[m]=(v[m]+f*(.6*ow[e]*oa[e]+.3*(ob[e]-b[m])))*k}
   for(let m=0;m<a.length;m++){a[m]+=dt*u[m];b[m]+=dt*v[m]}
   this.time+=dt;if(++this.n%4===0){this.follow(4*dt);this.beyond()}
  }
  /** Go on by a time t. What is too short for a whole step is kept for the next time. */
  go(t){this.owed+=t;while(this.owed>this.dt-1e-9){this.stepOn();this.owed-=this.dt}return this}
  /** Every place round which the pairs make a whole turn */
  twists(){
   const {a,b,nx,ny,step}=this,out=[],cross=(m,n)=>{const s=a[m]*b[n]-b[m]*a[n];return atan2(s,a[m]*a[n]+b[m]*b[n])};
   for(let j=0;j<ny-1;j++)for(let i=0;i<nx-1;i++){
    const A=j*nx+i,B=A+1,D=A+nx,C=D+1;
    // Nothing can be here unless both a and b change sign
    if((a[A]>0)===(a[B]>0)&&(a[A]>0)===(a[C]>0)&&(a[A]>0)===(a[D]>0)||(b[A]>0)===(b[B]>0)&&(b[A]>0)===(b[C]>0)&&(b[A]>0)===(b[D]>0))continue;
    const q=round((cross(A,B)+cross(B,C)+cross(C,D)+cross(D,A))/TAU);if(!q)continue;let u=.5,v=.5;
    for(let k=0;k<6;k++){const mix=f=>[f[A]*(1-u)*(1-v)+f[B]*u*(1-v)+f[D]*(1-u)*v+f[C]*u*v,(f[B]-f[A])*(1-v)+(f[C]-f[D])*v,(f[D]-f[A])*(1-u)+(f[C]-f[B])*u],[z,zu,zv]=mix(a),[y,yu,yv]=mix(b),det=zu*yv-zv*yu;if(abs(det)<1e-12)break;u-=(z*yv-zv*y)/det;v-=(zu*y-z*yu)/det}
    out.push({q,x:this.X(i+min(1.5,max(-.5,u))),y:this.Y(j+min(1.5,max(-.5,v)))})
   }return out
  }
  outside(x,y){return abs(x)>this.size[0]/2-.7*RIM||abs(y)>this.size[1]/2-.7*RIM}
  /** See where the twists are now and how fast they go. One that has left through an edge goes on steadily, as far as the edges know. */
  follow(dt){
   const fresh=this.twists().filter(t=>!this.outside(t.x,t.y)),keep=[];for(const c of this.gone){c.x+=c.vx*dt;c.y+=c.vy*dt}
   for(const c of this.charges){
    let best=-1,d=3*dt+1;fresh.forEach((t,i)=>{const e=hypot(t.x-c.x,t.y-c.y);if(t.q===c.q&&e<d){d=e;best=i}});
    if(best>=0){const [t]=fresh.splice(best,1),k=min(1,dt/2),vx=c.vx+k*((t.x-c.x)/dt-c.vx),vy=c.vy+k*((t.y-c.y)/dt-c.vy),cut=min(1,.98/max(1e-9,hypot(vx,vy)));Object.assign(c,{x:t.x,y:t.y,vx:vx*cut,vy:vy*cut});keep.push(c);continue}
    c.x+=c.vx*dt;c.y+=c.vy*dt;if(this.outside(c.x,c.y))this.gone.push(c)
   }
   this.charges=[...keep,...fresh.map(t=>({...t,vx:0,vy:0}))]
  }
  /** What the pairs do at (x, y): the way they stand (cosine, sine), how well they agree, and how fast they turn */
  at(x,y){
   const {nx,ny,step}=this,p=min(nx-1.001,max(0,(x-this.x0)/step)),q=min(ny-1.001,max(0,(y-this.y0)/step)),i=floor(p),j=floor(q),f=p-i,g=q-j,m=j*nx+i,get=k=>(k[m]*(1-f)+k[m+1]*f)*(1-g)+(k[m+nx]*(1-f)+k[m+nx+1]*f)*g,a=get(this.a),b=get(this.b),r=max(1e-9,hypot(a,b));return [a/r,b/r,r,(a*get(this.v)-b*get(this.u))/r/r]
  }
  energy(){
   const {a,b,u,v,nx,ny,step}=this,h=1/6/step**2;let e=0;
   for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const m=j*nx+i,l=i?-1:0,r=i<nx-1?1:0,d=j?-nx:0,t=j<ny-1?nx:0,bend=f=>f[m]*h*(4*(f[m+l]+f[m+r]+f[m+d]+f[m+t])+f[m+d+l]+f[m+d+r]+f[m+t+l]+f[m+t+r]-20*f[m]),s=a[m]*a[m]+b[m]*b[m]-1;e+=u[m]*u[m]+v[m]*v[m]-bend(a)-bend(b)+s*s/2}
   return e*step*step/2
  }
 }
 const dice=seed=>()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296};
 /** A wire: charges that go along a line at a steady speed, among as many of the other sign that rest there. The row repeats itself after a length `long`. Its pairs do just what the rule above makes them do around charges that go steadily, so we can write it down. */
 class Wire{
  constructor({sign=1,speed=.2,many=10,long=100,seed=1}={}){const q=dice(seed),row=()=>Array.from({length:many},()=>q()*long);Object.assign(this,{sign,speed,many,long,time:0,moving:row(),resting:row(),g:1/sqrt(1-speed*speed)})}
  go(t){this.time+=t;return this}
  /** Where the charges are now, between −long/2 and long/2 */
  charges(){const f=(x,q)=>({x:x-this.long*round(x/this.long),y:0,q});return [...this.moving.map(x=>f(x+this.speed*this.time,this.sign)),...this.resting.map(x=>f(x,-this.sign))]}
  /** The way the pairs stand at (x, y) as a cosine and sine, and how fast they turn */
  at(x,y){
   const {sign,speed,long,time,g}=this,k=PI/long;let a=1,b=0,w=0;
   const by=(x,y,q,v)=>{const s=sin(k*x),c=cos(k*x),h=k*y,p=s*Math.cosh(h),r=c*Math.sinh(h),l=max(1e-12,hypot(p,r)),P=p/l,Q=q*r/l,A=a*P-b*Q;b=a*Q+b*P;a=A;if(v){const d=max(1e-12,s*s+Math.sinh(h)**2);w+=q*v*k*Math.sinh(h)*Math.cosh(h)/d}};
   for(const m of this.moving)by(x-m-speed*time,y/g,sign,speed);for(const m of this.resting)by(x-m,y,-sign,0);return [a,b,w]
  }
  /** How fast a compass says that the pairs should turn, on average along the wire: half a turn for each charge that goes by */
  compass(y){return Math.sign(y)*this.sign*PI*this.many*this.speed/this.long}
 }
 return {World,Wire,around,wrap,TAU}
})();
