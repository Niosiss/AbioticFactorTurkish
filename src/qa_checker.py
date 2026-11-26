"""Automated Localization QA Engine for Abiotic Factor Turkish Mod.

Validates translation shard JSON files (``translations/tr/*.json``) against
token/syntax rules grounded in the real ``en/Game.locres`` token audit and
against ``glossary/glossary_tr.json``.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal, Sequence

try:
    from .ue_loc import LocRes
except ImportError:  # pragma: no cover - supports `sys.path` pointing to `src/`
    from ue_loc import LocRes

Severity = Literal["error", "warning"]

APPLIED_STATUSES = frozenset({"translated", "reviewed", "locked"})
TARGET_REQUIRED_STATUSES = frozenset({"translated", "reviewed"})

# Curly-brace placeholders: {0}, {CookedState}, {ammo type}, {rstrip}, etc.
PLACEHOLDER_RE = re.compile(r"\{[^{}]+\}")

# Numeric dialogue subtitle timestamps: [1.0], [2.18], [10], [2:18], [34.7.0]
# Does NOT match translatable prose brackets like [REDACTED], [THEORIZED], [the late 1980s].
TIMESTAMP_RE = re.compile(r"\[\d+(?:[.:]\d+)*\]")

# Unreal Engine rich-text markup tags: </>, <Bold>, </Bold>, <img id="..."/>, etc.
# Intentionally excludes multi-word lowercase prose stage directions such as <catching his breath>.
RICH_TEXT_TAG_RE = re.compile(
    r"</>|<\s*/?[A-Za-z_][A-Za-z0-9_.:-]*"
    r"(?:\s+[A-Za-z_][A-Za-z0-9_.:-]*\s*=[^<>]*)?\s*/?>"
)

# Short UI/HUD/Menu/Keybind namespaces subject to length overflow risk
UI_NAMESPACES = frozenset(
    {
        "DT_AccessibilitySettings",
        "DT_ArmorStandPose",
        "DT_AudioSettings",
        "DT_ControlSettings",
        "DT_Emotes",
        "DT_GameplaySettings",
        "DT_HolsterStates",
        "DT_ItemActions",
        "DT_KeybindSettings",
        "DT_UIKeybindActions",
        "DT_UIPopups",
        "DT_VideoSettings",
        "DT_Waypoints",
        "StringTable_Characters",
        "StringTable_HUD",
        "StringTable_Interactions",
        "StringTable_Inventory",
        "StringTable_Locations",
        "StringTable_Materials",
        "StringTable_MenuText",
        "StringTable_Objects",
        "StringTable_Settings",
        "StringTable_Skills",
        "StringTable_Traits",
    }
)

# Turkish-specific letters (excluding ASCII)
TURKISH_DIACRITICS = frozenset("çğıİöşüÇĞÖŞÜ")
TURKISH_FRONT_VOWELS = frozenset("EİÖÜ")
TURKISH_BACK_VOWELS = frozenset("AOU")  # excluding I because I may be a buggy İ

# High-frequency ALL-CAPS Turkish words that strictly require İ (not ASCII I)
KNOWN_ALLCAPS_I_BUG_STEMS = (
    "IPTAL",
    "BILGI",
    "GIRIS",
    "SISTEM",
    "ERISIM",
    "ERISILEBILIR",
    "SECIM",
    "ICIN",
    "ILETISIM",
    "ICERIK",
    "IKINCI",
    "ILERI",
    "ISLEM",
    "IZIN",
    "YENI",
    "DIGER",
    "GIZLI",
    "SIFRE",
    "BILIM",
    "EKIP",
    "SILAH",
    "ENERJI",
    "KIMLIK",
    "SEVIYE",
    "ETIKET",
    "BIRIM",
    "ESYA",
    "TEHLIKELI",
    "ELEKTRIK",
    "OTOMATIK",
    "TEKNIK",
    "PLASTIK",
    "RADYOAKTIF",
    "AKTIF",
    "PASIF",
    "BIRLIKTE",
    "KISILIK",
    "TARIH",
    "KESKIN",
    "ETKILESIM",
    "GUVENLIK",
    "OGRETICI",
)

ALLCAPS_WORD_RE = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+")
WORD_RE = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû0-9'’-]+")


@dataclass
class QAIssue:
    """Single QA error or advisory warning for a localization entry or shard."""

    severity: Severity
    rule: str
    namespace: str
    key: str
    message: str
    file_path: str | None = None
    source: str | None = None
    target: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def __str__(self) -> str:
        loc = f"{self.namespace}/{self.key}" if self.namespace else self.key
        prefix = f"[{self.severity.upper()}] ({self.rule}) {loc}: {self.message}"
        if self.file_path:
            return f"{prefix} [{self.file_path}]"
        return prefix


@dataclass
class QAReport:
    """Aggregated QA results across one shard file or the full translations tree."""

    issues: list[QAIssue] = field(default_factory=list)
    files_checked: int = 0
    entries_checked: int = 0
    translated_checked: int = 0
    glossary_terms_loaded: int = 0

    @property
    def errors(self) -> list[QAIssue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[QAIssue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    @property
    def passed(self) -> bool:
        return not any(issue.severity == "error" for issue in self.issues)

    def has_errors(self) -> bool:
        return any(issue.severity == "error" for issue in self.issues)

    def summary(self) -> dict[str, Any]:
        by_rule: Counter[str] = Counter(issue.rule for issue in self.issues)
        return {
            "files_checked": self.files_checked,
            "entries_checked": self.entries_checked,
            "translated_checked": self.translated_checked,
            "glossary_terms_loaded": self.glossary_terms_loaded,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "passed": self.passed,
            "rules": dict(sorted(by_rule.items())),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "summary": self.summary(),
            "issues": [issue.to_dict() for issue in self.issues],
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    def to_markdown(self, max_issues: int = 200) -> str:
        s = self.summary()
        lines = [
            "# Abiotic Factor Turkish QA Report",
            "",
            f"- **Status:** {'PASS' if s['passed'] else 'FAIL'}",
            f"- **Files Checked:** {s['files_checked']}",
            f"- **Entries Checked:** {s['entries_checked']:,}",
            f"- **Translated/Reviewed/Locked Checked:** {s['translated_checked']:,}",
            f"- **Glossary Terms Loaded:** {s['glossary_terms_loaded']}",
            f"- **Errors:** {s['error_count']}",
            f"- **Warnings:** {s['warning_count']}",
            "",
        ]
        if s["rules"]:
            lines.extend(["## Rule Breakdown", "", "| Rule | Count |", "| --- | ---: |"])
            for rule_name, count in s["rules"].items():
                lines.append(f"| `{rule_name}` | {count} |")
            lines.append("")

        if not self.issues:
            lines.append("No QA issues found.")
            return "\n".join(lines)

        errors = self.errors
        warnings = self.warnings
        for label, group in (("Errors", errors), ("Warnings", warnings)):
            if not group:
                continue
            lines.extend([f"## {label} ({len(group)})", ""])
            for issue in group[:max_issues]:
                loc = f"`{issue.namespace}/{issue.key}`" if issue.namespace else f"`{issue.key}`"
                file_note = f" ({issue.file_path})" if issue.file_path else ""
                lines.append(f"- **`{issue.rule}`** {loc}{file_note}: {issue.message}")
            if len(group) > max_issues:
                lines.append(f"- ... and {len(group) - max_issues} more {label.lower()}.")
            lines.append("")

        return "\n".join(lines)


def tr_lower(text: str) -> str:
    """Turkish-aware lowercase conversion avoiding Python's İ -> i+dot bug."""
    normalized = unicodedata.normalize("NFC", text)
    # Handle Turkish dotted/dotless I before .lower()
    mapped = normalized.replace("İ", "i").replace("I", "ı").lower().replace("\u0307", "")
    # Fold circumflexes so tezgâh == tezgah during fuzzy stem matching
    return mapped.replace("â", "a").replace("î", "i").replace("û", "u")


def _turkish_word_stems(word: str) -> set[str]:
    """Generate case-folded prefix stems accounting for Turkish agglutination & softening."""
    w = tr_lower(word)
    if not w:
        return set()
    stems = {w}
    # Consonant mutation at word boundary: k->ğ, p->b, ç->c, t->d
    if len(w) >= 3:
        if w.endswith("k"):
            stems.add(w[:-1] + "ğ")
        elif w.endswith("p"):
            stems.add(w[:-1] + "b")
        elif w.endswith("ç"):
            stems.add(w[:-1] + "c")
        elif w.endswith("t"):
            stems.add(w[:-1] + "d")

    # Strip common trailing plural / possessive endings on multi-syllable nouns
    # (e.g. "Tezgahı" -> "tezgah", "Bilim İnsanları" -> "insan", "Kapsülü" -> "kapsül", "Hurdası" -> "hurda")
    for suffix in ("ları", "leri", "lar", "ler"):
        if len(w) > len(suffix) + 3 and w.endswith(suffix):
            stems.add(w[: -len(suffix)])
    for suffix in ("sı", "si", "su", "sü"):
        if len(w) >= 6 and w.endswith(suffix) and w[-3] in "aeıioöuü":
            stems.add(w[:-2])
    if len(w) >= 5 and w[-1] in "ıiuü":
        stems.add(w[:-1])
        # Also allow softened consonant before possessive vowel, e.g. "bıçağı" -> "bıçak"/"bıçağ"
    return stems


@lru_cache(maxsize=2048)
def _compile_en_pattern(en_term: str) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w){re.escape(en_term)}(?!\w)", re.IGNORECASE)


@lru_cache(maxsize=2048)
def _prepare_tr_alternatives(tr_term: str) -> tuple[tuple[tuple[str, ...], ...], ...]:
    """Precompute normalized stems for slash-separated Turkish glossary alternatives."""
    prepared_alts: list[tuple[tuple[str, ...], ...]] = []
    for alt in tr_term.split("/"):
        cleaned = re.sub(r"\([^)]*\)", "", alt).strip()
        if not cleaned:
            continue
        alt_tokens = [t for t in WORD_RE.findall(cleaned) if len(tr_lower(t)) >= 2]
        if not alt_tokens:
            continue
        significant = [t for t in alt_tokens if len(tr_lower(t)) >= 3] or alt_tokens
        token_stems = tuple(tuple(_turkish_word_stems(tok)) for tok in significant)
        prepared_alts.append(token_stems)
    return tuple(prepared_alts)


def _glossary_tr_matches_target(tr_term: str, target_folded: str) -> bool:
    """Check whether any variant of a Turkish glossary term stem appears in target."""
    target_words = [tr_lower(m.group(0)) for m in WORD_RE.finditer(target_folded)]
    if not target_words:
        return False

    for token_stems in _prepare_tr_alternatives(tr_term):
        all_found = True
        for stems in token_stems:
            if not any(
                tw.startswith(stem) or (len(stem) >= 4 and stem in tw)
                for tw in target_words
                for stem in stems
            ):
                all_found = False
                break
        if all_found:
            return True

    return False


def _load_glossary_terms(glossary_path: str | Path | None) -> list[dict[str, Any]]:
    if glossary_path is None:
        return []
    path = Path(glossary_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    terms = payload.get("terms", [])
    if not isinstance(terms, list):
        raise ValueError(f"Invalid glossary format in {path}: 'terms' must be a list")
    return terms


def _is_shard_file(path: Path) -> bool:
    return path.suffix.lower() == ".json" and path.name != "_orphaned.json"


def _parse_source_hash(raw_hash: Any) -> int | None:
    if isinstance(raw_hash, int):
        return raw_hash & 0xFFFFFFFF
    if isinstance(raw_hash, str):
        text = raw_hash.strip()
        if not text:
            return None
        try:
            return int(text, 16) if text.lower().startswith("0x") else int(text)
        except ValueError:
            return None
    return None


def _disallowed_control_chars(text: str) -> list[str]:
    found: list[str] = []
    for ch in text:
        code = ord(ch)
        if (code < 32 and ch not in ("\r", "\n", "\t")) or code == 127:
            found.append(f"U+{code:04X}")
    return found


def _has_unmatched_curly_braces(text: str) -> bool:
    stripped = PLACEHOLDER_RE.sub("", text)
    return "{" in stripped or "}" in stripped


def _format_multiset_diff(expected: Counter[str], actual: Counter[str]) -> str:
    missing = list((expected - actual).elements())
    extra = list((actual - expected).elements())
    parts: list[str] = []
    if missing:
        parts.append(f"missing={missing}")
    if extra:
        parts.append(f"extra={extra}")
    return ", ".join(parts)


def _check_turkish_casing(source: str, target: str) -> str | None:
    """Detect common Turkish I/İ uppercase/lowercase corruption in target."""
    src_alpha = [ch for ch in source if ch.isalpha()]
    tgt_alpha = [ch for ch in target if ch.isalpha()]
    if len(tgt_alpha) < 3:
        return None

    # Ignore placeholder contents when inspecting words
    cleaned_target = PLACEHOLDER_RE.sub(" ", target)
    words = ALLCAPS_WORD_RE.findall(cleaned_target)

    for word in words:
        if len(word) < 3:
            continue
        # 1. Mixed lowercase 'i' inside an otherwise ALL-CAPS word (e.g. AYARLARi, ERiŞİM)
        upper_count = sum(1 for ch in word if ch.isupper())
        if upper_count >= 3 and "i" in word and all(ch.isupper() or ch == "i" for ch in word):
            return f"Mixed lowercase 'i' in uppercase word '{word}' (expected Turkish 'İ')"

        # 2. Mixed uppercase 'İ' inside an otherwise lowercase word (e.g. bİlgi)
        lower_count = sum(1 for ch in word if ch.islower())
        if lower_count >= 2 and "İ" in word[1:]:
            return f"Unexpected uppercase 'İ' inside lowercase word '{word}'"

    # 3. ALL-CAPS source translated into ALL-CAPS target with suspicious ASCII 'I' instead of 'İ'
    if len(src_alpha) >= 3 and source == source.upper() and target == target.upper():
        for word in words:
            if len(word) < 3 or "I" not in word:
                continue
            # Match known Turkish stems that strictly require İ in ALL-CAPS
            if any(stem in word for stem in KNOWN_ALLCAPS_I_BUG_STEMS):
                return (
                    f"ALL-CAPS word '{word}' appears to use ASCII 'I' instead of Turkish 'İ'"
                )
            # Turkish-specific letters + front vowels (E/Ö/Ü) + ASCII 'I' without back vowels
            has_tr_only = any(ch in TURKISH_DIACRITICS for ch in word)
            has_front = any(ch in TURKISH_FRONT_VOWELS for ch in word)
            has_back = any(ch in TURKISH_BACK_VOWELS for ch in word)
            if has_tr_only and has_front and not has_back:
                return (
                    f"ALL-CAPS Turkish word '{word}' mixes front vowels with ASCII 'I' "
                    "(possible missing 'İ')"
                )

    return None


def check_entry(
    entry: dict[str, Any],
    glossary_terms: Sequence[dict[str, Any]] | None = None,
    *,
    file_path: str | None = None,
) -> list[QAIssue]:
    """Run all entry-level error and advisory warning checks on a single shard entry."""
    issues: list[QAIssue] = []
    namespace = str(entry.get("namespace", ""))
    key = str(entry.get("key", ""))
    source = entry.get("source", "")
    target = entry.get("target", "")
    status = str(entry.get("status", "untranslated"))

    if not isinstance(source, str):
        source = ""
    if not isinstance(target, str):
        target = ""

    def add_issue(
        severity: Severity,
        rule: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        issues.append(
            QAIssue(
                severity=severity,
                rule=rule,
                namespace=namespace,
                key=key,
                message=message,
                file_path=file_path,
                source=source,
                target=target,
                details=details or {},
            )
        )

    # Disallowed control chars are always errors if present in target
    if target:
        bad_ctrls = _disallowed_control_chars(target)
        if bad_ctrls:
            add_issue(
                "error",
                "control_character",
                f"Target contains disallowed control character(s): {', '.join(bad_ctrls)}",
                {"control_chars": bad_ctrls},
            )

    # Empty target when marked translated or reviewed
    if status in TARGET_REQUIRED_STATUSES and (target == "" or (target.strip() == "" and source.strip() != "")):
        add_issue(
            "error",
            "empty_target",
            f"Entry has status '{status}' but target is empty",
            {"status": status},
        )
        return issues

    # Only validate translated content when entry is active (translated/reviewed/locked) and non-empty
    if status not in APPLIED_STATUSES or target == "":
        return issues

    # --- ERROR CHECKS ---
    # 1. {Placeholder} multiset equality + unmatched brace check
    src_placeholders = Counter(PLACEHOLDER_RE.findall(source))
    tgt_placeholders = Counter(PLACEHOLDER_RE.findall(target))
    if src_placeholders != tgt_placeholders:
        diff = _format_multiset_diff(src_placeholders, tgt_placeholders)
        add_issue(
            "error",
            "placeholder_mismatch",
            f"Placeholder mismatch ({diff})",
            {"expected": dict(src_placeholders), "actual": dict(tgt_placeholders)},
        )
    elif not _has_unmatched_curly_braces(source) and _has_unmatched_curly_braces(target):
        add_issue(
            "error",
            "placeholder_mismatch",
            "Target contains unmatched '{' or '}' brace",
        )

    # 2. Numeric dialogue timestamp multiset equality (e.g. [2.18], [0.5], [2:18], [34.7.0])
    src_timestamps = Counter(TIMESTAMP_RE.findall(source))
    tgt_timestamps = Counter(TIMESTAMP_RE.findall(target))
    if src_timestamps != tgt_timestamps:
        diff = _format_multiset_diff(src_timestamps, tgt_timestamps)
        add_issue(
            "error",
            "timestamp_mismatch",
            f"Numeric dialogue timestamp mismatch ({diff})",
            {"expected": dict(src_timestamps), "actual": dict(tgt_timestamps)},
        )

    # 3. UE rich-text tags (</>, <Tag>, <tag attr="val">)
    src_tags = Counter(RICH_TEXT_TAG_RE.findall(source))
    tgt_tags = Counter(RICH_TEXT_TAG_RE.findall(target))
    if src_tags != tgt_tags:
        diff = _format_multiset_diff(src_tags, tgt_tags)
        add_issue(
            "error",
            "rich_text_tag_mismatch",
            f"Rich-text tag mismatch ({diff})",
            {"expected": dict(src_tags), "actual": dict(tgt_tags)},
        )

    # --- WARNING CHECKS ---
    # 4. Line-break style & line count mismatch
    src_has_crlf = "\r\n" in source
    tgt_has_crlf = "\r\n" in target
    src_has_lf_only = "\n" in source.replace("\r\n", "")
    tgt_has_lf_only = "\n" in target.replace("\r\n", "")
    if (src_has_crlf and tgt_has_lf_only and not tgt_has_crlf) or (
        src_has_lf_only and not src_has_crlf and tgt_has_crlf
    ):
        add_issue(
            "warning",
            "newline_style_mismatch",
            "Line-break style mismatch (CRLF \\r\\n vs LF \\n)",
        )

    src_lines = source.replace("\r\n", "\n").count("\n")
    tgt_lines = target.replace("\r\n", "\n").count("\n")
    if (src_lines > 0 or tgt_lines > 0) and src_lines != tgt_lines:
        add_issue(
            "warning",
            "line_count_mismatch",
            f"Line count mismatch (source newlines={src_lines}, target newlines={tgt_lines})",
            {"source_newlines": src_lines, "target_newlines": tgt_lines},
        )

    # 5. Leading/trailing whitespace mismatch (spaces/tabs)
    src_lead = len(source) - len(source.lstrip(" \t"))
    tgt_lead = len(target) - len(target.lstrip(" \t"))
    src_trail = len(source) - len(source.rstrip(" \t"))
    tgt_trail = len(target) - len(target.rstrip(" \t"))
    if src_lead != tgt_lead or src_trail != tgt_trail:
        add_issue(
            "warning",
            "whitespace_mismatch",
            f"Leading/trailing space mismatch (source=({src_lead},{src_trail}), target=({tgt_lead},{tgt_trail}))",
            {
                "source_ws": [src_lead, src_trail],
                "target_ws": [tgt_lead, tgt_trail],
            },
        )

    # 6. UI length overflow risk (short UI/HUD/Menu/Keybind labels expanding > 2.0x)
    if (
        namespace in UI_NAMESPACES
        and not key.endswith("_DisplayDescription")
        and 5 <= len(source) <= 50
        and len(target) > 2.0 * len(source)
        and (len(target) - len(source)) >= 8
    ):
        ratio = len(target) / len(source)
        add_issue(
            "warning",
            "ui_length_overflow",
            f"UI string expanded {ratio:.2f}x ({len(source)} -> {len(target)} chars)",
            {"source_len": len(source), "target_len": len(target), "ratio": round(ratio, 2)},
        )

    # 7. Accidental untranslated sentence marked translated/reviewed
    if (
        status in TARGET_REQUIRED_STATUSES
        and len(source.strip()) > 25
        and target == source
    ):
        add_issue(
            "warning",
            "untranslated_target",
            f"Target is identical to English source (len={len(source)}) while status='{status}'",
        )

    # 8. Turkish casing/typo checks
    casing_msg = _check_turkish_casing(source, target)
    if casing_msg is not None:
        add_issue("warning", "turkish_casing", casing_msg)

    # 9. Glossary drift check against strict: true terms
    if glossary_terms:
        target_folded = tr_lower(target)
        for term in glossary_terms:
            if not term.get("strict", False):
                continue
            en_term = str(term.get("en", "")).strip()
            tr_term = str(term.get("tr", "")).strip()
            if not en_term or not tr_term:
                continue
            en_pattern = _compile_en_pattern(en_term)
            if en_pattern.search(source) and not _glossary_tr_matches_target(tr_term, target_folded):
                add_issue(
                    "warning",
                    "glossary_drift",
                    f"Glossary term '{en_term}' -> '{tr_term}' not found in target",
                    {"en": en_term, "tr": tr_term, "category": term.get("category")},
                )

    return issues


def check_file(
    path: str | Path,
    glossary_path: str | Path | None = None,
    *,
    glossary_terms: Sequence[dict[str, Any]] | None = None,
) -> QAReport:
    """Validate a single translation shard JSON file."""
    shard_path = Path(path)
    terms = list(glossary_terms) if glossary_terms is not None else _load_glossary_terms(glossary_path)
    payload = json.loads(shard_path.read_text(encoding="utf-8"))
    entries = payload.get("entries", [])

    report = QAReport(files_checked=1, glossary_terms_loaded=len(terms))
    seen: set[tuple[str, str]] = set()
    rel_name = shard_path.name

    for entry in entries:
        report.entries_checked += 1
        ns = str(entry.get("namespace", ""))
        key = str(entry.get("key", ""))
        status = str(entry.get("status", "untranslated"))
        if status in APPLIED_STATUSES and entry.get("target", "") != "":
            report.translated_checked += 1

        pair = (ns, key)
        if pair in seen:
            report.issues.append(
                QAIssue(
                    severity="error",
                    rule="duplicate_key",
                    namespace=ns,
                    key=key,
                    message=f"Duplicate (namespace, key) within shard: {pair}",
                    file_path=rel_name,
                )
            )
        else:
            seen.add(pair)

        report.issues.extend(check_entry(entry, terms, file_path=rel_name))

    return report


def check_translations(
    translations_dir: str | Path,
    glossary_path: str | Path | None = None,
    extracted_en_locres: str | Path | None = None,
) -> QAReport:
    """Validate all shard JSON files under translations_dir."""
    root_dir = Path(translations_dir)
    if not root_dir.is_dir():
        raise FileNotFoundError(f"Translations directory does not exist: {root_dir}")

    shard_files = [p for p in sorted(root_dir.glob("*.json")) if _is_shard_file(p)]
    if not shard_files:
        raise FileNotFoundError(f"No shard JSON files found in {root_dir}")

    terms = _load_glossary_terms(glossary_path)
    locres = LocRes.from_file(extracted_en_locres) if extracted_en_locres is not None else None

    report = QAReport(glossary_terms_loaded=len(terms))
    seen_keys: dict[tuple[str, str], str] = {}

    for shard_path in shard_files:
        report.files_checked += 1
        payload = json.loads(shard_path.read_text(encoding="utf-8"))
        entries = payload.get("entries", [])
        rel_name = shard_path.name

        for entry in entries:
            report.entries_checked += 1
            ns = str(entry.get("namespace", ""))
            key = str(entry.get("key", ""))
            status = str(entry.get("status", "untranslated"))
            if status in APPLIED_STATUSES and entry.get("target", "") != "":
                report.translated_checked += 1

            pair = (ns, key)
            if pair in seen_keys:
                report.issues.append(
                    QAIssue(
                        severity="error",
                        rule="duplicate_key",
                        namespace=ns,
                        key=key,
                        message=f"Duplicate (namespace, key) already defined in {seen_keys[pair]}",
                        file_path=rel_name,
                        details={"first_file": seen_keys[pair]},
                    )
                )
            else:
                seen_keys[pair] = rel_name

            if locres is not None:
                loc_entry = locres.get(ns, key)
                if loc_entry is None:
                    report.issues.append(
                        QAIssue(
                            severity="error",
                            rule="locres_key_missing",
                            namespace=ns,
                            key=key,
                            message="Key present in translation shard but missing from en/Game.locres",
                            file_path=rel_name,
                        )
                    )
                else:
                    parsed_hash = _parse_source_hash(entry.get("source_hash"))
                    if parsed_hash is not None and parsed_hash != loc_entry.source_string_hash:
                        report.issues.append(
                            QAIssue(
                                severity="error",
                                rule="source_hash_mismatch",
                                namespace=ns,
                                key=key,
                                message=(
                                    f"source_hash 0x{parsed_hash:08X} != "
                                    f"Game.locres 0x{loc_entry.source_string_hash:08X}"
                                ),
                                file_path=rel_name,
                            )
                        )
                    if entry.get("source") != loc_entry.localized_string:
                        report.issues.append(
                            QAIssue(
                                severity="error",
                                rule="source_text_mismatch",
                                namespace=ns,
                                key=key,
                                message="Shard 'source' text differs from en/Game.locres",
                                file_path=rel_name,
                                source=str(entry.get("source", "")),
                                target=loc_entry.localized_string,
                            )
                        )

            report.issues.extend(check_entry(entry, terms, file_path=rel_name))

    # Also verify no keys from en/Game.locres are missing across the shards
    if locres is not None:
        for loc_entry in locres.iter_entries():
            pair = (loc_entry.namespace, loc_entry.key)
            if pair not in seen_keys:
                report.issues.append(
                    QAIssue(
                        severity="error",
                        rule="locres_key_missing",
                        namespace=loc_entry.namespace,
                        key=loc_entry.key,
                        message="Key from en/Game.locres is missing across all translation shards",
                    )
                )

    return report
