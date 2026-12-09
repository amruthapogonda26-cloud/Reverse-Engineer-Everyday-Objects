/* Digital Twin / Anatomy Studio — Three.js engine + offline Canvas fallback */

const instances = new WeakMap();

async function loadThreeModules() {
  try {
    const [THREE, ctrl] = await Promise.all([
      import("https://esm.sh/three@0.170.0"),
      import("https://esm.sh/three@0.170.0/examples/jsm/controls/OrbitControls.js"),
    ]);
    return { THREE, OrbitControls: ctrl.OrbitControls };
  } catch (err1) {
    const [THREE, ctrl] = await Promise.all([
      import("https://cdn.jsdelivr.net/npm/three@0.170.0/+esm"),
      import("https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/controls/OrbitControls.js/+esm"),
    ]);
    return { THREE, OrbitControls: ctrl.OrbitControls };
  }
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function updateMiniCard(state) {
  const { mcEl, mcVis, mcTitle, mcDesc, pins, selectedPartId } = state;
  const pin = (pins || []).find((p) => p.part_id === selectedPartId);
  if (!pin) {
    mcEl.classList.add("hidden");
    return;
  }
  mcEl.classList.remove("hidden");
  const isInf = pin.visibility === "inferred";
  mcVis.textContent = isInf ? "HIDDEN INSIDE (INFERRED)" : "VISIBLE IN PHOTO";
  mcVis.classList.toggle("inferred", isInf);
  mcTitle.textContent = pin.label;
  mcDesc.textContent = pin.one_line_function;
}

function applyMaterialModes(state) {
  const { subGroups, pins, selectedPartId, xray, isolate } = state;
  if (!subGroups) return;

  const pinByGroup = new Map();
  for (const p of pins || []) pinByGroup.set(p.mesh_group_id, p);

  const selectedPin = (pins || []).find((p) => p.part_id === selectedPartId);
  const selectedGroupId = selectedPin ? selectedPin.mesh_group_id : null;

  for (const group of subGroups) {
    const gid = group.userData.groupId;
    const pin = pinByGroup.get(gid);
    const isOuter = group.userData.isOuterShell || (pin && pin.is_outer_shell);
    const isSelected = Boolean(selectedGroupId && gid === selectedGroupId);

    group.traverse((obj) => {
      if (obj.isMesh && obj.material) {
        const m = obj.material;
        const origOpacity = obj.userData.origOpacity ?? 1.0;
        const origTrans = Boolean(obj.userData.origTransparent);

        if (isolate && selectedGroupId && !isSelected) {
          m.transparent = true;
          m.opacity = 0.06;
          m.depthWrite = false;
        } else if (xray && isOuter && !isSelected) {
          m.transparent = true;
          m.opacity = 0.16;
          m.depthWrite = false;
        } else {
          m.transparent = origTrans;
          m.opacity = origOpacity;
          m.depthWrite = !origTrans || origOpacity > 0.7;
        }

        if (m.emissive) {
          if (isSelected) {
            m.emissive.setHex(0x00d8ff);
            m.emissiveIntensity = 0.56;
          } else {
            m.emissive.setHex(0x000000);
            m.emissiveIntensity = 0.0;
          }
        }
        m.needsUpdate = true;
      } else if (obj.isLineSegments && obj.material) {
        if (isolate && selectedGroupId && !isSelected) {
          obj.material.opacity = 0.03;
        } else if (isSelected) {
          obj.material.color.setHex(0x38bdf8);
          obj.material.opacity = 0.85;
        } else if (xray && isOuter) {
          obj.material.color.setHex(0x38bdf8);
          obj.material.opacity = 0.55;
        } else {
          obj.material.color.setHex(0x7dd3fc);
          obj.material.opacity = obj.userData.origEdgeOpacity ?? 0.20;
        }
      }
    });
  }
}

function buildPinDom(state) {
  const { pinsEl, pins, selectedPartId } = state;
  pinsEl.innerHTML = "";
  state.pinEls = [];

  for (const pin of pins || []) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "dt-pin";
    if (pin.visibility === "inferred") btn.classList.add("inferred");
    if (pin.part_id === selectedPartId) btn.classList.add("selected");
    btn.innerHTML = `<span class="dt-pin-ring"></span><span>${escapeHtml(pin.label)}</span>`;
    btn.title = pin.one_line_function;

    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      selectPart(state, pin.part_id, true);
    });

    pinsEl.appendChild(btn);
    state.pinEls.push({ pin, el: btn });
  }
}

function selectPart(state, partId, emitToPython) {
  state.selectedPartId = partId || "";
  if (state.pinEls) {
    for (const item of state.pinEls) {
      item.el.classList.toggle("selected", item.pin.part_id === state.selectedPartId);
    }
  }
  updateMiniCard(state);
  if (state.isOfflineFallback) {
    if (state.drawOffline) state.drawOffline();
  } else {
    applyMaterialModes(state);
  }
  if (emitToPython && partId && state.setTriggerValue) {
    state.setTriggerValue("clicked_part", partId);
  }
}

function startOfflineStudio(state) {
  state.isOfflineFallback = true;
  state.loadingEl.classList.add("hidden");
  state.hintEl.textContent = "Offline 3D Preview • Drag: 360° spin • Scroll: zoom • Click pins";

  const canvas = state.canvas;
  const ctx = canvas.getContext("2d");

  let rx = 0.42;
  let ry = 0.60;
  let zoom = 1.0;
  let panX = 0;
  let panY = 0;
  let dragging = false;
  let lastX = 0;
  let lastY = 0;

  // Build representative 3D bounding-box blocks for each pin so offline mode
  // still supports Explode, X-Ray, Isolate, Labels, and Click-to-Select.
  const pins = state.pins || [];
  const blocks = pins.map((p, i) => {
    const angle = (i / Math.max(1, pins.length)) * Math.PI * 2;
    const layerY = ((i % 3) - 1) * 0.42;
    const r = p.is_outer_shell ? 0.55 : 0.28;
    const base = [Math.cos(angle) * r, layerY, Math.sin(angle) * r];
    const exp = [Math.cos(angle) * 0.85, layerY * 0.9, Math.sin(angle) * 0.85];
    const size = p.is_outer_shell ? [0.62, 0.24, 0.52] : [0.34, 0.22, 0.34];
    return { pin: p, base, exp, size };
  });

  function draw() {
    const w = state.viewportEl.clientWidth || 540;
    const h = state.viewportEl.clientHeight || 340;
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    ctx.clearRect(0, 0, w, h);

    const cx = w / 2 + panX;
    const cy = h / 2 + panY;
    const fov = Math.min(w, h) * 0.32 * zoom;
    const cosY = Math.cos(ry), sinY = Math.sin(ry);
    const cosX = Math.cos(rx), sinX = Math.sin(rx);

    const t = state.targetExplode || 0;
    const svgLines = [];
    const projectedItems = [];

    for (const blk of blocks) {
      const isSel = blk.pin.part_id === state.selectedPartId;
      if (state.isolate && state.selectedPartId && !isSel) continue;

      const bx = blk.base[0] + blk.exp[0] * t;
      const by = blk.base[1] + blk.exp[1] * t;
      const bz = blk.base[2] + blk.exp[2] * t;

      const proj = ([vx, vy, vz]) => {
        const x1 = vx * cosY - vz * sinY;
        const z1 = vx * sinY + vz * cosY;
        const y2 = vy * cosX - z1 * sinX;
        const z2 = vy * sinX + z1 * cosX;
        const p = 3.5 / (3.5 - z2);
        return [cx + x1 * fov * p, cy - y2 * fov * p, z2];
      };

      const [sx, sy, sz] = proj([bx, by, bz]);
      const [ox, oy] = proj([0, 0, 0]);
      projectedItems.push({ blk, sx, sy, sz, ox, oy, isSel });
    }

    projectedItems.sort((a, b) => a.sz - b.sz);

    for (const item of projectedItems) {
      const { blk, sx, sy, ox, oy, isSel } = item;
      const alpha = state.xray && blk.pin.is_outer_shell && !isSel ? 0.16 : 0.78;
      const bw = blk.size[0] * fov * 0.72;
      const bh = blk.size[1] * fov * 0.72;

      if (t > 0.03) {
        ctx.strokeStyle = "rgba(56, 189, 248, 0.25)";
        ctx.setLineDash([4, 4]);
        ctx.beginPath();
        ctx.moveTo(ox, oy);
        ctx.lineTo(sx, sy);
        ctx.stroke();
        ctx.setLineDash([]);
      }

      ctx.fillStyle = isSel
        ? `rgba(14, 165, 233, ${Math.max(0.55, alpha)})`
        : blk.pin.is_outer_shell
          ? `rgba(51, 65, 85, ${alpha})`
          : `rgba(20, 184, 166, ${alpha})`;
      ctx.strokeStyle = isSel ? "#7dd3fc" : "rgba(125, 211, 252, 0.55)";
      ctx.lineWidth = isSel ? 2.2 : 1.1;
      ctx.beginPath();
      ctx.roundRect(sx - bw / 2, sy - bh / 2, bw, bh, 6);
      ctx.fill();
      ctx.stroke();
    }

    // Position HTML pins + SVG lines with 16px edge clamping
    state.leadersEl.innerHTML = "";
    if (state.showLabels && state.pinEls) {
      const pad = 16;
      for (const pe of state.pinEls) {
        const match = projectedItems.find((it) => it.blk.pin.part_id === pe.pin.part_id);
        if (!match) {
          pe.el.style.display = "none";
          continue;
        }
        pe.el.style.display = "inline-flex";
        const hw = Math.max(46, (pe.el.offsetWidth || 110) / 2);
        const hh = Math.max(11, (pe.el.offsetHeight || 22) / 2);
        const px = Math.max(pad + hw, Math.min(w - pad - hw, match.sx + (match.sx >= cx ? 44 : -44)));
        const py = Math.max(pad + hh, Math.min(h - pad - hh, match.sy - 24));
        pe.el.style.left = `${px}px`;
        pe.el.style.top = `${py}px`;
        svgLines.push(
          `<line x1="${match.sx.toFixed(1)}" y1="${match.sy.toFixed(1)}" x2="${px.toFixed(1)}" y2="${py.toFixed(1)}" stroke="rgba(125,211,252,0.55)" stroke-width="1.2"/>` +
          `<circle cx="${match.sx.toFixed(1)}" cy="${match.sy.toFixed(1)}" r="3" fill="#38bdf8"/>`
        );
      }
      state.leadersEl.innerHTML = svgLines.join("");
    } else if (state.pinEls) {
      for (const pe of state.pinEls) pe.el.style.display = "none";
    }
  }

  state.drawOffline = draw;
  state.resetOffline = () => {
    rx = 0.42; ry = 0.60; zoom = 1.0; panX = 0; panY = 0;
    draw();
  };

  canvas.addEventListener("pointerdown", (e) => {
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
  });
  window.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    ry += (e.clientX - lastX) * 0.01;
    rx += (e.clientY - lastY) * 0.01;
    lastX = e.clientX;
    lastY = e.clientY;
    draw();
  });
  window.addEventListener("pointerup", () => { dragging = false; });
  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    zoom = Math.max(0.5, Math.min(2.4, zoom * (e.deltaY < 0 ? 1.08 : 0.92)));
    draw();
  }, { passive: false });

  function tick() {
    if (!state.disposed && state.autoSpin && !dragging) {
      ry += 0.005;
      draw();
    }
    if (!state.disposed) state.rafId = requestAnimationFrame(tick);
  }
  draw();
  tick();
}

async function initThreeStudio(state) {
  try {
    const { THREE, OrbitControls } = await loadThreeModules();
    if (state.disposed) return;

    const width = state.viewportEl.clientWidth || 540;
    const height = state.viewportEl.clientHeight || 340;

    const renderer = new THREE.WebGLRenderer({ canvas: state.canvas, antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height, false);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, width / height, 0.05, 100);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.enablePan = true;
    controls.autoRotate = state.autoSpin;
    controls.autoRotateSpeed = 1.15;

    // Studio lighting rig
    scene.add(new THREE.AmbientLight(0xdbeafe, 0.85));
    scene.add(new THREE.HemisphereLight(0xe0f2fe, 0x0f172a, 0.95));
    const keyLight = new THREE.DirectionalLight(0xffffff, 1.85);
    keyLight.position.set(4.5, 6.2, 5.0);
    scene.add(keyLight);
    const rimLight = new THREE.DirectionalLight(0x38bdf8, 1.15);
    rimLight.position.set(-4.5, 2.2, -4.0);
    scene.add(rimLight);
    const fillLight = new THREE.DirectionalLight(0xa78bfa, 0.65);
    fillLight.position.set(0, -3.5, 3.0);
    scene.add(fillLight);

    const grid = new THREE.GridHelper(6.0, 18, 0x334155, 0x162033);
    grid.position.y = -1.35;
    scene.add(grid);

    state.THREE = THREE;
    state.renderer = renderer;
    state.scene = scene;
    state.camera = camera;
    state.controls = controls;
    state.raycaster = new THREE.Raycaster();
    state.pointer = new THREE.Vector2();
    state.assemblyGroup = null;
    state.guideLinesGroup = null;
    state.subGroups = [];

    state.loadAssembly = (assemblyType, pins, selectedPartId) => {
      if (state.assemblyGroup) scene.remove(state.assemblyGroup);
      if (state.guideLinesGroup) scene.remove(state.guideLinesGroup);

      const assembly = buildAssemblyByType(THREE, assemblyType);
      // Normalize & center at origin so auto-framing fills ~70% of viewport
      const box = new THREE.Box3().setFromObject(assembly);
      const size = new THREE.Vector3();
      const center = new THREE.Vector3();
      box.getSize(size);
      box.getCenter(center);
      const maxDim = Math.max(size.x, size.y, size.z) || 1;
      const normScale = 2.25 / maxDim;
      assembly.scale.setScalar(normScale);
      assembly.position.set(-center.x * normScale, -center.y * normScale, -center.z * normScale);
      assembly.updateMatrixWorld(true);

      // Fit grid beneath centered model
      const normBox = new THREE.Box3().setFromObject(assembly);
      grid.position.y = normBox.min.y - 0.16;

      // Auto-frame camera with comfortable headroom for exploded assemblies
      const normSize = new THREE.Vector3();
      normBox.getSize(normSize);
      const fitDim = Math.max(normSize.x, normSize.y, normSize.z) || 2.2;
      const fovRad = (camera.fov * Math.PI) / 180;
      const dist = (fitDim / (2 * Math.tan(fovRad / 2))) * 1.82;
      state.defaultCamPos = new THREE.Vector3(dist * 0.72, dist * 0.40, dist * 0.84);
      camera.position.copy(state.defaultCamPos);
      controls.target.set(0, 0, 0);
      controls.minDistance = dist * 0.42;
      controls.maxDistance = dist * 3.0;
      controls.update();

      // Collect subGroups & create assembly guide lines
      state.subGroups = [];
      const guides = new THREE.Group();
      const guideMat = new THREE.LineDashedMaterial({
        color: 0x38bdf8,
        dashSize: 0.08,
        gapSize: 0.06,
        transparent: true,
        opacity: 0.45,
      });

      for (const child of assembly.children) {
        if (child.userData && child.userData.groupId) {
          state.subGroups.push(child);
          const anchor = child.userData.anchorLocal || new THREE.Vector3();
          const lineGeom = new THREE.BufferGeometry().setFromPoints([
            anchor.clone(),
            anchor.clone(),
          ]);
          const line = new THREE.Line(lineGeom, guideMat);
          line.userData = { subGroup: child, anchor };
          guides.add(line);
        }
      }

      scene.add(assembly);
      scene.add(guides);
      state.assemblyGroup = assembly;
      state.guideLinesGroup = guides;
      state.pins = pins || [];
      state.selectedPartId = selectedPartId || "";

      buildPinDom(state);
      applyMaterialModes(state);
      updateMiniCard(state);
    };

    // Click mesh in 3D canvas -> map groupId to matching pin
    let downPt = { x: 0, y: 0 };
    renderer.domElement.addEventListener("pointerdown", (e) => {
      downPt = { x: e.clientX, y: e.clientY };
    });
    renderer.domElement.addEventListener("pointerup", (e) => {
      const moved = Math.hypot(e.clientX - downPt.x, e.clientY - downPt.y);
      if (moved > 5 || !state.assemblyGroup) return;
      const rect = renderer.domElement.getBoundingClientRect();
      state.pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      state.pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      state.raycaster.setFromCamera(state.pointer, camera);

      const hits = state.raycaster.intersectObjects(state.assemblyGroup.children, true);
      const meshHit = hits.find((h) => h.object && h.object.isMesh && h.object.material.opacity > 0.12);
      if (meshHit) {
        const gid = meshHit.object.userData.groupId;
        const matchedPin = (state.pins || []).find((p) => p.mesh_group_id === gid);
        if (matchedPin) {
          selectPart(state, matchedPin.part_id, true);
        }
      }
    });

    const ro = new ResizeObserver(() => {
      if (state.disposed) return;
      const w = state.viewportEl.clientWidth || 540;
      const h = state.viewportEl.clientHeight || 340;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h, false);
    });
    ro.observe(state.viewportEl);
    state.resizeObserver = ro;

    function updateOverlayPins() {
      if (!state.showLabels || !state.pinEls || !state.assemblyGroup) {
        state.leadersEl.innerHTML = "";
        if (state.pinEls) {
          for (const pe of state.pinEls) pe.el.style.display = "none";
        }
        return;
      }

      const w = state.viewportEl.clientWidth || 540;
      const h = state.viewportEl.clientHeight || 340;
      const pad = 16;
      const pinByGroup = new Map();
      for (const pe of state.pinEls) pinByGroup.set(pe.pin.mesh_group_id, pe);

      const leftCol = [];
      const rightCol = [];

      for (const sub of state.subGroups) {
        const pe = pinByGroup.get(sub.userData.groupId);
        if (!pe) continue;
        const isSel = pe.pin.part_id === state.selectedPartId;
        if (state.isolate && state.selectedPartId && !isSel) {
          pe.el.style.display = "none";
          continue;
        }

        const worldAnchor = sub.userData.anchorLocal.clone();
        sub.localToWorld(worldAnchor);
        const ndc = worldAnchor.clone().project(camera);
        if (ndc.z > 1 || ndc.z < -1) {
          pe.el.style.display = "none";
          continue;
        }

        const ax = (ndc.x * 0.5 + 0.5) * w;
        const ay = (-ndc.y * 0.5 + 0.5) * h;

        pe.el.style.display = "inline-flex";
        const halfW = Math.max(46, (pe.el.offsetWidth || 110) / 2);
        const halfH = Math.max(11, (pe.el.offsetHeight || 22) / 2);

        const item = { pe, ax, ay, halfW, halfH, isSel };
        if (ax < w * 0.5) leftCol.push(item);
        else rightCol.push(item);
      }

      function layoutColumn(colItems, isLeft) {
        if (colItems.length === 0) return [];
        colItems.sort((a, b) => a.ay - b.ay);

        const minGap = 27;
        // Forward pass: push overlapping pins downward
        for (let i = 0; i < colItems.length; i++) {
          const it = colItems[i];
          let targetY = Math.max(pad + it.halfH, Math.min(h - pad - it.halfH, it.ay));
          if (i > 0) {
            const prev = colItems[i - 1];
            targetY = Math.max(targetY, prev.py + minGap);
          }
          it.py = targetY;
        }

        // Backward pass: keep bottom pins inside viewport & prevent upward overflow
        const last = colItems[colItems.length - 1];
        const maxBottom = h - pad - last.halfH;
        if (last.py > maxBottom) {
          last.py = maxBottom;
          for (let i = colItems.length - 2; i >= 0; i--) {
            colItems[i].py = Math.min(colItems[i].py, colItems[i + 1].py - minGap);
          }
          if (colItems[0].py < pad + colItems[0].halfH) {
            colItems[0].py = pad + colItems[0].halfH;
          }
        }

        const results = [];
        for (let i = 0; i < colItems.length; i++) {
          const it = colItems[i];
          const stagger = (i % 2 === 0) ? 0 : 12;
          const desiredX = isLeft
            ? pad + it.halfW + stagger
            : w - pad - it.halfW - stagger;
          it.px = Math.max(pad + it.halfW, Math.min(w - pad - it.halfW, desiredX));
          it.py = Math.max(pad + it.halfH, Math.min(h - pad - it.halfH, it.py));
          it.edgeX = isLeft ? it.px + it.halfW : it.px - it.halfW;
          results.push(it);
        }
        return results;
      }

      const placed = [
        ...layoutColumn(leftCol, true),
        ...layoutColumn(rightCol, false),
      ];

      const svgParts = [];
      for (const it of placed) {
        it.pe.el.style.left = `${it.px.toFixed(1)}px`;
        it.pe.el.style.top = `${it.py.toFixed(1)}px`;

        const elbowX = (it.ax + it.edgeX) * 0.5;
        const stroke = it.isSel ? "rgba(56,189,248,0.95)" : "rgba(148,163,184,0.52)";
        const sw = it.isSel ? "1.6" : "1.1";
        svgParts.push(
          `<polyline points="${it.ax.toFixed(1)},${it.ay.toFixed(1)} ${elbowX.toFixed(1)},${it.py.toFixed(1)} ${it.edgeX.toFixed(1)},${it.py.toFixed(1)}" fill="none" stroke="${stroke}" stroke-width="${sw}"/>` +
          `<circle cx="${it.ax.toFixed(1)}" cy="${it.ay.toFixed(1)}" r="${it.isSel ? 3.8 : 2.8}" fill="${it.isSel ? "#38bdf8" : "#94a3b8"}"/>`
        );
      }

      state.leadersEl.innerHTML = svgParts.join("");
    }

    function animate() {
      if (state.disposed) return;
      state.rafId = requestAnimationFrame(animate);

      // Smooth explode interpolation
      state.currentExplode += (state.targetExplode - state.currentExplode) * 0.16;
      const t = state.currentExplode;
      for (const sub of state.subGroups) {
        sub.position.copy(sub.userData.basePos).addScaledVector(sub.userData.explodeVec, t);
      }

      if (state.guideLinesGroup && state.assemblyGroup) {
        const showGuides = t > 0.025;
        state.guideLinesGroup.visible = showGuides;
        if (showGuides) {
          state.assemblyGroup.updateMatrixWorld(true);
          for (const line of state.guideLinesGroup.children) {
            const sub = line.userData.subGroup;
            const anchor = line.userData.anchor;
            const p0 = anchor.clone().applyMatrix4(state.assemblyGroup.matrixWorld);
            const p1 = anchor.clone();
            sub.localToWorld(p1);
            const posAttr = line.geometry.attributes.position;
            posAttr.setXYZ(0, p0.x, p0.y, p0.z);
            posAttr.setXYZ(1, p1.x, p1.y, p1.z);
            posAttr.needsUpdate = true;
            line.computeLineDistances();
          }
        }
      }

      controls.autoRotate = state.autoSpin;
      controls.update();
      renderer.render(scene, camera);
      updateOverlayPins();
    }

    state.ready = true;
    state.loadingEl.classList.add("hidden");
    state.loadAssembly(state.assemblyType, state.pins, state.selectedPartId);
    animate();
  } catch (err) {
    startOfflineStudio(state);
  }
}

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  let state = instances.get(parentElement);

  if (!state) {
    state = {
      disposed: false,
      ready: false,
      isOfflineFallback: false,
      showLabels: true,
      xray: false,
      isolate: false,
      autoSpin: true,
      targetExplode: 0,
      currentExplode: 0,
      assemblyType: data?.assembly_type || "generic_device",
      pins: data?.pins || [],
      selectedPartId: data?.selected_part_id || "",
      setTriggerValue,
      viewportEl: parentElement.querySelector("#dt-viewport"),
      canvas: parentElement.querySelector("#dt-canvas"),
      leadersEl: parentElement.querySelector("#dt-leaders"),
      pinsEl: parentElement.querySelector("#dt-pins"),
      loadingEl: parentElement.querySelector("#dt-loading"),
      badgeTextEl: parentElement.querySelector("#dt-badge-text"),
      hintEl: parentElement.querySelector("#dt-status-hint"),
      mcEl: parentElement.querySelector("#dt-minicard"),
      mcVis: parentElement.querySelector("#dt-mc-vis"),
      mcTitle: parentElement.querySelector("#dt-mc-title"),
      mcDesc: parentElement.querySelector("#dt-mc-desc"),
      btnLabels: parentElement.querySelector("#dt-btn-labels"),
      btnXray: parentElement.querySelector("#dt-btn-xray"),
      btnIsolate: parentElement.querySelector("#dt-btn-isolate"),
      btnSpin: parentElement.querySelector("#dt-btn-spin"),
      btnReset: parentElement.querySelector("#dt-btn-reset"),
      explodeSlider: parentElement.querySelector("#dt-explode-range"),
      explodeValEl: parentElement.querySelector("#dt-explode-val"),
      mcClose: parentElement.querySelector("#dt-mc-close"),
    };
    instances.set(parentElement, state);

    if (data?.badge_text && state.badgeTextEl) {
      state.badgeTextEl.textContent = data.badge_text;
    }

    state.btnLabels.addEventListener("click", () => {
      state.showLabels = !state.showLabels;
      state.btnLabels.classList.toggle("active", state.showLabels);
      if (state.drawOffline) state.drawOffline();
    });

    state.btnXray.addEventListener("click", () => {
      state.xray = !state.xray;
      state.btnXray.classList.toggle("active", state.xray);
      if (state.isOfflineFallback && state.drawOffline) state.drawOffline();
      else applyMaterialModes(state);
    });

    state.btnIsolate.addEventListener("click", () => {
      state.isolate = !state.isolate;
      if (state.isolate && !state.selectedPartId && state.pins.length > 0) {
        selectPart(state, state.pins[0].part_id, false);
      }
      state.btnIsolate.classList.toggle("active", state.isolate);
      if (state.isOfflineFallback && state.drawOffline) state.drawOffline();
      else applyMaterialModes(state);
    });

    state.btnSpin.addEventListener("click", () => {
      state.autoSpin = !state.autoSpin;
      state.btnSpin.classList.toggle("active", state.autoSpin);
    });

    state.explodeSlider.addEventListener("input", (e) => {
      const pct = Number(e.target.value) || 0;
      state.targetExplode = pct / 100.0;
      state.explodeValEl.textContent = `${pct}%`;
      if (state.isOfflineFallback && state.drawOffline) state.drawOffline();
    });

    state.btnReset.addEventListener("click", () => {
      state.targetExplode = 0;
      state.explodeSlider.value = "0";
      state.explodeValEl.textContent = "0%";
      state.xray = false;
      state.isolate = false;
      state.btnXray.classList.remove("active");
      state.btnIsolate.classList.remove("active");
      if (state.isOfflineFallback && state.resetOffline) {
        state.resetOffline();
      } else if (state.camera && state.controls && state.defaultCamPos) {
        state.camera.position.copy(state.defaultCamPos);
        state.controls.target.set(0, 0, 0);
        state.controls.update();
        applyMaterialModes(state);
      }
    });

    state.mcClose.addEventListener("click", () => {
      state.isolate = false;
      state.btnIsolate.classList.remove("active");
      selectPart(state, "", false);
    });

    buildPinDom(state);
    updateMiniCard(state);
    initThreeStudio(state);
  } else {
    state.setTriggerValue = setTriggerValue;
    if (data?.badge_text && state.badgeTextEl) {
      state.badgeTextEl.textContent = data.badge_text;
    }

    const nextType = data?.assembly_type || "generic_device";
    const nextSignature = `${nextType}:${(data?.pins || []).map((p) => p.part_id).join(",")}`;
    const prevSignature = `${state.assemblyType}:${(state.pins || []).map((p) => p.part_id).join(",")}`;

    if (nextSignature !== prevSignature) {
      state.assemblyType = nextType;
      state.pins = data?.pins || [];
      state.selectedPartId = data?.selected_part_id || "";
      buildPinDom(state);
      updateMiniCard(state);
      if (state.ready && state.loadAssembly) {
        state.loadAssembly(state.assemblyType, state.pins, state.selectedPartId);
      } else if (state.isOfflineFallback && state.drawOffline) {
        state.drawOffline();
      }
    } else if (data?.selected_part_id !== undefined && data.selected_part_id !== state.selectedPartId) {
      selectPart(state, data.selected_part_id, false);
    }
  }

  return () => {
    const current = instances.get(parentElement);
    if (!current) return;
    current.disposed = true;
    if (current.rafId) cancelAnimationFrame(current.rafId);
    if (current.resizeObserver) current.resizeObserver.disconnect();
    if (current.renderer) current.renderer.dispose();
    instances.delete(parentElement);
  };
}
