/** Charges that go past Fleming's pairs, by the same rules as current.py. A pair is a stick that stays where it is and turns in the plane that holds the wire. Its angle is the way it points, from its minus end to its plus end.
 * The wire lies along y = 0, and charges go to the right at a speed of 1. Lengths are in units of the space between two pairs. Angles grow anticlockwise. */
export const CurrentWorld=(()=>{
 const {sin,cos,sqrt,abs,min,max,floor,round,ceil,exp,hypot,PI}=Math,TAU=2*PI,FINE=1/64;
 /** Random numbers that come out the same for the same seed (mulberry32) */
 const dice=seed=>()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296};
 const wrap=(x,l)=>((x%l)+l)%l;
 /** Where the charges of a row start: evenly spaced, or by chance */
 const row=(gaps,many,length,r)=>gaps==="even"?Array.from({length:many},(_,i)=>(i+.5)*length/many):Array.from({length:many},()=>length*r()).sort((a,b)=>a-b);

 /** Pairs above and below a row of charges.
  * `gaps`: "even" or "random". `kind`: "wire" (resting charges of the other sign, spread evenly, make up for the moving ones) or "beam". `one`: a single charge goes by, once, and the pairs are lined up with it at first.
  * `crowd`: how many charges there are for each unit of length. `pull`: κ, how fast a pair can swing next to a charge, over how fast the charge goes. `twist`: χ, how much neighbours twist each other. */
 class Beside{
  constructor({gaps="random",kind="wire",sign=1,crowd=1,pull=2,twist=0,one=false,length=one?16:64,high=4,seed=1}={}){
   Object.assign(this,{gaps,kind,sign,crowd,pull,twist,one,length,high,time:0,gone:one?-length/2-5:0});const r=dice(seed),n=length*2*high;
   this.charges=one?[0]:row(gaps,max(1,round(crowd*length)),length,r);this.x=new Float64Array(n);this.y=new Float64Array(n);this.angle=new Float64Array(n);this.spin=new Float64Array(n);this.twisted=new Float64Array(n);this.turned=new Float64Array(n);
   // The row moves as one, so its push need only be worked out once, on a fine grid
   if(!one)this.table=Array.from({length:high},(_,j)=>{const m=round(length/FINE),t=new Float64Array(2*m+2);for(let i=0;i<=m;i++){const [ex,ey]=this.sum(i*FINE,j+.5);t[2*i]=ex;t[2*i+1]=ey}return t});
   for(let j=0,k=0;j<2*high;j++)for(let i=0;i<length;i++,k++){this.x[k]=i+.5;this.y[k]=j-high+.5;const [ex,ey]=this.push(this.x[k],this.y[k]);this.angle[k]=one?Math.atan2(ey,ex):TAU*r()+(sign<0?PI:0)}
   this.step=min(.02,.04/pull/sqrt(max(1,crowd)),twist?.1/twist:1);this.near=[];for(let a=-3;a<=3;a++)for(let b=-3;b<=3;b++)if((a||b)&&a*a+b*b<9.5){const d=hypot(a,b);this.near.push([a,b,a/d,b/d,d**-3])}
   this.feel()
  }
  /** Where the charges are by now. In a single pass, x = 0 is the middle of the picture. */
  places(){return this.one?[this.length/2+this.gone]:this.charges.map(x=>wrap(x+this.gone,this.length))}
  /** What a row that hasn't moved yet pushes with at (x, y). It goes on for ever, and we take in all charges up to half a length to either side. */
  sum(x,y){
   let ex=0,ey=0;const L=this.length,s=this.sign;for(const c of this.charges){const d=wrap(x-c+L/2,L)-L/2,q=s/(d*d+y*y)**1.5;ex+=q*d;ey+=q*y}
   if(this.kind==="wire")ey-=s*this.charges.length/(y*sqrt(L*L/4+y*y));return [ex,ey]
  }
  /** What the charges push with at (x, y) by now */
  push(x,y){
   if(this.one){const dx=x-this.length/2-this.gone,q=this.sign/(dx*dx+y*y)**1.5;return [q*dx,q*y]}
   const t=this.table[abs(y)-.5],u=wrap(x-this.gone,this.length)/FINE,i=floor(u),f=u-i;return [t[2*i]*(1-f)+t[2*i+2]*f,(t[2*i+1]*(1-f)+t[2*i+3]*f)*(y<0?-1:1)]
  }
  feel(){
   const {x,y,angle,twisted,length:L,near}=this,rows=2*this.high,p2=this.pull**2,t2=this.twist**2;
   for(let k=0;k<x.length;k++){
    const [ex,ey]=this.push(x[k],y[k]),c=cos(angle[k]),s=sin(angle[k]);let u=p2*ex,v=p2*ey;
    if(t2){const i=k%L,j=(k-i)/L;for(const [a,b,nx,ny,w] of near){const m=j+b;
     // Pairs twist each other across the wire as well
     if(m<0||m>=rows)continue;const q=angle[m*L+wrap(i+a,L)],px=cos(q),py=sin(q),d=3*(px*nx+py*ny);u+=t2*w*(d*nx-px);v+=t2*w*(d*ny-py)}}
    twisted[k]=v*c-u*s
   }
  }
  /** Go on by a time dt */
  advance(dt){
   const n=max(1,ceil(dt/this.step-1e-9)),h=dt/n,{angle,spin,twisted,turned}=this,keep=this.one?1:exp(-.03*h);
   for(let k=0;k<n;k++){
    for(let i=0;i<angle.length;i++){spin[i]+=twisted[i]*h/2;angle[i]+=spin[i]*h;turned[i]+=spin[i]*h}
    this.gone+=h;this.time+=h;this.feel();for(let i=0;i<angle.length;i++)spin[i]=(spin[i]+twisted[i]*h/2)*keep
   }
   return this
  }
  /** Forget how far the pairs have turned */
  mark(){this.turned.fill(0);this.since=this.time;return this}
  /** How fast each row turns on average, from the bottom to the top, since the last mark. Anticlockwise counts as plus. */
  rates(){const t=this.time-(this.since??0);return Array.from({length:2*this.high},(_,j)=>{let s=0;for(let i=0;i<this.length;i++)s+=this.turned[j*this.length+i];return {y:j-this.high+.5,rate:t>0?s/this.length/t:0}})}
  /** What a compass feels at a distance y from the wire: 2I/y, in the units of the push. Plus is out of the picture. */
  compass(y){return this.one?0:2*this.sign*this.charges.length/this.length/y}
 }

 /** Charges that go up through a field of pairs that spin already. Each of `many` charges has a field of its own, with phases that go by chance. */
 class Through{
  constructor({sign=1,spin=1,pull=1.4,speed=1,give=.006,wide=8,tall=14,many=40,seed=1}={}){
   Object.assign(this,{sign,spin,pull,speed,give,wide,tall,many,time:0,step:.02});const r=dice(seed),n=this.pairs=wide*tall;this.angle=new Float64Array(n*many);this.w=new Float64Array(n*many).fill(spin);for(let i=0;i<n*many;i++)this.angle[i]=TAU*r();
   this.at=Array.from({length:many},()=>({x:0,y:-4,u:0,v:speed}));this.trails=this.at.map(q=>[[q.x,q.y]])
  }
  place(k){return [k%this.wide-this.wide/2+.5,floor(k/this.wide)+.5]}
  /** Has a charge left the picture? */
  left(q){return q.y>this.tall+3||abs(q.x)>this.wide}
  /** All have left it, or one is stuck among the pairs and won't */
  get over(){return this.time>60||this.at.every(q=>this.left(q))}
  advance(dt){
   const n=max(1,ceil(dt/this.step-1e-9)),h=dt/n,p2=this.pull**2,{pairs,angle,w,sign:s}=this;
   for(let k=0;k<n;k++){this.at.forEach((q,m)=>{
    let fx=0,fy=0;for(let i=0;i<pairs;i++){const o=m*pairs+i,[X,Y]=this.place(i),dx=X-q.x,dy=Y-q.y,r2=dx*dx+dy*dy+.03,r3=r2*sqrt(r2);angle[o]+=w[o]*h;const c=cos(angle[o]),d=sin(angle[o]),a=3*(c*dx+d*dy)/r2;w[o]+=p2*s*(dy*c-dx*d)/r3*h;fx+=s*(a*dx-c)/r3;fy+=s*(a*dy-d)/r3}
    q.u+=this.give*fx*h;q.v+=this.give*fy*h;q.x+=q.u*h;q.y+=q.v*h;const t=this.trails[m],l=t.at(-1);if(!this.left({x:l[0],y:l[1]})&&hypot(q.x-l[0],q.y-l[1])>.12){t.push([q.x,q.y]);if(t.length>500)this.trails[m]=t.filter((_,i)=>i%2===0||i===t.length-1)}});this.time+=h}
   return this
  }
  /** How far to the side the charges are by now, on average */
  get aside(){return this.at.reduce((a,q)=>a+q.x,0)/this.many}
 }
 /** Where a magnet's field, out of the picture if it is plus, would send a charge that goes up from (0, −4): along a circle that begins where the pairs do */
 const magnet=(sign,field,speed=1,tall=14)=>{const out=[[0,-4],[0,0]];let x=0,y=0,u=0,v=speed;for(let k=0;k<4000&&y<tall+3&&abs(x)<12&&y>-4;k++){const a=y<tall?sign*field*.01:0,p=u*cos(a)+v*sin(a);v=v*cos(a)-u*sin(a);u=p;x+=u*.01;y+=v*.01;if(k%10===9)out.push([x,y])}return out};

 /** James Clerk Maxwell's picture of 1861, in our own terms. Pairs lean, and wheels between them spin. A wheel is sped up by the leans round it, and a pair leans more if the wheels on its two sides spin differently.
  * These are Maxwell's equations on a cut through a round wire, with light speed 1. The charges start on top of resting ones of the other sign, and set off gently. */
 class Wheels{
  constructor({gaps="random",sign=1,crowd=1,speed=.3,length=12,high=5,cell=.1,seed=1}={}){
   const n=round(length/cell),m=round(high/cell);Object.assign(this,{sign,crowd,speed,length,high,cell,n,m,time:0,dt:cell/2});this.ex=new Float64Array(n*(m+1));this.er=new Float64Array(n*m);this.b=new Float64Array(n*m);this.angle=new Float64Array(n*m);
   this.start=row(gaps,max(1,round(crowd*length)),length,dice(seed));this.charges=[...this.start];this.past=this.beyond()
  }
  /** How much charge has gone past each face between two cells. Each charge is smeared over a cell and a half. */
  beyond(){const {n,cell,length:L}=this,out=new Float64Array(n);for(const x of this.charges)for(let i=0;i<n;i++){const d=(wrap(x-(i+.5)*cell+L/2,L)-L/2)/(1.5*cell);out[i]+=d>4?.5:d<-4?-.5:.5*Math.tanh(1.2*d)}return out}
  tick(){
   const {n,m,cell:c,dt,ex,er,b,angle,length:L}=this,f=dt/c,v=this.speed*min(1,this.time/4);
   for(let k=0;k<this.charges.length;k++)this.charges[k]=wrap(this.charges[k]+v*dt,L);const now=this.beyond(),old=ex.slice((m-1)*n,m*n);
   for(let j=0;j<m;j++)for(let i=0;i<n;i++){const o=j*n+i;b[o]+=f*(ex[o+n]-ex[o]-er[j*n+(i+1)%n]+er[o])}
   for(let i=0;i<n;i++){const flow=now[i]-this.past[i];ex[i]+=4*f*b[i]-16*this.sign*(flow-round(flow))/(c*c)}
   for(let j=1;j<m;j++)for(let i=0;i<n;i++){const o=j*n+i;ex[o]+=f*((j+.5)*b[o]-(j-.5)*b[o-n])/j}
   for(let j=0;j<m;j++)for(let i=0;i<n;i++){const o=j*n+i;er[o]-=f*(b[o]-b[j*n+(i+n-1)%n]);angle[o]+=b[o]*dt}
   // Let light out at the top
   for(let i=0;i<n;i++)ex[m*n+i]=old[i]+(dt-c)/(dt+c)*(ex[(m-1)*n+i]-ex[m*n+i]);
   this.past=now;this.time+=dt
  }
  /** Go on by dt. What is too short for a whole step is kept for the next time. */
  advance(dt){this.owed=(this.owed??0)+dt;while(this.owed>this.dt-1e-9){this.tick();this.owed-=this.dt}return this}
  cellAt(x,r){return [min(this.m-1,floor(abs(r)/this.cell))*this.n+floor(wrap(x,this.length)/this.cell)]}
  /** The lean of the pair at (x, y) */
  lean(x,y){const o=this.cellAt(x,y)[0];return [(this.ex[o]+this.ex[o+this.n])/2,(this.er[o]+this.er[o-o%this.n+(o%this.n+1)%this.n])/2*(y<0?-1:1)]}
  /** How fast the wheel at (x, y) spins, and how far it has turned. Plus is anticlockwise. */
  wheel(x,y){const o=this.cellAt(x,y)[0],s=y<0?-1:1;return {spin:s*this.b[o],angle:s*this.angle[o]}}
  /** The mean spin of the wheels at this distance above the wire */
  mean(r){const j=min(this.m-1,floor(r/this.cell));let s=0;for(let i=0;i<this.n;i++)s+=this.b[j*this.n+i];return s/this.n}
  /** What a compass says at this distance, once the current is steady */
  compass(r){return 2*this.sign*this.charges.length/this.length*this.speed/r}
 }
 return {Beside,Through,Wheels,magnet}
})();
