from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from install_sh_water import InstallError, copy_component, install


def make_source(root: Path) -> Path:
    component = root / "custom_components" / "sh_water"
    component.mkdir(parents=True)
    (component / "manifest.json").write_text('{"domain":"sh_water"}', encoding="utf-8")
    (component / "sensor.py").write_text("# test", encoding="utf-8")
    return root


class InstallerTests(unittest.TestCase):
    def test_explicit_source_with_spaces_copies_only_component(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = make_source(Path(temp) / "submodule source")
            config = Path(temp) / "HA config"
            config.mkdir()

            target = install(config, source_dir=root)

            self.assertEqual(target, config / "custom_components" / "sh_water")
            self.assertTrue((target / "manifest.json").is_file())
            self.assertFalse((config / "README.md").exists())

    def test_invalid_explicit_source_never_falls_back_to_network(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / "config"
            config.mkdir()
            missing = Path(temp) / "missing submodule"
            with patch("install_sh_water._download_archive", side_effect=AssertionError("network fallback")):
                with self.assertRaises(InstallError):
                    install(config, source_dir=missing)

    def test_refuses_to_overwrite_existing_component(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = make_source(Path(temp) / "source")
            config = Path(temp) / "config"
            existing = config / "custom_components" / "sh_water"
            existing.mkdir(parents=True)
            (existing / "keep.txt").write_text("keep", encoding="utf-8")
            with self.assertRaises(InstallError):
                copy_component(root, config)
            self.assertEqual((existing / "keep.txt").read_text(encoding="utf-8"), "keep")

    def test_rejects_missing_component(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / "config"
            config.mkdir()
            with self.assertRaises(InstallError):
                copy_component(Path(temp), config)

    def test_race_during_claim_does_not_remove_target(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = make_source(Path(temp) / "source")
            config = Path(temp) / "config"
            config.mkdir()
            original_mkdir = Path.mkdir

            def race_mkdir(path, *args, **kwargs):
                if path.name == "sh_water" and path.parent.name == "custom_components":
                    original_mkdir(path, *args, **kwargs)
                    raise FileExistsError(path)
                return original_mkdir(path, *args, **kwargs)

            with patch.object(Path, "mkdir", race_mkdir):
                with self.assertRaises(InstallError):
                    copy_component(root, config)
            self.assertTrue((config / "custom_components" / "sh_water").is_dir())


if __name__ == "__main__":
    unittest.main()
