"""Build the Phase 1 Turkish localization Proof-of-Concept .pak for Abiotic Factor."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from scripts.pack_mod import DEFAULT_OUTPUT, pack_mod  # noqa: E402
from ue_loc import LocMeta, LocRes  # noqa: E402

REQUIRED_TURKISH_CHARS = "çğıİöşüÇĞIÖŞÜ"

POC_TRANSLATIONS: dict[tuple[str, str], str] = {
    # Main Menu
    ("StringTable_MenuText", "menu_play"): "Tesise Gir",
    ("StringTable_MenuText", "menu_continue"): "Oyunu Yükle",
    ("StringTable_MenuText", "menu_hostgame"): "Yeni Oyun Başlat",
    ("StringTable_MenuText", "menu_join"): "Katıl",
    ("StringTable_MenuText", "menu_tiedentity"): "Özelleştirme",
    ("StringTable_MenuText", "menu_mods"): "MODLAR",
    ("StringTable_MenuText", "menu_settings"): "Ayarlar",
    ("StringTable_MenuText", "menu_tutorial"): "Girişi Tekrar Oyna",
    ("StringTable_MenuText", "menu_credits"): "Emeği Geçenler — Türkçe Test (çğıİöşü ÇĞIİÖŞÜ)",
    ("StringTable_MenuText", "menu_quit"): "Çıkış",
    ("StringTable_MenuText", "menu_quitgame"): "Oyundan Çık",
    (
        "StringTable_MenuText",
        "menu_quit_description",
    ): "Meslektaşlarınızı geride bırakmak istediğinizden emin misiniz?",
    (
        "StringTable_MenuText",
        "menu_quit_subtext",
    ): "Meslektaşlarınızı geride bırakmak istediğinizden emin misiniz?",
    ("StringTable_MenuText", "menu_back"): "Geri",
    ("StringTable_MenuText", "menu_save_settings"): "KAYDET",
    # Settings Tabs
    ("StringTable_MenuText", "settings_gameplay"): "OYNANIŞ",
    ("StringTable_MenuText", "settings_graphics"): "GRAFİK",
    ("StringTable_MenuText", "settings_audio"): "SES",
    ("StringTable_MenuText", "settings_controls"): "KONTROLLER",
    ("StringTable_MenuText", "settings_accessibility"): "ERİŞİLEBİLİRLİK",
    (
        "StringTable_MenuText",
        "menu_leaveaccessibilityfeedback",
    ): "Erişilebilirlik Geri Bildirimi Gönder",
    # Accessibility & Language Settings
    (
        "StringTable_Settings",
        "category_language",
    ): "Dil — Türkçe Mod Testi (çğıİöşü ÇĞIİÖŞÜ)",
    ("StringTable_Settings", "category_accessibility_text"): "Erişilebilirlik - Metin",
    ("StringTable_Settings", "category_accessibility_subtitles"): "Erişilebilirlik - Altyazılar",
    ("DT_AccessibilitySettings", "Language_DisplayName"): "Dil",
    (
        "DT_AccessibilitySettings",
        "Language_DisplayDescription",
    ): "Menüler ve altyazılar için istediğiniz dili değiştirin. Türkçe Mod Testi (çğıİöşü ÇĞIİÖŞÜ)",
    ("DT_AccessibilitySettings", "DialogSubtitles_DisplayName"): "Diyalog Altyazıları",
    ("DT_AccessibilitySettings", "LargerText_DisplayName"): "Daha Büyük Yazı Boyutu",
    ("DT_AccessibilitySettings", "SubtitleText_DisplayName"): "Altyazı Boyutu",
    ("DT_AccessibilitySettings", "SubtitleBackground_DisplayName"): "Altyazı Arka Planı",
    ("DT_AccessibilitySettings", "ColorblindMode_DisplayName"): "Renk Körlüğü Modu",
    ("DT_AccessibilitySettings", "CameraShake_DisplayName"): "Kamera Hareketi / Sarsıntı",
}


def find_game_loc_dir(extracted_root: Path) -> Path:
    preferred = extracted_root / "AbioticFactor" / "Content" / "Localization" / "Game"
    if (preferred / "Game.locmeta").exists() and (preferred / "en" / "Game.locres").exists():
        return preferred
    for candidate in extracted_root.rglob("Game.locmeta"):
        if (candidate.parent / "en" / "Game.locres").exists():
            return candidate.parent
    raise FileNotFoundError(
        f"Could not find extracted Game.locmeta and en/Game.locres under {extracted_root}"
    )


def verify_turkish_coverage(translations: dict[tuple[str, str], str]) -> None:
    combined = "".join(translations.values())
    missing = [ch for ch in REQUIRED_TURKISH_CHARS if ch not in combined]
    if missing:
        raise ValueError(f"PoC translations missing required Turkish chars: {missing}")


def build_poc(
    *,
    mode: str = "tr",
    extracted_dir: Path = ROOT / "extracted",
    staging_dir: Path = ROOT / "staging",
    output_pak: Path = DEFAULT_OUTPUT,
) -> Path:
    verify_turkish_coverage(POC_TRANSLATIONS)
    loc_dir = find_game_loc_dir(extracted_dir)

    locres = LocRes.from_file(loc_dir / "en" / "Game.locres")
    missing_keys = []
    for (ns, key), tr_text in POC_TRANSLATIONS.items():
        if not locres.set_translation(ns, key, tr_text):
            missing_keys.append((ns, key))
    if missing_keys:
        raise KeyError(f"PoC translation keys not found in en/Game.locres: {missing_keys}")

    if staging_dir.exists():
        shutil.rmtree(staging_dir)
    staged_loc_dir = staging_dir / "AbioticFactor" / "Content" / "Localization" / "Game"
    staged_loc_dir.mkdir(parents=True, exist_ok=True)

    if mode == "tr":
        meta = LocMeta.from_file(loc_dir / "Game.locmeta")
        meta.add_culture("tr")
        meta.save(staged_loc_dir / "Game.locmeta")
        locres.save(staged_loc_dir / "tr" / "Game.locres")
    elif mode == "en-override":
        locres.save(staged_loc_dir / "en" / "Game.locres")
    else:
        raise ValueError(f"Unsupported mode: {mode!r}")

    packed = pack_mod(staging_dir=staging_dir, output_pak=output_pak)
    print(
        f"Built Phase 1 PoC mod (mode={mode}, translated={len(POC_TRANSLATIONS)}/{locres.entry_count} entries) -> {packed}"
    )
    return packed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build Phase 1 Turkish PoC localization .pak for Abiotic Factor"
    )
    parser.add_argument(
        "--mode",
        choices=["tr", "en-override"],
        default="tr",
        help="tr: add 'tr' culture to Game.locmeta + tr/Game.locres (default); "
        "en-override: replace en/Game.locres for fallback testing",
    )
    parser.add_argument(
        "--extracted-dir",
        type=Path,
        default=ROOT / "extracted",
        help="Path to extracted localization files",
    )
    parser.add_argument(
        "--staging-dir",
        type=Path,
        default=ROOT / "staging",
        help="Staging directory for repak",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output .pak path (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args(argv)

    build_poc(
        mode=args.mode,
        extracted_dir=args.extracted_dir,
        staging_dir=args.staging_dir,
        output_pak=args.output,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
