#!/usr/bin/env node
// Seamless 360° turntable of one subject from a meme scene, for stock footage and stills.
// node render_turntable.js <scene> <subject> <out_dir> [--w 1920] [--h 1080] [--frames 250] [--sub 4] [--t 1.0] [--elev 14] [--fit 1.15] [--only 0,63] [--hide name1,name2] [--center bbox|root]
// Opens ?layer=fg:<subject> (the subject over black, its own lights) and ?layer=mask:<subject> (its matte, at twice the size).
// The camera, and the subject's lights with it, orbit once over the frame range, so the clip loops without a seam.
// Writes fg_NNNN.png and mask2x_NNNN.png; compose_stock.py makes the studio clip, the alpha clip and the stills. Resumable.
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const argv = process.argv.slice(2), pos = [], o = { w: 1920, h: 1080, frames: 250, sub: 4, t: 1.0, elev: 14, fit: 1.15, base: 'http://127.0.0.1:8765/proj/memes/scenes' };
for (let i = 0; i < argv.length; i++) { if (argv[i].startsWith('--')) { const k = argv[i].slice(2); o[k] = argv[++i]; } else pos.push(argv[i]); }
const [scene, subject, out] = pos; for (const k of ['w', 'h', 'frames', 'sub', 't', 'elev', 'fit']) o[k] = +o[k];
fs.mkdirSync(out, { recursive: true });
const CH = '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
const SETUP = `([name, elev, fit]) => {
  const app = window.__app, S = app.scene, THREE = S.constructor === undefined ? null : null;
  const tag = 'fg:' + name, objs = [];
  for (const h of (window.__hide || [])) { const g = S.getObjectByName(h); if (g) g.traverse(o => { o.visible = false; }); app.after(() => { if (g) g.traverse(o => { o.visible = false; }); }); }
  const occ = []; S.traverse(o => { if (o.userData.occluder) occ.push(o); });   // the sea that cuts the whale in its panel: not wanted on a turntable
  const hideOcc = () => { for (const q of occ) q.visible = false; }; hideOcc(); app.after(hideOcc);
  S.traverse(o => { if ((o.isMesh || o.isPoints || o.isSprite) && o.userData.layer === tag && !o.userData.occluder) objs.push(o); });
  app.poseAt(window.__t0);
  let mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
  for (const o of objs) { if (!o.visible) continue; o.updateWorldMatrix(true, false); const g = o.geometry; if (!g) continue;
    let b; if (o.isInstancedMesh) { o.computeBoundingBox(); b = o.boundingBox; } else { if (!g.boundingBox) g.computeBoundingBox(); b = g.boundingBox; }
    if (!b || !isFinite(b.min.x)) continue;
    for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) {
      const v = new app.camera.position.constructor(x, y, z).applyMatrix4(o.matrixWorld);
      mn = [Math.min(mn[0], v.x), Math.min(mn[1], v.y), Math.min(mn[2], v.z)]; mx = [Math.max(mx[0], v.x), Math.max(mx[1], v.y), Math.max(mx[2], v.z)]; } }
  const c = [(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, (mn[2] + mx[2]) / 2];
  if (window.__center === 'root') { const roots = []; S.traverse(o => { if (o.userData.layer === tag && (!o.parent || o.parent.userData.layer !== tag)) roots.push(o); });
    const w = new app.camera.position.constructor(), acc = [0, 0]; for (const r of roots) { r.getWorldPosition(w); acc[0] += w.x; acc[1] += w.z; }
    if (roots.length) { c[0] = acc[0] / roots.length; c[2] = acc[1] / roots.length; } }
  const R = Math.hypot(mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]) / 2;
  const cam = app.camera, vf = cam.fov * Math.PI / 180, hf = 2 * Math.atan(Math.tan(vf / 2) * cam.aspect);
  const dist = R * fit / Math.sin(Math.min(vf, hf) / 2);
  // start the orbit from the scene's own camera direction, so frame 0 is the view the subject was designed for
  const p0 = cam.position, a0 = Math.atan2(p0.x - c[0], p0.z - c[2]), el = elev * Math.PI / 180;
  const lights = []; S.traverse(o => { if (o.isLight && o.visible !== false) lights.push({ o, p: o.position.clone(), tp: o.target ? o.target.position.clone() : null }); });
  const rot = (p, ang) => { const x = p.x - c[0], z = p.z - c[2], cs = Math.cos(ang), sn = Math.sin(ang); p.x = c[0] + x * cs + z * sn; p.z = c[2] - x * sn + z * cs; };
  app.rig = null; window.__orbit = 0;
  app.after(() => { const ang = window.__orbit;
    cam.position.set(c[0] + Math.sin(a0 + ang) * Math.cos(el) * dist, c[1] + Math.sin(el) * dist, c[2] + Math.cos(a0 + ang) * Math.cos(el) * dist);
    cam.up.set(0, 1, 0); cam.lookAt(c[0], c[1], c[2]); cam.near = Math.max(0.01, dist - R * 3); cam.far = dist + R * 4; cam.updateProjectionMatrix();
    for (const L of lights) { if (L.o.isHemisphereLight || L.o.isAmbientLight) continue; L.o.position.copy(L.p); rot(L.o.position, ang);
      if (L.tp) { L.o.target.position.copy(L.tp); rot(L.o.target.position, ang); L.o.target.updateMatrixWorld(); } } });
  return { objects: objs.length, center: c, radius: R, dist };
}`;
async function openPage(b, layer, scale, sub) {  // scale: the mask is rendered larger and scaled down for clean edges
  const pg = await b.newPage({ viewport: { width: o.w * scale, height: o.h * scale } }); const errs = [];
  pg.on('pageerror', e => errs.push(String(e)));
  await pg.goto(`${o.base}/${scene}.html?layer=${layer}&sub=${sub}`);
  await pg.waitForFunction('window.__app !== undefined && window.__ready === true', null, { timeout: 900000 });
  await pg.evaluate(`window.__t0 = ${o.t}; window.__hide = ${JSON.stringify(o.hide ? String(o.hide).split(',') : [])}; window.__center = ${JSON.stringify(o.center || 'bbox')}`);
  const info = await pg.evaluate(`(${SETUP})(${JSON.stringify([subject, o.elev, o.fit])})`);
  console.log(layer, JSON.stringify(info), 'errors:', errs.slice(0, 3));
  return pg;
}
async function grab(pg, i) {
  const url = await pg.evaluate(async ([t, ang]) => { window.__orbit = ang; await window.__seek(t); return window.__app.renderer.domElement.toDataURL('image/png'); }, [o.t, 2 * Math.PI * i / o.frames]);
  return Buffer.from(url.split(',')[1], 'base64');
}
(async () => {
  const frames = o.only ? String(o.only).split(',').map(Number) : Array.from({ length: o.frames - (+o.start || 0) }, (_, k) => k + (+o.start || 0));
  const b = await chromium.launch({ executablePath: CH, headless: true, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const ms = +(o.maskscale || 2), fg = await openPage(b, `fg:${subject}`, 1, o.sub), mk = await openPage(b, `mask:${subject}`, ms, 1);
  for (const i of frames) {
    const n = String(i).padStart(4, '0'), f1 = path.join(out, `fg_${n}.png`), f2 = path.join(out, `mask_${n}.png`);
    if (fs.existsSync(f1) && fs.existsSync(f2)) continue;
    const t0 = Date.now(); fs.writeFileSync(f1, await grab(fg, i)); fs.writeFileSync(f2, await grab(mk, i));
    console.log(`frame ${i} ${((Date.now() - t0) / 1000).toFixed(1)}s`);
  }
  await b.close();
})();
