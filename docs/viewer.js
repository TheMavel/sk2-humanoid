// Viewer for the SK-2 robots. Model and motions are exported from the CAD and the simulation (data/*.bin are gzip files, data/*.json holds texts).
// Part, joint and frame names inside the data are German, as in the source code.
const $ = i => document.getElementById(i), calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const LAYERS = [['knochen', 'Printed parts'], ['servo', 'Motors and electronics'], ['seil', 'Ropes'], ['gummi', 'Springs'], ['kabel', 'Cables']];
const on = { knochen: true, servo: true, seil: true, gummi: true, kabel: true }, SMALL = new Set(['Kabelhalter', 'Motorstecker', 'Gerätestecker', 'Gleitröhrchen']);
const JOINT = { huefte_vor: 'Huefte vor', huefte_seit: 'Huefte seitlich', huefte_dreh: 'Huefte drehen', knie: 'Knie', wade1: 'Wade 1', wade2: 'Wade 2', schulter_vor: 'Schulter vor', schulter_seit: 'Schulter seitlich', schulter_dreh: 'Oberarm drehen', ellbogen: 'Ellbogen', rumpf_nick: 'Rumpf beugen', rumpf_dreh: 'Rumpf drehen' };
const FI = ['f1', 'f2', 'f3', 'f4'], hand = (g, m, o, dm, ds) => ({ ...Object.fromEntries(FI.flatMap(f => [[f + '_grund', g], [f + '_mitte', m]])), daumen_opp: o, daumen_mitte: dm, daumen_spitze: ds });
const LOOSE = hand(22, 24, 30, 0, 0), OPEN = hand(2, 6, 12, 0, 0), FIST = hand(70, 66, 50, 40, 34);
$('boxes').innerHTML = LAYERS.map(([k, t]) => `<label><input type="checkbox" data-l="${k}" checked>${t}</label>`).join('');

if (!window.THREE || !THREE.OrbitControls || !window.DecompressionStream) $('load').textContent = 'The 3D model needs a current browser and access to three.js.';
else main();

function main() {
  const V3 = THREE.Vector3, M4 = THREE.Matrix4, cv = $('c');
  let ren; try { ren = new THREE.WebGLRenderer({ canvas: cv, antialias: true }); } catch { $('load').textContent = 'Your browser cannot show 3D graphics (WebGL is off).'; return; }
  ren.setPixelRatio(Math.min(devicePixelRatio, 2)); ren.outputEncoding = THREE.sRGBEncoding; ren.toneMapping = THREE.ACESFilmicToneMapping; ren.toneMappingExposure = 1.02; ren.shadowMap.enabled = true; ren.shadowMap.type = THREE.PCFSoftShadowMap;
  const sc = new THREE.Scene(); sc.background = new THREE.Color(0x2c343c); sc.environment = new THREE.PMREMGenerator(ren).fromScene(new THREE.RoomEnvironment(), .04).texture;
  const cam = new THREE.PerspectiveCamera(28, 1, .03, 40); cam.up.set(0, 0, 1);
  const ctl = new THREE.OrbitControls(cam, cv); ctl.enableDamping = true; ctl.dampingFactor = .12; ctl.minDistance = .3; ctl.maxDistance = 16; ctl.maxPolarAngle = Math.PI * .56;
  const li = new THREE.DirectionalLight(0xfff4e8, .82); li.position.set(2.2, 1.6, 3.4); li.castShadow = true; li.shadow.mapSize.set(2048, 2048); li.shadow.bias = -.0006; li.shadow.normalBias = .004; Object.assign(li.shadow.camera, { left: -1.7, right: 1.7, top: 1.8, bottom: -1.7, near: .5, far: 8 }); li.target.position.set(0, 0, .85); sc.add(li, li.target);
  const l2 = new THREE.DirectionalLight(0xa9c9e8, .42); l2.position.set(-2.5, -1.5, 2); sc.add(l2);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), new THREE.ShadowMaterial({ opacity: .34 })); floor.receiveShadow = true; sc.add(floor);
  const NB = 17, belt = new THREE.InstancedMesh(new THREE.PlaneGeometry(.006, 1.1), new THREE.MeshBasicMaterial({ color: 0x586570 }), NB); belt.frustumCulled = false; sc.add(belt);
  const COL = { knochen: [0xd9d8d3, .5, 0], schwarz: [0x1a1c1f, .5, 0], blau: [0x5c7892, .45, 0], servo: [0x121315, .55, 0], servo2: [0x25282d, .5, 0], stahl: [0xc6cad0, .28, .9], spule: [0x5c7892, .42, 0], gummi: [0x466684, .55, 0], gummisohle: [0x141416, .85, 0], rohr: [0xcfe3f2, .12, 0], augering: [0x9fd6ff, .3, 0], linse: [0x05070a, .06, .1], rot: [0xc22a1c, .4, 0], stecker: [0xe8b32a, .45, 0] };
  const cap = s => { s.fragmentShader = s.fragmentShader.replace('#include <dithering_fragment>', '#include <dithering_fragment>\nif (!gl_FrontFacing) gl_FragColor = vec4(max(pow(diffuse, vec3(.4545)) * .9, vec3(.2)), 1.);'); };      // cut faces look solid
  const mats = {}, mat = m => mats[m] ??= (() => { const [c, r, me] = COL[m] || COL.knochen, x = new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: me, envMapIntensity: .3 }); x.onBeforeCompile = cap; if (m === 'rohr') { x.transparent = true; x.opacity = .34; x.depthWrite = false; } if (m === 'augering') { x.emissive.set(0x6fc0ff); x.emissiveIntensity = 1.3; } return x; })();
  const f0 = new THREE.Color(0x15181b), f1 = new THREE.Color(0x3f9fe8), f2 = new THREE.Color(0xff9a3c), f3 = new THREE.Color(0xff2f12), loadColour = (c, u, d) => u < d ? c.copy(f0).lerp(f1, u / d) : c.copy(f2).lerp(f3, Math.min(1, (u - d) / (1 - d)));
  const plane = new THREE.Plane(new V3(-1, 0, 0), 0), zg = new THREE.CylinderGeometry(1, 1, 1, 7, 1, true); zg.rotateX(Math.PI / 2);
  const cRope = new THREE.Color(0xb9bec5), cSpring = new THREE.Color(0x48688a), cCab = { strom: new THREE.Color(0xd9520a), daten: new THREE.Color(0x1c86c8) };
  const unzip = async r => new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const rq = (c, ro = .7) => new THREE.MeshStandardMaterial({ color: c, roughness: ro, envMapIntensity: .3 }), rH = rq(0x8d99a3), rB = rq(0x688197), rK = rq(0xc9a06a), rO = rq(0xff5a24);
  const NK = 17, NS = 22, tmp = new M4(), tm2 = new M4(), heb = new M4(), root = new M4(), SP = new M4().makeScale(1, -1, 1), qa = new THREE.Quaternion(), qb = new THREE.Quaternion(), va = new V3(), vb = new V3(), one = new V3(1, 1, 1), gr = new V3(), dir = new V3(), mid = new V3(), zz = new V3(0, 0, 1), qu = new THREE.Quaternion();
  let R = null, busy = 0, move = null, time = 0, playing = !calm, speed = 1, ex = 0, cut = 0, dirty = true; const cache = {};

  async function load(name) {
    if (cache[name]) return cache[name];
    const got = async f => { const r = await fetch(`data/${name}${f}`); if (!r.ok) throw Error(f + ' ' + r.status); return r; };
    const [raw, mo, D] = await Promise.all([got('.model.bin').then(unzip), got('.motion.bin').then(unzip), got('.json').then(r => r.json())]);
    const hl = new Uint32Array(raw, 0, 1)[0], K = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, hl))), B0 = 4 + hl;
    const bh = new Uint32Array(mo, 0, 1)[0], BW = JSON.parse(new TextDecoder().decode(new Uint8Array(mo, 4, bh))), SIM = {}; let bo = 4 + bh;
    for (const q of BW.stk) { const d = new Int16Array(mo, bo, q.sp * q.bilder), A = q.A = new Float32Array(d.length); bo += d.length * 2; for (let c = 0; c < q.sp; c++) { let v = 0; for (let i = 0; i < q.bilder; i++) A[i * q.sp + c] = v += d[c * q.bilder + i]; } q.T = (q.bilder - 1) / BW.bps; SIM[q.k] = q; }
    const grp = new THREE.Group(), LA = new Float32Array(BW.m.length), mMat = BW.m.map(() => { const x = new THREE.MeshStandardMaterial({ roughness: .5, envMapIntensity: .3 }); x.onBeforeCompile = cap; return x; }), nr = {};
    BW.m.forEach((m, k) => { const s = /[LR]$/.test(m) ? m.slice(-1) : '', g = s ? m.slice(0, -1) : m; for (const p of ['Motor ', 'Servo ']) nr[p + JOINT[g] + (s === 'R' ? -1 : 1)] = k; });
    const parts = [], ZERO = [0, 0, 0];
    for (const t of K.teile) {
      const q = new Uint16Array(raw, B0 + t.o[0], t.nv * 3), n = new Int8Array(raw, B0 + t.o[1], t.nv * 3), ix = t.w ? new Uint16Array(raw, B0 + t.o[2], t.ni) : new Uint32Array(raw, B0 + t.o[2], t.ni), P = new Float32Array(t.nv * 3);
      for (let i = 0; i < P.length; i++) P[i] = t.lo[i % 3] + q[i] / 65535 * (t.hi[i % 3] - t.lo[i % 3]);
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(n, 3, true)); g.setIndex(new THREE.BufferAttribute(ix, 1));
      const w = D.explode[t.n] || {}, away = w[t.f] || w['*'] || ZERO, zf = D.frames[t.f] || D.frames.hand;
      for (const s of t.s === 'L' ? [1, -1] : [1]) { const me = new THREE.Mesh(g, mat(t.m)); me.matrixAutoUpdate = false; me.castShadow = me.receiveShadow = true; me.frustumCulled = false; grp.add(me); parts.push({ me, t, s, away, zf, mo: t.l === 'servo' ? nr[t.n + (t.s === 'L' ? s : 1)] : undefined }); }
    }
    const ropes = []; for (const c of K.seile) for (const s of c.s === 'L' ? [1, -1] : [1]) ropes.push({ c, s, P: c.p.map(() => new V3()) });
    const cabs = []; for (const c of K.kabel) for (const s of c.s === 'L' ? [1, -1] : [1]) cabs.push({ c, s, Q: c.p.map(() => new V3()), S: c.f.map(() => ({ P: new Float64Array(NK * 3), e: null })) });
    const tubes = (n, m) => { const i = new THREE.InstancedMesh(zg, new THREE.MeshStandardMaterial(m), n); i.frustumCulled = false; i.castShadow = true; i.setColorAt(0, new THREE.Color()); grp.add(i); return i; };
    const iR = tubes(ropes.reduce((a, x) => a + (x.c.w ? NS : x.c.p.length), 0), { roughness: .36, metalness: .55, envMapIntensity: .55 }), iC = tubes(cabs.reduce((a, x) => a + x.c.p.length + x.c.f.length * NK, 0), { roughness: .5, envMapIntensity: .35 });
    const props = new THREE.Group(); grp.add(props); grp.visible = false; sc.add(grp);
    const W = { 1: {}, '-1': {} }; for (const s of [1, -1]) for (const n in K.frames) W[s][n] = new M4();
    return cache[name] = { name, K, D, BW, SIM, grp, LA, mMat, parts, ropes, cabs, iR, iC, props, W, pose: { z: {}, l: {}, r: {} } };
  }

  // ---------- Kinematics: two chains, the right one is mirrored ----------
  const MIDDLE = ['becken', 'taille', 'rumpf', 'hals', 'kopf', 'kiefer'];
  function fk() {
    const { K, W, pose: p } = R;
    for (const s of [1, -1]) {
      const w = W[s], q = { ...p.z, ...(s > 0 ? p.l : p.r) };
      for (const n in K.frames) { const f = K.frames[n], m = w[n]; f.parent ? m.copy(w[f.parent]) : m.identity(); m.multiply(tmp.makeTranslation(...f.off)); for (const [j, a, , , d] of f.joints) { let g = q[j] ?? d; if (s < 0 && MIDDLE.includes(n) && Math.abs(a[1]) < .5) g = -g; m.multiply(tmp.makeRotationAxis(vb.set(...a), g * Math.PI / 180)); } }
      if (s < 0) for (const n in K.frames) w[n].premultiply(SP);
    }
  }
  function ground() { let z = 1e9; for (const s of [1, -1]) for (const x of [-55, 175]) z = Math.min(z, va.set(x, 0, -68).applyMatrix4(R.W[s].fuss).z); return -z; }

  // ---------- Cable loops of fixed length across the joints ----------
  const ka = new V3(), kb = new V3(), kw = new V3();
  function loop(a, ta, b, tb, L, w, S) {
    const P = S.P, n = NK, e = [a.x, a.y, a.z, b.x, b.y, b.z, tb.x, tb.y, tb.z], warm = S.e && e.every((v, i) => Math.abs(v - S.e[i]) < (i < 6 ? 12 : .3)); S.e = e;
    if (!warm) {
      const ex = b.x - a.x, ey = b.y - a.y, ez = b.z - a.z, d = Math.hypot(ex, ey, ez), m = .85 * d + .12 * Math.max(0, L - d), q = Math.max(d, 1e-6), we = (w.x * ex + w.y * ey + w.z * ez) / q / q * .8; let wx = w.x - ex * we, wy = w.y - ey * we, wz = w.z - ez * we; const wl = Math.hypot(wx, wy, wz) + 1e-9; wx /= wl; wy /= wl; wz /= wl;
      const form = h => { for (let i = 0; i < n; i++) { const u = i / (n - 1), u2 = u * u, u3 = u2 * u, c0 = 2 * u3 - 3 * u2 + 1, c1 = (u3 - 2 * u2 + u) * m, c2 = 3 * u2 - 2 * u3, c3 = (u3 - u2) * m, s = Math.sin(Math.PI * u) ** 2 * h; P[3 * i] = c0 * a.x + c1 * ta.x + c2 * b.x + c3 * tb.x + s * wx; P[3 * i + 1] = c0 * a.y + c1 * ta.y + c2 * b.y + c3 * tb.y + s * wy; P[3 * i + 2] = c0 * a.z + c1 * ta.z + c2 * b.z + c3 * tb.z + s * wz; } };
      const len = () => { let l = 0; for (let i = 3; i < 3 * n; i += 3) l += Math.hypot(P[i] - P[i - 3], P[i + 1] - P[i - 2], P[i + 2] - P[i - 1]); return l; };
      form(0); if (len() < L) { let lo = 0, hi = L; for (let i = 0; i < 14; i++) { const h = (lo + hi) / 2; form(h); if (len() < L) lo = h; else hi = h; } form(lo); }
    }
    const s = L / (n - 1), z = 3 * (n - 1); P[0] = a.x; P[1] = a.y; P[2] = a.z; P[z] = b.x; P[z + 1] = b.y; P[z + 2] = b.z; P[3] = a.x + ta.x * s; P[4] = a.y + ta.y * s; P[5] = a.z + ta.z * s; P[z - 3] = b.x - tb.x * s; P[z - 2] = b.y - tb.y * s; P[z - 1] = b.z - tb.z * s;
    for (let it = warm ? 16 : 220; it--;) {
      for (let i = 6; i < 3 * (n - 2); i++) P[i] += .5 * ((-P[i - 6] + 4 * P[i - 3] + 4 * P[i + 3] - P[i + 6]) / 6 - P[i]);
      for (let r = 0; r < 4; r++) for (let i = 1; i < n - 2; i++) { const j = 3 * i, x = P[j + 3] - P[j], y = P[j + 4] - P[j + 1], v = P[j + 5] - P[j + 2], q = Math.sqrt(x * x + y * y + v * v) + 1e-9, g0 = i === 1 ? 0 : 1, g1 = i === n - 3 ? 0 : 1, f = (q - s) / q / (g0 + g1); P[j] += x * f * g0; P[j + 1] += y * f * g0; P[j + 2] += v * f * g0; P[j + 3] -= x * f * g1; P[j + 4] -= y * f * g1; P[j + 5] -= v * f * g1; }
    }
  }
  function cablePath({ c, s, Q, S }) {
    const W = R.W[s]; c.p.forEach((q, i) => Q[i].set(q[1], q[2], q[3]).applyMatrix4(W[q[0]])); const P = [];
    Q.forEach((q, i) => { P.push(q); const m = c.f.indexOf(i); if (m < 0) return; ka.copy(q).sub(Q[i - 1]).normalize(); kb.copy(Q[i + 2]).sub(Q[i + 1]).normalize(); kw.set(...c.b[m]).transformDirection(W[c.p[i][0]]); loop(q, ka, Q[i + 1], kb, c.L[m], kw, S[m]); const T = S[m].P; for (let k = 1; k < NK - 1; k++) P.push(new V3(T[3 * k], T[3 * k + 1], T[3 * k + 2])); });
    return P;
  }

  // ---------- Things around the robot ----------
  let thing = null, arrow = null;
  const box = (x0, x1, y0, y1, z0, z1, m, to = R.props) => { const q = new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), m); q.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); q.castShadow = q.receiveShadow = true; to.add(q); return q; };
  function setProps(q) {
    for (const o of R.props.children) o.traverse(z => z.geometry?.dispose()); R.props.clear(); R.props.position.set(0, 0, 0); thing = arrow = null; if (!q) return; const r = q.req;
    if (r.stufen) { const { x0, h, l, n } = r.stufen; for (let i = 0; i < n; i++) box(x0 + l * i, x0 + l * n + .32, -.4, .4, h * i, h * (i + 1), i % 2 ? rB : rH); }
    if (r.stuhl) { const { x: [a, b], y: [c, d], z } = r.stuhl; box(a, b, c, d, z - .05, z, rB); for (const x of [a + .02, b - .05]) for (const y of [c + .01, d - .04]) box(x, x + .03, y, y + .03, 0, z - .05, rH); for (const y of [c + .01, d - .04]) box(a - .02, a + .01, y, y + .03, z - .05, z + .42, rH); box(a - .02, a + .005, c + .01, d - .01, z + .22, z + .42, rB); }
    if (r.kiste) { const [a, b, c] = r.kiste; box(.17, .49, -.21, .21, 0, .01, rB); thing = box(-a / 2, a / 2, -b / 2, b / 2, -c / 2, c / 2, rK); }
    if (r.ball) { thing = new THREE.Mesh(new THREE.SphereGeometry(r.ball, 28, 18), rq(0xe9e7e1, .5)); thing.castShadow = true; const ring = new THREE.Mesh(new THREE.TorusGeometry(r.ball * .985, .006, 8, 40), rB); thing.add(ring, ring.clone().rotateX(Math.PI / 2)); R.props.add(thing); }
    if (r.stoss) { arrow = new THREE.Group(); const k = new THREE.Mesh(new THREE.ConeGeometry(.045, .12, 20), rO), z = new THREE.Mesh(new THREE.CylinderGeometry(.017, .017, .24, 14), rO); k.position.y = -.06; z.position.y = -.24; arrow.add(k, z); arrow.position.set(0, -.2, 1.27); R.props.add(arrow); }
  }
  const stripes = x0 => { for (let i = 0; i < NB; i++) { const x = ((i * .25 - x0) % (NB * .25) + NB * .25) % (NB * .25) - NB * .125; belt.setMatrixAt(i, tmp.makeTranslation(x, 0, .0015)); } belt.instanceMatrix.needsUpdate = true; };

  // ---------- Motions from the simulation ----------
  function frameAt(t) {
    const { BW, LA, pose } = R;
    if (!move) {
      const G = R.D.gait, N = G.b.length, u = (t / G.T % 1 + 1) % 1 * N, i = Math.floor(u) % N, f = u - Math.floor(u), a = G.b[i], b = G.b[(i + 1) % N]; qa.set(a[4], a[5], a[6], a[3]); qb.set(b[4], b[5], b[6], b[3]); qa.slerp(qb, f); va.set(a[0], a[1], a[2]).lerp(vb.set(b[0], b[1], b[2]), f).multiplyScalar(1000); root.compose(va, qa, one).multiply(tmp.makeTranslation(0, 0, -900));
      G.g.forEach(([s, n], k) => { pose[s][n] = a[7 + k] + (b[7 + k] - a[7 + k]) * f; }); const c = 7 + G.g.length; for (let k = 0; k < LA.length; k++) LA[k] = a[c + k] + (b[c + k] - a[c + k]) * f; stripes(t * G.v); return;
    }
    const { A, sp, bilder, T } = move, u = Math.max(0, Math.min(T, t)) * BW.bps, i = Math.min(bilder - 2, Math.floor(u)), f = u - i, a = i * sp, b = a + sp, v = c => A[a + c] + (A[b + c] - A[a + c]) * f, n = BW.g.length; let c = 7; const ab = v(sp - 1) / 1e4;
    qa.set(A[a + 3], A[a + 4], A[a + 5], A[a + 6]).normalize(); qb.set(A[b + 3], A[b + 4], A[b + 5], A[b + 6]).normalize(); qa.slerp(qb, f); va.set(v(0) / 10 - ab * 1000, v(1) / 10, v(2) / 10); root.compose(va, qa, one).multiply(tmp.makeTranslation(0, 0, -900)); const px = va.x / 1000;
    BW.g.forEach(([s, g], k) => { pose[s][g] = v(c + k) / 100; }); c += n; pose.z.kopf_dreh = v(c) / 100; pose.z.kopf_nick = v(c + 1) / 100; pose.l.unterarm_dreh = v(c + 2) / 100; pose.r.unterarm_dreh = v(c + 3) / 100;
    for (const [s, k] of [['l', c + 4], ['r', c + 5]]) { const h = Math.max(0, Math.min(1, v(k) / 1000)); for (const g in FIST) pose[s][g] = OPEN[g] + (FIST[g] - OPEN[g]) * h; } c += 6;
    for (let k = 0; k < LA.length; k++) LA[k] = v(c + k) / 1000; c += LA.length;
    R.props.position.x = -ab; if (thing) { thing.position.set(v(c + 1) / 1000, v(c + 2) / 1000, v(c + 3) / 1000); if (move.req.ball) thing.rotation.y = v(c + 1) / 1000 / move.req.ball; }
    if (arrow) { const w = t - move.req.stoss[0]; arrow.visible = w > -.5 && w < .25; R.props.position.x = 0; arrow.position.x = px; arrow.position.y = -.16 + Math.min(0, w) * .5; }
    if (belt.visible) stripes(ab);
  }
  function tube(I, k, a, b, r, co) {
    dir.copy(b).sub(a); const l = dir.length(); if (l < .01 || k >= I.instanceMatrix.count) return k;
    mid.copy(a).add(b).multiplyScalar(.5).applyMatrix4(heb); qu.setFromUnitVectors(zz, dir.multiplyScalar(1 / l).transformDirection(heb)); gr.set(r, r, l * .001 + r * .5); I.setMatrixAt(k, tmp.compose(mid, qu, gr)); I.setColorAt(k, co); return k + 1;
  }
  function draw() {
    const E = ex, { W, LA, mMat, BW, parts, ropes, cabs, iR, iC } = R; if (E) { for (const s of ['z', 'l', 'r']) R.pose[s] = s === 'z' ? {} : { ...LOOSE }; } else frameAt(time);
    fk(); heb.makeScale(.001, .001, .001); E ? heb.multiply(tmp.makeTranslation(0, 0, ground() + 430 * E)) : heb.multiply(root); R.props.visible = !E; belt.visible = !E && (!move || !!move.req.stoss);
    mMat.forEach((m, k) => { const u = E ? 0 : Math.abs(LA[k]); loadColour(m.color, u, BW.dauer[k]); m.emissive.copy(m.color); m.emissiveIntensity = Math.min(.75, u * 1.6); });
    for (const { me, t, s, away, zf, mo } of parts) {
      if (!(me.visible = on[t.l] && !(E > .03 && SMALL.has(t.n)))) continue; me.matrix.copy(heb); if (E) me.matrix.multiply(tm2.makeTranslation(zf[0] * E, zf[1] * E * (t.s === 'L' ? s : 0), zf[2] * E)); me.matrix.multiply(W[s][t.f]); if (E) me.matrix.multiply(tm2.makeTranslation(away[0] * E, away[1] * E, away[2] * E)); me.material = !E && mo >= 0 ? mMat[mo] : mat(t.m);
    }
    let k = 0; if (!E) for (const x of ropes) { const spring = x.c.m === 'gummi' || x.c.m === 'stahl'; if (!on[spring ? 'gummi' : 'seil']) continue; x.c.p.forEach((q, i) => x.P[i].set(q[1], q[2], q[3]).applyMatrix4(W[x.s][q[0]])); const P = x.c.w ? new THREE.CatmullRomCurve3(x.P, false, 'catmullrom', .5).getPoints(NS - 1) : x.P; for (let i = 1; i < P.length; i++) k = tube(iR, k, P[i - 1], P[i], (x.c.r + .1) * .001, x.c.m === 'gummi' ? cSpring : cRope); }
    iR.count = k; iR.instanceMatrix.needsUpdate = iR.instanceColor.needsUpdate = true; k = 0;
    if (!E && on.kabel) for (const x of cabs) { const P = cablePath(x); for (let i = 1; i < P.length; i++) k = tube(iC, k, P[i - 1], P[i], x.c.r * .001, cCab[x.c.m]); }
    iC.count = k; iC.instanceMatrix.needsUpdate = iC.instanceColor.needsUpdate = true;
    ren.clippingPlanes = cut ? [plane] : []; plane.constant = (E ? 0 : va.setFromMatrixPosition(root).x / 1000) + .22 - .4 * cut; const side = cut ? THREE.DoubleSide : THREE.FrontSide; for (const m of [...Object.values(mats), ...mMat]) if (m.side !== side) { m.side = side; m.needsUpdate = true; }
  }

  // ---------- Controls ----------
  let fly = 0; const T0 = new V3(), P0 = new V3();
  function view(d, wide, up = 0) {
    const w = innerWidth, h = innerHeight, small = w < 760, top = small ? 150 : 60, bottom = small ? 290 : 170, free = Math.max(180, h - top - bottom), dist = 1.8 * h / (free * .4987) * wide, target = new V3(0, 0, .86 + up + ((top + h - bottom) / 2 - h / 2) * 1.8 * wide / free);
    const id = ++fly, a = ctl.target.clone(), b = cam.position.clone(), to = target.clone().addScaledVector(new V3(...d).normalize(), dist), t0 = performance.now(), T = calm || !b.length() ? 0 : 900;
    const f = () => { if (id !== fly) return; let u = T ? Math.min(1, (performance.now() - t0) / T) : 1; u = u * u * (3 - 2 * u); ctl.target.lerpVectors(a, target, u); cam.position.lerpVectors(b, to, u); dirty = true; if (u < 1) requestAnimationFrame(f); }; f();
  }
  ctl.addEventListener('start', () => fly++); ctl.addEventListener('change', () => { dirty = true; });
  const total = () => move ? move.T : R.D.gait.T;
  function choose(k) {
    move = R.SIM[k] || null; time = 0; for (const s of ['z', 'l', 'r']) R.pose[s] = s === 'z' ? {} : { ...LOOSE }; if (ex) { ex = 0; $('ex').value = 0; } setProps(move);
    const m = R.D.motions.find(q => q.k === k); $('info').innerHTML = `<b>${m.n}.</b> ${m.t} About ${Math.round(m.W)} W, peak ${Math.round(m.P)} W (calculated).`; for (const b of $('moves').children) b.setAttribute('aria-pressed', b.dataset.k === k); play(!calm);
    move ? view(move.blick, move.weit, k === 'treppe' ? .26 : 0) : view([3.3, 2.5, .34], 1); try { history.replaceState(null, '', `#${R.name}/${k}`); } catch {}
  }
  const play = p => { playing = p; $('pp').textContent = p ? 'Pause' : 'Play'; if (p && move && time >= move.T) time = 0; dirty = true; };
  async function robot(name, k = 'gehen') {
    const id = ++busy; $('load').hidden = false; $('load').textContent = 'Loading model …'; for (const b of $('robots').children) b.setAttribute('aria-pressed', b.dataset.r === name);
    try { const x = await load(name); if (id !== busy) return; if (R) R.grp.visible = false; R = x; R.grp.visible = true; } catch (e) { $('load').textContent = 'The model could not be loaded (' + e.message + ').'; return; }
    $('load').hidden = true; $('title').textContent = R.D.title; $('sub').textContent = R.D.sub; $('moves').innerHTML = R.D.motions.map(m => `<button type="button" data-k="${m.k}">${m.n}</button>`).join(''); choose(R.D.motions.some(m => m.k === k) ? k : 'gehen');
  }
  $('robots').addEventListener('click', e => { const b = e.target.closest('button'); if (b && R?.name !== b.dataset.r) robot(b.dataset.r, move ? move.k : 'gehen'); });
  $('moves').addEventListener('click', e => { const b = e.target.closest('button'); if (b) choose(b.dataset.k); });
  $('pp').addEventListener('click', () => play(!playing)); $('speed').addEventListener('change', e => { speed = +e.target.value; }); $('t').addEventListener('input', e => { play(false); time = e.target.value / 1000 * total(); });
  $('ex').addEventListener('input', e => { const was = ex; ex = e.target.value / 100; dirty = true; if (!was !== !ex) view(ex ? [1, .55, .12] : [3.3, 2.5, .34], ex ? 1.55 : 1, ex ? .42 : 0); });
  $('cut').addEventListener('input', e => { cut = e.target.value / 100; dirty = true; });
  $('boxes').addEventListener('change', e => { on[e.target.dataset.l] = e.target.checked; dirty = true; });
  const size = () => { ren.setSize(innerWidth, innerHeight, false); cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); dirty = true; }; addEventListener('resize', size); size();
  let last = performance.now();
  (function tick(now = last) {
    requestAnimationFrame(tick); const dt = Math.min(.1, (now - last) / 1000); last = now; ctl.update(); if (!R) return;
    if (playing && !ex) { time += dt * speed; const T = total(); if (time > T + (move ? .8 : 0)) time = move ? 0 : time % T; $('t').value = Math.min(1, time / T) * 1000; dirty = true; }
    if (dirty) { dirty = false; draw(); ren.render(sc, cam); }
  })();
  const [r0, k0] = location.hash.slice(1).split('/'); robot(['sk2', 'sk2-mini'].includes(r0) ? r0 : 'sk2-mini', k0);
}
