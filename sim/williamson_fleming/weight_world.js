// Why does an electron have weight? The sums of weight.py, for the browser. ħ and light speed are 1.
export const WeightWorld=(()=>{
 const {PI,sqrt,hypot,max,min,abs,log,exp,floor,cbrt,asinh}=Math;
 /** How heavy a wave gets if each pair pulls on all others alike. `pull` is next to the least that does anything, and the finest energy is 1. */
 function weight(pull){
  if(pull<=1)return 0;let lo=1e-30,hi=50;
  for(let i=0;i<200;i++){const m=sqrt(lo*hi);if(pull*(sqrt(1+m*m)-m*m*asinh(1/m))>1)lo=m;else hi=m}
  return hi
 }
 /** The same just above the edge, where `above` is too small to add to 1 */
 function nearby(above){if(above>1e-3)return weight(1+above);let m=sqrt(above/20);for(let i=0;i<60;i++)m=sqrt(above/(log(2/m)-.5));return m}
 /** How much of a wave with weight runs the way it flies */
 const ahead=speed=>(1+speed)/2;
 /** How often a pion gives an electron of this weight, for each time it gives a muon */
 const pion=({weights:{muon},read},electron)=>{const p=139570390;return (1+read.light)*(electron/muon*(p*p-electron**2)/(p*p-muon**2))**2};
 /** How many times lighter than the finest energy a thing is (as a logarithm) if the pull is like a charge's, and lies this far above the edge. Close to the edge that goes as one over the root. */
 function reach(data,above){
  const t=data.far,n=t.length-1,f=k=>t[k][1]*sqrt(t[k][0]);if(above<=t[0][0])return f(0)/sqrt(above);if(above>=t[n][0])return t[n][1];
  let k=0;while(t[k+1][0]<above)k++;const s=log(above/t[k][0])/log(t[k+1][0]/t[k][0]);return (f(k)*(1-s)+f(k+1)*s)/sqrt(above)
 }
 /** A wave on a ring. One part of it runs to the right and one to the left, both at the speed of light. Its weight keeps turning each into the other. */
 class Flight{
  constructor(cells=640,h=.1){this.cells=cells;this.h=h;this.r=new Float64Array(2*cells);this.l=new Float64Array(2*cells);this.a=new Float64Array(2*cells);this.b=new Float64Array(2*cells);this.time=0}
  /** An electron that flies at `speed`, or, with `flash`, a short flash that runs only to the right. `at` is where it starts, as a part of the ring. */
  begin({heavy=1,speed=0,flash=false,wide=3.2,at=.5}={}){
   const {cells:n,h,r,l}=this,x0=at*n*h,ring=n*h;this.heavy=heavy;this.time=0;r.fill(0);l.fill(0);
   if(flash)for(let i=0;i<n;i++){const x=i*h-x0;r[2*i]=exp(-x*x/2/.45)}
   else{
    const push=heavy>0?heavy*speed/sqrt(1-speed*speed):1.2,step=2*PI/ring;
    for(let k=floor((push-4/wide)/step);k<=(push+4/wide)/step;k++){
     const p=k*step,e=hypot(p,heavy)||1e-9,g=exp(-(((p-push)*wide)**2)/2),u=g*sqrt(max(0,(1+p/e)/2)),d=g*sqrt(max(0,(1-p/e)/2));
     for(let i=0;i<n;i++){const f=p*(i*h-x0),c=Math.cos(f),s=Math.sin(f);r[2*i]+=u*c;r[2*i+1]+=u*s;l[2*i]+=d*c;l[2*i+1]+=d*s}
    }
   }
   let much=0;for(let i=0;i<2*n;i++)much+=r[i]*r[i]+l[i]*l[i];const q=1/sqrt(much*h);for(let i=0;i<2*n;i++){r[i]*=q;l[i]*=q}return this
  }
  turn(f){const c=Math.cos(f),s=Math.sin(f),{r,l,cells:n}=this;for(let i=0;i<2*n;i+=2){const a=r[i],b=r[i+1],d=l[i],e=l[i+1];r[i]=c*a+s*e;r[i+1]=c*b-s*d;l[i]=c*d+s*b;l[i+1]=c*e-s*a}}
  /** In one step each part runs exactly one cell */
  step(){
   const n=2*this.cells;this.turn(this.heavy*this.h/2);
   this.a.set(this.r.subarray(0,n-2),2);this.a[0]=this.r[n-2];this.a[1]=this.r[n-1];this.b.set(this.l.subarray(2),0);this.b[n-2]=this.l[0];this.b[n-1]=this.l[1];
   [this.r,this.a,this.l,this.b]=[this.a,this.r,this.b,this.l];this.turn(this.heavy*this.h/2);this.time+=this.h;return this
  }
  /** How much is in each cell, of what runs to the right and of what runs to the left */
  look(){const {r,l,cells:n}=this,right=new Float64Array(n),left=new Float64Array(n);for(let i=0;i<n;i++){right[i]=r[2*i]**2+r[2*i+1]**2;left[i]=l[2*i]**2+l[2*i+1]**2}return {right,left}}
  get ahead(){let s=0;for(const q of this.r)s+=q*q;return s*this.h}
 }
 /** Pairs that hold each other tipped. Each stick is one pair. It sits in the ball where its wave belongs: long waves in the middle, the shortest at the rim. Upright, its wave turns one way only. All of them together pull each one over, and its own wave pulls it upright. */
 class Sea{
  constructor(count=420,seed=11){
   this.seed=seed;this.count=count;this.gone=-1;const turn=PI*(3-sqrt(5));
   // A golden spiral on each shell would show, so the places go round by one angle and up and down by another
   this.sticks=Array.from({length:count},(_,i)=>{const p=cbrt((i+.5)/count),u=1-2*((i*.7548776662+.5)%1),a=turn*i,q=sqrt(1-u*u);return {p,x:[p*q*Math.cos(a),p*q*Math.sin(a),p*u],s:[0,0,1]}});this.shake()
  }
  random(){return (this.seed=(this.seed*16807)%2147483647)/2147483647}
  /** Turn every stick some random way */
  shake(){const a=2*PI*this.random();for(const q of this.sticks){const u=2*this.random()-1,b=2*PI*this.random(),r=sqrt(1-u*u),v=[r*Math.cos(b)+.35*Math.cos(a),r*Math.sin(b)+.35*Math.sin(a),u],l=hypot(...v);q.s=v.map(k=>k/l)}return this}
  /** Take out the stick whose wave comes nearest to this push, because an electron is in its place. Below 0 puts it back. */
  take(push){this.gone=push<0?-1:max(0,min(this.count-1,floor(push**3*this.count)));return this}
  /** How hard they all pull each one over, and which way */
  over(pull){let x=0,y=0;this.sticks.forEach((q,i)=>{if(i!==this.gone){x+=q.s[0];y+=q.s[1]}});const k=pull/1.5/this.count;return [k*x,k*y]}
  weight(pull){return hypot(...this.over(pull))}
  /** All their energy together */
  energy(pull){const m=this.weight(pull);let e=-1.5*this.count*m*m/2/pull;this.sticks.forEach((q,i)=>{if(i!==this.gone)e-=q.p*q.s[2]});return e}
  /** They swing round the way they are pulled, and `drag` lets them come to rest there */
  advance(dt,pull,swing=1,drag=1.2){
   const n=max(1,floor(dt/.05)+1),h=dt/n;
   for(let k=0;k<n;k++){
    const [mx,my]=this.over(pull);
    for(const q of this.sticks){const [a,b,c]=q.s,z=q.p,d=a*mx+b*my+c*z,x=a+h*(swing*(b*z-c*my)+drag*(mx-d*a)),y=b+h*(swing*(c*mx-a*z)+drag*(my-d*b)),w=c+h*(swing*(a*my-b*mx)+drag*(z-d*c)),l=hypot(x,y,w);q.s=[x/l,y/l,w/l]}
   }
   return this
  }
  /** Straight to where they come to rest */
  settle(pull){const [x,y]=this.over(1),a=Math.atan2(y,x);let m=1;for(let k=0;k<4000;k++){let s=0;this.sticks.forEach((q,i)=>{if(i!==this.gone)s+=m/hypot(q.p,m)});const next=pull/1.5/this.count*s;if(abs(next-m)<1e-13)break;m=next}for(const q of this.sticks){const e=hypot(q.p,m);q.s=[m/e*Math.cos(a),m/e*Math.sin(a),q.p/e]}return this}
 }
 return {weight,nearby,ahead,pion,reach,Flight,Sea};
})();
