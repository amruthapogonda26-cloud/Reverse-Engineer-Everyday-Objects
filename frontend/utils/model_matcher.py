"""Backend-ready 3D assembly matcher and component-to-callout pin mapper.

Takes an object category / detected object name (from Phase 2 mock data now,
or from the Gemini Vision API in Phase 3) and maps the detected components onto
high-detail procedural Three.js sub-assemblies and 3D callout pins.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from data.mock_objects import ComponentItem

AssemblyType = Literal[
    "camera",
    "smartwatch",
    "desk_fan",
    "mechanical_keyboard",
    "piston_engine",
    "bicycle",
    "generic_device",
]


@dataclass(frozen=True)
class AssemblyPinSpec:
    """One interactive 3D sub-part & floating callout pin definition."""

    part_id: str
    mesh_group_id: str
    label: str
    one_line_function: str
    is_outer_shell: bool = False
    visibility: str = "visible"
    confidence_label: str = "High"


@dataclass(frozen=True)
class MatchedAssemblyPlan:
    """Complete matched 3D assembly specification passed to the Digital Twin viewer."""

    assembly_type: AssemblyType
    display_title: str
    badge_text: str
    pins: list[AssemblyPinSpec]
    is_exact_reconstruction: bool = False


# Canonical default part groups per 3D procedural assembly (used when no custom
# component matches or to map AI-detected components onto physical mesh groups).
_ASSEMBLY_CATALOG: dict[AssemblyType, tuple[str, list[dict[str, object]]]] = {
    "camera": (
        "DSLR / Mirrorless Camera Assembly",
        [
            {"group": "Top_Plate", "label": "TOP PLATE", "outer": True, "fn": "Houses mode dial, hot shoe mount, and shutter button.", "kw": ("top", "plate", "dial", "shutter button", "hot shoe")},
            {"group": "Outer_Chassis", "label": "MAGNESIUM BODY", "outer": True, "fn": "Rigid outer housing and ergonomic grip protecting internals.", "kw": ("body", "chassis", "housing", "grip", "case")},
            {"group": "Lens_Barrel", "label": "LENS BARREL", "outer": False, "fn": "Holds focus/zoom rings and aligns glass optics accurately.", "kw": ("barrel", "focus", "zoom", "mount", "ring")},
            {"group": "Optical_Elements", "label": "OPTICAL LENS", "outer": False, "fn": "Bends incoming light rays cleanly onto the sensor plane.", "kw": ("lens", "glass", "optic", "aperture", "iris")},
            {"group": "Shutter_Assembly", "label": "SHUTTER", "outer": False, "fn": "Precision curtain controlling exact light exposure duration.", "kw": ("shutter", "curtain", "mirror")},
            {"group": "Image_Sensor", "label": "CMOS SENSOR", "outer": False, "fn": "Converts focused photons into digital electrical signals.", "kw": ("sensor", "cmos", "ccd", "die")},
            {"group": "Main_PCB", "label": "PROCESSOR PCB", "outer": False, "fn": "Image processor board encoding RAW/JPEG data and autofocus.", "kw": ("pcb", "board", "processor", "chip", "circuit")},
            {"group": "Pentaprism_EVF", "label": "VIEWFINDER", "outer": False, "fn": "Optical prism or OLED viewfinder for framing the shot.", "kw": ("prism", "viewfinder", "evf", "eyepiece")},
            {"group": "Rear_LCD_Screen", "label": "REAR DISPLAY", "outer": True, "fn": "Displays live framing preview, histograms, and menus.", "kw": ("lcd", "screen", "display", "monitor")},
            {"group": "Battery_Grip_Pack", "label": "BATTERY PACK", "outer": False, "fn": "Rechargeable Li-ion cell powering motors, sensor, and screen.", "kw": ("battery", "power", "cell")},
        ],
    ),
    "smartwatch": (
        "Smartwatch / Precision Watch Assembly",
        [
            {"group": "Display_Glass", "label": "SAPPHIRE GLASS", "outer": True, "fn": "Scratch-resistant top crystal protecting the watch face.", "kw": ("glass", "crystal", "bezel", "dial", "lens")},
            {"group": "Outer_Case", "label": "TITANIUM CASE", "outer": True, "fn": "Water-resistant outer chassis holding internal electronics.", "kw": ("case", "bezel", "housing", "frame")},
            {"group": "OLED_Panel", "label": "OLED DISPLAY", "outer": False, "fn": "Ultra-thin luminous screen showing time, apps, and metrics.", "kw": ("oled", "screen", "display", "face", "hands")},
            {"group": "Digital_Crown", "label": "DIGITAL CROWN", "outer": False, "fn": "Rotating dial and encoder for scrolling and tactile clicks.", "kw": ("crown", "button", "knob", "stem")},
            {"group": "SiP_Logic_Board", "label": "LOGIC SIP PCB", "outer": False, "fn": "Miniaturized processor, memory, and wireless chip package.", "kw": ("pcb", "regulator", "quartz", "chip", "gear", "movement")},
            {"group": "Taptic_Engine", "label": "TAPTIC MOTOR", "outer": False, "fn": "Linear actuator producing crisp silent wrist vibrations.", "kw": ("taptic", "haptic", "motor", "vibration")},
            {"group": "Battery_Cell", "label": "LI-ION CELL", "outer": False, "fn": "Compact pouch battery powering sensors and wireless radios.", "kw": ("battery", "cell", "power", "spring")},
            {"group": "Optical_HR_Sensor", "label": "OPTICAL SENSOR", "outer": False, "fn": "LED emitters and photodiodes measuring heart rate and SpO2.", "kw": ("sensor", "heart", "optical", "back")},
            {"group": "Watch_Strap", "label": "WRIST BAND", "outer": True, "fn": "Flexible elastomer or link strap securing the watch cleanly.", "kw": ("strap", "band", "lug")},
        ],
    ),
    "desk_fan": (
        "Electric Motor & Desk Fan Assembly",
        [
            {"group": "Protective_Grille", "label": "SAFETY GRILLE", "outer": True, "fn": "Rigid wire cage shielding fingers while passing airflow.", "kw": ("grille", "cage", "guard", "wire")},
            {"group": "Fan_Blades", "label": "IMPELLER BLADES", "outer": False, "fn": "Pitched aerodynamic blades accelerating room air forward.", "kw": ("blade", "impeller", "rotor")},
            {"group": "Front_Motor_Cowl", "label": "MOTOR COWL", "outer": True, "fn": "Vented outer shell enclosing the stator and bearings.", "kw": ("cowl", "housing", "shroud", "cover")},
            {"group": "Stator_Windings", "label": "COPPER STATOR", "outer": False, "fn": "Copper coils generating a rotating magnetic drive field.", "kw": ("motor", "winding", "stator", "coil", "copper")},
            {"group": "Rotor_Shaft", "label": "DRIVE SHAFT", "outer": False, "fn": "Precision steel shaft on bearings spinning the impeller.", "kw": ("shaft", "bearing", "spindle")},
            {"group": "Oscillation_Gearbox", "label": "SWEEP GEARBOX", "outer": False, "fn": "Worm reduction gears converting fast spin into slow sweep.", "kw": ("oscillation", "gear", "worm", "sweep")},
            {"group": "Support_Neck", "label": "PIVOT NECK", "outer": False, "fn": "Vertical support column with notched tilt-angle hinge.", "kw": ("neck", "tilt", "joint", "stand", "column")},
            {"group": "Weighted_Base", "label": "CONTROL BASE", "outer": True, "fn": "Speed switch console and wide footprint keeping the fan upright.", "kw": ("base", "button", "switch", "control")},
            {"group": "Internal_Ballast", "label": "BALLAST WEIGHT", "outer": False, "fn": "Heavy bottom plate countering blade vibration and torque.", "kw": ("ballast", "weight", "plate")},
        ],
    ),
    "mechanical_keyboard": (
        "Mechanical Keyboard Assembly",
        [
            {"group": "Keycaps_Array", "label": "KEYCAPS", "outer": False, "fn": "Sculpted PBT/ABS caps guiding fingers onto switch stems.", "kw": ("keycap", "cap", "legend")},
            {"group": "Top_Bezel", "label": "TOP FRAME", "outer": True, "fn": "Machined outer bezel framing the key layout cleanly.", "kw": ("frame", "bezel", "case", "top")},
            {"group": "Mechanical_Switches", "label": "SPRING SWITCHES", "outer": False, "fn": "Individual spring switches closing metal contacts mid-press.", "kw": ("switch", "spring", "stem")},
            {"group": "Stabilizer_Bars", "label": "STABILIZERS", "outer": False, "fn": "Steel wire linkages keeping wide keys level without wobble.", "kw": ("stabilizer", "spacebar", "wire")},
            {"group": "Switch_Plate", "label": "MOUNT PLATE", "outer": False, "fn": "Rigid metal plate anchoring switches and shaping typing feel.", "kw": ("plate", "mount")},
            {"group": "Acoustic_Foam", "label": "DAMPING FOAM", "outer": False, "fn": "Porous acoustic layer reducing hollow case resonance.", "kw": ("foam", "damp", "pad")},
            {"group": "HotSwap_PCB", "label": "MATRIX PCB", "outer": False, "fn": "Row-column circuit board and MCU sending USB keystrokes.", "kw": ("pcb", "microcontroller", "circuit", "usb", "board")},
            {"group": "Bottom_Chassis", "label": "BOTTOM TRAY", "outer": True, "fn": "Weighted lower housing enclosing electronics and tilt feet.", "kw": ("bottom", "chassis", "tray", "housing")},
            {"group": "Perimeter_Screws", "label": "FASTENERS", "outer": False, "fn": "Hex socket screws clamping the top bezel and bottom tray.", "kw": ("screw", "fastener", "bolt")},
        ],
    ),
    "piston_engine": (
        "Single-Cylinder Piston Engine Assembly",
        [
            {"group": "Cylinder_Head", "label": "CYLINDER HEAD", "outer": True, "fn": "Seals combustion chamber and mounts spark plug and valves.", "kw": ("head", "spark", "plug", "combustion")},
            {"group": "Intake_Exhaust_Valves", "label": "VALVES & SPRINGS", "outer": False, "fn": "Poppet valves timing fresh air-fuel intake and exhaust.", "kw": ("valve", "spring", "intake", "exhaust")},
            {"group": "Cylinder_Block", "label": "CYLINDER BARREL", "outer": True, "fn": "Finned sleeve guiding the piston while shedding heat.", "kw": ("cylinder", "barrel", "fin", "block")},
            {"group": "Piston_Crown", "label": "PISTON & RINGS", "outer": False, "fn": "Reciprocating crown sealed by rings converting gas pressure.", "kw": ("piston", "ring", "crown", "pin")},
            {"group": "Connecting_Rod", "label": "CONNECTING ROD", "outer": False, "fn": "Forged link converting straight piston push into crank rotation.", "kw": ("rod", "conrod", "link")},
            {"group": "Crankshaft", "label": "CRANKSHAFT", "outer": False, "fn": "Counterweighted shaft turning rod thrust into output torque.", "kw": ("crankshaft", "crank", "journal")},
            {"group": "Flywheel_Gear", "label": "FLYWHEEL", "outer": False, "fn": "Heavy rotating disc smoothing torque pulses between strokes.", "kw": ("flywheel", "ring gear", "inertia")},
            {"group": "Cam_Timing_Gears", "label": "TIMING GEARS", "outer": False, "fn": "2:1 gear set synchronizing valve opening with piston stroke.", "kw": ("cam", "timing", "gear")},
            {"group": "Crankcase_Housing", "label": "CRANKCASE", "outer": True, "fn": "Lower oil-retaining housing supporting main crank bearings.", "kw": ("crankcase", "sump", "housing", "case")},
        ],
    ),
    "bicycle": (
        "Commuter Bicycle Assembly",
        [
            {"group": "Diamond_Frame", "label": "TRIANGLE FRAME", "outer": False, "fn": "Triangulated hollow tubes carrying rider and road loads.", "kw": ("frame", "triangle", "tube")},
            {"group": "Front_Fork", "label": "FRONT FORK", "outer": False, "fn": "Steered blades connecting handlebars to the front axle.", "kw": ("fork", "steerer")},
            {"group": "Handlebar_Cockpit", "label": "HANDLEBARS", "outer": False, "fn": "Provides steering leverage and mounts brake/shift controls.", "kw": ("handlebar", "stem", "grip", "steer")},
            {"group": "Front_Wheel", "label": "FRONT WHEEL", "outer": False, "fn": "Tensioned spokes and air tire cushioning steering contact.", "kw": ("front wheel", "front", "spoke", "tire")},
            {"group": "Rear_Wheel", "label": "REAR DRIVE WHEEL", "outer": False, "fn": "Propels the bike via tire traction and freewheel coasting.", "kw": ("rear wheel", "rear", "freewheel")},
            {"group": "Crankset_Chainring", "label": "CRANKSET", "outer": False, "fn": "Pedal levers turning the toothed front chainring.", "kw": ("crank", "pedal", "chainring")},
            {"group": "Chain_Derailleur", "label": "CHAIN & GEARS", "outer": False, "fn": "Roller chain transmitting torque to rear cassette sprockets.", "kw": ("chain", "derailleur", "sprocket", "drivetrain")},
            {"group": "Bottom_Bracket", "label": "CRANK BEARINGS", "outer": False, "fn": "Hidden sealed ball bearings letting pedals spin freely.", "kw": ("bearing", "bottom bracket", "bracket")},
            {"group": "Saddle_Post", "label": "SADDLE & POST", "outer": False, "fn": "Adjustable rider seat absorbing vertical road bumps.", "kw": ("saddle", "seat", "post")},
        ],
    ),
    "generic_device": (
        "Electronic / Electro-Thermal Device Assembly",
        [
            {"group": "Front_Glass_Bezel", "label": "OUTER COVER", "outer": True, "fn": "Protective top bezel / enclosure shielding internal parts.", "kw": ("cover", "glass", "lid", "reservoir", "tank", "carafe")},
            {"group": "Display_Module", "label": "INTERFACE PANEL", "outer": False, "fn": "Front user interface indicators, switches, or display.", "kw": ("control", "panel", "switch", "display", "button", "led")},
            {"group": "Main_Logic_PCB", "label": "CONTROL PCB", "outer": False, "fn": "Circuit board regulating timing, safety, and user inputs.", "kw": ("pcb", "board", "chip", "thermostat", "circuit")},
            {"group": "Thermal_Heatsink", "label": "THERMAL BLOCK", "outer": False, "fn": "Metal heat exchanger or heating element transferring thermal energy.", "kw": ("heat", "thermal", "boiler", "valve", "pump", "filter")},
            {"group": "Battery_Module", "label": "POWER MODULE", "outer": False, "fn": "Internal power supply or battery module feeding the circuit.", "kw": ("battery", "power", "supply")},
            {"group": "Actuator_Speaker", "label": "ACTUATOR MODULE", "outer": False, "fn": "Electro-mechanical actuator, buzzer, or valve mechanism.", "kw": ("speaker", "actuator", "basket", "drip")},
            {"group": "Rear_Housing", "label": "MAIN HOUSING", "outer": True, "fn": "Rigid lower body anchoring all internal modules safely.", "kw": ("housing", "body", "base", "case", "shell")},
            {"group": "Fastener_Screws", "label": "FASTENERS", "outer": False, "fn": "Precision screws clamping the enclosure halves securely.", "kw": ("screw", "fastener", "clip")},
        ],
    ),
}


def detect_assembly_type(object_name: str, category: str = "") -> AssemblyType:
    """Resolve an object name + category to the best matching 3D CAD assembly."""
    text = f"{object_name} {category}".lower()
    if any(k in text for k in ("camera", "dslr", "mirrorless", "slr", "camcorder")):
        return "camera"
    if any(k in text for k in ("smartwatch", "watch", "clock", "timekeep", "chronograph")):
        return "smartwatch"
    if any(k in text for k in ("fan", "blower", "impeller", "electric motor")):
        return "desk_fan"
    if any(k in text for k in ("keyboard", "keycap", "keypad")):
        return "mechanical_keyboard"
    if any(k in text for k in ("piston", "engine", "combustion", "cylinder", "crankshaft")):
        return "piston_engine"
    if any(k in text for k in ("bicycle", "bike", "cycle", "tricycle")):
        return "bicycle"
    return "generic_device"


def _shorten_label(name: str) -> str:
    cleaned = name.replace("&", "").strip()
    words = [w for w in cleaned.split() if len(w) > 1][:2]
    return " ".join(words).upper()[:18] if words else name[:16].upper()


def match_object_to_3d_assembly(
    object_name: str,
    category: str = "",
    components: list[ComponentItem] | None = None,
) -> MatchedAssemblyPlan:
    """Map an object and its detected components onto a multi-part 3D assembly & pins.

    In Phase 3+, our Gemini Vision API outputs populate ``components`` directly
    and this matcher assigns each AI-detected part to the closest 3D callout pin.
    """
    assembly_type = detect_assembly_type(object_name, category)
    display_title, raw_specs = _ASSEMBLY_CATALOG[assembly_type]

    remaining_comps = list(components or [])
    used_comp_ids: set[str] = set()
    pins: list[AssemblyPinSpec] = []

    for idx, spec in enumerate(raw_specs):
        group_id = str(spec["group"])
        keywords = tuple(str(k).lower() for k in spec["kw"])  # type: ignore[arg-type]
        matched_comp: ComponentItem | None = None

        # 1. Exact node reference match first
        for comp in remaining_comps:
            if comp.id not in used_comp_ids and comp.model_node_ref == group_id:
                matched_comp = comp
                break

        # 2. Keyword semantic match against AI/mock component name + plain English
        if matched_comp is None:
            for comp in remaining_comps:
                if comp.id in used_comp_ids:
                    continue
                haystack = f"{comp.name} {comp.short_tag} {comp.plain_english}".lower()
                if any(kw in haystack for kw in keywords):
                    matched_comp = comp
                    break

        if matched_comp is not None:
            used_comp_ids.add(matched_comp.id)
            pins.append(
                AssemblyPinSpec(
                    part_id=matched_comp.id,
                    mesh_group_id=group_id,
                    label=_shorten_label(matched_comp.name),
                    one_line_function=matched_comp.plain_english,
                    is_outer_shell=bool(spec["outer"]),
                    visibility=matched_comp.visibility,
                    confidence_label=f"{matched_comp.confidence} ({matched_comp.confidence_pct}%)",
                )
            )
        else:
            pins.append(
                AssemblyPinSpec(
                    part_id=f"3d_{group_id.lower()}_{idx}",
                    mesh_group_id=group_id,
                    label=str(spec["label"]),
                    one_line_function=str(spec["fn"]),
                    is_outer_shell=bool(spec["outer"]),
                    visibility="inferred" if not spec["outer"] else "visible",
                    confidence_label="Reference CAD Part",
                )
            )

    return MatchedAssemblyPlan(
        assembly_type=assembly_type,
        display_title=display_title,
        badge_text="Interactive 3D Reference Assembly — mapped to detected object category",
        pins=pins,
        is_exact_reconstruction=False,
    )
