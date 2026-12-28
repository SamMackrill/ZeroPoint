// Free light and trapped light near a heavy ball, where light goes slower (fall.py). Lengths are in λ₀ and times in T₀, so light speed far away is 1.
//
// Light goes K times slower, with K = exp(2·heavy/r). Trapped light sits between two mirrors, one above and one below the sheet, and `trap` is π over the gap between them far from the ball.
// Light is slower because both its constants, ε and μ, are K times bigger. Near the ball the gap is K^(shrink/2) times smaller. With u for how strong the light is, K ∂²u/∂t² = ∇·(∇u/K) − trap²·u/K^(1−shrink). There is no force in it anywhere.
export const FallWorld=(()=>{
 const NX=288,NY=200,H=.0625,RIM=1,S0=-49/18,S1=3/2,S2=-3/20,S3=1/90,F1=3/4,F2=-3/20,F3=1/60;

 return class FallWorld{
  static BOX=[NX*H,NY*H];static ACROSS=NX;static DOWN=NY;static POINT=H;static RIM=RIM;
  /** How much slower light goes this far from the middle of the ball: the logarithm of K, and how fast that changes on the way out, over the distance */
  static slow({heavy,radius},r){return r<radius?[heavy*(3*radius*radius-r*r)/radius**3,-2*heavy/radius**3]:[2*heavy/r,-2*heavy/r**3]}
  /** How fast light swings, seen from far away, where K has this value and the square of how far it turns in each unit of length is k2 */
  static rate({trap,shrink},K,k2){return Math.sqrt(k2/(K*K)+trap*trap*K**(shrink-2))}
  /** Moves a tiny patch of light on: [x, y, how far it turns along x in each unit of length, and along y] */
  static ray(c,q,time,step=.02){
   const many=Math.max(1,Math.ceil(time/step-1e-9)),h=time/many,go=q=>{const [L,s]=FallWorld.slow(c,Math.hypot(q[0],q[1])),K=Math.exp(L),k2=q[2]*q[2]+q[3]*q[3],w=FallWorld.rate(c,K,k2),pull=s*(2*k2/(K*K)+(2-c.shrink)*c.trap**2*K**(c.shrink-2))/(2*w),m=1/(K*K*w);return [q[2]*m,q[3]*m,pull*q[0],pull*q[1]]};
   return FallWorld.onward(q,go,h,many)
  }
  /** Moves a stone on, as Einstein's general relativity says. Outside the ball that is exact, inside it is only a rough guess. The stone's clock goes √B times as fast as one far away, and √A is how much shorter its ruler is. */
  static stone(c,q,time,step=.02){
   const many=Math.max(1,Math.ceil(time/step-1e-9));
   return FallWorld.onward(q,q=>{const [L,s]=FallWorld.slow(c,Math.hypot(q[0],q[1])),f=L/2,A=(1+f/2)**4,B=((1-f/2)/(1+f/2))**2,k2=q[2]*q[2]+q[3]*q[3],w=Math.sqrt(B*(1+k2/A)),less=2/(1-f*f/4),pull=s/2*(B*less+B/A*k2*(less+2/(1+f/2)))/(2*w),m=B/(A*w);return [q[2]*m,q[3]*m,pull*q[0],pull*q[1]]},time/many,many)
  }
  /** What to start a stone with, thrown at a share of light speed there */
  static thrown(c){const f=FallWorld.slow(c,Math.hypot(...c.at))[0]/2,b2=c.speed[0]**2+c.speed[1]**2;return [...c.at,...c.speed.map(v=>v/Math.sqrt(1-b2)*(1+f/2)**2)]}
  static onward(q,go,h,many){const add=(a,b,f)=>a.map((v,i)=>v+f*b[i]);for(let i=0;i<many;i++){const a=go(q),b=go(add(q,a,h/2)),c=go(add(q,b,h/2)),d=go(add(q,c,h));q=q.map((v,i)=>v+h/6*(a[i]+2*b[i]+2*c[i]+d[i]))}return q}
  /** Which way light turns at the start, when it is thrown at a share of light speed there, or `turns` for free light */
  static launch(c){if(!c.trap)return [c.turns,0];const K=Math.exp(FallWorld.slow(c,Math.hypot(...c.at))[0]),b2=c.speed[0]**2+c.speed[1]**2;return c.speed.map(v=>v/Math.sqrt(1-b2)*c.trap*K**(c.shrink/2))}

  constructor({heavy=.2,radius=1.2,trap=40,shrink=1,at=[-5,0],speed=[0,0],turns=10,wide=.7,step=.0125}={}){
   Object.assign(this,{heavy,radius,trap,shrink,at,speed,turns,wide,step,time:0});const n=NX*NY;
   for(const k of ["now","last","K","own","flat","px","py"])this[k]=new Float64Array(n);
   for(let j=0,q=0;j<NY;j++)for(let i=0;i<NX;i++,q++){
    const x=(i-NX/2)*H,y=(j-NY/2)*H,[L,s]=FallWorld.slow(this,Math.hypot(x,y)),N2=Math.exp(-2*L)*step*step;
    this.K[q]=Math.exp(L);this.flat[q]=N2/(H*H);this.own[q]=2+2*S0*this.flat[q]-step*step*trap*trap*Math.exp((shrink-2)*L);this.px[q]=N2*s*x/H;this.py[q]=N2*s*y/H}
   const soak=n=>Float64Array.from({length:n},(_,i)=>{const e=Math.min(i,n-1-i)*H;return e<RIM?Math.exp(-8*step*(1-e/RIM)**2):1});this.rimX=soak(NX);this.rimY=soak(NY);
   // A soft patch of light, now and one step ago. Steps make everything swing a little fast, and so go a little fast along the same path, so the clock is put right.
   const k=this.k=FallWorld.launch(this),K=Math.exp(FallWorld.slow(this,Math.hypot(...at))[0]),w=this.w=FallWorld.rate(this,K,k[0]**2+k[1]**2);
   this.turn=2*Math.asin(w*step/2);this.tick=step/Math.sqrt(1-(w*step/2)**2);const go=k.map(v=>v/(K*K*w)*this.tick);
   for(let j=3,q;j<NY-3;j++)for(let i=3;i<NX-3;i++){q=j*NX+i;const x=(i-NX/2)*H-at[0],y=(j-NY/2)*H-at[1],patch=(a,b)=>Math.exp(-(a*a+b*b)/(4*wide*wide))/Math.sqrt(this.K[q]),turn=k[0]*x+k[1]*y;this.now[q]=patch(x,y)*Math.cos(turn);this.last[q]=patch(x+go[0],y+go[1])*Math.cos(turn+this.turn)}
  }
  advance(){
   const {now:u,last:v,own,flat,px,py,rimX,rimY}=this,A=NX,B=2*NX,C=3*NX;
   for(let j=3;j<NY-3;j++){
    const r=rimY[j];
    for(let i=3,q=j*NX+3;i<NX-3;i++,q++){
     const a1=u[q+1],a2=u[q+2],a3=u[q+3],b1=u[q-1],b2=u[q-2],b3=u[q-3],c1=u[q+A],c2=u[q+B],c3=u[q+C],d1=u[q-A],d2=u[q-B],d3=u[q-C];
     // What was there a step ago is not needed again, so the new light goes in its place
     v[q]=(own[q]*u[q]+flat[q]*(S1*(a1+b1+c1+d1)+S2*(a2+b2+c2+d2)+S3*(a3+b3+c3+d3))-px[q]*(F1*(a1-b1)+F2*(a2-b2)+F3*(a3-b3))-py[q]*(F1*(c1-d1)+F2*(c2-d2)+F3*(c3-d3))-v[q])*r*rimX[i]}}
   // Only near the edges does the light of the last step fade as well
   const edge=Math.ceil(RIM/H);for(let j=3;j<NY-3;j++){const r=rimY[j],whole=j<edge||j>=NY-edge;for(let i=3,q=j*NX+3;i<NX-3;i++,q++){if(!whole&&i===edge){i=NX-edge;q=j*NX+i}u[q]*=r*rimX[i]}}
   this.now=v;this.last=u;this.time+=this.tick
  }
  /** The two halves of the swing at one place, half a step ago */
  halves(q){return [(this.now[q]+this.last[q])/2/Math.cos(this.turn/2),(this.last[q]-this.now[q])/2/Math.sin(this.turn/2)]}
  /** Where the light is on average, how much there is, and which way it turns */
  look(){
   const {now,last,K}=this,p=1/4/Math.cos(this.turn/2)**2,m=1/4/Math.sin(this.turn/2)**2;let all=0,sx=0,sy=0,n=0,kx=0,ky=0;
   for(let j=3;j<NY-3;j++)for(let i=3,q=j*NX+3;i<NX-3;i++,q++){
    const a=now[q]+last[q],b=last[q]-now[q],s=p*a*a+m*b*b;if(s<1e-9)continue;const e=K[q]*s;all+=e;sx+=e*(i-NX/2);sy+=e*(j-NY/2);n+=s;
    // How fast the turning changes from one place to the next: the other half times the slope of this one, less the other way about
    const slope=(f,g)=>(F1*(f[q+g]-f[q-g])+F2*(f[q+2*g]-f[q-2*g])+F3*(f[q+3*g]-f[q-3*g]))/H,ux=slope(now,1),vx=slope(last,1),uy=slope(now,NX),vy=slope(last,NX);kx+=b*(ux+vx)-a*(vx-ux);ky+=b*(uy+vy)-a*(vy-uy)}
   const c=1/4/Math.cos(this.turn/2)/Math.sin(this.turn/2);return {x:sx*H/all,y:sy*H/all,much:all*H*H,k:[c*kx/n,c*ky/n],time:this.time-this.tick/2}
  }
 }
})();
