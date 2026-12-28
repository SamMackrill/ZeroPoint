/** Photons made two by two, by the same rules as twins.py. Each goes to a filter that stands at 0°, 60° or 120°, and goes through or is turned aside.
 * Lengths and times are in units that make light speed 1. The left filter is AWAY from the lamp, and the right one is `late` further off. If `late` isn't 0, the left photon is split first. */
export const TwinsWorld=(()=>{
 const AWAY=10,STEP=60,LIGHT=299792.458,WIND=370,TILT=-7,{cos,sqrt,abs,max,min,floor,round,PI}=Math,rad=PI/180;
 /** Random numbers that come out the same for the same seed (mulberry32) */
 const dice=seed=>()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296};
 /** What a card says for 0°, 60° and 120°: 1 is through, 0 is aside. There are eight, from 0 to 7. */
 const says=(card,i)=>card>>2-i&1;
 /** How often twins with these cards do the same when their filters don't stand alike */
 const cardsAgree=deck=>deck.reduce((s,c)=>s+[[0,1],[0,2],[1,2]].filter(([i,j])=>says(c,i)===says(c,j)).length/3,0)/deck.length;
 class Twins{
  /** `rule` is "chance", "cards" or "told". `speed` is how fast word goes, in light speeds. */
  constructor({rule="chance",deck=[1,2,3,4,5,6],speed=100,late=2,seed=1}={}){Object.assign(this,{rule,deck:deck.length?deck:[0],speed,late,chance:dice(seed)});this.count=Array.from({length:3},()=>[0,0,0]);this.same=Array.from({length:3},()=>[0,0,0]);this.went=[0,1].map(()=>Array.from({length:3},()=>[0,0,0]));this.sent=0}
  /** How fast word must be to get to the right filter by the time that its photon does */
  get needed(){return this.late>0?(2*AWAY+this.late)/this.late:Infinity}
  get inTime(){return this.speed>=this.needed}
  /** What happens to one couple: which way the filters stand, what each photon does, in which plane each pair turns before and after, and where word catches up with the right one */
  couple(){
   const r=this.chance,plane=180*r(),card=this.deck[floor(this.deck.length*r())],i=floor(3*r()),j=floor(3*r()),go=(p,a)=>r()<cos((p-a)*rad)**2;let x,y,then=plane,caught=null;
   if(this.rule==="cards"){x=!!says(card,i);y=!!says(card,j)}
   else{x=go(plane,STEP*i);if(this.rule==="told"&&this.inTime){then=STEP*i+(x?0:90);caught=AWAY+2*AWAY/max(1e-9,this.speed-1)}y=go(then,STEP*j)}
   return {plane,card,i,j,x,y,then,caught}
  }
  /** Take down what a couple did */
  add(c){this.sent++;this.count[c.i][c.j]++;if(c.x===c.y)this.same[c.i][c.j]++;if(c.x)this.went[0][c.i][c.j]++;if(c.y)this.went[1][c.i][c.j]++;return c}
  many(n){for(let k=0;k<n;k++)this.add(this.couple());return this}
  /** How many couples had filters that stood alike (or didn't), and which part of them did the same */
  tally(alike){let n=0,s=0;for(let i=0;i<3;i++)for(let j=0;j<3;j++)if((i===j)===alike){n+=this.count[i][j];s+=this.same[i][j]}return {n,part:n?s/n:null}}
  /** Which part of the photons went through the right filter while the left one stood at angle i. If it told of i, one could send messages. */
  right(i){const n=this.count[i].reduce((a,b)=>a+b);return n?this.went[1][i].reduce((a,b)=>a+b)/n:null}
  /** What it should come to in the long run */
  get meant(){return this.rule==="cards"?{same:1,other:cardsAgree(this.deck)}:this.rule==="told"&&this.inTime?{same:1,other:.25}:{same:.75,other:.375}}
 }
 // --- A day of looking for word that comes too late ----------------------------------------------
 /** How fast we go along an east-west line, in light speeds. The clock starts when the line points as nearly along our way as it can. */
 const along=(minute,wind=WIND,tilt=TILT)=>{const v=wind/LIGHT*cos(tilt*rad)*cos(2*PI*minute/1440);return abs(v)<1e-15?0:v};
 /** How fast word must go in the aether to come in time between two places on that line. `off` is by how much the one is measured later by our clocks, as a part of the time that light takes from place to place (equation 2 of Salart and others). */
 const needed=(minute,wind=WIND,tilt=TILT,off=0)=>sqrt(1+(1-(wind/LIGHT)**2)*(1-off*off)/(off+along(minute,wind,tilt))**2);
 /** Word comes too late if `off` and our speed along the line come to less than this, either way */
 const edge=(speed,wind=WIND)=>speed<=1?Infinity:sqrt((1-(wind/LIGHT)**2)/(speed*speed-1));
 /** For how many minutes a day word comes too late, if both are measured at exactly the same time by our clocks */
 const tooLate=(speed,wind=WIND,tilt=TILT)=>{const most=along(0,wind,tilt),e=edge(speed,wind);return e>=most?1440:4*1440/(2*PI)*Math.asin(e/most)};
 /** For which part of the couples word comes too late at this minute, if the photons of a couple come in step only to within `spread` */
 const lost=(speed,minute,{wind=WIND,tilt=TILT,spread=0}={})=>{
  const b=along(minute,wind,tilt),e=edge(speed,wind);if(!spread)return abs(b)<e?1:0;
  // Add up the bell curve over the values of `off` for which word is late
  const lo=max(-8,(-e-b)/spread),hi=min(8,(e-b)/spread),n=400;if(hi<=lo)return 0;let s=0;for(let k=0;k<=n;k++)s+=(k%n?k%2?4:2:1)*Math.exp(-((lo+(hi-lo)*k/n)**2)/2);return min(1,s*(hi-lo)/n/3/sqrt(2*PI))
 };
 /** Twins measured all day, with filters that don't stand alike. We count those that do the same in each quarter of an hour. */
 class Day{
  constructor({speed=1e4,wind=WIND,tilt=TILT,spread=0,seed=1}={}){Object.assign(this,{speed,wind,tilt,spread,chance:dice(seed),minute:0,days:0});this.count=new Array(96).fill(0);this.same=new Array(96).fill(0)}
  /** Go on by so many minutes, with so many couples in each, at times that go by chance */
  advance(minutes,each=20){
   if(!(minutes>0))return this;const n=max(1,round(minutes*each)),r=this.chance;
   for(let k=0;k<n;k++){
    const when=(this.minute+minutes*r())%1440,b=min(95,floor(when/15)),off=this.spread?this.spread*sqrt(-2*Math.log(1-r()))*cos(2*PI*r()):0;this.count[b]++;
    // As in Twins: the first photon goes by chance, and the other by the plane it was told, or by its own
    const plane=180*r(),x=r()<cos(plane*rad)**2,then=needed(when,this.wind,this.tilt,off)<=this.speed?(x?0:90):plane;if((r()<cos((then-(r()<.5?60:120))*rad)**2)===x)this.same[b]++}
   this.minute+=minutes;while(this.minute>=1440){this.minute-=1440;this.days++}return this
  }
 }
 return {Twins,Day,needed,tooLate,edge,lost,says,cardsAgree,AWAY,STEP,WIND,LIGHT}
})();
