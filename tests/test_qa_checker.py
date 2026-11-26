"""Comprehensive unit and CLI tests for src/qa_checker.py and scripts/qa_check.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from qa_checker import (  # noqa: E402
    QAIssue,
    QAReport,
    check_entry,
    check_file,
    check_translations,
    tr_lower,
)
from scripts.qa_check import main as qa_cli_main  # noqa: E402
from ue_loc import LocRes, LocResEntry, LocResVersion  # noqa: E402


def _make_entry(
    source: str,
    target: str,
    *,
    namespace: str = "StringTable_HUD",
    key: str = "test_key",
    status: str = "translated",
    source_hash: str = "0x12345678",
) -> dict:
    return {
        "namespace": namespace,
        "key": key,
        "source_hash": source_hash,
        "source": source,
        "target": target,
        "status": status,
    }


SAMPLE_GLOSSARY = [
    {
        "en": "Workbench",
        "tr": "Çalışma Tezgahı",
        "category": "craft",
        "strict": True,
        "keep_original": False,
        "notes": "",
    },
    {
        "en": "GATE",
        "tr": "GATE",
        "category": "lore",
        "strict": True,
        "keep_original": True,
        "notes": "",
    },
    {
        "en": "Knife",
        "tr": "Bıçak",
        "category": "item",
        "strict": True,
        "keep_original": False,
        "notes": "",
    },
    {
        "en": "Power Cell",
        "tr": "Güç Hücresi",
        "category": "item",
        "strict": True,
        "keep_original": False,
        "notes": "",
    },
    {
        "en": "Paper Scrap",
        "tr": "Kâğıt Hurdası",
        "category": "item",
        "strict": True,
        "keep_original": False,
        "notes": "",
    },
    {
        "en": "Coffee",
        "tr": "Kahve",
        "category": "advisory",
        "strict": False,
        "keep_original": False,
        "notes": "",
    },
]


class QACheckerEntryTests(unittest.TestCase):
    def test_clean_valid_translations_pass_with_zero_issues(self) -> None:
        entries = [
            _make_entry(
                "You shared your {rec} recipe with {player}.",
                "{player} ile {rec} tarifinizi paylaştınız.",
            ),
            _make_entry(
                "{rstrip}{istrip}IDEA: {item}",
                "{rstrip}{istrip}FİKİR: {item}",
                namespace="StringTable_Inventory",
            ),
            _make_entry(
                "Dr. Derek Manse, Cascade. [2.18]I'm concerned about [REDACTED] and <catching his breath>.",
                "Dr. Derek Manse, Cascade. [2.18][GİZLENDİ] konusunda endişeliyim ve (nefes nefese).",
                namespace="Dialogue",
            ),
            _make_entry(
                "Dr. Manse. [2:18]Train report [34.7.0]continues.",
                "Dr. Manse. [2:18]Tren raporu [34.7.0]devam ediyor.",
                namespace="Dialogue",
            ),
            _make_entry(
                "All food cooks 25% faster.",
                "Tüm yiyecekler %25 daha hızlı pişer.",
                namespace="DT_SkillPerks",
            ),
            _make_entry(
                "REQUIRES POWERED\r\n{BENCH}",
                "GÜÇ VERİLMİŞ GEREKİR\r\n{BENCH}",
                namespace="StringTable_Inventory",
            ),
            _make_entry(
                "Untranslated placeholder {0} should be ignored when untranslated",
                "",
                status="untranslated",
            ),
        ]
        for entry in entries:
            with self.subTest(source=entry["source"]):
                issues = check_entry(entry, SAMPLE_GLOSSARY)
                self.assertEqual(issues, [], f"Unexpected issues: {issues}")

    def test_placeholder_multiset_errors(self) -> None:
        # Missing placeholder
        issues = check_entry(
            _make_entry("Armor Weight: {1} / {2}", "Zırh Ağırlığı: {1}")
        )
        self.assertTrue(any(i.severity == "error" and i.rule == "placeholder_mismatch" for i in issues))

        # Duplicate placeholder (multiset differs even though set matches)
        issues = check_entry(
            _make_entry("Armor Weight: {1} / {2}", "Zırh Ağırlığı: {1} / {1} / {2}")
        )
        self.assertTrue(any(i.severity == "error" and i.rule == "placeholder_mismatch" for i in issues))

        # Altered placeholder
        issues = check_entry(
            _make_entry("Save {Level}...", "{Seviye} kaydediliyor...")
        )
        self.assertTrue(any(i.severity == "error" and i.rule == "placeholder_mismatch" for i in issues))

        # Unmatched brace added
        issues = check_entry(
            _make_entry("Simple text", "Basit metin {bozuk")
        )
        self.assertTrue(any(i.severity == "error" and i.rule == "placeholder_mismatch" for i in issues))

    def test_timestamp_errors_vs_translatable_brackets(self) -> None:
        # Altered [2.18] -> [2,18]
        issues = check_entry(
            _make_entry(
                "Hello. [2.18]Follow me.",
                "Merhaba. [2,18]Beni takip et.",
                namespace="Dialogue",
            )
        )
        self.assertTrue(any(i.severity == "error" and i.rule == "timestamp_mismatch" for i in issues))

        # Missing [2:18] or [34.7.0]
        issues = check_entry(
            _make_entry(
                "Test [2:18] and [34.7.0] here.",
                "Test [2:18] burada.",
                namespace="Dialogue",
            )
        )
        self.assertTrue(any(i.severity == "error" and i.rule == "timestamp_mismatch" for i in issues))

        # Extra timestamp added
        issues = check_entry(
            _make_entry(
                "Test [1.0] here.",
                "Test [1.0] [2.0] burada.",
                namespace="Dialogue",
            )
        )
        self.assertTrue(any(i.severity == "error" and i.rule == "timestamp_mismatch" for i in issues))

        # Translatable prose brackets MUST NOT trigger timestamp_mismatch
        issues = check_entry(
            _make_entry(
                "The [REDACTED] Islands [THEORIZED]",
                "[GİZLENMİŞ] Adalar [TEORİK]",
                namespace="DT_Compendium",
            )
        )
        self.assertEqual(issues, [])

    def test_rich_text_tags_and_stage_direction(self) -> None:
        # Synthetic UE rich-text tags must match multiset
        ok_issues = check_entry(
            _make_entry("<Bold>Warning:</> Check power", "<Bold>Uyarı:</> Gücü kontrol et")
        )
        self.assertEqual(ok_issues, [])

        bad_issues = check_entry(
            _make_entry("<Bold>Warning:</> Check power", "<Bold>Uyarı: Gücü kontrol et")
        )
        self.assertTrue(
            any(i.severity == "error" and i.rule == "rich_text_tag_mismatch" for i in bad_issues)
        )

        # Real-game prose stage direction <catching his breath> can be translated without error
        stage_issues = check_entry(
            _make_entry(
                "It's Manse. <catching his breath> [1.39]Run!",
                "Ben Manse. (nefes nefese) [1.39]Kaçın!",
                namespace="Dialogue",
            )
        )
        self.assertEqual(stage_issues, [])

    def test_empty_target_and_control_chars(self) -> None:
        for status in ("translated", "reviewed"):
            issues = check_entry(_make_entry("Hello", "", status=status))
            self.assertTrue(any(i.severity == "error" and i.rule == "empty_target" for i in issues))

        # Control character \x00
        issues = check_entry(_make_entry("Hello", "Merhaba\x00"))
        self.assertTrue(
            any(i.severity == "error" and i.rule == "control_character" for i in issues)
        )

    def test_newline_and_whitespace_warnings(self) -> None:
        # CRLF vs LF
        issues = check_entry(_make_entry("Line 1\r\nLine 2", "Satır 1\nSatır 2"))
        rules = {i.rule for i in issues}
        self.assertIn("newline_style_mismatch", rules)
        self.assertNotIn("line_count_mismatch", rules)

        # Line count mismatch
        issues = check_entry(_make_entry("Line 1\r\nLine 2", "Satır 1 Satır 2"))
        self.assertTrue(any(i.severity == "warning" and i.rule == "line_count_mismatch" for i in issues))

        # Leading/trailing whitespace mismatch
        issues = check_entry(
            _make_entry(
                " has deleted their character.",
                "karakterini sildi.",
                namespace="StringTable_MenuText",
            )
        )
        self.assertTrue(any(i.severity == "warning" and i.rule == "whitespace_mismatch" for i in issues))

    def test_ui_length_overflow_warning(self) -> None:
        # Short UI label expanding >2.0x triggers warning
        issues = check_entry(
            _make_entry(
                "Toggle Aiming",
                "Nişan Almayı Basılı Tutmak Yerine Açıp Kapat",
                namespace="DT_AccessibilitySettings",
                key="ToggleAim_DisplayName",
            )
        )
        self.assertTrue(any(i.severity == "warning" and i.rule == "ui_length_overflow" for i in issues))

        # _DisplayDescription tooltip does NOT trigger ui_length_overflow
        tooltip_issues = check_entry(
            _make_entry(
                "Toggle Aiming Option",
                "Bu seçenek nişan almayı basılı tutmak yerine açıp kapatmanızı sağlar.",
                namespace="DT_AccessibilitySettings",
                key="ToggleAim_DisplayDescription",
            )
        )
        self.assertFalse(any(i.rule == "ui_length_overflow" for i in tooltip_issues))

        # Very short 3-char "Off" -> "Kapalı" (2.0x) does NOT spam false positives
        short_issues = check_entry(
            _make_entry("Off", "Kapalı", namespace="StringTable_Settings")
        )
        self.assertFalse(any(i.rule == "ui_length_overflow" for i in short_issues))

    def test_turkish_casing_and_untranslated_warnings(self) -> None:
        self.assertEqual(tr_lower("İPTAL VE IŞIK"), "iptal ve ışık")

        # ALL-CAPS ASCII I bug (ERISILEBILIRLIK / BILGI / GUVENLIK / AYARLARi)
        for bad_caps in ("ERISILEBILIRLIK", "GUVENLIK", "AYARLARi"):
            issues = check_entry(
                _make_entry("ACCESSIBILITY", bad_caps, namespace="StringTable_MenuText")
            )
            self.assertTrue(
                any(i.severity == "warning" and i.rule == "turkish_casing" for i in issues),
                f"Failed to flag {bad_caps}",
            )

        # Valid Turkish ALL-CAPS with legitimate dotless I (ÇIKIŞ, KAPALI, HIZLI) must NOT trigger
        for good_caps in ("ÇIKIŞ", "KAPALI", "HIZLI BAŞLAT", "ERİŞİLEBİLİRLİK", "WiFi"):
            issues = check_entry(
                _make_entry("SETTINGS", good_caps, namespace="StringTable_MenuText")
            )
            self.assertFalse(
                any(i.rule == "turkish_casing" for i in issues),
                f"False positive on {good_caps}: {issues}",
            )

        # Accidental untranslated long English sentence marked 'translated'
        issues = check_entry(
            _make_entry(
                "This option allows Crouch to be pressed instead of held.",
                "This option allows Crouch to be pressed instead of held.",
                status="translated",
            )
        )
        self.assertTrue(any(i.severity == "warning" and i.rule == "untranslated_target" for i in issues))

        # 'locked' status intentionally keeps English without untranslated_target warning
        locked_issues = check_entry(
            _make_entry(
                "Playstation™Network Authentication Error Code",
                "Playstation™Network Authentication Error Code",
                status="locked",
            )
        )
        self.assertFalse(any(i.rule == "untranslated_target" for i in locked_issues))

    def test_glossary_drift_with_turkish_agglutination(self) -> None:
        # Inflected forms must PASS cleanly:
        # "Workbench" -> "Çalışma Tezgahı" => "Çalışma Tezgahında"
        # "GATE" -> "GATE" => "GATE'ten"
        # "Knife" -> "Bıçak" => "Bıçağı" (consonant softening k -> ğ)
        ok_entry = _make_entry(
            "Craft a Knife at the Workbench inside GATE using Paper Scrap and a Power Cell.",
            "GATE'ten alınan Kâğıt Hurdasıyla ve Güç Hücresi kullanarak Çalışma Tezgahında bir Bıçağı üretin.",
            namespace="DT_JournalEntries",
        )
        self.assertEqual(check_entry(ok_entry, SAMPLE_GLOSSARY), [])

        # Missing strict term "Workbench" -> warns glossary_drift
        drift_entry = _make_entry(
            "Use the Workbench to craft.",
            "Üretim yapmak için masayı kullanın.",
            namespace="DT_JournalEntries",
        )
        issues = check_entry(drift_entry, SAMPLE_GLOSSARY)
        self.assertTrue(
            any(
                i.severity == "warning"
                and i.rule == "glossary_drift"
                and i.details.get("en") == "Workbench"
                for i in issues
            )
        )

        # Non-strict term (Coffee, strict=False) must NOT warn
        non_strict_entry = _make_entry(
            "Drink some Coffee.",
            "Biraz içecek iç.",
            namespace="Dialogue",
        )
        self.assertEqual(check_entry(non_strict_entry, SAMPLE_GLOSSARY), [])

        # Whole-word check: "Waterfall" should NOT trigger "GATE" or similar partial substring
        partial_entry = _make_entry(
            "Inspect the gatehouse near the river.",
            "Nehir kenarındaki kulübeyi incele.",
            namespace="DT_JournalEntries",
        )
        self.assertEqual(check_entry(partial_entry, SAMPLE_GLOSSARY), [])


class QACheckerFilesAndCLITests(unittest.TestCase):
    def test_check_translations_locres_cross_validation_and_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            loc = LocRes(version=LocResVersion.OPTIMIZED_CITYHASH64_UTF16)
            loc.add_entry(
                LocResEntry(
                    namespace="Menu",
                    key="Play",
                    source_string_hash=0x11111111,
                    localized_string="Play {0}",
                )
            )
            loc.add_entry(
                LocResEntry(
                    namespace="Menu",
                    key="Quit",
                    source_string_hash=0x22222222,
                    localized_string="Quit",
                )
            )
            locres_path = tmp_path / "Game.locres"
            loc.save(locres_path)

            glossary_path = tmp_path / "glossary.json"
            glossary_path.write_text(
                json.dumps({"version": 1, "language": "tr", "terms": SAMPLE_GLOSSARY}),
                encoding="utf-8",
            )

            tr_dir = tmp_path / "tr"
            tr_dir.mkdir()
            # Valid shard + _orphaned.json (which must be ignored!)
            (tr_dir / "Menu.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "file_id": "Menu",
                        "namespace": "Menu",
                        "part": None,
                        "entries": [
                            {
                                "namespace": "Menu",
                                "key": "Play",
                                "source_hash": "0x11111111",
                                "source": "Play {0}",
                                "target": "Oyna {0}",
                                "status": "translated",
                            },
                            {
                                "namespace": "Menu",
                                "key": "Quit",
                                "source_hash": "0x22222222",
                                "source": "Quit",
                                "target": "",
                                "status": "untranslated",
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (tr_dir / "_orphaned.json").write_text(
                json.dumps({"archived": [{"namespace": "Old", "key": "X"}]}),
                encoding="utf-8",
            )

            clean_report = check_translations(
                tr_dir, glossary_path=glossary_path, extracted_en_locres=locres_path
            )
            self.assertTrue(clean_report.passed, clean_report.errors)
            self.assertEqual(clean_report.files_checked, 1)
            self.assertEqual(clean_report.entries_checked, 2)

            # Now inject duplicate key, hash mismatch, and missing locres key
            (tr_dir / "Menu2.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "file_id": "Menu2",
                        "namespace": "Menu",
                        "part": 2,
                        "entries": [
                            {
                                "namespace": "Menu",
                                "key": "Quit",
                                "source_hash": "0xDEADBEEF",
                                "source": "Quit",
                                "target": "Çık",
                                "status": "translated",
                            },
                            {
                                "namespace": "Menu",
                                "key": "Phantom",
                                "source_hash": "0x99999999",
                                "source": "Phantom",
                                "target": "Hayalet",
                                "status": "translated",
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            bad_report = check_translations(
                tr_dir, glossary_path=glossary_path, extracted_en_locres=locres_path
            )
            self.assertFalse(bad_report.passed)
            error_rules = {e.rule for e in bad_report.errors}
            self.assertIn("duplicate_key", error_rules)
            self.assertIn("source_hash_mismatch", error_rules)
            self.assertIn("locres_key_missing", error_rules)

            # Test CLI --strict exit codes + --json-out + --md-out
            json_out = tmp_path / "out" / "qa.json"
            md_out = tmp_path / "out" / "qa.md"
            rc_strict_fail = qa_cli_main(
                [
                    str(tr_dir),
                    "--glossary",
                    str(glossary_path),
                    "--en-locres",
                    str(locres_path),
                    "--strict",
                    "--json-out",
                    str(json_out),
                    "--md-out",
                    str(md_out),
                ]
            )
            self.assertEqual(rc_strict_fail, 1)
            self.assertTrue(json_out.exists())
            self.assertTrue(md_out.exists())
            self.assertIn("duplicate_key", json_out.read_text(encoding="utf-8"))
            self.assertIn("FAIL", md_out.read_text(encoding="utf-8"))

            # Single file clean check exits 0 even with --strict
            rc_single_ok = qa_cli_main([str(tr_dir / "Menu.json"), "--strict"])
            self.assertEqual(rc_single_ok, 0)


if __name__ == "__main__":
    unittest.main()
