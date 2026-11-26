"""CLI runner for Abiotic Factor Turkish localization QA checks."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from qa_checker import QAReport, check_file, check_translations  # noqa: E402

DEFAULT_TRANSLATIONS_DIR = ROOT / "translations" / "tr"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run localization QA checks on a shard JSON file or translations/tr/ directory."
    )
    parser.add_argument(
        "target",
        nargs="?",
        type=Path,
        default=DEFAULT_TRANSLATIONS_DIR,
        help=f"Path to a shard JSON file or directory (default: {DEFAULT_TRANSLATIONS_DIR})",
    )
    parser.add_argument(
        "--glossary",
        type=Path,
        default=None,
        help="Optional path to glossary_tr.json for strict terminology checks",
    )
    parser.add_argument(
        "--en-locres",
        type=Path,
        default=None,
        help="Optional path to extracted en/Game.locres for key/hash cross-validation",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with code 1 if any QA error is detected",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Write full structured QA report as JSON to this path",
    )
    parser.add_argument(
        "--md-out",
        type=Path,
        default=None,
        help="Write Markdown QA summary report to this path",
    )
    parser.add_argument(
        "--max-print",
        type=int,
        default=30,
        help="Maximum number of errors/warnings to print to stdout (default: 30)",
    )
    return parser


def run_cli(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    target: Path = args.target
    if not target.exists():
        print(f"Target not found: {target}", file=sys.stderr)
        return 2

    if target.is_file():
        report: QAReport = check_file(target, glossary_path=args.glossary)
    elif target.is_dir():
        report = check_translations(
            target,
            glossary_path=args.glossary,
            extracted_en_locres=args.en_locres,
        )
    else:
        print(f"Unsupported target type: {target}", file=sys.stderr)
        return 2

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(report.to_json() + "\n", encoding="utf-8")

    if args.md_out is not None:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        args.md_out.write_text(report.to_markdown() + "\n", encoding="utf-8")

    s = report.summary()
    print(
        f"QA Summary: files={s['files_checked']}, entries={s['entries_checked']:,}, "
        f"active={s['translated_checked']:,}, glossary_terms={s['glossary_terms_loaded']}, "
        f"errors={s['error_count']}, warnings={s['warning_count']}"
    )

    if s["rules"]:
        print("Rules triggered: " + ", ".join(f"{k}={v}" for k, v in s["rules"].items()))

    limit = max(0, args.max_print)
    for issue in report.errors[:limit]:
        print(f"  {issue}")
    if len(report.errors) > limit:
        print(f"  ... and {len(report.errors) - limit} more error(s)")

    for issue in report.warnings[:limit]:
        print(f"  {issue}")
    if len(report.warnings) > limit:
        print(f"  ... and {len(report.warnings) - limit} more warning(s)")

    if args.strict and report.has_errors():
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    return run_cli(argv)


if __name__ == "__main__":
    raise SystemExit(main())
