// Pilot "Kotak Kecil": satu tempat (Bundaran HI). Setiap gambar dihitung dari nomor frame.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { Reflector } from 'three/addons/objects/Reflector.js';

const Q = new URLSearchParams(location.search);
const W = +(Q.get('w') || 960), H = +(Q.get('h') || 540), FPS = +(Q.get('fps') || 30);
const DUR = 15.2, T_RING = 1.3, T_ABS = 12.2, T_END = 13.8, T_FADE = 14.4;
const S = await (await fetch('data/scene.json')).json();
const V3 = (e, y, n) => new THREE.Vector3(e, y, -n);
const hash = (i) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const sst = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * t * (t * (t * 6 - 15) + 10); };
const FOG = new THREE.Color(0x070b16);

const stage = document.getElementById('stage'); stage.style.width = W + 'px'; stage.style.height = H + 'px';
const hudEl = document.getElementById('hud'); hudEl.style.transform = `scale(${W / 960})`; hudEl.style.transformOrigin = '0 0'; hudEl.style.width = '960px'; hudEl.style.height = '540px';
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('cv'), antialias: false, preserveDrawingBuffer: true });
renderer.setSize(W, H); renderer.setPixelRatio(1);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.15;
const scene = new THREE.Scene(); scene.background = FOG.clone();
const camera = new THREE.PerspectiveCamera(58, W / H, 0.3, 2500);

// ---------- uniform bersama ----------
const U = { uRingO: { value: new THREE.Vector3() }, uRing: { value: 0 }, uAbs: { value: 0 }, uBox: { value: new THREE.Vector3() },
  uFog: { value: FOG }, uTime: { value: 0 }, uCam: { value: new THREE.Vector3() } };

// ---------- bangunan ----------
{
  const geos = [];
  for (const b of S.buildings) {
    const sh = new THREE.Shape(b.r.map(p => new THREE.Vector2(p[0], p[1])));
    let g; try { g = new THREE.ExtrudeGeometry(sh, { depth: b.h, bevelEnabled: false }); } catch (e) { continue; }
    g.rotateX(-Math.PI / 2); g.deleteAttribute('uv');
    const n = g.attributes.position.count; let cx = 0, cz = 0;
    for (const p of b.r) { cx += p[0]; cz -= p[1]; } cx /= b.r.length; cz /= b.r.length;
    const ac = new Float32Array(n * 3), ak = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) { ac[i * 3] = cx; ac[i * 3 + 1] = 0; ac[i * 3 + 2] = cz; ak[i * 2] = b.k; ak[i * 2 + 1] = b.h; }
    g.setAttribute('aC', new THREE.BufferAttribute(ac, 3)); g.setAttribute('aK', new THREE.BufferAttribute(ak, 2));
    geos.push(g);
  }
  const mat = new THREE.ShaderMaterial({
    uniforms: U,
    vertexShader: `
      attribute vec3 aC; attribute vec2 aK; uniform vec3 uBox; uniform float uAbs;
      varying vec3 vP; varying vec3 vN; varying vec2 vK; varying float vA; varying vec3 vW;
      void main(){ vP=position; vN=normal; vK=aK;
        float d=length(aC.xz-uBox.xz);
        float t=clamp((uAbs*1.55 - d/900.0 - aK.x*0.25)/0.3,0.0,1.0); t=t*t*(3.0-2.0*t); vA=t;
        vec3 p=position; vec3 rel=p-aC; float a=t*6.0*(0.5+aK.x); float c=cos(a), s=sin(a);
        rel.xz=mat2(c,-s,s,c)*rel.xz; rel*= (1.0-t*0.85); p=aC+rel+vec3(0.0,t*30.0*sin(t*3.14159),0.0);
        p=mix(p,uBox,t*t); vW=p;
        gl_Position=projectionMatrix*viewMatrix*vec4(p,1.0); }`,
    fragmentShader: `
      uniform vec3 uRingO,uFog,uCam; uniform float uRing;
      varying vec3 vP; varying vec3 vN; varying vec2 vK; varying float vA; varying vec3 vW;
      float h2(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
      void main(){
        vec3 n=normalize(vN); float rd=length(vP.xz-uRingO.xz);
        float on=smoothstep(uRing, uRing-25.0, rd);
        vec3 base=mix(vec3(0.016,0.02,0.032),vec3(0.03,0.036,0.05),vK.x);
        vec3 col=base*(0.6+0.4*max(n.y,0.0));
        if(abs(n.y)<0.5){
          float u=vP.x*n.z-vP.z*n.x; vec2 g=vec2(u/3.2,vP.y/3.4); vec2 c=floor(g), f=fract(g);
          float lit=step(0.52,h2(c+vK.x*91.0)) * step(0.3, h2(vec2(c.y, floor(c.x/5.0))+vK.x*17.0)+0.25);
          float m=step(0.18,f.x)*step(f.x,0.82)*step(0.25,f.y)*step(f.y,0.8);
          float tone=h2(c.yx+vK.x*7.0);
          vec3 wc=mix(vec3(1.0,0.72,0.38),vec3(0.62,0.82,1.0),step(0.72,fract(vK.x*13.0+tone*0.25)));
          col+=wc*lit*m*on*(0.22+tone*0.6)*step(4.0,vP.y);
          col+=vec3(1.0,0.55,0.25)*on*0.16*smoothstep(3.6,0.5,vP.y)*(0.4+0.6*h2(floor(vec2(u/7.0,1.0))+vK.x));
          col+=vec3(0.5,0.75,1.0)*0.5*on*smoothstep(1.2,0.0,abs(vP.y-vK.y+0.6))*step(60.0,vK.y);
        } else { col+=vec3(1.0,0.15,0.1)*on*step(100.0,vK.y)*smoothstep(3.0,0.0,length(fract(vP.xz/40.0)-0.5)*40.0); }
        col+=vec3(0.45,0.85,1.0)*0.5*smoothstep(4.0,0.0,abs(rd-uRing))*step(0.5,uRing);
        col=mix(col,vec3(1.0,0.62,0.22)*2.6,vA);
        float fd=length(vW-uCam); col=mix(col,uFog*(1.0+vA),(1.0-exp(-fd*0.0022))*(1.0-vA));
        gl_FragColor=vec4(col,1.0); }`
  });
  const m = new THREE.Mesh(mergeGeometries(geos), mat); m.frustumCulled = false; scene.add(m);
}

// ---------- lampu & benda yang "ikut terserap" sebagai satu kelompok ----------
scene.add(new THREE.HemisphereLight(0x5a6c9a, 0x0a0a10, 0.55));
const moon = new THREE.DirectionalLight(0x7f95c8, 0.5); moon.position.set(-80, 200, 60); scene.add(moon);
const world = new THREE.Group(); scene.add(world);

// jalur jalan
function mkPath(pts) {
  const c = new THREE.CatmullRomCurve3(pts.map(p => V3(p[0], 0, p[1])), false, 'centripetal'); c.arcLengthDivisions = 2000; return c;
}
const pathAll = mkPath(S.path), LEN = pathAll.getLength();
const otherAll = mkPath(S.other), LEN2 = otherAll.getLength();
const left = (tan) => new THREE.Vector3(tan.z, 0, -tan.x).normalize();

// marka jalan + lampu jalan + pohon
const lampPos = [], treePos = [];
{
  const dash = [];
  for (const r of S.roads) {
    if (!['primary', 'secondary', 'tertiary'].includes(r.c)) continue;
    const pts = r.p.map(p => V3(p[0], 0, p[1])); let acc = 0, k = 0;
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i], b = pts[i + 1], L = a.distanceTo(b); if (L < 0.01) continue;
      const dir = b.clone().sub(a).normalize(), lf = left(dir);
      for (let s = (28 - acc % 28) % 28; s < L; s += 28) {
        const p = a.clone().addScaledVector(dir, s); const side = (k++ % 2) ? 1 : -1;
        lampPos.push(p.clone().addScaledVector(lf, side * (r.w / 2 + 1.5)));
        if (r.c !== 'tertiary') treePos.push(p.clone().addScaledVector(dir, 14).addScaledVector(lf, -side * (r.w / 2 + 3.2)));
      }
      if (r.c === 'primary') for (let s = (9 - acc % 9) % 9; s + 3 < L; s += 9) for (const o of [-3.4, 3.4]) {
        const p = a.clone().addScaledVector(dir, s + 1.5).addScaledVector(lf, o);
        const g = new THREE.PlaneGeometry(0.16, 3); g.rotateX(-Math.PI / 2); g.rotateY(Math.atan2(dir.x, dir.z)); g.translate(p.x, 0.04, p.z); dash.push(g);
      }
      acc += L;
    }
  }
  const segs = []; for (const r of S.roads) if (['primary', 'secondary', 'tertiary'].includes(r.c)) for (let i = 0; i < r.p.length - 1; i++) segs.push([r.p[i][0], -r.p[i][1], r.p[i + 1][0], -r.p[i + 1][1], r.w / 2 + 0.8]);
  const clear = (p, extra) => { for (const [ax, az, bx, bz, w] of segs) { const dx = bx - ax, dz = bz - az, l2 = dx * dx + dz * dz || 1, u = Math.min(1, Math.max(0, ((p.x - ax) * dx + (p.z - az) * dz) / l2)); if (Math.hypot(p.x - ax - u * dx, p.z - az - u * dz) < w + extra) return false; } return Math.hypot(p.x, p.z) > 44; };
  for (const [arr, ex] of [[lampPos, 0], [treePos, 1.6]]) { const keep = arr.filter(p => clear(p, ex)); arr.length = 0; arr.push(...keep); }
  world.add(new THREE.Mesh(mergeGeometries(dash), new THREE.MeshBasicMaterial({ color: 0x8c8f96 })));
  // tiang
  const pole = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.09, 0.12, 9, 5), new THREE.MeshStandardMaterial({ color: 0x1a1d24, roughness: 0.6 }), lampPos.length);
  const M = new THREE.Matrix4(); lampPos.forEach((p, i) => { M.makeTranslation(p.x, 4.5, p.z); pole.setMatrixAt(i, M); }); world.add(pole);
  // pohon
  const trunk = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.18, 0.26, 4, 5), new THREE.MeshStandardMaterial({ color: 0x241a14, roughness: 1 }), treePos.length);
  const crown = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(2.6, 0), new THREE.MeshStandardMaterial({ color: 0x143222, roughness: 1, flatShading: true }), treePos.length);
  const q = new THREE.Quaternion(), sc = new THREE.Vector3();
  treePos.forEach((p, i) => { const s = 0.8 + hash(i) * 0.6; M.makeTranslation(p.x, 2, p.z); trunk.setMatrixAt(i, M);
    q.setFromEuler(new THREE.Euler(hash(i + 3) * 3, hash(i + 5) * 3, 0)); sc.set(s, s * 0.85, s); M.compose(new THREE.Vector3(p.x, 4.6 + s, p.z), q, sc); crown.setMatrixAt(i, M); });
  world.add(trunk, crown);
}
// titik cahaya (lampu jalan, lampu mobil, air mancur) — menyala saat cincin lewat
const glowTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d');
  const g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.45)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); })();
function mkPoints(n, gate) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
  g.setAttribute('aCol', new THREE.BufferAttribute(new Float32Array(n * 4), 4));
  const m = new THREE.ShaderMaterial({ uniforms: { ...U, uTex: { value: glowTex }, uGate: { value: gate ? 1 : 0 }, uH: { value: H } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec4 aCol; varying vec4 vC; uniform vec3 uRingO; uniform float uRing,uGate,uH,uAbs;
      void main(){ vec4 w=modelMatrix*vec4(position,1.0); vec4 mv=viewMatrix*w; gl_Position=projectionMatrix*mv;
        float on=mix(1.0, smoothstep(uRing,uRing-25.0,length(position.xz-uRingO.xz)), uGate);
        vC=vec4(aCol.rgb*on,1.0); gl_PointSize=clamp(aCol.a*uH/ -mv.z, 1.5, uH*0.2)*(1.0-uAbs); }`,
    fragmentShader: `uniform sampler2D uTex; varying vec4 vC; void main(){ gl_FragColor=vec4(vC.rgb*texture2D(uTex,gl_PointCoord).a,1.0); }` });
  const p = new THREE.Points(g, m); p.frustumCulled = false; return p;
}
const lamps = mkPoints(lampPos.length * 2, true);
lampPos.forEach((p, i) => { const a = lamps.geometry.attributes;
  a.position.setXYZ(i * 2, p.x, 9.1, p.z); a.aCol.setXYZW(i * 2, 1.3, 0.85, 0.4, 1.7);
  a.position.setXYZ(i * 2 + 1, p.x, 0.15, p.z); a.aCol.setXYZW(i * 2 + 1, 0.0, 0.0, 0.0, 1); });
world.add(lamps);

// mobil di dua arah Thamrin
const NCAR = 26; const carMesh = new THREE.InstancedMesh(new THREE.BoxGeometry(1.8, 1.25, 4.2), new THREE.MeshStandardMaterial({ roughness: 0.35, metalness: 0.5 }), NCAR);
const carTop = new THREE.InstancedMesh(new THREE.BoxGeometry(1.6, 0.6, 2.2), new THREE.MeshStandardMaterial({ color: 0x0c0e14, roughness: 0.2, metalness: 0.7 }), NCAR);
for (let i = 0; i < NCAR; i++) carMesh.setColorAt(i, new THREE.Color().setHSL(hash(i * 3), 0.25 * hash(i + 9), 0.06 + 0.25 * hash(i * 7)));
const carLights = mkPoints(NCAR * 4, false); world.add(carMesh, carTop, carLights);
function updateCars(t) {
  const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), a = carLights.geometry.attributes;
  for (let i = 0; i < NCAR; i++) {
    const south = i % 2 === 0, curve = south ? pathAll : otherAll, L = south ? LEN - 70 : LEN2;
    const lane = south ? [-0.5, -4][(i >> 1) % 2] : [1.5, -2.5][(i >> 1) % 2];
    const sp = 9 + hash(i * 5 + 1) * 5; let s = (hash(i * 11 + 2) * L + sp * t) % L; if (!south) s = L - s;
    const u = s / (south ? LEN : LEN2), p = curve.getPointAt(u), tan = curve.getTangentAt(u); if (!south) tan.negate();
    const lf = left(tan); p.addScaledVector(lf, lane);
    q.setFromUnitVectors(new THREE.Vector3(0, 0, 1), tan);
    M.compose(new THREE.Vector3(p.x, 0.85, p.z), q, new THREE.Vector3(1, 1, 1)); carMesh.setMatrixAt(i, M);
    M.compose(new THREE.Vector3(p.x, 1.7, p.z).addScaledVector(tan, -0.2), q, new THREE.Vector3(1, 1, 1)); carTop.setMatrixAt(i, M);
    for (let k = 0; k < 4; k++) { const front = k < 2, sd = k % 2 ? 0.65 : -0.65;
      const lp = p.clone().addScaledVector(tan, front ? 2.15 : -2.15).addScaledVector(lf, sd);
      a.position.setXYZ(i * 4 + k, lp.x, 0.8, lp.z);
      front ? a.aCol.setXYZW(i * 4 + k, 1.5, 1.4, 1.2, 1.5) : a.aCol.setXYZW(i * 4 + k, 1.6, 0.08, 0.04, 1.3); }
  }
  carMesh.instanceMatrix.needsUpdate = carTop.instanceMatrix.needsUpdate = a.position.needsUpdate = a.aCol.needsUpdate = true;
}

// kolam + tugu (bentuk sederhana: dua tiang, satu pelataran, dua sosok melambai)
const NJET = 900, jets = mkPoints(NJET, true), tuguLights = [];
{
  const R = 39, rim = new THREE.Mesh(new THREE.CylinderGeometry(R + 1.2, R + 1.6, 0.9, 64, 1, true), new THREE.MeshStandardMaterial({ color: 0x2a2d33, roughness: 0.5, side: THREE.DoubleSide }));
  rim.position.y = 0.45; world.add(rim);
  const water = new THREE.Mesh(new THREE.CircleGeometry(R + 1.2, 64), new THREE.MeshStandardMaterial({ color: 0x0b2a3c, roughness: 0.08, metalness: 0.8, emissive: 0x06283a, emissiveIntensity: 0.9 }));
  water.rotation.x = -Math.PI / 2; water.position.y = 0.8; world.add(water);
  const stone = new THREE.MeshStandardMaterial({ color: 0xb9b3a6, roughness: 0.7, emissive: 0x4a4030, emissiveIntensity: 0.25 });
  const bronze = new THREE.MeshStandardMaterial({ color: 0x9a6a35, roughness: 0.35, metalness: 0.7, emissive: 0x5a3410, emissiveIntensity: 0.4 });
  const tugu = new THREE.Group();
  const base = new THREE.Mesh(new THREE.CylinderGeometry(7, 8, 1.6, 24), stone); base.position.y = 1.4; tugu.add(base);
  for (const s of [-1, 1]) { const leg = new THREE.Mesh(new THREE.BoxGeometry(1.5, 21, 2.6), stone); leg.position.set(s * 2.6, 12, 0); leg.rotation.z = s * 0.06; tugu.add(leg); }
  const deck = new THREE.Mesh(new THREE.BoxGeometry(9, 0.9, 4), stone); deck.position.y = 22.6; tugu.add(deck);
  for (const s of [-1, 1]) { const f = new THREE.Group();
    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.75, 4.4, 8), bronze); body.position.y = 2.2; f.add(body);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.55, 10, 8), bronze); head.position.y = 4.9; f.add(head);
    const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.24, 3, 6), bronze); arm.position.set(s * 0.9, 5.2, 0); arm.rotation.z = -s * 0.55; f.add(arm);
    f.position.set(s * 1.4, 23, 0); tugu.add(f); }
  tugu.rotation.y = Math.PI; world.add(tugu);
  const pl = new THREE.PointLight(0xffd9a0, 260, 90, 1.6); pl.position.set(0, 14, -16); world.add(pl); tuguLights.push(pl);
  const pl2 = new THREE.PointLight(0x66c8ff, 35, 70, 1.6); pl2.position.set(0, 6, 20); world.add(pl2); tuguLights.push(pl2);
}
function updateJets(t) {
  const a = jets.geometry.attributes;
  for (let i = 0; i < NJET; i++) { const j = i % 30, ang = j / 30 * Math.PI * 2, ph = (hash(i) + t * 0.9) % 1, r0 = 30 - ph * 14, y = 1 + 22 * ph * (1 - ph) * (0.8 + 0.4 * hash(j));
    a.position.setXYZ(i, Math.cos(ang) * r0 + (hash(i * 3) - .5), y, Math.sin(ang) * r0 + (hash(i * 7) - .5)); a.aCol.setXYZW(i, 0.35, 0.6, 0.8, 0.9); }
  a.position.needsUpdate = a.aCol.needsUpdate = true;
}
world.add(jets);

// ---------- tanah basah (pantulan) ----------
const ground = new Reflector(new THREE.PlaneGeometry(4000, 4000), { textureWidth: W, textureHeight: H, clipBias: 0.003, shader: {
  name: 'Wet', uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null }, uRingO: U.uRingO, uRing: U.uRing, uFog: U.uFog, uCam: U.uCam, uAbs: U.uAbs },
  vertexShader: `uniform mat4 textureMatrix; varying vec4 vUv; varying vec3 vW;
    void main(){ vUv=textureMatrix*vec4(position,1.0); vW=(modelMatrix*vec4(position,1.0)).xyz; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
  fragmentShader: `uniform sampler2D tDiffuse; uniform vec3 uRingO,uFog,uCam; uniform float uRing,uAbs; varying vec4 vUv; varying vec3 vW;
    float h2(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
    float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
    void main(){ float d=length(vW-uCam); vec3 v=normalize(uCam-vW);
      vec2 nz=vec2(vn(vW.xz*1.7),vn(vW.xz*1.7+31.0))-0.5; float pud=smoothstep(0.35,0.7,vn(vW.xz*0.09)+0.3*vn(vW.xz*0.5));
      vec3 r=vec3(0.0); for(int i=0;i<5;i++){ vec4 uv=vUv; uv.xy+=nz*0.035*uv.w*(1.0-pud*0.8); uv.y+=float(i)*0.012*uv.w; r+=texture2DProj(tDiffuse,uv).rgb; } r/=5.0;
      float fr=0.12+0.88*pow(1.0-max(v.y,0.0),4.0);
      vec3 col=vec3(0.010,0.012,0.018)*(0.7+0.6*vn(vW.xz*3.0)) + r*fr*(0.35+0.65*pud);
      float rd=length(vW.xz-uRingO.xz); col+=vec3(0.4,0.8,1.0)*1.3*smoothstep(3.5,0.0,abs(rd-uRing))*step(0.5,uRing);
      col=mix(col,uFog,1.0-exp(-d*0.0022)); gl_FragColor=vec4(col,1.0); }` } });
ground.rotation.x = -Math.PI / 2; scene.add(ground);

// ---------- tokoh: pesepeda berjas hujan kuning dengan kotak menyala ----------
const rider = new THREE.Group(), legs = [];
const box = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.42, 0.5), new THREE.MeshBasicMaterial({ color: 0xffb040 }));
const boxLight = new THREE.PointLight(0xffa030, 5, 40, 1.6);
{
  const dark = new THREE.MeshStandardMaterial({ color: 0x14161a, roughness: 0.5, metalness: 0.4 });
  const coat = new THREE.MeshStandardMaterial({ color: 0xe8c81e, roughness: 0.45, emissive: 0x4a3c00, emissiveIntensity: 0.25 });
  const skin = new THREE.MeshStandardMaterial({ color: 0x9a6a48, roughness: 0.8 });
  for (const z of [0.55, -0.55]) { const w = new THREE.Mesh(new THREE.TorusGeometry(0.34, 0.035, 6, 20), dark); w.rotation.y = Math.PI / 2; w.position.set(0, 0.36, z); rider.add(w); }
  const bar = (len, x, y, z, rx) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, len, 5), dark); m.position.set(x, y, z); m.rotation.x = rx; rider.add(m); return m; };
  bar(1.0, 0, 0.62, 0.02, Math.PI / 2); bar(0.62, 0, 0.62, 0.5, 0.35); bar(0.6, 0, 0.62, -0.3, -0.3);
  const hb = bar(0.5, 0, 0.98, 0.42, 0); hb.rotation.z = Math.PI / 2;
  const rack = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.03, 0.5), dark); rack.position.set(0, 0.78, -0.62); rider.add(rack);
  const torso = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.62, 0.3), coat); torso.position.set(0, 1.3, -0.12); torso.rotation.x = 0.42; rider.add(torso);
  const cape = new THREE.Mesh(new THREE.ConeGeometry(0.36, 0.5, 6), coat); cape.position.set(0, 1.05, -0.2); rider.add(cape);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.15, 10, 8), skin); head.position.set(0, 1.74, 0.08); rider.add(head);
  const helm = new THREE.Mesh(new THREE.SphereGeometry(0.175, 10, 6, 0, Math.PI * 2, 0, Math.PI * 0.55), new THREE.MeshStandardMaterial({ color: 0xf2f2f2, roughness: 0.3 })); helm.position.set(0, 1.77, 0.07); rider.add(helm);
  for (const s of [-1, 1]) { const arm = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.55, 0.11), coat); arm.position.set(s * 0.24, 1.2, 0.22); arm.rotation.x = 1.15; rider.add(arm);
    const leg = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.62, 0.13), dark); leg.geometry.translate(0, -0.31, 0); leg.position.set(s * 0.12, 0.98, -0.1); rider.add(leg); legs.push(leg); }
  box.position.set(0, 1.02, -0.62); rider.add(box); boxLight.position.set(0, 2.4, -1.6); rider.add(boxLight);
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: 0xff9a30, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0.2 })); halo.scale.setScalar(1.2); halo.position.copy(box.position); rider.add(halo); rider.userData.halo = halo;
  scene.add(rider);
}

// ---------- hujan ----------
{
  const N = 5000, pos = new Float32Array(N * 6), en = new Float32Array(N * 2);
  for (let i = 0; i < N; i++) for (let k = 0; k < 2; k++) { pos.set([hash(i * 3 + 1), hash(i * 3 + 2), hash(i * 3 + 3)], i * 6 + k * 3); en[i * 2 + k] = k; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aE', new THREE.BufferAttribute(en, 1));
  const m = new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute float aE; uniform vec3 uCam; uniform float uTime; varying float vE;
      void main(){ vec3 b=position; vec3 p; p.xz=uCam.xz+(fract(b.xz-uCam.xz/70.0)-0.5)*70.0; p.y=fract(b.y-uTime*(0.55+b.x*0.25))*45.0+aE*1.1; p.x+=aE*0.12; p.y+=max(uCam.y-22.0,0.0);
        vE=aE; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.0); }`,
    fragmentShader: `varying float vE; void main(){ gl_FragColor=vec4(vec3(0.55,0.65,0.8)*0.22*vE,1.0); }` });
  const l = new THREE.LineSegments(g, m); l.frustumCulled = false; scene.add(l);
}

// ---------- gerak tokoh & kamera ----------
const V = 10.5, T_BRAKE = 10.0, T_STOP = 11.8;
function riderS(t) { // jarak tempuh sepanjang jalur, berhenti halus di ujung
  const dBrake = V * (T_STOP - T_BRAKE) / 2, total = V * T_BRAKE + dBrake, s0 = LEN - 2 - total;
  if (t <= T_BRAKE) return s0 + V * t;
  if (t >= T_STOP) return s0 + total;
  const u = (t - T_BRAKE) / (T_STOP - T_BRAKE); return s0 + V * T_BRAKE + dBrake * (2 * u - u * u);
}
function riderAt(t) {
  const s = riderS(t), u = s / LEN, p = pathAll.getPointAt(u);
  const tan = new THREE.Vector3(); for (let k = -6; k <= 6; k++) tan.add(pathAll.getTangentAt(Math.min(1, Math.max(0, (s + k * 2.5) / LEN)))); tan.y = 0; tan.normalize();
  p.addScaledVector(left(tan), 5.2); return { p, tan, s };
}
// kunci kamera relatif terhadap tokoh: [t, belakang, atas, samping, tinggi bidik, maju bidik]
const KEYS = [[0, 95, 70, 22, 0, 30], [1.6, 70, 46, 16, 0, 22], [3.6, 16, 5.5, 3.5, 1.2, 6], [5.6, 8, 2.6, 2.2, 1.2, 4], [8.2, 6.2, 2.1, -2.6, 1.2, 4], [10.2, 10, 3.6, -6, 1.6, 8], [11.8, 13, 5.0, -4.5, 2.2, 7], [13.6, 11, 4.6, -4, 1.6, 3], [15.4, 8.5, 3.6, -2.5, 1.3, 1]];
function keyAt(t) { // Hermite (Catmull-Rom tak seragam): jalur dihaluskan sekaligus, tanpa getaran buatan
  let i = 0; while (i < KEYS.length - 2 && t > KEYS[i + 1][0]) i++;
  const a = KEYS[i], b = KEYS[i + 1], a0 = KEYS[Math.max(0, i - 1)], b1 = KEYS[Math.min(KEYS.length - 1, i + 2)], dt = b[0] - a[0], u = Math.min(1, Math.max(0, (t - a[0]) / dt)), out = [];
  for (let k = 1; k < 6; k++) { const m0 = (b[k] - a0[k]) / (b[0] - a0[0] || 1) * dt, m1 = (b1[k] - a[k]) / (b1[0] - a[0] || 1) * dt, u2 = u * u, u3 = u2 * u;
    out.push((2 * u3 - 3 * u2 + 1) * a[k] + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * b[k] + (u3 - u2) * m1); }
  return out;
}
function camAt(t) {
  const r = riderAt(t), [back, up, side, ly, lf] = keyAt(t), lft = left(r.tan);
  const pos = r.p.clone().addScaledVector(r.tan, -back).addScaledVector(lft, side); pos.y = Math.max(1.2, up);
  const look = r.p.clone().addScaledVector(r.tan, lf); look.y = ly;
  const m = sst(10.8, 12.0, t) * (1 - sst(12.3, 13.4, t)); look.lerp(new THREE.Vector3(0, 12, 0), m * 0.16);
  return { pos, look, r };
}

// ---------- pasca-proses ----------
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType }));
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.5, 0.6, 0.88); composer.addPass(bloom); composer.addPass(new OutputPass());

// ---------- layar drone ----------
const $ = (id) => document.getElementById(id);
const LINES = [[1.0, 3.6, 'Jakarta, hujan lagi.'], [5.2, 8.0, 'Satu kotak kecil.'], [9.6, 12.4, 'Kotanya ikut masuk.']];
const pad = (n, w) => String(Math.round(n)).padStart(w, '0');
function hud(t, cam, r) {
  const sec = 20 * 3600 + 12 * 60 + 7 + t; $('clk').textContent = `${pad(Math.floor(sec / 3600), 2)}:${pad(Math.floor(sec % 3600 / 60), 2)}:${pad(Math.floor(sec % 60), 2)} WIB`;
  const lat = S.origin[1] + (-cam.pos.z) / 110574, lon = S.origin[0] + cam.pos.x / (111320 * Math.cos(S.origin[1] * Math.PI / 180));
  const dms = (v) => { const a = Math.abs(v), d = Math.floor(a), m = Math.floor((a - d) * 60), s = ((a - d) * 60 - m) * 60; return `${d}°${pad(m, 2)}'${s.toFixed(1)}"`; };
  $('geo').textContent = `${dms(lat)}S  ${dms(lon)}E`; $('alt').textContent = `ALT ${pad(cam.pos.y, 3)} M`;
  const v = camAt(t + 0.05).pos.distanceTo(camAt(t - 0.05).pos) / 0.1 * 3.6; $('spd').textContent = `DRONE ${pad(v, 3)} KM/J`;
  const absorbed = t > T_ABS + 0.9; $('st').textContent = absorbed ? 'KOTA TERSERAP' : 'MELACAK KOTAK 01';
  $('rt').innerHTML = `<span class="o">BUNDARAN HI&nbsp;&nbsp;${absorbed ? 'TERSERAP' : t > T_RING ? 'DILACAK' : 'MENUNGGU'}</span>`;
  const vr = (riderS(t + 0.05) - riderS(t - 0.05)) / 0.1 * 3.6;
  const c = r.p.clone(); c.y = 1.0; c.project(camera); const top = r.p.clone(); top.y = 2.0; top.project(camera); const bot = r.p.clone(); bot.y = 0; bot.project(camera);
  const cx = (c.x * .5 + .5) * 960, cy = (-c.y * .5 + .5) * 540, hh = Math.max(14, Math.abs(top.y - bot.y) * 270 * 1.25), ww = hh * 0.8, show = c.z < 1 && t > T_RING && t < T_FADE;
  const k = $('trk'), kl = $('trkl'); k.style.display = kl.style.display = show ? 'block' : 'none';
  k.style.left = (cx - ww / 2) + 'px'; k.style.top = (cy - hh / 2) + 'px'; k.style.width = ww + 'px'; k.style.height = hh + 'px';
  kl.style.left = (cx + ww / 2 + 4) + 'px'; kl.style.top = (cy - hh / 2) + 'px'; kl.innerHTML = `KOTAK 01<br><span class="o">SEPEDA ${pad(vr, 2)} KM/J</span>`;
  let txt = ''; for (const [a, b, s] of LINES) if (t >= a && t < b) txt = s.slice(0, Math.ceil((t - a) / 0.055));
  $('nt').textContent = txt; $('nt').style.visibility = txt ? 'visible' : 'hidden';
  const fo = sst(T_FADE, T_FADE + 0.3, t); $('fade').style.opacity = fo; $('title').style.opacity = sst(T_FADE + 0.15, T_FADE + 0.45, t); hudEl.style.opacity = 1 - fo;
}

// ---------- satu frame ----------
const ringOrigin = riderAt(T_RING).p.clone();
window.TOTAL = Math.round(DUR * FPS);
window.renderFrame = (f) => {
  const t = f / FPS, cam = camAt(t), r = cam.r;
  rider.position.copy(r.p); rider.rotation.y = Math.atan2(r.tan.x, r.tan.z);
  const sp = riderS(t); legs[0].rotation.x = 0.9 + Math.sin(sp * 1.6) * 0.5; legs[1].rotation.x = 0.9 - Math.sin(sp * 1.6) * 0.5;
  const bw = new THREE.Vector3(); rider.updateMatrixWorld(true); box.getWorldPosition(bw);
  const ab = sst(T_ABS, T_END, t); U.uAbs.value = ab; U.uBox.value.copy(bw); U.uRingO.value.copy(ringOrigin); U.uRing.value = t > T_RING ? (t - T_RING) * 150 : 0;
  U.uTime.value = t; U.uCam.value.copy(cam.pos);
  const wa = sst(T_ABS + 0.5, T_END, t); world.scale.setScalar(1 - wa); world.position.copy(bw).multiplyScalar(wa);
  const pulse = 1 + 0.12 * Math.sin(t * 5); box.material.color.setRGB(1.0 * (1.5 + ab * 5) * pulse, 0.6 * (1.5 + ab * 4) * pulse, 0.18 * (1.3 + ab * 3));
  boxLight.intensity = (5 + ab * 60) * pulse; rider.userData.halo.scale.setScalar(1.2 + ab * ab * 3.5); rider.userData.halo.material.opacity = 0.2 + ab * 0.6; tuguLights.forEach((l, i) => l.intensity = [260, 35][i] * (1 - wa));
  bloom.strength = 0.5 + ab * 0.7;
  updateCars(t); updateJets(t);
  camera.position.copy(cam.pos); camera.up.set(0, 1, 0); camera.lookAt(cam.look);
  const dSide = (keyAt(t + 0.1)[2] - keyAt(t - 0.1)[2]) / 0.2; camera.rotateZ(THREE.MathUtils.clamp(dSide * 0.035, -0.25, 0.25));
  camera.fov = 62 - 8 * sst(3, 6, t) + 6 * sst(10.5, 12, t) - 8 * sst(13, 15, t); camera.updateProjectionMatrix(); camera.updateMatrixWorld(true);
  hud(t, cam, r); composer.render(); return true;
};
window.READY = true;
