"""Pack a staged mod directory into a UE 5.4 .pak archive using repak."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPAK = REPO_ROOT / "tools" / "repak" / "repak.exe"
DEFAULT_STAGING = REPO_ROOT / "staging"
DEFAULT_OUTPUT = REPO_ROOT / "dist" / "AbioticFactorTurkish_P.pak"
DEFAULT_MOUNT_POINT = "../../../"
DEFAULT_PAK_VERSION = "V11"


def find_repak(explicit_path: Path | None = None) -> Path:
    """Resolve the repak executable path."""
    if explicit_path is not None:
        if explicit_path.is_file():
            return explicit_path
        raise FileNotFoundError(f"repak executable not found: {explicit_path}")

    if DEFAULT_REPAK.is_file():
        return DEFAULT_REPAK

    which_repak = shutil.which("repak")
    if which_repak:
        return Path(which_repak)

    raise FileNotFoundError(
        f"repak executable not found at {DEFAULT_REPAK} or on PATH"
    )


def validate_staging_dir(staging_dir: Path, *, allow_any_root: bool = False) -> list[Path]:
    """Validate staging directory layout and return staged files."""
    if not staging_dir.is_dir():
        raise FileNotFoundError(f"Staging directory does not exist: {staging_dir}")

    files = [p for p in staging_dir.rglob("*") if p.is_file()]
    if not files:
        raise ValueError(f"Staging directory is empty: {staging_dir}")

    if not allow_any_root and not (staging_dir / "AbioticFactor").is_dir():
        raise ValueError(
            f"Staging directory {staging_dir} must contain an 'AbioticFactor/' "
            "directory (e.g. AbioticFactor/Content/Localization/Game/...). "
            "Pass --allow-any-root to bypass this check."
        )

    return files


def pack_mod(
    staging_dir: Path,
    output_pak: Path = DEFAULT_OUTPUT,
    *,
    mount_point: str = DEFAULT_MOUNT_POINT,
    version: str = DEFAULT_PAK_VERSION,
    compression: str | None = None,
    path_hash_seed: str | None = None,
    repak_path: Path | None = None,
    allow_any_root: bool = False,
    verbose: bool = False,
) -> Path:
    """Pack staging_dir into output_pak using repak."""
    repak_exe = find_repak(repak_path)
    staging_dir = staging_dir.resolve()
    output_pak = output_pak.resolve()

    staged_files = validate_staging_dir(staging_dir, allow_any_root=allow_any_root)
    output_pak.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        str(repak_exe),
        "pack",
        "--version",
        version,
        "--mount-point",
        mount_point,
    ]
    if compression:
        cmd.extend(["--compression", compression])
    if path_hash_seed is not None:
        cmd.extend(["--path-hash-seed", path_hash_seed])
    if verbose:
        cmd.append("--verbose")
    cmd.extend([str(staging_dir), str(output_pak)])

    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"repak pack failed (exit {result.returncode}): {detail}")

    if not output_pak.is_file() or output_pak.stat().st_size == 0:
        raise RuntimeError(f"Expected packed .pak file was not created: {output_pak}")

    if verbose and result.stdout.strip():
        print(result.stdout.strip())
    print(
        f"Packed {len(staged_files)} file(s) from {staging_dir} -> "
        f"{output_pak} ({output_pak.stat().st_size:,} bytes)"
    )
    return output_pak


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Pack staged Abiotic Factor localization files into a UE 5.4 .pak mod."
    )
    parser.add_argument(
        "staging_dir",
        nargs="?",
        type=Path,
        default=DEFAULT_STAGING,
        help=f"Staging root containing AbioticFactor/Content/... (default: {DEFAULT_STAGING})",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output .pak file path (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "-m",
        "--mount-point",
        default=DEFAULT_MOUNT_POINT,
        help=f"UE pak mount point (default: {DEFAULT_MOUNT_POINT})",
    )
    parser.add_argument(
        "--version",
        default=DEFAULT_PAK_VERSION,
        help=f"repak pak format version (default: {DEFAULT_PAK_VERSION})",
    )
    parser.add_argument(
        "--compression",
        choices=["Zlib", "Gzip", "Oodle", "Zstd", "LZ4"],
        default=None,
        help="Optional pak compression algorithm (default: None)",
    )
    parser.add_argument(
        "--path-hash-seed",
        default=None,
        help="Optional path hash seed for >= V10 paks",
    )
    parser.add_argument(
        "--repak",
        type=Path,
        default=None,
        help=f"Path to repak.exe (default: {DEFAULT_REPAK})",
    )
    parser.add_argument(
        "--allow-any-root",
        action="store_true",
        help="Allow staging directory without top-level AbioticFactor/ folder",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose repak output",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        pack_mod(
            staging_dir=args.staging_dir,
            output_pak=args.output,
            mount_point=args.mount_point,
            version=args.version,
            compression=args.compression,
            path_hash_seed=args.path_hash_seed,
            repak_path=args.repak,
            allow_any_root=args.allow_any_root,
            verbose=args.verbose,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
