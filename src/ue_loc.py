"""Zero-dependency Unreal Engine .locmeta and .locres binary codec (Python 3.14+).

Supports:
- .locmeta versions 0 (Initial) and 1 (AddedCompiledCultures)
- .locres versions:
  - 0: Legacy (no magic header, inline strings)
  - 1: Compact (magic + LocalizedStringArray without refcounts)
  - 2: Optimized (magic + hashes + LocalizedStringArray with refcounts)
  - 3: Optimized_CityHash64_UTF16 (magic + CityHash64 hashes + LocalizedStringArray with refcounts)
"""

from __future__ import annotations

import io
import struct
import zlib
from dataclasses import dataclass, field
from enum import IntEnum
from pathlib import Path
from typing import BinaryIO

# Unreal Engine FGuid magic headers (little-endian serialized 4x uint32)
# LocMetaMagic: FGuid(0xA14CEE4F, 0x83554868, 0xBD464C6C, 0x7C50DA70)
LOCMETA_MAGIC = bytes.fromhex("4FEE4CA1684855836C4C46BD70DA507C")
# LocResMagic: FGuid(0x7574140E, 0xFC034A67, 0x9D90154A, 0x1B7F37C3)
LOCRES_MAGIC = bytes.fromhex("0E147475674A03FC4A15909DC3377F1B")

TURKISH_CHARS = frozenset("çğıİöşüÇĞÖŞÜ")


class LocMetaVersion(IntEnum):
    INITIAL = 0
    ADDED_COMPILED_CULTURES = 1


class LocResVersion(IntEnum):
    LEGACY = 0
    COMPACT = 1
    OPTIMIZED = 2
    OPTIMIZED_CITYHASH64_UTF16 = 3


class LocCodecError(ValueError):
    """Raised when a .locmeta or .locres binary payload is malformed or unsupported."""


def is_pure_ascii(text: str) -> bool:
    """Return True if all code points are 7-bit ASCII (< 0x80)."""
    return text.isascii()


def read_fstring(stream: BinaryIO) -> str:
    """Read an Unreal Engine FString from a binary stream.

    Length > 0: ASCII/Latin-1 single-byte characters including trailing null terminator.
    Length < 0: UTF-16LE code units (-Length) including trailing null terminator.
    Length == 0: empty string.
    """
    raw_len = stream.read(4)
    if len(raw_len) < 4:
        raise LocCodecError("Unexpected EOF while reading FString length")
    (length,) = struct.unpack("<i", raw_len)
    if length == 0:
        return ""
    if length > 0:
        data = stream.read(length)
        if len(data) < length:
            raise LocCodecError(
                f"Unexpected EOF reading {length} ANSI bytes for FString"
            )
        if data.endswith(b"\x00"):
            data = data[:-1]
        # Latin-1 preserves any 0x80-0xFF single-byte characters losslessly
        return data.decode("latin-1")

    # Negative length => UTF-16LE code units
    unit_count = -length
    byte_count = unit_count * 2
    data = stream.read(byte_count)
    if len(data) < byte_count:
        raise LocCodecError(
            f"Unexpected EOF reading {byte_count} UTF-16LE bytes for FString"
        )
    if data.endswith(b"\x00\x00"):
        data = data[:-2]
    return data.decode("utf-16-le")


def write_fstring(stream: BinaryIO, text: str, *, force_utf16: bool = False) -> None:
    """Write an Unreal Engine FString to a binary stream.

    Pure 7-bit ASCII strings are written as positive-length ANSI FStrings unless
    force_utf16 is True. Any string containing non-ASCII characters (including
    Turkish characters ç, ğ, ı, İ, ö, ş, ü, Ç, Ğ, Ö, Ş, Ü) is written as
    negative-length UTF-16LE.
    """
    if not text:
        stream.write(struct.pack("<i", 0))
        return

    if not force_utf16 and is_pure_ascii(text):
        encoded = text.encode("ascii") + b"\x00"
        stream.write(struct.pack("<i", len(encoded)))
        stream.write(encoded)
        return

    encoded = text.encode("utf-16-le") + b"\x00\x00"
    unit_count = len(encoded) // 2
    stream.write(struct.pack("<i", -unit_count))
    stream.write(encoded)


def ue_crc32_str(text: str) -> int:
    """Compute standard CRC32 over UTF-8/ASCII bytes (used as fallback hash)."""
    if not text:
        return 0
    return zlib.crc32(text.encode("utf-8")) & 0xFFFFFFFF


@dataclass
class LocMeta:
    """Represents an Unreal Engine Game.locmeta file."""

    version: int = LocMetaVersion.ADDED_COMPILED_CULTURES
    native_culture: str = "en"
    native_locres: str = "en/Game.locres"
    compiled_cultures: list[str] = field(default_factory=list)

    def add_culture(self, culture: str) -> bool:
        """Ensure culture is present in compiled_cultures. Returns True if added."""
        if culture not in self.compiled_cultures:
            self.compiled_cultures.append(culture)
            return True
        return False

    @classmethod
    def from_bytes(cls, data: bytes) -> LocMeta:
        stream = io.BytesIO(data)
        return cls.read(stream)

    @classmethod
    def from_file(cls, path: str | Path) -> LocMeta:
        return cls.from_bytes(Path(path).read_bytes())

    @classmethod
    def read(cls, stream: BinaryIO) -> LocMeta:
        magic = stream.read(16)
        if magic != LOCMETA_MAGIC:
            raise LocCodecError(
                f"Invalid .locmeta magic: {magic.hex()} (expected {LOCMETA_MAGIC.hex()})"
            )
        ver_bytes = stream.read(1)
        if len(ver_bytes) < 1:
            raise LocCodecError("Unexpected EOF reading .locmeta version")
        version = ver_bytes[0]
        if version not in (
            LocMetaVersion.INITIAL,
            LocMetaVersion.ADDED_COMPILED_CULTURES,
        ):
            raise LocCodecError(f"Unsupported .locmeta version: {version}")

        native_culture = read_fstring(stream)
        native_locres = read_fstring(stream)
        compiled_cultures: list[str] = []
        if version >= LocMetaVersion.ADDED_COMPILED_CULTURES:
            raw_count = stream.read(4)
            if len(raw_count) < 4:
                raise LocCodecError("Unexpected EOF reading compiled_cultures count")
            (count,) = struct.unpack("<i", raw_count)
            if count < 0:
                raise LocCodecError(f"Invalid negative compiled_cultures count: {count}")
            compiled_cultures = [read_fstring(stream) for _ in range(count)]

        return cls(
            version=version,
            native_culture=native_culture,
            native_locres=native_locres,
            compiled_cultures=compiled_cultures,
        )

    def to_bytes(self) -> bytes:
        stream = io.BytesIO()
        self.write(stream)
        return stream.getvalue()

    def write(self, stream: BinaryIO) -> None:
        if self.version not in (
            LocMetaVersion.INITIAL,
            LocMetaVersion.ADDED_COMPILED_CULTURES,
        ):
            raise LocCodecError(f"Unsupported .locmeta version: {self.version}")
        stream.write(LOCMETA_MAGIC)
        stream.write(struct.pack("<B", self.version))
        write_fstring(stream, self.native_culture)
        write_fstring(stream, self.native_locres)
        if self.version >= LocMetaVersion.ADDED_COMPILED_CULTURES:
            stream.write(struct.pack("<i", len(self.compiled_cultures)))
            for culture in self.compiled_cultures:
                write_fstring(stream, culture)

    def save(self, path: str | Path) -> None:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(self.to_bytes())


@dataclass
class LocResEntry:
    """Single localized text entry inside a namespace."""

    namespace: str
    key: str
    source_string_hash: int
    localized_string: str
    namespace_hash: int | None = None
    key_hash: int | None = None


@dataclass
class LocResNamespace:
    """Namespace container preserving entry order."""

    name: str
    name_hash: int | None = None
    entries: list[LocResEntry] = field(default_factory=list)


@dataclass
class LocRes:
    """Represents an Unreal Engine Game.locres localization resource."""

    version: int = LocResVersion.OPTIMIZED_CITYHASH64_UTF16
    namespaces: list[LocResNamespace] = field(default_factory=list)
    _index: dict[tuple[str, str], LocResEntry] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )
    _ns_map: dict[str, LocResNamespace] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        self.rebuild_index()

    def rebuild_index(self) -> None:
        """Rebuild fast (namespace, key) lookup tables."""
        self._index.clear()
        self._ns_map.clear()
        for ns in self.namespaces:
            self._ns_map[ns.name] = ns
            for entry in ns.entries:
                self._index[(ns.name, entry.key)] = entry

    def get(self, namespace: str, key: str) -> LocResEntry | None:
        """Look up an entry by (namespace, key)."""
        return self._index.get((namespace, key))

    def set_translation(self, namespace: str, key: str, new_text: str) -> bool:
        """Update localized_string for an existing (namespace, key).

        Returns True if found and updated, False if key does not exist.
        Preserves source_string_hash and namespace/key hashes.
        """
        entry = self._index.get((namespace, key))
        if entry is None:
            return False
        entry.localized_string = new_text
        return True

    def add_entry(self, entry: LocResEntry) -> None:
        """Add or replace an entry in the resource."""
        ns = self._ns_map.get(entry.namespace)
        if ns is None:
            ns = LocResNamespace(name=entry.namespace, name_hash=entry.namespace_hash)
            self.namespaces.append(ns)
            self._ns_map[entry.namespace] = ns
        existing = self._index.get((entry.namespace, entry.key))
        if existing is not None:
            existing.source_string_hash = entry.source_string_hash
            existing.localized_string = entry.localized_string
            if entry.namespace_hash is not None:
                existing.namespace_hash = entry.namespace_hash
            if entry.key_hash is not None:
                existing.key_hash = entry.key_hash
            return
        ns.entries.append(entry)
        self._index[(entry.namespace, entry.key)] = entry

    def iter_entries(self):
        """Yield all LocResEntry items in file order."""
        for ns in self.namespaces:
            yield from ns.entries

    @property
    def entry_count(self) -> int:
        return sum(len(ns.entries) for ns in self.namespaces)

    @property
    def namespace_count(self) -> int:
        return len(self.namespaces)

    @classmethod
    def from_bytes(cls, data: bytes) -> LocRes:
        return cls.read(io.BytesIO(data))

    @classmethod
    def from_file(cls, path: str | Path) -> LocRes:
        return cls.from_bytes(Path(path).read_bytes())

    @classmethod
    def read(cls, stream: BinaryIO) -> LocRes:
        start_pos = stream.tell()
        magic = stream.read(16)
        if magic != LOCRES_MAGIC:
            # Legacy v0 format has no magic header; rewind and parse directly.
            stream.seek(start_pos)
            return cls._read_legacy(stream)

        ver_byte = stream.read(1)
        if len(ver_byte) < 1:
            raise LocCodecError("Unexpected EOF reading .locres version")
        version = ver_byte[0]
        if version not in (
            LocResVersion.COMPACT,
            LocResVersion.OPTIMIZED,
            LocResVersion.OPTIMIZED_CITYHASH64_UTF16,
        ):
            raise LocCodecError(f"Unsupported .locres version: {version}")

        raw_offset = stream.read(8)
        if len(raw_offset) < 8:
            raise LocCodecError("Unexpected EOF reading LocalizedStringArrayOffset")
        (string_array_offset,) = struct.unpack("<q", raw_offset)

        localized_strings: list[str] = []
        if string_array_offset != -1:
            saved_pos = stream.tell()
            stream.seek(string_array_offset)
            raw_str_count = stream.read(4)
            if len(raw_str_count) < 4:
                raise LocCodecError("Unexpected EOF reading LocalizedStringArray count")
            (str_count,) = struct.unpack("<I", raw_str_count)
            for _ in range(str_count):
                s = read_fstring(stream)
                if version >= LocResVersion.OPTIMIZED:
                    raw_ref = stream.read(4)
                    if len(raw_ref) < 4:
                        raise LocCodecError("Unexpected EOF reading string RefCount")
                localized_strings.append(s)
            stream.seek(saved_pos)

        if version >= LocResVersion.OPTIMIZED:
            raw_entries = stream.read(4)
            if len(raw_entries) < 4:
                raise LocCodecError("Unexpected EOF reading EntriesCount")
            (_entries_count,) = struct.unpack("<I", raw_entries)

        raw_ns_count = stream.read(4)
        if len(raw_ns_count) < 4:
            raise LocCodecError("Unexpected EOF reading NamespaceCount")
        (ns_count,) = struct.unpack("<I", raw_ns_count)

        namespaces: list[LocResNamespace] = []
        for _ in range(ns_count):
            ns_hash: int | None = None
            if version >= LocResVersion.OPTIMIZED:
                raw_ns_hash = stream.read(4)
                if len(raw_ns_hash) < 4:
                    raise LocCodecError("Unexpected EOF reading NamespaceHash")
                (ns_hash,) = struct.unpack("<I", raw_ns_hash)
            ns_name = read_fstring(stream)

            raw_key_count = stream.read(4)
            if len(raw_key_count) < 4:
                raise LocCodecError("Unexpected EOF reading KeyCount")
            (key_count,) = struct.unpack("<I", raw_key_count)

            entries: list[LocResEntry] = []
            for _ in range(key_count):
                key_hash: int | None = None
                if version >= LocResVersion.OPTIMIZED:
                    raw_key_hash = stream.read(4)
                    if len(raw_key_hash) < 4:
                        raise LocCodecError("Unexpected EOF reading KeyHash")
                    (key_hash,) = struct.unpack("<I", raw_key_hash)
                key_name = read_fstring(stream)

                raw_src_hash = stream.read(8)
                if len(raw_src_hash) < 8:
                    raise LocCodecError(
                        "Unexpected EOF reading SourceStringHash and StringIndex"
                    )
                src_hash, str_idx = struct.unpack("<Ii", raw_src_hash)
                if str_idx < 0 or str_idx >= len(localized_strings):
                    raise LocCodecError(
                        f"LocalizedStringIndex {str_idx} out of range (len={len(localized_strings)})"
                    )
                entries.append(
                    LocResEntry(
                        namespace=ns_name,
                        key=key_name,
                        source_string_hash=src_hash,
                        localized_string=localized_strings[str_idx],
                        namespace_hash=ns_hash,
                        key_hash=key_hash,
                    )
                )
            namespaces.append(
                LocResNamespace(name=ns_name, name_hash=ns_hash, entries=entries)
            )

        return cls(version=version, namespaces=namespaces)

    @classmethod
    def _read_legacy(cls, stream: BinaryIO) -> LocRes:
        raw_ns_count = stream.read(4)
        if len(raw_ns_count) < 4:
            raise LocCodecError("Unexpected EOF reading Legacy NamespaceCount")
        (ns_count,) = struct.unpack("<I", raw_ns_count)

        namespaces: list[LocResNamespace] = []
        for _ in range(ns_count):
            ns_name = read_fstring(stream)
            raw_key_count = stream.read(4)
            if len(raw_key_count) < 4:
                raise LocCodecError("Unexpected EOF reading Legacy KeyCount")
            (key_count,) = struct.unpack("<I", raw_key_count)
            entries: list[LocResEntry] = []
            for _ in range(key_count):
                key_name = read_fstring(stream)
                raw_src_hash = stream.read(4)
                if len(raw_src_hash) < 4:
                    raise LocCodecError("Unexpected EOF reading Legacy SourceStringHash")
                (src_hash,) = struct.unpack("<I", raw_src_hash)
                loc_str = read_fstring(stream)
                entries.append(
                    LocResEntry(
                        namespace=ns_name,
                        key=key_name,
                        source_string_hash=src_hash,
                        localized_string=loc_str,
                    )
                )
            namespaces.append(LocResNamespace(name=ns_name, entries=entries))
        return cls(version=LocResVersion.LEGACY, namespaces=namespaces)

    def to_bytes(self) -> bytes:
        stream = io.BytesIO()
        self.write(stream)
        return stream.getvalue()

    def write(self, stream: BinaryIO) -> None:
        if self.version == LocResVersion.LEGACY:
            self._write_legacy(stream)
            return

        if self.version not in (
            LocResVersion.COMPACT,
            LocResVersion.OPTIMIZED,
            LocResVersion.OPTIMIZED_CITYHASH64_UTF16,
        ):
            raise LocCodecError(f"Unsupported .locres version: {self.version}")

        stream.write(LOCRES_MAGIC)
        stream.write(struct.pack("<B", self.version))

        offset_pos = stream.tell()
        stream.write(struct.pack("<q", -1))  # Placeholder for LocalizedStringArrayOffset

        # Build deduplicated string table with refcounts
        string_to_idx: dict[str, int] = {}
        string_table: list[str] = []
        ref_counts: list[int] = []

        total_entries = 0
        for ns in self.namespaces:
            for entry in ns.entries:
                total_entries += 1
                s = entry.localized_string
                idx = string_to_idx.get(s)
                if idx is None:
                    idx = len(string_table)
                    string_to_idx[s] = idx
                    string_table.append(s)
                    ref_counts.append(1)
                else:
                    ref_counts[idx] += 1

        if self.version >= LocResVersion.OPTIMIZED:
            stream.write(struct.pack("<I", total_entries))

        stream.write(struct.pack("<I", len(self.namespaces)))

        for ns in self.namespaces:
            if self.version >= LocResVersion.OPTIMIZED:
                ns_hash = (
                    ns.name_hash
                    if ns.name_hash is not None
                    else ue_crc32_str(ns.name)
                )
                stream.write(struct.pack("<I", ns_hash & 0xFFFFFFFF))
            write_fstring(stream, ns.name)
            stream.write(struct.pack("<I", len(ns.entries)))

            for entry in ns.entries:
                if self.version >= LocResVersion.OPTIMIZED:
                    k_hash = (
                        entry.key_hash
                        if entry.key_hash is not None
                        else ue_crc32_str(entry.key)
                    )
                    stream.write(struct.pack("<I", k_hash & 0xFFFFFFFF))
                write_fstring(stream, entry.key)
                str_idx = string_to_idx[entry.localized_string]
                stream.write(
                    struct.pack("<Ii", entry.source_string_hash & 0xFFFFFFFF, str_idx)
                )

        # Write LocalizedStringArray at current offset and patch header
        string_array_offset = stream.tell()
        stream.write(struct.pack("<I", len(string_table)))
        for idx, s in enumerate(string_table):
            write_fstring(stream, s)
            if self.version >= LocResVersion.OPTIMIZED:
                stream.write(struct.pack("<i", ref_counts[idx]))

        end_pos = stream.tell()
        stream.seek(offset_pos)
        stream.write(struct.pack("<q", string_array_offset))
        stream.seek(end_pos)

    def _write_legacy(self, stream: BinaryIO) -> None:
        stream.write(struct.pack("<I", len(self.namespaces)))
        for ns in self.namespaces:
            write_fstring(stream, ns.name)
            stream.write(struct.pack("<I", len(ns.entries)))
            for entry in ns.entries:
                write_fstring(stream, entry.key)
                stream.write(struct.pack("<I", entry.source_string_hash & 0xFFFFFFFF))
                write_fstring(stream, entry.localized_string)

    def save(self, path: str | Path) -> None:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(self.to_bytes())
