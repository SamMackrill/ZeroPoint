/** Turns of the pairs in full space. The same rules as in wall.py. hbar, light speed and the weight of an electron are 1. */
export const WallWorld=(()=>{
 const {PI,sqrt,hypot,sin,cos,atan,sinh,abs,max,min,log,exp}=Math,ALPHA=1/137.035999;
 /** How far light's swing is twisted by a wall in which the dials go round this often, in radians. The thickness doesn't matter. */
 const twist=turns=>atan(ALPHA*turns);
 /** The same for a thin film on a base that bends light this much */
 const film=(turns,index)=>atan(2*ALPHA*turns/(1+index));
 /** Where the dial points at x, if it goes round once within `wide`, and how steep it is */
 const dial=(x,wide)=>2*PI*(.5+atan(sinh(max(-40,min(40,x/wide))))/PI),steep=(x,wide)=>2/wide/Math.cosh(max(-40,min(40,x/wide)));
 /** The energies on one rung in a magnet, for waves with this push along the field, where the dials have this slope */
 function rung(level,push,field,slope=0){
  const e=hypot(push,1);if(!level)return [slope/2-e,slope/2+e];
  const a=hypot(sqrt(2*level*field),e+slope/2),b=hypot(sqrt(2*level*field),e-slope/2);return [-a,-b,b,a].sort((p,q)=>p-q)
 }
 /** Where the wave nearest to zero sits, and how much charge that leaves on each line, from the sums of wall.py */
 function held(data,wide){const w=data.walls;let i=0;while(i<w.length-2&&w[i+1][0]<wide)i++;const s=max(0,min(1,(wide-w[i][0])/(w[i+1][0]-w[i][0]))),energy=w[i][2]+s*(w[i+1][2]-w[i][2]);return {energy,charge:energy<0?1:0}}
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 /** The two fields of a flash that runs along `way` and swings along `swing` (square to each other, each of length 1) */
 const flash=(way,swing,much=1)=>[swing.map(v=>v*much),cross(way,swing).map(v=>v*much)];
 /** How far the electric and the magnetic field of all of them together point the same way */
 function lined(...all){const [e,b]=[0,1].map(k=>[0,1,2].map(i=>all.reduce((s,f)=>s+f[k][i],0)));return e[0]*b[0]+e[1]*b[1]+e[2]*b[2]}
 /** How much of its own field goes through a ring, for each bit of current and of radius. `thin` is how thick the line is, next to the radius. */
 function through(thin){
  const r=1-thin,k2=4*r/(1+r)**2,root=sqrt(k2);let a=1,b=thin/(2-thin),s=k2/2,p=.5;
  while(abs(a-b)>1e-15){const c=(a-b)/2;[a,b]=[(a+b)/2,sqrt(a*b)];p*=2;s+=p*c*c}
  const k=PI/2/a;return sqrt(r)*((2/root-root)*k-2/root*k*(1-s))
 }
 /** How many lines go through a ring whose magnet is as strong as an electron's, how small it has to be for a whole one, and what one whole line would weigh */
 const own=(radius,thin)=>ALPHA/PI*through(thin)/radius,full=thin=>ALPHA/PI*through(thin),price=(radius,thin)=>PI/ALPHA/(2*radius*through(thin));
 /** What the pairs weigh in a very strong magnet, in powers of ten of an eV, and one over the strength of a charge there: read off between the rows that wall.py worked out. `hidden` says if pairs line up round each charge. */
 function weighs(rows,apart,hidden=true){
  const x=log(max(rows[0][0],min(rows.at(-1)[0],apart))),i=max(1,rows.findIndex(q=>log(q[0])>=x)),[a,b]=[rows[i-1],rows[i]],s=(x-log(a[0]))/(log(b[0])-log(a[0])),k=hidden?3:4;return {weight:a[k]+(b[k]-a[k])*s,over:a[1]+(b[1]-a[1])*s}
 }
 return {ALPHA,twist,film,dial,steep,rung,held,flash,lined,through,own,full,price,weighs};
})();
