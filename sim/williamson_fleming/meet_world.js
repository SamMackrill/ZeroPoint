/** Two charges with a wave in each, by the rules of both_world.js. */
export const MeetWorld=(()=>{
 const {sqrt,cos,sin,hypot,PI}=Math;
 const times=(a,b)=>[a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3],a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2],a[0]*b[2]+a[2]*b[0]+a[3]*b[1]-a[1]*b[3],a[0]*b[3]+a[3]*b[0]+a[1]*b[2]-a[2]*b[1]],back=a=>[a[0],-a[1],-a[2],-a[3]];
 const turn=(q,v)=>times(times(q,[0,...v]),back(q)).slice(1);
 /** The least turn that takes one way into another */
 const least=(a,b)=>{const c=[1+a[0]*b[0]+a[1]*b[1]+a[2]*b[2],a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],l=hypot(...c);return c.map(v=>v/l)};
 // Not quite upright, so that no place is just above another
 const K=hypot(.0123,.0317,1),UP=[.0123/K,.0317/K,1/K],SIDE=hypot(UP[0],UP[2]),OVER=[0,UP[2]/SIDE,0,-UP[0]/SIDE];
 class World extends BothWorld.World{
  /** Put in several of what both.py found, along x. For each, q is 1 for a plus and -1 for a minus, `turns` which way its pairs turn (1 or -1), and `round` how far it has been turned round its own axis to begin with, in whole turns of a pair.
   * We write each so that all pairs point up. Then, away from the other one, the wheels turn about up only, and what the two do simply adds up. */
  bring(state,charges){
   const {size,sites,off,has,u,e,p,w,s,v}=this,N=state.size[0],ones=charges.map(({q,x,turns=1,round=0})=>{
    const one=new BothWorld.World({size:[N,size[1],size[2]],m:this.m,h:this.h,hold:this.hold}).load(state),spun=[cos(PI*round),0,0,sin(PI*round)];
    /** Which way the pair at d from the middle points before that, and what it takes to turn it up */
    const inside=d=>{const X=Math.round(d[0]+one.half[0]);return X>=0&&X<N&&d.every((v,a)=>Math.abs(v)<=one.half[a]+.1)?X:-1};
    const way=(d,j)=>{const f=j<0?d:[one.p[3*j],one.p[3*j+1],one.p[3*j+2]],l=hypot(...f)||1;return f.map(v=>v/l)};
    const up=n=>{const g=least(n,UP);return q>0?g:times(OVER,g)};
    return {q,x,one,inside,way,up,right:turns>0?spun:times(spun,[0,1,0,0])}});
   for(const f of [u,e,p,w,s,v])f.fill(0);
   for(let i=0;i<sites;i++){
    const at=this.place(i),links=[[1,0,0,0],[1,0,0,0],[1,0,0,0]],rest=i%off[0];let agree=1;
    for(const {q,x,one,inside,way,up,right} of ones){
     const d=[at[0]-x,at[1],at[2]],X=inside(d),j=X<0?-1:X*one.off[0]+rest,n0=way(d,j),G=up(n0);
     if(j>=0){
      agree*=hypot(one.p[3*j],one.p[3*j+1],one.p[3*j+2]);
      turn(G,[0,1,2].map(c=>q*one.w[3*j+c])).forEach((a,c)=>w[3*i+c]+=a);for(const [f,t] of [[one.s,s],[one.v,v]])times(times(G,[0,1,2,3].map(c=>f[4*j+c])),right).forEach((a,c)=>t[4*i+c]+=a)
     }
     for(let a=0;a<3;a++){
      if(!(has[i]>>a&1))continue;const b=[...d];b[a]++;const n=9*i+3*a,Y=inside(b),n1=way(b,Y<0?-1:Y*one.off[0]+rest+(a?off[a]:0));let k;
      if(j>=0&&one.has[j]>>a&1){k=[0,1,2,3].map(c=>one.u[12*j+4*a+c]);turn(G,[0,1,2].map(c=>one.e[9*j+3*a+c])).forEach((y,c)=>e[n+c]+=y)}
      else k=least(n0,n1);
      links[a]=times(times(times(up(n1),k),back(G)),links[a])
     }
    }
    for(let c=0;c<3;c++)p[3*i+c]=UP[c]*agree;
    for(let a=0;a<3;a++){const l=hypot(...links[a]);for(let c=0;c<4;c++)u[12*i+4*a+c]=links[a][c]/l}
   }
   this.time=0;this.count=0;this.gone=[];this.magnet=null;this.aside=0;this.charges=charges.map(({q,x})=>({q,x:[x,0,0],v:[0,0,0]}));this.seen.fill(-1);this.beyond();return this
  }
  // With two of them the grid stays where it is, and each charge is found by itself
  follow(dt){HedgehogWorld.World.prototype.follow.call(this,dt)}
  beyond(){HedgehogWorld.World.prototype.beyond.call(this)}
  /** All of the energy that is still here, with that of the waves */
  total(){
   const {s,v,u,p,sites,has,off,hold}=this;let t=this.energy();
   for(let i=0;i<sites;i++){
    const a=4*i,P=p[3*i]**2+p[3*i+1]**2+p[3*i+2]**2;let S=0,V=0;for(let c=0;c<4;c++){S+=s[a+c]**2;V+=v[a+c]**2}t+=V/2+hold*hold/2*P*S;
    for(let k=0;k<3;k++){if(!(has[i]>>k&1))continue;const j=4*(i+off[k]),l=12*i+4*k,q=times([u[l],-u[l+1],-u[l+2],-u[l+3]],[s[j],s[j+1],s[j+2],s[j+3]]);for(let c=0;c<4;c++)t+=(q[c]-s[a+c])**2/2}
   }return t
  }
 }
 return {World}
})();
