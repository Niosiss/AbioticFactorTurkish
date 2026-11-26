"""Package AbioticFactorTurkish_P.pak into a Vortex & manual-install release zip + SHA256SUMS.txt."""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PAK = REPO_ROOT / "dist" / "AbioticFactorTurkish_P.pak"
DEFAULT_OUT_DIR = REPO_ROOT / "dist"
DEFAULT_VERSION = "1.0.0"

ZIP_PAK_ARCNAME = "AbioticFactor/Content/Paks/~mods/AbioticFactorTurkish_P.pak"
ZIP_GUIDE_ARCNAME = "KURULUM.txt"


def build_kurulum_text(version: str) -> str:
    """Return bilingual (Turkish + English) 30-second install/uninstall guide."""
    return f"""========================================================================
  ABIOTIC FACTOR - TÜRKÇE YAMA (v{version})
  30 Saniyede Kurulum & Kaldırma Rehberi / Quick Install & Uninstall
========================================================================

[TR] KURULUM (MANUEL - 30 SANİYE)
------------------------------------------------------------------------
1. Steam'de "Abiotic Factor" oyununa sağ tıklayın:
   Yönet (Manage) -> Yerel dosyalara göz at (Browse local files)
2. Bu zip arşivinin içindeki "AbioticFactor" klasörünü açılan oyun
   klasörünün üzerine bırakın (veya .pak dosyasını şuraya kopyalayın):
   <Oyun Klasörü>\\AbioticFactor\\Content\\Paks\\~mods\\AbioticFactorTurkish_P.pak
   (~mods klasörü yoksa kendiniz oluşturabilirsiniz.)
3. Oyunu başlatın ve şu menüden Türkçeyi seçin:
   Settings -> Accessibility -> Language -> Türkçe
   (İngilizce korunur; istediğiniz zaman geri dönebilirsiniz.)

[TR] VORTEX İLE KURULUM
------------------------------------------------------------------------
1. Bu .zip dosyasını doğrudan Vortex Mod Manager'a sürükleyip bırakın.
2. "Install" ve "Enable" seçeneklerine tıklayın (klasör yapısı
   AbioticFactor/Content/Paks/~mods/ ile otomatik uyumludur).

[TR] KALDIRMA
------------------------------------------------------------------------
- Manuel kurulumda:
  AbioticFactor\\Content\\Paks\\~mods\\AbioticFactorTurkish_P.pak
  dosyasını silin.
- Vortex'te: Modu "Disable" / "Uninstall" yapın.

[TR] CO-OP / ÇOK OYUNCULU & EAC NOTU
------------------------------------------------------------------------
- Bu mod yalnızca istemci tarafında (client-side) çalışan saf bir .pak
  yerelleştirme paketidir (.exe veya .dll içermez).
- Co-op / Dedicated sunucularda diğer oyuncuların modu kurması
  gerekmez; Easy Anti-Cheat (EAC) ile uyumludur.

========================================================================

[EN] INSTALLATION (MANUAL - 30 SECONDS)
------------------------------------------------------------------------
1. Right-click "Abiotic Factor" in Steam:
   Manage -> Browse local files
2. Extract the "AbioticFactor" folder from this zip into your game root
   directory (or copy the .pak file directly to):
   <Game Root>\\AbioticFactor\\Content\\Paks\\~mods\\AbioticFactorTurkish_P.pak
   (Create the ~mods folder if it does not exist.)
3. Launch the game and select Turkish:
   Settings -> Accessibility -> Language -> Türkçe
   (Original English localization is preserved.)

[EN] VORTEX MOD MANAGER
------------------------------------------------------------------------
1. Drag and drop this .zip archive into Vortex Mod Manager.
2. Click Install and Enable (archive layout matches
   AbioticFactor/Content/Paks/~mods/ out of the box).

[EN] UNINSTALL
------------------------------------------------------------------------
- Manual: Delete
  AbioticFactor\\Content\\Paks\\~mods\\AbioticFactorTurkish_P.pak
- Vortex: Disable or Uninstall the mod.

[EN] CO-OP & EAC SAFETY NOTE
------------------------------------------------------------------------
- Client-side localization-only .pak (no .exe or .dll files).
- Safe for Co-op / multiplayer and compatible with Easy Anti-Cheat.
========================================================================
"""


def sha256_file(path: Path) -> str:
    """Compute lowercase hexadecimal SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_rebuild(pak_path: Path) -> None:
    """Run scripts/build_mod.py --qa --strict to rebuild the .pak."""
    build_script = REPO_ROOT / "scripts" / "build_mod.py"
    cmd = [sys.executable, str(build_script), "--qa", "--strict", "-o", str(pak_path)]
    print(f"Rebuilding .pak via: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=str(REPO_ROOT), check=False)
    if result.returncode != 0:
        raise RuntimeError(f"build_mod.py failed with exit code {result.returncode}")


def package_release(
    *,
    version: str = DEFAULT_VERSION,
    pak_path: Path = DEFAULT_PAK,
    out_dir: Path = DEFAULT_OUT_DIR,
    rebuild: bool = False,
) -> tuple[Path, Path]:
    """Create release zip and SHA256SUMS.txt, returning (zip_path, checksums_path)."""
    clean_version = version.lstrip("vV").strip()
    if not clean_version:
        raise ValueError("Version string must not be empty.")

    pak_path = pak_path.resolve()
    out_dir = out_dir.resolve()

    if rebuild:
        run_rebuild(pak_path)

    if not pak_path.is_file() or pak_path.stat().st_size == 0:
        raise FileNotFoundError(
            f"Compiled .pak not found or empty: {pak_path}. "
            "Run scripts/build_mod.py or pass --rebuild."
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    zip_name = f"AbioticFactorTurkish_v{clean_version}.zip"
    zip_path = out_dir / zip_name
    checksums_path = out_dir / "SHA256SUMS.txt"

    kurulum_bytes = build_kurulum_text(clean_version).encode("utf-8")

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.write(pak_path, arcname=ZIP_PAK_ARCNAME)
        zf.writestr(ZIP_GUIDE_ARCNAME, kurulum_bytes)

    pak_sha = sha256_file(pak_path)
    zip_sha = sha256_file(zip_path)
    checksums_content = (
        f"{pak_sha}  {pak_path.name}\n"
        f"{zip_sha}  {zip_path.name}\n"
    )
    checksums_path.write_text(checksums_content, encoding="utf-8", newline="\n")

    print(f"Created release archive: {zip_path} ({zip_path.stat().st_size:,} bytes)")
    print(f"Created checksums file:  {checksums_path}")
    print(f"  {pak_sha}  {pak_path.name}")
    print(f"  {zip_sha}  {zip_path.name}")
    return zip_path, checksums_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Package AbioticFactorTurkish_P.pak into a release zip with SHA256SUMS.txt."
    )
    parser.add_argument(
        "--version",
        default=DEFAULT_VERSION,
        help=f"Release version without leading 'v' (default: {DEFAULT_VERSION})",
    )
    parser.add_argument(
        "--pak",
        type=Path,
        default=DEFAULT_PAK,
        help=f"Path to compiled .pak file (default: {DEFAULT_PAK})",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help=f"Output directory for zip and SHA256SUMS.txt (default: {DEFAULT_OUT_DIR})",
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Run scripts/build_mod.py --qa --strict before packaging",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        package_release(
            version=args.version,
            pak_path=args.pak,
            out_dir=args.out_dir,
            rebuild=args.rebuild,
        )
    except Exception as exc:
        print(f"Packaging failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
