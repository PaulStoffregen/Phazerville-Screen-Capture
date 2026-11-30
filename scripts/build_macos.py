#!/usr/bin/env python3
"""Build a local, self-contained macOS app with statically linked wxWidgets."""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional


ROOT = Path(__file__).resolve().parents[1]
BUILD_ROOT = ROOT / ".build" / "macos"
WX_VERSION = "3.2.12"
WX_SOURCE = BUILD_ROOT / f"wxWidgets-{WX_VERSION}"
WX_BUILD = BUILD_ROOT / "wx-build"
WX_INSTALL = BUILD_ROOT / "wx-install"
DEPLOYMENT_TARGET = "11.0"


def run(command: list[str], cwd: Optional[Path] = None) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def require_tools() -> None:
    missing = [
        tool
        for tool in ("git", "cmake", "make", "clang++")
        if shutil.which(tool) is None
    ]
    if missing:
        raise RuntimeError(
            "Missing build tools: "
            + ", ".join(missing)
            + ". Install Xcode Command Line Tools and CMake, then retry."
        )


def native_architecture() -> str:
    machine = platform.machine().lower()
    if machine in {"arm64", "aarch64"}:
        return "arm64"
    if machine in {"x86_64", "amd64"}:
        return "x86_64"
    raise RuntimeError(f"Unsupported Mac architecture: {machine}")


def ensure_source(source: Path, version: str) -> None:
    if source.exists():
        if not (source / "CMakeLists.txt").is_file():
            raise RuntimeError(
                f"{source} exists but is not a wxWidgets source tree. "
                "Move it aside or remove it before retrying."
            )
        return

    source.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            "git",
            "clone",
            "--depth",
            "1",
            "--branch",
            f"v{version}",
            "https://github.com/wxWidgets/wxWidgets.git",
            str(source),
        ]
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build wxWidgets locally and package a self-contained macOS app."
    )
    parser.add_argument(
        "--arch",
        choices=("arm64", "x86_64"),
        default=None,
        help="Target architecture (defaults to this Mac's architecture).",
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=min(os.cpu_count() or 2, 4),
        help="Maximum parallel wxWidgets build jobs (default: up to 4).",
    )
    parser.add_argument(
        "--wx-source",
        type=Path,
        help="Use an existing wxWidgets source checkout instead of cloning v3.2.12.",
    )
    return parser.parse_args()


def main() -> int:
    if sys.platform != "darwin":
        raise RuntimeError("This script builds a macOS app and must run on macOS.")

    args = parse_args()
    if args.jobs < 1:
        raise RuntimeError("--jobs must be at least 1.")

    require_tools()
    arch = args.arch or native_architecture()
    source = args.wx_source.expanduser().resolve() if args.wx_source else WX_SOURCE
    ensure_source(source, WX_VERSION)

    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    run(
        [
            "cmake",
            "-S",
            str(source),
            "-B",
            str(WX_BUILD),
            "-DCMAKE_BUILD_TYPE=Release",
            f"-DCMAKE_INSTALL_PREFIX={WX_INSTALL}",
            f"-DCMAKE_OSX_ARCHITECTURES={arch}",
            f"-DCMAKE_OSX_DEPLOYMENT_TARGET={DEPLOYMENT_TARGET}",
            "-DwxBUILD_SHARED=OFF",
            "-DwxBUILD_MONOLITHIC=OFF",
        ]
    )
    run(["cmake", "--build", str(WX_BUILD), "--parallel", str(args.jobs)])
    run(["cmake", "--install", str(WX_BUILD)])

    wx_config = WX_INSTALL / "bin" / "wx-config"
    if not wx_config.is_file():
        raise RuntimeError(f"wx-config was not installed at {wx_config}.")

    static_libraries = subprocess.run(
        [str(wx_config), "--static=yes", "--libs"],
        text=True,
        capture_output=True,
    )
    if static_libraries.returncode != 0:
        raise RuntimeError(
            f"{wx_config} could not provide static link flags:\n"
            f"{static_libraries.stderr.strip()}"
        )
    if ".a" not in static_libraries.stdout:
        raise RuntimeError(
            f"{wx_config} did not return static library flags:\n"
            f"{static_libraries.stdout.strip()}"
        )

    run(
        [
            "make",
            "-B",
            "phazerville_screencapture.app",
            "OS=MACOS",
            "MACOS_SIGN_DEPLOY=0",
            f"WXCONFIG={wx_config}",
            "WXCONFIG_ARGS=--static=yes",
            f"MACOS_ARCH={arch}",
            f"MACOSX_DEPLOYMENT_TARGET={DEPLOYMENT_TARGET}",
        ],
        cwd=ROOT,
    )

    app_executable = (
        ROOT
        / "phazerville_screencapture.app"
        / "Contents"
        / "MacOS"
        / "phazerville_screencapture"
    )
    linked_libraries = subprocess.run(
        ["otool", "-L", str(app_executable)],
        text=True,
        capture_output=True,
    )
    if linked_libraries.returncode != 0:
        raise RuntimeError(
            f"otool could not inspect {app_executable}:\n"
            f"{linked_libraries.stderr.strip()}"
        )
    dependencies = [
        line.strip().split(" (", 1)[0]
        for line in linked_libraries.stdout.splitlines()[1:]
    ]
    external_dependencies = [
        dependency
        for dependency in dependencies
        if not dependency.startswith(("/System/Library/", "/usr/lib/"))
    ]
    if external_dependencies:
        raise RuntimeError(
            "The app has non-system dynamic dependencies and is not self-contained:\n"
            + "\n".join(external_dependencies)
        )

    print(f"Built self-contained app: {ROOT / 'phazerville_screencapture.app'}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
        print(f"build_macos.py: {error}", file=sys.stderr)
        raise SystemExit(1) from error
