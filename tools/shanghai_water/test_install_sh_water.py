from __future__ import annotations

import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from install_sh_water import InstallError, copy_component


class InstallerTests(unittest.TestCase):
    def test_copies_only_component_to_config_path_with_spaces(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            config = Path(temp) / "HA config"
            config.mkdir()
            component = root / "custom_components" / "sh_water"
            component.mkdir(parents=True)
            (component / "manifest.json").write_text('{"domain":"sh_water"}', encoding="utf-8")
            (root / "README.md").write_text("ignored", encoding="utf-8")

            target = copy_component(root, config)

            self.assertEqual(target, config.resolve() / "custom_components" / "sh_water")
            self.assertTrue((target / "manifest.json").is_file())
            self.assertFalse((config / "README.md").exists())

    def test_refuses_to_overwrite_existing_component(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            component = root / "custom_components" / "sh_water"
            component.mkdir(parents=True)
            config = Path(temp) / "config"
            existing = config / "custom_components" / "sh_water"
            existing.mkdir(parents=True)
            (existing / "keep.txt").write_text("keep", encoding="utf-8")

            with self.assertRaises(InstallError):
                copy_component(root, config)
            self.assertEqual((existing / "keep.txt").read_text(encoding="utf-8"), "keep")

    def test_rejects_missing_component(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(InstallError):
                copy_component(Path(temp), Path(temp) / "config")

    def test_rejects_source_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            component = root / "custom_components" / "sh_water"
            component.mkdir(parents=True)
            outside = Path(temp) / "outside.txt"
            outside.write_text("outside", encoding="utf-8")
            try:
                (component / "linked.txt").symlink_to(outside)
            except (OSError, NotImplementedError):
                self.skipTest("当前 Windows 环境不允许创建符号链接")
            with self.assertRaises(InstallError):
                copy_component(root, Path(temp) / "config")

    def test_race_during_claim_does_not_remove_target(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            (root / "custom_components" / "sh_water").mkdir(parents=True)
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
