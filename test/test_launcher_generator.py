#!/usr/bin/env python3
"""Unit tests for lib/launcher_generator.py."""

import py_compile
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parent.parent
GENERATOR_SCRIPT = ROOT / "lib" / "launcher_generator.py"


class TestLauncherGenerator(unittest.TestCase):
    def test_script_exists_and_executable(self):
        self.assertTrue(GENERATOR_SCRIPT.is_file(), f"{GENERATOR_SCRIPT} does not exist")
        import os

        self.assertTrue(os.access(GENERATOR_SCRIPT, os.X_OK), f"{GENERATOR_SCRIPT} is not executable")

    def test_py_compile_syntax(self):
        compiled = py_compile.compile(str(GENERATOR_SCRIPT), doraise=True)
        self.assertIsNotNone(compiled)

    def test_cli_usage_on_missing_args(self):
        result = subprocess.run(
            [sys.executable, str(GENERATOR_SCRIPT)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("Usage: launcher_generator.py", result.stderr)

    def test_launcher_generation_on_wordcraft(self):
        wordcraft_src = ROOT / "source" / "wordcraft"
        if not wordcraft_src.is_dir():
            self.skipTest(f"source/wordcraft not present at {wordcraft_src}")

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            tmp_src = tmp_root / "wordcraft"
            # Copy source/wordcraft to temp dir to avoid mutating main workspace
            shutil.copytree(
                wordcraft_src,
                tmp_src,
                ignore=shutil.ignore_patterns(".git", "target", "apps/*-android"),
            )

            cmd = [
                sys.executable,
                str(GENERATOR_SCRIPT),
                str(ROOT),
                str(tmp_src),
                "wordcraft",
                "WordCraft",
                "34",
                "WordCraft",
                "com.artcraft.wordcraft",
                "",
                "false",
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(
                result.returncode,
                0,
                f"launcher_generator.py failed: stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
            )

            android_app_dir = tmp_src / "apps" / "wordcraft-android"
            self.assertTrue(android_app_dir.is_dir(), "apps/wordcraft-android directory not created")
            self.assertTrue(
                (android_app_dir / ".artcraft-android-builder-generated").is_file(),
                ".artcraft-android-builder-generated marker missing",
            )
            self.assertTrue((android_app_dir / "Cargo.toml").is_file(), "Cargo.toml missing")
            self.assertTrue((android_app_dir / "src" / "lib.rs").is_file(), "src/lib.rs missing")
            self.assertTrue((android_app_dir / "src" / "mcp_http.rs").is_file(), "src/mcp_http.rs missing")
            self.assertTrue(
                (android_app_dir / "src" / "mobile_text_bar.rs").is_file(),
                "src/mobile_text_bar.rs missing",
            )
            lib_rs = (android_app_dir / "src" / "lib.rs").read_text()
            self.assertIn("if inner.autosaves() && inner.session.dirty", lib_rs)
            self.assertNotIn("if inner.session.dirty && inner.session.path.is_some()", lib_rs)
            self.assertIn("self.saf_state.mirror.track(0, path);", lib_rs)
            self.assertIn("self.inner.open_from_platform(path, None)", lib_rs)
            self.assertNotIn("saf::picker_name(path)", lib_rs)

            system_fonts_rs = (android_app_dir / "src" / "system_fonts.rs").read_text()
            self.assertIn('std::env::set_var("CRAFT_FONT_STORE", &font_store);', system_fonts_rs)

    def test_launcher_generation_on_figcraft(self):
        figcraft_src = ROOT / "source" / "figcraft"
        if not figcraft_src.is_dir():
            self.skipTest(f"source/figcraft not present at {figcraft_src}")

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            tmp_src = tmp_root / "figcraft"
            shutil.copytree(
                figcraft_src,
                tmp_src,
                ignore=shutil.ignore_patterns(".git", "target", "apps/*-android"),
            )

            cmd = [
                sys.executable,
                str(GENERATOR_SCRIPT),
                str(ROOT),
                str(tmp_src),
                "figcraft",
                "FigCraft",
                "34",
                "FigCraft",
                "com.artcraft.figcraft",
                "",
                "false",
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(
                result.returncode,
                0,
                f"launcher_generator.py failed: stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
            )

            android_app_dir = tmp_src / "apps" / "figcraft-android"
            cargo_toml = (android_app_dir / "Cargo.toml").read_text()
            self.assertIn("figcraft-text = { workspace = true }", cargo_toml)
            lib_rs = (android_app_dir / "src" / "lib.rs").read_text()
            self.assertIn("figcraft_text::scan_system_fonts();", lib_rs)
            self.assertIn("figcraft_text::rescan_system_fonts();", lib_rs)
            self.assertIn("system_fonts::refresh_font_links();", lib_rs)

    def _generate_minimal_gridcraft(self, tmp_root, quit_rs):
        """Generate the launcher for a skeleton GridCraft workspace whose UI crate declares only
        the API the close path is generated from, and return the generated `src/lib.rs`."""
        src = tmp_root / "gridcraft"
        (src / "crates" / "engine" / "src").mkdir(parents=True)
        (src / "crates" / "ui-egui" / "src" / "app").mkdir(parents=True)
        (src / "apps" / "gridcraft" / "src").mkdir(parents=True)
        (src / "assets" / "app-icon").mkdir(parents=True)
        (src / "Cargo.toml").write_text(
            '[workspace]\nmembers = ["crates/*", "apps/*"]\nresolver = "2"\n'
            '[workspace.package]\nversion = "0.20.0"\n'
            '[workspace.dependencies]\negui = "0.37"\neframe = "0.37"\n'
        )
        for rel, name in (("crates/engine", "gridcraft-engine"), ("crates/ui-egui", "gridcraft-ui-egui"), ("apps/gridcraft", "gridcraft")):
            (src / rel / "Cargo.toml").write_text(f'[package]\nname = "{name}"\nversion = "0.20.0"\n')
        (src / "crates" / "ui-egui" / "src" / "lib.rs").write_text(
            "pub use services::Services;\n"
            "pub struct SheetApp {\n"
            "    pub editor: Option<editor::EditState>,\n"
            "    pub text_box_editor: Option<text_box::EditState>,\n"
            "    pub dialog: Option<dialogs::Dialog>,\n"
            "    pub backstage: Option<backstage::Backstage>,\n"
            "    pub message: Option<(String, String)>,\n"
            "    pub selected_object: Option<ObjRef>,\n"
            "    pub allow_close: bool,\n"
            "}\n"
            "impl SheetApp {\n"
            "    pub fn new(session: Session, services: Services) -> Self { todo!() }\n"
            "    pub fn logic(&mut self, ctx: &egui::Context) {}\n"
            "    pub fn ui(&mut self, ui: &mut egui::Ui) {}\n"
            "    pub fn raw_input_hook(&mut self, ctx: &egui::Context, raw: &mut egui::RawInput) {}\n"
            "}\n"
        )
        (src / "crates" / "ui-egui" / "src" / "app" / "quit.rs").write_text(quit_rs)
        chunk = lambda tag, data: struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
        (src / "assets" / "app-icon" / "gridcraft.png").write_bytes(
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\0\0\0\0\0"))
            + chunk(b"IEND", b"")
        )
        cmd = [
            sys.executable, str(GENERATOR_SCRIPT), str(ROOT), str(src), "gridcraft", "GridCraft", "34",
            "GridCraft", "com.artcraft.gridcraft", "", "false",
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=src)
        self.assertEqual(result.returncode, 0, f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")
        return (src / "apps" / "gridcraft-android" / "src" / "lib.rs").read_text()

    def test_gridcraft_back_button_asks_its_close_path(self):
        # #251: GridCraft 0.20 has no `close_requested`, so the back button finished the app with
        # the workbook unsaved. Its desktop close path is `close_decision(ctx)` + `allow_close`.
        quit_rs = (
            "impl SheetApp {\n"
            "    pub fn close_decision(&mut self, ctx: &egui::Context) -> CloseDecision { todo!() }\n"
            "}\n"
            "fn menus(ctx: &egui::Context) -> bool { egui::Popup::is_any_open(ctx) }\n"
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            lib_rs = self._generate_minimal_gridcraft(Path(tmp_dir), quit_rs)
        close = lib_rs[lib_rs.index("    fn request_close(&mut self, ctx: &egui::Context) {"):]
        close = close[: close.index("\n    }\n")]
        self.assertIn("if self.inner.close_decision(ctx) != Default::default() {\n            return;\n        }", close)
        self.assertLess(close.index("close_decision(ctx)"), close.index("finish_activity(&self.app);"))
        # Answering "Save"/"Don't Save" for every workbook sets `allow_close`: the app finishes then.
        self.assertIn(
            "if !self.closing && self.inner.allow_close {\n", lib_rs
        )
        quit = lib_rs[lib_rs.index("if !self.closing && self.inner.allow_close {"):]
        self.assertLess(quit.index("self.persist_now();"), quit.index("finish_activity(&self.app);"))
        # GridCraft reads Escape without consuming it, so whatever was open before the pass owns
        # the back press (it closes as Escape) and the app stays.
        ui = lib_rs[lib_rs.index("    fn ui(&mut self, ui: &mut egui::Ui, frame: &mut eframe::Frame) {"):]
        owned = ui.index("let back_owned = self.back_pending")
        self.assertLess(owned, ui.index("self.inner.ui(ui);"))
        for check in (
            "self.inner.dialog.is_some()",
            "self.inner.editor.is_some()",
            "self.inner.text_box_editor.is_some()",
            "self.inner.backstage.is_some()",
            "self.inner.message.is_some()",
            "self.inner.selected_object.is_some()",
            "egui::Popup::is_any_open(ui.ctx())",
        ):
            self.assertIn(check, ui[owned : ui.index("self.inner.ui(ui);")])
        self.assertIn("egui::Key::Escape)) && !back_owned {", ui)
        self.assertIn("self.request_close(ui.ctx());", ui)

    def test_gridcraft_without_close_decision_keeps_the_plain_close(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            lib_rs = self._generate_minimal_gridcraft(Path(tmp_dir), "")
        self.assertIn("    fn request_close(&mut self) {", lib_rs)
        self.assertIn("self.request_close();", lib_rs)
        self.assertNotIn("back_owned", lib_rs)
        self.assertNotIn("close_decision", lib_rs)
        self.assertNotIn("allow_close", lib_rs)


if __name__ == "__main__":
    unittest.main()
