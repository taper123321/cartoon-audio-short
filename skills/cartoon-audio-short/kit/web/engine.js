// Renderer: soft toon shading, coloured ink lines, ambient occlusion, bloom, depth of field, grade.
import * as THREE from './vendor/three.module.js';
export { THREE };
export const lin = (c) => new THREE.Color(c);

// ---------- painted material ----------
// Soft light with a warm terminator, broken up into brush dabs. LOOK.dab / LOOK.mute tune the whole film.
export const LOOK = { mute: .2, darken: .9, dab: 1 };
const muted = (c) => { const o = lin(c), l = o.r * .3 + o.g * .59 + o.b * .11; return o.lerp(new THREE.Color(l, l, l), LOOK.mute).multiplyScalar(LOOK.darken).addScalar(.012); };
const RAMP = `
#define USE_GRADIENTMAP
vec3 gDab=vec3(0.);
vec3 h3(vec3 p){p=fract(p*vec3(.1031,.103,.0973));p+=dot(p,p.yxz+33.33);return fract((p.xxy+p.yxx)*p.zyx);}
vec3 dabs(vec3 p){vec3 g=floor(p),f=fract(p),b=vec3(0.);float m=9.;for(int i=0;i<8;i++){vec3 o=vec3(i&1,(i>>1)&1,(i>>2)&1)+step(.5,f)-1.;vec3 r=h3(g+o);vec3 d=o+.2+.6*r-f;float l=dot(d,d);if(l<m){m=l;b=h3(g+o+17.);}}return b-.5;}
vec3 getGradientIrradiance(vec3 n,vec3 l){float x=dot(normalize(n+gDab*uDab.y),l);float w=clamp((x+.18)/1.18,0.,1.);float k=mix(smoothstep(.0,1.,w),smoothstep(.12,.42,w)*.72+.28*smoothstep(.55,.95,w),uSss>.5?.12:.42);
return mix(vec3(k),vec3(pow(k,.72),k,pow(k,1.12)),uSss);}`;
export const rim = { value: new THREE.Color(1, 1, 1) };
const PATTERNS = { // p = rest-pose position, c = base colour, k = second colour, s = repeats per metre
  stripes: 'c=mix(c,k,smoothstep(.44,.5,abs(fract(p.y*s)-.5)*1.));c=mix(c,k,step(.5,fract(p.y*s)));',
  pinstripe: 'c=mix(c,k,step(.86,fract(p.x*s)));',
  plaid: 'float a=step(.5,fract(p.y*s)),b=step(.5,fract((p.x+p.z*.6)*s));c=mix(c,k,(a+b)*.42);c=mix(c,vec3(1.),.25*step(.92,fract(p.y*s))+.25*step(.92,fract((p.x+p.z*.6)*s)));',
  dots: 'vec2 q=vec2(p.x+p.z*.5,p.y)*s;q.x+=.5*step(1.,mod(q.y,2.));c=mix(k,c,smoothstep(.22,.27,length(fract(q)-.5)));',
  knit: 'float q=abs(fract((p.x+p.z*.4)*s)-.5);c*=.86+.2*smoothstep(.1,.35,abs(fract(p.y*s+q)-.5));',
  chain: 'vec2 q=vec2(p.x+p.z*.7,p.y)*s;q.x+=.5*step(1.,mod(q.y,2.));c=mix(c,k,smoothstep(.3,.42,length(fract(q)-.5)));',
  weave: 'c*=.93+.09*sin(p.y*s*6.28)*sin((p.x+p.z)*s*6.28);',
  pixel: 'float a=.62*h3(floor(p*s*.22)+3.).x+.38*h3(floor(p*s)).x,b=.62*h3(floor(p*s*.22)+31.).y+.38*h3(floor(p*s)).y;c=mix(c,k,step(.56,a));c=mix(c,c*1.75+.02,step(.63,b)*step(a,.56));c*=mix(1.,.5,step(b,.3));',
  zip: 'c=mix(c,k,step(abs(p.x),.0055)*step(0.,p.z));',
  // sports stripe down the outside of sleeves (s = shoulder height) and trouser legs (s = 0)
  sidestripe: 'float o=s>0.?abs(p.x)*.643+(p.y-s)*.766:abs(p.x)*1.4;float f=s>0.?step(.17,abs(p.x))*step(.105,o):step(.17,o);c=mix(c,k,f*step(abs(p.z-.004),.016));if(s>0.)c=mix(c,k,step(abs(p.x),.005)*step(0.,p.z));',
  hem: 'c=mix(c,k,step(p.y,s));',
  stitch: 'vec2 q=vec2(p.x+p.z*.8,p.y)*s;float a=abs(fract(q.x)-.5)+abs(fract(q.y)-.5);c=mix(c,k,max(step(abs(a-.42),.1),step(a,.14)));',
  // embroidered shirt: s = collar height; bands down the chest and across the upper sleeve
  vyshyvka: 'float f=step(.012,abs(p.x))*step(abs(p.x),.048)*step(0.,p.z)*step(s-.36,p.y),g=(abs(p.x)-.185)*.766-(p.y-s+.06)*.643;f=max(f,step(.07,g)*step(g,.13)*step(.17,abs(p.x)));vec2 q=vec2(f>0.&&abs(p.x)<.05?p.x-.03:p.z,p.y+abs(p.x)*step(.17,abs(p.x)))*52.;float a=abs(fract(q.x)-.5)+abs(fract(q.y)-.5);c=mix(c,k,f*max(step(abs(a-.42),.11),step(a,.15)));',
  centerband: 'float f=max(step(abs(p.x),.03)*step(0.,p.z),step(p.y,s));vec2 q=vec2(atan(p.x,p.z)*7.,p.y*34.);if(abs(p.x)<.03&&p.y>s)q=vec2(p.x*30.+.5,p.y*30.);float a=length(fract(q)-.5);c=mix(c,k,f*(1.-.55*step(a,.24)));',
  floral: 'vec2 q=vec2(p.x+p.z*.6,p.y+p.z*.3)*s;q.x+=.5*step(1.,mod(q.y,2.));vec2 f=fract(q)-.5;float r=length(f),t=atan(f.y,f.x);c=mix(c,k,step(r,.24+.09*cos(t*5.)));c=mix(c,vec3(.8,.62,.2),step(r,.09));',
};
export function toon(color, o = {}) {
  const m = new THREE.MeshToonMaterial({ color: o.vertexColors ? new THREE.Color(1, 1, 1).multiplyScalar(o.skin ? 1.12 : LOOK.darken) : o.skin ? lin(color).multiplyScalar(1.12) : muted(color), map: o.map || null, vertexColors: !!o.vertexColors, side: o.side ?? THREE.FrontSide, transparent: !!o.transparent, opacity: o.opacity ?? 1, alphaTest: o.alphaTest || 0, depthWrite: o.depthWrite ?? true });
  if (o.glow) { m.emissive.set(o.glow); m.emissiveIntensity = o.glowPower ?? 1; }
  const pat = o.pattern && PATTERNS[o.pattern], rs = o.rim ?? .4, sp = o.shine || 0;
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uRim = rim; sh.uniforms.uK = { value: muted(o.color2 || '#ffffff') }; sh.uniforms.uDab = { value: new THREE.Vector2(o.dab ?? 42, (o.dabAmt ?? .09) * LOOK.dab) }; sh.uniforms.uSss = { value: o.sss ?? .25 }; sh.uniforms.uS = { value: o.repeat ?? 14 };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRest;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvRest=position;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vRest;uniform vec3 uRim;uniform vec3 uK;uniform float uS;uniform vec2 uDab;uniform float uSss;').replace('#include <gradientmap_pars_fragment>', RAMP)
      .replace('#include <color_fragment>', `#include <color_fragment>\n${pat ? `{vec3 p=vRest,c=diffuseColor.rgb,k=uK;float s=uS;${pat}diffuseColor.rgb=c;}` : ''}\ngDab=dabs(vRest*uDab.x*vec3(1.,.55,1.));diffuseColor.rgb*=1.+gDab.x*uDab.y*.55;diffuseColor.rgb+=diffuseColor.rgb*gDab.yzx*uDab.y*.16;`)
      .replace('#include <opaque_fragment>', `{vec3 V=normalize(vViewPosition);float fr=1.-max(dot(normal,V),0.);vec3 up=normalize((viewMatrix*vec4(0.,1.,0.,0.)).xyz);
        outgoingLight+=uRim*diffuseColor.rgb*smoothstep(.45,1.,fr)*(.35+.65*max(dot(normal,up),0.))*${rs.toFixed(3)};
        ${sp ? `vec3 H=normalize(V+normalize(up*1.2+vec3(.5,0.,.6)));outgoingLight+=vec3(${sp.toFixed(3)})*(pow(max(dot(normalize(normal+gDab*.12),H),0.),26.)*.8+.2*smoothstep(.75,1.,dot(normal,H)));` : ''}}
        #include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => `t${o.pattern || ''}|${rs}|${sp}`;
  return m;
}

// ---------- mesh helpers ----------
let nextId = 1;
export const newInkId = () => nextId++;
// ink: false = no outline for this mesh. id: share one between meshes to hide the line where they meet.
export function mesh(geo, mat, o = {}) {
  const m = o.skeleton ? new THREE.SkinnedMesh(geo, mat) : o.count ? new THREE.InstancedMesh(geo, mat, o.count) : new THREE.Mesh(geo, mat);
  m.castShadow = o.cast ?? true; m.receiveShadow = o.receive ?? true; m.userData.ink = o.ink ?? true; m.userData.inkId = o.id ?? newInkId(); m.userData.ghost = !!o.ghost;
  if (o.pos) m.position.set(...o.pos); if (o.rot) m.rotation.set(...o.rot); if (o.scale) typeof o.scale === 'number' ? m.scale.setScalar(o.scale) : m.scale.set(...o.scale);
  if (o.parent) o.parent.add(m); return m;
}
const gMat = (m) => new THREE.ShaderMaterial({
  side: m.material.side, uniforms: { id: { value: m.userData.ink ? m.userData.inkId : -m.userData.inkId } },
  vertexShader: `#include <common>
#include <skinning_pars_vertex>
varying vec3 vN;varying float vZ;
void main(){vec3 objectNormal=normal;
#include <skinbase_vertex>
#include <skinnormal_vertex>
vec3 transformed=position;
#include <skinning_vertex>
vec4 q=vec4(transformed,1.);
#ifdef USE_INSTANCING
q=instanceMatrix*q;objectNormal=mat3(instanceMatrix)*objectNormal;
#endif
vN=normalMatrix*objectNormal;vec4 mv=modelViewMatrix*q;vZ=-mv.z;gl_Position=projectionMatrix*mv;}`,
  fragmentShader: `uniform float id;varying vec3 vN;varying float vZ;void main(){vec3 n=normalize(vN);if(!gl_FrontFacing)n=-n;gl_FragColor=vec4(n.xy,id,vZ);}`,
});

// ---------- light presets ----------
export const LIGHTS = {
  day: { sun: '#ffe9c9', sunI: 2.5, az: 52, el: 40, sky: '#8fa9c4', gnd: '#6b5a4c', hemi: .95, top: '#38608c', low: '#a9bcc4', fog: '#93a8b2', near: 14, far: 130, rim: '#ffe8c8', ink: '#1a1620' },
  golden: { sun: '#ffae5e', sunI: 2.9, az: 70, el: 17, sky: '#8a7ba6', gnd: '#5c3f3c', hemi: .85, top: '#3d4674', low: '#d99a62', fog: '#b98460', near: 10, far: 100, rim: '#ffbe78', ink: '#1e1118' },
  night: { sun: '#8fb0ec', sunI: 1.5, az: -48, el: 42, sky: '#40568f', gnd: '#1d1c33', hemi: .8, top: '#070b1e', low: '#1f2d55', fog: '#17223f', near: 8, far: 80, rim: '#8fb4f0', ink: '#05060f' },
  dawn: { sun: '#f7bfa0', sunI: 2.1, az: -68, el: 15, sky: '#8289b0', gnd: '#5a4a56', hemi: .95, top: '#4a5f94', low: '#d3a59b', fog: '#a98d95', near: 10, far: 90, rim: '#ffcdb0', ink: '#1b1420' },
  storm: { sun: '#aebccd', sunI: 1.3, az: 25, el: 60, sky: '#66778a', gnd: '#3d3c42', hemi: .95, top: '#27313f', low: '#5f6e7c', fog: '#54626f', near: 7, far: 60, rim: '#c2d0de', ink: '#0f1016' },
  indoor: { sun: '#ffc98a', sunI: 1.9, az: 42, el: 46, sky: '#6d5c66', gnd: '#40302c', hemi: .75, top: '#1d161f', low: '#3f2f33', fog: '#2f2429', near: 9, far: 50, rim: '#ffc890', ink: '#0f090f' },
};
const COLS = ['sun', 'sky', 'gnd', 'top', 'low', 'fog', 'rim', 'ink'];
export function mixLight(a, b, t) {
  const A = LIGHTS[a] || a, B = LIGHTS[b] || b, o = {};
  for (const k in A) o[k] = COLS.includes(k) ? lin(A[k]).lerp(lin(B[k]), t) : A[k] + (B[k] - A[k]) * t; return o;
}

// ---------- engine ----------
const FS = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}';
export function createEngine({ W = 1080, H = 1920, ss = 1, canvas } = {}) {
  const w = Math.round(W * ss), h = Math.round(H * ss);
  const renderer = new THREE.WebGLRenderer({ canvas, preserveDrawingBuffer: true, antialias: false, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.toneMapping = THREE.NoToneMapping;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(35, W / H, .05, 600);
  scene.fog = new THREE.Fog('#fff', 20, 120);
  const sun = new THREE.DirectionalLight('#fff', 3), hemi = new THREE.HemisphereLight('#fff', '#888', 1.5);
  sun.castShadow = true; sun.shadow.mapSize.set(3072, 3072); sun.shadow.bias = -.0004; sun.shadow.normalBias = .012; sun.shadow.radius = 2.5; scene.add(sun, sun.target, hemi);
  const skyU = { top: { value: lin('#48f') }, low: { value: lin('#fff') }, sunD: { value: new THREE.Vector3(0, 1, 0) }, sunC: { value: lin('#fff') }, stars: { value: 0 } };
  const sky = new THREE.Mesh(new THREE.SphereGeometry(400, 32, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: skyU, vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 d;uniform vec3 top,low,sunD,sunC;uniform float stars;
float hh(vec3 p){return fract(sin(dot(p,vec3(12.98,78.23,37.71)))*43758.5);}
void main(){vec3 n=normalize(d);float t=smoothstep(-.02,.62,n.y);vec3 c=mix(low,top,t);float s=dot(n,sunD);
c+=sunC*(.18*pow(max(s,0.),18.)+.9*smoothstep(.9975,.9982,s));
if(stars>0.){vec3 q=n*70.,g=floor(q);float r=hh(g);c+=stars*step(.965,r)*smoothstep(.32*r,.0,length(fract(q)-.5))*smoothstep(.05,.3,n.y);}gl_FragColor=vec4(c,1.);}` }));
  sky.userData.ghost = true; sky.frustumCulled = false; scene.add(sky);

  const rt = (a, b, o = {}) => new THREE.WebGLRenderTarget(a, b, { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, ...o });
  const near = { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter };
  const C = rt(w, h, { samples: 4 }), G = rt(w, h, { ...near, type: THREE.FloatType }), A = rt(w >> 1, h >> 1), K = rt(w, h), K2 = rt(w, h), B1 = rt(W >> 2, H >> 2), B2 = rt(W >> 2, H >> 2);
  const mirrorRT = new THREE.WebGLRenderTarget(1024, 384, { type: THREE.HalfFloatType, samples: 4 }), mirrorCam = new THREE.PerspectiveCamera(30, 2.6, .02, 300); mirrorCam.layers.enable(1);
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); quad.frustumCulled = false; const qs = new THREE.Scene(); qs.add(quad); const qc = new THREE.Camera();
  const px = new THREE.Vector2(1 / w, 1 / h);
  const pass = (uniforms, body) => new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms, vertexShader: FS, fragmentShader: 'varying vec2 u;' + body });
  const aoM = pass({ g: { value: G.texture }, px: { value: px }, foc: { value: 1 } }, `uniform sampler2D g;uniform vec2 px;uniform float foc;
void main(){vec4 c=texture2D(g,u);if(c.a<=0.||c.a>60.){gl_FragColor=vec4(1.);return;}
float a=fract(sin(dot(gl_FragCoord.xy,vec2(12.98,78.23)))*43758.5)*6.283,o=0.;float R=clamp(.16*foc/c.a,4.*px.y,.09);
vec2 asp=vec2(px.x/px.y,1.);
for(int i=0;i<14;i++){float r=(float(i)+.5)/14.;vec2 d=vec2(cos(a),sin(a))*r;a+=2.39996;vec4 s=texture2D(g,u+d*R*asp);
float dz=c.a-s.a;float bias=.012+.004*c.a;float slope=dot(c.xy,d)*.16*r;o+=smoothstep(bias,bias+.05,dz+slope*.9)*smoothstep(.45,.12,dz)*step(.001,s.a);}
gl_FragColor=vec4(1.-o/14.);}`);
  const inkM = pass({ c: { value: C.texture }, g: { value: G.texture }, ao: { value: A.texture }, px: { value: px }, ink: { value: lin('#213') }, r: { value: 1.6 }, aoS: { value: 1 }, lineS: { value: .34 }, fogN: { value: 20 }, fogF: { value: 120 } }, `uniform sampler2D c,g,ao;uniform vec2 px;uniform vec3 ink;uniform float r,aoS,fogN,fogF,lineS;
void main(){vec3 col=texture2D(c,u).rgb;vec4 m=texture2D(g,u);float a=0.;for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)a+=texture2D(ao,u+vec2(i,j)*px*3.).r;a/=9.;
float mz=m.a<=0.?1e4:m.a;float rr=r*clamp(4.2/mz,.55,1.5);
float e=0.,crease=0.;for(int i=0;i<12;i++){float t=float(i)*.5236;vec4 s=texture2D(g,u+vec2(cos(t),sin(t))*px*rr*(i%2==0?1.:.55));float sz=s.a<=0.?1e4:s.a;
bool on=(mz<sz?m.b:s.b)>0.;float jump=abs(sz-mz)/min(sz,mz);
if(on){float k=0.;if(abs(s.b-m.b)>.5)k=1.;if(jump>.035)k=max(k,smoothstep(.035,.07,jump));e+=k;if(k<.5&&m.a>0.)crease+=smoothstep(.75,1.25,length(s.xy-m.xy));}}
float z=min(mz,1e3);float fade=1.-smoothstep(fogN*.8,fogF*.7,z);
float E=max(smoothstep(.08,.5,e/12.),.6*smoothstep(.1,.5,crease/12.))*fade*lineS;
col*=mix(vec3(1.),mix(vec3(.45,.32,.5),vec3(1.),a),aoS*fade);
gl_FragColor=vec4(mix(col,mix(col*.2,ink,.4),E*.92),m.a);}`);
  // Kuwahara filter: flattens detail into small brush-like patches while keeping edges
  const paM = pass({ c: { value: K.texture }, px: { value: px }, R: { value: 4 } }, `uniform sampler2D c;uniform vec2 px;uniform float R;
void main(){vec4 m0=texture2D(c,u);if(R<.5){gl_FragColor=m0;return;}vec4 s[8];vec3 q[8];for(int k=0;k<8;k++){s[k]=vec4(0.);q[k]=vec3(0.);}
for(int j=-5;j<=5;j++)for(int i=-5;i<=5;i++){vec2 d=vec2(i,j)/5.;float l=dot(d,d);if(l>1.01)continue;vec3 t=min(texture2D(c,u+d*R*px).rgb,vec3(3.));float a=atan(d.y,d.x)*1.27324,g=exp(-1.6*l);
for(int k=0;k<8;k++){float da=abs(mod(a-float(k)+4.,8.)-4.);float w=(l<.001?.125:max(0.,1.-da))*g;s[k]+=vec4(t*w,w);q[k]+=t*t*w;}}
vec3 o=vec3(0.);float W=0.;for(int k=0;k<8;k++){vec3 a=s[k].rgb/s[k].a,v=abs(q[k]/s[k].a-a*a);float w=1./(1.+pow(900.*(v.r+v.g+v.b),3.));w+=1e-6;o+=a*w;W+=w;}gl_FragColor=vec4(o/W,m0.a);}`);
  const brM = pass({ c: { value: K2.texture } }, `uniform sampler2D c;void main(){vec3 x=texture2D(c,u).rgb;float l=max(x.r,max(x.g,x.b));gl_FragColor=vec4(min(x,vec3(4.))*smoothstep(.85,1.5,l),1.);}`);
  const blM = pass({ c: { value: null }, d: { value: new THREE.Vector2() } }, `uniform sampler2D c;uniform vec2 d;void main(){vec3 s=vec3(0.);float w=0.;for(int i=-10;i<=10;i++){float k=exp(-float(i*i)/40.);s+=texture2D(c,u+d*float(i)).rgb*k;w+=k;}gl_FragColor=vec4(s/w,1.);}`);
  const outM = pass({ c: { value: K2.texture }, b: { value: B2.texture }, px: { value: new THREE.Vector2(1 / W, 1 / H) }, focus: { value: 3 }, coc: { value: 0 }, flash: { value: 0 }, fade: { value: 0 }, sat: { value: .92 }, vig: { value: .5 }, bloom: { value: .35 }, expo: { value: .85 } }, `uniform sampler2D c,b;uniform vec2 px;uniform float focus,coc,flash,fade,sat,vig,bloom,expo;
float cc(float z){z=z<=0.?1e3:z;return clamp(abs(1./focus-1./z)*focus*1.6-.12,0.,1.)*coc;}
void main(){vec4 m=texture2D(c,u);vec3 s=vec3(0.);float w=0.;
for(int i=-1;i<=1;i+=2)for(int j=-1;j<=1;j+=2){s+=texture2D(c,u+vec2(i,j)*px*.25).rgb;w+=1.;}
if(coc>.3){float c0=cc(m.a),a=0.;for(int i=1;i<56;i++){float r=sqrt(float(i)/56.)*coc;a+=2.39996;vec4 t=texture2D(c,u+vec2(cos(a),sin(a))*r*px);float ct=cc(t.a);if(t.a>m.a||t.a<=0.)ct=min(ct,c0);float k=smoothstep(r-1.,r+1.,ct);s+=t.rgb*k*3.;w+=k*3.;}}
vec3 x=s/w+texture2D(b,u).rgb*bloom;float l=dot(x,vec3(.3,.59,.11));x=mix(vec3(l),x,sat);x=max(x,0.)*expo+.0045;
x=clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);
vec2 q=(u-.5)*vec2(.85,1.);x*=1.-vig*smoothstep(.25,.75,length(q));x=mix(x,vec3(1.),flash)*(1.-fade);
gl_FragColor=vec4(mix(x*12.92,1.055*pow(x,vec3(1./2.4))-.055,step(.0031308,x)),1.);}`);
  const run = (m, target) => { quad.material = m; renderer.setRenderTarget(target); renderer.render(qs, qc); };

  // v: { pos, look, fov, roll, light (name | mixLight()), focus, blur, center, span, flash, fade }
  function render(v) {
    const L = LIGHTS[v.light] || v.light || LIGHTS.day, c = (k) => (L[k].isColor ? L[k] : lin(L[k]));
    camera.position.set(...v.pos); camera.up.set(0, 1, 0); camera.fov = v.fov ?? 35; camera.lookAt(...v.look); if (v.roll) camera.rotateZ(v.roll * Math.PI / 180); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
    const az = L.az * Math.PI / 180, el = L.el * Math.PI / 180, D = new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el));
    const ctr = new THREE.Vector3(...(v.center || v.look)), sp = v.span ?? 7;
    sun.color.copy(c('sun')); sun.intensity = L.sunI; sun.target.position.copy(ctr); sun.position.copy(ctr).addScaledVector(D, 40); sun.target.updateMatrixWorld();
    const sc = sun.shadow.camera; sc.left = sc.bottom = -sp; sc.right = sc.top = sp; sc.near = 5; sc.far = 90; sc.updateProjectionMatrix();
    hemi.color.copy(c('sky')); hemi.groundColor.copy(c('gnd')); hemi.intensity = L.hemi; rim.value.copy(c('rim'));
    scene.fog.color.copy(c('fog')); scene.fog.near = L.near; scene.fog.far = L.far;
    skyU.top.value.copy(c('top')); skyU.low.value.copy(c('low')); skyU.sunC.value.copy(c('sun')); skyU.sunD.value.copy(D); skyU.stars.value = L.stars !== undefined ? L.stars : Math.max(0, 1 - c('top').b * 2.6) * (L.sunI < 2.1 ? 1 : 0);
    sky.position.copy(camera.position);
    v.self ? camera.layers.enable(1) : camera.layers.disable(1); renderer.shadowMap.autoUpdate = true;
    if (v.mirror) { const m = v.mirror; mirrorCam.position.set(...m.pos); mirrorCam.fov = m.fov; mirrorCam.aspect = m.aspect; mirrorCam.lookAt(...m.look); mirrorCam.updateProjectionMatrix(); mirrorCam.updateMatrixWorld(); m.hide.visible = false; renderer.setRenderTarget(mirrorRT); renderer.setClearColor(0, 1); renderer.clear(); renderer.render(scene, mirrorCam); m.hide.visible = true; }
    renderer.setRenderTarget(C); renderer.setClearColor(0, 1); renderer.render(scene, camera);
    const swapped = [];
    scene.traverse(o => { if (!o.isMesh && !o.isPoints && !o.isSprite) return; if (o.userData.ghost || !o.isMesh || o.userData.inkId === undefined) { if (o.visible) { swapped.push([o, null]); o.visible = false; } return; } o.userData.g ||= gMat(o); swapped.push([o, o.material]); o.material = o.userData.g; });
    const fog = scene.fog; scene.fog = null; renderer.shadowMap.autoUpdate = false; renderer.setRenderTarget(G); renderer.setClearColor(0, 0); renderer.clear(); renderer.render(scene, camera); scene.fog = fog;
    for (const [o, m] of swapped) m ? (o.material = m) : (o.visible = true);
    aoM.uniforms.foc.value = .5 / Math.tan(camera.fov * Math.PI / 360); run(aoM, A);
    Object.assign(inkM.uniforms.ink, { value: c('ink') }); inkM.uniforms.r.value = 1.7 * ss; inkM.uniforms.lineS.value = v.lines ?? .34; inkM.uniforms.fogN.value = L.near; inkM.uniforms.fogF.value = L.far; run(inkM, K); paM.uniforms.R.value = (v.paint ?? 1.9) * ss; run(paM, K2);
    run(brM, B1); blM.uniforms.c.value = B1.texture; blM.uniforms.d.value.set(4 / W, 0); run(blM, B2); blM.uniforms.c.value = B2.texture; blM.uniforms.d.value.set(0, 4 / H); run(blM, B1); outM.uniforms.b.value = B1.texture;
    const O = outM.uniforms; O.focus.value = v.focus ?? camera.position.distanceTo(new THREE.Vector3(...v.look)); O.coc.value = v.blur ?? 0; O.flash.value = v.flash || 0; O.fade.value = v.fade || 0; O.bloom.value = v.bloom ?? .35; O.expo.value = v.exposure ?? .85; run(outM, null);
  }
  // practical lights for rooms and streets: lamp({pos, color, power, reach}) -> PointLight; move or dim it per frame
  const lamp = (o) => { const l = new THREE.PointLight(o.color || '#ffc98a', o.power ?? 6, o.reach ?? 7, 1.6); l.position.set(...(o.pos || [0, 2, 0])); (o.parent || scene).add(l); return l; };
  // final picture = 3D canvas + optional 2D overlay (screens, REC marks, captions)
  const flat = document.createElement('canvas'); flat.width = W; flat.height = H; const f2 = flat.getContext('2d');
  const picture = (v) => { render(v); f2.drawImage(renderer.domElement, 0, 0); v.overlay && (f2.save(), v.overlay(f2, W, H), f2.restore()); return flat; };
  return { renderer, scene, camera, render, picture, lamp, W, H, mirrorTex: mirrorRT.texture };
}
