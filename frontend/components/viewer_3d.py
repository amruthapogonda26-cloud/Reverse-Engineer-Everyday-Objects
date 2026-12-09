"""Dynamic Procedural 3D Assembly Viewer using st.components.v1.html + Three.js."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any, Callable

import streamlit as st
import streamlit.components.v1 as st_components

from data.mock_objects import ComponentItem, ModelAssetConfig, ObjectAnalysis

_CSS_PATH = Path(__file__).resolve().parent / "studio" / "viewer.css"


def _load_studio_css() -> str:
    if _CSS_PATH.is_file():
        return _CSS_PATH.read_text(encoding="utf-8")
    return ""


def _build_dynamic_viewer_html(
    object_name: str,
    parts: list[dict[str, Any]],
    selected_part_id: str,
    badge_text: str,
) -> str:
    css_text = _load_studio_css()
    parts_json = json.dumps(parts)
    selected_json = json.dumps(selected_part_id)
    badge_escaped = html.escape(badge_text)
    obj_escaped = html.escape(object_name)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  html, body {{ margin: 0; padding: 0; background: transparent; overflow: hidden; }}
  {css_text}
  .dt-studio {{ height: 505px; }}
  .dt-minicard-meta {{ font-size: 10.5px; color: #94a3b8; margin-top: 5px; line-height: 1.35; }}
</style>
</head>
<body>
<div class="dt-studio">
  <div class="dt-topbar">
    <div class="dt-badge">
      <span class="dt-dot"></span>
      <span id="dt-badge-text">{badge_escaped} &mdash; {obj_escaped}</span>
    </div>
    <div class="dt-toolbar">
      <button type="button" class="dt-tool-btn active" id="dt-btn-labels" title="Toggle 3D part labels">Labels</button>
      <button type="button" class="dt-tool-btn" id="dt-btn-xray" title="Make VISIBLE IN PHOTO shells semi-transparent">X-Ray</button>
      <button type="button" class="dt-tool-btn" id="dt-btn-isolate" title="Isolate selected part">Isolate</button>
      <button type="button" class="dt-tool-btn active" id="dt-btn-spin" title="Toggle 360° auto-spin">Spin</button>
      <button type="button" class="dt-tool-btn" id="dt-btn-reset" title="Reset camera & explode">Reset</button>
    </div>
  </div>

  <div class="dt-viewport" id="dt-viewport">
    <div class="dt-loading" id="dt-loading">
      <div class="dt-spinner"></div>
      <div>Building dynamic 3D assembly for {obj_escaped}...</div>
    </div>

    <canvas class="dt-canvas" id="dt-canvas"></canvas>
    <svg class="dt-leaders" id="dt-leaders" xmlns="http://www.w3.org/2000/svg"></svg>
    <div class="dt-pins" id="dt-pins"></div>

    <div class="dt-minicard hidden" id="dt-minicard">
      <div class="dt-minicard-top">
        <span class="dt-minicard-vis" id="dt-mc-vis">VISIBLE IN PHOTO</span>
        <button type="button" class="dt-minicard-close" id="dt-mc-close" title="Clear selection">&times;</button>
      </div>
      <div class="dt-minicard-title" id="dt-mc-title">Part Name</div>
      <div class="dt-minicard-desc" id="dt-mc-desc">Part description appears here.</div>
      <div class="dt-minicard-meta" id="dt-mc-meta"></div>
    </div>
  </div>

  <div class="dt-bottombar">
    <span class="dt-hint" id="dt-status-hint">Drag: 360&deg; rotate &bull; Scroll: zoom &bull; Right-drag: pan &bull; Click mesh or label</span>
    <div class="dt-explode-wrap">
      <label for="dt-explode-range" class="dt-explode-label">Explode</label>
      <input id="dt-explode-range" type="range" min="0" max="100" value="0" class="dt-slider" />
      <span id="dt-explode-val" class="dt-explode-val">0%</span>
    </div>
  </div>
</div>

<script type="module">
const PARTS_DATA = {parts_json};
const INITIAL_SELECTED_ID = {selected_json};

function escapeHtml(str) {{
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}}

function isHiddenPart(part) {{
  const vis = String(part?.visibility || "").toUpperCase();
  return vis.includes("HIDDEN") || vis.includes("INFERRED");
}}

function safeVec3(arr, fallback) {{
  if (Array.isArray(arr) && arr.length >= 3) {{
    return [Number(arr[0]) || 0, Number(arr[1]) || 0, Number(arr[2]) || 0];
  }}
  return fallback;
}}

async function loadThreeModules() {{
  try {{
    const [THREE, ctrl] = await Promise.all([
      import("https://esm.sh/three@0.170.0"),
      import("https://esm.sh/three@0.170.0/examples/jsm/controls/OrbitControls.js"),
    ]);
    return {{ THREE, OrbitControls: ctrl.OrbitControls }};
  }} catch (err1) {{
    const [THREE, ctrl] = await Promise.all([
      import("https://cdn.jsdelivr.net/npm/three@0.170.0/+esm"),
      import("https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/controls/OrbitControls.js/+esm"),
    ]);
    return {{ THREE, OrbitControls: ctrl.OrbitControls }};
  }}
}}

function createPartGeometry(THREE, part) {{
  const [wRaw, hRaw, dRaw] = safeVec3(part.size, [0.8, 0.5, 0.8]);
  const w = Math.max(0.18, Math.min(3.2, wRaw));
  const h = Math.max(0.18, Math.min(3.2, hRaw));
  const d = Math.max(0.18, Math.min(3.2, dRaw));
  const shape = String(part.shape || "box").toLowerCase();

  if (shape === "cylinder") {{
    const radius = Math.max(0.12, Math.min(w, d) * 0.5);
    return new THREE.CylinderGeometry(radius, radius, h, 28);
  }}
  if (shape === "sphere") {{
    const geom = new THREE.SphereGeometry(0.5, 24, 18);
    geom.scale(w, h, d);
    return geom;
  }}
  if (shape === "torus") {{
    const majorR = Math.max(0.18, Math.max(w, d) * 0.36);
    const tubeR = Math.max(0.05, Math.min(w, h, d) * 0.16);
    const geom = new THREE.TorusGeometry(majorR, tubeR, 16, 36);
    geom.rotateX(Math.PI / 2);
    return geom;
  }}
  if (shape === "cone") {{
    const radius = Math.max(0.12, Math.min(w, d) * 0.5);
    return new THREE.ConeGeometry(radius, h, 24);
  }}
  return new THREE.BoxGeometry(w, h, d);
}}

const state = {{
  showLabels: true,
  xray: false,
  isolate: false,
  autoSpin: true,
  targetExplode: 0,
  currentExplode: 0,
  selectedPartId: INITIAL_SELECTED_ID || (PARTS_DATA[0]?.id || ""),
  isOfflineFallback: false,
  partGroups: [],
  pinEls: [],
  viewportEl: document.getElementById("dt-viewport"),
  canvas: document.getElementById("dt-canvas"),
  leadersEl: document.getElementById("dt-leaders"),
  pinsEl: document.getElementById("dt-pins"),
  loadingEl: document.getElementById("dt-loading"),
  hintEl: document.getElementById("dt-status-hint"),
  mcEl: document.getElementById("dt-minicard"),
  mcVis: document.getElementById("dt-mc-vis"),
  mcTitle: document.getElementById("dt-mc-title"),
  mcDesc: document.getElementById("dt-mc-desc"),
  mcMeta: document.getElementById("dt-mc-meta"),
  btnLabels: document.getElementById("dt-btn-labels"),
  btnXray: document.getElementById("dt-btn-xray"),
  btnIsolate: document.getElementById("dt-btn-isolate"),
  btnSpin: document.getElementById("dt-btn-spin"),
  btnReset: document.getElementById("dt-btn-reset"),
  explodeSlider: document.getElementById("dt-explode-range"),
  explodeValEl: document.getElementById("dt-explode-val"),
  mcClose: document.getElementById("dt-mc-close"),
}};

function updateMiniCard() {{
  const part = PARTS_DATA.find((p) => p.id === state.selectedPartId);
  if (!part) {{
    state.mcEl.classList.add("hidden");
    return;
  }}
  state.mcEl.classList.remove("hidden");
  const hidden = isHiddenPart(part);
  state.mcVis.textContent = hidden ? "HIDDEN INSIDE" : "VISIBLE IN PHOTO";
  state.mcVis.classList.toggle("inferred", hidden);
  state.mcTitle.textContent = part.name || part.id;
  state.mcDesc.textContent = part.description || part.function || "";
  const confPct = typeof part.confidence === "number" ? Math.round(part.confidence * 100) + "%" : "";
  state.mcMeta.textContent = [
    part.material ? `Material: ${{part.material}}` : "",
    confPct ? `Confidence: ${{confPct}}` : "",
  ].filter(Boolean).join(" • ");
}}

function buildPinDom() {{
  state.pinsEl.innerHTML = "";
  state.pinEls = [];
  for (const part of PARTS_DATA) {{
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "dt-pin";
    if (isHiddenPart(part)) btn.classList.add("inferred");
    if (part.id === state.selectedPartId) btn.classList.add("selected");
    btn.innerHTML = `<span class="dt-pin-ring"></span><span>${{escapeHtml(part.name)}}</span>`;
    btn.title = part.description || part.function || part.name;
    btn.addEventListener("click", (e) => {{
      e.stopPropagation();
      selectPart(part.id);
    }});
    state.pinsEl.appendChild(btn);
    state.pinEls.push({{ part, el: btn }});
  }}
}}

function applyMaterialModes() {{
  for (const group of state.partGroups) {{
    const partId = group.userData.partId;
    const isOuter = group.userData.isOuterShell;
    const isSelected = Boolean(state.selectedPartId && partId === state.selectedPartId);

    group.traverse((obj) => {{
      if (obj.isMesh && obj.material) {{
        const m = obj.material;
        if (state.isolate && state.selectedPartId && !isSelected) {{
          m.transparent = true;
          m.opacity = 0.08;
          m.depthWrite = false;
        }} else if (state.xray && isOuter && !isSelected) {{
          m.transparent = true;
          m.opacity = 0.22;
          m.depthWrite = false;
        }} else {{
          m.transparent = false;
          m.opacity = 1.0;
          m.depthWrite = true;
        }}
        if (m.emissive) {{
          if (isSelected) {{
            m.emissive.setHex(0x00d8ff);
            m.emissiveIntensity = 0.48;
          }} else {{
            m.emissive.setHex(0x000000);
            m.emissiveIntensity = 0.0;
          }}
        }}
        m.needsUpdate = true;
      }} else if (obj.isLineSegments && obj.material) {{
        if (state.isolate && state.selectedPartId && !isSelected) {{
          obj.material.opacity = 0.05;
        }} else if (isSelected) {{
          obj.material.color.setHex(0x38bdf8);
          obj.material.opacity = 0.92;
        }} else if (state.xray && isOuter) {{
          obj.material.color.setHex(0x7dd3fc);
          obj.material.opacity = 0.55;
        }} else {{
          obj.material.color.setHex(0xe2e8f0);
          obj.material.opacity = 0.26;
        }}
      }}
    }});
  }}
}}

function selectPart(partId) {{
  state.selectedPartId = partId || "";
  for (const item of state.pinEls) {{
    item.el.classList.toggle("selected", item.part.id === state.selectedPartId);
  }}
  updateMiniCard();
  if (state.isOfflineFallback && state.drawOffline) {{
    state.drawOffline();
  }} else {{
    applyMaterialModes();
  }}
}}

function startOfflineStudio() {{
  state.isOfflineFallback = true;
  state.loadingEl.classList.add("hidden");
  state.hintEl.textContent = "Canvas 3D Preview • Drag: spin • Scroll: zoom • Click labels";
  const canvas = state.canvas;
  const ctx = canvas.getContext("2d");

  let rx = 0.42;
  let ry = 0.62;
  let zoom = 1.0;
  let dragging = false;
  let lastX = 0;
  let lastY = 0;

  function draw() {{
    const w = state.viewportEl.clientWidth || 540;
    const h = state.viewportEl.clientHeight || 360;
    if (canvas.width !== w || canvas.height !== h) {{
      canvas.width = w;
      canvas.height = h;
    }}
    ctx.clearRect(0, 0, w, h);

    const cx = w / 2;
    const cy = h / 2;
    const fov = Math.min(w, h) * 0.24 * zoom;
    const cosY = Math.cos(ry), sinY = Math.sin(ry);
    const cosX = Math.cos(rx), sinX = Math.sin(rx);
    const t = state.targetExplode || 0;

    const projected = [];
    for (const part of PARTS_DATA) {{
      const isSel = part.id === state.selectedPartId;
      if (state.isolate && state.selectedPartId && !isSel) continue;
      const base = safeVec3(part.base_position, [0, 0, 0]);
      const exp = safeVec3(part.explode_vector, [0, 0.8, 0]);
      const sz = safeVec3(part.size, [0.8, 0.5, 0.8]);

      const proj = ([vx, vy, vz]) => {{
        const x1 = vx * cosY - vz * sinY;
        const z1 = vx * sinY + vz * cosY;
        const y2 = vy * cosX - z1 * sinX;
        const z2 = vy * sinX + z1 * cosX;
        const p = 4.2 / Math.max(0.8, 4.2 - z2);
        return [cx + x1 * fov * p, cy - y2 * fov * p, z2];
      }};

      const [bx, by, bz] = [base[0] + exp[0] * t, base[1] + exp[1] * t, base[2] + exp[2] * t];
      const [sx, sy, szDepth] = proj([bx, by, bz]);
      const [ox, oy] = proj(base);
      projected.push({{ part, sx, sy, szDepth, ox, oy, size: sz, isSel }});
    }}

    projected.sort((a, b) => a.szDepth - b.szDepth);

    for (const item of projected) {{
      const {{ part, sx, sy, ox, oy, size, isSel }} = item;
      const isOuter = !isHiddenPart(part);
      const alpha = state.xray && isOuter && !isSel ? 0.22 : 0.86;
      const bw = Math.max(22, size[0] * fov * 0.68);
      const bh = Math.max(18, size[1] * fov * 0.68);

      if (t > 0.03) {{
        ctx.strokeStyle = "rgba(56, 189, 248, 0.35)";
        ctx.setLineDash([4, 4]);
        ctx.beginPath();
        ctx.moveTo(ox, oy);
        ctx.lineTo(sx, sy);
        ctx.stroke();
        ctx.setLineDash([]);
      }}

      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.fillStyle = part.color || "#64748b";
      ctx.strokeStyle = isSel ? "#38bdf8" : "#e2e8f0";
      ctx.lineWidth = isSel ? 2.5 : 1.0;

      if (part.shape === "sphere" || part.shape === "cylinder" || part.shape === "torus") {{
        ctx.beginPath();
        ctx.ellipse(sx, sy, bw / 2, bh / 2, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      }} else {{
        ctx.beginPath();
        ctx.roundRect(sx - bw / 2, sy - bh / 2, bw, bh, 5);
        ctx.fill();
        ctx.stroke();
      }}
      ctx.restore();
    }}

    state.leadersEl.innerHTML = "";
    if (state.showLabels) {{
      const pad = 16;
      const svgLines = [];
      for (const pe of state.pinEls) {{
        const match = projected.find((it) => it.part.id === pe.part.id);
        if (!match) {{
          pe.el.style.display = "none";
          continue;
        }}
        pe.el.style.display = "inline-flex";
        const hw = Math.max(46, (pe.el.offsetWidth || 110) / 2);
        const hh = Math.max(11, (pe.el.offsetHeight || 22) / 2);
        const px = Math.max(pad + hw, Math.min(w - pad - hw, match.sx + (match.sx >= cx ? 44 : -44)));
        const py = Math.max(pad + hh, Math.min(h - pad - hh, match.sy - 20));
        pe.el.style.left = `${{px}}px`;
        pe.el.style.top = `${{py}}px`;
        svgLines.push(
          `<line x1="${{match.sx.toFixed(1)}}" y1="${{match.sy.toFixed(1)}}" x2="${{px.toFixed(1)}}" y2="${{py.toFixed(1)}}" stroke="rgba(125,211,252,0.55)" stroke-width="1.2"/>` +
          `<circle cx="${{match.sx.toFixed(1)}}" cy="${{match.sy.toFixed(1)}}" r="3" fill="#38bdf8"/>`
        );
      }}
      state.leadersEl.innerHTML = svgLines.join("");
    }} else {{
      for (const pe of state.pinEls) pe.el.style.display = "none";
    }}
  }}

  state.drawOffline = draw;
  state.resetOffline = () => {{ rx = 0.42; ry = 0.62; zoom = 1.0; draw(); }};

  canvas.addEventListener("pointerdown", (e) => {{ dragging = true; lastX = e.clientX; lastY = e.clientY; }});
  window.addEventListener("pointermove", (e) => {{
    if (!dragging) return;
    ry += (e.clientX - lastX) * 0.01;
    rx += (e.clientY - lastY) * 0.01;
    lastX = e.clientX;
    lastY = e.clientY;
    draw();
  }});
  window.addEventListener("pointerup", () => {{ dragging = false; }});
  canvas.addEventListener("wheel", (e) => {{
    e.preventDefault();
    zoom = Math.max(0.45, Math.min(2.6, zoom * (e.deltaY < 0 ? 1.08 : 0.92)));
    draw();
  }}, {{ passive: false }});

  function tick() {{
    if (state.autoSpin && !dragging) {{
      ry += 0.004;
      draw();
    }}
    requestAnimationFrame(tick);
  }}
  draw();
  tick();
}}

async function initThreeStudio() {{
  try {{
    const {{ THREE, OrbitControls }} = await loadThreeModules();
    const width = state.viewportEl.clientWidth || 540;
    const height = state.viewportEl.clientHeight || 360;

    const renderer = new THREE.WebGLRenderer({{ canvas: state.canvas, antialias: true, alpha: true }});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height, false);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, width / height, 0.05, 100);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.enablePan = true;
    controls.autoRotate = state.autoSpin;
    controls.autoRotateSpeed = 1.1;

    scene.add(new THREE.AmbientLight(0xdbeafe, 0.90));
    scene.add(new THREE.HemisphereLight(0xe0f2fe, 0x0f172a, 1.0));
    const keyLight = new THREE.DirectionalLight(0xffffff, 1.85);
    keyLight.position.set(4.5, 6.5, 5.2);
    scene.add(keyLight);
    const rimLight = new THREE.DirectionalLight(0x38bdf8, 1.05);
    rimLight.position.set(-4.5, 2.2, -4.0);
    scene.add(rimLight);
    const fillLight = new THREE.DirectionalLight(0xa78bfa, 0.55);
    fillLight.position.set(0, -3.5, 3.0);
    scene.add(fillLight);

    // Dynamically construct THREE.Group from injected PARTS_DATA (zero hardcoded fan meshes)
    const assemblyGroup = new THREE.Group();
    const guidesGroup = new THREE.Group();
    const guideMat = new THREE.LineDashedMaterial({{
      color: 0x38bdf8,
      dashSize: 0.08,
      gapSize: 0.06,
      transparent: true,
      opacity: 0.45,
    }});

    state.partGroups = [];
    for (const part of PARTS_DATA) {{
      const partGroup = new THREE.Group();
      const baseArr = safeVec3(part.base_position, [0, 0, 0]);
      const expArr = safeVec3(part.explode_vector, [0, 0.8, 0]);
      const baseVec = new THREE.Vector3(baseArr[0], baseArr[1], baseArr[2]);
      const expVec = new THREE.Vector3(expArr[0], expArr[1], expArr[2]);

      const geom = createPartGeometry(THREE, part);
      const mat = new THREE.MeshStandardMaterial({{
        color: part.color || "#64748b",
        metalness: 0.34,
        roughness: 0.42,
      }});
      const mesh = new THREE.Mesh(geom, mat);
      mesh.userData = {{ partId: part.id }};

      const edges = new THREE.EdgesGeometry(geom, 22);
      const edgeMat = new THREE.LineBasicMaterial({{
        color: 0xe2e8f0,
        transparent: true,
        opacity: 0.26,
      }});
      const wireframe = new THREE.LineSegments(edges, edgeMat);
      mesh.add(wireframe);

      partGroup.add(mesh);
      partGroup.position.copy(baseVec);
      partGroup.userData = {{
        partId: part.id,
        isOuterShell: !isHiddenPart(part),
        basePos: baseVec.clone(),
        explodeVec: expVec.clone(),
        anchorLocal: new THREE.Vector3(0, 0, 0),
      }};

      assemblyGroup.add(partGroup);
      state.partGroups.push(partGroup);

      const lineGeom = new THREE.BufferGeometry().setFromPoints([
        baseVec.clone(),
        baseVec.clone(),
      ]);
      const guideLine = new THREE.Line(lineGeom, guideMat);
      guideLine.userData = {{ partGroup, baseVec: baseVec.clone() }};
      guidesGroup.add(guideLine);
    }}

    // Center & auto-frame camera around the dynamic assembly
    const box = new THREE.Box3().setFromObject(assemblyGroup);
    const boxSize = new THREE.Vector3();
    const boxCenter = new THREE.Vector3();
    box.getSize(boxSize);
    box.getCenter(boxCenter);
    const maxDim = Math.max(boxSize.x, boxSize.y, boxSize.z) || 1.5;
    const normScale = 2.4 / maxDim;
    assemblyGroup.scale.setScalar(normScale);
    assemblyGroup.position.set(-boxCenter.x * normScale, -boxCenter.y * normScale, -boxCenter.z * normScale);
    guidesGroup.scale.setScalar(normScale);
    guidesGroup.position.copy(assemblyGroup.position);
    assemblyGroup.updateMatrixWorld(true);

    const normBox = new THREE.Box3().setFromObject(assemblyGroup);
    const grid = new THREE.GridHelper(6.5, 18, 0x334155, 0x162033);
    grid.position.y = normBox.min.y - 0.18;
    scene.add(grid);
    scene.add(assemblyGroup);
    scene.add(guidesGroup);

    const normSize = new THREE.Vector3();
    normBox.getSize(normSize);
    const fitDim = Math.max(normSize.x, normSize.y, normSize.z) || 2.2;
    const fovRad = (camera.fov * Math.PI) / 180;
    const dist = (fitDim / (2 * Math.tan(fovRad / 2))) * 1.9;
    const defaultCamPos = new THREE.Vector3(dist * 0.72, dist * 0.42, dist * 0.85);
    camera.position.copy(defaultCamPos);
    controls.target.set(0, 0, 0);
    controls.minDistance = dist * 0.4;
    controls.maxDistance = dist * 3.2;
    controls.update();

    state.camera = camera;
    state.controls = controls;
    state.defaultCamPos = defaultCamPos;

    // 3D raycast click on mesh -> highlight & show detail card
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let downPt = {{ x: 0, y: 0 }};
    renderer.domElement.addEventListener("pointerdown", (e) => {{
      downPt = {{ x: e.clientX, y: e.clientY }};
    }});
    renderer.domElement.addEventListener("pointerup", (e) => {{
      if (Math.hypot(e.clientX - downPt.x, e.clientY - downPt.y) > 5) return;
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(assemblyGroup.children, true);
      const meshHit = hits.find((h) => h.object && h.object.isMesh && h.object.material.opacity > 0.12);
      if (meshHit && meshHit.object.userData.partId) {{
        selectPart(meshHit.object.userData.partId);
      }}
    }});

    const ro = new ResizeObserver(() => {{
      const w = state.viewportEl.clientWidth || 540;
      const h = state.viewportEl.clientHeight || 360;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h, false);
    }});
    ro.observe(state.viewportEl);

    function updateOverlayPins() {{
      if (!state.showLabels) {{
        state.leadersEl.innerHTML = "";
        for (const pe of state.pinEls) pe.el.style.display = "none";
        return;
      }}
      const w = state.viewportEl.clientWidth || 540;
      const h = state.viewportEl.clientHeight || 360;
      const pad = 16;
      const pinById = new Map(state.pinEls.map((pe) => [pe.part.id, pe]));
      const leftCol = [];
      const rightCol = [];

      for (const pg of state.partGroups) {{
        const pe = pinById.get(pg.userData.partId);
        if (!pe) continue;
        const isSel = pe.part.id === state.selectedPartId;
        if (state.isolate && state.selectedPartId && !isSel) {{
          pe.el.style.display = "none";
          continue;
        }}
        const worldAnchor = pg.userData.anchorLocal.clone();
        pg.localToWorld(worldAnchor);
        const ndc = worldAnchor.clone().project(camera);
        if (ndc.z > 1 || ndc.z < -1) {{
          pe.el.style.display = "none";
          continue;
        }}
        const ax = (ndc.x * 0.5 + 0.5) * w;
        const ay = (-ndc.y * 0.5 + 0.5) * h;
        pe.el.style.display = "inline-flex";
        const halfW = Math.max(46, (pe.el.offsetWidth || 110) / 2);
        const halfH = Math.max(11, (pe.el.offsetHeight || 22) / 2);
        const item = {{ pe, ax, ay, halfW, halfH, isSel }};
        if (ax < w * 0.5) leftCol.push(item);
        else rightCol.push(item);
      }}

      function layoutColumn(colItems, isLeft) {{
        if (!colItems.length) return [];
        colItems.sort((a, b) => a.ay - b.ay);
        const minGap = 27;
        for (let i = 0; i < colItems.length; i++) {{
          let ty = Math.max(pad + colItems[i].halfH, Math.min(h - pad - colItems[i].halfH, colItems[i].ay));
          if (i > 0) ty = Math.max(ty, colItems[i - 1].py + minGap);
          colItems[i].py = ty;
        }}
        const last = colItems[colItems.length - 1];
        if (last.py > h - pad - last.halfH) {{
          last.py = h - pad - last.halfH;
          for (let i = colItems.length - 2; i >= 0; i--) {{
            colItems[i].py = Math.min(colItems[i].py, colItems[i + 1].py - minGap);
          }}
        }}
        return colItems.map((it, idx) => {{
          const stagger = idx % 2 === 0 ? 0 : 12;
          const desiredX = isLeft ? pad + it.halfW + stagger : w - pad - it.halfW - stagger;
          it.px = Math.max(pad + it.halfW, Math.min(w - pad - it.halfW, desiredX));
          it.py = Math.max(pad + it.halfH, Math.min(h - pad - it.halfH, it.py));
          it.edgeX = isLeft ? it.px + it.halfW : it.px - it.halfW;
          return it;
        }});
      }}

      const placed = [...layoutColumn(leftCol, true), ...layoutColumn(rightCol, false)];
      const svgParts = [];
      for (const it of placed) {{
        it.pe.el.style.left = `${{it.px.toFixed(1)}}px`;
        it.pe.el.style.top = `${{it.py.toFixed(1)}}px`;
        const elbowX = (it.ax + it.edgeX) * 0.5;
        const stroke = it.isSel ? "rgba(56,189,248,0.95)" : "rgba(148,163,184,0.52)";
        svgParts.push(
          `<polyline points="${{it.ax.toFixed(1)}},${{it.ay.toFixed(1)}} ${{elbowX.toFixed(1)}},${{it.py.toFixed(1)}} ${{it.edgeX.toFixed(1)}},${{it.py.toFixed(1)}}" fill="none" stroke="${{stroke}}" stroke-width="${{it.isSel ? '1.6' : '1.1'}}"/>` +
          `<circle cx="${{it.ax.toFixed(1)}}" cy="${{it.ay.toFixed(1)}}" r="${{it.isSel ? 3.8 : 2.8}}" fill="${{it.isSel ? '#38bdf8' : '#94a3b8'}}"/>`
        );
      }}
      state.leadersEl.innerHTML = svgParts.join("");
    }}

    function animate() {{
      requestAnimationFrame(animate);
      state.currentExplode += (state.targetExplode - state.currentExplode) * 0.16;
      const t = state.currentExplode;
      for (const pg of state.partGroups) {{
        pg.position.copy(pg.userData.basePos).addScaledVector(pg.userData.explodeVec, t);
      }}
      guidesGroup.visible = t > 0.025;
      if (guidesGroup.visible) {{
        for (const line of guidesGroup.children) {{
          const pg = line.userData.partGroup;
          const b = line.userData.baseVec;
          const posAttr = line.geometry.attributes.position;
          posAttr.setXYZ(0, b.x, b.y, b.z);
          posAttr.setXYZ(1, pg.position.x, pg.position.y, pg.position.z);
          posAttr.needsUpdate = true;
          line.computeLineDistances();
        }}
      }}
      controls.autoRotate = state.autoSpin;
      controls.update();
      renderer.render(scene, camera);
      updateOverlayPins();
    }}

    state.loadingEl.classList.add("hidden");
    applyMaterialModes();
    animate();
  }} catch (err) {{
    startOfflineStudio();
  }}
}}

state.btnLabels.addEventListener("click", () => {{
  state.showLabels = !state.showLabels;
  state.btnLabels.classList.toggle("active", state.showLabels);
  if (state.isOfflineFallback && state.drawOffline) state.drawOffline();
}});
state.btnXray.addEventListener("click", () => {{
  state.xray = !state.xray;
  state.btnXray.classList.toggle("active", state.xray);
  if (state.isOfflineFallback && state.drawOffline) state.drawOffline();
  else applyMaterialModes();
}});
state.btnIsolate.addEventListener("click", () => {{
  state.isolate = !state.isolate;
  if (state.isolate && !state.selectedPartId && PARTS_DATA.length > 0) {{
    selectPart(PARTS_DATA[0].id);
  }}
  state.btnIsolate.classList.toggle("active", state.isolate);
  if (state.isOfflineFallback && state.drawOffline) state.drawOffline();
  else applyMaterialModes();
}});
state.btnSpin.addEventListener("click", () => {{
  state.autoSpin = !state.autoSpin;
  state.btnSpin.classList.toggle("active", state.autoSpin);
}});
state.explodeSlider.addEventListener("input", (e) => {{
  const pct = Number(e.target.value) || 0;
  state.targetExplode = pct / 100.0;
  state.explodeValEl.textContent = `${{pct}}%`;
  if (state.isOfflineFallback && state.drawOffline) state.drawOffline();
}});
state.btnReset.addEventListener("click", () => {{
  state.targetExplode = 0;
  state.explodeSlider.value = "0";
  state.explodeValEl.textContent = "0%";
  state.xray = false;
  state.isolate = false;
  state.btnXray.classList.remove("active");
  state.btnIsolate.classList.remove("active");
  if (state.isOfflineFallback && state.resetOffline) {{
    state.resetOffline();
  }} else if (state.camera && state.controls && state.defaultCamPos) {{
    state.camera.position.copy(state.defaultCamPos);
    state.controls.target.set(0, 0, 0);
    state.controls.update();
    applyMaterialModes();
  }}
}});
state.mcClose.addEventListener("click", () => {{
  state.isolate = false;
  state.btnIsolate.classList.remove("active");
  selectPart("");
}});

buildPinDom();
updateMiniCard();
initThreeStudio();
</script>
</body>
</html>"""


def render_3d_viewer_panel(
    model_asset: ModelAssetConfig,
    *,
    analysis: ObjectAnalysis | None = None,
    components: list[ComponentItem] | None = None,
    selected_component_id: str | None = None,
    selected_node_ref: str | None = None,
    key_prefix: str = "main_viewer",
    on_select_component: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Render the dynamic procedural Three.js 3D viewer from analysis_result['parts']."""
    analysis_result = st.session_state.get("analysis_result") or {}
    parts: list[dict[str, Any]] = list(analysis_result.get("parts") or [])

    if not parts and analysis is not None:
        from services.vision_ai import demo_to_analysis_result

        converted = demo_to_analysis_result(analysis)
        parts = list(converted.get("parts") or [])
        object_name = converted.get("object_name", analysis.object_name)
        is_demo = True
    else:
        object_name = str(
            analysis_result.get("object_name")
            or (analysis.object_name if analysis else model_asset.label)
        )
        is_demo = bool(analysis_result.get("is_demo", False))

    active_part_id = selected_component_id or (parts[0]["id"] if parts else "")
    badge_text = (
        "Interactive 3D Demo Assembly"
        if is_demo
        else "Dynamic AI 3D Assembly"
    )

    st.markdown("**Interactive 3D Assembly Studio** *(Labels • X-Ray • Isolate • Explode 0–100%)*")

    if not parts:
        st.info("No 3D parts available for this object.", icon=":material/view_in_ar:")
        return {"object_name": object_name, "parts": []}

    viewer_html = _build_dynamic_viewer_html(
        object_name=object_name,
        parts=parts,
        selected_part_id=active_part_id,
        badge_text=badge_text,
    )
    st_components.html(viewer_html, height=515, scrolling=False)

    st.caption(
        f":material/info: **{object_name}** ({len(parts)} procedural 3D parts) — "
        "Spatial guide generated from identified components; not an exact geometric CAD scan."
    )
    return {"object_name": object_name, "parts": parts}
