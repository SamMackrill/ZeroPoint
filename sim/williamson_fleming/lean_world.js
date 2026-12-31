// Do 82 charges line up 82 times as much of the aether as one? The sums of lean.py, for the browser. ħ, light speed and the weight of the electron are 1.
export const LeanWorld=(()=>{
 const {exp,PI,sqrt,hypot,max,min,abs,log,floor}=Math;
 /** How likely an even field pulls a pair right out while it drives the wave past its home, and how often that happens in each (ħ/mc)³ and each ħ/mc² */
 const torn=field=>field>0?exp(-PI/field):0,rate=field=>field*field/(4*PI**3)*torn(field);
 /** Between two rows of a table */
 const between=(xs,x)=>{let i=0;while(i<xs.length-2&&xs[i+1]<x)i++;return [i,max(0,min(1,(x-xs[i])/(xs[i+1]-xs[i])))]};
 /** What the pairs do round `z` protons: how much stronger the charge looks from each distance in data.see if they did it in proportion, and how much charge they gather within it beyond that. In between the sums we go along with z, and with its cube. */
 function cloud(data,z){
  const zs=Object.keys(data.clouds).map(Number),[i,s]=between(zs,z),a=data.clouds[zs[i]],b=data.clouds[zs[i+1]],mix=(k,n)=>data.see.map((_,j)=>z**n*(a[k][j]/zs[i]**n*(1-s)+b[k][j]/zs[i+1]**n*s));
  return {even:mix(0,1),more:mix(1,3)}
 }
 /** The energy of the innermost place for an electron, with its weight. Below 60 protons the nucleus is as good as a point. */
 function orbit(data,z){
  if(z<60)return sqrt(1-(z*data.set.alpha)**2);const zs=data.dive.map(q=>q[0]),last=zs.length-1;
  if(z>=zs[last])return data.dive[last][1]+(z-zs[last])*(data.dive[last][1]-data.dive[last-1][1]);
  const [i,s]=between(zs,z),e=k=>data.dive[max(0,min(last,k))][1],h=zs[i+1]-zs[i],slope=k=>{const a=max(0,k-1),b=min(last,k+1);return (e(b)-e(a))/(zs[b]-zs[a])*h};
  return (2*s**3-3*s*s+1)*e(i)+(s**3-2*s*s+s)*slope(i)+(3*s*s-2*s**3)*e(i+1)+(s**3-s*s)*slope(i+1)
 }
 /** What a detector should read (eV, as in 1975) when the muon falls: without pairs, with pairs that lean in proportion, or with pairs that lean as they do. `k` is the number of the line. */
 const falls=(data,k,how)=>{const [,,point,wide,even,more]=data.lines[k];return (point+wide+data.set.read[k][2]+(how==="none"?0:even)+(how==="full"?more:0))/data.set.volt};
 /** Aether between two plates. The field pulls pairs out as often as it really would, and drives them apart. x goes along the field, towards the minus plate. */
 class Plates{
  constructor(wide=16,high=9,seed=7){this.wide=wide;this.high=high;this.seed=seed;this.clear()}
  clear(){this.time=0;this.count=0;this.due=this.wait();this.free=[];return this}
  random(){return (this.seed=(this.seed*16807)%2147483647)/2147483647}
  /** How much has to add up until the next one comes out */
  wait(){return -log(max(1e-12,this.random()))}
  get often(){return this.wide*this.high**2}
  advance(dt,field,most=120){
   this.time+=dt;this.due-=rate(field)*this.often*dt;
   while(this.due<0){
    this.count++;this.due+=this.wait();if(this.free.length>=most)continue;
    // The field has paid for both once they are 2mc² apart. There they turn real.
    const apart=min(2/field,.6*this.wide),x=(this.random()-.5)*(this.wide-apart),y=(this.random()-.5)*this.high,z=(this.random()-.5)*this.high;
    for(const way of [1,-1])this.free.push({way,x:x+way*apart/2,y,z,p:0,born:this.time})
   }
   for(const q of this.free){q.p+=field*dt;q.x+=q.way*q.p/hypot(1,q.p)*dt}
   this.free=this.free.filter(q=>abs(q.x)<this.wide/2);return this
  }
 }
 /** A wave that the field drives along, seen in its two places, one below and one above. `p` is its push along the field, and `high` how much of it is in the upper place now. */
 class Driven{
  constructor(start=-6){this.start=start;this.begin()}
  begin(){this.p=this.start;const w=hypot(this.p,1);const small=1/(w-this.p),l=hypot(1,small);this.a=[1/l,0];this.b=[-small/l,0];return this}
  advance(dt,field){
   const n=max(1,floor(dt/.01)+1),h=dt/n;
   for(let i=0;i<n;i++){
    const p=this.p+field*h/2,w=hypot(p,1),c=Math.cos(w*h),s=Math.sin(w*h)/w,[ar,ai]=this.a,[br,bi]=this.b;
    this.a=[c*ar+s*(p*ai+bi),c*ai-s*(p*ar+br)];this.b=[c*br+s*(ai-p*bi),c*bi-s*(ar-p*br)];this.p+=field*h
   }
   return this
  }
  get high(){const w=hypot(this.p,1),u=this.p>0?[this.p+w,1]:[1,w-this.p],l=hypot(...u),r=(u[0]*this.a[0]+u[1]*this.b[0])/l,i=(u[0]*this.a[1]+u[1]*this.b[1])/l;return r*r+i*i}
 }
 return {torn,rate,cloud,orbit,falls,Plates,Driven};
})();
