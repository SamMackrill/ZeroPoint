/** Atoms that rush through random light. The same rules as drag.py, with fewer atoms and fewer waves.
 * Lengths are in λ₀, times in T₀, and light speed is 1. An atom at rest swings once every T₀. */
export const DragWorld=(()=>{
 const TAU=2*Math.PI,OWN=TAU,LOSS=1.5,BRAKE=.0125,LOW=.12,HIGH=5,STEP=.04,STRONG=4*BRAKE/Math.PI**2,{sin,cos,exp,tanh,cosh,sqrt,atanh,log,abs,max}=Math;
 /** Random numbers that come out the same for the same seed (mulberry32) */
 const dice=seed=>()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296};
 class Swarm{
  /** `power` says how the energy of a wave grows with its pitch: 0 is warm light, and 1 is the aether's own. `v` is how fast the atoms start, to the right, and `high` is the highest pitch that the light has. */
  constructor({power=1,v=.6,many=60,waves=260,high=HIGH,seed=1}={}){
   const r=dice(seed),octaves=log(high/LOW),row=n=>new Float64Array(n),first=r();
   Object.assign(this,{power,v,many,waves,high,time:0,count:0,w:row(waves),kx:row(waves),ky:row(waves),a:row(waves),phase:row(many*waves),eta:row(many).fill(atanh(v)),x:row(many),q:row(many),s:row(many),u:row(many),ahead:row(many),later:row(many)});
   const start=row(waves);
   for(let i=0;i<waves;i++){const w=this.w[i]=OWN*LOW*exp(octaves*(i+r())/waves),way=TAU*((i*(sqrt(5)-1)/2+first)%1);this.kx[i]=w*cos(way);this.ky[i]=w*sin(way);this.a[i]=sqrt(TAU*octaves/waves*STRONG*w*(w/OWN)**(power-1));start[i]=TAU*r()}
   for(let m=0;m<many;m++){const y=1000*r();for(let i=0;i<waves;i++)this.phase[m*waves+i]=(y*this.ky[i]+start[i])%TAU}
   this.feel()
  }
  /** The light at each atom, and how it changes along x and with time */
  feel(){
   const {many,waves,phase,a,kx,w,u,ahead,later}=this;
   for(let m=0,o=0;m<many;m++){let U=0,A=0,B=0;for(let i=0;i<waves;i++,o++){const p=phase[o],s=a[i]*sin(p);U+=a[i]*cos(p);A-=kx[i]*s;B+=w[i]*s}u[m]=U;ahead[m]=A;later[m]=B}
  }
  /** Half a step's push */
  kick(){const {eta,q,ahead,later}=this;for(let m=0;m<this.many;m++){const e=eta[m],h=e+STEP/4*q[m]*(ahead[m]+tanh(e)*later[m]);eta[m]=e+STEP/2*q[m]*(ahead[m]+tanh(h)*later[m])}}
  advance(steps=1){
   const {many,waves,phase,kx,w,eta,x,q,s,u}=this;
   for(let n=0;n<steps;n++){
    this.kick();
    for(let m=0,o=0;m<many;m++){const d=STEP/cosh(eta[m]),dx=STEP*tanh(eta[m]),fade=exp(-LOSS*d/2);s[m]=(s[m]+d/2*(u[m]-OWN**2*q[m]))*fade;q[m]+=d*s[m];x[m]+=dx;for(let i=0;i<waves;i++,o++)phase[o]+=dx*kx[i]-STEP*w[i]}
    if(++this.count%64===0)for(let o=0;o<phase.length;o++)phase[o]%=TAU;
    this.feel();
    for(let m=0;m<many;m++){const d=STEP/cosh(eta[m]);s[m]=s[m]*exp(-LOSS*d/2)+d/2*(u[m]-OWN**2*q[m])}
    this.kick();this.time=this.count*STEP
   }
  }
  speed(m){return tanh(this.eta[m])}
  /** The speeds that a quarter, half and three quarters of the atoms are below */
  quarters(){const all=[...this.eta].sort((a,b)=>a-b),at=f=>{const i=f*(all.length-1),k=Math.floor(i);return all[k]+(i-k)*((all[k+1]??all[k])-all[k])};return [.25,.5,.75].map(f=>tanh(at(f)))}
  /** Half of the atoms go slower than this, whichever way they go */
  half(){const all=[...this.eta].map(e=>abs(tanh(e))).sort((a,b)=>a-b),n=all.length;return (all[n-1>>1]+all[n>>1])/2}
  /** How far the middle of the swarm has gone */
  middle(){const all=[...this.x].sort((a,b)=>a-b),n=all.length;return (all[n-1>>1]+all[n>>1])/2}
  /** The light round atom m, as the atom would measure it with its own rulers: waves [along, across, strength, where in their swing] */
  round(m){const {waves,phase,kx,ky,w,a,eta}=this,c=cosh(eta[m]),v=tanh(eta[m]),o=m*waves;return Array.from({length:waves},(_,i)=>[c*(kx[i]-v*w[i]),ky[i],a[i],phase[o+i]])}
 }
 /** How strong the light at the atom's own pitch is from each side, next to at rest. `way` is where it comes from, in radians from straight ahead, as the atom sees it. */
 const meets=(power,v,way,high=HIGH)=>{const pitch=(1-v*cos(way))/sqrt(1-v*v);return pitch<high&&pitch>LOW?pitch**(power-1):0};
 /** How fast the light pushes the atom on: how much faster it gets by its own clock, for someone who goes along with it for that moment. Less than nothing is a brake. */
 const rate=(power,v,high=HIGH)=>{
  // The atom meets the highest waves from behind at a far lower pitch, and those from ahead at a far higher one. So we go up to the highest pitch that it can meet.
  const g=1/sqrt(1-v*v),from=log(.01),d=(log(max(100,high*sqrt((1+abs(v))/(1-abs(v)))))-from)/1500,take=[];let sum=0;
  for(let i=0;i<=1500;i++){const p=exp(from+i*d),W=p*OWN;take.push([p,p**(power-1)*LOSS*W**3/((OWN**2-W*W)**2+(LOSS*W)**2)])}
  for(let k=0;k<72;k++){const c=cos((k+.5)*Math.PI/72),f=g*(1+v*c);let part=0;for(const [p,t] of take)if(p*f>LOW&&p*f<high)part+=t;sum+=c*f**(power-1)*part}
  return .5*STRONG*sum*d*TAU/72
 };
 return {Swarm,rate,meets,OWN,LOSS,BRAKE,LOW,HIGH,STEP}
})();
