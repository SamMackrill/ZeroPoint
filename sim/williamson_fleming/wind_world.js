/** A flash of light in a room of mirrors that rushes through a resting aether. The same rules as wind.py.
 * Lengths are in λ₀, times in T₀, and light speed next to the aether is 1. We go along with the room, so the aether blows through it from right to left. */
export const WindWorld=(()=>{
 const ROOM=3,WALL=160,SKIN=.04,LAMP=.08,BLINK=.28,START=1.1,EDGE=2.4,SOAK=5,ARC=.4,{sqrt,exp,hypot,cos,sin,max,min,round}=Math;
 class Room{
  /** `v` is how fast it goes, to the right. `shape` is how long and wide it is and how fast its clocks are, next to at rest.
   * `arms` is null for mirrors all round, or how far each arm is turned from the way the room goes, in radians, as it is at rest. */
  constructor({v=0,shape=[1,1,1],arms=null,h=1/24}={}){
   const [long,wide,pace]=shape,n=2*round((ROOM*max(long,wide)+(arms?EDGE:.4))/h),row=n+4,many=row*row,own=()=>new Float64Array(many);
   Object.assign(this,{v,long,wide,pace,arms,h,n,row,step:.5*h,time:0,u:own(),p:own(),wall:own(),soak:own(),lamp:[],seen:[]});
   this.k=Array.from({length:4},()=>[own(),own()]);this.w=[own(),own()];
   for(let i=0;i<n;i++)for(let j=0;j<n;j++){
    const A=this.x(i)/long,B=this.x(j)/wide,far=hypot(A,B),m=(i+2)*row+j+2;let wall=WALL/(1+exp(-(far-ROOM)/SKIN)),soak=0;
    if(arms){const c=max(...arms.map(a=>(A*cos(a)+B*sin(a))/max(far,1e-9))),open=1/(1+exp((c-cos(ARC))/.02));wall*=1-open;soak=SOAK*min(1,max(0,(far-ROOM)/EDGE))**2*open}
    this.wall[m]=wall;this.soak[m]=soak;const l=exp(-far*far/2/LAMP**2)/LAMP**2;if(l>1e-6)this.lamp.push([m,l,long<1?v*A:0])
   }
  }
  x(i){return (i+.5-this.n/2)*this.h}
  /** The room's own time */
  get own(){return this.time*this.pace}
  /** How hard the lamp drives the light. `late` is how much later that part of the lamp is than its middle. */
  flash(time,late){const q=(time*this.pace-late-START)/BLINK;return (1-q*q)*exp(-q*q/2)}
  /** How fast it all changes: u is the light, and p how fast it changes for someone who stays with the aether */
  change(u,p,U,P,time){
   const {n,row,v,h,wall,soak}=this,a=v/12/h,b=1/12/h/h;
   for(let i=2;i<n+2;i++)for(let m=i*row+2,end=m+n;m<end;m++){
    const s=soak[m],w=u[m];
    U[m]=a*(8*(u[m+row]-u[m-row])-u[m+2*row]+u[m-2*row])+p[m]-s*w;
    P[m]=a*(8*(p[m+row]-p[m-row])-p[m+2*row]+p[m-2*row])+b*(16*(u[m+row]+u[m-row]+u[m+1]+u[m-1])-u[m+2*row]-u[m-2*row]-u[m+2]-u[m-2]-60*w)-wall[m]*w-s*p[m]
   }
   if(time*this.pace<START+8*BLINK)for(const [m,l,late] of this.lamp)P[m]+=l*this.flash(time,late)
  }
  advance(steps=1){
   const {u,p,k,w,step:d}=this,many=u.length;
   for(let s=0;s<steps;s++){
    this.change(u,p,...k[0],this.time);
    for(let c=1;c<4;c++){const [a,b]=k[c-1],f=c<3?d/2:d;for(let m=0;m<many;m++){w[0][m]=u[m]+f*a[m];w[1][m]=p[m]+f*b[m]}this.change(...w,...k[c],this.time+f)}
    const [[a,A],[b,B],[c,C],[e,E]]=k;for(let m=0;m<many;m++){u[m]+=d/6*(a[m]+2*(b[m]+c[m])+e[m]);p[m]+=d/6*(A[m]+2*(B[m]+C[m])+E[m])}
    this.time+=d;this.seen.push([this.own,this.light(0,0)])
   }
  }
  /** How strong the light is at a place in the room */
  light(x,y){const {u,row,h,n}=this,a=x/h+n/2+1.5,b=y/h+n/2+1.5,i=Math.floor(a),j=Math.floor(b);if(i<0||j<0||i>n+2||j>n+2)return 0;const f=a-i,g=b-j,m=i*row+j;return (1-f)*((1-g)*u[m]+g*u[m+1])+f*((1-g)*u[m+row]+g*u[m+row+1])}
 }
 /** How long light takes to a mirror and back, in a straight line. At rest the mirror is `turn` radians from the way the room goes. */
 const trip=(v,[long,wide],turn=0)=>{const a=ROOM*long*cos(turn),b=ROOM*wide*sin(turn);return 2*sqrt((a*a+b*b)*(1-v*v)+a*a*v*v)/(1-v*v)};
 return {Room,trip,ROOM,START,BLINK,ARC}
})();
