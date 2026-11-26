"""Compile sharded Turkish translations + Game.locmeta into AbioticFactorTurkish_P.pak."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from scripts.pack_mod import DEFAULT_OUTPUT, pack_mod  # noqa: E402
from scripts.sync_translations import (  # noqa: E402
    DEFAULT_EN_LOCRES,
    DEFAULT_TRANSLATIONS_DIR,
    WAVE_DEFINITIONS,
    classify_wave,
    count_words,
    is_shard_file,
)
from ue_loc import LocMeta, LocRes  # noqa: E402

APPLIED_STATUSES = frozenset({"translated", "reviewed", "locked"})

DEFAULT_LOCMETA = (
    ROOT / "extracted" / "AbioticFactor" / "Content" / "Localization" / "Game" / "Game.locmeta"
)
DEFAULT_STAGING = ROOT / "staging"
DEFAULT_GLOSSARY = ROOT / "glossary" / "glossary_tr.json"


def load_all_shards(translations_dir: Path) -> list[dict[str, Any]]:
    """Load all shard JSON files under translations_dir, validating no duplicate keys."""
    if not translations_dir.is_dir():
        raise FileNotFoundError(f"Translations directory does not exist: {translations_dir}")

    entries: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    shard_files = [p for p in sorted(translations_dir.glob("*.json")) if is_shard_file(p)]
    if not shard_files:
        raise FileNotFoundError(f"No shard JSON files found in {translations_dir}")

    for shard_path in shard_files:
        payload = json.loads(shard_path.read_text(encoding="utf-8"))
        for item in payload.get("entries", []):
            key = (item["namespace"], item["key"])
            if key in seen:
                raise ValueError(f"Duplicate (namespace, key) in {shard_path}: {key}")
            seen.add(key)
            entries.append(item)

    return entries


def compute_progress(entries: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute overall, status, and per-wave translation progress statistics."""
    status_counts: Counter[str] = Counter()
    total_entries = len(entries)
    total_words = 0
    done_entries = 0
    done_words = 0

    wave_stats: dict[str, dict[str, int]] = {
        wave_id: {
            "total_entries": 0,
            "done_entries": 0,
            "total_words": 0,
            "done_words": 0,
        }
        for wave_id, _desc, _ns_set in WAVE_DEFINITIONS
    }

    for item in entries:
        status = item.get("status", "untranslated")
        target = item.get("target", "")
        words = count_words(item.get("source", ""))
        status_counts[status] += 1
        total_words += words

        wave_id = classify_wave(item["namespace"])
        ws = wave_stats[wave_id]
        ws["total_entries"] += 1
        ws["total_words"] += words

        if status in APPLIED_STATUSES and isinstance(target, str) and target != "":
            done_entries += 1
            done_words += words
            ws["done_entries"] += 1
            ws["done_words"] += words

    return {
        "total_entries": total_entries,
        "done_entries": done_entries,
        "total_words": total_words,
        "done_words": done_words,
        "status_counts": dict(status_counts),
        "waves": wave_stats,
    }


def format_progress_table(progress: dict[str, Any]) -> str:
    """Format a crisp terminal progress report."""
    tot_e = progress["total_entries"]
    done_e = progress["done_entries"]
    tot_w = progress["total_words"]
    done_w = progress["done_words"]
    pct_e = (done_e / tot_e * 100.0) if tot_e else 0.0
    pct_w = (done_w / tot_w * 100.0) if tot_w else 0.0

    lines = [
        f"Translation Progress: {done_e:,}/{tot_e:,} entries ({pct_e:.1f}%), "
        f"{done_w:,}/{tot_w:,} words ({pct_w:.1f}%)",
        "Status counts: "
        + ", ".join(f"{k}={v:,}" for k, v in sorted(progress["status_counts"].items())),
        "",
        f"{'Wave':<24} {'Entries':>15} {'Entry %':>9} {'Words':>17} {'Word %':>8}",
        "-" * 77,
    ]
    for wave_id, _desc, _ns_set in WAVE_DEFINITIONS:
        ws = progress["waves"][wave_id]
        we_pct = (ws["done_entries"] / ws["total_entries"] * 100.0) if ws["total_entries"] else 0.0
        ww_pct = (ws["done_words"] / ws["total_words"] * 100.0) if ws["total_words"] else 0.0
        lines.append(
            f"{wave_id:<24} "
            f"{ws['done_entries']:>6,}/{ws['total_entries']:<8,} "
            f"{we_pct:>7.1f}% "
            f"{ws['done_words']:>7,}/{ws['total_words']:<9,} "
            f"{ww_pct:>6.1f}%"
        )
    return "\n".join(lines)


def run_qa_gate(
    translations_dir: Path,
    glossary_path: Path,
    en_locres_path: Path,
    *,
    strict: bool,
) -> None:
    """Run src.qa_checker.check_translations and raise on blocking issues."""
    from qa_checker import check_translations  # lazy import so Phase 2 modules stay decoupled

    g_path = glossary_path if glossary_path.exists() else None
    report = check_translations(
        translations_dir,
        glossary_path=g_path,
        extracted_en_locres=en_locres_path,
    )
    errors = getattr(report, "errors", None)
    warnings = getattr(report, "warnings", None)
    if errors is None or warnings is None:
        # Support alternative QAReport layouts (e.g. .issues list with .severity)
        issues = getattr(report, "issues", [])
        errors = [i for i in issues if getattr(i, "severity", "").lower() == "error"]
        warnings = [i for i in issues if getattr(i, "severity", "").lower() == "warning"]

    print(f"QA Check: {len(errors)} error(s), {len(warnings)} warning(s)")
    for err in errors[:20]:
        print(f"  [ERROR] {err}")
    if strict and errors:
        raise RuntimeError(f"QA gate failed in strict mode with {len(errors)} error(s)")
    if errors:
        raise RuntimeError(f"QA gate failed with {len(errors)} error(s)")


def build_mod(
    *,
    translations_dir: Path = DEFAULT_TRANSLATIONS_DIR,
    en_locres_path: Path = DEFAULT_EN_LOCRES,
    locmeta_path: Path = DEFAULT_LOCMETA,
    staging_dir: Path = DEFAULT_STAGING,
    output_pak: Path = DEFAULT_OUTPUT,
    glossary_path: Path = DEFAULT_GLOSSARY,
    run_qa: bool = False,
    strict: bool = False,
    pack: bool = True,
) -> dict[str, Any]:
    """Compile translations/tr/ + Game.locmeta and pack into output_pak."""
    if run_qa or strict:
        run_qa_gate(
            translations_dir=translations_dir,
            glossary_path=glossary_path,
            en_locres_path=en_locres_path,
            strict=strict,
        )

    entries = load_all_shards(translations_dir)
    progress = compute_progress(entries)

    locres = LocRes.from_file(en_locres_path)
    applied = 0
    missing_in_locres: list[tuple[str, str]] = []
    for item in entries:
        status = item.get("status", "untranslated")
        target = item.get("target", "")
        if status in APPLIED_STATUSES and isinstance(target, str) and target != "":
            if locres.set_translation(item["namespace"], item["key"], target):
                applied += 1
            else:
                missing_in_locres.append((item["namespace"], item["key"]))

    if missing_in_locres:
        raise KeyError(
            f"{len(missing_in_locres)} translated key(s) missing from {en_locres_path}: "
            f"{missing_in_locres[:5]}"
        )

    if staging_dir.exists():
        shutil.rmtree(staging_dir)
    staged_loc_dir = staging_dir / "AbioticFactor" / "Content" / "Localization" / "Game"
    staged_loc_dir.mkdir(parents=True, exist_ok=True)

    meta = LocMeta.from_file(locmeta_path)
    meta.add_culture("tr")
    meta.save(staged_loc_dir / "Game.locmeta")
    locres.save(staged_loc_dir / "tr" / "Game.locres")

    packed_path: Path | None = None
    if pack:
        packed_path = pack_mod(staging_dir=staging_dir, output_pak=output_pak)

    print(format_progress_table(progress))
    return {
        "applied_translations": applied,
        "total_locres_entries": locres.entry_count,
        "progress": progress,
        "pak_path": str(packed_path) if packed_path else None,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build AbioticFactorTurkish_P.pak from translations/tr/ shards"
    )
    parser.add_argument(
        "--translations-dir",
        type=Path,
        default=DEFAULT_TRANSLATIONS_DIR,
        help=f"Translation shard directory (default: {DEFAULT_TRANSLATIONS_DIR})",
    )
    parser.add_argument(
        "--en-locres",
        type=Path,
        default=DEFAULT_EN_LOCRES,
        help=f"Source English Game.locres (default: {DEFAULT_EN_LOCRES})",
    )
    parser.add_argument(
        "--locmeta",
        type=Path,
        default=DEFAULT_LOCMETA,
        help=f"Source Game.locmeta (default: {DEFAULT_LOCMETA})",
    )
    parser.add_argument(
        "--staging-dir",
        type=Path,
        default=DEFAULT_STAGING,
        help=f"Staging output directory (default: {DEFAULT_STAGING})",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output .pak path (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--glossary",
        type=Path,
        default=DEFAULT_GLOSSARY,
        help=f"Glossary JSON path for QA (default: {DEFAULT_GLOSSARY})",
    )
    parser.add_argument(
        "--qa",
        action="store_true",
        help="Run src.qa_checker before building",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Run strict QA gate before building (implies --qa)",
    )
    parser.add_argument(
        "--no-pack",
        action="store_true",
        help="Stage Game.locmeta and tr/Game.locres without invoking repak",
    )
    args = parser.parse_args(argv)

    try:
        build_mod(
            translations_dir=args.translations_dir,
            en_locres_path=args.en_locres,
            locmeta_path=args.locmeta,
            staging_dir=args.staging_dir,
            output_pak=args.output,
            glossary_path=args.glossary,
            run_qa=args.qa,
            strict=args.strict,
            pack=not args.no_pack,
        )
    except Exception as exc:
        print(f"Build failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
