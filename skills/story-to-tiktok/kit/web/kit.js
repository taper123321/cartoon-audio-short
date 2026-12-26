// Общие планы: крупное лицо, подъезд, кровать, рука, толпа окон
import * as A from './art.js';import*as P from './places.js';import*as C from './chars.js';import*as B from './scenes.js';
export{A,P,C,B};const{INK,TAU,cl,mix,ss,rnd,tube,shape,ell,rr,poly,line,at,sin,cos}=A;
export const bl=t=>{const q=(t*.37)%1;return q<.035?1:0};
export const yap=(g,id)=>g.say(id)?.25+.75*Math.abs(sin(g.t*15)*cos(g.t*6.3)):0;
/* крупный план: голова в точке X,Y, масштаб s */
export function cu(c,g,who,s,o={},X=960,Y=430){const h=who==='grandpa'?782:898;at(c,X,Y+h*s,s,()=>C.fig(c,who,{br:sin(g.t*3),...o,h:{blink:bl(g.t),...(o.h||{})}}),o.rot||0)}
/* подъезд: дверь на улицу x=dx, лампочка, ступени */
export function entry(c,g,o={}){const dx=o.dx??960;c.fillStyle='#8a93a3';c.fillRect(-600,-900,3200,1800);c.fillStyle='#3f6468';c.fillRect(-600,330,3200,560);line(c,[[-600,330],[2600,330]],8);line(c,[[-600,338],[2600,338]],4,'#8fb0ab');for(let i=0;i<9;i++){const X=rnd(i)*2400-300,Y=380+rnd(i+3)*330;c.fillStyle='rgba(16,34,40,.35)';c.beginPath();c.moveTo(X,Y);c.lineTo(X+40+rnd(i)*50,Y+10);c.lineTo(X+20,Y+50+rnd(i+1)*40);c.fill()}
  c.fillStyle='#4d525f';c.fillRect(-600,860,3200,1200);for(let i=-9;i<14;i++)line(c,[[960+i*120,860],[960+i*330,1900]],5,'rgba(14,18,28,.55)');for(const[i,y]of[[0,930],[1,1040],[2,1210],[3,1450]])line(c,[[-600,y],[2600,y]],5,'rgba(14,18,28,.55)');
  if(o.box!==0){for(let r=0;r<3;r++)for(let i=0;i<4;i++)shape(c,k=>{rr(k,(o.bx??300)+i*92,40+r*86,84,76,4)},'#5d7390','#3d4e66',5,5,5),line(c,[[(o.bx??300)+16+i*92,62+r*86],[(o.bx??300)+66+i*92,62+r*86]],5,'#1a2230')}
  P.door(c,dx,866,o.ds||1.15,{op:o.op||0,col:'#5b4a44',col2:'#3c302c',behind:o.behind});if(o.lamp!==0)P.bulb(c,g,o.lx??1130,-150,1050,o.la??1)}
export const curtainPair=(c,k,o={})=>{const w=o.w||800,h=o.h||2300,x=o.x??960,y=o.y??-600;for(const s of[-1,1]){const q=w*k,X=x+s*w;shape(c,p=>{p.moveTo(X+s*300,y);p.lineTo(X-s*q,y);p.bezierCurveTo(X-s*(q+30),y+h*.4,X-s*(q-20),y+h*.7,X-s*(q+10),y+h);p.lineTo(X+s*300,y+h);p.closePath()},o.col||'#4a5474',o.col2||'#2e3552',s*14,4,9);for(let i=1;i<7;i++){const f=i/7;line(c,[[X-s*q*f,y+10],[X-s*q*f+s*10*sin(i+(o.t||0)*3),y+h*.5,X-s*q*f,y+h-10]],7,'rgba(10,12,30,.4)')}}};
/* в кровати, вид сверху-сбоку: лицо на подушке */
export function bed(c,g,h={},o={}){c.fillStyle='#3a4468';c.fillRect(-400,-900,2900,3000);shape(c,k=>{rr(k,470,-260,980,820,120)},'#dfe5f2','#a3aeca',30,20,10);for(const p of[[[560,-120],[640,-60,600,40]],[[1360,-100],[1290,0,1330,90]]])line(c,p,7,'rgba(90,104,150,.5)');at(c,960,240,2.15,()=>C.head(c,'hero',{blink:bl(g.t),...h}),o.tilt||0);shape(c,k=>{k.moveTo(-300,520+(o.up||0));k.quadraticCurveTo(500,420+(o.up||0),960,500+(o.up||0));k.quadraticCurveTo(1450,420+(o.up||0),2300,540+(o.up||0));k.lineTo(2300,2300);k.lineTo(-300,2300);k.closePath()},'#6474a2','#465380',10,24,10);for(let i=0;i<5;i++)line(c,[[600+i*170,560+(o.up||0)],[640+i*160,900,560+i*190,1500]],7,'rgba(22,28,62,.35)');for(const s of[-1,1])C.hand(c,C.WHO.hero,960+s*190,500+(o.up||0),Math.PI,1.7,'grip',s)}
export const dim=(c,k,col='#03050d')=>{c.save();c.globalAlpha=k;c.fillStyle=col;c.fillRect(-900,-1500,3800,4600);c.restore()};
export const ILO=(i,f)=>i===P.HW.i&&f===P.HW.f;
/* дом издали: светится только окно героя */
export const only=(on=1,ins)=>({lit:(i,f)=>ILO(i,f)?on:0,cur:(i,f)=>ILO(i,f)?0:1,ins:(i,f)=>ILO(i,f)?ins:0});
export function money(c,x,y,a=0,s=1){at(c,x,y,s,()=>{for(let i=0;i<4;i++)at(c,i*9,i*-5,1,()=>{shape(c,k=>{rr(k,-110,-46,220,92,6)},i%2?'#8fb394':'#c08a7c',i%2?'#5f8267':'#8b5d52',5,5,6);shape(c,ell(0,0,26,30),'rgba(240,236,214,.5)',null,0,0,3)},i*.09)},a)}

/* пар чужого дыхания сбоку от лица */
export const cold=(c,g,x,y,s,d)=>{for(let i=0;i<9;i++){const u=cl(g.lt*1.1-i*.05);if(u<=0)continue;const X=x+d*(20+190*u*(.5+.6*rnd(i)))*s,Y=y+(rnd(i+4)-.5)*90*u*s,R=(24+80*u)*s,G=c.createRadialGradient(X,Y,0,X,Y,R);G.addColorStop(0,`rgba(214,226,255,${.26*sin(Math.PI*Math.min(1,u*.85))})`);G.addColorStop(1,'rgba(214,226,255,0)');c.fillStyle=G;c.fillRect(X-R,Y-R,R*2,R*2)}};
/* штора крупно и рука героя; k: насколько приоткрыта */
export function pull(c,g,k,o={}){const j=o.shake?sin(g.t*47)*2:0;c.fillStyle='#02030a';c.fillRect(-600,-1200,3400,4200);c.fillStyle='rgba(120,146,230,.16)';c.fillRect(900,-1200,220,4200);const X=980,w=230*k;
  for(const s of[-1,1]){const E=X+(s>0?w:-6);shape(c,p=>{p.moveTo(X+s*1400,-1200);p.lineTo(E,-1200);p.bezierCurveTo(E+s*8,-300,E+s*(s>0?-46*k:4)+j,300,E+s*(s>0?30*k:0),640);p.lineTo(E+s*10,2600);p.lineTo(X+s*1400,2600);p.closePath()},'#4a5474','#2e3552',s*14,4,9);for(let i=1;i<7;i++)line(c,[[E+s*i*92,-1200],[E+s*(i*92+14*sin(i)),500,E+s*i*96,2600]],7,'rgba(10,12,30,.42)')}
  const hx=X+w+26,hy=470;tube(c,[[hx+560,hy+900],[hx+90,hy+90]],150,o.home?'#7580a0':'#35583f',o.home?'#4c5574':'#1f3a2b',9);C.hand(c,C.WHO.hero,hx+16+j,hy+14,-Math.PI*.62,3.3,'grip',-1)}
export function room2(c,g){c.fillStyle='#7c8a94';c.fillRect(-400,-900,2900,1700);c.fillStyle='#4a666e';c.fillRect(-400,420,2900,400);line(c,[[-400,420],[2500,420]],8);c.fillStyle='#5c4e44';c.fillRect(-400,800,2900,1500);for(let i=-10;i<14;i++)line(c,[[960+i*90,800],[960+i*330,2000]],5,'rgba(30,20,16,.5)');shape(c,k=>{rr(k,-420,772,2940,34,2)},'#75675a','#4f453c',0,8,6);
  for(const X of[830,1500])shape(c,k=>{rr(k,X-16,560,32,470,8)},'#5a4a40','#3b302a',5,5,7);shape(c,k=>{rr(k,816,900,700,70,10)},'#5a4a40','#3b302a',0,8,8);shape(c,k=>{rr(k,820,800,690,120,40)},'#dfe5f2','#a3aeca',16,10,8)}
