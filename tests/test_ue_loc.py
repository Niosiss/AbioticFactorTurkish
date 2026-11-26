"""Unit and round-trip tests for src/ue_loc.py."""

from __future__ import annotations

import io
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ue_loc import (  # noqa: E402
    LOCMETA_MAGIC,
    LOCRES_MAGIC,
    LocCodecError,
    LocMeta,
    LocMetaVersion,
    LocRes,
    LocResEntry,
    LocResNamespace,
    LocResVersion,
    read_fstring,
    write_fstring,
)


class FStringTests(unittest.TestCase):
    def test_empty_string(self) -> None:
        buf = io.BytesIO()
        write_fstring(buf, "")
        self.assertEqual(buf.getvalue(), b"\x00\x00\x00\x00")
        buf.seek(0)
        self.assertEqual(read_fstring(buf), "")

    def test_pure_ascii_uses_positive_length(self) -> None:
        buf = io.BytesIO()
        write_fstring(buf, "Abiotic Factor")
        raw = buf.getvalue()
        (length,) = struct.unpack("<i", raw[:4])
        self.assertGreater(length, 0)
        self.assertEqual(length, len("Abiotic Factor") + 1)
        buf.seek(0)
        self.assertEqual(read_fstring(buf), "Abiotic Factor")

    def test_turkish_characters_use_negative_utf16le_length(self) -> None:
        turkish_samples = [
            "çğıİöşü ÇĞÖŞÜ",
            "Türkçe Mod Testi (çğıİöşü ÇĞİŞÖÜ)",
            "Ayarlar & Erişilebilirlik",
            "Öğretici — Güç Kaynağı",
        ]
        for sample in turkish_samples:
            with self.subTest(sample=sample):
                buf = io.BytesIO()
                write_fstring(buf, sample)
                raw = buf.getvalue()
                (length,) = struct.unpack("<i", raw[:4])
                self.assertLess(
                    length, 0, f"Turkish string must use negative UTF-16LE length: {sample}"
                )
                expected_units = len(sample.encode("utf-16-le")) // 2 + 1
                self.assertEqual(length, -expected_units)
                buf.seek(0)
                self.assertEqual(read_fstring(buf), sample)

    def test_every_turkish_char_individually_uses_utf16le(self) -> None:
        for ch in "çğıİöşüÇĞÖŞÜ":
            with self.subTest(char=ch):
                buf = io.BytesIO()
                write_fstring(buf, ch)
                (length,) = struct.unpack("<i", buf.getvalue()[:4])
                self.assertEqual(length, -2)
                buf.seek(0)
                self.assertEqual(read_fstring(buf), ch)


class LocMetaTests(unittest.TestCase):
    def test_roundtrip_v0_and_v1(self) -> None:
        meta_v0 = LocMeta(
            version=LocMetaVersion.INITIAL,
            native_culture="en",
            native_locres="en/Game.locres",
        )
        data0 = meta_v0.to_bytes()
        self.assertTrue(data0.startswith(LOCMETA_MAGIC))
        parsed0 = LocMeta.from_bytes(data0)
        self.assertEqual(parsed0, meta_v0)

        meta_v1 = LocMeta(
            version=LocMetaVersion.ADDED_COMPILED_CULTURES,
            native_culture="en",
            native_locres="en/Game.locres",
            compiled_cultures=["en", "de", "fr", "tr"],
        )
        data1 = meta_v1.to_bytes()
        parsed1 = LocMeta.from_bytes(data1)
        self.assertEqual(parsed1, meta_v1)

    def test_add_culture_idempotent(self) -> None:
        meta = LocMeta(compiled_cultures=["en", "de"])
        self.assertTrue(meta.add_culture("tr"))
        self.assertFalse(meta.add_culture("tr"))
        self.assertEqual(meta.compiled_cultures, ["en", "de", "tr"])

    def test_invalid_magic_raises(self) -> None:
        with self.assertRaises(LocCodecError):
            LocMeta.from_bytes(b"\x00" * 32)


class LocResTests(unittest.TestCase):
    def _sample_entries(self) -> list[LocResEntry]:
        return [
            LocResEntry(
                namespace="MenuText",
                key="PlayGame",
                source_string_hash=0x12345678,
                localized_string="Oyna",
                namespace_hash=0xAABBCCDD,
                key_hash=0x11223344,
            ),
            LocResEntry(
                namespace="MenuText",
                key="Settings",
                source_string_hash=0x87654321,
                localized_string="Ayarlar (çğıİöşü ÇĞİŞÖÜ)",
                namespace_hash=0xAABBCCDD,
                key_hash=0x55667788,
            ),
            LocResEntry(
                namespace="MenuText",
                key="DuplicateLabel",
                source_string_hash=0xDEADBEEF,
                localized_string="Oyna",
                namespace_hash=0xAABBCCDD,
                key_hash=0x99AABBCC,
            ),
            LocResEntry(
                namespace="",
                key="EmptyNsKey",
                source_string_hash=0x00000001,
                localized_string="Genel Metin — {0}",
                namespace_hash=0x00000000,
                key_hash=0x01020304,
            ),
        ]

    def test_roundtrip_all_versions(self) -> None:
        for version in (
            LocResVersion.LEGACY,
            LocResVersion.COMPACT,
            LocResVersion.OPTIMIZED,
            LocResVersion.OPTIMIZED_CITYHASH64_UTF16,
        ):
            with self.subTest(version=version):
                entries = self._sample_entries()
                loc = LocRes(version=version)
                for e in entries:
                    loc.add_entry(
                        LocResEntry(
                            namespace=e.namespace,
                            key=e.key,
                            source_string_hash=e.source_string_hash,
                            localized_string=e.localized_string,
                            namespace_hash=e.namespace_hash,
                            key_hash=e.key_hash,
                        )
                    )
                raw = loc.to_bytes()
                if version > LocResVersion.LEGACY:
                    self.assertTrue(raw.startswith(LOCRES_MAGIC))
                parsed = LocRes.from_bytes(raw)
                self.assertEqual(parsed.version, version)
                self.assertEqual(parsed.entry_count, 4)
                self.assertEqual(parsed.get("MenuText", "PlayGame").localized_string, "Oyna")
                self.assertEqual(
                    parsed.get("MenuText", "Settings").localized_string,
                    "Ayarlar (çğıİöşü ÇĞİŞÖÜ)",
                )
                self.assertEqual(
                    parsed.get("MenuText", "Settings").source_string_hash,
                    0x87654321,
                )
                self.assertEqual(
                    parsed.get("", "EmptyNsKey").localized_string,
                    "Genel Metin — {0}",
                )

    def test_dedup_and_refcount_v3(self) -> None:
        loc = LocRes(version=LocResVersion.OPTIMIZED_CITYHASH64_UTF16)
        for i in range(3):
            loc.add_entry(
                LocResEntry(
                    namespace="NS",
                    key=f"K{i}",
                    source_string_hash=i + 1,
                    localized_string="Shared",
                    namespace_hash=10,
                    key_hash=20 + i,
                )
            )
        raw = loc.to_bytes()
        offset = struct.unpack("<q", raw[17:25])[0]
        str_count = struct.unpack("<I", raw[offset : offset + 4])[0]
        self.assertEqual(str_count, 1)
        # "Shared" => 4 bytes len + 7 bytes ("Shared\0") = 11 bytes, then int32 refcount = 3
        refcount = struct.unpack("<i", raw[offset + 4 + 11 : offset + 4 + 15])[0]
        self.assertEqual(refcount, 3)

    def test_set_translation_preserves_hashes(self) -> None:
        loc = LocRes(version=LocResVersion.OPTIMIZED_CITYHASH64_UTF16)
        loc.add_entry(
            LocResEntry(
                namespace="Menu",
                key="Quit",
                source_string_hash=0xCAFEBABE,
                localized_string="Quit",
                namespace_hash=0x11111111,
                key_hash=0x22222222,
            )
        )
        self.assertTrue(loc.set_translation("Menu", "Quit", "Çıkış"))
        self.assertFalse(loc.set_translation("Menu", "Missing", "Yok"))
        parsed = LocRes.from_bytes(loc.to_bytes())
        entry = parsed.get("Menu", "Quit")
        self.assertEqual(entry.localized_string, "Çıkış")
        self.assertEqual(entry.source_string_hash, 0xCAFEBABE)
        self.assertEqual(entry.namespace_hash, 0x11111111)
        self.assertEqual(entry.key_hash, 0x22222222)


class RealExtractedRoundTripTests(unittest.TestCase):
    """Lossless round-trip tests against extracted game localization files."""

    EXTRACTED_GAME_LOC = ROOT / "extracted" / "AbioticFactor" / "Content" / "Localization" / "Game"

    def _find_extracted_dir(self) -> Path | None:
        if self.EXTRACTED_GAME_LOC.exists():
            return self.EXTRACTED_GAME_LOC
        # Fallback search in case pak extraction includes or omits leading folder
        for candidate in (ROOT / "extracted").rglob("Game.locmeta"):
            return candidate.parent
        return None

    def test_real_locmeta_roundtrip(self) -> None:
        loc_dir = self._find_extracted_dir()
        if loc_dir is None or not (loc_dir / "Game.locmeta").exists():
            self.skipTest("extracted Game.locmeta not present yet")
        original_bytes = (loc_dir / "Game.locmeta").read_bytes()
        meta = LocMeta.from_bytes(original_bytes)
        rewritten = meta.to_bytes()
        reparsed = LocMeta.from_bytes(rewritten)
        self.assertEqual(reparsed, meta)
        self.assertEqual(rewritten, original_bytes)

    def test_real_en_and_de_locres_roundtrip(self) -> None:
        loc_dir = self._find_extracted_dir()
        if loc_dir is None:
            self.skipTest("extracted localization directory not present yet")
        for culture in ("en", "de"):
            path = loc_dir / culture / "Game.locres"
            if not path.exists():
                self.skipTest(f"{path} not present yet")
            with self.subTest(culture=culture):
                original_bytes = path.read_bytes()
                loc = LocRes.from_bytes(original_bytes)
                self.assertGreater(loc.entry_count, 1000)
                rewritten = loc.to_bytes()
                self.assertEqual(rewritten, original_bytes)
                reparsed = LocRes.from_bytes(rewritten)
                self.assertEqual(reparsed.version, loc.version)
                self.assertEqual(reparsed.namespace_count, loc.namespace_count)
                self.assertEqual(reparsed.entry_count, loc.entry_count)
                for ns_orig, ns_new in zip(loc.namespaces, reparsed.namespaces):
                    self.assertEqual(ns_orig.name, ns_new.name)
                    self.assertEqual(ns_orig.name_hash, ns_new.name_hash)
                    self.assertEqual(len(ns_orig.entries), len(ns_new.entries))
                    for e_orig, e_new in zip(ns_orig.entries, ns_new.entries):
                        self.assertEqual(e_orig, e_new)


if __name__ == "__main__":
    unittest.main()
