#!/usr/bin/env node
// Export one subject of a meme scene as a GLB, for path-traced rendering in Blender (render_blender.py).
// node export_subject.js <scene> <subject> <out.glb> [--hide name1,name2] [--t 1.0]
// Opens ?layer=fg:<subject> (everything else hidden), drops the scene's occluders and any --hide groups, and exports the
// subject's top-level groups with their materials (PBR, clearcoat, sheen, iridescence), textures and instancing.
const { chromium } = require('playwright'); const fs = require('fs');
const argv = process.argv.slice(2), pos = [], o = { t: 1.0, base: 'http://127.0.0.1:8765/proj/memes/scenes' };
for (let i = 0; i < argv.length; i++) { if (argv[i].startsWith('--')) o[argv[i].slice(2)] = argv[++i]; else pos.push(argv[i]); }
const [scene, subject, out] = pos;
const CH = '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
(async () => {
  const b = await chromium.launch({ executablePath: CH, headless: true, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const pg = await b.newPage({ viewport: { width: 640, height: 360 } }); const errs = []; pg.on('pageerror', e => errs.push(String(e)));
  await pg.goto(`${o.base}/${scene}.html?layer=fg:${subject}`);
  await pg.waitForFunction('window.__app !== undefined && window.__ready === true', null, { timeout: 900000 });
  const res = await pg.evaluate(async ([name, t, hide]) => {
    const { GLTFExporter } = await import('three/addons/exporters/GLTFExporter.js');
    const app = window.__app, S = app.scene, tag = 'fg:' + name; app.poseAt(t);
    S.traverse(x => { if (x.userData.occluder) x.visible = false; });
    for (const h of hide) { const g = S.getObjectByName(h); if (g) g.traverse(x => { x.visible = false; }); }
    const roots = []; S.traverse(x => { if (x.userData.layer === tag && (!x.parent || x.parent.userData.layer !== tag)) roots.push(x); });
    // glTF colour factors must be 0..1
    const cols = []; S.traverse(x => { const ms = x.material ? [].concat(x.material) : []; for (const m of ms) if (m.color && Math.max(m.color.r, m.color.g, m.color.b) > 1) { cols.push([m, m.color.clone()]); const k = Math.max(m.color.r, m.color.g, m.color.b); m.color.multiplyScalar(1 / k); } });
    const glb = await new GLTFExporter().parseAsync(roots, { binary: true, onlyVisible: true, maxTextureSize: 2048 });
    for (const [m, c] of cols) m.color.copy(c);
    let s = ''; const u8 = new Uint8Array(glb); for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
    return { roots: roots.map(r => r.name || r.type), b64: btoa(s) };
  }, [subject, +o.t, o.hide ? String(o.hide).split(',') : []]);
  fs.writeFileSync(out, Buffer.from(res.b64, 'base64'));
  console.log('exported', out, 'roots', res.roots.length, (fs.statSync(out).size / 1e6).toFixed(1) + ' MB', 'errors:', errs.slice(0, 3));
  await b.close();
})();
