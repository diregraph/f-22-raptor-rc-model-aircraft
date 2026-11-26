// 60% aircraft concept: scaled skin and skeleton, bought parts at real size.
import * as THREE from '../vendor/three.module.min.js';
import { OrbitControls } from '../vendor/OrbitControls.js';
import { RoomEnvironment } from '../vendor/RoomEnvironment.js';
import { STLLoader } from '../vendor/STLLoader.js';
const M = await (await fetch('cad/mini/mini.json')).json();
let MS = null; try { MS = await (await fetch('analysis/mini_score.json')).json(); } catch { }
const SC = await (await fetch('analysis/scale.json')).json(), row = SC.rows.find(r => Math.abs(r.scale - M.scale) < 1e-6);
const $ = (id) => document.getElementById(id);
$('tiles').innerHTML = [['Weight (scale study)', `${row.mass} g`, 'target 600–800 g'], ['Span', `${row.span_mm} mm`, `length ${row.length_mm} mm`], ['Stall', `${row.stall} m/s`, 'limit 12 m/s'],
  ['Battery', '4S 850 mAh', `${row.battery_g} g, belly ${M.drop_mm} mm deeper`]].map(([h, v, s]) => `<div class="tile"><span>${h}</span><b>${v}</b><span>${s}</span></div>`).join('');
const view = $('view'), renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); view.appendChild(renderer.domElement); renderer.toneMapping = THREE.ACESFilmicToneMapping;
const scene = new THREE.Scene(); scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
const camera = new THREE.PerspectiveCamera(30, 1, 5, 10000); camera.position.set(430, 290, 540);
const controls = new OrbitControls(camera, renderer.domElement); controls.target.set(0, -5, 0); controls.enableDamping = true;
const mat = (c, op) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.5, metalness: 0.1, transparent: op != null, opacity: op ?? 1, depthWrite: op == null, side: op != null ? THREE.DoubleSide : THREE.FrontSide });
const groups = {}, grp = (k) => (groups[k] ||= (scene.add(new THREE.Group()), scene.children.at(-1)));
const L = new STLLoader();
for (const k of Object.keys(M.parts)) { if (k === 'body' || k === 'nose') continue; const r = await fetch(`cad/mini/${k}.stl`); if (!r.ok) continue; const g = L.parse(await r.arrayBuffer());
  const wing = /^(wing|stab|fin)/.test(k); grp(wing ? 'wings' : 'skin').add(new THREE.Mesh(g, wing ? mat(0x6f8fb4) : mat(k === 'skin_hatch' ? 0x7a9cc6 : 0x5b7da8, k === 'canopy' ? 0.25 : 0.3))); }
const V = (p) => new THREE.Vector3(...p);
function rod(p, q, r, m, g) { const a = V(p), b = V(q), mesh = new THREE.Mesh(new THREE.CylinderGeometry(r, r, a.distanceTo(b), 16), m);
  mesh.position.copy(a).add(b).multiplyScalar(0.5); mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize()); g.add(mesh); }
const AL = mat(0xc9d3dd); for (const t of M.tubes) rod(t.p, t.q, t.d / 2, AL, grp('tubes'));
const cols = [0x3fbf8a, 0xe8742c, 0xe8742c, 0xb07ad6, 0xb07ad6, 0xe8742c];
Object.values(M.bought).forEach(([x, y, z, l, h, w], i) => { const b = new THREE.Mesh(new THREE.BoxGeometry(l, h, w), mat(cols[i])); b.position.set(x, y, z); grp('bays').add(b); });
for (const [x, y, z, d, h] of Object.values(M.motors)) { const m = new THREE.Mesh(new THREE.CylinderGeometry(d / 2, d / 2, h, 20), mat(0x333a44)); m.position.set(x, y, z); grp('props').add(m); }
const ring = (c, r, axis) => { const t = new THREE.Mesh(new THREE.TorusGeometry(r, 1.5, 8, 40), mat(0x8899aa)); if (axis === 'y') t.rotation.x = Math.PI / 2; else t.rotation.y = Math.PI / 2; t.position.set(...c); grp('props').add(t); };
ring(M.fans.lift.c, M.fans.lift.r, 'y'); ring(M.fans.main.c, M.fans.main.r, 'x'); M.fans.roll.forEach(f => ring(f.c, f.r, 'y'));
const labels = { skin: 'Skin', wings: 'Wings and tail', props: 'Fans', bays: 'Bought parts' };
$('toggles').innerHTML = Object.entries(labels).map(([k, l]) => `<button class="btn on" data-k="${k}">${l}</button>`).join('');
$('toggles').onclick = (e) => { const k = e.target.dataset.k; if (!k) return; groups[k].visible = !groups[k].visible; e.target.classList.toggle('on', groups[k].visible); };
const qs = new URLSearchParams(location.search); for (const k of (qs.get('hide') || '').split(',')) if (groups[k]) groups[k].visible = false;
if (qs.get('cam') === 'side') camera.position.set(0, 60, 800);
function size() { renderer.setSize(view.clientWidth, view.clientHeight, false); camera.aspect = view.clientWidth / view.clientHeight; camera.updateProjectionMatrix(); }
addEventListener('resize', size); size(); (function loop() { controls.update(); renderer.render(scene, camera); requestAnimationFrame(loop); })();
document.body.dataset.ready = '1';
const pct = (v) => `${(v * 100).toFixed(0)}%`;
$('app').classList.remove('mute');
$('app').innerHTML = `<h2>What this shows</h2><p>Today's shape at ${M.scale * 100}% size, with the belly dropped ${M.drop_mm} mm under the battery so a 4S 850 mAh pack fits. The skeleton is scaled with it. Bought parts are drawn at their real size, so if something does not fit, you see it.</p>
<div class="card scroll"><table><tr><th>Bought part</th><th class="n">Inside the skin</th></tr>${Object.entries(M.fit).map(([k, v]) => `<tr><td>${k}</td><td class="n">${pct(v)}</td></tr>`).join('')}</table>
<p class="mute">The camera sits in the canopy, which is a separate part, so its share inside the body is lower on purpose.</p></div>
<div class="card scroll"><table><tr><th>Group</th><th class="n">Mass at ${M.scale * 100}%</th></tr>${Object.entries(row.groups).map(([k, v]) => `<tr><td>${k}</td><td class="n">${v} g</td></tr>`).join('')}<tr><td><b>Total</b></td><td class="n"><b>${row.mass} g</b></td></tr></table></div>
<h2>Balance and hover</h2>${MS ? `<div class="card scroll"><table><tr><th></th><th class="n">60% aircraft</th><th class="n">Target</th></tr>
<tr><td>Stability margin</td><td class="n">+${MS.margin}%</td><td class="n">+5 to +12%</td></tr><tr><td>Hardest-working hover fan</td><td class="n">${(MS.hover_worst * 100).toFixed(1)}%</td><td class="n">≤ 60%</td></tr>
<tr><td>Battery position</td><td class="n">x = ${MS.battery_x} mm</td><td class="n">aft limit</td></tr><tr><td>Hover time</td><td class="n">${MS.hover_min} min</td><td class="n">≥ 3 min</td></tr></table></div>` : ''}
<h2>Skin</h2><div class="card"><p>Body ${M.parts.skin_body.mass_g} g, hatch ${M.parts.skin_hatch.mass_g} g, nose ${M.parts.skin_nose.mass_g} g as a single 0.9 mm wall, before ribs and crash zones. That matches the scale study's estimate for bare skin (about 58 g).</p></div>`;
