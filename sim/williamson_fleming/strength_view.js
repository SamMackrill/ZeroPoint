// --- How strong is a charge? ---
const strengthData=/*STRENGTH*/;
const strengths=(()=>{
 const D=strengthData,S=D.set,{kinds,heavier,Pair}=StrengthWorld,{min,max,abs,round,floor,hypot,sin,cos,exp,log,log10,PI}=Math,TAU=2*PI,clamp=(v,a,b)=>max(a,min(b,v)),GOLD="#ffd76a",TEAL="#5fd4c6",FAINT="#cfe0ea",PLUS="255,128,108",MINUS="118,186,255";
 const el=k=>$("Unit"+k),put=(k,v)=>{const e=el(k);if(e.textContent!==v)e.textContent=v},value=k=>+el(k).value,pressed=(box,k)=>[...el(box).children].forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.k===k)));
 const night=(g,W,H)=>{const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,"#0b2135");q.addColorStop(1,"#040b15");g.fillStyle=q;g.fillRect(0,0,W,H)},say=(g,t,x,y,align="center",size=12,color=FAINT)=>{g.font=`600 ${size}px system-ui,sans-serif`;g.textAlign=align;g.fillStyle=color;g.fillText(t,x,y)},dot=(g,x,y,r,color)=>{g.fillStyle=color;g.beginPath();g.arc(x,y,r,0,TAU);g.fill()};
 const arrow=(g,x,y,u,v,color,w=2,dash=[])=>{const l=hypot(u,v);if(l<2)return;const a=u/l,b=v/l,h=min(10,.6*l);g.strokeStyle=g.fillStyle=color;g.lineWidth=w;g.setLineDash(dash);g.beginPath();g.moveTo(x,y);g.lineTo(x+u-a*h*.8,y+v-b*h*.8);g.stroke();g.setLineDash([]);g.beginPath();g.moveTo(x+u,y+v);g.lineTo(x+u-a*h-b*h*.5,y+v-b*h+a*h*.5);g.lineTo(x+u-a*h+b*h*.5,y+v-b*h-a*h*.5);g.fill()};
 const up=v=>String(v).replace(/-/,"⁻").replace(/\d/g,d=>"⁰¹²³⁴⁵⁶⁷⁸⁹"[d]),FULL=1/S.alpha;
 /** A length in units of ħ/mc, in words */
 const length=v=>{const m=v*S.pm*1e-12,k=floor(log10(m)+1e-9);return abs(v/S.planck-1)<.01?"Planck’s length":m>=1e-13?num(m*1e12,2)+" pm":m>=1e-15?num(m*1e15,m>=1e-14?0:1)+" fm":m>=1e-18?num(m*1e18,m>=1e-17?0:1)+" am":`${num(m/10**k,0)} × 10${up(k)} m`};
 let clock=0;

 // --- One pair, live --------------------------------------------------------------------------------------
 // At the right end of the slider the field is as strong as it gets some .03 pm from an electron
 const MOST=1.2,SLOW=4*PI,pair=new Pair();let way="jerk",since=0,path=[],trail=[],field=0;
 const target=()=>way==="off"?0:MOST*value("Field"),now=()=>{const f=target();if(way!=="gently")return f;const s=min(1,since/SLOW);return f*s*s*(3-2*s)};
 function begin(k){way=k;pair.rest();since=0;path=[];trail=[];field=now()}
 function run(dt){for(let left=dt;left>1e-9;){const h=min(.02,left);field=now();pair.advance(h,field);since+=h;left-=h}const [x,y]=pair.middle;trail.push([x,y]);if(trail.length>90)trail.shift();if(!path.length||since-path.at(-1)[0]>.08)path.push([since,x,pair.leans(field)]);while(path.length&&path[0][0]<since-32)path.shift()}
 function stage(){
  const [g,W,H]=fit(el("One"));night(g,W,H);const X=W*.42,Y=H*.52,k=min(W*.27,H*.36)/.5,[x,y]=pair.middle,px=X+x*k,py=Y-y*k,home=pair.reach*k;
  g.strokeStyle=TEAL;g.lineWidth=1.6;g.setLineDash([5,4]);g.beginPath();g.arc(X,Y,home,0,TAU);g.stroke();g.setLineDash([]);
  // The charge that makes the field, brighter the stronger it is
  const s=clamp(field/MOST,0,1),cx=W-40;if(s>.01){const q=g.createRadialGradient(cx,Y,0,cx,Y,60*s+14);q.addColorStop(0,`rgba(${PLUS},${.35+.6*s})`);q.addColorStop(1,`rgba(${PLUS},0)`);dot(g,cx,Y,60*s+14,q);g.fillStyle="#fff";g.font="700 20px system-ui,sans-serif";g.textAlign="center";g.fillText("+",cx,Y+7);for(const v of [-.8,-.42,.42,.8])arrow(g,X-.2*W,Y+v*k*.62,(.12+.26*s)*W,0,`rgba(${PLUS},${.16+.34*s})`,1.5)}
  // The wave, its home, and the stick between them
  const c=g.createRadialGradient(px,py,0,px,py,.46*k);c.addColorStop(0,`rgba(${MINUS},.62)`);c.addColorStop(.45,`rgba(${MINUS},.26)`);c.addColorStop(1,`rgba(${MINUS},0)`);dot(g,px,py,.46*k,c);
  g.lineWidth=2;for(let i=1;i<trail.length;i++){g.strokeStyle=`rgba(255,215,106,${.75*i/trail.length})`;g.beginPath();g.moveTo(X+trail[i-1][0]*k,Y-trail[i-1][1]*k);g.lineTo(X+trail[i][0]*k,Y-trail[i][1]*k);g.stroke()}
  g.lineCap="round";g.lineWidth=7;const mx=(X+px)/2,my=(Y+py)/2;g.strokeStyle=`rgb(${PLUS})`;g.beginPath();g.moveTo(X,Y);g.lineTo(mx,my);g.stroke();g.strokeStyle=`rgb(${MINUS})`;g.beginPath();g.moveTo(mx,my);g.lineTo(px,py);g.stroke();g.lineCap="butt";
  dot(g,X,Y,7,`rgb(${PLUS})`);dot(g,px,py,8,`rgb(${MINUS})`);say(g,`as far as it can stray, ${num(pair.reach*S.pm,3)} pm`,X,Y+home+18,"center",11,TEAL);say(g,"its home, now a bit plus",X-10,Y-14,"right",11,`rgb(${PLUS})`);say(g,"the wave’s middle, minus",px+12,py-14,"left",11,`rgb(${MINUS})`)
 }
 function oneWords(){
  put("Stray",num(pair.middle[0]*S.pm,3)+" pm");put("Reach",num(pair.reach*S.pm,3)+" pm");put("FieldOut",percent(target()/MOST));put("EnergyOut",num(pair.energy,1)+" mc²");pressed("Ways",way);
  put("OneSay",way==="off"||!target()?"With no field the wave’s middle stays at home. Nobody can tell that there is a pair at all.":
   way==="jerk"?"You jerked it, so the wave’s middle goes round and round. That is the trembling, and nothing here stops it. But it no longer goes round its home. On average it is now nearer to the charge.":
   since<SLOW?"The field comes on slowly, and the wave’s middle follows. It hardly trembles.":"The field came on slowly, so the wave’s middle just moved over and stays there. Some minus is now nearer to the charge, and has left plus behind. That is a pair that has been lined up.")
 }
 const percent=(v,d=0)=>num(100*v,d).replace(/^−(?=0(\.0*)?$)/,"")+"%";
 function pathPlot(){
  const [g,W,H]=fit(el("Path")),end=max(32,since),a=axes(g,W,H,{x0:end-32,x1:end,y0:-.03,y1:.5*S.pm*1.05,yt:[0,.05,.1,.15],yf:v=>num(v,2)+" pm",xt:[],xl:"Time"});
  g.save();g.beginPath();g.rect(a.L,a.T-4,a.right-a.L,a.bottom-a.T+4);g.clip();if(path.length>1){line(g,path.map(q=>[a.x(q[0]),a.y(q[2]*S.pm)]),css("--amber"),1.8,[5,4]);line(g,path.map(q=>[a.x(q[0]),a.y(q[1]*S.pm)]),css("--sea"),2.6)}g.restore()
 }
 function oneAll(){stage();oneWords();pathPlot()}

 // --- A charge among all of them ---------------------------------------------------------------------------
 // A drawing. Finer pairs come later in the list, and each leans by what is left for it.
 const seed=(()=>{let s=11;return ()=>(s=(s*16807)%2147483647)/2147483647})(),MANY=800,FAR=3.1,STICKS=Array.from({length:MANY},(_,i)=>{const h=2*seed()-1,a=TAU*seed(),r=.34+(FAR-.34)*seed()**.6,q=(1-h*h)**.5,out=[q*cos(a),q*sin(a),h],b=TAU*seed(),z=2*seed()-1,w=(1-z*z)**.5,n=[w*cos(b),w*sin(b),z],o=abs(z)<.8?[0,0,1]:[1,0,0],e1=[n[1]*o[2]-n[2]*o[1],n[2]*o[0]-n[0]*o[2],n[0]*o[1]-n[1]*o[0]],l=hypot(...e1),e=e1.map(v=>v/l),f=[n[1]*e[2]-n[2]*e[1],n[2]*e[0]-n[0]*e[2],n[0]*e[1]-n[1]*e[0]];return {r,out,e,f,turn:TAU*seed(),fast:1.4+1.6*i/MANY,long:.15*(1-.62*i/MANY)}});
 const NAMES={electrons:"with pairs of electrons only",light:"with muons and taus as well",all:"with all that was counted",both:"with Fleming’s heavy family too"};
 let which="all",yaw=.5,tilt=.3,look=null;
 const finest=(v=value("Finest"))=>v>=100?S.planck:exp(v/100*log(S.planck)),one=(d=finest(),k=which)=>kinds(D,d,k);
 function crowd(g,W,H,{sum=one(),turn=yaw,lean=tilt,plain=false,t=clock}={}){
  night(g,W,H);const X=W*(plain?.5:.44),m=min(W/2/(plain?2.5:2.9),H/2/2.1),a=cos(turn),b=sin(turn),c=cos(lean),d=sin(lean),at=([x,y,z])=>{const u=b*x-a*y;return [X+(a*x+b*y)*m,H/2+(u*d-z*c)*m,-u*c-z*d]},items=[],n=clamp(round(7*sum),14,MANY);
  for(let i=0;i<n;i++){const s=STICKS[i],p=s.turn+s.fast*t,q=min(6,120/max(sum,1)/s.r**2),v=[0,1,2].map(k=>s.e[k]*cos(p)+s.f[k]*sin(p)-q*s.out[k]),l=hypot(...v)||1,x=s.out.map(w=>w*s.r),h=at(x),L=s.long*(plain?1.35:1),A=at(x.map((w,k)=>w+L*v[k]/l)),B=at(x.map((w,k)=>w-L*v[k]/l)),near=clamp(.62-.2*h[2],.16,1);
   items.push([h[2],()=>{g.lineCap="round";g.lineWidth=max(1.2,.045*m*(s.long/.15))*(.75+.25*near);g.strokeStyle=`rgba(${PLUS},${near})`;g.beginPath();g.moveTo(h[0],h[1]);g.lineTo(A[0],A[1]);g.stroke();g.strokeStyle=`rgba(${MINUS},${near})`;g.beginPath();g.moveTo(h[0],h[1]);g.lineTo(B[0],B[1]);g.stroke()}])}
  const ball=(x,y,r)=>{const q=g.createRadialGradient(x,y,0,x,y,r*2.2);q.addColorStop(0,`rgba(${MINUS},.95)`);q.addColorStop(.4,`rgba(${MINUS},.55)`);q.addColorStop(1,`rgba(${MINUS},0)`);dot(g,x,y,r*2.2,q);g.fillStyle="#fff";g.font=`700 ${round(r*1.7)}px system-ui,sans-serif`;g.textAlign="center";g.fillText("−",x,y+r*.55)};
  items.push([0,()=>ball(X,H/2,.16*m)]);items.sort((p,q)=>q[0]-p[0]).forEach(i=>i[1]());g.lineCap="butt";if(plain)return;
  const x=W-min(W*.42,190),y=H-34,real=16;g.fillStyle="rgba(5,14,24,.78)";g.fillRect(x-34,y-34,W-x+34,68);ball(x-10,y,9);arrow(g,x+6,y,min(W-x-18,real*FULL/max(sum,1e-3)),0,"#fff",3);arrow(g,x+6,y+18,real,0,GOLD,2,[3,3]);say(g,"the push on a second one",W-10,y-18,"right",11);say(g,"a real one",x+6+real+8,y+22,"left",11,GOLD)
 }
 function globe(){const [g,W,H]=fit(el("All"));crowd(g,W,H)}
 const over=s=>s<1?num(1/s,1):"1/"+num(s,s<10?1:0);
 function allWords(){
  const s=one(),v=value("Finest"),end=v>=100;put("Strong",over(s));put("Who",NAMES[which]);put("FinestOut",length(finest()));pressed("Kinds",which);
  put("AllSay",s<2?"There are hardly any pairs yet, so each has to lean right over. Hardly anything holds the charge back, and it pushes with great force. Let in finer pairs.":
   (end?"":"Let in finer pairs, and they share the work: each leans less, and the charge gets weaker. ")+`${end?"Down to Planck’s length":"With what is there now,"} the pairs give ${num(s,s<10?1:0)} of the 137 that a real charge needs, so ours is ${num(FULL/s,s>40?1:0)} times too strong. `+
   (which==="both"?"Fleming’s heavy family is a guess. Nobody has seen it.":which==="all"&&end?"Nobody chose that number. It follows from what was counted, if the rate stays the same for finer pairs.":"More kinds of pairs would make it weaker."))
 }
 const LINES=[["electrons","--lilac","electrons"],["light","--blue","and muons and taus"],["all","--sea","and all that was counted"],["both","--amber","and Fleming’s heavy family"]],DEEP=v=>["0.4 pm","4 am","4 × 10⁻²³ m"][v/5]??"";
 function sums(){
  const [g,W,H]=fit(el("Sums")),far=-log10(S.planck),a=axes(g,W,H,{x0:0,x1:far*1.02,y0:0,y1:150,yt:[0,25,50,75,100,125],yf:v=>v?"1/"+v:"",xt:[0,5,10],xf:DEEP,xl:"How fine the finest pairs are"}),seen=log10(1.93e5/S.electron*1e3);
  g.fillStyle=css("--line");g.globalAlpha=.45;g.fillRect(a.L,a.T,a.x(seen)-a.L,a.bottom-a.T);g.globalAlpha=1;
  line(g,[[a.L,a.y(FULL)],[a.right,a.y(FULL)]],css("--ink"),1.4,[5,4]);g.font="600 11px system-ui,sans-serif";g.fillStyle=css("--sub");g.textAlign="left";g.fillText("a real charge",a.L+6,a.y(FULL)-5);g.fillText("seen so far",a.L+6,a.T+34);line(g,[[a.x(far),a.T],[a.x(far),a.bottom]],css("--line"),1.4);g.textAlign="right";g.fillText("Planck’s length",a.x(far)-5,a.y(FULL)-5);
  for(const [k,color] of LINES)line(g,D.lengths.map((d,i)=>[-log10(d),D.sums[k][i]]).filter(q=>q[0]<=far).concat([[far,D.ends[k]]]).map(q=>[a.x(q[0]),a.y(q[1])]),css(color),k===which?3.4:1.7);
  dot(g,a.x(-log10(finest())),a.y(one()),6,css(LINES.find(q=>q[0]===which)[1]))
 }
 function allAll(){globe();allWords();sums()}

 // --- What comes out ---------------------------------------------------------------------------------------
 const LOW=.25,TOP=200,ENDS=[log10(LOW),log10(TOP)],MZ=91.19,meet=()=>10**(ENDS[0]+value("Meet")/300*(ENDS[1]-ENDS[0]));
 /** The readings next to this energy, taken together */
 const rate=e=>{let near=D.rates.filter(q=>abs(log(q[0]/e))<.006);if(!near.length){const best=min(...D.rates.map(q=>abs(log(q[0]/e))));near=D.rates.filter(q=>abs(log(q[0]/e))<best*1.01+1e-9)}let s=0,w=0;for(const [,r,d] of near){const k=1/max(d,.02*r)**2;s+=k*r;w+=k}return s/w};
 const RINGS=[[.7755,"ρ"],[.7827,"ω"],[1.0195,"φ"],[3.0969,"J/ψ"],[3.6861,"ψ′"],[9.4603,"Υ"],[MZ,"Z"]],SHARP=[3.0969,3.6861,9.4603];
 function count(){
  const e=meet(),[g,W,H]=fit(el("Count")),a=axes(g,W,H,{x0:ENDS[0],x1:ENDS[1],y0:-2,y1:4,yt:[-2,-1,0,1,2,3],yf:v=>num(10**v,v<0?-v:0),xt:[.3,1,3,10,30,100].map(log10),xf:v=>num(10**v,v<-.1?1:0)+" GeV",xl:"Energy of the meeting"}),at=(x,r)=>[a.x(log10(x)),a.y(clamp(log10(r),-2,4))];
  // How far we add up
  const stop=min(e,S.last);if(e>S.first){g.fillStyle=css("--amber");g.globalAlpha=.13;g.fillRect(a.x(log10(S.first)),a.T,a.x(log10(stop))-a.x(log10(S.first)),a.bottom-a.T);g.globalAlpha=1}
  g.strokeStyle=css("--sea");g.lineWidth=1.6;for(const x of SHARP){const [p,q]=at(x,3);g.beginPath();g.moveTo(p,q);g.lineTo(p,a.y(3.3));g.stroke()}
  g.fillStyle=css("--sea");g.globalAlpha=.75;for(const [x,r] of D.rates){const [p,q]=at(x,r);g.fillRect(p-1.4,q-1.4,2.8,2.8)}g.globalAlpha=1;
  g.font="700 13px system-ui,sans-serif";g.fillStyle=css("--ink");g.textAlign="center";for(const [x,n] of RINGS){const [p]=at(x,1),top=n==="Z"?3.72:n==="φ"?1.95:SHARP.includes(x)?3.45:1.55;g.fillText(n,p+(n==="ρ"?-9:n==="ω"?5:n==="J/ψ"?-5:n==="ψ′"?7:0),a.y(top))}
  const x=a.x(log10(e));line(g,[[x,a.T],[x,a.bottom]],css("--amber"),2);if(e>=S.first)dot(g,...at(e,max(rate(e),.01)),5,css("--amber"))
 }
 function countWords(){
  const e=meet(),r=rate(e),sharp=S.notes.find(q=>abs(log(q[1]/e))<.0115);put("MeetOut",num(e,e<10?2:0)+" GeV");
  put("Rate",e<S.first?"never":sharp?"far more":num(r,r<.1?2:r<30?1:0)+" ×");put("Than",e<S.first?"at this energy":sharp?"often than two muons":"as often as two muons");put("Gives",e<S.first?"0":num(heavier(D,2*S.electron/1e6/min(e,S.last)),2));
  put("CountSay",e<S.first?"Nothing heavy comes out yet, only light, electrons and muons. The lightest heavy things are pions, and there have to be two of them.":
   e<.68?"Two pions come out, and more and more often. Fleming’s pions are the simplest of his tight orbits: a neutral one is an electron and a positron, and a charged one has one more of them.":
   e<.77?"The aether begins to ring. This broad peak is called ρ. In Fleming’s book it is four pions in one.":
   e<.8?"Here two notes ring at once: the broad ρ, and ω as a sharp one on top. Both are four pions in one, says Fleming. ω mostly falls apart into three.":
   e<1?"Past the first peak the aether is stiffer again.":
   e<1.04?"A very sharp note, called φ. It mostly falls apart into two kaons. Fleming builds a kaon from two pions, so that makes four again.":
   sharp?({"J/psi":"A note so sharp that you could easily miss it: J/ψ. It rings thousands of times before it dies away. Fleming takes it for nine pions in one.","psi(2S)":"The same as J/ψ, but with more swing. Mostly it falls back to J/ψ and lets go of something light, such as two pions.",Upsilon:"The heaviest of the sharp notes, Υ. Fleming takes it for sixteen pions in one."}[sharp[0]]??"Υ with more swing."):
   e<3.65?"Now four, six or more pions come out, and kaons and protons as well. Heavy things now come out about twice as often as two muons.":
   e<5?"Another step, with a few broad peaks. Now the D comes out, which Fleming builds from two kaons. After this the rate hardly changes.":
   e<40.5?"Nearly level. However hard the hit, something heavy comes out 3.5 to 4 times as often as two muons. We let it stay at "+num(D.level,1)+" for everything finer.":
   e<70||e>120?"Here something else begins to help, the Z. That isn’t the work of the electric charge, so we stopped at 40 GeV.":
   "The great peak of the Z. Thousands come out here, but it isn’t the electric charge that does it. Fleming takes the Z for a proton in a tight orbit.")
 }
 function countAll(){count();countWords()}

 // --- What a charge looks like from close by ----------------------------------------------------------------
 const energy=v=>v<1e3?num(v,v<10?1:0)+" MeV/c":num(v/1e3,v<1e4?1:0)+" GeV/c",R=S.read;
 function near(){
  const [k,e,l,all]=D.near[value("Kick")],[g,W,H]=fit(el("Near")),a=axes(g,W,H,{x0:log10(D.near[0][0]),x1:log10(D.near.at(-1)[0]),y0:122,y1:139,yt:[125,130,135],yf:v=>"1/"+v,xt:[0,2,4],xf:v=>["1 MeV/c","0.1 GeV/c","10 GeV/c"][v/2],xl:"How hard the hit is"});
  line(g,[[a.L,a.y(FULL)],[a.right,a.y(FULL)]],css("--ink"),1.2,[5,4]);for(const [i,color,w] of [[1,"--lilac",1.8],[2,"--blue",1.8],[3,"--sea",3]])line(g,D.near.map(q=>[a.x(log10(q[0])),a.y(q[i])]),css(color),w);
  for(const [t,s,off] of R.looks){const x=a.x(log10(t));line(g,[[x,a.y(s-off)],[x,a.y(s+off)]],css("--amber"),2.4);dot(g,x,a.y(s),5,css("--amber"))}dot(g,a.x(log10(k)),a.y(all),6,css("--sea"));
  const far=length(S.electron/1e3/k);put("KickOut",energy(k));put("NearSay",all>136.9?`A hit this soft sees the charge from ${far} away or more, through nearly all of the pairs that it has lined up. So it finds the usual 1/137.`:`A hit this hard sees the charge from ${far} away. Fewer of the pairs are in between there, so it should find a stronger charge, 1/${num(all,1)}. ${k>2.1e5?"Nobody has measured it from this close.":l-all<.05?"So far only pairs of electrons and muons matter.":e-all<2?"The heavier pairs begin to count.":"With pairs of electrons only it would be 1/"+num(e,1)+"."}`)
 }

 // --- And the electron itself ------------------------------------------------------------------------------
 function own(){
  const far=-log10(S.planck),[g,W,H]=fit(el("Own")),a=axes(g,W,H,{x0:0,x1:far,y0:-4,y1:5,yt:[-4,-2,0,2,4],yf:v=>({"-4":"0.01%","-2":"1%",0:"100%",2:"100 ×",4:"10,000 ×"})[v],xt:[0,5,10],xf:DEEP,xl:"Counted from how close"});
  g.save();g.beginPath();g.rect(a.L,a.T-4,a.right-a.L,a.bottom-a.T+4);g.clip();line(g,[[a.L,a.y(0)],[a.right,a.y(0)]],css("--line"),1.6);g.font="600 11px system-ui,sans-serif";g.fillStyle=css("--sub");g.textAlign="right";g.fillText("what a whole electron weighs",a.right-6,a.y(0)-6);for(const [i,color,w] of [[1,"--amber",2.4],[2,"--sea",3]])line(g,D.own.filter(q=>-log10(q[0])<=far&&q[i]>1e-9).map(q=>[a.x(-log10(q[0])),a.y(log10(q[i]))]),css(color),w);g.restore()
 }

 // --- The numbers ------------------------------------------------------------------------------------------
 function numbers(){
  const paper=(u,t)=>`<a href="${u}" target="_blank" rel="noopener">${t}</a>`,OPAL="https://arxiv.org/abs/hep-ex/0505072",L3="https://arxiv.org/abs/hep-ex/0002035",cells=(read,off,list,f)=>list.map(v=>abs(v-read)<=2*off?`<td class="fits">${f(v)} ✓</td>`:`<td>${f(v)}</td>`).join("");
  el("SumsKey").innerHTML=LINES.map(q=>`<span style="color:var(${q[1]})">${q[2]}</span>`).join("");put("Classic",num(S.alpha/2*S.pm*1e3,1));put("Weight",num(100*D.last[1],0));put("Muon",num(R.muon,1));put("MuonSum",num(D.atoms.muon+R.twice,1));
  const falls=[[OPAL,"OPAL, at CERN"],[L3,"L3, at CERN"],[L3,"L3, with harder hits"]],looks=[["https://doi.org/10.1103/PhysRevLett.78.424","TOPAZ, in Japan"],["https://arxiv.org/abs/hep-ex/0309053","OPAL, with 193 GeV"]],fall=v=>num(v,2),look=v=>"1/"+num(v,1);
  el("Readings").tBodies[0].innerHTML=R.falls.map(([a,b,v,off],i)=>`<tr><th>${paper(...falls[i])}</th><td>${num(v,2)} ± ${num(off,2)} less<br>from ${num(a/1e3,1)} to ${num(b/1e3,b>1e4?0:1)} GeV/c</td>${cells(v,off,[...D.falls[i]].reverse().concat(0),fall)}</tr>`).join("")+R.looks.map(([a,v,off],i)=>`<tr><th>${paper(...looks[i])}</th><td>1/${num(v,1)} ± ${num(off,1)}<br>at ${num(a/1e3,0)} GeV</td>${cells(v,off,[...D.looks[i]].reverse().concat(FULL),look)}</tr>`).join("");
  el("Fine").innerHTML=`We use units in which ħ, light speed and the electron’s weight m are 1. For an electron, ħ/mc is ${num(S.pm,3)} pm. One pair is worked out as two places, one below and one above. For weak fields that does the same as Dirac’s wave. The strength is e²/4πε₀ħc. We added up how far each wave can stray, squared, over its gap. To check that, we put a charge into a small space with up to 514 waves below zero, solved for all of them at once, and counted where they had gone. The two agree to six digits. “Less” in the table is by how much one over the strength falls between the two hits. The ${D.rates.length.toLocaleString("en-GB")} readings were collected by the ${paper("https://pdg.lbl.gov/2022/hadronic-xsections/hadron.html","Particle Data Group")}. Below 2 GeV each is itself a sum over what many teams measured, one kind of debris at a time. What Fleming says about pions, notes and protons is from his book <em>Goodbye Quarks</em>, chapters 20, 24 and 37.`
 }

 // --- Hands on ---------------------------------------------------------------------------------------------
 const visible=e=>{const r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.width>0};
 function settle(){run(way==="gently"?SLOW+8:PI*8.8);oneAll()}
 function pick(k){begin(k);if(calm())settle();else if(!playing)toggle();oneAll()}
 function turnTo(e){const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];if(d){e.preventDefault();yaw-=.1*d[0];tilt=clamp(tilt+.08*d[1],-PI/2,PI/2);globe()}}
 function setup(){
  numbers();for(const b of el("Ways").children)b.onclick=()=>pick(b.dataset.k);for(const b of el("Kinds").children)b.onclick=()=>{which=b.dataset.k;allAll()};
  el("Field").oninput=()=>{if(way==="off")way="jerk";field=now();if(calm()){begin(way);settle()}else if(!playing)toggle();oneWords()};el("Energy").oninput=()=>{pair.set(value("Energy"));begin(way);if(calm())settle();oneAll()};
  const soon=f=>{let due=0;return ()=>{cancelAnimationFrame(due);due=requestAnimationFrame(f)}};el("Finest").oninput=soon(allAll);el("Meet").oninput=soon(countAll);el("Kick").oninput=soon(near);
  const s=el("All");s.onpointerdown=e=>{s.setPointerCapture(e.pointerId);look=[e.pointerId,e.clientX,e.clientY,yaw,tilt]};s.onpointermove=e=>{if(look?.[0]!==e.pointerId)return;yaw=look[3]-(e.clientX-look[1])*.008;tilt=clamp(look[4]+(e.clientY-look[2])*.006,-PI/2,PI/2);globe()};s.onpointerup=s.onpointercancel=s.onlostpointercapture=()=>{look=null};s.onkeydown=turnTo;
  const wake=new IntersectionObserver(q=>{if(playing||calm()||!active&&root.hidden||!q.some(e=>e.isIntersecting))return;toggle()});for(const k of ["One","All"])wake.observe(el(k));
  begin("jerk")
 }
 let shown=0;
 function tick(dt){
  clock+=dt;const a=visible(el("One")),b=visible(el("All"));if(a){run(1.3*dt);stage();if(clock-shown>.1){shown=clock;oneWords();pathPlot()}}if(b)globe();return a||b
 }
 function show(part){
  if(part==="jerk"||part==="gently"||part==="off"){el("One").scrollIntoView({block:"nearest"});pick(part);return}
  const place={count:"Count",near:"Near",own:"Own"}[part];if(place){el(place).scrollIntoView({block:"center"});return}
  if(part in NAMES){which=part;el("Finest").value=100;allAll();el("All").scrollIntoView({block:"center"});if(!calm()&&!playing)toggle()}
 }
 function card(g,W,H,s){crowd(g,W,H*.92,{sum:D.ends.all*(.12+.88*(.5-.5*cos(s*.5))),turn:.5+.12*s,lean:.3,plain:true,t:s})}
 return {data:D,card,draw(){if(!path.length&&calm())run(PI*8.8);oneAll();allAll();countAll();near();own()},tick,setup,show}
})();
