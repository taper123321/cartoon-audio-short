// Drawing primitives: outlined shapes, limbs, inverse kinematics
export const W=1080,H=1920,INK='#101218',TAU=Math.PI*2;
export const cl=(x,a=0,b=1)=>x<a?a:x>b?b:x, mix=(a,b,t)=>a+(b-a)*t, ss=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)}, eo=x=>1-Math.pow(1-cl(x),3), sin=Math.sin, cos=Math.cos;
export const back=x=>{x=cl(x);const c=1.9;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
export const rnd=n=>{const x=Math.sin(n*127.1+311.7)*43758.5453;return x-Math.floor(x)};
export function hex(a,b,t){const p=s=>[1,3,5].map(i=>parseInt(s.slice(i,i+2),16)),x=p(a),y=p(b);return `rgb(${x.map((v,i)=>Math.round(mix(v,y[i],t))).join()})`}
const LW=7;
export function tube(c,p,w,fill,shade,o=LW*.75){ // конечность: ломаная со скруглениями, контур + тень + свет
  c.lineCap='round';c.lineJoin='round';const L=(dx=0,dy=0)=>{c.beginPath();c.moveTo(p[0][0]+dx,p[0][1]+dy);if(p.length===3&&p[3]!==0){c.lineTo(p[1][0]+dx,p[1][1]+dy);c.lineTo(p[2][0]+dx,p[2][1]+dy)}else for(let i=1;i<p.length;i++)c.lineTo(p[i][0]+dx,p[i][1]+dy);c.stroke()};
  c.strokeStyle=INK;c.lineWidth=w+o*2;L();c.strokeStyle=shade||fill;c.lineWidth=w;L();if(shade){c.strokeStyle=fill;c.lineWidth=w*.58;L(-w*.16,-w*.1);if(DETAIL.on&&w>22){c.globalAlpha=.3;c.strokeStyle='#fff';c.lineWidth=w*.11;L(-w*.33,-w*.2);c.globalAlpha=1}}
}
let TEX=null;function tex(c){if(TEX)return TEX;const n=document.createElement('canvas');n.width=n.height=220;const x=n.getContext('2d');for(let i=0;i<900;i++){const a=rnd(i*1.7),r=.6+rnd(i+5)*1.7;x.fillStyle=a>.5?`rgba(255,255,255,${.05+.09*rnd(i+9)})`:`rgba(0,0,0,${.06+.12*rnd(i+3)})`;x.beginPath();x.arc(rnd(i)*220,rnd(i+400)*220,r,0,Math.PI*2);x.fill()}for(let i=0;i<70;i++){x.strokeStyle=`rgba(0,0,0,${.03+.05*rnd(i+70)})`;x.lineWidth=1.2;x.beginPath();const a=rnd(i+20)*220,b=rnd(i+80)*220;x.moveTo(a,b);x.lineTo(a+8+rnd(i)*20,b+(rnd(i+2)-.5)*9);x.stroke()}return TEX=c.createPattern(n,'repeat')}
export const DETAIL={on:1};
export function shape(c,path,fill,shade,dx=14,dy=8,lw=LW){c.save();c.beginPath();path(c);c.fillStyle=shade||fill;c.fill();if(shade){c.clip();c.save();c.translate(-dx,-dy);c.beginPath();path(c);c.fillStyle=fill;c.fill();c.restore();
    if(DETAIL.on&&lw){const q=Math.min(9,2.5+Math.abs(dx)*.35);c.globalAlpha=.34;c.fillStyle='#fff';c.beginPath();path(c);c.save();c.translate(q,q*.8);path(c);c.restore();c.fill('evenodd');c.globalAlpha=.2;c.fillStyle='#0a0c18';c.beginPath();path(c);c.save();c.translate(-q*1.5,-q*1.3);path(c);c.restore();c.fill('evenodd');c.globalAlpha=1;if(DETAIL.tex&&Math.abs(dx)>=8){c.globalAlpha=Math.abs(dx)>=18?.5:.3;c.fillStyle=tex(c);c.beginPath();path(c);c.fill()}}}c.restore();if(lw){c.beginPath();path(c);c.strokeStyle=INK;c.lineWidth=lw;c.lineJoin='round';c.stroke()}}
export const poly=pts=>c=>{pts.forEach((p,i)=>i?c.lineTo(p[0],p[1]):c.moveTo(p[0],p[1]));c.closePath()};
export const ell=(x,y,rx,ry,r=0)=>c=>c.ellipse(x,y,rx,ry,r,0,TAU);
export function rr(c,x,y,w,h,r){c.roundRect(x,y,w,h,r)}
export function ik(ax,ay,bx,by,l1,l2,dir){let dx=bx-ax,dy=by-ay,d=Math.hypot(dx,dy)||1,m=l1+l2-2;if(d>m){bx=ax+dx/d*m;by=ay+dy/d*m;d=m}d=Math.max(d,Math.abs(l1-l2)+4);const a=Math.atan2(dy,dx),k=Math.acos(cl((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1)),e=a+dir*k;return{ex:ax+cos(e)*l1,ey:ay+sin(e)*l1,x:bx,y:by}}
export function at(c,x,y,s,f,r=0,sx=1){c.save();c.translate(x,y);c.rotate(r);c.scale(s*sx,s);f();c.restore()}
export function out(ax,ay,bx,by,l1,l2,s){const p=ik(ax,ay,bx,by,l1,l2,1),q=ik(ax,ay,bx,by,l1,l2,-1);return p.ex*s>q.ex*s?p:q}
export function line(c,pts,w,col=INK){c.strokeStyle=col;c.lineWidth=w;c.lineCap='round';c.lineJoin='round';c.beginPath();pts.forEach((p,i)=>i?(p.length===4?c.quadraticCurveTo(...p):c.lineTo(...p)):c.moveTo(...p));c.stroke()}

// ---------- СКРОМНИК ----------
