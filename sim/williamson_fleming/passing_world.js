/** Slowness handed on from pair to pair. Every new pair looks only at the pair that was in its place, and at its six neighbours.
 * Lengths are in cells, and light goes one cell in a unit of time. The stars and the planet stay in one plane, so we only work out the half of space above it. */
export const PassingWorld=(()=>{
 const STEP=.5,WIDTH=1.4,PATH=512,SPAN=5,{hypot}=Math,sum=a=>a.reduce((s,v)=>s+v,0),DEEP=(a=>a.map(v=>v/sum(a)))(Array.from({length:SPAN+1},(_,k)=>Math.exp(-((k+.5)**2)/2/WIDTH**2)));
 /** How slow the pairs are round one star: 0 far away, and `heavy`/distance near a star that has always been there */
 class Well{
  static STEP=STEP;static WIDTH=WIDTH;
  constructor({size=[96,72,26],heavy=.27,at=[0,0],path=()=>at,rule="wave",reach=Infinity,settled=true}={}){
   const [nx,ny,nz]=size,many=nx*ny*nz;Object.assign(this,{size,heavy,rule,reach,time:0,moved:0,at:[...path(0)],path:new Float64Array(2*PATH),tip:0});for(let m=0;m<PATH;m++)this.path.set(path(-m*STEP),2*((PATH-m)%PATH));this.now=new Float32Array(many);this.last=new Float32Array(many);this.edge=this.rim();if(settled)this.settle(path)
  }
  /** Where a cell is: the middle of the box is at 0 */
  place(i,j,k){const [nx,ny]=this.size;return [i+.5-nx/2,j+.5-ny/2,k+.5]}
  /** Start as if the star has always been there and has always gone along `path`. The news from each place on it has come at light speed. */
  settle(path){
   const [nx,ny,nz]=this.size,k0=1/this.reach;for(const [u,t] of [[this.now,0],[this.last,-STEP]]){let q=0;for(let i=0;i<nx;i++)for(let j=0;j<ny;j++)for(let k=0;k<nz;k++,q++){
    const p=this.place(i,j,k);let ago=0,s=path(t),r=0;for(let m=0;m<40;m++){r=hypot(p[0]-s[0],p[1]-s[1],p[2]);if(Math.abs(r-ago)<1e-4)break;ago=r;s=path(t-ago)}
    const e=path(t-ago-.05),near=r+((p[0]-s[0])*(e[0]-s[0])+(p[1]-s[1])*(e[1]-s[1]))/.05;u[q]=this.heavy*blur(near)*Math.exp(-r*k0)}}
  }
  /** Where the star was when the news that is now at a place in the plane set out, if it goes at light speed */
  was(x,y){let ago=0,s=this.at;for(let m=0;m<60;m++){const r=hypot(x-s[0],y-s[1]);if(Math.abs(r-ago)<1e-4)break;ago=r;s=this.before(ago)}return s}
  /** Where the star was that long ago */
  before(ago){const m=Math.min(PATH-3,ago/STEP),k=Math.floor(m),f=m-k,p=2*((this.tip-k+PATH)%PATH),o=2*((this.tip-k-1+PATH)%PATH);return [this.path[p]*(1-f)+this.path[o]*f-this.moved,this.path[p+1]*(1-f)+this.path[o+1]*f]}
  /** The cells at the edge of the box */
  rim(){
   const [nx,ny,nz]=this.size,cells=[];for(let i=0;i<nx;i++)for(let j=0;j<ny;j++)for(let k=0;k<nz;k++){if(i&&j&&i<nx-1&&j<ny-1&&k<nz-1){k=nz-2;continue}cells.push((i*ny+j)*nz+k)}
   const many=cells.length,ago=new Float32Array(many);
   cells.forEach((q,n)=>{const p=this.place(Math.floor(q/ny/nz),Math.floor(q/nz)%ny,q%nz);const s=this.at;let r=0;for(let m=0;m<30;m++){const b=m?this.before(r):s;r=hypot(p[0]-b[0],p[1]-b[1],p[2])}ago[n]=r});return {cells:Int32Array.from(cells),ago,next:new Float32Array(many)}
  }
  /** Each cell at the edge takes over what was half a cell nearer to where the star was when that wave set out. So waves go out as if there were no edge, and a star that stays put keeps its 1/distance. */
  passOut(){
   const [nx,ny,nz]=this.size,{now:u,path,moved,edge:e}=this,row=ny*nz,wave=this.rule==="wave",fade=Math.exp(-STEP/this.reach),mx=(nx-1)/2,my=(ny-1)/2;
   for(let n=0;n<e.cells.length;n++){
    const c=e.cells[n],i=(c/row)|0,j=((c-i*row)/nz)|0,x=i-mx+moved,y=j-my,z=c-(i*ny+j)*nz+.5;let m=wave?Math.min(PATH-3,Math.max(0,e.ago[n]/STEP-1)):0;const k=m|0,f=m-k,p=2*((this.tip-k+PATH)%PATH),o=2*((this.tip-k-1+PATH)%PATH),sx=path[p]*(1-f)+path[o]*f,sy=path[p+1]*(1-f)+path[o+1]*f;
    const dx=x-sx,dy=y-sy,r=Math.sqrt(dx*dx+dy*dy+z*z),s=(r-STEP)/r,a=sx-moved+dx*s+mx,b=sy+dy*s+my,d=Math.max(0,z*s-.5),A=Math.min(nx-2,a|0),B=Math.min(ny-2,b|0),D=Math.min(nz-2,d|0),X=a-A,Y=b-B,Z=d-D,q=(A*ny+B)*nz+D;e.ago[n]=r;
    e.next[n]=s*fade*((1-X)*((1-Y)*((1-Z)*u[q]+Z*u[q+1])+Y*((1-Z)*u[q+nz]+Z*u[q+nz+1]))+X*((1-Y)*((1-Z)*u[q+row]+Z*u[q+row+1])+Y*((1-Z)*u[q+row+nz]+Z*u[q+row+nz+1])))}
  }
  /** One generation of pairs hands on to the next. Then the star moves on, if it does. */
  advance(to=this.at){
   this.passOut();const [nx,ny,nz]=this.size,{now:u,last:v,edge:e}=this,row=ny*nz,forget=(STEP/this.reach)**2;
   // Going on as before, and drawn to the average of the neighbours. Or just taking that average.
   const wave=this.rule==="wave",keep=wave?2-6*STEP*STEP-forget:-forget,old=wave?1:0,near=wave?STEP*STEP:1/6;
   for(let i=1;i<nx-1;i++)for(let j=1;j<ny-1;j++){let q=(i*ny+j)*nz;v[q]=keep*u[q]-old*v[q]+near*(u[q-row]+u[q+row]+u[q-nz]+u[q+nz]+u[q]+u[q+1]);q++;
    for(const end=q+nz-2;q<end;q++)v[q]=keep*u[q]-old*v[q]+near*(u[q-row]+u[q+row]+u[q-nz]+u[q+nz]+u[q-1]+u[q+1])}
   for(let n=0;n<e.cells.length;n++)v[e.cells[n]]=e.next[n];
   this.feed(v,4*Math.PI*this.heavy*near);this.now=v;this.last=u;this.time+=STEP;
   this.at=[...to];this.tip=(this.tip+1)%PATH;this.path[2*this.tip]=to[0]+this.moved;this.path[2*this.tip+1]=to[1]
  }
  /** Which cells a body takes in, and how much of it is in each. A body is a soft ball. */
  within(x,y){
   const [nx,ny,nz]=this.size,a=x+nx/2-.5,b=y+ny/2-.5,i=Math.round(a),j=Math.round(b),out=[];if(i<SPAN+1||j<SPAN+1||i>nx-SPAN-2||j>ny-SPAN-2)return out;
   const line=c=>{const w=Array.from({length:2*SPAN+1},(_,m)=>Math.exp(-((m-SPAN-c)**2)/2/WIDTH**2)),all=sum(w);return w.map(v=>v/all)},X=line(a-i),Y=line(b-j);X.forEach((v,p)=>Y.forEach((w,q)=>{const m=((i+p-SPAN)*ny+j+q-SPAN)*nz;for(let k=0;k<=SPAN;k++)out.push([m+k,v*w*DEEP[k]])}));return out
  }
  /** The star takes the same bit off the pace of the pairs in it, each time */
  feed(v,much){for(const [m,w] of this.within(...this.at))v[m]+=much*w/2}
  /** Keep a place near the middle, most often the star: move the box one cell along when it has gone that far */
  follow(x=this.at[0]){
   const [nx,ny,nz]=this.size,row=ny*nz;for(;Math.abs(x)>.5;x-=Math.sign(x)){
    const way=Math.sign(x);for(const u of [this.now,this.last]){
     if(way>0)u.copyWithin(0,row);else u.copyWithin(row,0,row*(nx-1));
     const i=way>0?nx-1:0,from=i-way;for(let j=0;j<ny;j++)for(let k=0;k<nz;k++){const p=this.place(i,j,k),b=this.place(from,j,k);u[(i*ny+j)*nz+k]=u[(from*ny+j)*nz+k]*hypot(...b)/hypot(...p)}}
    this.at[0]-=way;this.moved+=way}
  }
  /** How slow the pairs are in a body there, and how much slower they get along x and along y */
  feel(x,y){
   const [,ny,nz]=this.size,u=this.now,row=ny*nz;let slow=0,px=0,py=0;for(const [m,w] of this.within(x,y)){slow+=w*u[m];px+=w*(u[m+row]-u[m-row])/2;py+=w*(u[m+nz]-u[m-nz])/2}return {slow,pull:[px,py]}
  }
 }
 /** 1/distance, but smooth inside the star */
 function blur(r){const z=r/WIDTH/Math.SQRT2;if(z>4)return 1/r;if(z<.05)return Math.sqrt(2/Math.PI)/WIDTH*(1-z*z/3);return erf(z)/r}
 function erf(x){const n=200,h=x/n;let s=0;for(let i=0;i<=n;i++)s+=Math.exp(-((i*h)**2))*(i===0||i===n?1:i%2?4:2);return 2/Math.sqrt(Math.PI)*s*h/3}
 /** Newton's pull towards one place. The size is as it would be from there. */
 const towards=(heavy,from,to)=>{const d=[to[0]-from[0],to[1]-from[1]],r=hypot(...d);return d.map(v=>heavy*v/r**3)};
 return {STEP,WIDTH,Well,towards,blur}
})();
