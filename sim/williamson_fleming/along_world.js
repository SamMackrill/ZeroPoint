/** A charge with a wave in it that we push along, by the same rules as along.py. Two far-off plates make an even electric field, and that pushes the charge. The grid steps along with it, but the pairs stay where they are and hand everything on.
 * The wave has a clock of its own: how far its pairs have turned. When it goes along, those in front are behind those at the back. */
export const AlongWorld=(()=>{
 const {sqrt,cos,sin,hypot,atan2,round,PI}=Math,TAU=2*PI,wrap=a=>a-TAU*round(a/TAU);
 class World extends BothWorld.World{
  constructor(how){super(how);this.plates=[0,0,0];this.lag=[0,0,0];this.given=0;this.seen_=[]}
  /** The field of the plates goes through every square that sticks out as well */
  beyond(){super.beyond();const {plates,out,push}=this;if(!plates)return;for(let k=0;k<out.length;k++){const a=out[k][1],b=out[k][2],f=((a+1)%3===b?1:-1)*plates[3-a-b];push[k]+=out[k][3]?f:-f}}
  /** Where the charge is, from where it began */
  where(){return this.charges[0].x.map((v,a)=>v+this.slid[a])}
  speed(){return hypot(...this.charges[0].v)}
  /** Things that go along are shorter that way, by this much */
  short(){return sqrt(1-Math.min(.96,this.speed()**2))}
  /** How far the pairs at a site have turned, as far as we can tell, and how surely. We look at them as the wave has turned them, so the wheels don't matter. At rest they would then point away from the middle, all turned by the same. */
  turnedAt(i,o){
   const {p,charges:[c]}=this,q=this.pointing(i,0,this.seen_),x=this.place(i),d=[x[0]-c.x[0],x[1]-c.x[1],x[2]-c.x[2]],v=c.v,v2=v[0]*v[0]+v[1]*v[1]+v[2]*v[2];
   if(v2>1e-8){const k=(1/sqrt(1-Math.min(v2,.96))-1)/v2*(d[0]*v[0]+d[1]*v[1]+d[2]*v[2]);for(let a=0;a<3;a++)d[a]+=k*v[a]}
   const r=hypot(d[0],d[1]),R=hypot(r,d[2])||1,l=hypot(q[0],q[1]);o[0]=atan2(q[1],q[0])-atan2(d[1],d[0]);o[1]=r/R*l*sqrt(p[3*i]**2+p[3*i+1]**2+p[3*i+2]**2);return o
  }
  /** The clock of the wave: how far all of it has turned, and how much further behind it is for each step along x, y and z */
  clock(){
   const {sites,half,lag}=this,at=[],o=[0,0],mid=this.charges[0].x;let most=0;for(let i=0;i<sites;i++){const q=this.much(i);if(q>most)most=q}
   for(let i=0;i<sites;i++){const q=this.much(i);if(q<.02*most)continue;const x=this.place(i);if(x.some((v,a)=>Math.abs(v)>half[a]-5))continue;this.turnedAt(i,o);const w=q*o[1];if(w>0)at.push([o[0],w,x[0]-mid[0],x[1]-mid[1],x[2]-mid[2]])}
   let turn=0;
   for(let n=0;n<12;n++){
    let c=0,s=0;for(const [f,w,x,y,z] of at){const a=f+lag[0]*x+lag[1]*y+lag[2]*z;c+=w*cos(a);s+=w*sin(a)}turn=atan2(s,c);
    const t=[0,0,0],b=[1e-12,1e-12,1e-12];let far=0;for(const q of at){const a=wrap(q[0]+lag[0]*q[2]+lag[1]*q[3]+lag[2]*q[4]-turn);for(let k=0;k<3;k++){t[k]-=q[1]*a*q[k+2];b[k]+=q[1]*q[k+2]**2}}
    for(let k=0;k<3;k++){const d=t[k]/b[k];lag[k]+=d;far=Math.max(far,Math.abs(d))}if(far<1e-6)break
   }return {turn,lag:[...lag]}
  }
  /** How wide the wave is along a: the root of the average square */
  width(a){let t=0,m=0,s=0;for(let i=0;i<this.sites;i++){const q=this.much(i),x=this.place(i)[a];t+=q;m+=q*x;s+=q*x*x}return sqrt(s/t-(m/t)**2)}
  /** Push with plates for a time t. `given` adds up the field times the time, in light speeds times the weight. */
  pushed(field,t){this.plates=[...field];this.beyond();const n=round(t/this.dt);for(let k=0;k<n;k++)this.step();this.given+=4*PI*hypot(...field)*n*this.dt;return this}
 }
 return {World,wrap}
})();
