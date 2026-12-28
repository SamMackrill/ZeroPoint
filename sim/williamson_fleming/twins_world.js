/** Photons made two by two, by the same rules as twins.py. Each goes to a filter that stands at 0°, 60° or 120°, and goes through or is turned aside.
 * Lengths and times are in units that make light speed 1. The lamp is in the middle, the left filter is AWAY from it, and the right one is `late` further off, so the left photon is always split first. */
export const TwinsWorld=(()=>{
 const AWAY=10,STEP=60,LIGHT=299792.458,WIND=370,TILT=-7,{cos,sqrt,abs,max,min,floor,PI}=Math,rad=PI/180;
 /** Random numbers that come out the same for the same seed (mulberry32) */
 const dice=seed=>()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296};
 /** What a card says for 0°, 60° and 120°: 1 is through, 0 is aside. There are eight, from 0 to 7. */
 const says=(card,i)=>card>>2-i&1;
 /** How often twins with these cards do the same when their filters don't stand alike */
 const cardsAgree=deck=>deck.reduce((s,c)=>s+[[0,1],[0,2],[1,2]].filter(([i,j])=>says(c,i)===says(c,j)).length/3,0)/deck.length;
 class Twins{
  /** `rule` is "chance", "cards" or "told". `speed` is how fast word goes, in light speeds. */
  constructor({rule="chance",deck=[1,2,3,4,5,6],speed=100,late=2,seed=1}={}){Object.assign(this,{rule,deck:deck.length?deck:[0],speed,late,chance:dice(seed)});this.count=Array.from({length:3},()=>[0,0,0]);this.same=Array.from({length:3},()=>[0,0,0]);this.through=[0,0];this.sent=0}
  /** How fast word must be to get to the right filter before its photon does */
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
  add(c){this.sent++;this.count[c.i][c.j]++;if(c.x===c.y)this.same[c.i][c.j]++;if(c.x)this.through[0]++;if(c.y)this.through[1]++;return c}
  many(n){for(let k=0;k<n;k++)this.add(this.couple());return this}
  /** How many couples had filters that stood alike (or didn't), and which part of them did the same */
  tally(alike){let n=0,s=0;for(let i=0;i<3;i++)for(let j=0;j<3;j++)if((i===j)===alike){n+=this.count[i][j];s+=this.same[i][j]}return {n,part:n?s/n:null}}
  /** What it should come to in the long run */
  get meant(){return this.rule==="cards"?{same:1,other:cardsAgree(this.deck)}:this.rule==="told"&&this.inTime?{same:1,other:.25}:{same:.75,other:.375}}
 }
 // --- A day of looking for word that comes too late ----------------------------------------------
 /** How fast word must go in the aether to come in time between two places on an east-west line that measure at the same moment by their own clocks, at this minute of the day */
 const needed=(minute,wind=WIND,tilt=TILT)=>{const b=wind/LIGHT,g2=1/(1-b*b),a=abs(cos(tilt*rad)*cos(2*PI*minute/1440));return sqrt(g2*a*a+1-a*a)/max(sqrt(g2)*b*a,1e-300)};
 /** For how many minutes a day word comes too late */
 const tooLate=(speed,wind=WIND,tilt=TILT)=>{if(speed<=needed(0,wind,tilt))return 1440;let a=0,b=360;for(let k=0;k<200;k++){const m=(a+b)/2;if(needed(m,wind,tilt)<speed)a=m;else b=m}return 4*(360-a)};
 /** Twins measured all day, with filters that don't stand alike. We count those that do the same in each quarter of an hour. */
 class Day{
  constructor({speed=1e4,wind=WIND,seed=1}={}){Object.assign(this,{speed,wind,chance:dice(seed),minute:0,days:0});this.count=new Array(96).fill(0);this.same=new Array(96).fill(0)}
  get inTime(){return needed(this.minute,this.wind)<=this.speed}
  advance(minutes,each=20){
   const n=max(1,floor(minutes*each)),d=minutes/n,r=this.chance;
   for(let k=0;k<n;k++){this.minute+=d;if(this.minute>=1440){this.minute-=1440;this.days++}const b=min(95,floor(this.minute/15));this.count[b]++;
    // As in Twins: the first photon goes by chance, and the other by the plane it was told, or by its own
    const plane=180*r(),x=r()<cos(plane*rad)**2,then=this.inTime?(x?0:90):plane;if((r()<cos((then-(r()<.5?60:120))*rad)**2)===x)this.same[b]++}
   return this
  }
 }
 return {Twins,Day,needed,tooLate,says,cardsAgree,AWAY,STEP,WIND,LIGHT}
})();
