/** Photons on their way through two slits, worked out as you watch by the same rules as slits.py: a wave that goes everywhere, and a centre that goes where the energy goes.
 * Lengths are in waves and times in turns, so light speed is 1. The wall is at x = 0, the lamp at −FROM and the screen at TO. */
export const SlitsWorld=(()=>{
 const TAU=2*Math.PI,FROM=6,TO=10,PULSE=2,RING=1,DEEP=1,CORE=.13,EDGE=1.5,HALF=9,LEFT=FROM+2.5+EDGE,{sin,cos,exp,sqrt,abs,min,max,round,floor,sign,hypot,PI}=Math;
 /** Random numbers that come out the same for the same seed (mulberry32) */
 const dice=seed=>()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296};
 const lamp=t=>sin(TAU*t)*exp(-(((t-3*PULSE)/PULSE)**2)/2);
 /** One pulse of light, and the centres of `photons` photons that take no notice of each other. With `aim` we only take those that head for a slit, or miss it by up to that many degrees. `leave` says when the energy leaves the lamp: the time by which each hundredth of it has gone. */
 class Shine{
  constructor({apart=3,wide=1,shut="",glass=0,side=1,how="flow",hop=.5,photons=0,fan=25,aim=null,seed=1,leave=null,cells=16}={}){
   const h=1/cells,nx=round((LEFT+TO+1+EDGE)*cells)+1,ny=2*round((HALF+EDGE)*cells)+1,dt=h/2/max(1,side/1.2),N=nx*ny,make=()=>new Float32Array(N),ramp=q=>min(1,max(0,q))**2;
   Object.assign(this,{apart,wide,shut,side,how,hop,h,nx,ny,dt,now:make(),old:make(),next:make(),black:make(),dense:new Float32Array(N).fill(1),P:make(),Q:make(),R:make(),lit:new Float64Array(ny),time:0,steps:0,fastest:0,cells});
   this.lampAt=round((LEFT-FROM)*cells)+(ny-1)/2*nx;this.screenAt=round((LEFT+TO)*cells);
   for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){
    const x=i*h-LEFT,y=j*h-HALF-EDGE,k=j*nx+i,slit=this.slit(y),front=x>-DEEP-1e-9&&x<1e-9;let b=9*max(ramp((EDGE-LEFT-x)/EDGE),ramp((x-TO-1)/EDGE),ramp((abs(y)-HALF)/EDGE)),keep=1;
    if(front&&!slit){b+=14*ramp((x+DEEP)/DEEP);if(x>-CORE)keep=0}
    if(front&&slit===1&&glass)this.dense[k]=(1+glass/DEEP)**2;
    const half=b*dt/2;this.black[k]=b;this.P[k]=2*keep/(1+half);this.Q[k]=keep*(1-half)/(1+half);this.R[k]=keep*(dt/h)**2/this.dense[k]/(1+half)
   }
   const r=dice(seed);this.chance=r;this.centres=Array.from({length:photons},()=>{let a;do a=(2*r()-1)*fan*PI/180;while(aim!=null&&!this.heads(a,aim*PI/180));const q=100*r(),f=floor(q),t=leave[f]+(q-f)*(leave[min(100,f+1)]-leave[f]);return {x:-FROM+RING*cos(a),y:RING*sin(a),cx:cos(a),cy:sin(a),go:t,end:"",slit:0,hit:0,when:0,s:[0,0,0,0]}})
  }
  /** Whether a centre that starts out at this angle heads for an open slit, or misses it by no more than `near` */
  heads(a,near){return [1,-1].some(k=>this.shut!==(k>0?"upper":"lower")&&a<=Math.atan((k*this.apart+this.wide)/2/FROM)+near&&a>=Math.atan((k*this.apart-this.wide)/2/FROM)-near)}
  /** Which slit is at y: 1 for the upper one, −1 for the lower one, 0 for the wall */
  slit(y){for(const k of [1,-1])if(this.shut!==(k>0?"upper":"lower")&&abs(y-k*this.apart/2)<=this.wide/2+1e-9)return k;return 0}
  /** The pulse has gone by */
  get over(){return this.time>FROM+TO+6*PULSE+4}
  /** Every photon has ended somewhere */
  get done(){return this.centres.every(c=>c.end)}
  /** The energy at a place between cells, where it goes, and how much of it black things take */
  at(x,y){
   const {now:a,old:b,next:c,nx,ny,h,dt,black,dense}=this,q=this.side**2,p=min(nx-3,max(1,(x+LEFT)/h)),s=min(ny-3,max(1,(y+HALF+EDGE)/h)),i=floor(p),j=floor(s);let u=0,X=0,Y=0,lost=0;
   for(let m=0;m<2;m++)for(let n=0;n<2;n++){const w=(n?p-i:1-p+i)*(m?s-j:1-s+j),k=(j+m)*nx+i+n,t=(c[k]-b[k])/2/dt,gx=(a[k+1]-a[k-1])/2/h,gy=(a[k+nx]-a[k-nx])/2/h,tt=dense[k]*t*t;u+=w*(tt+gx*gx+q*gy*gy)/2;X-=w*t*gx;Y-=w*q*t*gy;lost+=w*black[k]*tt}
   return [u+1e-300,X,Y,lost]
  }
  advance(steps=1){
   const {nx,ny,P,Q,R,h,dt,screenAt:s,lit}=this,q=this.side**2;
   for(let n=0;n<steps;n++){
    const a=this.now,b=this.old,c=this.next;
    for(let j=1;j<ny-1;j++)for(let k=j*nx+1,e=k+nx-2;k<e;k++)c[k]=P[k]*a[k]-Q[k]*b[k]+R[k]*(a[k+1]+a[k-1]-2*a[k]+q*(a[k+nx]+a[k-nx]-2*a[k]));
    c[this.lampAt]+=R[this.lampAt]*lamp(this.time);
    for(let j=0,k=s;j<ny;j++,k+=nx)lit[j]-=(c[k]-b[k])/2*(a[k+1]-a[k-1])/2/h;
    for(const z of this.centres)if(!z.end&&z.go<=this.time)this.hand(z);
    this.old=a;this.now=c;this.next=b;this.time+=dt;this.steps++
   }
  }
  /** Hand one centre on */
  hand(z){
   const {dt,how,hop}=this;let {x,y}=z,X=x,Y=y;
   if(how==="straight"){X+=z.cx*dt;Y+=z.cy*dt}
   else{
    const [u,sx,sy,lost]=this.at(x,y),vx=sx/u,vy=sy/u;this.fastest=max(this.fastest,hypot(vx,vy/this.side));
    if(this.chance()<lost/u*dt){z.end=abs(x)<1.2*DEEP?"wall":"edge";return}
    if(how==="flow"){X+=vx*dt;Y+=vy*dt}
    else{const s=z.s;s[0]+=sx;s[1]+=sy;s[2]+=u;s[3]+=dt;if(s[3]>=hop-1e-9){X+=hop*s[0]/s[2];Y+=hop*s[1]/s[2];z.s=[0,0,0,0]}}
   }
   if(x<-CORE/2&&X>=-CORE/2){const w=y+(Y-y)*(-CORE/2-x)/(X-x);z.slit=this.slit(w);if(!z.slit){z.end="wall";z.x=-CORE/2;z.y=w;return}}
   if(x<TO&&X>=TO){const p=(TO-x)/(X-x);z.end="screen";z.hit=y+p*(Y-y);z.when=this.time+p*dt;X=TO;Y=z.hit}
   z.x=X;z.y=Y
  }
  /** How much light has got to each strip of the screen, `wide` waves across */
  strips(wide=.25){const n=round(2*HALF/wide),out=new Array(n).fill(0);for(let j=0;j<this.ny;j++)for(const q of [-.25,.25]){const i=floor(((j+q)*this.h-EDGE)/wide);if(i>=0&&i<n)out[i]+=this.lit[j]*this.h/2}return out}
 }
 /** Where the bright fringe next to the middle is, from strips of light */
 const fringe=(light,wide=.25)=>{const n=light.length,v=light.map((x,i)=>(x+light[n-1-i])/2),top=max(...v);for(let i=n/2+2;i<n-1;i++)if(v[i-1]<v[i]&&v[i]>=v[i+1]&&v[i]>.1*top)return (i+.5-n/2+(v[i-1]-v[i+1])/(v[i-1]-2*v[i]+v[i+1])/2)*wide;return null};
 return {Shine,fringe,FROM,TO,HALF,DEEP,CORE,EDGE,LEFT}
})();
