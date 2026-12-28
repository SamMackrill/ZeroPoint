// Light among dipole pairs in the flat world, going past a block of atoms (glass.py). Lengths are in λ₀ and times in T₀.
//
// The light tips the pairs along z, by u, and v is how fast. An atom is a nucleus held still and an electron with no mass, on a spring that lets it move along z, by w.
// Between jumps the light flows as it does among pairs alone, wave by wave, which is worked out exactly. Then every electron jumps at once, each just far enough that the
// energy stays what it was. The same light with no atoms runs alongside, on every other point, as it has no short waves in it.
export const GlassWorld=(()=>{
 const W0=10*Math.PI,TAU=2*Math.PI,PAIR=.06,NX=384,NY=192,H=.04,SPACING=4,BLUR=.06,REACH=8,RIM=1.4,LAMP=.15;
 /** How fast a wave swings among pairs, for (2π over its length)² */
 const swing=k2=>Math.sqrt(k2/(1+k2*(1+PAIR*PAIR*k2)/(W0*W0)));

 /** Splits a field into waves and puts it together again. Lengths are powers of two, or three times one. The waves come out in a jumbled order, which `order` gives. */
 class Waves{
  constructor(nx,ny){Object.assign(this,{nx,ny,x:Waves.plan(nx),y:Waves.plan(ny)})}
  static plan(n){
   const stages=[];let m=n,order=[0];
   while(m>1){const r=m%3===0?3:2,part=m/r,c=new Float64Array(part*(r-1)),s=new Float64Array(part*(r-1));for(let q=1;q<r;q++)for(let i=0;i<part;i++){c[(q-1)*part+i]=Math.cos(TAU*q*i/m);s[(q-1)*part+i]=-Math.sin(TAU*q*i/m)}stages.push({r,m,part,c,s});m=part}
   for(const {r} of stages){const n=order.length,wide=[];for(const o of order)for(let q=0;q<r;q++)wide.push(o+n*q);order=wide}
   return {n,stages,order}
  }
  static split(re,im,c,s,from,to,near,part,one){for(let a=from,i=one?from:0,k=one?0:1;a<to;a+=near,i+=k){const b=a+part,c1=c[i],s1=s[i],x=re[a]-re[b],y=im[a]-im[b];re[a]+=re[b];im[a]+=im[b];re[b]=x*c1-y*s1;im[b]=x*s1+y*c1}}
  static join(re,im,c,s,from,to,near,part,one){for(let a=from,i=one?from:0,k=one?0:1;a<to;a+=near,i+=k){const b=a+part,c1=c[i],s1=s[i],x=re[b]*c1+im[b]*s1,y=im[b]*c1-re[b]*s1;re[b]=re[a]-x;im[b]=im[a]-y;re[a]+=x;im[a]+=y}}
  /** Butterflies along x (gap 1, one row after another) or along y (whole rows at a time) */
  pass(re,im,plan,gap,back){
   const n=plan.n,total=re.length,block=n*gap,R=Math.sqrt(3)/2*(back?-1:1),stages=back?[...plan.stages].reverse():plan.stages;
   for(const {r,m,part,c,s} of stages){
    const jump=part*gap;
    if(gap===1&&r===2){
     // The same as below for one row at a time, but quicker: near the end the butterflies are small, so do all those with one turn together
     const small=part<16;
     for(let o=0;o<(small?part:total);o+=small?1:m){if(back)Waves.join(re,im,c,s,o,small?total:o+part,small?m:1,part,small);else Waves.split(re,im,c,s,o,small?total:o+part,small?m:1,part,small)}
     continue}
    for(let at=0;at<total;at+=m*gap)for(let i=0;i<part;i++){
     const c1=c[i],s1=back?-s[i]:s[i],from=at+i*gap,to=from+gap;
     if(r===2){
      if(back)for(let a=from,b=from+jump;a<to;a++,b++){const x=re[b]*c1-im[b]*s1,y=re[b]*s1+im[b]*c1;re[b]=re[a]-x;im[b]=im[a]-y;re[a]+=x;im[a]+=y}
      else for(let a=from,b=from+jump;a<to;a++,b++){const x=re[a]-re[b],y=im[a]-im[b];re[a]+=re[b];im[a]+=im[b];re[b]=x*c1-y*s1;im[b]=x*s1+y*c1}
     }else{
      const c2=c[part+i],s2=back?-s[part+i]:s[part+i];
      for(let a=from,b=from+jump,d=b+jump;a<to;a++,b++,d++){
       let xb=re[b],yb=im[b],xd=re[d],yd=im[d];if(back){[xb,yb]=[xb*c1-yb*s1,xb*s1+yb*c1];[xd,yd]=[xd*c2-yd*s2,xd*s2+yd*c2]}
       const sx=xb+xd,sy=yb+yd,dx=R*(xb-xd),dy=R*(yb-yd),mx=re[a]-sx/2,my=im[a]-sy/2;re[a]+=sx;im[a]+=sy;
       const px=mx+dy,py=my-dx,qx=mx-dy,qy=my+dx;
       if(back){re[b]=px;im[b]=py;re[d]=qx;im[d]=qy}else{re[b]=px*c1-py*s1;im[b]=px*s1+py*c1;re[d]=qx*c2-qy*s2;im[d]=qx*s2+qy*c2}}
     }}
   }
  }
  apart(re,im){this.pass(re,im,this.x,1,false);this.pass(re,im,this.y,this.nx,false)}
  together(re,im){this.pass(re,im,this.y,this.nx,true);this.pass(re,im,this.x,1,true);const k=1/re.length;for(let i=0;i<re.length;i++){re[i]*=k;im[i]*=k}}
 }

 /** Light among pairs, with nothing else there */
 class Sheet{
  constructor(nx,ny,h){
   Object.assign(this,{nx,ny,h,waves:new Waves(nx,ny),u:new Float64Array(nx*ny),v:new Float64Array(nx*ny),fast:new Float64Array(nx*ny),mirror:new Int32Array(nx*ny)});
   const {x,y}=this.waves,slot=[x,y].map(p=>{const s=new Int32Array(p.n);p.order.forEach((k,i)=>{s[k]=i});return s}),k=(p,i)=>TAU*(p.order[i]>p.n/2?p.order[i]-p.n:p.order[i])/(p.n*h);
   for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){this.fast[j*nx+i]=swing(k(x,i)**2+k(y,j)**2);this.mirror[j*nx+i]=slot[1][(ny-y.order[j])%ny]*nx+slot[0][(nx-x.order[i])%nx]}
  }
  /** Sets how long a step is, and how much of the light the ends soak up in it */
  every(step,rim=RIM){
   const {nx,ny,h,fast}=this,n=nx*ny;this.C=new Float64Array(n);this.P=new Float64Array(n);this.M=new Float64Array(n);
   for(let i=0;i<n;i++){const w=fast[i],s=w?Math.sin(w*step)/w:step,d=-w*Math.sin(w*step);this.C[i]=Math.cos(w*step);this.M[i]=(d-s)/2;this.P[i]=(d+s)/2}
   const soak=(i,n)=>{const e=Math.min(i,n-i)*h;return rim&&e<rim?Math.exp(-5*step*(1-e/rim)**2):1};this.rimX=Float64Array.from({length:nx},(_,i)=>soak(i,nx));this.rimY=Float64Array.from({length:ny},(_,i)=>soak(i,ny))
  }
  flow(){
   // u and v go through together, as the two halves of one field of complex numbers
   const {u,v,C,P,M,mirror,nx,ny}=this;this.waves.apart(u,v);
   for(let i=0;i<u.length;i++){const j=mirror[i];if(j<i)continue;const a=u[i],b=v[i],c=u[j],d=v[j],k=C[i],m=M[i],p=P[i];u[i]=k*a-m*b+p*d;v[i]=k*b+m*a+p*c;if(j!==i){u[j]=k*c-m*d+p*b;v[j]=k*d+m*c+p*a}}
   this.waves.together(u,v);
   for(let j=0,q=0;j<ny;j++)for(let i=0;i<nx;i++,q++){const s=this.rimX[i]*this.rimY[j];u[q]*=s;v[q]*=s}
  }
  energy(){
   const u=this.u.slice(),v=this.v.slice();this.waves.apart(u,v);let e=0;
   for(let i=0;i<u.length;i++){const j=this.mirror[i],w=this.fast[i],a=(u[i]+u[j])/2,b=(v[i]-v[j])/2,c=(v[i]+v[j])/2,d=(u[j]-u[i])/2;e+=a*a+b*b+(w?(c*c+d*d)/(w*w):0)}
   return e*this.h**2/2/u.length
  }
 }

 // One atom's blur, on the points round it
 const blur=(()=>{const g=[];for(let j=-REACH;j<=REACH;j++)for(let i=-REACH;i<=REACH;i++)g.push(Math.exp(-((i*i+j*j)*H*H)/(2*BLUR*BLUR)));const all=g.reduce((s,v)=>s+v,0)*H*H;return Float64Array.from(g,v=>v/all)})();
 const wide=2*REACH+1,shift=Int32Array.from(blur,(_,q)=>(Math.floor(q/wide)-REACH)*NX+q%wide-REACH);
 /** How much two blurs overlap, when one is this many points along and across from the other */
 const overlap=(dx,dy)=>{let s=0;for(let j=Math.max(0,dy);j<wide+Math.min(0,dy);j++)for(let i=Math.max(0,dx);i<wide+Math.min(0,dx);i++)s+=blur[j*wide+i]*blur[(j-dy)*wide+i-dx];return s*H*H};
 const OVER=Array.from({length:wide},(_,dy)=>Array.from({length:wide},(_,dx)=>overlap(dx,dy)));

 return class GlassWorld{
  static BOX=[NX*H,NY*H];static POINT=2*H;static ACROSS=NX/2;static DOWN=NY/2;static RIM=RIM;static swing=swing;static Sheet=Sheet;
  /** `inside` says whether there is glass at a place, or `atoms` lists places. The light comes from the left. */
  constructor({colour=1,hold=26,inside=()=>false,atoms=null,beam=4.4,middle=0,flash=false,step=.05,lamp=2,rim=RIM}){
   const k=TAU/colour,w=swing(k*k);this.period=TAU/w;this.beats=Math.ceil(this.period/step);this.step=this.period/this.beats;
   Object.assign(this,{colour,hold,flash,k,w,time:0,count:0,sheet:new Sheet(NX,NY,H),empty:new Sheet(NX/2,NY/2,2*H)});for(const s of [this.sheet,this.empty])s.every(this.step,rim);
   this.at=[];if(atoms)for(const [x,y] of atoms)this.at.push([2*Math.round(x/H/2+NX/4),2*Math.round(y/H/2+NY/4)]);
   else for(let j=SPACING/2;j<NY;j+=SPACING)for(let i=SPACING/2;i<NX;i+=SPACING)if(inside((i-NX/2)*H,(j-NY/2)*H))this.at.push([i,j]);
   this.at=this.at.filter(([i,j])=>i>=REACH&&i<NX-REACH&&j>=REACH&&j<NY-REACH);
   const n=this.at.length;for(const q of ["w_","d","r","p","q"])this[q]=new Float64Array(n);this.where=Int32Array.from(this.at,([i,j])=>j*NX+i);
   // Which atoms overlap, and by how much
   this.near=[];this.much=[];this.first=[0];const spot=new Map();this.at.forEach(([i,j],a)=>{const key=j*NX+i;spot.has(key)?spot.get(key).push(a):spot.set(key,[a])});
   for(const [i,j] of this.at){for(let y=-REACH*2;y<=REACH*2;y+=2)for(let x=-REACH*2;x<=REACH*2;x+=2){const o=OVER[Math.abs(y)][Math.abs(x)];if(o>1e-6)for(const b of spot.get((j+y)*NX+i+x)??[]){this.near.push(b);this.much.push(o)}}this.first.push(this.near.length)}
   // The lamp is a soft line across the sheet, strong enough that the light has a height of one
   const fast=(swing((k+.01)**2)-swing((k-.01)**2))/.02,strong=2*fast*Math.exp((k*LAMP)**2/2)/(LAMP*Math.sqrt(TAU)),edge=t=>1/(1+Math.exp(-t/.4));
   for(const s of [this.sheet,this.empty]){s.lamp=[];for(let j=0;j<s.ny;j++)for(let i=0;i<s.nx;i++){const x=i*s.h-lamp,y=(j-s.ny/2)*s.h-middle,v=strong*Math.exp(-x*x/(2*LAMP*LAMP))*edge(beam/2-y)*edge(beam/2+y);if(v>1e-9)s.lamp.push([j*s.nx+i,v])}}
   const m=NX*NY/4;for(const q of ["re","im","re0","im0","sumRe","sumIm","sumRe0","sumIm0"])this[q]=new Float64Array(m);for(const q of ["wRe","wIm","sumW","sumW2"])this[q]=new Float64Array(n);this.periods=0
  }
  /** How strongly the lamp pushes just now */
  shine(t){if(!this.flash)return Math.sin(this.w*t)*Math.sin(Math.PI/2*Math.min(1,t/4))**2;const late=1.6*this.period*1.6,q=(t%this.flash-late)/(.75*this.period);return Math.sin(this.w*(t%this.flash-late))*Math.exp(-q*q)}
  advance(){
   const push=this.shine(this.time+this.step/2)*this.step;
   for(const s of [this.sheet,this.empty]){s.flow();for(const [i,v] of s.lamp)s.u[i]+=v*push}
   this.jump();this.time+=this.step;this.count++;if(!this.flash)this.listen()
  }
  /** Every electron jumps at once, each until the pull of the pairs, half way along, is as hard as its spring's. Each feels half of what the other jumps do, so they are found together. */
  jump(){
   const n=this.at.length,{hold,w_,d,r,p,q,near,much,first,where}=this,u=this.sheet.u;if(!n)return;
   for(let a=0;a<n;a++){let s=0;const c=where[a];for(let m=0;m<blur.length;m++)s+=blur[m]*u[c+shift[m]];r[a]=2*(s*H*H-hold*w_[a]);d[a]=0;p[a]=r[a]}
   let size=0;for(let a=0;a<n;a++)size+=r[a]*r[a];const enough=size*1e-24;
   for(let round=0;round<80&&size>enough;round++){
    let pq=0;for(let a=0;a<n;a++){let s=hold*p[a];for(let m=first[a];m<first[a+1];m++)s+=much[m]*p[near[m]];q[a]=s;pq+=s*p[a]}
    const far=size/pq;let next=0;for(let a=0;a<n;a++){d[a]+=far*p[a];r[a]-=far*q[a];next+=r[a]*r[a]}const keep=next/size;size=next;for(let a=0;a<n;a++)p[a]=r[a]+keep*p[a]}
   for(let a=0;a<n;a++){const c=where[a],v=d[a];w_[a]+=v;for(let m=0;m<blur.length;m++)u[c+shift[m]]-=v*blur[m]}
  }
  /** How high and how late the light swings everywhere, over each whole swing of the lamp */
  listen(){
   const a=TAU*(this.count%this.beats)/this.beats,c=2/this.beats*Math.cos(a),s=2/this.beats*Math.sin(a),u=this.sheet.u,e=this.empty.u,{sumRe,sumIm,sumRe0,sumIm0}=this,X=NX/2;
   for(let j=0,q=0;j<NY/2;j++)for(let i=0;i<X;i++,q++){const v=u[2*j*NX+2*i],z=e[q];sumRe[q]+=c*v;sumIm[q]+=s*v;sumRe0[q]+=c*z;sumIm0[q]+=s*z}
   for(let n=0;n<this.w_.length;n++){this.sumW[n]+=c*this.w_[n];this.sumW2[n]+=s*this.w_[n]}
   if(this.count%this.beats===0){for(const [now,sum] of [["re","sumRe"],["im","sumIm"],["re0","sumRe0"],["im0","sumIm0"],["wRe","sumW"],["wIm","sumW2"]]){[this[now],this[sum]]=[this[sum],this[now]];this[sum].fill(0)}this.periods++}
  }
  energy(){let s=0;for(const w of this.w_)s+=w*w;return this.sheet.energy()+this.hold*s/2}
  /** How many times slower the light goes, from how its phase runs along the atoms in these rows (each y, in λ₀). There it is two waves, one each way. */
  slower(rows=[0]){
   const lines=rows.map(y=>Math.round((y/H+NY/2-SPACING/2)/SPACING)*SPACING+SPACING/2).map(j=>this.at.filter(p=>p[1]===j).map(p=>p[0]).sort((a,b)=>a-b)).map((xs,i)=>[xs,i]);
   const data=lines.map(([xs,i])=>{const j=Math.round((rows[i]/H+NY/2-SPACING/2)/SPACING)*SPACING+SPACING/2;return xs.slice(1,-1).map(x=>{const q=j/2*NX/2+x/2;return [x*H,this.re[q],this.im[q]]})}).filter(l=>l.length>4);if(!data.length||!this.periods)return null;
   const miss=K=>{let bad=0,all=0;for(const l of data){
    // The best mix of two waves, one each way
    let cc=0,cs=0,f=[0,0],b=[0,0];const n=l.length;for(const [x,re,im] of l){const c=Math.cos(K*x),s=Math.sin(K*x);cc+=Math.cos(2*K*x);cs+=Math.sin(2*K*x);f[0]+=c*re+s*im;f[1]+=c*im-s*re;b[0]+=c*re-s*im;b[1]+=c*im+s*re;all+=re*re+im*im}
    const D=n*n-cc*cc-cs*cs;if(D<1e-6*n*n){bad+=all;continue}
    const A=[(n*f[0]-(cc*b[0]+cs*b[1]))/D,(n*f[1]-(cc*b[1]-cs*b[0]))/D],B=[(n*b[0]-(cc*f[0]-cs*f[1]))/D,(n*b[1]-(cc*f[1]+cs*f[0]))/D];bad-=A[0]*f[0]+A[1]*f[1]+B[0]*b[0]+B[1]*b[1]}return bad+all};
   let best=0,least=Infinity,step=this.k*.01;for(let K=this.k*.9;K<Math.min(this.k*2.6,Math.PI/(SPACING*H));K+=step){const m=miss(K);if(m<least){least=m;best=K}}
   for(let i=0;i<12;i++){step/=2;for(const K of [best-step,best+step]){const m=miss(K);if(m<least){least=m;best=K}}}return best/this.k
  }
 }
})();
