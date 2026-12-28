/** A ball that turns in an aether of pairs, by the same rules as belt.py. The pairs stay in their places and only turn, and all those at the same distance from the middle of the ball are turned alike.
 * "flat": pairs can only turn the way the ball does. "line": they can turn any way, and want to point where their neighbours point. "hold": they can turn any way, and want to stay as they are compared with their neighbours.
 * Lengths are in units of the ball's radius, and light speed is 1. Angles grow anticlockwise. */
export const BeltWorld=(()=>{
 const {sin,cos,sqrt,log,max,min,PI}=Math,TAU=2*PI,FULL=2*PI*PI,SIZE={flat:1,line:3,hold:4};
 const dice=seed=>()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296};
 class Aether{
  constructor(kind="hold",{cell=.06,wide=.3,far=30,shake=1e-3,heft=1,seed=1}={}){
   // Steps wider than `wide` would throw the short waves back
   const r=[1];while(r.at(-1)<far)r.push(r.at(-1)+min(cell*r.at(-1),wide));const n=r.length,d=SIZE[kind],edge=i=>i===0?r[0]:i===n?r[n-1]:sqrt(r[i]*r[i-1]);
   Object.assign(this,{kind,n,d,r:Float64Array.from(r),shake:kind==="flat"?0:shake,heft,scale:kind==="hold"?.5:1,dt:.4*cell,time:0,at:0,pace:0,owed:0,rest:kind==="flat"?0:1});
   this.link=Float64Array.from({length:n-1},(_,i)=>1/(1/r[i]-1/r[i+1]));this.mass=Float64Array.from(r,(_,i)=>(edge(i+1)**3-edge(i)**3)/3);
   this.u=new Float64Array(n*d);this.v=new Float64Array(n*d);this.f=new Float64Array(n*d);if(this.rest)for(let i=0;i<n;i++)this.u[i*d]=1;
   const q=dice(seed);let kept=null;this.normal=()=>{if(kept!==null){const k=kept;kept=null;return k}const a=sqrt(-2*log(1-q())),b=TAU*q();kept=a*sin(b);return a*cos(b)}
  }
  /** How far the ball has turned, in turns */
  get turns(){return this.at/TAU}
  /** How hard the pairs turn the ball, anticlockwise, over 4π */
  pull(){
   const {u,d,at,scale:s}=this;if(d===1)return this.link[0]*(u[1]-u[0]);const a=s*at;return this.link[0]*((u[d]-u[0])*-sin(a)+(u[d+1]-u[1])*cos(a))/s
  }
  /** What the twist holds, next to what one whole turn costs flat pairs at rest */
  energy(){
   const {u,d,n,link,r,rest}=this;let e=0;for(let i=0;i<n-1;i++){let q=0;for(let k=0;k<d;k++){const w=u[(i+1)*d+k]-u[i*d+k];q+=w*w}e+=link[i]*q}
   for(let k=0;k<d;k++){const w=u[(n-1)*d+k]-(k?0:rest);e+=r[n-1]*w*w}return e/2/this.scale**2/FULL
  }
  /** The largest angle between neighbours, among the turnings there are. The grid can't follow if it nears π. */
  strain(){
   const {u,d,n}=this;let most=0;for(let i=0;i<n-1;i++){let q=0;for(let k=0;k<d;k++)q+=(u[(i+1)*d+k]-u[i*d+k])**2;most=max(most,q)}return d===1?sqrt(most):2*Math.asin(min(1,sqrt(most)/2))
  }
  /** How far the pairs have tipped over sideways, out of the way that the ball turns: 0 if they haven't, and up to 1 */
  aside(){const {u,d,n}=this;let most=0;if(d>1)for(let i=0;i<n;i++)most=max(most,Math.hypot(u[i*d+2],d>3?u[i*d+3]:0));return most}
  /** One step. The ball turns at `pace`, or by itself if there is none. */
  step(pace){
   const {u,v,f,d,n,link,mass,dt,scale:s,rest}=this,R=this.r[n-1];if(pace===undefined)this.pace+=dt*this.pull()/this.heft;else this.pace=pace;
   f.fill(0);for(let i=0;i<n-1;i++)for(let k=0;k<d;k++){const w=link[i]*(u[(i+1)*d+k]-u[i*d+k]);f[i*d+k]+=w;f[(i+1)*d+k]-=w}
   for(let k=0;k<d;k++)f[(n-1)*d+k]-=R*(u[(n-1)*d+k]-(k?0:rest));this.at+=this.pace*dt;const a=s*this.at,hit=this.shake*sqrt(dt);
   for(let i=0;i<n;i++){
    const m=mass[i],soak=i===n-1?1+dt*R*R/m:1,knock=hit/sqrt(m);let along=0,over=-1;const o=i*d;
    // f holds the new turning from here on
    for(let k=0;k<d;k++){let w=(v[o+k]+dt*f[o+k]/m)/soak;if(hit)w+=knock*this.normal();const p=u[o+k]+dt*w;f[o+k]=p;along+=p*u[o+k];over+=p*p}
    if(d>1){const q=sqrt(max(0,along*along-over))-along;for(let k=0;k<d;k++)f[o+k]+=q*u[o+k]}
   }
   if(d===1)f[0]=this.at;else{f.fill(0,0,d);f[0]=cos(a);f[1]=sin(a)}
   for(let i=0;i<n*d;i++){v[i]=(f[i]-u[i])/dt;u[i]=f[i]}this.time+=dt
  }
  /** Go on by a time t. What is too short for a whole step is kept for the next time. */
  advance(t,pace){this.owed+=t;while(this.owed>this.dt-1e-9){this.step(pace);this.owed-=this.dt}return this}
  /** How a pair at a distance r is turned, as a rotation in space (a quaternion w, x, y, z, with z the way the ball's axis points). For "line" it is the shortest turn from where the pair pointed at first to where it points now. */
  turning(r){
   const {u,d,n,r:R}=this;let i=0,o=n-1;while(o-i>1){const m=i+o>>1;if(R[m]>r)o=m;else i=m}const g=min(1,max(0,(r-R[i])/(R[o]-R[i]))),at=k=>u[i*d+k]*(1-g)+u[(i+1)*d+k]*g;
   if(d===1){const fade=min(1,R[n-1]/r),a=at(0)*fade/2;return [cos(a),0,0,sin(a)]}
   if(d===4){const q=[at(0),at(2),at(3),at(1)],l=Math.hypot(...q);return q.map(p=>p/l)}
   // From (1, 0, 0) to (a, b, c)
   const a=at(0),b=at(1),c=at(2),l=Math.hypot(a,b,c),w=1+a/l,m=Math.hypot(w,b/l,c/l);return m<1e-6?[0,0,0,1]:[w/m,0,-c/l/m,b/l/m]
  }
 }
 /** Turns the point p by the rotation q */
 const turn=([w,x,y,z],[a,b,c])=>{const s=2*(y*c-z*b),t=2*(z*a-x*c),u=2*(x*b-y*a);return [a+w*s+y*u-z*t,b+w*t+z*s-x*u,c+w*u+x*t-y*s]};
 /** What the twist holds at least after so many turns, by the geometry alone */
 const lowest=(kind,turns)=>{const t=Math.abs(turns);if(kind==="flat")return t*t;const p=kind==="line"?1:2,a=t%p;return min(a,p-a)**2};
 return {Aether,turn,lowest,TAU}
})();
