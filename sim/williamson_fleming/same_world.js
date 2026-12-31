/** A full sea of waves on one line. All run one way at the speed of light, and none has any weight. Each pair has a dial, and a turn of the dials that runs along moves the waves to other places. The same rules as in same.py. */
export const SameWorld=(()=>{
 const {PI,sin,cos,exp,log,sqrt,tan,tanh,atan,atan2,round,abs,min,max}=Math,TAU=2*PI;
 /** Fourier's sum of a list whose length is a power of two, in place */
 function sums(re,im){
  const n=re.length;
  for(let i=1,j=0;i<n;i++){let b=n>>1;for(;j&b;b>>=1)j^=b;j^=b;if(i<j){[re[i],re[j]]=[re[j],re[i]];[im[i],im[j]]=[im[j],im[i]]}}
  for(let l=2;l<=n;l<<=1){const h=l>>1,c=cos(TAU/l),s=-sin(TAU/l);for(let i=0;i<n;i+=l){let a=1,b=0;for(let j=i;j<i+h;j++){const k=j+h,x=re[k]*a-im[k]*b,y=re[k]*b+im[k]*a;re[k]=re[j]-x;im[k]=im[j]-y;re[j]+=x;im[j]+=y;[a,b]=[a*c-b*s,a*s+b*c]}}}
 }
 /** How often each wave of the sea ends up n places higher: a list for n from -size/2 to size/2-1 */
 function places(dials){
  const n=dials.length,re=new Float64Array(n),im=new Float64Array(n),out=new Float64Array(n);for(let i=0;i<n;i++){re[i]=cos(dials[i]);im[i]=sin(dials[i])}
  sums(re,im);for(let i=0;i<n;i++)out[(i+n/2)%n]=(re[i]**2+im[i]**2)/n/n;return out
 }
 /** Electrons, holes and energy (next to 2 pi over the length of the ring) of what the dials leave in a full sea. `much` is how full each place is: the sea ends in the middle of the list. */
 function count(dials){
  const p=places(dials),h=p.length/2;let electrons=0,holes=0,energy=0,sum=0;const much=new Float64Array(2*h);
  for(let n=-h;n<h;n++){const v=p[n+h];if(n>0)electrons+=n*v;else holes-=n*v;energy+=n*n*v/2;sum+=v;much[n+h]=1-sum}
  return {electrons,holes,energy,much}
 }
 /** One whole turn round a ring of length 1, at x from -1/2 to 1/2. `wide` is half its width at half its height. */
 const erf=x=>{let s=x,t=x;if(abs(x)>5)return Math.sign(x);for(let k=1;k<120;k++){t*=-x*x/k;s+=t/(2*k+1)}return s*2/sqrt(PI)};
 function turn(shape,x,wide){
  if(shape==="soft")return 2*atan(tan(PI*x)/tanh(PI*wide));if(shape==="round")return PI*erf(x/wide*sqrt(log(2)))/erf(sqrt(log(2))/2/wide);return PI*max(-1,min(1,x/wide))
 }
 /** Electrons and holes for each turn, if turns follow each other for ever. `turns` can also be a part. */
 function train(turns,shape,wide,size=4096){
  const p=places(Float64Array.from({length:size},(_,i)=>{const x=(i+.5)/size-.5;return turns*(turn(shape,x,wide)-TAU*x)}));let electrons=0,holes=0;p.forEach((v,i)=>{const n=i-size/2+turns;if(n>0)electrons+=n*v;else holes-=n*v});return {electrons,holes}
 }
 /** A soft whole turn at `at` on an endless line, and how steep it is there */
 const soft=(x,at=0,wide=1)=>PI+2*atan2(x-at,wide),steep=(x,at=0,wide=1)=>2*wide/((x-at)**2+wide**2);
 /** An electron on a ring that is `wide` at half its height: how many ripples of light it holds, and which part of its energy is theirs */
 function held(wide){const r=exp(-2*TAU*wide),theirs=r/(1-r);return {ripples:-log(1-r),part:theirs/(theirs+.5)}}
 /** What two whole turns cost, next to two that are far from each other, and how likely it is to find one electron at x and the other at y. All in half-widths. */
 const two=apart=>1+1/(1+(apart/2)**2);
 function chance(x,y,apart){const a=apart/2,each=q=>((q-a)**2+1)*((q+a)**2+1);return (x-y)**2/each(x)/each(y)*2*(1+a*a)/PI/PI}
 /** What the smallest ripple of k steps does: it lifts one wave out of any of the k highest places by k steps, each as often */
 const ways=k=>Array.from({length:k},(_,i)=>[i-k,i]);
 return {places,count,turn,train,soft,steep,held,two,chance,ways}
})();
