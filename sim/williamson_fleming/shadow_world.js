// Two round bodies in random light (shadow.py). Lengths are in λ₀, times in T₀, and energies in units of the random light on one λ₀².
//
// ∂²u/∂t² = ∇²u − 2·takes·∂u/∂t − stiff·u + noise. What takes light in, and gives back as much, has noise to go with its taking. A rim all round does that, so the light in between comes evenly from all sides.
// A body can take light in and keep it (gives = 0), give back as much (gives = 1), or be a mirror (stiff).
export const ShadowWorld=(()=>{
 const NX=288,NY=200,H=.0625,STEP=.03,RIM=1.5,MIDDLE=2*Math.PI,SPREAD=3,S0=-49/18,S1=3/2,S2=-3/20,S3=1/90,F1=3/4,F2=-3/20,F3=1/60;
 const fade=Math.exp(-SPREAD*STEP/2),ringA=2*fade*Math.cos(Math.sqrt(MIDDLE**2-SPREAD**2/4)*STEP),ringB=fade**2;
 /** How strong the noise is at this rate, after two rounds of the filter */
 const strength=w=>{const c=Math.cos(w*STEP),s=Math.sin(w*STEP),c2=Math.cos(2*w*STEP),s2=Math.sin(2*w*STEP),up=(1-c2)**2+s2*s2,down=(1-ringA*c+ringB*c2)**2+(ringA*s-ringB*s2)**2;return (up/down)**2};
 let bright=0,loud=0;for(let i=0,d=Math.PI/STEP/6000;i<6000;i++){const w=(i+.5)*d,s=strength(w)*d;bright+=s*w/2/Math.PI;loud+=s/(Math.PI/STEP)}

 return class ShadowWorld{
  static BOX=[NX*H,NY*H];static ACROSS=NX;static DOWN=NY;static POINT=H;static RIM=RIM;static STEP=STEP;
  /** `from` is where the light comes from: "round" or "left". `kinds` holds {takes, gives, stiff} for the left body and the right one, or null for none. */
  constructor({kinds=[{takes:2,gives:0,stiff:0},{takes:2,gives:0,stiff:0}],apart=4,radius=.8,from="round",seed=1,weight=0}={}){
   Object.assign(this,{kinds,apart,radius,from,weight,time:0,count:0});const n=NX*NY;this.seed=(seed*2654435761>>>0)||1;
   for(const k of ["now","last","takes","own","down","up","energy"])this[k]=new Float32Array(n);
   this.rim=new Float32Array(n);for(let j=0;j<NY;j++)for(let i=0;i<NX;i++){const e=Math.min(i,NX-1-i,j,NY-1-j)*H;this.rim[j*NX+i]=5*Math.max(0,1-e/RIM)**2}
   this.at=[[-apart/2,0],[apart/2,0]];this.speed=[[0,0],[0,0]];this.taken=[0,0];this.sums=[[0,0],[0,0]];this.parts=[null,null];this.beam=[0,0,0,0,0,0,0,0];this.put()
  }
  /** Puts the bodies where they are now */
  put(){
   const n=NX*NY,{takes,own,down,up,rim,radius}=this,noisy=[],dt=STEP,was=this.rings;takes.set(rim);const stiff=this.stiff??=new Float32Array(n),gives=this.gives??=new Float32Array(n);stiff.fill(0);if(this.from==="round")gives.set(rim);else gives.fill(0);
   this.kinds.forEach((kind,k)=>{
    if(!kind){this.parts[k]=null;return}
    const [x,y]=this.at[k],i0=Math.floor((x-radius)/H+NX/2)-1,i1=Math.ceil((x+radius)/H+NX/2)+1,j0=Math.floor((y-radius)/H+NY/2)-1,j1=Math.ceil((y+radius)/H+NY/2)+1,cells=[];
    for(let j=Math.max(3,j0);j<=Math.min(NY-4,j1);j++)for(let i=Math.max(3,i0);i<=Math.min(NX-4,i1);i++){
     // How much of this little square is in the body
     const r=Math.hypot((i+.5-NX/2)*H-x,(j+.5-NY/2)*H-y),part=Math.max(0,Math.min(1,(radius-r)/H+.5));if(!part)continue;const q=j*NX+i;takes[q]+=part*kind.takes;gives[q]+=part*kind.takes*kind.gives;stiff[q]+=part*kind.stiff;cells.push([q,part])}
    this.parts[k]={q:Int32Array.from(cells,c=>c[0]),part:Float32Array.from(cells,c=>c[1])}});
   for(let q=0;q<n;q++){own[q]=2+2*S0*dt*dt/H/H-dt*dt*stiff[q];down[q]=1/(1+dt*takes[q]);up[q]=1-dt*takes[q];if(gives[q]>0)noisy.push(q)}
   // The noise in each place goes on as before, if there was any
   const old=this.where,rings=new Float32Array(8*noisy.length);if(old){let p=0;noisy.forEach((q,i)=>{while(p<old.length&&old[p]<q)p++;if(old[p]===q)for(let k=0;k<8;k++)rings[8*i+k]=was[8*p+k]})}
   this.where=Int32Array.from(noisy);this.push?.fill(0);this.rings=rings;this.loud=Float32Array.from(noisy,q=>Math.sqrt(4*gives[q]/H/H/dt/bright)*dt*dt);this.push??=new Float32Array(n)
  }
  /** An even random number with a spread of 1 */
  dice(){let x=this.seed;x^=x<<13;x^=x>>>17;x^=x<<5;this.seed=x>>>0;return (this.seed/4294967296-.5)*3.4641016}
  advance(){
   const {now:u,last:v,own,down,up,where,rings:r,loud:much,push}=this,A=NX,B=2*NX,C=3*NX,f=STEP*STEP/H/H,f1=S1*f,f2=S2*f,f3=S3*f;let seed=this.seed;
   for(let i=0,k=0;i<where.length;i++,k+=8){
    seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;const x=((seed>>>0)/4294967296-.5)*3.4641016,y=x-r[k+1]+ringA*r[k+2]-ringB*r[k+3],z=y-r[k+5]+ringA*r[k+6]-ringB*r[k+7];
    r[k+1]=r[k];r[k]=x;r[k+3]=r[k+2];r[k+2]=y;r[k+5]=r[k+4];r[k+4]=y;r[k+7]=r[k+6];r[k+6]=z;push[where[i]]=z*much[i]}
   this.seed=seed>>>0;
   if(this.from==="left"){const r=this.beam,x=this.dice(),y=x-r[1]+ringA*r[2]-ringB*r[3],z=y-r[5]+ringA*r[6]-ringB*r[7];this.beam=[x,r[0],y,r[2],y,r[4],z,r[6]];const i=Math.ceil(RIM/H);for(let j=0;j<NY;j++)push[j*NX+i]=2*z/Math.sqrt(loud)/H*STEP*STEP}
   const old=this.old??=[new Float32Array(1),new Float32Array(1)];this.parts.forEach((p,k)=>{if(!p)return;if(old[k].length!==p.q.length)old[k]=new Float32Array(p.q.length);for(let i=0;i<p.q.length;i++)old[k][i]=v[p.q[i]]});
   for(let j=3;j<NY-3;j++)for(let i=3,q=j*NX+3;i<NX-3;i++,q++)v[q]=(own[q]*u[q]+f1*(u[q+1]+u[q-1]+u[q+A]+u[q-A])+f2*(u[q+2]+u[q-2]+u[q+B]+u[q-B])+f3*(u[q+3]+u[q-3]+u[q+C]+u[q-C])-up[q]*v[q]+push[q])*down[q];
   // What the light does to each body: the push on it, and what it takes in
   this.parts.forEach((p,k)=>{
    if(!p)return;const {takes,gives,stiff}=this.kinds[k];let fx=0,fy=0,heat=0;
    for(let i=0;i<p.q.length;i++){const q=p.q[i],rate=(v[q]-old[k][i])/2/STEP,mine=(gives?push[q]/STEP/STEP:0)-2*takes*p.part[i]*rate,all=mine-stiff*p.part[i]*u[q];
     fx+=all*(F1*(u[q+1]-u[q-1])+F2*(u[q+2]-u[q-2])+F3*(u[q+3]-u[q-3]));fy+=all*(F1*(u[q+A]-u[q-A])+F2*(u[q+B]-u[q-B])+F3*(u[q+C]-u[q-C]));heat-=mine*rate}
    fx*=H;fy*=H;this.taken[k]+=heat*H*H*STEP;this.sums[k][0]+=fx*STEP;this.sums[k][1]+=fy*STEP;
    if(this.weight){const s=this.speed[k],a=this.at[k];s[0]+=fx/this.weight*STEP;s[1]+=fy/this.weight*STEP;a[0]+=s[0]*STEP;a[1]+=s[1]*STEP}});
   this.now=v;this.last=u;this.time+=STEP;this.count++;
   if(this.weight&&this.count%8===0)this.put();
   if(this.count%5===0)this.gather()
  }
  /** Adds up the energy in each place, for the average */
  gather(){const {now:u,last:v,energy:e}=this;for(let j=3;j<NY-3;j++)for(let i=3,q=j*NX+3;i<NX-3;i++,q++){const t=(u[q]-v[q])/STEP,x=(u[q+1]-u[q-1])/2/H,y=(u[q+NX]-u[q-NX])/2/H;e[q]+=.5*(t*t+x*x+y*y)}this.gathered=(this.gathered??0)+1}
  /** How far apart the middles of the bodies are */
  get gap(){return Math.hypot(this.at[0][0]-this.at[1][0],this.at[0][1]-this.at[1][1])}
 }
})();
