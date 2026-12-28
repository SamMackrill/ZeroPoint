// Fleming's two kinds of pairs (kinds.py). Each end of a pair has an electric charge and a matter charge.
// Kind −1 is electron-like: its matter end is negative. Kind +1 is proton-like: its matter end is positive. Alike pushes and unlike pulls, for both charges.
export const KindsWorld=(()=>{
 const hypot=Math.hypot;
 /** The ends of a pair, matter end first. `turn` goes round z, and `tilt` is up from flat. */
 const ends=(turn,tilt,at=[0,0,0],size=1)=>{const n=[Math.cos(tilt)*Math.cos(turn),Math.cos(tilt)*Math.sin(turn),Math.sin(tilt)].map(v=>v*size/2);return [at.map((v,k)=>v+n[k]),at.map((v,k)=>v-n[k])]};
 const charges=kind=>[[kind,1],[-kind,-1]];
 /** What the left pair does to the right one. Matter forces are `matter` times as strong as electric ones. `strands` is each end on each end: positive for a push. */
 function forces(left,right,kinds,matter=1){
  const a=charges(kinds[0]),b=charges(kinds[1]),electric=[0,0,0],other=[0,0,0],strands=[];let push=0,pull=0;
  const mid=[0,1,2].map(k=>(right[0][k]+right[1][k]-left[0][k]-left[1][k])/2),far=hypot(...mid);
  for(const i of [0,1])for(const j of [0,1]){
   const r=right[j].map((v,k)=>v-left[i][k]),d=hypot(...r),along=r.reduce((s,v,k)=>s+v*mid[k],0)/d/far,both=[a[i][0]*b[j][0]/d/d,matter*a[i][1]*b[j][1]/d/d];
   r.forEach((v,k)=>{electric[k]+=both[0]*v/d;other[k]+=both[1]*v/d});for(const f of both)if(f>0)push+=f*along;else pull-=f*along;strands.push({i,j,electric:both[0],matter:both[1]})}
  return {electric,matter:other,all:electric.map((v,k)=>v+other[k]),push,pull,strands}
 }

 /** A block of pairs that jitter, with the pairs of both kinds taking turns, and two round holes where the bodies are. Lengths are in gaps between pairs. Each pair is pulled back as if by a spring, and leans as the others make it. */
 class Sea{
  static LONG=14;static WIDE=8;static HIGH=6;static STEP=.12;static HOLE=1.7;static SOFT=.35;static HARD=2.6;
  constructor({apart=6,matter=1,ease=.08,seed=1,holes=true}={}){
   Object.assign(this,{apart,matter,ease,time:0});let s=(seed*2654435761>>>0)||1;const dice=()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return ((s>>>0)+.5)/4294967296},bell=()=>Math.sqrt(-2*Math.log(dice()))*Math.cos(2*Math.PI*dice());
   this.bodies=holes?[[-Math.ceil(apart/2),0,0],[Math.floor(apart/2),0,0]]:[];const at=[],kind=[];
   for(let i=0;i<Sea.LONG;i++)for(let j=0;j<Sea.WIDE;j++)for(let k=0;k<Sea.HIGH;k++){const p=[i+.5-Sea.LONG/2,j+.5-Sea.WIDE/2,k+.5-Sea.HIGH/2];if(this.bodies.some(b=>hypot(...p.map((v,q)=>v-b[q]))<=Sea.HOLE))continue;at.push(p);kind.push((i+j+k)%2?1:-1)}
   this.at=at;this.kind=kind;const n=this.many=at.length,T=this.T=new Float32Array(9*n*n);
   for(let i=0;i<n;i++)for(let j=0;j<n;j++){if(i===j)continue;const r=at[i].map((v,k)=>v-at[j][k]),d=hypot(...r),c=ease*(1+matter*kind[i]*kind[j])/d**3;for(let a=0;a<3;a++)for(let b=0;b<3;b++)T[3*n*(3*i+a)+3*j+b]=c*((a===b?1:0)-3*r[a]*r[b]/d/d)}
   // Half a quantum in each way that they all swing together. A way that is pulled back more leans less and moves faster.
   const start=()=>Float32Array.from({length:3*n},()=>bell()*Math.SQRT1_2);this.f=new Float32Array(3*n);this.x=this.power(start(),-.25);this.v=this.power(start(),.25);this.pull()
  }
  /** How hard all the pairs are pulled back, to this power, on some leaning: a sum of Chebyshev polynomials that is good for any pull from SOFT to HARD */
  power(y,p,terms=18){
   const n=y.length,{SOFT,HARD}=Sea,mid=(HARD+SOFT)/2,half=(HARD-SOFT)/2,at=Array.from({length:40},(_,i)=>Math.PI*(i+.5)/40),part=k=>at.reduce((s,a)=>s+(mid+half*Math.cos(a))**p*Math.cos(k*a),0)/(k?20:40);
   const times=u=>{const {T}=this,out=new Float32Array(n);for(let i=0,q=0;i<n;i++){let s=u[i];for(let j=0;j<n;j++,q++)s+=T[q]*u[j];out[i]=(s-mid*u[i])/half}return out};
   let a=Float32Array.from(y),b=times(a);const out=a.map((v,i)=>part(0)*v+part(1)*b[i]);for(let k=2;k<terms;k++){const c=times(b),w=part(k);for(let i=0;i<n;i++){c[i]=2*c[i]-a[i];out[i]+=w*c[i]}a=b;b=c}return out
  }
  /** How hard each pair is pulled, by its spring and by all the others */
  pull(){const {T,x,f}=this,m=x.length;for(let i=0,q=0;i<m;i++){let s=x[i];for(let j=0;j<m;j++,q++)s+=T[q]*x[j];f[i]=-s}}
  advance(){const {x,v,f}=this,h=Sea.STEP;for(let i=0;i<x.length;i++){v[i]+=f[i]*h/2;x[i]+=v[i]*h}this.pull();for(let i=0;i<x.length;i++)v[i]+=f[i]*h/2;this.time+=h}
  get energy(){let s=0;for(let i=0;i<this.x.length;i++)s+=(this.v[i]**2-this.x[i]*this.f[i])/2;return s}
 }
 return {ends,charges,forces,Sea}
})();
