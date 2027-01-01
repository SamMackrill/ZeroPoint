/** Two electrons that change places. The same rules as in swap.py. Lengths are in radii of a hydrogen atom, except in a row, which is 1 long. */
export const SwapWorld=(()=>{
 const {PI,cos,sin,exp,hypot,acos,max,min,sqrt,round,abs}=Math;
 /** One turn after another, as quaternions. After a whole turn one of these is minus itself. */
 const mul=([a,b,c,d],[e,f,g,h])=>[a*e-b*f-c*g-d*h,a*f+b*e+c*h-d*g,a*g-b*h+c*e+d*f,a*h+b*g-c*f+d*e];
 const turn=([x,y,z],angle)=>{const n=hypot(x,y,z),s=sin(angle/2)/n;return [cos(angle/2),s*x,s*y,s*z]};
 /** Where a turn takes the direction z, and where it takes x */
 const along=([w,x,y,z])=>[2*(x*z+w*y),2*(y*z-w*x),w*w-x*x-y*y+z*z],across=([w,x,y,z])=>[w*w+x*x-y*y-z*z,2*(x*y+w*z),2*(x*z-w*y)];
 const UP=[0,0,1],MANY=40,SPAN=.45;
 /** A row of pairs that hangs down from one ball and comes up to the other. Each pair holds on to how its neighbours are turned. */
 class Row{
  constructor(){this.round=this.left=this.right=0;this.q=Row.plain();this.first=[...this.q[0]];this.last=[...this.q[MANY]];this.pull=[0,0,0]}
  static plain(){return Array.from({length:MANY+1},(_,i)=>turn([0,1,0],PI-PI*i/MANY))}
  step(times=1,h=.24){
   const q=this.q,p=this.pull,n=MANY,gx=SPAN*cos(this.round),gy=SPAN*sin(this.round);q[0]=mul(turn(UP,this.left),this.first);q[n]=mul(turn(UP,this.right),this.last);
   for(let k=0;k<times;k++){
    let sx=0,sy=0,sz=0;for(let i=0;i<=n;i++){const [w,x,y,z]=q[i],m=i&&i<n?1:.5;sx+=m*2*(x*z+w*y);sy+=m*2*(y*z-w*x);sz+=m*(w*w-x*x-y*y+z*z)}
    const a=gx-sx/n,b=gy-sy/n,c=-sz/n;p[0]+=.6*a;p[1]+=.6*b;p[2]+=.6*c;const f=-.5/n,fx=f*(p[0]+14*a),fy=f*(p[1]+14*b),fz=f*(p[2]+14*c);this.gap=hypot(a,b,c);
    let before=q[0];for(let i=1;i<n;i++){
     const [w,x,y,z]=q[i],r=q[i+1],s0=-fx*x-fy*y-fz*z,s1=fx*w+fy*z-fz*y,s2=fy*w+fz*x-fx*z,s3=fz*w+fx*y-fy*x;
     let g0=r[0]+before[0]-2*w-s3,g1=r[1]+before[1]-2*x+s2,g2=r[2]+before[2]-2*y-s1,g3=r[3]+before[3]-2*z+s0;const o=g0*w+g1*x+g2*y+g3*z;
     const A=w+h*(g0-o*w),B=x+h*(g1-o*x),C=y+h*(g2-o*y),D=z+h*(g3-o*z),l=1/sqrt(A*A+B*B+C*C+D*D);before=q[i];q[i]=[A*l,B*l,C*l,D*l]}
   }
   return this
  }
  /** Let the balls change places so often, and turn the left one right round so often */
  move(places=0,left=0,parts=60,each=30){const n=max(1,round(parts*max(abs(places),abs(left),.02)));for(let i=0;i<n;i++){this.round+=places*PI/n;this.left+=left*2*PI/n;this.step(each)}return this}
  /** A little shaking, as by the aether's random light */
  shake(much=.1,dice=Math.random){
   const bell=()=>sqrt(-2*Math.log(1-dice()))*cos(2*PI*dice());for(const m of [1,2,3]){const v=[bell(),bell(),bell(),bell()];for(let i=1;i<MANY;i++){const s=much/m*sin(PI*m*i/MANY);this.q[i]=this.q[i].map((a,k)=>a+s*v[k])}}
   for(let i=1;i<MANY;i++){const l=hypot(...this.q[i]);this.q[i]=this.q[i].map(a=>a/l)}return this
  }
  settle(dice=Math.random,kicks=8,steps=8000){for(let i=0;i<kicks;i++)this.shake(.1,dice).step(300);return this.step(steps)}
  /** What is held in it, next to what one whole turn takes in a straight row */
  held(){let s=0;for(let i=0;i<MANY;i++){const a=this.q[i],b=this.q[i+1];s+=(acos(max(-1,min(1,a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3])))/PI)**2}return s*MANY}
  /** How a wave that goes along the row comes out, next to one along a row that just hangs there: 1, or -1 if it is upside down */
  wave(){let q=Row.plain();if(abs(round(this.round/PI))%2)q=q.map(v=>mul(mul(turn(UP,PI),v),turn(UP,PI)));const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);return Math.sign(dot(q[0],this.q[0])*dot(q[MANY],this.q[MANY]))}
  /** Where the pairs are, the first at 0 */
  places(){const out=[[0,0,0]];for(let i=0;i<MANY;i++){const a=along(this.q[i]),b=along(this.q[i+1]);out.push(out[i].map((v,k)=>v+(a[k]+b[k])/2/MANY))}return out}
 }
 /** The wave of two electrons that are r and s from the nucleus and d from each other. `sign` is what changing places does to it. */
 function wave(rows,sign,r,s,d){let sum=0;for(const [a,b,c,m] of rows)sum+=m*exp(-c*d)*(exp(-a*r-b*s)+sign*exp(-a*s-b*r));return sum}
 /** Points on a slice through the atom where the second electron may be, if the first one is at [x, y] and the nucleus at [0, 0]. Each wanders about by lot, and is more often where the wave is strong. */
 class Cloud{
  constructor(rows,sign,first,many=900,dice=Math.random){this.dice=dice;this.first=first;this.p=Array.from({length:many},()=>{const r=5*sqrt(dice()),a=2*PI*dice();return [r*cos(a),r*sin(a)]});this.set(rows,sign)}
  much([x,y]){const [u,v]=this.first;return wave(this.rows,this.sign,hypot(u,v),hypot(x,y),hypot(x-u,y-v))**2}
  set(rows=this.rows,sign=this.sign,first=this.first){this.rows=rows;this.sign=sign;this.first=first;this.w=this.p.map(q=>this.much(q))}
  step(times=1){const {dice,p,w}=this;for(let k=0;k<times;k++)for(let i=0;i<p.length;i++){const far=dice()<.6?.4:2.2,n=p[i].map(v=>v+far*(dice()+dice()+dice()-1.5)),m=this.much(n);if(m>w[i]*dice()){p[i]=n;w[i]=m}}return this}
 }
 /** How often one electron is r and the other s from the nucleus, whichever way they lie */
 const NODES=[[.9602898565,.1012285363],[.7966664774,.2223810345],[.5255324099,.3137066459],[.1834346425,.3626837834]].flatMap(([x,w])=>[[x,w],[-x,w]]);
 function both(rows,sign,r,s){let sum=0;for(const [z,w] of NODES)sum+=w*wave(rows,sign,r,s,sqrt(max(0,r*r+s*s-2*r*s*z)))**2;return 8*PI*PI*r*r*s*s*sum}
 /** How often the two are nearer than d, from a list of how often they are each tenth of a radius apart */
 function nearer(gaps,d){let s=0;const n=d*10;for(let i=0;i<Math.floor(n);i++)s+=(gaps[i]+gaps[i+1])*.05;return s}
 return {mul,turn,along,across,Row,MANY,SPAN,wave,Cloud,both,nearer};
})();
