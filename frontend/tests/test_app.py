"""Automated verification suite for Reverse Engineer Everyday Objects."""

from __future__ import annotations

import io
import json
import struct
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from PIL import Image
from streamlit.testing.v1 import AppTest

from components.confidence import classify_confidence
from components.viewer_3d import _build_dynamic_viewer_html
from data.mock_objects import (
    generate_demo_chat_response,
    get_demo_objects,
)
from services.ai_chat_bridge import ask_object_question, build_dynamic_starter_questions
from services.vision_ai import DynamicObjectAnalysisResult, demo_to_analysis_result
from utils.image_utils import validate_and_process_image
from utils.model_matcher import detect_assembly_type, match_object_to_3d_assembly

APP_PATH = str(ROOT_DIR / "app.py")


class DummyUpload:
    """Minimal UploadedFile mock for unit-testing Pillow validation."""

    def __init__(self, name: str, data: bytes) -> None:
        self.name = name
        self._data = data

    def getvalue(self) -> bytes:
        return self._data


def _read_glb_node_names(glb_path: Path) -> set[str]:
    raw = glb_path.read_bytes()
    magic, version, total_len = struct.unpack("<III", raw[:12])
    assert magic == 0x46546C67, f"Invalid GLB magic in {glb_path}"
    assert version == 2, f"Expected glTF 2.0 in {glb_path}"
    assert total_len == len(raw), f"Length mismatch in {glb_path}"

    json_len, json_type = struct.unpack("<II", raw[12:20])
    assert json_type == 0x4E4F534A
    gltf = json.loads(raw[20 : 20 + json_len].decode("utf-8"))
    return {node["name"] for node in gltf.get("nodes", []) if "name" in node}


class TestAssetsAndMockData(unittest.TestCase):
    def test_glb_models_and_node_refs_match(self) -> None:
        demos = get_demo_objects()
        self.assertEqual(
            set(demos.keys()),
            {
                "dslr_camera",
                "desk_fan",
                "smartwatch",
                "mechanical_keyboard",
                "piston_engine",
                "bicycle",
                "coffee_maker",
                "analog_clock",
            },
        )
        for obj in demos.values():
            glb_path = Path(obj.model_asset.asset_path)
            self.assertTrue(glb_path.is_file(), f"Missing GLB: {glb_path}")
            self.assertFalse(obj.model_asset.is_exact_reconstruction)
            for comp in obj.components:
                self.assertTrue(bool(comp.plain_english))
                self.assertTrue(bool(comp.analogy))
                self.assertGreater(comp.confidence_pct, 0)
            img_path = Path(obj.reference_image_path)
            self.assertTrue(img_path.is_file(), f"Missing image: {img_path}")

    def test_model_matcher_covers_all_core_categories(self) -> None:
        self.assertEqual(detect_assembly_type("DSLR Mirrorless Camera", "Optics"), "camera")
        self.assertEqual(detect_assembly_type("Apple Watch Series", "Wearable"), "smartwatch")
        self.assertEqual(detect_assembly_type("Tabletop Desk Fan", "Appliance"), "desk_fan")
        self.assertEqual(detect_assembly_type("Mechanical Keyboard", "Computing"), "mechanical_keyboard")
        self.assertEqual(detect_assembly_type("4-Stroke Piston Engine", "Powertrain"), "piston_engine")
        self.assertEqual(detect_assembly_type("Unknown Toaster Gadget", "Kitchen"), "generic_device")

        demos = get_demo_objects()
        cam_plan = match_object_to_3d_assembly(
            demos["dslr_camera"].object_name,
            demos["dslr_camera"].category,
            demos["dslr_camera"].components,
        )
        self.assertEqual(cam_plan.assembly_type, "camera")
        self.assertGreaterEqual(len(cam_plan.pins), 8)
        self.assertFalse(cam_plan.is_exact_reconstruction)
        self.assertIn("mapped to detected object category", cam_plan.badge_text)

    def test_confidence_classifier_tiers(self) -> None:
        high = classify_confidence("High", 95, "visible")
        med = classify_confidence("Medium", 75, "inferred")
        low = classify_confidence("Low", 55, "inferred")
        self.assertEqual(high.tier_label, "High Confidence")
        self.assertEqual(med.tier_label, "Moderate • Estimated")
        self.assertEqual(low.tier_label, "Speculative • Needs Inspection")

    def test_image_validation_handles_valid_and_invalid_files(self) -> None:
        buf = io.BytesIO()
        Image.new("RGB", (320, 240), color=(20, 40, 80)).save(buf, format="PNG")
        valid = DummyUpload("sample_fan.png", buf.getvalue())
        img_bytes, meta, err = validate_and_process_image(valid)
        self.assertIsNone(err)
        self.assertIsNotNone(img_bytes)
        assert meta is not None
        self.assertEqual(meta["width"], 320)
        self.assertEqual(meta["height"], 240)

        _, _, err_ext = validate_and_process_image(DummyUpload("notes.txt", b"hello"))
        self.assertIsNotNone(err_ext)

        _, _, err_empty = validate_and_process_image(DummyUpload("empty.png", b""))
        self.assertIsNotNone(err_empty)

        _, _, err_bad = validate_and_process_image(DummyUpload("broken.jpg", b"not-an-image"))
        self.assertIsNotNone(err_bad)

    def test_dynamic_schema_3d_injection_and_chat_bridge(self) -> None:
        sample_payload = {
            "object_name": "Kodak PIXPRO Bridge Camera",
            "category": "Photography • Optics",
            "one_line_summary": "A bridge camera focusing light through a zoom lens onto a CMOS sensor.",
            "working_principle_steps": [
                {"step_number": 1, "title": "Light Enters Lens", "explanation": "Glass elements focus light."},
            ],
            "parts": [
                {
                    "id": f"cam_part_{i}",
                    "name": f"Camera Part {i}",
                    "visibility": "VISIBLE IN PHOTO" if i < 4 else "HIDDEN INSIDE",
                    "description": "Custom camera component.",
                    "material": "Magnesium Alloy",
                    "function": "Optical framing",
                    "confidence": 0.92,
                    "shape": ["box", "cylinder", "sphere", "torus", "cone"][i % 5],
                    "size": [1.0, 0.8, 0.6],
                    "base_position": [0.0, 0.0, i * 0.2],
                    "explode_vector": [0.0, 0.5, 0.8],
                    "color": "#1e293b",
                }
                for i in range(6)
            ],
        }
        validated = DynamicObjectAnalysisResult.model_validate(sample_payload)
        self.assertEqual(validated.object_name, "Kodak PIXPRO Bridge Camera")
        self.assertEqual(len(validated.parts), 6)

        viewer_html = _build_dynamic_viewer_html(
            object_name=validated.object_name,
            parts=[p.model_dump() for p in validated.parts],
            selected_part_id="cam_part_0",
            badge_text="Dynamic AI 3D Assembly",
        )
        self.assertIn("Kodak PIXPRO Bridge Camera", viewer_html)
        self.assertIn("Camera Part 0", viewer_html)
        self.assertNotIn("Oscillating Electric Desk Fan", viewer_html)

        demo_cam = get_demo_objects()["dslr_camera"]
        demo_dict = demo_to_analysis_result(demo_cam)
        self.assertTrue(demo_dict["is_demo"])
        reply = generate_demo_chat_response(demo_cam, "Which parts are inferred?")
        self.assertIn("Phase 2 Demo Reply", reply)

        starters = build_dynamic_starter_questions(demo_cam, demo_cam.components[0])
        self.assertTrue(any("breaks?" in q for q in starters))
        ans, is_live = ask_object_question(
            demo_cam,
            demo_cam.components[0],
            [],
            f"What happens if {demo_cam.components[0].name} breaks?",
        )
        self.assertFalse(is_live)
        self.assertIn("Simulated Demo Reply", ans)


class TestStreamlitAppPages(unittest.TestCase):
    def test_home_page_renders_and_sample_navigation(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=20).run()
        self.assertFalse(at.exception)
        at.button(key="home_analyse_empty_btn").click().run()
        self.assertFalse(at.exception)
        self.assertTrue(len(at.warning) >= 1)

        at.button(key="home_demo_demo_dslr_camera").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["active_analysis"].object_id, "dslr_camera")

    def test_explore_parts_and_steps_tabs(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=20).run()
        at.switch_page("app_pages/dashboard.py").run()
        self.assertFalse(at.exception)

        # Parts selection (active object defaults to dslr_camera)
        at.button(key="exp_card_cam_shutter").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["selected_component_id"], "cam_shutter")

        # Working principle stepper bounds & reset on object switch
        self.assertTrue(at.button(key="wp_prev_btn").disabled)
        total = len(at.session_state["active_analysis"].working_steps)
        for _ in range(total - 1):
            at.button(key="wp_next_btn").click().run()
            self.assertFalse(at.exception)
        self.assertEqual(at.session_state["working_step_index"], total - 1)
        self.assertTrue(at.button(key="wp_next_btn").disabled)

        at.button(key="sb_switch_demo_bicycle").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["active_analysis"].object_id, "bicycle")
        self.assertEqual(at.session_state["working_step_index"], 0)

    def test_explore_compare_and_chat_tabs(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=20).run()
        at.switch_page("app_pages/dashboard.py").run()
        self.assertFalse(at.exception)
        hid = at.session_state["active_history_id"]

        # Compare tab interactions
        left_before = at.session_state["compare_left_id"]
        right_before = at.session_state["compare_right_id"]
        at.button(key="cmp_swap_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["compare_left_id"], right_before)
        self.assertEqual(at.session_state["compare_right_id"], left_before)

        at.selectbox(key=f"cmp_select_right_{hid}").select(right_before).run()
        self.assertFalse(at.exception)
        self.assertTrue(len(at.warning) >= 1)
        at.button(key="cmp_fix_dup_btn").click().run()
        self.assertFalse(at.exception)
        self.assertNotEqual(at.session_state["compare_left_id"], at.session_state["compare_right_id"])

        # Chat tab interactions
        at.chat_input[0].set_value("Explain how this works like I'm 12").run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["chat_histories"][hid]), 2)

        more_key = f"chat_more_{hid}"
        at.pills(key=more_key).set_value(at.pills(key=more_key).options[0]).run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["chat_histories"][hid]), 4)

        at.button(key="chat_clear_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["chat_histories"][hid]), 0)

    def test_history_page_switches_object(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=20).run()
        at.switch_page("app_pages/history.py").run()
        self.assertFalse(at.exception)
        at.button(key="hist_open_demo_coffee_maker").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["active_analysis"].object_id, "coffee_maker")


if __name__ == "__main__":
    unittest.main(verbosity=2)
