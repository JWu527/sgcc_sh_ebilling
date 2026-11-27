#!/usr/bin/env python3
"""Install the Shanghai Water HA custom integration safely.

This installer deliberately copies only ``custom_components/sh_water`` from
the configured upstream repository. It never reads credentials, restarts HA, or
overwrites an existing integration.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path


REPOSITORY = "https://github.com/sunflyonbed/ha-sh-water.git"
ARCHIVE_URL = "https://codeload.github.com/sunflyonbed/ha-sh-water/tar.gz/refs/heads/main"
COMPONENT = "sh_water"


class InstallError(RuntimeError):
    pass


def _validate_source(source: Path) -> Path:
    source = source.resolve()
    component = source / "custom_components" / COMPONENT
    if component.is_symlink() or not component.is_dir():
        raise InstallError(f"上游仓库缺少 custom_components/{COMPONENT}")
    for path in component.rglob("*"):
        if path.is_symlink():
            raise InstallError(f"上游组件包含符号链接，拒绝复制: {path}")
        if not path.is_dir() and not path.is_file():
            raise InstallError(f"上游组件包含特殊文件，拒绝复制: {path}")
    return component


def _copy_tree_without_overwrite(source: Path, target: Path) -> None:
    for child in source.iterdir():
        destination = target / child.name
        if destination.exists() or destination.is_symlink():
            raise InstallError(f"目标已存在，拒绝覆盖: {destination}")
        if child.is_dir():
            destination.mkdir()
            _copy_tree_without_overwrite(child, destination)
        elif child.is_file():
            shutil.copy2(child, destination)
        else:
            raise InstallError(f"上游组件包含特殊文件，拒绝复制: {child}")


def copy_component(source_root: Path, config_dir: Path) -> Path:
    """Copy one component into an HA config directory, without overwriting."""

    source_component = _validate_source(source_root)
    config_dir = config_dir.expanduser().resolve()
    if not config_dir.exists():
        raise InstallError(f"HA 配置路径不存在，请先确认挂载路径: {config_dir}")
    if not config_dir.is_dir():
        raise InstallError(f"HA 配置路径不是目录: {config_dir}")
    target_parent = config_dir / "custom_components"
    target = target_parent / COMPONENT
    if target.exists() or target.is_symlink():
        raise InstallError(
            f"目标已存在，出于安全原因不会覆盖: {target}\n"
            "请先备份并手动移走现有组件后再运行。"
        )

    created = False
    try:
        target_parent.mkdir(parents=True, exist_ok=True)
        # mkdir is the ownership claim. If another process creates the target
        # after the initial check, do not touch it or remove it.
        try:
            target.mkdir()
        except FileExistsError as error:
            raise InstallError(f"目标已存在，拒绝覆盖: {target}") from error
        created = True
        _copy_tree_without_overwrite(source_component, target)
    except Exception:
        # The directory was created by this invocation, so only clean this
        # incomplete target. Never remove a pre-existing path.
        if created and target.is_dir() and not target.is_symlink():
            shutil.rmtree(target, ignore_errors=True)
        raise
    return target


def _clone_with_git(workdir: Path) -> Path:
    git = shutil.which("git")
    if not git:
        raise FileNotFoundError("git not found")
    checkout = workdir / "ha-sh-water"
    subprocess.run(
        [git, "clone", "--depth", "1", REPOSITORY, str(checkout)],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return checkout


def _download_archive(workdir: Path) -> Path:
    archive = workdir / "ha-sh-water.tar.gz"
    request = urllib.request.Request(
        ARCHIVE_URL,
        headers={"User-Agent": "sgcc_sh_ebilling-shwater-installer/1"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        with archive.open("wb") as output:
            shutil.copyfileobj(response, output)
    checkout = workdir / "archive-root"
    checkout.mkdir()
    with tarfile.open(archive, "r:gz") as bundle:
        members = bundle.getmembers()
        wanted = f"custom_components/{COMPONENT}/"
        selected = []
        for member in members:
            parts = Path(member.name).parts
            if not parts or parts[0] != "ha-sh-water-main":
                continue
            relative = Path(*parts[1:])
            if str(relative) == wanted.rstrip("/") or str(relative).startswith(wanted):
                # Reject links and absolute/path-traversal entries.
                if (
                    member.issym()
                    or member.islnk()
                    or not (member.isdir() or member.isfile())
                    or relative.is_absolute()
                    or ".." in relative.parts
                ):
                    raise InstallError("上游压缩包包含不安全的组件路径")
                member.name = str(relative)
                selected.append(member)
        if not any(m.name == wanted.rstrip("/") for m in selected):
            raise InstallError("压缩包缺少目标组件")
        bundle.extractall(checkout, members=selected)
    return checkout


def install(config_dir: Path, *, prefer_git: bool = True) -> Path:
    with tempfile.TemporaryDirectory(prefix="sh-water-install-") as temporary:
        workdir = Path(temporary)
        checkout = None
        if prefer_git:
            try:
                checkout = _clone_with_git(workdir)
            except (FileNotFoundError, subprocess.CalledProcessError):
                checkout = None
        if checkout is None:
            checkout = _download_archive(workdir)
        return copy_component(checkout, config_dir)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="安装上海供水 Home Assistant 自定义集成")
    parser.add_argument(
        "config_dir",
        type=Path,
        help="Home Assistant 配置目录，例如 /config 或 C:/ha/config",
    )
    parser.add_argument(
        "--archive-only",
        action="store_true",
        help="不使用 git，直接从固定的 GitHub 源码压缩包下载",
    )
    args = parser.parse_args(argv)
    try:
        target = install(args.config_dir, prefer_git=not args.archive_only)
    except (InstallError, OSError, urllib.error.URLError, subprocess.CalledProcessError) as error:
        print(f"安装失败: {error}", file=sys.stderr)
        return 1
    print(f"已安装到 {target}")
    print("请在 Home Assistant 中重启后，再到 设置 → 设备与服务 → 添加集成 → Shanghai Water。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
