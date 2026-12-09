"""Rich, student-friendly educational mock datasets and Phase 2 demo responders.

All schemas align with docs/SRS.md Section 5.1 so Phase 3 Vision LLM integration
and Phase 4 PostgreSQL persistence can plug in cleanly without UI rewrites.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal
import zlib

ROOT_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT_DIR / "assets" / "models"
IMAGES_DIR = ROOT_DIR / "assets" / "images"

VisibilityType = Literal["visible", "inferred"]
ConfidenceType = Literal["High", "Medium", "Low"]
DifficultyType = Literal["Beginner", "Intermediate", "Advanced"]
ModelSourceType = Literal["demo_placeholder", "matched_library", "ai_generated"]


@dataclass(frozen=True)
class ModelAssetConfig:
    """Decoupled descriptor for the interactive 3D viewer.

    Designed so Phase 2 demo GLB assets, Phase 3 curated library matching,
    and future AI image-to-3D generation APIs share one contract.
    """

    source_type: ModelSourceType
    asset_path: str
    label: str
    note: str
    is_exact_reconstruction: bool = False
    supports_node_selection: bool = True


@dataclass(frozen=True)
class ComponentItem:
    """Single component entry inside an object's reverse-engineering breakdown."""

    id: str
    name: str
    icon: str
    short_tag: str
    visibility: VisibilityType
    confidence: ConfidenceType
    confidence_pct: int
    difficulty: DifficultyType
    plain_english: str
    analogy: str
    purpose: str
    working_principle: str
    likely_materials: list[str]
    material_notes: str
    uncertainty_note: str
    model_node_ref: str | None = None


@dataclass(frozen=True)
class WorkingStep:
    """One sequential step explaining how the object operates."""

    step_number: int
    title: str
    description: str
    analogy: str
    student_takeaway: str
    energy_flow: str
    involved_component_ids: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ObjectAnalysis:
    """Complete structured breakdown of an analyzed everyday object."""

    object_id: str
    object_name: str
    category: str
    difficulty_level: DifficultyType
    summary: str
    plain_english_intro: str
    identification_confidence: ConfidenceType
    identification_confidence_pct: int
    reference_image_path: str
    model_asset: ModelAssetConfig
    components: list[ComponentItem]
    working_steps: list[WorkingStep]
    starter_questions: list[str]
    is_mock_for_upload: bool = False


def get_demo_objects() -> dict[str, ObjectAnalysis]:
    """Return built-in educational demo analyses keyed by object_id."""
    desk_fan = ObjectAnalysis(
        object_id="desk_fan",
        object_name="Oscillating Electric Desk Fan",
        category="Home Appliance • Electromechanical",
        difficulty_level="Beginner",
        summary=(
            "A compact tabletop cooling fan that turns wall electricity into smooth spinning "
            "motion and pushes a steady breeze across the room."
        ),
        plain_english_intro=(
            "At heart, a desk fan is just a hidden electric motor spinning angled plastic paddles "
            "inside a safety cage."
        ),
        identification_confidence="High",
        identification_confidence_pct=96,
        reference_image_path=str(IMAGES_DIR / "desk_fan.png"),
        model_asset=ModelAssetConfig(
            source_type="demo_placeholder",
            asset_path=str(MODELS_DIR / "desk_fan.glb"),
            label="Desk Fan Demo 3D Model (.glb)",
            note=(
                "Reference 3D model for spinning and inspecting angles. It is an illustrative demo "
                "shape—not an exact 3D scan of the uploaded photograph."
            ),
            is_exact_reconstruction=False,
            supports_node_selection=True,
        ),
        components=[
            ComponentItem(
                id="fan_blades",
                name="Angled Fan Blades",
                icon=":material/mode_fan:",
                short_tag="Air Pusher",
                visibility="visible",
                confidence="High",
                confidence_pct=97,
                difficulty="Beginner",
                plain_english="Tilted paddles that scoop and push room air forward toward you.",
                analogy="Think of these like tiny airplane wings spinning in a circle, pushing air forward instead of lifting a plane.",
                purpose="Accelerates still room air into a focused cooling breeze.",
                working_principle=(
                    "Because each blade is tilted at an angle (pitch), spinning pushes air molecules "
                    "forward while pulling fresh air in from behind the cage."
                ),
                likely_materials=["ABS Plastic", "Polypropylene"],
                material_notes="Light molded plastic lets the motor spin up fast and reduces injury risk.",
                uncertainty_note="Visible right through the front cage; exact plastic blend is estimated.",
                model_node_ref="Fan_Blades",
            ),
            ComponentItem(
                id="protective_grille",
                name="Safety Wire Cage",
                icon=":material/shield:",
                short_tag="Finger Guard",
                visibility="visible",
                confidence="High",
                confidence_pct=98,
                difficulty="Beginner",
                plain_english="A stiff metal net that keeps fingers out while letting air pass freely.",
                analogy="Think of this like a sports goal net—strong enough to block hands, open enough for wind to pass right through.",
                purpose="Prevents fingers, hair, or loose items from hitting spinning blades.",
                working_principle=(
                    "Circular rings and radial spokes create a rigid dome with wide gaps so airflow "
                    "barely slows down."
                ),
                likely_materials=["Powder-Coated Steel", "Chrome-Plated Wire"],
                material_notes="Thin steel wire stays stiff without blocking much air.",
                uncertainty_note="Directly visible in the photo; coating type is a best visual estimate.",
                model_node_ref="Protective_Grille",
            ),
            ComponentItem(
                id="control_base",
                name="Weighted Base & Buttons",
                icon=":material/toggle_on:",
                short_tag="Stand & Speed Switch",
                visibility="visible",
                confidence="High",
                confidence_pct=95,
                difficulty="Beginner",
                plain_english="Keeps the fan from tipping over and lets you pick Low, Medium, or High speed.",
                analogy="Think of this like a heavy lamp stand with a dimmer switch built into its foot.",
                purpose="Anchors the fan upright and routes power to adjust blade speed.",
                working_principle=(
                    "Pressing a button sends electricity through different motor coil paths, changing "
                    "how strongly the motor spins."
                ),
                likely_materials=["ABS Plastic Shell", "Hidden Steel Weight"],
                material_notes="A heavy plate is usually tucked inside the plastic base to stop wobble.",
                uncertainty_note="Outer buttons are visible; the internal ballast weight is inferred.",
                model_node_ref="Control_Base",
            ),
            ComponentItem(
                id="support_neck",
                name="Pivot Neck & Tilt Joint",
                icon=":material/straighten:",
                short_tag="Height & Tilt",
                visibility="visible",
                confidence="High",
                confidence_pct=93,
                difficulty="Beginner",
                plain_english="Connects the fan head to the base and lets you aim the breeze up or down.",
                analogy="Think of this like a stiff human neck that holds your head up and lets you nod.",
                purpose="Supports the motor head and holds your chosen vertical tilt angle.",
                working_principle=(
                    "A rigid column meets a notched friction hinge that locks the fan head in place."
                ),
                likely_materials=["Reinforced ABS or Aluminum", "Steel Bolt"],
                material_notes="Needs enough stiffness to carry motor weight without vibrating.",
                uncertainty_note="Outer column is visible; internal hinge spring/notches are inferred.",
                model_node_ref="Support_Neck",
            ),
            ComponentItem(
                id="motor_windings",
                name="Electric Motor & Copper Coils",
                icon=":material/electric_bolt:",
                short_tag="Hidden Powerhouse",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=78,
                difficulty="Intermediate",
                plain_english="The hidden engine that turns electricity into spinning force.",
                analogy="Think of this like invisible magnetic hands pushing a merry-go-round nonstop.",
                purpose="Spins the central metal shaft connected to the fan blades.",
                working_principle=(
                    "Electricity flowing through copper coils creates a rotating magnetic field that "
                    "pulls the inner metal rotor into continuous spin."
                ),
                likely_materials=["Copper Wire", "Silicon Steel Core"],
                material_notes="Standard tabletop fans usually use compact AC induction motors.",
                uncertainty_note=(
                    "Hidden inside the rear cover—inferred from typical desk fans and cannot be seen in a photo."
                ),
                model_node_ref="Motor_Housing",
            ),
            ComponentItem(
                id="oscillation_gearbox",
                name="Side-to-Side Sweeping Gears",
                icon=":material/settings:",
                short_tag="Sweep Mechanism",
                visibility="inferred",
                confidence="Low",
                confidence_pct=58,
                difficulty="Intermediate",
                plain_english="Tiny hidden gears that slowly swing the fan head left and right.",
                analogy="Think of this like a windshield wiper linkage—fast spinning slows down into a gentle back-and-forth sweep.",
                purpose="Spreads cool air across a wider area instead of blowing in one spot.",
                working_principle=(
                    "A screw-like worm gear on the motor shaft drives reduction gears and a small "
                    "crank arm to swing the head smoothly."
                ),
                likely_materials=["Nylon / POM Plastic Gears", "Steel Pin"],
                material_notes="Self-lubricating nylon keeps small gears quiet.",
                uncertainty_note=(
                    "Uncertain from one front photo—only present if this specific fan has an oscillation knob."
                ),
                model_node_ref="Motor_Housing",
            ),
        ],
        working_steps=[
            WorkingStep(
                step_number=1,
                title="You Pick a Speed on the Base",
                description=(
                    "Pressing Low, Medium, or High closes an electrical switch and controls how much "
                    "power reaches the motor."
                ),
                analogy="Like opening a garden hose valve halfway or all the way.",
                student_takeaway="The buttons simply control how much electrical push enters the motor.",
                energy_flow="Finger Press -> Electrical Power Control",
                involved_component_ids=["control_base"],
            ),
            WorkingStep(
                step_number=2,
                title="Magnets Spin the Hidden Motor Shaft",
                description=(
                    "Inside the back cover, electricity creates moving magnetic fields in copper coils "
                    "that force the center shaft to spin rapidly."
                ),
                analogy="Like holding two magnets near each other so one chases the other in a circle.",
                student_takeaway="Electricity becomes spinning motion inside the hidden motor.",
                energy_flow="Electricity -> Spinning Shaft",
                involved_component_ids=["motor_windings"],
            ),
            WorkingStep(
                step_number=3,
                title="Tilted Blades Push Air Forward",
                description=(
                    "As the shaft spins the angled blades, each blade slices air forward, creating a "
                    "cool breeze in front and drawing fresh air from behind."
                ),
                analogy="Like rowing a boat—angled paddles push water back, while fan blades push air forward.",
                student_takeaway="Blade tilt is what turns spinning into forward wind.",
                energy_flow="Spinning Shaft -> Forward Breeze",
                involved_component_ids=["fan_blades", "protective_grille"],
            ),
            WorkingStep(
                step_number=4,
                title="Optional Side-to-Side Sweep",
                description=(
                    "When oscillation is switched on, tiny rear gears slow down the motor's fast spin "
                    "and gently swing the fan head left and right."
                ),
                analogy="Like a slow-motion gear train turning a fast wheel into a gentle wave.",
                student_takeaway="Gears trade high speed for slow, wide sweeping motion.",
                energy_flow="Fast Spin -> Slow Side-to-Side Sweep",
                involved_component_ids=["oscillation_gearbox", "support_neck"],
            ),
            WorkingStep(
                step_number=5,
                title="Base & Cage Keep Operation Safe",
                description=(
                    "The heavy base absorbs vibration so the fan stays steady on your desk, while the "
                    "metal grille keeps hands safely away from moving blades."
                ),
                analogy="Like a helmet and sturdy shoes working together during a bike ride.",
                student_takeaway="Good engineering pairs motion with stability and user safety.",
                energy_flow="Stability & Safety Protection",
                involved_component_ids=["control_base", "protective_grille"],
            ),
        ],
        starter_questions=[
            "Why are fan blades tilted instead of flat?",
            "Which parts are hidden inside and only guessed?",
            "How do the speed buttons make the fan go faster?",
            "Why are the blades plastic while the cage is metal?",
        ],
    )

    bicycle = ObjectAnalysis(
        object_id="bicycle",
        object_name="Commuter Bicycle",
        category="Transport • Mechanical Machine",
        difficulty_level="Beginner",
        summary=(
            "A human-powered two-wheeler that multiplies leg force through a chain and gears, "
            "supported by a super-strong triangle frame and spoked wheels."
        ),
        plain_english_intro=(
            "A bicycle is a clever bundle of levers, triangles, and a roller chain that turn leg "
            "pushes into smooth forward speed."
        ),
        identification_confidence="High",
        identification_confidence_pct=98,
        reference_image_path=str(IMAGES_DIR / "bicycle.png"),
        model_asset=ModelAssetConfig(
            source_type="demo_placeholder",
            asset_path=str(MODELS_DIR / "bicycle_demo.glb"),
            label="Bicycle Demo 3D Model (.glb)",
            note=(
                "Illustrative 3D bicycle model for exploring layout and parts—gear count, brakes, "
                "and frame sizing differ from your exact photo."
            ),
            is_exact_reconstruction=False,
            supports_node_selection=True,
        ),
        components=[
            ComponentItem(
                id="diamond_frame",
                name="Double-Triangle Frame",
                icon=":material/pedal_bike:",
                short_tag="Strong Skeleton",
                visibility="visible",
                confidence="High",
                confidence_pct=98,
                difficulty="Beginner",
                plain_english="Hollow metal tubes welded into triangles so the bike stays light yet rigid.",
                analogy="Think of this like a steel bridge truss—triangles refuse to bend or collapse under weight.",
                purpose="Holds your weight and connects the wheels, handlebars, seat, and pedals.",
                working_principle=(
                    "Two triangles share forces cleanly along the tubes instead of letting them bend "
                    "or snap."
                ),
                likely_materials=["Aluminum Alloy", "Chromoly Steel"],
                material_notes="Hollow tubes are almost as strong as solid bars while weighing far less.",
                uncertainty_note="Directly visible; exact metal alloy or carbon fiber grade requires inspection.",
                model_node_ref="Diamond_Frame",
            ),
            ComponentItem(
                id="crankset_drivetrain",
                name="Pedals, Chain & Gears",
                icon=":material/settings:",
                short_tag="Power Mover",
                visibility="visible",
                confidence="High",
                confidence_pct=96,
                difficulty="Beginner",
                plain_english="Carries your pedaling power from the front crank back to the rear wheel.",
                analogy="Think of this like a conveyor belt with metal teeth that never slips when you push hard.",
                purpose="Transfers and multiplies pedaling force to drive the rear tire.",
                working_principle=(
                    "Pushing the pedal turns a toothed front gear, pulling the chain tight to spin the "
                    "smaller rear sprocket."
                ),
                likely_materials=["Hardened Steel Chain", "Aluminum Crank Arms"],
                material_notes="Steel teeth and chain rollers resist wear from grit and high tension.",
                uncertainty_note="Chain and front ring are visible; multi-gear derailleur details may be partial.",
                model_node_ref="Crankset_Drivetrain",
            ),
            ComponentItem(
                id="front_wheel",
                name="Front Wheel & Fork",
                icon=":material/tire_repair:",
                short_tag="Steering & Cushion",
                visibility="visible",
                confidence="High",
                confidence_pct=97,
                difficulty="Beginner",
                plain_english="Steers where you go and absorbs road bumps with an air-filled tire.",
                analogy="Think of wire spokes like tight umbrella ribs holding a light wheel perfectly round.",
                purpose="Supports front load, rolls smoothly, and turns the bike.",
                working_principle=(
                    "Thin spokes pull inward evenly all around the rim while rubber tires grip the road."
                ),
                likely_materials=["Aluminum Rim", "Steel Spokes", "Rubber Tire"],
                material_notes="Tensioned thin spokes keep the wheel light enough to steer easily.",
                uncertainty_note="Visible in photo; inner tube vs. tubeless tire setup cannot be seen.",
                model_node_ref="Front_Wheel",
            ),
            ComponentItem(
                id="rear_wheel",
                name="Rear Drive Wheel",
                icon=":material/tire_repair:",
                short_tag="Forward Push",
                visibility="visible",
                confidence="High",
                confidence_pct=97,
                difficulty="Beginner",
                plain_english="Pushes backward against the ground so the bicycle rolls forward.",
                analogy="Think of this like your back foot pushing off the ground when you sprint.",
                purpose="Turns chain pull into forward traction and lets you coast without pedaling.",
                working_principle=(
                    "A hidden one-way ratchet inside the hub locks when you pedal and clicks freely when "
                    "you coast."
                ),
                likely_materials=["Aluminum Rim", "Steel Spokes", "Rubber Tire"],
                material_notes="Carries roughly 60% of the rider's weight.",
                uncertainty_note="Wheel is visible; internal ratchet pawls inside the hub are inferred.",
                model_node_ref="Rear_Wheel",
            ),
            ComponentItem(
                id="handlebar_stem",
                name="Handlebars & Stem",
                icon=":material/tune:",
                short_tag="Steering Bar",
                visibility="visible",
                confidence="High",
                confidence_pct=95,
                difficulty="Beginner",
                plain_english="Gives your hands wide leverage to steer smoothly and stay balanced.",
                analogy="Think of this like a long wrench handle—wider grips make turning easier and steadier.",
                purpose="Steers the front fork and mounts brakes or gear shifters.",
                working_principle=(
                    "Turning the bar twists a tube inside smooth frame bearings to angle the front wheel."
                ),
                likely_materials=["Aluminum Tube", "Rubber Grips"],
                material_notes="Soft rubber grips stop hands from slipping and damp road buzz.",
                uncertainty_note="Visible in photo; hidden steering bearings inside the frame tube are inferred.",
                model_node_ref="Handlebar_Stem",
            ),
            ComponentItem(
                id="bottom_bracket_bearings",
                name="Crank Ball Bearings",
                icon=":material/radio_button_checked:",
                short_tag="Friction Saver",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=74,
                difficulty="Intermediate",
                plain_english="Hidden greased steel balls that let the pedals spin with almost zero drag.",
                analogy="Think of trying to slide a heavy box vs. rolling it on marbles—bearings are the marbles.",
                purpose="Lets the pedal axle spin smoothly even when you stand up and pedal hard.",
                working_principle=(
                    "Hard steel balls roll smoothly inside greased rings inside the frame's bottom shell."
                ),
                likely_materials=["Hardened Bearing Steel", "Grease & Rubber Seals"],
                material_notes="Rubber seals block mud and rainwater from ruining the bearings.",
                uncertainty_note="Completely hidden inside the bottom frame tube—inferred from standard bike design.",
                model_node_ref="Crankset_Drivetrain",
            ),
        ],
        working_steps=[
            WorkingStep(
                step_number=1,
                title="Your Legs Push the Pedal Levers",
                description=(
                    "Pushing down on the pedals turns the crank arms smoothly on hidden ball bearings."
                ),
                analogy="Like turning a heavy wrench to get extra twisting strength.",
                student_takeaway="Pedal arms act as rotating levers to multiply your leg force.",
                energy_flow="Leg Push -> Rotating Crank Force",
                involved_component_ids=["crankset_drivetrain", "bottom_bracket_bearings"],
            ),
            WorkingStep(
                step_number=2,
                title="The Chain Carries Force Backwards",
                description=(
                    "The front toothed gear pulls the roller chain tight, delivering power straight to "
                    "the rear wheel hub."
                ),
                analogy="Like pulling on a rope connected to a pulley at the back of the bike.",
                student_takeaway="Roller chains transfer strong twisting force without slipping.",
                energy_flow="Crank Force -> Tight Chain Pull",
                involved_component_ids=["crankset_drivetrain"],
            ),
            WorkingStep(
                step_number=3,
                title="The Rear Tire Grips & Pushes Forward",
                description=(
                    "The chain spins the rear wheel; rubber tire friction pushes backward on the road, "
                    "propelling you forward."
                ),
                analogy="Like swimming—pushing water backward moves your body forward.",
                student_takeaway="Road grip (static friction) is what actually moves the bike ahead.",
                energy_flow="Wheel Spin -> Forward Motion",
                involved_component_ids=["rear_wheel"],
            ),
            WorkingStep(
                step_number=4,
                title="Triangle Frame Shares the Load",
                description=(
                    "Rider weight and bumpy road shocks travel safely through the triangulated tubes "
                    "to both tires."
                ),
                analogy="Like a lightweight crane boom built out of rigid triangles.",
                student_takeaway="Triangles are engineering's favorite shape for strength without weight.",
                energy_flow="Rider Load -> Balanced Frame Support",
                involved_component_ids=["diamond_frame", "front_wheel", "rear_wheel"],
            ),
            WorkingStep(
                step_number=5,
                title="Steering Keeps You Balanced",
                description=(
                    "Gentle handlebar turns steer the front wheel back under your center of weight so "
                    "the bike naturally stays upright while rolling."
                ),
                analogy="Like balancing a broomstick on your palm by moving your hand underneath it.",
                student_takeaway="Steering isn't just for corners—tiny turns constantly keep you upright.",
                energy_flow="Handlebar Turn -> Dynamic Balance",
                involved_component_ids=["handlebar_stem", "front_wheel"],
            ),
        ],
        starter_questions=[
            "Why is a bicycle frame shaped like two triangles?",
            "Which parts are hidden inside and only inferred?",
            "How do bearings help the pedals spin so easily?",
            "Why can you stop pedaling and still coast forward?",
        ],
    )

    mechanical_keyboard = ObjectAnalysis(
        object_id="mechanical_keyboard",
        object_name="Mechanical Keyboard",
        category="Computing • Electromechanical Input",
        difficulty_level="Beginner",
        summary=(
            "A precision typing board where every single key sits on its own spring-loaded mechanical "
            "switch wired into a grid scanned thousands of times per second."
        ),
        plain_english_intro=(
            "Unlike cheap rubber-sheet keyboards, a mechanical keyboard gives every key its own tiny "
            "spring switch and metal contact."
        ),
        identification_confidence="High",
        identification_confidence_pct=94,
        reference_image_path=str(IMAGES_DIR / "mechanical_keyboard.png"),
        model_asset=ModelAssetConfig(
            source_type="demo_placeholder",
            asset_path=str(MODELS_DIR / "mechanical_keyboard.glb"),
            label="Mechanical Keyboard Demo 3D Model (.glb)",
            note=(
                "Illustrative 3D keyboard layout showing case, keycaps, switches, stabilizers, and PCB—"
                "switch colors and exact key layout vary by model."
            ),
            is_exact_reconstruction=False,
            supports_node_selection=True,
        ),
        components=[
            ComponentItem(
                id="keycaps_grid",
                name="Molded Keycaps",
                icon=":material/keyboard:",
                short_tag="Finger Targets",
                visibility="visible",
                confidence="High",
                confidence_pct=97,
                difficulty="Beginner",
                plain_english="Sculpted plastic tops labeled with letters that guide your fingers comfortably.",
                analogy="Think of these like custom-shaped stepping stones angled to match your fingertips.",
                purpose="Provides durable, sculpted touch surfaces and readable legends for typing.",
                working_principle=(
                    "Curved tops center your finger and push straight down onto the switch stem underneath."
                ),
                likely_materials=["PBT Plastic", "ABS Plastic"],
                material_notes="PBT resists shiny finger wear longer; double-shot molding keeps letters from fading.",
                uncertainty_note="Directly visible; exact plastic type (ABS vs. PBT) cannot be proven by sight alone.",
                model_node_ref="Keycaps_Grid",
            ),
            ComponentItem(
                id="aluminum_case",
                name="Rigid Outer Frame & Plate",
                icon=":material/crop_square:",
                short_tag="Sturdy Body",
                visibility="visible",
                confidence="High",
                confidence_pct=94,
                difficulty="Beginner",
                plain_english="Holds all keys flat and gives the keyboard its solid feel and angled tilt.",
                analogy="Think of this like the concrete foundation under a house—everything stays aligned on top.",
                purpose="Prevents flex while typing and protects the electronics inside.",
                working_principle=(
                    "A heavy bottom housing and internal mounting plate absorb keystroke impact without bending."
                ),
                likely_materials=["Anodized Aluminum", "or Thick ABS Plastic"],
                material_notes="Metal cases feel firmer and create a cleaner typing sound.",
                uncertainty_note="Outer frame is visible; internal plate material and foam padding are inferred.",
                model_node_ref="Aluminum_Case",
            ),
            ComponentItem(
                id="stabilizers_bar",
                name="Spacebar Stabilizer Wire",
                icon=":material/space_bar:",
                short_tag="Anti-Wobble Bar",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=76,
                difficulty="Intermediate",
                plain_english="A hidden metal wire that makes wide keys like Spacebar go straight down.",
                analogy="Think of this like two window tracks linked together so pushing one corner doesn't tilt the window.",
                purpose="Keeps long keys (Space, Enter, Shift) level even when pressed off-center.",
                working_principle=(
                    "A bent steel wire links both ends of the keycap so pressing the left edge pulls the "
                    "right edge down equally."
                ),
                likely_materials=["Steel Wire", "Nylon Housing"],
                material_notes="Light grease inside stabilizer housings stops metallic rattle.",
                uncertainty_note="Hidden underneath wide keycaps—inferred from standard mechanical keyboard construction.",
                model_node_ref="Stabilizers_Bar",
            ),
            ComponentItem(
                id="mechanical_switches",
                name="Individual Spring Switches",
                icon=":material/touch_app:",
                short_tag="Key Sensor",
                visibility="inferred",
                confidence="High",
                confidence_pct=86,
                difficulty="Intermediate",
                plain_english="Tiny spring-loaded buttons under each key that feel crisp and close a circuit.",
                analogy="Think of each key sitting on its own miniature ballpoint-pen clicker.",
                purpose="Gives tactile/clicky feedback and closes an electrical contact halfway down.",
                working_principle=(
                    "Pressing the stem compresses a coil spring and slides two gold-plated metal leaves "
                    "together before snapping back up."
                ),
                likely_materials=["Polycarbonate/Nylon Housing", "Steel Coil Spring", "Copper-Alloy Contacts"],
                material_notes="Different spring weights and stem shapes create linear, tactile, or clicky feels.",
                uncertainty_note="Mostly hidden beneath keycaps; switch type (linear vs. tactile) cannot be seen from outside.",
                model_node_ref="Mechanical_Switches",
            ),
            ComponentItem(
                id="pcb_controller",
                name="Circuit Board & Microcontroller",
                icon=":material/memory:",
                short_tag="Digital Brain",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=79,
                difficulty="Intermediate",
                plain_english="The hidden green circuit board that detects which key you pressed and tells your PC.",
                analogy="Think of this like a fast roll-call teacher checking every row and column thousands of times a second.",
                purpose="Scans the key grid, filters switch bounce, and sends USB key codes.",
                working_principle=(
                    "Switches sit on a row-and-column matrix; the microcontroller rapidly scans rows to "
                    "spot closed circuits and transmits HID packets over USB."
                ),
                likely_materials=["FR-4 Fiberglass PCB", "Copper Traces", "Silicon Chip"],
                material_notes="Diodes at each key prevent ghosting when you press multiple keys at once.",
                uncertainty_note="Completely enclosed inside the case—inferred from standard keyboard electronics.",
                model_node_ref="PCB_Controller",
            ),
        ],
        working_steps=[
            WorkingStep(
                step_number=1,
                title="Your Finger Presses the Keycap",
                description=(
                    "You push down on a sculpted keycap; if it's a wide key like Space, a hidden wire "
                    "keeps both ends moving evenly."
                ),
                analogy="Like pressing an elevator button—the cap guides your finger straight down.",
                student_takeaway="Keycaps and stabilizers turn off-center taps into straight vertical motion.",
                energy_flow="Finger Force -> Guided Downward Travel",
                involved_component_ids=["keycaps_grid", "stabilizers_bar"],
            ),
            WorkingStep(
                step_number=2,
                title="Spring Compresses & Metal Contacts Touch",
                description=(
                    "Inside the hidden switch, the stem pushes past a spring and lets two tiny metal "
                    "contacts snap together."
                ),
                analogy="Like closing a miniature light switch halfway before your finger even hits bottom.",
                student_takeaway="Mechanical switches register keypresses mid-travel, not just at the bottom.",
                energy_flow="Mechanical Travel -> Electrical Contact",
                involved_component_ids=["mechanical_switches"],
            ),
            WorkingStep(
                step_number=3,
                title="Microcontroller Scans the Key Grid",
                description=(
                    "The hidden circuit board detects which row and column connected and converts that "
                    "location into a letter code sent over USB."
                ),
                analogy="Like finding a square on a chessboard by checking its row number and column letter.",
                student_takeaway="Keyboards use a grid matrix so one tiny chip can read 80+ keys.",
                energy_flow="Grid Signal -> USB Character Code",
                involved_component_ids=["pcb_controller"],
            ),
            WorkingStep(
                step_number=4,
                title="Spring Resets & Case Absorbs Impact",
                description=(
                    "When you lift your finger, the coil spring pushes the key back up while the rigid "
                    "case absorbs vibration."
                ),
                analogy="Like a trampoline bouncing back ready for the next jump.",
                student_takeaway="Each key resets independently for fast, crisp typing.",
                energy_flow="Stored Spring Energy -> Instant Key Reset",
                involved_component_ids=["mechanical_switches", "aluminum_case"],
            ),
        ],
        starter_questions=[
            "How does a keyboard know which of 80+ keys I pressed?",
            "Why doesn't the Spacebar tilt when I press one corner?",
            "Which parts are hidden inside the keyboard case?",
            "What makes mechanical switches feel different from laptop keys?",
        ],
    )

    coffee_maker = ObjectAnalysis(
        object_id="coffee_maker",
        object_name="Drip Coffee Maker",
        category="Kitchen Appliance • Thermal & Fluid",
        difficulty_level="Beginner",
        summary=(
            "A clever heat-powered brewing machine that boils water inside a hidden tube to push "
            "hot water up over ground coffee without needing a motorized water pump."
        ),
        plain_english_intro=(
            "A drip coffee maker uses boiling steam bubbles—not a noisy motor—to lift hot water up "
            "to the coffee grounds and let gravity drip it down."
        ),
        identification_confidence="High",
        identification_confidence_pct=95,
        reference_image_path=str(IMAGES_DIR / "coffee_maker.png"),
        model_asset=ModelAssetConfig(
            source_type="demo_placeholder",
            asset_path=str(MODELS_DIR / "coffee_maker.glb"),
            label="Coffee Maker Demo 3D Model (.glb)",
            note=(
                "Illustrative 3D drip coffee maker showing reservoir, filter basket, carafe, and body—"
                "internal heating tubes are conceptual, not an exact scan."
            ),
            is_exact_reconstruction=False,
            supports_node_selection=True,
        ),
        components=[
            ComponentItem(
                id="water_reservoir",
                name="Cold Water Tank",
                icon=":material/water_drop:",
                short_tag="Water Storage",
                visibility="visible",
                confidence="High",
                confidence_pct=96,
                difficulty="Beginner",
                plain_english="Holds the cold water you pour in before brewing starts.",
                analogy="Think of this like a water tower feeding gravity down to the heater below.",
                purpose="Stores measured cold water and feeds it downward to the heating tube.",
                working_principle=(
                    "Gravity pulls cold water out through a bottom drain into a one-way check valve."
                ),
                likely_materials=["Clear Polypropylene or Tritan Plastic"],
                material_notes="Food-safe translucent plastic lets you check cup markings easily.",
                uncertainty_note="Visible on the side/rear; exact food-grade plastic polymer is estimated.",
                model_node_ref="Water_Reservoir",
            ),
            ComponentItem(
                id="filter_basket",
                name="Filter Basket & Drip Funnel",
                icon=":material/filter_alt:",
                short_tag="Brew Chamber",
                visibility="visible",
                confidence="High",
                confidence_pct=94,
                difficulty="Beginner",
                plain_english="Holds the paper filter and ground coffee while hot water drips through.",
                analogy="Think of this like a colander lined with a paper towel—water passes, grounds stay behind.",
                purpose="Extracts coffee flavor into hot water while trapping solid grounds.",
                working_principle=(
                    "Hot water showers over grounds, dissolves flavor compounds, and drains through a "
                    "bottom drip-stop valve."
                ),
                likely_materials=["Heat-Resistant Polypropylene (PP)"],
                material_notes="Must handle near-boiling water without warping or adding taste.",
                uncertainty_note="Basket housing is visible; spring-loaded drip-stop valve underneath is inferred.",
                model_node_ref="Filter_Basket",
            ),
            ComponentItem(
                id="glass_carafe",
                name="Heat-Safe Glass Pot (Carafe)",
                icon=":material/local_cafe:",
                short_tag="Serving Pitcher",
                visibility="visible",
                confidence="High",
                confidence_pct=97,
                difficulty="Beginner",
                plain_english="Catches freshly brewed coffee and keeps it warm on the hot plate.",
                analogy="Think of this like a tough lab beaker built to survive hot plates without cracking.",
                purpose="Collects brewed coffee safely and provides an insulated handle for pouring.",
                working_principle=(
                    "Borosilicate or tempered glass resists thermal shock while resting on the warming plate."
                ),
                likely_materials=["Borosilicate Glass", "Polypropylene Lid & Handle"],
                material_notes="Plastic handle insulates your hand from the hot glass body.",
                uncertainty_note="Directly visible; exact glass formulation is inferred from standard thermal use.",
                model_node_ref="Glass_Carafe",
            ),
            ComponentItem(
                id="control_panel",
                name="Power Switch & Indicator Light",
                icon=":material/power_settings_new:",
                short_tag="User Control",
                visibility="visible",
                confidence="High",
                confidence_pct=93,
                difficulty="Beginner",
                plain_english="Turns the heater on or off and shows when brewing or warming is active.",
                analogy="Think of this like a toaster's on-switch paired with a tiny nightlight.",
                purpose="Connects mains power to the hidden heating element safely.",
                working_principle=(
                    "Flipping the switch closes the circuit; a thermostat automatically cuts peak heat "
                    "when all water boils away."
                ),
                likely_materials=["ABS Plastic Trim", "Metal Rocker Contacts", "LED Indicator"],
                material_notes="Positioned at the base away from rising steam.",
                uncertainty_note="Switch is visible; internal thermostat and thermal fuse are inferred.",
                model_node_ref="Control_Panel",
            ),
            ComponentItem(
                id="heating_tube_pump",
                name="Hidden Aluminum Heater & One-Way Valve",
                icon=":material/whatshot:",
                short_tag="Thermal Bubble Pump",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=77,
                difficulty="Intermediate",
                plain_english="The secret engine inside the base that boils water AND pumps it upward using steam bubbles.",
                analogy="Think of a straw when you blow bubbles—expanding steam traps water pockets and pushes them up the pipe!",
                purpose="Heats cold water to brewing temperature (~93°C) and lifts it to the top showerhead.",
                working_principle=(
                    "A resistive heater warms a U-shaped aluminum tube; steam bubbles expand upward while "
                    "a one-way check valve stops water from going backward, pushing hot slugs up to the basket. "
                    "The same metal block keeps the glass carafe warm afterward."
                ),
                likely_materials=["Cast Aluminum Block", "Nichrome Resistance Coil", "Silicone Check Valve"],
                material_notes="Aluminum conducts heat rapidly and cheaply.",
                uncertainty_note=(
                    "Completely enclosed inside the lower housing—inferred from classic drip brewer physics."
                ),
                model_node_ref="Heating_Housing",
            ),
        ],
        working_steps=[
            WorkingStep(
                step_number=1,
                title="Cold Water Flows Down by Gravity",
                description=(
                    "Water from the side tank drains down through a small rubber one-way valve into the "
                    "hidden metal heater tube."
                ),
                analogy="Like water flowing down a sink drain—except a flap door stops it from flowing back up.",
                student_takeaway="Gravity + a one-way flap valve feed water into the heater automatically.",
                energy_flow="Gravitational Potential -> Tube Fill",
                involved_component_ids=["water_reservoir", "heating_tube_pump"],
            ),
            WorkingStep(
                step_number=2,
                title="Heater Boils Water & Steam Bubbles Lift It Up",
                description=(
                    "Turning on the switch heats the aluminum tube; steam bubbles expand and push pockets "
                    "of hot water straight up the narrow riser pipe with zero motor!"
                ),
                analogy="Like shaking a capped soda bottle—expanding gas bubbles push liquid upward.",
                student_takeaway="Drip brewers pump water upward using expanding steam bubbles, not a motorized pump.",
                energy_flow="Electrical Heat -> Steam Bubble Lift",
                involved_component_ids=["control_panel", "heating_tube_pump"],
            ),
            WorkingStep(
                step_number=3,
                title="Hot Water Showers Over Coffee Grounds",
                description=(
                    "Hot water (~90–96°C) sprays evenly over ground coffee in the filter basket, "
                    "dissolving aromatic oils and flavor."
                ),
                analogy="Like steeping a tea bag—hot water pulls out flavor while paper holds back leaves.",
                student_takeaway="Heat speeds up flavor extraction while the filter traps solid grounds.",
                energy_flow="Thermal & Chemical Extraction",
                involved_component_ids=["filter_basket"],
            ),
            WorkingStep(
                step_number=4,
                title="Gravity Drips Coffee Into the Warm Carafe",
                description=(
                    "Fresh coffee drips into the glass pot while the same lower heater block gently "
                    "keeps the carafe warm."
                ),
                analogy="Like recycling waste heat from a car engine to warm the cabin.",
                student_takeaway="One clever heating block both brews the water and warms the glass pot.",
                energy_flow="Gravity Drip -> Warming Plate Hold",
                involved_component_ids=["glass_carafe", "heating_tube_pump"],
            ),
        ],
        starter_questions=[
            "How does a coffee maker lift water upward without a motor?",
            "Which hidden parts inside the base can't be seen from outside?",
            "Why is the pot made of special glass instead of regular glass?",
            "How does the warming plate work using the same heater?",
        ],
    )

    analog_clock = ObjectAnalysis(
        object_id="analog_clock",
        object_name="Analog Desk Clock",
        category="Timekeeping • Precision Gears",
        difficulty_level="Intermediate",
        summary=(
            "A classic tabletop clock that turns steady ticks from a hidden timebase into slow, "
            "accurate hour and minute hand rotation."
        ),
        plain_english_intro=(
            "Inside the case, a tiny gear train slows fast ticks down by 60x and 12x so the hands "
            "sweep accurately across the dial."
        ),
        identification_confidence="High",
        identification_confidence_pct=94,
        reference_image_path=str(IMAGES_DIR / "analog_clock.png"),
        model_asset=ModelAssetConfig(
            source_type="demo_placeholder",
            asset_path=str(MODELS_DIR / "analog_clock.glb"),
            label="Analog Clock Demo 3D Model (.glb)",
            note=(
                "Illustrative 3D clock model showing bezel, dial, hands, and rear movement box—"
                "internal gear layout is conceptual, not an exact scan."
            ),
            is_exact_reconstruction=False,
            supports_node_selection=True,
        ),
        components=[
            ComponentItem(
                id="outer_case",
                name="Protective Bezel & Stand",
                icon=":material/watch:",
                short_tag="Outer Shell",
                visibility="visible",
                confidence="High",
                confidence_pct=96,
                difficulty="Beginner",
                plain_english="The outer frame and clear cover that protect the delicate clock hands from dust.",
                analogy="Think of this like a picture frame with glass keeping dust off a painting.",
                purpose="Shields dial and hands from bumps while holding the clock upright.",
                working_principle="A rigid circular frame aligns the dial concentrically with the rear movement.",
                likely_materials=["Brushed Brass or Painted Metal", "Glass / Acrylic Cover"],
                material_notes="Metallic paint on plastic often mimics solid brass in photos.",
                uncertainty_note="Outer bezel is visible; real brass vs. painted plastic cannot be proven from a photo.",
                model_node_ref="Outer_Case",
            ),
            ComponentItem(
                id="clock_dial",
                name="12-Hour Dial Face",
                icon=":material/schedule:",
                short_tag="Number Scale",
                visibility="visible",
                confidence="High",
                confidence_pct=97,
                difficulty="Beginner",
                plain_english="A marked circle divided into 12 hours and 60 minutes for instant reading.",
                analogy="Think of this like a circular ruler wrapped into a loop for measuring time.",
                purpose="Provides clear 30° hour markers and 6° minute divisions.",
                working_principle="High-contrast markings contrast cleanly behind the moving hands.",
                likely_materials=["Printed Aluminum", "Coated Cardstock"],
                material_notes="Matte surfaces prevent distracting glare.",
                uncertainty_note="Visible through the front lens; backing material is estimated.",
                model_node_ref="Clock_Dial",
            ),
            ComponentItem(
                id="clock_hands",
                name="Nested Hour & Minute Hands",
                icon=":material/north_east:",
                short_tag="Time Pointers",
                visibility="visible",
                confidence="High",
                confidence_pct=96,
                difficulty="Beginner",
                plain_english="Two pointers sharing the same center pin while spinning at different speeds.",
                analogy="Think of nested drinking straws—one thin tube spins inside a wider outer tube.",
                purpose="Points to exact hours and minutes on a single center axis.",
                working_principle="Hollow nested shafts turn the minute hand 12 times faster than the hour hand.",
                likely_materials=["Stamped Aluminum", "Painted Brass"],
                material_notes="Feather-light metal prevents sagging and saves battery power.",
                uncertainty_note="Hands are visible; concentric sleeve clearances are inferred.",
                model_node_ref="Minute_Hand",
            ),
            ComponentItem(
                id="gear_movement",
                name="12:1 & 60:1 Gear Train",
                icon=":material/settings:",
                short_tag="Speed Divider",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=75,
                difficulty="Intermediate",
                plain_english="Hidden meshed gears that slow fast ticks down into minute and hour speeds.",
                analogy="Think of bicycle gears—small gears spinning fast turn larger gears much more slowly.",
                purpose="Maintains exact 60:1 and 12:1 speed ratios between hands.",
                working_principle="Precise gear tooth counts enforce exact rotations per hour and per 12 hours.",
                likely_materials=["Acetal (POM) Plastic Gears", "Brass Pinions"],
                material_notes="Polymer gears run quietly; classic mechanical clocks use brass.",
                uncertainty_note="Hidden behind the dial—cannot verify plastic vs. brass gears from front photo.",
                model_node_ref="Gear_Movement_Back",
            ),
            ComponentItem(
                id="timebase_regulator",
                name="Quartz Crystal or Spring Regulator",
                icon=":material/memory:",
                short_tag="Time Heartbeat",
                visibility="inferred",
                confidence="Low",
                confidence_pct=56,
                difficulty="Advanced",
                plain_english="The hidden pacemaker that keeps every second exactly one second long.",
                analogy="Think of a musician's metronome clicking at one steady beat so the whole band stays in time.",
                purpose="Generates a rock-steady timing pulse.",
                working_principle=(
                    "Either a battery-driven quartz crystal vibrates 32,768 times per second, or a coiled "
                    "mainspring ticks through a mechanical escapement."
                ),
                likely_materials=["Quartz Crystal + AA Battery", "or Steel Mainspring"],
                material_notes="Both look identical from the front dial.",
                uncertainty_note="Low certainty—impossible to tell battery quartz from wind-up mechanical without seeing the back.",
                model_node_ref="Gear_Movement_Back",
            ),
        ],
        working_steps=[
            WorkingStep(
                step_number=1,
                title="Energy Source Powers the Movement",
                description="An unseen battery cell or wound spring supplies steady energy behind the dial.",
                analogy="Like winding up a toy car or dropping in a fresh battery.",
                student_takeaway="Every clock needs stored energy—chemical (battery) or elastic (spring).",
                energy_flow="Stored Energy -> Movement Input",
                involved_component_ids=["timebase_regulator"],
            ),
            WorkingStep(
                step_number=2,
                title="Pacemaker Creates Uniform Ticks",
                description="A quartz chip or mechanical balance wheel keeps ticks rock-steady.",
                analogy="Like a metronome keeping steady rhythm.",
                student_takeaway="Accuracy comes from a steady repeating vibration.",
                energy_flow="Steady Vibration -> 1-Second Pulses",
                involved_component_ids=["timebase_regulator"],
            ),
            WorkingStep(
                step_number=3,
                title="Gears Divide Speed by 60 and 12",
                description="Meshed gears step fast ticks down to minute and hour shaft speeds.",
                analogy="Like trading fast pedal spins for slow uphill climbing power.",
                student_takeaway="Gear tooth ratios guarantee exact timing proportions.",
                energy_flow="Fast Pulses -> Calibrated Gear Ratios",
                involved_component_ids=["gear_movement"],
            ),
            WorkingStep(
                step_number=4,
                title="Hands Sweep Across the Dial",
                description="Nested shafts rotate hour and minute pointers over the 12-hour face.",
                analogy="Like two runners on concentric tracks finishing laps at 12:1 speeds.",
                student_takeaway="Coaxial shafts let multiple hands share one neat center point.",
                energy_flow="Shaft Rotation -> Readable Time",
                involved_component_ids=["clock_hands", "clock_dial", "outer_case"],
            ),
        ],
        starter_questions=[
            "How do two clock hands spin at different speeds on the same pin?",
            "Can you tell if this clock uses a battery or a wind-up spring?",
            "Why are clock hands made super lightweight?",
            "What gear ratio connects the minute hand to the hour hand?",
        ],
    )

    dslr_camera = ObjectAnalysis(
        object_id="dslr_camera",
        object_name="DSLR / Mirrorless Camera",
        category="Optics & Imaging • Precision Electronics",
        difficulty_level="Intermediate",
        summary=(
            "An optical-electronic imaging instrument that focuses light through precision glass "
            "lenses, times exposure with a mechanical shutter, and records photons on a silicon CMOS sensor."
        ),
        plain_english_intro=(
            "A camera bends light through glass lenses onto a light-sensitive digital chip hidden "
            "behind a fast mechanical shutter."
        ),
        identification_confidence="High",
        identification_confidence_pct=97,
        reference_image_path=str(IMAGES_DIR / "dslr_camera.png"),
        model_asset=ModelAssetConfig(
            source_type="matched_library",
            asset_path=str(MODELS_DIR / "desk_fan.glb"),
            label="Camera Anatomy 3D Reference Assembly",
            note=(
                "Interactive 3D Reference Assembly — mapped to detected object category. "
                "Shows typical internal layout; not an exact scan of your camera."
            ),
            is_exact_reconstruction=False,
            supports_node_selection=True,
        ),
        components=[
            ComponentItem(
                id="cam_top_plate",
                name="Top Plate & Mode Controls",
                icon=":material/photo_camera:",
                short_tag="Top Controls",
                visibility="visible",
                confidence="High",
                confidence_pct=96,
                difficulty="Beginner",
                plain_english="Holds the shutter button, mode dial, and flash shoe on top of the camera.",
                analogy="Think of this like a car dashboard—every main dial sits right under your right index finger.",
                purpose="Provides ergonomic tactile dials for shutter speed, shooting mode, and accessories.",
                working_principle="Rotary encoders and two-stage switches send focus and shutter signals to the main PCB.",
                likely_materials=["Machined Magnesium Alloy", "Polycarbonate"],
                material_notes="Rigid top deck resists impacts from heavy mounted flashes.",
                uncertainty_note="Directly visible from top/front angles; internal switch contacts are inferred.",
                model_node_ref="Top_Plate",
            ),
            ComponentItem(
                id="cam_lens_barrel",
                name="Stepped Lens Barrel & Rings",
                icon=":material/camera:",
                short_tag="Focus & Mount",
                visibility="visible",
                confidence="High",
                confidence_pct=98,
                difficulty="Beginner",
                plain_english="The cylindrical tube with grip rings that moves lenses back and forth to focus.",
                analogy="Think of this like twisting a telescope tube to bring blurry stars into sharp focus.",
                purpose="Aligns optical glass groups precisely along the optical axis.",
                working_principle="Rotating focus/zoom rings drives helical cams or ultrasonic motors to shift lens elements.",
                likely_materials=["Anodized Aluminum", "Textured Rubber Grip"],
                material_notes="Precision metal mount locks flush with the camera body.",
                uncertainty_note="Directly visible; internal autofocus motor coils are inferred.",
                model_node_ref="Lens_Barrel",
            ),
            ComponentItem(
                id="cam_optics",
                name="Multi-Element Glass Optics",
                icon=":material/lens_blur:",
                short_tag="Light Focuser",
                visibility="visible",
                confidence="High",
                confidence_pct=95,
                difficulty="Intermediate",
                plain_english="Curved glass lenses and an adjustable aperture ring that gather light.",
                analogy="Think of your eye's lens and iris—widening in the dark and narrowing in bright sun.",
                purpose="Focuses sharp scenes onto the sensor while controlling brightness and background blur.",
                working_principle="Stacked convex and concave glass elements cancel color fringing and bend light cleanly.",
                likely_materials=["Optical Crown/Flint Glass", "Anti-Reflective Coatings"],
                material_notes="Multi-layer coatings stop lens flare and boost contrast.",
                uncertainty_note="Front glass is visible; inner element count and aperture blades are inferred.",
                model_node_ref="Optical_Elements",
            ),
            ComponentItem(
                id="cam_shutter",
                name="Focal-Plane Shutter",
                icon=":material/shutter_speed:",
                short_tag="Exposure Gate",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=78,
                difficulty="Intermediate",
                plain_english="Ultra-fast twin curtains that open for a fraction of a second to let light hit the sensor.",
                analogy="Think of two fast window blinds racing across a window to let in one crisp flash of daylight.",
                purpose="Times exact light exposure down to 1/4000th of a second.",
                working_principle="Front curtain opens and rear curtain follows after the chosen shutter delay.",
                likely_materials=["Carbon-Fiber Blades", "Spring-Loaded Actuator"],
                material_notes="Feather-light blades accelerate rapidly without bouncing.",
                uncertainty_note="Hidden behind the lens and mirror/mount—inferred from standard camera architecture.",
                model_node_ref="Shutter_Assembly",
            ),
            ComponentItem(
                id="cam_sensor",
                name="CMOS Image Sensor",
                icon=":material/grid_on:",
                short_tag="Digital Film",
                visibility="inferred",
                confidence="High",
                confidence_pct=88,
                difficulty="Intermediate",
                plain_english="Millions of microscopic light buckets on a silicon chip that turn light into pixels.",
                analogy="Think of a grid of tiny rain buckets measuring how much light falls on every pixel.",
                purpose="Converts focused light into electrical voltages representing red, green, and blue.",
                working_principle="Photodiodes release electrons proportional to brightness, read row-by-row by ADCs.",
                likely_materials=["Silicon Wafer", "Bayer Color Filter Array", "Gold Wire Bonds"],
                material_notes="Mounted on a rigid ceramic/copper carrier for heat dissipation.",
                uncertainty_note="Hidden inside the chamber behind the shutter—inferred from digital camera design.",
                model_node_ref="Image_Sensor",
            ),
            ComponentItem(
                id="cam_pcb",
                name="Image Processor PCB",
                icon=":material/memory:",
                short_tag="Camera Brain",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=79,
                difficulty="Intermediate",
                plain_english="The hidden green circuit board that turns raw sensor data into sharp JPEG/RAW photos.",
                analogy="Think of a darkroom artist instantly developing, sharpening, and saving every snapshot.",
                purpose="Controls autofocus, metering, image compression, and memory card writing.",
                working_principle="Dedicated ISP chip processes millions of pixels per millisecond with low noise.",
                likely_materials=["FR-4 Multilayer PCB", "Silicon SoC", "Copper Traces"],
                material_notes="Packed tightly behind the rear LCD screen.",
                uncertainty_note="Completely enclosed inside the body shell—inferred from standard electronics.",
                model_node_ref="Main_PCB",
            ),
            ComponentItem(
                id="cam_battery",
                name="Li-Ion Battery Pack",
                icon=":material/battery_charging_full:",
                short_tag="Power Grip Cell",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=82,
                difficulty="Beginner",
                plain_english="Rechargeable battery tucked inside the hand grip to power the sensor, screen, and lens.",
                analogy="Think of the camera's fuel tank shaped to fit neatly inside the right-hand handle.",
                purpose="Delivers steady high-current power for burst shooting and stabilization.",
                working_principle="Dual lithium-ion cells supply ~7.2V through gold spring terminals.",
                likely_materials=["Lithium-Ion Cells", "ABS Pack Housing", "Gold-Plated Contacts"],
                material_notes="Placing the battery in the grip improves hand balance.",
                uncertainty_note="Enclosed behind the bottom grip door—inferred from body grip shape.",
                model_node_ref="Battery_Grip_Pack",
            ),
        ],
        working_steps=[
            WorkingStep(
                step_number=1,
                title="Glass Lenses Focus Light",
                description="Incoming light passes through curved glass elements inside the lens barrel to form a sharp image.",
                analogy="Like using a magnifying glass to focus sunlight into a crisp point.",
                student_takeaway="Optics gather and focus light before electronics ever touch it.",
                energy_flow="Scene Light -> Focused Optical Image",
                involved_component_ids=["cam_lens_barrel", "cam_optics"],
            ),
            WorkingStep(
                step_number=2,
                title="Shutter Opens for Exact Time",
                description="Pressing the shutter button triggers fast twin curtains to uncover the sensor briefly.",
                analogy="Like blinking open a curtain for a precise split second.",
                student_takeaway="Shutter speed freezes fast action or lets in more light in the dark.",
                energy_flow="Button Press -> Timed Exposure Gate",
                involved_component_ids=["cam_top_plate", "cam_shutter"],
            ),
            WorkingStep(
                step_number=3,
                title="CMOS Sensor Captures Pixels",
                description="Millions of tiny photodiodes convert focused light into electrical pixel signals.",
                analogy="Like millions of microscopic solar cells measuring light brightness.",
                student_takeaway="Photons become digital numbers on the silicon sensor.",
                energy_flow="Photons -> Electrical Pixel Signals",
                involved_component_ids=["cam_sensor"],
            ),
            WorkingStep(
                step_number=4,
                title="Processor Saves the Final Photo",
                description="The hidden image processor cleans noise, balances colors, and saves the file using battery power.",
                analogy="Like a tiny photo editor instantly polishing and saving your shot.",
                student_takeaway="The main PCB turns raw sensor signals into a viewable image.",
                energy_flow="Raw Signal -> Digital Photo File",
                involved_component_ids=["cam_pcb", "cam_battery"],
            ),
        ],
        starter_questions=[
            "How does the shutter control motion blur?",
            "Why are there multiple glass lenses inside one camera lens?",
            "Which parts are hidden inside the camera body?",
            "How does a digital sensor turn light into pixels?",
        ],
    )

    piston_engine = ObjectAnalysis(
        object_id="piston_engine",
        object_name="Single-Cylinder Piston Engine",
        category="Thermodynamics • Mechanical Powertrain",
        difficulty_level="Intermediate",
        summary=(
            "A classic internal combustion engine that converts fuel combustion pressure inside a "
            "finned cylinder into smooth spinning torque via a piston, connecting rod, and crankshaft."
        ),
        plain_english_intro=(
            "Mini controlled bursts push a metal piston down inside a tube, and a crank turns that "
            "up-and-down push into spinning power."
        ),
        identification_confidence="High",
        identification_confidence_pct=94,
        reference_image_path=str(IMAGES_DIR / "piston_engine.png"),
        model_asset=ModelAssetConfig(
            source_type="matched_library",
            asset_path=str(MODELS_DIR / "desk_fan.glb"),
            label="Piston Engine 3D Reference Assembly",
            note=(
                "Interactive 3D Reference Assembly — mapped to detected object category. "
                "Conceptual cutaway visualization; not an exact scan."
            ),
            is_exact_reconstruction=False,
            supports_node_selection=True,
        ),
        components=[
            ComponentItem(
                id="eng_cylinder_head",
                name="Cylinder Head & Spark Plug",
                icon=":material/bolt:",
                short_tag="Ignition Cap",
                visibility="visible",
                confidence="High",
                confidence_pct=95,
                difficulty="Beginner",
                plain_english="Caps the top of the cylinder and fires a spark to ignite the fuel-air mix.",
                analogy="Think of this like the roof and lighter of a tiny pressure chamber.",
                purpose="Seals high combustion pressure and houses spark plug and valve ports.",
                working_principle="High voltage jumps the spark plug gap right as the piston reaches top compression.",
                likely_materials=["Cast Aluminum Alloy", "Ceramic Spark Insulator"],
                material_notes="Aluminum sheds combustion heat rapidly.",
                uncertainty_note="Outer head and spark plug top are visible; internal valve seats are inferred.",
                model_node_ref="Cylinder_Head",
            ),
            ComponentItem(
                id="eng_cylinder_block",
                name="Finned Cylinder Barrel",
                icon=":material/view_agenda:",
                short_tag="Piston Guide",
                visibility="visible",
                confidence="High",
                confidence_pct=96,
                difficulty="Beginner",
                plain_english="Thick metal tube with cooling fins that guides the piston up and down safely.",
                analogy="Think of cooling fins like a metal radiator giving heat lots of surface area to escape.",
                purpose="Guides linear piston travel and radiates waste combustion heat into air.",
                working_principle="Honed inner wall forms a tight sliding seal with piston rings.",
                likely_materials=["Cast Aluminum with Steel Liner", "Cast Iron"],
                material_notes="Fins dramatically boost air cooling without needing a water pump.",
                uncertainty_note="Outer cooling fins are visible; inner cylinder liner coating is inferred.",
                model_node_ref="Cylinder_Block",
            ),
            ComponentItem(
                id="eng_piston",
                name="Piston Crown & Rings",
                icon=":material/vertical_align_center:",
                short_tag="Pressure Pusher",
                visibility="inferred",
                confidence="High",
                confidence_pct=88,
                difficulty="Intermediate",
                plain_english="A tight metal cup pushed down by expanding gas, sealed by springy metal rings.",
                analogy="Think of a bicycle pump plunger—only pushed by hot gas instead of your hand.",
                purpose="Receives combustion force and transmits it to the connecting rod.",
                working_principle="Compression rings trap hot gas above while oil rings lubricate the wall below.",
                likely_materials=["Forged Aluminum Alloy", "Cast-Iron / Chrome Rings"],
                material_notes="Lightweight aluminum reduces shaking forces at high RPM.",
                uncertainty_note="Hidden inside the cylinder barrel—inferred from engine class.",
                model_node_ref="Piston_Crown",
            ),
            ComponentItem(
                id="eng_conrod",
                name="Forged Connecting Rod",
                icon=":material/linear_scale:",
                short_tag="Motion Link",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=82,
                difficulty="Intermediate",
                plain_english="Strong metal arm linking the straight-moving piston to the spinning crankshaft.",
                analogy="Think of your lower leg pushing down on a bicycle pedal—your knee goes up/down while the pedal spins.",
                purpose="Converts reciprocating linear motion into crank rotation.",
                working_principle="Pivots on a wrist pin at the top and a lubricated journal bearing at the bottom.",
                likely_materials=["Forged Steel", "Billet Aluminum"],
                material_notes="I-beam cross section resists buckling under huge combustion forces.",
                uncertainty_note="Enclosed inside the crankcase—inferred from standard slider-crank mechanics.",
                model_node_ref="Connecting_Rod",
            ),
            ComponentItem(
                id="eng_crankshaft",
                name="Counterweighted Crankshaft",
                icon=":material/sync:",
                short_tag="Output Spin Shaft",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=80,
                difficulty="Intermediate",
                plain_english="Heavy spinning shaft with offset lobes that turns piston pushes into smooth rotation.",
                analogy="Think of an old hand-crank handle turned by pistons instead of hands.",
                purpose="Delivers continuous rotational torque out of the engine.",
                working_principle="Offset crankpin swings in a circle as the connecting rod pushes downward.",
                likely_materials=["Forged Alloy Steel", "Hardened Journals"],
                material_notes="Counterweights balance out the shaking mass of the piston.",
                uncertainty_note="Hidden inside lower crankcase—inferred from external shaft layout.",
                model_node_ref="Crankshaft",
            ),
            ComponentItem(
                id="eng_crankcase",
                name="Crankcase & Flywheel Housing",
                icon=":material/settings:",
                short_tag="Oil Sump & Base",
                visibility="visible",
                confidence="High",
                confidence_pct=93,
                difficulty="Beginner",
                plain_english="Sturdy bottom shell holding lubricating oil and supporting the spinning crankshaft.",
                analogy="Think of this like a sealed gearbox pan keeping bearings bathed in oil.",
                purpose="Supports main bearings, holds oil, and anchors the engine to a frame.",
                working_principle="Bolted split halves clamp precision bearings concentric with the cylinder.",
                likely_materials=["Die-Cast Aluminum"],
                material_notes="Cast ribs add stiffness without excess weight.",
                uncertainty_note="Outer casing is visible; internal oil galleries and bearings are inferred.",
                model_node_ref="Crankcase_Housing",
            ),
        ],
        working_steps=[
            WorkingStep(
                step_number=1,
                title="Intake & Compression",
                description="Fresh air-fuel mix enters as the piston drops, then gets squeezed tight as the piston rises.",
                analogy="Like compressing a spring before letting it snap back.",
                student_takeaway="Squeezing fuel and air together packs way more power into each burn.",
                energy_flow="Mechanical Compression -> Stored Thermal Potential",
                involved_component_ids=["eng_piston", "eng_cylinder_block"],
            ),
            WorkingStep(
                step_number=2,
                title="Spark Ignition & Power Stroke",
                description="The spark plug ignites the compressed mix; hot expanding gas shoves the piston downward.",
                analogy="Like popping a cork out of a bottle with sudden pressure.",
                student_takeaway="Expanding hot gas is what creates the engine's pushing force.",
                energy_flow="Chemical Fuel -> Linear Piston Thrust",
                involved_component_ids=["eng_cylinder_head", "eng_piston"],
            ),
            WorkingStep(
                step_number=3,
                title="Rod & Crank Turn Thrust Into Spin",
                description="The connecting rod pushes the offset crankshaft, converting straight thrust into smooth torque.",
                analogy="Like your leg pushing down on a bike pedal to spin the chainring.",
                student_takeaway="A slider-crank turns back-and-forth motion into continuous spinning.",
                energy_flow="Linear Thrust -> Rotational Torque",
                involved_component_ids=["eng_conrod", "eng_crankshaft", "eng_crankcase"],
            ),
        ],
        starter_questions=[
            "How does an up-and-down piston create spinning motion?",
            "Why does the cylinder barrel have metal fins on the outside?",
            "Which engine parts are hidden inside the crankcase?",
            "What do piston rings actually do?",
        ],
    )

    smartwatch = ObjectAnalysis(
        object_id="smartwatch",
        object_name="Smartwatch Wearable",
        category="Wearable Electronics • Micro-Systems",
        difficulty_level="Intermediate",
        summary=(
            "A wrist-worn computer packing an OLED display, tactile crown, vibration motor, "
            "miniaturized SiP processor, and optical heart-rate sensors inside a sealed watch case."
        ),
        plain_english_intro=(
            "A smartwatch squeezes a tiny computer, curved battery, and light-based pulse sensor "
            "into a waterproof case on your wrist."
        ),
        identification_confidence="High",
        identification_confidence_pct=96,
        reference_image_path=str(IMAGES_DIR / "smartwatch.png"),
        model_asset=ModelAssetConfig(
            source_type="matched_library",
            asset_path=str(MODELS_DIR / "analog_clock.glb"),
            label="Smartwatch 3D Reference Assembly",
            note=(
                "Interactive 3D Reference Assembly — mapped to detected object category. "
                "Conceptual exploded electronics layout; not an exact scan."
            ),
            is_exact_reconstruction=False,
            supports_node_selection=True,
        ),
        components=[
            ComponentItem(
                id="sw_glass",
                name="Sapphire / Ion-X Cover Glass",
                icon=":material/watch:",
                short_tag="Scratch Shield",
                visibility="visible",
                confidence="High",
                confidence_pct=97,
                difficulty="Beginner",
                plain_english="Ultra-hard curved front glass that resists door-frame bumps and senses finger taps.",
                analogy="Think of this like a tough invisible windshield with touch sensors underneath.",
                purpose="Protects the OLED panel while relaying capacitive touch gestures.",
                working_principle="Transparent indium-tin-oxide layers detect tiny changes in electric field from your finger.",
                likely_materials=["Sapphire Crystal or Aluminosilicate Glass"],
                material_notes="Sapphire ranks 9 on Mohs hardness, resisting everyday scratches.",
                uncertainty_note="Visible front surface; exact glass vs. sapphire grade cannot be verified visually.",
                model_node_ref="Display_Glass",
            ),
            ComponentItem(
                id="sw_crown",
                name="Digital Crown & Side Button",
                icon=":material/tune:",
                short_tag="Scroll Dial",
                visibility="visible",
                confidence="High",
                confidence_pct=96,
                difficulty="Beginner",
                plain_english="Small rotating dial on the side that lets you scroll smoothly without blocking the tiny screen.",
                analogy="Think of a miniature mouse scroll wheel mounted on the side of a watch.",
                purpose="Provides precise rotary scrolling and home/app clicking.",
                working_principle="An optical encoder reads tiny black-and-white stripes on the spinning crown shaft.",
                likely_materials=["Titanium or Stainless Steel", "Rubber O-Ring Gasket"],
                material_notes="Tiny O-rings keep water out even while spinning.",
                uncertainty_note="External knob is visible; internal optical encoder and seals are inferred.",
                model_node_ref="Digital_Crown",
            ),
            ComponentItem(
                id="sw_sip",
                name="System-in-Package (SiP) PCB",
                icon=":material/memory:",
                short_tag="Mini Computer",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=80,
                difficulty="Intermediate",
                plain_english="An all-in-one sealed chip board containing the CPU, memory, Wi-Fi, and Bluetooth.",
                analogy="Think of shrinking an entire smartphone motherboard onto one postage-stamp module.",
                purpose="Runs apps, tracks motion sensors, and syncs wirelessly with your phone.",
                working_principle="Encapsulated multi-die packaging saves space and shields chips from sweat/moisture.",
                likely_materials=["Epoxy-Encapsulated SiP", "Silicon Dies", "Copper Flex"],
                material_notes="Stacked vertical chips save precious wrist thickness.",
                uncertainty_note="Completely hidden inside the sealed watch case—inferred from wearable electronics.",
                model_node_ref="SiP_Logic_Board",
            ),
            ComponentItem(
                id="sw_taptic",
                name="Taptic Vibration Actuator",
                icon=":material/vibration:",
                short_tag="Silent Tap",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=76,
                difficulty="Intermediate",
                plain_english="A tiny magnetic slider that taps your wrist silently for notifications.",
                analogy="Think of someone gently tapping your wrist with a finger instead of ringing a loud bell.",
                purpose="Delivers crisp, localized haptic clicks and alerts.",
                working_principle="Electromagnetic coils shuttle a dense tungsten mass back and forth within milliseconds.",
                likely_materials=["Tungsten Mass", "Copper Coil", "Neodymium Magnets"],
                material_notes="Linear actuators stop much faster than old spinning buzzers.",
                uncertainty_note="Hidden inside case—inferred from smartwatch haptic functionality.",
                model_node_ref="Taptic_Engine",
            ),
            ComponentItem(
                id="sw_hr_sensor",
                name="Optical Heart-Rate Sensor",
                icon=":material/monitor_heart:",
                short_tag="Pulse Reader",
                visibility="inferred",
                confidence="Medium",
                confidence_pct=81,
                difficulty="Intermediate",
                plain_english="Green LED lights on the back that shine into your skin to count blood pulses.",
                analogy="Think of shining a flashlight through your fingertip—each heartbeat briefly changes how much light bounces back.",
                purpose="Measures heart rate and blood oxygen optically without needles.",
                working_principle="Green light is absorbed strongly by red blood; photodiodes track rhythm waves per second.",
                likely_materials=["Optical Sapphire Dome", "Green/IR LEDs", "Photodiodes"],
                material_notes="Curved rear dome sits flush against the wrist to block stray room light.",
                uncertainty_note="Hidden on the wrist-facing back side in a front photo—inferred from smartwatch design.",
                model_node_ref="Optical_HR_Sensor",
            ),
        ],
        working_steps=[
            WorkingStep(
                step_number=1,
                title="Touch & Crown Inputs Wake the Watch",
                description="Tapping the glass or spinning the side crown sends instant signals to the SiP chip.",
                analogy="Like tapping a light switch or spinning a scroll wheel.",
                student_takeaway="Tiny optical encoders let a watch feel precise without bulky buttons.",
                energy_flow="User Touch / Spin -> Digital Signal",
                involved_component_ids=["sw_glass", "sw_crown"],
            ),
            WorkingStep(
                step_number=2,
                title="SiP Brain Processes Apps & Sensors",
                description="The miniaturized logic board coordinates the OLED screen, radios, and rear LED pulse sensors.",
                analogy="Like a tiny conductor keeping every musician on beat.",
                student_takeaway="Packing CPU, memory, and wireless radios into one SiP saves huge space.",
                energy_flow="Battery Power -> Compute & Sensor Read",
                involved_component_ids=["sw_sip", "sw_hr_sensor"],
            ),
            WorkingStep(
                step_number=3,
                title="Taptic Motor Sends Silent Feedback",
                description="Instead of noisy beeps, an internal linear magnet delivers crisp silent taps to your wrist.",
                analogy="Like a quiet shoulder tap in a library.",
                student_takeaway="Linear magnetic actuators create sharp, instant vibrations.",
                energy_flow="Electrical Pulse -> Tactile Tap",
                involved_component_ids=["sw_taptic"],
            ),
        ],
        starter_questions=[
            "How can green LED lights measure my heart rate?",
            "Why does a smartwatch feel like a sharp tap instead of a buzzy rumble?",
            "Which parts are hidden inside the sealed watch case?",
            "How does the rotating side crown stay waterproof?",
        ],
    )

    return {
        "dslr_camera": dslr_camera,
        "desk_fan": desk_fan,
        "smartwatch": smartwatch,
        "mechanical_keyboard": mechanical_keyboard,
        "piston_engine": piston_engine,
        "bicycle": bicycle,
        "coffee_maker": coffee_maker,
        "analog_clock": analog_clock,
    }


def create_mock_analysis_for_upload(filename: str, width: int, height: int) -> ObjectAnalysis:
    """Create a Phase 2 simulated analysis for a user-uploaded photograph."""
    demos = get_demo_objects()
    lower_name = filename.lower()
    if any(k in lower_name for k in ("cam", "dslr", "lens", "photo")):
        base = demos["dslr_camera"]
        matched_hint = "filename keyword match ('camera') -> DSLR Camera template"
    elif any(k in lower_name for k in ("smartwatch", "apple_watch", "watch")):
        base = demos["smartwatch"]
        matched_hint = "filename keyword match ('watch') -> Smartwatch template"
    elif any(k in lower_name for k in ("piston", "engine", "motor")):
        base = demos["piston_engine"]
        matched_hint = "filename keyword match ('engine') -> Piston Engine template"
    elif any(k in lower_name for k in ("fan", "cool", "breeze")):
        base = demos["desk_fan"]
        matched_hint = "filename keyword match ('fan') -> Desk Fan demo template"
    elif any(k in lower_name for k in ("bike", "bicycle", "cycle")):
        base = demos["bicycle"]
        matched_hint = "filename keyword match ('bicycle') -> Bicycle demo template"
    elif any(k in lower_name for k in ("key", "keyboard", "mech")):
        base = demos["mechanical_keyboard"]
        matched_hint = "filename keyword match ('keyboard') -> Mechanical Keyboard demo template"
    elif any(k in lower_name for k in ("coffee", "brew", "maker", "pot", "espresso")):
        base = demos["coffee_maker"]
        matched_hint = "filename keyword match ('coffee') -> Drip Coffee Maker demo template"
    elif any(k in lower_name for k in ("clock", "time")):
        base = demos["analog_clock"]
        matched_hint = "filename keyword match ('clock') -> Analog Clock demo template"
    else:
        base = demos["desk_fan"]
        matched_hint = "Phase 2 offline mock preview (Vision AI API connects in Phase 3)"

    return ObjectAnalysis(
        object_id=f"upload_{zlib.crc32(filename.encode('utf-8')) % 100000}",
        object_name=f"{base.object_name} (Demo Preview)",
        category=base.category,
        difficulty_level=base.difficulty_level,
        summary=(
            f"Simulated Phase 2 preview for your uploaded photo '{filename}' ({width}x{height} px). "
            f"Note: {matched_hint}."
        ),
        plain_english_intro=base.plain_english_intro,
        identification_confidence="Medium",
        identification_confidence_pct=72,
        reference_image_path=base.reference_image_path,
        model_asset=ModelAssetConfig(
            source_type="demo_placeholder",
            asset_path=base.model_asset.asset_path,
            label=f"Placeholder Demo 3D Model ({base.model_asset.label})",
            note=(
                "Placeholder 3D reference model shown for Phase 2 UI exploration. It is NOT built "
                "from your uploaded photograph."
            ),
            is_exact_reconstruction=False,
            supports_node_selection=True,
        ),
        components=base.components,
        working_steps=base.working_steps,
        starter_questions=base.starter_questions,
        is_mock_for_upload=True,
    )


def generate_demo_chat_response(analysis: ObjectAnalysis, question: str) -> str:
    """Return a clearly labeled Phase 2 simulated Q&A answer grounded in active mock data."""
    q = question.lower().strip()
    visible_parts = [c for c in analysis.components if c.visibility == "visible"]
    inferred_parts = [c for c in analysis.components if c.visibility == "inferred"]

    for comp in analysis.components:
        tokens = [t.lower() for t in comp.name.split() if len(t) > 3]
        if any(tok in q for tok in tokens):
            vis_label = (
                "directly visible in the photo"
                if comp.visibility == "visible"
                else "inferred (hidden inside the object)"
            )
            mats = ", ".join(comp.likely_materials)
            return (
                f"**[Phase 2 Demo Reply — No Live AI Connected]**\n\n"
                f"**{comp.name}** is **{vis_label}** (*{comp.confidence_pct}% confidence • {comp.difficulty}*).\n\n"
                f"- **Plain English:** {comp.plain_english}\n"
                f"- **Analogy:** {comp.analogy}\n"
                f"- **How it works:** {comp.working_principle}\n"
                f"- **Likely materials:** {mats} — {comp.material_notes}\n"
                f"- **Honesty check:** {comp.uncertainty_note}"
            )

    if any(word in q for word in ("inferred", "hidden", "internal", "verify", "certain", "guess")):
        inferred_list = "\n".join(
            f"- **{c.name}** ({c.confidence_pct}% confidence): {c.plain_english} *({c.uncertainty_note})*"
            for c in inferred_parts
        ) or "- No inferred internal parts listed in this sample."
        visible_names = ", ".join(c.name for c in visible_parts)
        return (
            f"**[Phase 2 Demo Reply — No Live AI Connected]**\n\n"
            f"From the outside photo of **{analysis.object_name}**, we can directly see: *{visible_names}*.\n\n"
            f"These hidden parts are **Inferred / Educated Guesses** based on standard engineering:\n"
            f"{inferred_list}"
        )

    if any(word in q for word in ("material", "plastic", "metal", "steel", "aluminum", "brass", "glass")):
        mat_lines = "\n".join(
            f"- **{c.name}**: {', '.join(c.likely_materials)} — {c.material_notes}"
            for c in analysis.components[:4]
        )
        return (
            f"**[Phase 2 Demo Reply — No Live AI Connected]**\n\n"
            f"Here are the likely materials used in **{analysis.object_name}**:\n\n"
            f"{mat_lines}\n\n"
            f"*Tip: Painted plastic and coated metal can look identical in photos, so these are best estimates.*"
        )

    if any(word in q for word in ("work", "step", "operate", "principle", "how")):
        steps_summary = "\n".join(
            f"{s.step_number}. **{s.title}:** {s.student_takeaway}"
            for s in analysis.working_steps
        )
        return (
            f"**[Phase 2 Demo Reply — No Live AI Connected]**\n\n"
            f"In simple steps, here is how **{analysis.object_name}** works:\n\n"
            f"{steps_summary}"
        )

    if any(word in q for word in ("3d", "model", "reconstruct", "glb")):
        return (
            f"**[Phase 2 Demo Reply — No Live AI Connected]**\n\n"
            f"The 3D viewer displays **{analysis.model_asset.label}**. Drag in any direction to spin it 360°, "
            f"scroll to zoom, or toggle Auto-Rotate. Remember: **a 3D reference model is for spatial learning, "
            f"never an exact geometric scan from one photograph.**"
        )

    return (
        f"**[Phase 2 Demo Reply — No Live AI Connected]**\n\n"
        f"Great question about **{analysis.object_name}**! Here's the quick picture:\n\n"
        f"{analysis.plain_english_intro}\n\n"
        f"Right now it breaks into **{len(visible_parts)} visible** parts and **{len(inferred_parts)} hidden/inferred** parts. "
        f"Try asking about **materials**, **hidden parts**, **how it works**, or a specific part like *{analysis.components[0].name}*."
    )
