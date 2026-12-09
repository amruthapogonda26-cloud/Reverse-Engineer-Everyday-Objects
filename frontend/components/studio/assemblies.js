/* High-detail procedural Three.js multi-part assembly builders (8-10 parts each). */

function createStudioMaterials(THREE) {
  return {
    darkAlloy: new THREE.MeshStandardMaterial({ color: 0x1e293b, metalness: 0.72, roughness: 0.34 }),
    gunmetal: new THREE.MeshStandardMaterial({ color: 0x334155, metalness: 0.78, roughness: 0.28 }),
    brushedAlum: new THREE.MeshStandardMaterial({ color: 0x94a3b8, metalness: 0.85, roughness: 0.24 }),
    silverChrome: new THREE.MeshStandardMaterial({ color: 0xdbeafe, metalness: 0.92, roughness: 0.16 }),
    matteRubber: new THREE.MeshStandardMaterial({ color: 0x0f172a, metalness: 0.08, roughness: 0.82 }),
    polymerCyan: new THREE.MeshStandardMaterial({ color: 0x0ea5e9, metalness: 0.16, roughness: 0.32 }),
    pcbGreen: new THREE.MeshStandardMaterial({ color: 0x065f46, metalness: 0.25, roughness: 0.46 }),
    pcbTeal: new THREE.MeshStandardMaterial({ color: 0x0f766e, metalness: 0.24, roughness: 0.44 }),
    copperCoil: new THREE.MeshStandardMaterial({ color: 0xd97706, metalness: 0.86, roughness: 0.26 }),
    goldPin: new THREE.MeshStandardMaterial({ color: 0xfacc15, metalness: 0.90, roughness: 0.20 }),
    siliconIridescent: new THREE.MeshStandardMaterial({ color: 0x312e81, metalness: 0.75, roughness: 0.14 }),
    emeraldLed: new THREE.MeshStandardMaterial({ color: 0x10b981, emissive: 0x059669, emissiveIntensity: 0.65, metalness: 0.2, roughness: 0.2 }),
    redLed: new THREE.MeshStandardMaterial({ color: 0xf43f5e, emissive: 0xe11d48, emissiveIntensity: 0.65, metalness: 0.2, roughness: 0.2 }),
    glassOptic: new THREE.MeshStandardMaterial({ color: 0x38bdf8, metalness: 0.15, roughness: 0.06, transparent: true, opacity: 0.56 }),
    screenDark: new THREE.MeshStandardMaterial({ color: 0x020617, metalness: 0.45, roughness: 0.12 }),
    keycapLight: new THREE.MeshStandardMaterial({ color: 0xe2e8f0, metalness: 0.05, roughness: 0.45 }),
    keycapAccent: new THREE.MeshStandardMaterial({ color: 0x6366f1, metalness: 0.10, roughness: 0.38 }),
    ceramicWhite: new THREE.MeshStandardMaterial({ color: 0xf1f5f9, metalness: 0.05, roughness: 0.35 }),
  };
}

function createExtrudedPlate(THREE, width, depth, thickness, radius, bevelSize, bevelThickness, bevelSegments) {
  const w = width;
  const d = depth;
  const r = Math.min(radius, w * 0.45, d * 0.45);
  const hw = w / 2;
  const hd = d / 2;

  const shape = new THREE.Shape();
  shape.moveTo(-hw + r, -hd);
  shape.lineTo(hw - r, -hd);
  shape.quadraticCurveTo(hw, -hd, hw, -hd + r);
  shape.lineTo(hw, hd - r);
  shape.quadraticCurveTo(hw, hd, hw - r, hd);
  shape.lineTo(-hw + r, hd);
  shape.quadraticCurveTo(-hw, hd, -hw, hd - r);
  shape.lineTo(-hw, -hd + r);
  shape.quadraticCurveTo(-hw, -hd, -hw + r, -hd);

  const bSize = bevelSize || 0;
  const bThick = bevelThickness || 0;
  const geom = new THREE.ExtrudeGeometry(shape, {
    depth: Math.max(0.005, thickness - bThick * 2),
    bevelEnabled: bSize > 0,
    bevelSize: bSize,
    bevelThickness: bThick,
    bevelSegments: bevelSegments || 4,
    curveSegments: 14,
  });
  geom.center();
  geom.rotateX(-Math.PI / 2);
  return geom;
}

function makeSubAssembly(THREE, groupId, explodeVec, anchorLocal, isOuterShell) {
  const g = new THREE.Group();
  g.name = groupId;
  g.userData = {
    groupId,
    basePos: new THREE.Vector3(0, 0, 0),
    explodeVec: new THREE.Vector3(explodeVec[0], explodeVec[1], explodeVec[2]),
    anchorLocal: new THREE.Vector3(anchorLocal[0], anchorLocal[1], anchorLocal[2]),
    isOuterShell: Boolean(isOuterShell),
  };
  return g;
}

function addPartMesh(THREE, group, geom, baseMat, pos, rot) {
  const mat = baseMat.clone();
  const mesh = new THREE.Mesh(geom, mat);
  if (pos) mesh.position.set(pos[0], pos[1], pos[2]);
  if (rot) mesh.rotation.set(rot[0], rot[1], rot[2]);
  mesh.userData = {
    groupId: group.userData.groupId,
    origOpacity: mat.opacity,
    origTransparent: mat.transparent,
    origColorHex: mat.color.getHex(),
  };
  const edgesGeom = new THREE.EdgesGeometry(geom, 26);
  const edgeMat = new THREE.LineBasicMaterial({
    color: 0x7dd3fc,
    transparent: true,
    opacity: 0.20,
  });
  const edges = new THREE.LineSegments(edgesGeom, edgeMat);
  edges.userData = { isEdge: true, origEdgeOpacity: 0.20 };
  mesh.add(edges);
  group.add(mesh);
  return mesh;
}

function buildCameraAssembly(THREE) {
  const root = new THREE.Group();
  const M = createStudioMaterials(THREE);

  // 1. Outer_Chassis
  const body = makeSubAssembly(THREE, "Outer_Chassis", [0, 0, -0.45], [-0.85, -0.1, 0.1], true);
  addPartMesh(THREE, body, new THREE.BoxGeometry(1.75, 1.12, 0.72), M.darkAlloy, [0, -0.05, -0.05]);
  addPartMesh(THREE, body, new THREE.CylinderGeometry(0.28, 0.30, 1.08, 24), M.matteRubber, [-0.74, -0.05, 0.18]); // ergonomic grip
  addPartMesh(THREE, body, new THREE.CylinderGeometry(0.46, 0.46, 0.12, 32), M.silverChrome, [0.12, -0.04, 0.34], [Math.PI / 2, 0, 0]); // bayonet ring
  root.add(body);

  // 2. Top_Plate
  const topPlate = makeSubAssembly(THREE, "Top_Plate", [0, 0.95, 0], [0.45, 0.65, 0.05], true);
  addPartMesh(THREE, topPlate, new THREE.BoxGeometry(1.78, 0.18, 0.74), M.brushedAlum, [0, 0.56, -0.05]);
  addPartMesh(THREE, topPlate, new THREE.BoxGeometry(0.44, 0.09, 0.42), M.silverChrome, [0.12, 0.76, -0.04]); // hot shoe
  addPartMesh(THREE, topPlate, new THREE.CylinderGeometry(0.16, 0.17, 0.14, 24), M.gunmetal, [0.58, 0.69, -0.02]); // mode dial
  addPartMesh(THREE, topPlate, new THREE.CylinderGeometry(0.08, 0.08, 0.10, 20), M.polymerCyan, [-0.62, 0.68, 0.22]); // shutter button
  addPartMesh(THREE, topPlate, new THREE.CylinderGeometry(0.12, 0.13, 0.10, 20), M.gunmetal, [-0.42, 0.68, -0.10]); // ISO dial
  root.add(topPlate);

  // 3. Pentaprism_EVF
  const evf = makeSubAssembly(THREE, "Pentaprism_EVF", [0, 0.65, -0.65], [0.12, 0.85, -0.12], false);
  addPartMesh(THREE, evf, new THREE.CylinderGeometry(0.24, 0.36, 0.32, 4), M.silverChrome, [0.12, 0.64, -0.05], [0, Math.PI / 4, 0]);
  addPartMesh(THREE, evf, new THREE.BoxGeometry(0.32, 0.24, 0.26), M.matteRubber, [0.12, 0.54, -0.44]); // eyecup
  root.add(evf);

  // 4. Lens_Barrel
  const barrel = makeSubAssembly(THREE, "Lens_Barrel", [0, 0, 1.15], [0.12, 0.25, 0.78], false);
  addPartMesh(THREE, barrel, new THREE.CylinderGeometry(0.44, 0.46, 0.62, 32), M.gunmetal, [0.12, -0.04, 0.68], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, barrel, new THREE.CylinderGeometry(0.47, 0.47, 0.22, 32), M.matteRubber, [0.12, -0.04, 0.78], [Math.PI / 2, 0, 0]); // focus ring
  addPartMesh(THREE, barrel, new THREE.CylinderGeometry(0.41, 0.43, 0.22, 32), M.darkAlloy, [0.12, -0.04, 1.06], [Math.PI / 2, 0, 0]); // front hood collar
  addPartMesh(THREE, barrel, new THREE.TorusGeometry(0.45, 0.018, 12, 36), M.polymerCyan, [0.12, -0.04, 0.94]); // accent ring
  root.add(barrel);

  // 5. Optical_Elements
  const optics = makeSubAssembly(THREE, "Optical_Elements", [0, 0, 1.85], [0.12, -0.04, 1.18], false);
  addPartMesh(THREE, optics, new THREE.SphereGeometry(0.36, 28, 18, 0, Math.PI * 2, 0, 0.85), M.glassOptic, [0.12, -0.04, 0.86], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, optics, new THREE.CylinderGeometry(0.32, 0.32, 0.06, 28), M.glassOptic, [0.12, -0.04, 0.72], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, optics, new THREE.TorusGeometry(0.24, 0.035, 8, 12), M.darkAlloy, [0.12, -0.04, 0.60]); // aperture iris blades
  root.add(optics);

  // 6. Shutter_Assembly
  const shutter = makeSubAssembly(THREE, "Shutter_Assembly", [0, 0.15, 0.48], [0.12, 0.12, 0.15], false);
  addPartMesh(THREE, shutter, new THREE.BoxGeometry(0.68, 0.52, 0.05), M.gunmetal, [0.12, -0.04, 0.16]);
  for (let i = -2; i <= 2; i++) {
    addPartMesh(THREE, shutter, new THREE.BoxGeometry(0.54, 0.075, 0.025), M.brushedAlum, [0.12, -0.04 + i * 0.085, 0.175]);
  }
  root.add(shutter);

  // 7. Image_Sensor
  const sensor = makeSubAssembly(THREE, "Image_Sensor", [0, 0, -0.25], [0.12, -0.04, -0.02], false);
  addPartMesh(THREE, sensor, new THREE.BoxGeometry(0.72, 0.56, 0.05), M.pcbGreen, [0.12, -0.04, 0.0]);
  addPartMesh(THREE, sensor, new THREE.BoxGeometry(0.52, 0.36, 0.04), M.goldPin, [0.12, -0.04, 0.03]);
  addPartMesh(THREE, sensor, new THREE.BoxGeometry(0.44, 0.30, 0.03), M.siliconIridescent, [0.12, -0.04, 0.05]);
  root.add(sensor);

  // 8. Main_PCB
  const pcb = makeSubAssembly(THREE, "Main_PCB", [0, 0, -0.95], [0.35, -0.15, -0.22], false);
  addPartMesh(THREE, pcb, new THREE.BoxGeometry(1.18, 0.82, 0.04), M.pcbTeal, [0.10, -0.06, -0.20]);
  addPartMesh(THREE, pcb, new THREE.BoxGeometry(0.32, 0.32, 0.06), M.darkAlloy, [0.05, 0.05, -0.23]); // ISP processor
  addPartMesh(THREE, pcb, new THREE.BoxGeometry(0.24, 0.14, 0.05), M.silverChrome, [0.46, -0.18, -0.22]); // SD slot
  addPartMesh(THREE, pcb, new THREE.BoxGeometry(0.18, 0.18, 0.05), M.copperCoil, [-0.28, -0.22, -0.22]);
  root.add(pcb);

  // 9. Rear_LCD_Screen
  const lcd = makeSubAssembly(THREE, "Rear_LCD_Screen", [0, -0.05, -1.55], [0.15, -0.10, -0.45], true);
  addPartMesh(THREE, lcd, new THREE.BoxGeometry(1.16, 0.78, 0.06), M.darkAlloy, [0.16, -0.10, -0.44]);
  addPartMesh(THREE, lcd, new THREE.BoxGeometry(1.04, 0.66, 0.02), M.screenDark, [0.16, -0.10, -0.47]);
  root.add(lcd);

  // 10. Battery_Grip_Pack
  const batt = makeSubAssembly(THREE, "Battery_Grip_Pack", [-0.35, -0.95, 0], [-0.72, -0.42, 0.05], false);
  addPartMesh(THREE, batt, new THREE.BoxGeometry(0.34, 0.74, 0.38), M.polymerCyan, [-0.72, -0.18, 0.06]);
  addPartMesh(THREE, batt, new THREE.BoxGeometry(0.20, 0.06, 0.18), M.goldPin, [-0.72, 0.21, 0.06]);
  root.add(batt);

  return root;
}

function buildSmartwatchAssembly(THREE) {
  const root = new THREE.Group();
  const M = createStudioMaterials(THREE);

  // 1. Display_Glass (Curved beveled Sapphire Ion-X crystal + thin bezel lip)
  const glass = makeSubAssembly(THREE, "Display_Glass", [0, 0.92, 0], [-0.46, 0.27, -0.30], true);
  addPartMesh(THREE, glass, createExtrudedPlate(THREE, 1.14, 1.34, 0.05, 0.25, 0.025, 0.02, 4), M.glassOptic, [0, 0.26, 0]);
  addPartMesh(THREE, glass, createExtrudedPlate(THREE, 1.18, 1.38, 0.03, 0.26, 0.012, 0.01, 3), M.darkAlloy, [0, 0.23, 0]);
  root.add(glass);

  // 2. OLED_Panel (Rounded OLED stack + glowing activity rings + gold flex connector)
  const oled = makeSubAssembly(THREE, "OLED_Panel", [0, 0.62, 0], [0.44, 0.18, -0.25], false);
  addPartMesh(THREE, oled, createExtrudedPlate(THREE, 1.04, 1.24, 0.032, 0.21, 0.008, 0.006, 2), M.screenDark, [0, 0.18, 0]);
  addPartMesh(THREE, oled, new THREE.TorusGeometry(0.28, 0.024, 12, 32), M.redLed, [0, 0.202, 0], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, oled, new THREE.TorusGeometry(0.20, 0.022, 12, 32), M.emeraldLed, [0, 0.204, 0], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, oled, new THREE.TorusGeometry(0.12, 0.020, 12, 28), M.polymerCyan, [0, 0.206, 0], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, oled, new THREE.BoxGeometry(0.26, 0.018, 0.34), M.copperCoil, [0, 0.145, -0.44]);
  addPartMesh(THREE, oled, new THREE.BoxGeometry(0.24, 0.022, 0.08), M.goldPin, [0, 0.14, -0.28]);
  root.add(oled);

  // 3. Outer_Case (Curved Titanium unibody + recessed cavity + top/bottom lug bridges)
  const watchCase = makeSubAssembly(THREE, "Outer_Case", [0, 0, 0], [-0.60, 0.02, -0.10], true);
  addPartMesh(THREE, watchCase, createExtrudedPlate(THREE, 1.22, 1.42, 0.26, 0.28, 0.04, 0.035, 5), M.brushedAlum, [0, 0, 0]);
  addPartMesh(THREE, watchCase, createExtrudedPlate(THREE, 1.06, 1.24, 0.20, 0.22, 0.015, 0.015, 3), M.darkAlloy, [0, 0.01, 0]);
  addPartMesh(THREE, watchCase, createExtrudedPlate(THREE, 0.78, 0.18, 0.12, 0.06, 0.018, 0.015, 3), M.brushedAlum, [0, -0.02, -0.74]); // top lug bridge
  addPartMesh(THREE, watchCase, createExtrudedPlate(THREE, 0.78, 0.18, 0.12, 0.06, 0.018, 0.015, 3), M.brushedAlum, [0, -0.02, 0.74]);  // bottom lug bridge
  root.add(watchCase);

  // 4. Digital_Crown (Mounted horizontally on +X side of Titanium Case + knurled ridges + flush side button)
  const crown = makeSubAssembly(THREE, "Digital_Crown", [0.72, 0, 0], [0.74, 0.02, -0.24], false);
  addPartMesh(THREE, crown, new THREE.CylinderGeometry(0.052, 0.052, 0.16, 16), M.silverChrome, [0.64, 0.02, -0.24], [0, 0, Math.PI / 2]); // stem
  addPartMesh(THREE, crown, new THREE.CylinderGeometry(0.125, 0.125, 0.11, 24), M.brushedAlum, [0.72, 0.02, -0.24], [0, 0, Math.PI / 2]); // crown body
  addPartMesh(THREE, crown, new THREE.CylinderGeometry(0.072, 0.072, 0.02, 20), M.polymerCyan, [0.775, 0.02, -0.24], [0, 0, Math.PI / 2]); // recessed cap
  for (let k = 0; k < 12; k++) {
    const a = (k * Math.PI * 2) / 12;
    addPartMesh(THREE, crown, new THREE.BoxGeometry(0.085, 0.022, 0.022), M.silverChrome, [0.72, 0.02 + 0.124 * Math.cos(a), -0.24 + 0.124 * Math.sin(a)], [a, 0, 0]);
  }
  addPartMesh(THREE, crown, createExtrudedPlate(THREE, 0.08, 0.30, 0.09, 0.035, 0.015, 0.012, 3), M.gunmetal, [0.645, -0.02, 0.24]); // flush side button
  root.add(crown);

  // 5. SiP_Logic_Board (Beveled PCB + S-SiP RF shield + gold flex connectors)
  const sip = makeSubAssembly(THREE, "SiP_Logic_Board", [0, 0.28, 0], [-0.40, 0.06, -0.20], false);
  addPartMesh(THREE, sip, createExtrudedPlate(THREE, 0.90, 0.96, 0.04, 0.16, 0.008, 0.006, 2), M.pcbGreen, [0, 0.06, -0.06]);
  addPartMesh(THREE, sip, createExtrudedPlate(THREE, 0.44, 0.44, 0.045, 0.06, 0.01, 0.008, 2), M.silverChrome, [-0.14, 0.10, -0.10]);
  addPartMesh(THREE, sip, new THREE.BoxGeometry(0.24, 0.028, 0.14), M.goldPin, [0.24, 0.095, -0.28]); // gold flex connector 1
  addPartMesh(THREE, sip, new THREE.BoxGeometry(0.18, 0.028, 0.22), M.goldPin, [0.28, 0.095, 0.18]);  // gold flex connector 2
  addPartMesh(THREE, sip, new THREE.BoxGeometry(0.28, 0.018, 0.10), M.copperCoil, [0.36, 0.08, -0.24]); // crown flex ribbon
  root.add(sip);

  // 6. Battery_Cell (Beveled curved-corner Li-ion cell + copper BMS tab)
  const batt = makeSubAssembly(THREE, "Battery_Cell", [0, -0.26, 0], [0.34, -0.02, 0.20], false);
  addPartMesh(THREE, batt, createExtrudedPlate(THREE, 0.82, 0.68, 0.10, 0.12, 0.015, 0.012, 3), M.darkAlloy, [0.02, -0.02, 0.20]);
  addPartMesh(THREE, batt, new THREE.BoxGeometry(0.76, 0.03, 0.10), M.copperCoil, [0.02, 0.015, -0.14]);
  addPartMesh(THREE, batt, new THREE.BoxGeometry(0.14, 0.025, 0.08), M.goldPin, [0.28, 0.02, -0.16]);
  root.add(batt);

  // 7. Taptic_Engine (Beveled rectangular linear actuator + copper coil + tungsten mass)
  const taptic = makeSubAssembly(THREE, "Taptic_Engine", [0, -0.48, -0.28], [-0.32, -0.09, -0.34], false);
  addPartMesh(THREE, taptic, createExtrudedPlate(THREE, 0.78, 0.28, 0.10, 0.05, 0.012, 0.01, 2), M.gunmetal, [-0.04, -0.09, -0.34]);
  addPartMesh(THREE, taptic, new THREE.BoxGeometry(0.28, 0.08, 0.22), M.copperCoil, [0.10, -0.09, -0.34]);
  addPartMesh(THREE, taptic, new THREE.BoxGeometry(0.22, 0.085, 0.20), M.brushedAlum, [-0.20, -0.09, -0.34]);
  root.add(taptic);

  // 8. Optical_HR_Sensor (Ceramic backplate + copper wireless charging coil + multi-LED dome)
  const hr = makeSubAssembly(THREE, "Optical_HR_Sensor", [0, -0.78, 0], [0.32, -0.20, 0.05], false);
  addPartMesh(THREE, hr, new THREE.CylinderGeometry(0.42, 0.38, 0.08, 32), M.ceramicWhite, [0, -0.17, 0]);
  addPartMesh(THREE, hr, new THREE.TorusGeometry(0.32, 0.022, 12, 36), M.copperCoil, [0, -0.14, 0], [Math.PI / 2, 0, 0]); // wireless charging coil
  const domeGeom = new THREE.SphereGeometry(0.26, 28, 16, 0, Math.PI * 2, Math.PI * 0.5, Math.PI * 0.5);
  domeGeom.scale(1, 0.38, 1);
  addPartMesh(THREE, hr, domeGeom, M.screenDark, [0, -0.19, 0]);
  for (let k = 0; k < 4; k++) {
    const a = (k * Math.PI) / 2 + Math.PI / 4;
    const ledMat = k % 2 === 0 ? M.emeraldLed : M.redLed;
    addPartMesh(THREE, hr, new THREE.SphereGeometry(0.042, 14, 14), ledMat, [0.11 * Math.cos(a), -0.24, 0.11 * Math.sin(a)]);
  }
  addPartMesh(THREE, hr, new THREE.CylinderGeometry(0.045, 0.045, 0.025, 16), M.goldPin, [0, -0.245, 0]); // center photodiode
  root.add(hr);

  // 9. Watch_Strap (Articulated curved wrist-hugging links attached to top & bottom lugs)
  const strap = makeSubAssembly(THREE, "Watch_Strap", [0, 0, 0.42], [0, -0.16, 1.15], true);
  addPartMesh(THREE, strap, new THREE.CylinderGeometry(0.028, 0.028, 0.78, 12), M.silverChrome, [0, -0.02, 0.78], [0, 0, Math.PI / 2]); // bottom spring bar
  addPartMesh(THREE, strap, new THREE.CylinderGeometry(0.028, 0.028, 0.78, 12), M.silverChrome, [0, -0.02, -0.78], [0, 0, Math.PI / 2]); // top spring bar
  for (let i = 0; i < 4; i++) {
    const tilt = i * 0.24;
    const distZ = 0.89 + i * 0.23;
    const dropY = -0.04 - i * i * 0.045;
    addPartMesh(THREE, strap, createExtrudedPlate(THREE, 0.74, 0.22, 0.09, 0.05, 0.015, 0.012, 3), M.matteRubber, [0, dropY, distZ], [tilt, 0, 0]);
    addPartMesh(THREE, strap, createExtrudedPlate(THREE, 0.74, 0.22, 0.09, 0.05, 0.015, 0.012, 3), M.matteRubber, [0, dropY, -distZ], [-tilt, 0, 0]);
  }
  addPartMesh(THREE, strap, createExtrudedPlate(THREE, 0.78, 0.12, 0.11, 0.04, 0.015, 0.01, 2), M.brushedAlum, [0, -0.45, 1.56], [0.72, 0, 0]); // clasp buckle
  root.add(strap);

  return root;
}

function buildDeskFanAssembly(THREE) {
  const root = new THREE.Group();
  const M = createStudioMaterials(THREE);

  // 1. Protective_Grille
  const grille = makeSubAssembly(THREE, "Protective_Grille", [0, 0, 1.45], [0.52, 0.45, 0.35], true);
  addPartMesh(THREE, grille, new THREE.TorusGeometry(0.76, 0.032, 12, 40), M.silverChrome, [0, 0.18, 0.28]);
  addPartMesh(THREE, grille, new THREE.TorusGeometry(0.46, 0.018, 10, 32), M.brushedAlum, [0, 0.18, 0.36]);
  addPartMesh(THREE, grille, new THREE.CylinderGeometry(0.16, 0.16, 0.04, 24), M.darkAlloy, [0, 0.18, 0.40], [Math.PI / 2, 0, 0]);
  for (let k = 0; k < 8; k++) {
    const a = (k * Math.PI) / 4;
    addPartMesh(THREE, grille, new THREE.BoxGeometry(0.74, 0.018, 0.018), M.brushedAlum, [0.37 * Math.cos(a), 0.18 + 0.37 * Math.sin(a), 0.33], [0, 0, a]);
  }
  root.add(grille);

  // 2. Fan_Blades
  const blades = makeSubAssembly(THREE, "Fan_Blades", [0, 0, 0.85], [-0.40, 0.42, 0.22], false);
  addPartMesh(THREE, blades, new THREE.CylinderGeometry(0.13, 0.15, 0.18, 24), M.silverChrome, [0, 0.18, 0.20], [Math.PI / 2, 0, 0]);
  for (let k = 0; k < 5; k++) {
    const a = (k * Math.PI * 2) / 5;
    addPartMesh(THREE, blades, new THREE.BoxGeometry(0.52, 0.18, 0.026), M.polymerCyan, [0.34 * Math.cos(a), 0.18 + 0.34 * Math.sin(a), 0.20], [0.32, 0.15, a]);
  }
  root.add(blades);

  // 3. Rotor_Shaft
  const shaft = makeSubAssembly(THREE, "Rotor_Shaft", [0, 0, 0.35], [0, 0.18, 0.05], false);
  addPartMesh(THREE, shaft, new THREE.CylinderGeometry(0.045, 0.045, 0.66, 18), M.silverChrome, [0, 0.18, -0.02], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, shaft, new THREE.CylinderGeometry(0.14, 0.14, 0.22, 22), M.gunmetal, [0, 0.18, -0.16], [Math.PI / 2, 0, 0]); // squirrel-cage rotor
  addPartMesh(THREE, shaft, new THREE.TorusGeometry(0.08, 0.025, 10, 20), M.goldPin, [0, 0.18, 0.04]); // ball bearing
  root.add(shaft);

  // 4. Stator_Windings
  const stator = makeSubAssembly(THREE, "Stator_Windings", [0, 0.25, -0.25], [0.22, 0.24, -0.18], false);
  addPartMesh(THREE, stator, new THREE.TorusGeometry(0.21, 0.055, 12, 24), M.darkAlloy, [0, 0.18, -0.16]);
  for (let k = 0; k < 6; k++) {
    const a = (k * Math.PI) / 3;
    addPartMesh(THREE, stator, new THREE.BoxGeometry(0.11, 0.11, 0.16), M.copperCoil, [0.19 * Math.cos(a), 0.18 + 0.19 * Math.sin(a), -0.16], [0, 0, a]);
  }
  root.add(stator);

  // 5. Oscillation_Gearbox
  const gearbox = makeSubAssembly(THREE, "Oscillation_Gearbox", [0, 0, -0.85], [0, 0.18, -0.45], false);
  addPartMesh(THREE, gearbox, new THREE.BoxGeometry(0.28, 0.24, 0.22), M.gunmetal, [0, 0.18, -0.40]);
  addPartMesh(THREE, gearbox, new THREE.CylinderGeometry(0.12, 0.12, 0.06, 18), M.goldPin, [0, 0.05, -0.40]);
  addPartMesh(THREE, gearbox, new THREE.CylinderGeometry(0.06, 0.06, 0.16, 14), M.silverChrome, [0.06, 0.28, -0.40]); // pull knob
  root.add(gearbox);

  // 6. Front_Motor_Cowl
  const cowl = makeSubAssembly(THREE, "Front_Motor_Cowl", [0, 0.45, -1.25], [-0.25, 0.34, -0.22], true);
  addPartMesh(THREE, cowl, new THREE.CylinderGeometry(0.28, 0.22, 0.58, 24), M.darkAlloy, [0, 0.18, -0.24], [Math.PI / 2, 0, 0]);
  root.add(cowl);

  // 7. Support_Neck
  const neck = makeSubAssembly(THREE, "Support_Neck", [0, -0.45, 0], [0, -0.42, -0.05], false);
  addPartMesh(THREE, neck, new THREE.CylinderGeometry(0.09, 0.12, 0.86, 20), M.brushedAlum, [0, -0.46, -0.08]);
  addPartMesh(THREE, neck, new THREE.CylinderGeometry(0.12, 0.12, 0.18, 18), M.gunmetal, [0, -0.02, -0.08], [0, 0, Math.PI / 2]); // tilt joint
  root.add(neck);

  // 8. Weighted_Base
  const base = makeSubAssembly(THREE, "Weighted_Base", [0, -0.95, 0], [0.32, -0.88, 0.24], true);
  addPartMesh(THREE, base, new THREE.CylinderGeometry(0.62, 0.70, 0.16, 32), M.darkAlloy, [0, -0.94, 0.02]);
  addPartMesh(THREE, base, new THREE.BoxGeometry(0.36, 0.06, 0.24), M.gunmetal, [0, -0.84, 0.28]);
  for (let i = -1; i <= 1; i++) {
    addPartMesh(THREE, base, new THREE.BoxGeometry(0.06, 0.05, 0.08), i === 0 ? M.polymerCyan : M.ceramicWhite, [i * 0.10, -0.80, 0.28]);
  }
  root.add(base);

  // 9. Internal_Ballast
  const ballast = makeSubAssembly(THREE, "Internal_Ballast", [0, -1.45, 0], [-0.30, -0.98, 0.02], false);
  addPartMesh(THREE, ballast, new THREE.CylinderGeometry(0.46, 0.48, 0.08, 28), M.gunmetal, [0, -0.97, 0.02]);
  addPartMesh(THREE, ballast, new THREE.BoxGeometry(0.24, 0.04, 0.18), M.pcbGreen, [0, -0.91, 0.26]); // switch PCB
  root.add(ballast);

  return root;
}

function buildKeyboardAssembly(THREE) {
  const root = new THREE.Group();
  const M = createStudioMaterials(THREE);

  // 1. Keycaps_Array
  const keycaps = makeSubAssembly(THREE, "Keycaps_Array", [0, 1.35, 0], [-0.65, 0.22, -0.20], false);
  for (let r = 0; r < 4; r++) {
    const z = -0.30 + r * 0.20;
    for (let c = 0; c < 10; c++) {
      if (r === 3 && c >= 3 && c <= 6) continue;
      const x = -0.90 + c * 0.20;
      const mat = (c === 0 || c === 9) ? M.keycapAccent : M.keycapLight;
      addPartMesh(THREE, keycaps, new THREE.BoxGeometry(0.16, 0.09, 0.16), mat, [x, 0.20, z]);
    }
  }
  addPartMesh(THREE, keycaps, new THREE.BoxGeometry(0.76, 0.09, 0.16), M.polymerCyan, [-0.10, 0.20, 0.30]); // spacebar
  root.add(keycaps);

  // 2. Top_Bezel
  const topBezel = makeSubAssembly(THREE, "Top_Bezel", [0, 0.85, 0], [0.95, 0.12, 0.35], true);
  addPartMesh(THREE, topBezel, new THREE.BoxGeometry(2.26, 0.06, 0.10), M.brushedAlum, [0, 0.12, -0.48]);
  addPartMesh(THREE, topBezel, new THREE.BoxGeometry(2.26, 0.06, 0.10), M.brushedAlum, [0, 0.12, 0.48]);
  addPartMesh(THREE, topBezel, new THREE.BoxGeometry(0.12, 0.06, 0.86), M.brushedAlum, [-1.07, 0.12, 0]);
  addPartMesh(THREE, topBezel, new THREE.BoxGeometry(0.12, 0.06, 0.86), M.brushedAlum, [1.07, 0.12, 0]);
  root.add(topBezel);

  // 3. Mechanical_Switches
  const switches = makeSubAssembly(THREE, "Mechanical_Switches", [0, 0.52, 0], [0.35, 0.09, 0], false);
  for (let r = 0; r < 4; r++) {
    const z = -0.30 + r * 0.20;
    for (let c = 0; c < 10; c++) {
      const x = -0.90 + c * 0.20;
      addPartMesh(THREE, switches, new THREE.BoxGeometry(0.11, 0.07, 0.11), M.darkAlloy, [x, 0.09, z]);
      addPartMesh(THREE, switches, new THREE.BoxGeometry(0.05, 0.04, 0.05), M.polymerCyan, [x, 0.14, z]);
    }
  }
  root.add(switches);

  // 4. Stabilizer_Bars
  const stabs = makeSubAssembly(THREE, "Stabilizer_Bars", [0, 0.36, 0.35], [-0.10, 0.08, 0.30], false);
  addPartMesh(THREE, stabs, new THREE.BoxGeometry(0.64, 0.022, 0.022), M.goldPin, [-0.10, 0.09, 0.23]);
  addPartMesh(THREE, stabs, new THREE.BoxGeometry(0.06, 0.07, 0.10), M.keycapAccent, [-0.42, 0.09, 0.30]);
  addPartMesh(THREE, stabs, new THREE.BoxGeometry(0.06, 0.07, 0.10), M.keycapAccent, [0.22, 0.09, 0.30]);
  root.add(stabs);

  // 5. Switch_Plate
  const plate = makeSubAssembly(THREE, "Switch_Plate", [0, 0.16, 0], [0.75, 0.04, -0.25], false);
  addPartMesh(THREE, plate, new THREE.BoxGeometry(2.04, 0.03, 0.84), M.copperCoil, [0, 0.04, 0]);
  root.add(plate);

  // 6. Acoustic_Foam
  const foam = makeSubAssembly(THREE, "Acoustic_Foam", [0, -0.08, 0], [-0.75, 0.0, 0.25], false);
  addPartMesh(THREE, foam, new THREE.BoxGeometry(2.00, 0.03, 0.80), M.matteRubber, [0, 0.0, 0]);
  root.add(foam);

  // 7. HotSwap_PCB
  const pcb = makeSubAssembly(THREE, "HotSwap_PCB", [0, -0.35, 0], [-0.65, -0.05, -0.30], false);
  addPartMesh(THREE, pcb, new THREE.BoxGeometry(2.04, 0.035, 0.84), M.pcbTeal, [0, -0.05, 0]);
  addPartMesh(THREE, pcb, new THREE.BoxGeometry(0.24, 0.04, 0.18), M.darkAlloy, [-0.70, -0.02, -0.26]); // MCU
  addPartMesh(THREE, pcb, new THREE.BoxGeometry(0.14, 0.05, 0.10), M.silverChrome, [-0.88, -0.02, -0.40]); // USB-C
  root.add(pcb);

  // 8. Bottom_Chassis
  const bottom = makeSubAssembly(THREE, "Bottom_Chassis", [0, -0.75, 0], [0.45, -0.16, 0.20], true);
  addPartMesh(THREE, bottom, new THREE.BoxGeometry(2.26, 0.16, 0.98), M.darkAlloy, [0, -0.16, 0]);
  addPartMesh(THREE, bottom, new THREE.BoxGeometry(1.10, 0.04, 0.28), M.copperCoil, [0, -0.24, 0]); // brass weight bar
  root.add(bottom);

  // 9. Perimeter_Screws
  const screws = makeSubAssembly(THREE, "Perimeter_Screws", [0, -1.05, 0], [1.06, -0.14, 0.42], false);
  for (const sx of [-1.06, 0, 1.06]) {
    for (const sz of [-0.42, 0.42]) {
      addPartMesh(THREE, screws, new THREE.CylinderGeometry(0.025, 0.025, 0.14, 10), M.silverChrome, [sx, -0.12, sz]);
    }
  }
  root.add(screws);

  return root;
}

function buildPistonEngineAssembly(THREE) {
  const root = new THREE.Group();
  const M = createStudioMaterials(THREE);

  // 1. Cylinder_Head
  const head = makeSubAssembly(THREE, "Cylinder_Head", [0, 1.35, 0], [0, 0.95, 0], true);
  addPartMesh(THREE, head, new THREE.BoxGeometry(0.92, 0.28, 0.88), M.brushedAlum, [0, 0.86, 0]);
  addPartMesh(THREE, head, new THREE.CylinderGeometry(0.08, 0.08, 0.26, 16), M.ceramicWhite, [0, 1.12, 0]); // spark plug
  addPartMesh(THREE, head, new THREE.CylinderGeometry(0.04, 0.04, 0.10, 14), M.goldPin, [0, 1.28, 0]);
  root.add(head);

  // 2. Intake_Exhaust_Valves
  const valves = makeSubAssembly(THREE, "Intake_Exhaust_Valves", [0, 0.90, 0], [-0.24, 0.72, 0], false);
  for (const vx of [-0.22, 0.22]) {
    addPartMesh(THREE, valves, new THREE.CylinderGeometry(0.03, 0.03, 0.40, 12), M.silverChrome, [vx, 0.68, 0]);
    addPartMesh(THREE, valves, new THREE.CylinderGeometry(0.14, 0.04, 0.06, 18), M.copperCoil, [vx, 0.48, 0]);
    addPartMesh(THREE, valves, new THREE.TorusGeometry(0.08, 0.018, 8, 18), M.goldPin, [vx, 0.76, 0], [Math.PI / 2, 0, 0]);
  }
  root.add(valves);

  // 3. Cylinder_Block
  const block = makeSubAssembly(THREE, "Cylinder_Block", [0, 0.45, 0], [0.46, 0.35, 0], true);
  addPartMesh(THREE, block, new THREE.CylinderGeometry(0.42, 0.42, 0.86, 28, 1, true), M.gunmetal, [0, 0.30, 0]);
  for (let i = 0; i < 6; i++) {
    addPartMesh(THREE, block, new THREE.BoxGeometry(0.92, 0.035, 0.88), M.brushedAlum, [0, -0.02 + i * 0.13, 0]);
  }
  root.add(block);

  // 4. Piston_Crown
  const piston = makeSubAssembly(THREE, "Piston_Crown", [0, 0.35, 0.55], [0, 0.30, 0], false);
  addPartMesh(THREE, piston, new THREE.CylinderGeometry(0.32, 0.32, 0.36, 28), M.silverChrome, [0, 0.30, 0]);
  for (let i = 0; i < 3; i++) {
    addPartMesh(THREE, piston, new THREE.TorusGeometry(0.328, 0.012, 8, 28), M.goldPin, [0, 0.42 - i * 0.06, 0], [Math.PI / 2, 0, 0]);
  }
  addPartMesh(THREE, piston, new THREE.CylinderGeometry(0.06, 0.06, 0.56, 16), M.polymerCyan, [0, 0.24, 0], [0, 0, Math.PI / 2]); // wrist pin
  root.add(piston);

  // 5. Connecting_Rod
  const rod = makeSubAssembly(THREE, "Connecting_Rod", [0.45, 0, 0], [0.06, -0.10, 0], false);
  addPartMesh(THREE, rod, new THREE.BoxGeometry(0.12, 0.68, 0.10), M.copperCoil, [0, -0.08, 0]);
  addPartMesh(THREE, rod, new THREE.CylinderGeometry(0.14, 0.14, 0.14, 20), M.gunmetal, [0, -0.42, 0], [Math.PI / 2, 0, 0]);
  root.add(rod);

  // 6. Crankshaft
  const crank = makeSubAssembly(THREE, "Crankshaft", [0, -0.35, 0], [-0.25, -0.46, 0], false);
  addPartMesh(THREE, crank, new THREE.CylinderGeometry(0.08, 0.08, 1.10, 20), M.silverChrome, [0, -0.48, 0], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, crank, new THREE.BoxGeometry(0.42, 0.34, 0.08), M.darkAlloy, [0, -0.52, -0.16]); // counterweight web
  addPartMesh(THREE, crank, new THREE.BoxGeometry(0.42, 0.34, 0.08), M.darkAlloy, [0, -0.52, 0.16]);
  root.add(crank);

  // 7. Flywheel_Gear
  const flywheel = makeSubAssembly(THREE, "Flywheel_Gear", [0, 0, 0.95], [0, -0.48, 0.56], false);
  addPartMesh(THREE, flywheel, new THREE.CylinderGeometry(0.52, 0.52, 0.12, 32), M.gunmetal, [0, -0.48, 0.52], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, flywheel, new THREE.TorusGeometry(0.52, 0.03, 8, 28), M.goldPin, [0, -0.48, 0.52]);
  root.add(flywheel);

  // 8. Cam_Timing_Gears
  const cam = makeSubAssembly(THREE, "Cam_Timing_Gears", [0, 0, -0.90], [0.22, -0.42, -0.48], false);
  addPartMesh(THREE, cam, new THREE.CylinderGeometry(0.24, 0.24, 0.08, 24), M.copperCoil, [0.24, -0.36, -0.48], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, cam, new THREE.CylinderGeometry(0.14, 0.14, 0.08, 20), M.brushedAlum, [0, -0.48, -0.48], [Math.PI / 2, 0, 0]);
  root.add(cam);

  // 9. Crankcase_Housing
  const crankcase = makeSubAssembly(THREE, "Crankcase_Housing", [0, -0.95, 0], [-0.45, -0.62, 0], true);
  addPartMesh(THREE, crankcase, new THREE.CylinderGeometry(0.58, 0.60, 0.72, 28), M.darkAlloy, [0, -0.50, 0], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, crankcase, new THREE.BoxGeometry(1.16, 0.12, 0.94), M.gunmetal, [0, -0.94, 0]); // mounting base
  root.add(crankcase);

  return root;
}

function buildBicycleAssembly(THREE) {
  const root = new THREE.Group();
  const M = createStudioMaterials(THREE);

  // 1. Diamond_Frame
  const frame = makeSubAssembly(THREE, "Diamond_Frame", [0, 0.35, 0], [0.05, 0.25, 0], false);
  addPartMesh(THREE, frame, new THREE.CylinderGeometry(0.035, 0.035, 0.82, 16), M.polymerCyan, [0.04, 0.26, 0], [0, 0, 1.54]); // top tube
  addPartMesh(THREE, frame, new THREE.CylinderGeometry(0.035, 0.035, 0.74, 16), M.polymerCyan, [-0.26, -0.05, 0], [0, 0, 0.34]); // seat tube
  addPartMesh(THREE, frame, new THREE.CylinderGeometry(0.04, 0.04, 0.90, 16), M.polymerCyan, [0.16, -0.06, 0], [0, 0, -0.78]); // down tube
  addPartMesh(THREE, frame, new THREE.CylinderGeometry(0.025, 0.025, 0.68, 12), M.polymerCyan, [-0.46, -0.34, 0], [0, 0, 1.52]); // chainstay
  addPartMesh(THREE, frame, new THREE.CylinderGeometry(0.022, 0.022, 0.74, 12), M.polymerCyan, [-0.48, -0.06, 0], [0, 0, -0.72]); // seatstay
  root.add(frame);

  // 2. Front_Fork
  const fork = makeSubAssembly(THREE, "Front_Fork", [0.45, 0.25, 0], [0.58, 0.05, 0], false);
  addPartMesh(THREE, fork, new THREE.CylinderGeometry(0.03, 0.025, 0.74, 14), M.gunmetal, [0.62, -0.06, 0.06], [0, 0, 0.32]);
  addPartMesh(THREE, fork, new THREE.CylinderGeometry(0.03, 0.025, 0.74, 14), M.gunmetal, [0.62, -0.06, -0.06], [0, 0, 0.32]);
  root.add(fork);

  // 3. Handlebar_Cockpit
  const bars = makeSubAssembly(THREE, "Handlebar_Cockpit", [0.25, 0.75, 0], [0.48, 0.48, 0], false);
  addPartMesh(THREE, bars, new THREE.CylinderGeometry(0.025, 0.025, 0.24, 14), M.brushedAlum, [0.46, 0.36, 0], [0, 0, 0.30]);
  addPartMesh(THREE, bars, new THREE.CylinderGeometry(0.024, 0.024, 0.64, 14), M.silverChrome, [0.44, 0.46, 0], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, bars, new THREE.CylinderGeometry(0.034, 0.034, 0.14, 14), M.matteRubber, [0.44, 0.46, 0.28], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, bars, new THREE.CylinderGeometry(0.034, 0.034, 0.14, 14), M.matteRubber, [0.44, 0.46, -0.28], [Math.PI / 2, 0, 0]);
  root.add(bars);

  // 4. Saddle_Post
  const saddle = makeSubAssembly(THREE, "Saddle_Post", [-0.25, 0.75, 0], [-0.36, 0.45, 0], false);
  addPartMesh(THREE, saddle, new THREE.CylinderGeometry(0.022, 0.022, 0.22, 14), M.silverChrome, [-0.36, 0.34, 0], [0, 0, 0.34]);
  addPartMesh(THREE, saddle, new THREE.BoxGeometry(0.28, 0.07, 0.15), M.matteRubber, [-0.39, 0.45, 0]);
  root.add(saddle);

  // 5. Front_Wheel & 6. Rear_Wheel
  function addWheel(groupId, wx, ex) {
    const w = makeSubAssembly(THREE, groupId, [ex, -0.15, 0], [wx, -0.35, 0], false);
    addPartMesh(THREE, w, new THREE.TorusGeometry(0.44, 0.055, 12, 36), M.matteRubber, [wx, -0.35, 0]);
    addPartMesh(THREE, w, new THREE.TorusGeometry(0.39, 0.022, 10, 32), M.brushedAlum, [wx, -0.35, 0]);
    addPartMesh(THREE, w, new THREE.CylinderGeometry(0.05, 0.05, 0.12, 16), M.silverChrome, [wx, -0.35, 0], [Math.PI / 2, 0, 0]);
    for (let k = 0; k < 6; k++) {
      addPartMesh(THREE, w, new THREE.BoxGeometry(0.78, 0.012, 0.012), M.brushedAlum, [wx, -0.35, 0], [0, 0, (k * Math.PI) / 6]);
    }
    return w;
  }
  root.add(addWheel("Front_Wheel", 0.78, 0.75));
  root.add(addWheel("Rear_Wheel", -0.78, -0.75));

  // 7. Crankset_Chainring
  const crank = makeSubAssembly(THREE, "Crankset_Chainring", [0, -0.45, 0.35], [-0.14, -0.35, 0.08], false);
  addPartMesh(THREE, crank, new THREE.CylinderGeometry(0.15, 0.15, 0.03, 24), M.goldPin, [-0.14, -0.35, 0.06], [Math.PI / 2, 0, 0]);
  addPartMesh(THREE, crank, new THREE.BoxGeometry(0.04, 0.22, 0.03), M.silverChrome, [-0.14, -0.44, 0.09]);
  addPartMesh(THREE, crank, new THREE.BoxGeometry(0.12, 0.03, 0.09), M.matteRubber, [-0.14, -0.54, 0.13]);
  root.add(crank);

  // 8. Chain_Derailleur
  const chain = makeSubAssembly(THREE, "Chain_Derailleur", [-0.25, -0.55, 0.35], [-0.46, -0.35, 0.06], false);
  addPartMesh(THREE, chain, new THREE.BoxGeometry(0.64, 0.02, 0.02), M.goldPin, [-0.46, -0.22, 0.06]);
  addPartMesh(THREE, chain, new THREE.BoxGeometry(0.64, 0.02, 0.02), M.goldPin, [-0.46, -0.48, 0.06]);
  addPartMesh(THREE, chain, new THREE.BoxGeometry(0.07, 0.16, 0.05), M.gunmetal, [-0.76, -0.44, 0.08]); // derailleur cage
  root.add(chain);

  // 9. Bottom_Bracket
  const bb = makeSubAssembly(THREE, "Bottom_Bracket", [0, -0.65, -0.45], [-0.14, -0.35, -0.02], false);
  addPartMesh(THREE, bb, new THREE.CylinderGeometry(0.055, 0.055, 0.16, 18), M.copperCoil, [-0.14, -0.35, 0], [Math.PI / 2, 0, 0]);
  root.add(bb);

  return root;
}

function buildGenericDeviceAssembly(THREE) {
  const root = new THREE.Group();
  const M = createStudioMaterials(THREE);

  // 1. Front_Glass_Bezel
  const cover = makeSubAssembly(THREE, "Front_Glass_Bezel", [0, 1.15, 0], [0, 0.24, 0], true);
  addPartMesh(THREE, cover, new THREE.BoxGeometry(1.48, 0.05, 1.02), M.glassOptic, [0, 0.22, 0]);
  addPartMesh(THREE, cover, new THREE.BoxGeometry(1.54, 0.04, 1.08), M.brushedAlum, [0, 0.19, 0]);
  root.add(cover);

  // 2. Display_Module
  const disp = makeSubAssembly(THREE, "Display_Module", [0, 0.72, 0], [0.35, 0.14, 0], false);
  addPartMesh(THREE, disp, new THREE.BoxGeometry(1.36, 0.04, 0.90), M.screenDark, [0, 0.13, 0]);
  addPartMesh(THREE, disp, new THREE.BoxGeometry(0.24, 0.03, 0.14), M.polymerCyan, [0.46, 0.16, 0.30]);
  root.add(disp);

  // 3. Main_Logic_PCB
  const pcb = makeSubAssembly(THREE, "Main_Logic_PCB", [0, 0.25, 0], [-0.32, 0.05, -0.18], false);
  addPartMesh(THREE, pcb, new THREE.BoxGeometry(1.32, 0.04, 0.86), M.pcbGreen, [0, 0.04, 0]);
  addPartMesh(THREE, pcb, new THREE.BoxGeometry(0.34, 0.06, 0.34), M.darkAlloy, [-0.24, 0.08, -0.10]);
  addPartMesh(THREE, pcb, new THREE.BoxGeometry(0.22, 0.05, 0.18), M.silverChrome, [0.32, 0.07, -0.18]);
  root.add(pcb);

  // 4. Thermal_Heatsink
  const thermal = makeSubAssembly(THREE, "Thermal_Heatsink", [0, 0.45, -0.55], [0.18, 0.08, -0.28], false);
  addPartMesh(THREE, thermal, new THREE.BoxGeometry(0.58, 0.08, 0.14), M.copperCoil, [0.12, 0.08, -0.24]);
  for (let i = 0; i < 6; i++) {
    addPartMesh(THREE, thermal, new THREE.BoxGeometry(0.03, 0.12, 0.22), M.brushedAlum, [-0.10 + i * 0.09, 0.10, -0.24]);
  }
  root.add(thermal);

  // 5. Battery_Module
  const batt = makeSubAssembly(THREE, "Battery_Module", [0, -0.25, 0.35], [-0.20, -0.05, 0.22], false);
  addPartMesh(THREE, batt, new THREE.BoxGeometry(0.90, 0.10, 0.42), M.polymerCyan, [-0.18, -0.05, 0.20]);
  root.add(batt);

  // 6. Actuator_Speaker
  const act = makeSubAssembly(THREE, "Actuator_Speaker", [0.45, -0.30, 0], [0.46, -0.05, 0.20], false);
  addPartMesh(THREE, act, new THREE.CylinderGeometry(0.16, 0.18, 0.10, 22), M.copperCoil, [0.46, -0.05, 0.20]);
  root.add(act);

  // 7. Rear_Housing
  const rear = makeSubAssembly(THREE, "Rear_Housing", [0, -0.78, 0], [0, -0.18, 0], true);
  addPartMesh(THREE, rear, new THREE.BoxGeometry(1.56, 0.16, 1.10), M.darkAlloy, [0, -0.18, 0]);
  root.add(rear);

  // 8. Fastener_Screws
  const screws = makeSubAssembly(THREE, "Fastener_Screws", [0, -1.05, 0], [0.70, -0.18, 0.48], false);
  for (const sx of [-0.70, 0.70]) {
    for (const sz of [-0.46, 0.46]) {
      addPartMesh(THREE, screws, new THREE.CylinderGeometry(0.028, 0.028, 0.14, 10), M.silverChrome, [sx, -0.16, sz]);
    }
  }
  root.add(screws);

  return root;
}

function buildAssemblyByType(THREE, assemblyType) {
  switch (assemblyType) {
    case "camera":
      return buildCameraAssembly(THREE);
    case "smartwatch":
      return buildSmartwatchAssembly(THREE);
    case "desk_fan":
      return buildDeskFanAssembly(THREE);
    case "mechanical_keyboard":
      return buildKeyboardAssembly(THREE);
    case "piston_engine":
      return buildPistonEngineAssembly(THREE);
    case "bicycle":
      return buildBicycleAssembly(THREE);
    default:
      return buildGenericDeviceAssembly(THREE);
  }
}
