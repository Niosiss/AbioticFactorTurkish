"""Analyze extracted Abiotic Factor Game.locmeta and en/Game.locres.

Generates:
- reports/locres_stats.json
- reports/locres_summary.md
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ue_loc import LocMeta, LocRes, LocResVersion  # noqa: E402

TAG_RE = re.compile(r"<[^>\r\n]+>")
PLACEHOLDER_RE = re.compile(r"\{[^{}\r\n]+\}")


def find_game_loc_dir(extracted_root: Path) -> Path:
    preferred = extracted_root / "AbioticFactor" / "Content" / "Localization" / "Game"
    if (preferred / "Game.locmeta").exists() and (preferred / "en" / "Game.locres").exists():
        return preferred
    for candidate in extracted_root.rglob("Game.locmeta"):
        if (candidate.parent / "en" / "Game.locres").exists():
            return candidate.parent
    raise FileNotFoundError(
        f"Could not find Game.locmeta and en/Game.locres under {extracted_root}"
    )


def count_words(text: str) -> int:
    # Strip rich-text tags when counting human words? Keep both raw and plain if helpful,
    # here standard whitespace word count on stripped tags gives accurate translation volume.
    cleaned = TAG_RE.sub(" ", text)
    return len(cleaned.split())


def analyze(loc_dir: Path) -> dict:
    meta = LocMeta.from_file(loc_dir / "Game.locmeta")
    locres = LocRes.from_file(loc_dir / "en" / "Game.locres")

    total_entries = locres.entry_count
    total_namespaces = locres.namespace_count
    total_words = 0
    total_chars = 0
    unique_strings: set[str] = set()

    entries_with_tags = 0
    total_tags = 0
    tag_counter: Counter[str] = Counter()

    entries_with_placeholders = 0
    total_placeholders = 0
    placeholder_counter: Counter[str] = Counter()

    entries_with_crlf = 0
    entries_with_lf_only = 0
    empty_entries = 0

    ns_stats = []
    menu_settings_matches: list[dict] = []

    menu_ns_keywords = ("menu", "setting", "accessib", "language", "mainmenu", "options", "hud")
    key_val_keywords = (
        "language",
        "accessibility",
        "settings",
        "options",
        "play",
        "continue",
        "new game",
        "load game",
        "join",
        "host",
        "quit",
        "exit",
        "back",
        "apply",
        "confirm",
        "cancel",
        "credits",
        "tutorial",
        "audio",
        "video",
        "graphics",
        "controls",
        "gameplay",
        "display",
    )

    for ns in locres.namespaces:
        ns_words = 0
        ns_chars = 0
        ns_lower = ns.name.lower()
        is_ui_ns = any(k in ns_lower for k in menu_ns_keywords)

        for entry in ns.entries:
            txt = entry.localized_string
            unique_strings.add(txt)
            if txt == "":
                empty_entries += 1
            words = count_words(txt)
            chars = len(txt)
            total_words += words
            total_chars += chars
            ns_words += words
            ns_chars += chars

            tags = TAG_RE.findall(txt)
            if tags:
                entries_with_tags += 1
                total_tags += len(tags)
                tag_counter.update(tags)

            placeholders = PLACEHOLDER_RE.findall(txt)
            if placeholders:
                entries_with_placeholders += 1
                total_placeholders += len(placeholders)
                placeholder_counter.update(placeholders)

            if "\r\n" in txt:
                entries_with_crlf += 1
            elif "\n" in txt:
                entries_with_lf_only += 1

            k_lower = entry.key.lower()
            v_lower = txt.lower()
            if (
                is_ui_ns
                or "language" in k_lower
                or "accessibility" in k_lower
                or "language" in v_lower
                or "accessibility" in v_lower
                or (len(txt) <= 64 and any(k == v_lower or k in k_lower for k in key_val_keywords))
            ):
                menu_settings_matches.append(
                    {
                        "namespace": ns.name,
                        "key": entry.key,
                        "source_string_hash": f"0x{entry.source_string_hash:08X}",
                        "text": txt,
                    }
                )

        ns_stats.append(
            {
                "namespace": ns.name if ns.name else "<empty>",
                "entry_count": len(ns.entries),
                "word_count": ns_words,
                "char_count": ns_chars,
            }
        )

    top_by_entries = sorted(ns_stats, key=lambda x: (-x["entry_count"], x["namespace"]))[:25]
    top_by_words = sorted(ns_stats, key=lambda x: (-x["word_count"], x["namespace"]))[:25]

    try:
        ver_name = LocResVersion(locres.version).name
    except ValueError:
        ver_name = f"UNKNOWN_{locres.version}"

    return {
        "locmeta": {
            "version": meta.version,
            "native_culture": meta.native_culture,
            "native_locres": meta.native_locres,
            "compiled_cultures": meta.compiled_cultures,
        },
        "locres": {
            "culture": "en",
            "version": locres.version,
            "version_name": ver_name,
            "total_namespaces": total_namespaces,
            "total_entries": total_entries,
            "unique_strings": len(unique_strings),
            "empty_entries": empty_entries,
            "total_words": total_words,
            "total_characters": total_chars,
        },
        "formatting_stats": {
            "entries_with_tags": entries_with_tags,
            "total_tag_occurrences": total_tags,
            "top_20_tags": [{"tag": t, "count": c} for t, c in tag_counter.most_common(20)],
            "entries_with_placeholders": entries_with_placeholders,
            "total_placeholder_occurrences": total_placeholders,
            "top_20_placeholders": [
                {"placeholder": p, "count": c} for p, c in placeholder_counter.most_common(20)
            ],
            "entries_with_crlf": entries_with_crlf,
            "entries_with_lf_only": entries_with_lf_only,
        },
        "top_25_namespaces_by_entries": top_by_entries,
        "top_25_namespaces_by_words": top_by_words,
        "ui_menu_settings_candidates": menu_settings_matches,
    }


def render_markdown(stats: dict) -> str:
    lm = stats["locmeta"]
    lr = stats["locres"]
    fmt = stats["formatting_stats"]

    lines: list[str] = [
        "# Abiotic Factor Localization Analysis (`en/Game.locres`)",
        "",
        "## Overview",
        f"- **`.locmeta` Version:** `{lm['version']}`",
        f"- **Native Culture:** `{lm['native_culture']}` (`{lm['native_locres']}`)",
        f"- **Compiled Cultures ({len(lm['compiled_cultures'])}):** `{', '.join(lm['compiled_cultures'])}`",
        f"- **`.locres` Version:** `{lr['version']}` (`{lr['version_name']}`)",
        f"- **Total Namespaces:** `{lr['total_namespaces']:,}`",
        f"- **Total Entries:** `{lr['total_entries']:,}` (`{lr['unique_strings']:,}` unique strings, `{lr['empty_entries']:,}` empty)",
        f"- **Total Words:** `{lr['total_words']:,}`",
        f"- **Total Characters:** `{lr['total_characters']:,}`",
        "",
        "## Tag, Placeholder & Newline Statistics",
        f"- **Entries with `<Tag>` markup:** `{fmt['entries_with_tags']:,}` (`{fmt['total_tag_occurrences']:,}` total tags)",
        f"- **Entries with `{{Placeholder}}` tokens:** `{fmt['entries_with_placeholders']:,}` (`{fmt['total_placeholder_occurrences']:,}` total placeholders)",
        f"- **Entries with `\\r\\n`:** `{fmt['entries_with_crlf']:,}`",
        f"- **Entries with `\\n` only:** `{fmt['entries_with_lf_only']:,}`",
        "",
        "### Top Tags",
        "| Tag | Count |",
        "| --- | ---: |",
    ]
    for item in fmt["top_20_tags"]:
        safe_tag = item["tag"].replace("|", "\\|")
        lines.append(f"| `{safe_tag}` | {item['count']:,} |")

    lines.extend([
        "",
        "### Top Placeholders",
        "| Placeholder | Count |",
        "| --- | ---: |",
    ])
    for item in fmt["top_20_placeholders"]:
        safe_ph = item["placeholder"].replace("|", "\\|")
        lines.append(f"| `{safe_ph}` | {item['count']:,} |")

    lines.extend([
        "",
        "## Top 25 Namespaces by Entry Count",
        "| # | Namespace | Entries | Words | Characters |",
        "| ---: | --- | ---: | ---: | ---: |",
    ])
    for i, row in enumerate(stats["top_25_namespaces_by_entries"], 1):
        ns = row["namespace"].replace("|", "\\|")
        lines.append(
            f"| {i} | `{ns}` | {row['entry_count']:,} | {row['word_count']:,} | {row['char_count']:,} |"
        )

    lines.extend([
        "",
        "## Top 25 Namespaces by Word Count",
        "| # | Namespace | Words | Entries | Characters |",
        "| ---: | --- | ---: | ---: | ---: |",
    ])
    for i, row in enumerate(stats["top_25_namespaces_by_words"], 1):
        ns = row["namespace"].replace("|", "\\|")
        lines.append(
            f"| {i} | `{ns}` | {row['word_count']:,} | {row['entry_count']:,} | {row['char_count']:,} |"
        )

    # Highlight Main Menu, Settings, Language/Accessibility entries
    matches = stats["ui_menu_settings_candidates"]
    lines.extend([
        "",
        f"## Main Menu, Settings & Language/Accessibility UI Strings ({len(matches)} matched; showing key UI entries)",
        "| Namespace | Key | Source Hash | Source Text |",
        "| --- | --- | --- | --- |",
    ])
    # Prioritize Language/Accessibility & short UI strings first, capped at 120 rows in markdown
    prioritized = sorted(
        matches,
        key=lambda m: (
            0
            if ("language" in (m["namespace"] + m["key"] + m["text"]).lower()
                or "accessib" in (m["namespace"] + m["key"] + m["text"]).lower())
            else 1,
            0 if "menutext" in m["namespace"].lower() or "setting" in m["namespace"].lower() else 1,
            len(m["text"]),
            m["namespace"],
            m["key"],
        ),
    )
    for m in prioritized[:120]:
        ns = (m["namespace"] or "<empty>").replace("|", "\\|")
        key = m["key"].replace("|", "\\|")
        txt = m["text"].replace("\r\n", "\\r\\n").replace("\n", "\\n").replace("|", "\\|")
        if len(txt) > 120:
            txt = txt[:117] + "..."
        lines.append(f"| `{ns}` | `{key}` | `{m['source_string_hash']}` | {txt} |")

    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze extracted UE .locmeta and en/Game.locres")
    parser.add_argument(
        "--extracted-dir",
        type=Path,
        default=ROOT / "extracted",
        help="Path to extracted localization root",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=ROOT / "reports" / "locres_stats.json",
        help="Output JSON report path",
    )
    parser.add_argument(
        "--md-out",
        type=Path,
        default=ROOT / "reports" / "locres_summary.md",
        help="Output Markdown summary path",
    )
    args = parser.parse_args()

    loc_dir = find_game_loc_dir(args.extracted_dir)
    stats = analyze(loc_dir)

    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")

    args.md_out.parent.mkdir(parents=True, exist_ok=True)
    args.md_out.write_text(render_markdown(stats), encoding="utf-8")

    print(
        f"Analyzed {loc_dir}: {stats['locres']['total_namespaces']} namespaces, "
        f"{stats['locres']['total_entries']} entries, {stats['locres']['total_words']} words."
    )
    print(f"Wrote {args.json_out} and {args.md_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
