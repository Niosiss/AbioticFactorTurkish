"""Pipeline tests for sync_translations.py, build_mod.py, and translation_batches.json."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from scripts.build_mod import build_mod  # noqa: E402
from scripts.sync_translations import is_shard_file, sync_translations  # noqa: E402
from ue_loc import LocMeta, LocMetaVersion, LocRes, LocResEntry, LocResVersion  # noqa: E402


def _make_sample_locres(entries_spec: list[tuple[str, str, int, str]]) -> LocRes:
    loc = LocRes(version=LocResVersion.OPTIMIZED_CITYHASH64_UTF16)
    for idx, (ns, key, src_hash, text) in enumerate(entries_spec, start=1):
        loc.add_entry(
            LocResEntry(
                namespace=ns,
                key=key,
                source_string_hash=src_hash,
                localized_string=text,
                namespace_hash=abs(hash(ns)) & 0xFFFFFFFF,
                key_hash=idx,
            )
        )
    return loc


class ExportedTranslationsIntegrityTests(unittest.TestCase):
    EN_LOCRES = (
        ROOT
        / "extracted"
        / "AbioticFactor"
        / "Content"
        / "Localization"
        / "Game"
        / "en"
        / "Game.locres"
    )
    TRANS_DIR = ROOT / "translations" / "tr"
    BATCHES_JSON = ROOT / "reports" / "translation_batches.json"

    def test_exported_shards_match_en_locres_and_batches_manifest(self) -> None:
        if not self.EN_LOCRES.exists():
            self.skipTest("extracted en/Game.locres not present")

        locres = LocRes.from_file(self.EN_LOCRES)
        self.assertEqual(locres.namespace_count, 66)
        self.assertEqual(locres.entry_count, 11637)

        shard_files = [
            p for p in sorted(self.TRANS_DIR.glob("*.json")) if is_shard_file(p)
        ]
        self.assertGreater(len(shard_files), 0)

        seen_keys: set[tuple[str, str]] = set()
        seen_namespaces: set[str] = set()
        shard_summary: dict[str, tuple[int, str, int | None]] = {}

        for shard_path in shard_files:
            data = json.loads(shard_path.read_text(encoding="utf-8"))
            self.assertEqual(data["schema_version"], 1)
            entries = data["entries"]
            part = data["part"]
            file_id = data["file_id"]
            ns = data["namespace"]
            seen_namespaces.add(ns)

            if part is None:
                self.assertLessEqual(len(entries), 250)
            else:
                self.assertLessEqual(len(entries), 200)

            for item in entries:
                key = (item["namespace"], item["key"])
                self.assertNotIn(key, seen_keys, f"Duplicate key across shards: {key}")
                seen_keys.add(key)
                self.assertEqual(item["namespace"], ns)
                orig = locres.get(item["namespace"], item["key"])
                self.assertIsNotNone(orig)
                self.assertEqual(item["source"], orig.localized_string)
                self.assertEqual(
                    item["source_hash"], f"0x{orig.source_string_hash:08X}"
                )
            shard_summary[file_id] = (len(entries), ns, part)

        self.assertEqual(len(seen_namespaces), 66)
        self.assertEqual(len(seen_keys), 11637)

        manifest = json.loads(self.BATCHES_JSON.read_text(encoding="utf-8"))
        self.assertEqual(manifest["total_entries"], 11637)
        self.assertEqual(manifest["total_shards"], len(shard_files))

        manifest_shards: dict[str, dict] = {}
        for wave in manifest["waves"].values():
            for s in wave["shards"]:
                manifest_shards[s["file_id"]] = s
                if s["part"] is None:
                    self.assertLessEqual(s["entry_count"], 250)
                    self.assertLessEqual(s["word_count"], 4500)
                else:
                    self.assertLessEqual(s["entry_count"], 200)
                    self.assertLessEqual(s["word_count"], 4000)

        self.assertEqual(set(manifest_shards.keys()), set(shard_summary.keys()))
        for fid, (cnt, ns, part) in shard_summary.items():
            self.assertEqual(manifest_shards[fid]["entry_count"], cnt)
            self.assertEqual(manifest_shards[fid]["namespace"], ns)
            self.assertEqual(manifest_shards[fid]["part"], part)


class SyncAndBuildPipelineTests(unittest.TestCase):
    def test_root_namespace_and_update_safe_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            v1_locres = _make_sample_locres(
                [
                    ("", "RootKey", 0x00000001, "Root Value"),
                    ("StringTable_MenuText", "menu_play", 0x11111111, "Enter the Facility"),
                    ("StringTable_MenuText", "menu_quit", 0x22222222, "Quit"),
                    ("StringTable_MenuText", "menu_removed_translated", 0x33333333, "Old Button"),
                    ("StringTable_MenuText", "menu_removed_untranslated", 0x44444444, "Unused"),
                ]
            )
            v1_path = tmp_path / "en_v1.locres"
            v1_locres.save(v1_path)

            trans_dir = tmp_path / "translations" / "tr"
            batches_path = tmp_path / "reports" / "batches.json"

            sync_translations(v1_path, trans_dir, batches_path)
            self.assertTrue((trans_dir / "_root.json").exists())
            self.assertTrue((trans_dir / "StringTable_MenuText.json").exists())

            # Simulate translator editing StringTable_MenuText.json
            menu_path = trans_dir / "StringTable_MenuText.json"
            menu_data = json.loads(menu_path.read_text(encoding="utf-8"))
            for item in menu_data["entries"]:
                if item["key"] == "menu_play":
                    item["target"] = "Tesise Gir"
                    item["status"] = "reviewed"
                elif item["key"] == "menu_quit":
                    item["target"] = "Çıkış"
                    item["status"] = "translated"
                elif item["key"] == "menu_removed_translated":
                    item["target"] = "Eski Düğme"
                    item["status"] = "translated"
            menu_path.write_text(
                json.dumps(menu_data, indent=2, ensure_ascii=False), encoding="utf-8"
            )

            # Game update: menu_play unchanged, menu_quit text changed, two removed, one added
            v2_locres = _make_sample_locres(
                [
                    ("", "RootKey", 0x00000001, "Root Value"),
                    ("StringTable_MenuText", "menu_play", 0x11111111, "Enter the Facility"),
                    ("StringTable_MenuText", "menu_quit", 0x22222299, "Quit Game"),
                    ("StringTable_MenuText", "menu_new", 0x55555555, "New Feature"),
                ]
            )
            v2_path = tmp_path / "en_v2.locres"
            v2_locres.save(v2_path)

            stats = sync_translations(v2_path, trans_dir, batches_path)
            self.assertEqual(stats["total_entries"], 4)
            self.assertEqual(stats["needs_update"], 1)
            self.assertEqual(stats["new_untranslated"], 1)
            self.assertEqual(stats["orphaned_added"], 1)

            updated_menu = json.loads(menu_path.read_text(encoding="utf-8"))
            by_key = {e["key"]: e for e in updated_menu["entries"]}

            self.assertEqual(by_key["menu_play"]["status"], "reviewed")
            self.assertEqual(by_key["menu_play"]["target"], "Tesise Gir")

            self.assertEqual(by_key["menu_quit"]["status"], "needs_update")
            self.assertEqual(by_key["menu_quit"]["source"], "Quit Game")
            self.assertEqual(by_key["menu_quit"]["prev_source"], "Quit")
            self.assertEqual(by_key["menu_quit"]["prev_target"], "Çıkış")
            self.assertEqual(by_key["menu_quit"]["target"], "Çıkış")

            self.assertEqual(by_key["menu_new"]["status"], "untranslated")
            self.assertEqual(by_key["menu_new"]["target"], "")

            orphaned = json.loads((trans_dir / "_orphaned.json").read_text(encoding="utf-8"))
            self.assertEqual(len(orphaned["entries"]), 1)
            self.assertEqual(orphaned["entries"][0]["key"], "menu_removed_translated")
            self.assertEqual(orphaned["entries"][0]["target"], "Eski Düğme")

    def test_build_mod_partial_translations_and_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            locres = _make_sample_locres(
                [
                    ("StringTable_MenuText", "menu_play", 0x11111111, "Enter the Facility"),
                    ("StringTable_MenuText", "menu_settings", 0x22222222, "Settings"),
                    ("StringTable_MenuText", "menu_quit", 0x33333333, "Quit"),
                    ("DT_AccessibilitySettings", "Language_DisplayName", 0x44444444, "Language"),
                ]
            )
            en_path = tmp_path / "en" / "Game.locres"
            locres.save(en_path)

            meta = LocMeta(
                version=LocMetaVersion.ADDED_COMPILED_CULTURES,
                native_culture="en",
                native_locres="en/Game.locres",
                compiled_cultures=["en", "de"],
            )
            meta_path = tmp_path / "Game.locmeta"
            meta.save(meta_path)

            trans_dir = tmp_path / "translations" / "tr"
            sync_translations(en_path, trans_dir, tmp_path / "batches.json")

            menu_path = trans_dir / "StringTable_MenuText.json"
            menu_data = json.loads(menu_path.read_text(encoding="utf-8"))
            for item in menu_data["entries"]:
                if item["key"] == "menu_play":
                    item["target"] = "Tesise Gir"
                    item["status"] = "translated"
                elif item["key"] == "menu_settings":
                    item["target"] = "Ayarlar (İçerik)"
                    item["status"] = "locked"
                elif item["key"] == "menu_quit":
                    # needs_update should fall back to English source
                    item["target"] = "Eski Çıkış"
                    item["status"] = "needs_update"
            menu_path.write_text(
                json.dumps(menu_data, indent=2, ensure_ascii=False), encoding="utf-8"
            )

            staging_dir = tmp_path / "staging"
            out_pak = tmp_path / "dist" / "TestMod_P.pak"
            result = build_mod(
                translations_dir=trans_dir,
                en_locres_path=en_path,
                locmeta_path=meta_path,
                staging_dir=staging_dir,
                output_pak=out_pak,
                pack=True,
            )

            self.assertEqual(result["applied_translations"], 2)
            self.assertTrue(out_pak.is_file())

            compiled_meta = LocMeta.from_file(
                staging_dir / "AbioticFactor" / "Content" / "Localization" / "Game" / "Game.locmeta"
            )
            self.assertIn("tr", compiled_meta.compiled_cultures)

            compiled_locres = LocRes.from_file(
                staging_dir
                / "AbioticFactor"
                / "Content"
                / "Localization"
                / "Game"
                / "tr"
                / "Game.locres"
            )
            self.assertEqual(
                compiled_locres.get("StringTable_MenuText", "menu_play").localized_string,
                "Tesise Gir",
            )
            self.assertEqual(
                compiled_locres.get("StringTable_MenuText", "menu_settings").localized_string,
                "Ayarlar (İçerik)",
            )
            self.assertEqual(
                compiled_locres.get("StringTable_MenuText", "menu_quit").localized_string,
                "Quit",
            )
            self.assertEqual(
                compiled_locres.get("DT_AccessibilitySettings", "Language_DisplayName").localized_string,
                "Language",
            )

    def test_build_mod_qa_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            locres = _make_sample_locres(
                [
                    ("StringTable_MenuText", "menu_joincode", 0x12345678, "Join Code: {0}"),
                ]
            )
            en_path = tmp_path / "en" / "Game.locres"
            locres.save(en_path)

            meta = LocMeta(
                version=LocMetaVersion.ADDED_COMPILED_CULTURES,
                native_culture="en",
                native_locres="en/Game.locres",
                compiled_cultures=["en"],
            )
            meta_path = tmp_path / "Game.locmeta"
            meta.save(meta_path)

            trans_dir = tmp_path / "translations" / "tr"
            sync_translations(en_path, trans_dir, tmp_path / "batches.json")

            menu_path = trans_dir / "StringTable_MenuText.json"
            menu_data = json.loads(menu_path.read_text(encoding="utf-8"))
            menu_data["entries"][0]["target"] = "Katılım Kodu: {0}"
            menu_data["entries"][0]["status"] = "translated"
            menu_path.write_text(
                json.dumps(menu_data, indent=2, ensure_ascii=False), encoding="utf-8"
            )

            staging_dir = tmp_path / "staging"
            out_pak = tmp_path / "dist" / "TestMod_P.pak"
            res = build_mod(
                translations_dir=trans_dir,
                en_locres_path=en_path,
                locmeta_path=meta_path,
                staging_dir=staging_dir,
                output_pak=out_pak,
                run_qa=True,
                strict=True,
                pack=False,
            )
            self.assertEqual(res["applied_translations"], 1)

            # Corrupt placeholder -> QA gate must block
            menu_data["entries"][0]["target"] = "Katılım Kodu eksik"
            menu_path.write_text(
                json.dumps(menu_data, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            with self.assertRaises(RuntimeError):
                build_mod(
                    translations_dir=trans_dir,
                    en_locres_path=en_path,
                    locmeta_path=meta_path,
                    staging_dir=staging_dir,
                    output_pak=out_pak,
                    run_qa=True,
                    strict=True,
                    pack=False,
                )


if __name__ == "__main__":
    unittest.main()
