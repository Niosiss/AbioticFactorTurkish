"""Export and update-safely sync UE Game.locres into sharded JSON translation files.

Also emits reports/translation_batches.json grouping all shards into 4 Phase 3
translation waves.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ue_loc import LocRes, LocResEntry  # noqa: E402

SCHEMA_VERSION = 1
TAG_RE = re.compile(r"<[^>\r\n]+>")

SINGLE_FILE_MAX_ENTRIES = 250
SINGLE_FILE_MAX_WORDS = 4500
CHUNK_MAX_ENTRIES = 200
CHUNK_MAX_WORDS = 4000

DEFAULT_EN_LOCRES = (
    ROOT / "extracted" / "AbioticFactor" / "Content" / "Localization" / "Game" / "en" / "Game.locres"
)
DEFAULT_TRANSLATIONS_DIR = ROOT / "translations" / "tr"
DEFAULT_BATCHES_OUT = ROOT / "reports" / "translation_batches.json"

WAVE_DEFINITIONS: list[tuple[str, str, set[str]]] = [
    (
        "wave_1_ui_core",
        "Main Menu, Settings, HUD, Interactions, Errors, Notices, Tutorials & Mod UI",
        {
            "StringTable_MenuText",
            "StringTable_Settings",
            "StringTable_HUD",
            "StringTable_Interactions",
            "StringTable_Errors",
            "StringTable_Notices",
            "StringTable_UGC",
            "ST_ModioStaticLocData",
            "DT_AccessibilitySettings",
            "DT_AudioSettings",
            "DT_ControlSettings",
            "DT_GameplaySettings",
            "DT_VideoSettings",
            "DT_KeybindSettings",
            "DT_UIKeybindActions",
            "DT_UIPopups",
            "DT_ErrorMessages",
            "DT_MainMenuBackground",
            "DT_TutorialHints",
            "DT_TutorialPanelKeybindTips",
            "DT_TutorialPanelTips",
        },
    ),
    (
        "wave_2_items_craft",
        "Items, Weapons, Gear, Food, Deployables, Craftables, Bench Upgrades & Inventory",
        {
            "ItemTable_Craftables",
            "ItemTable_Deployables",
            "ItemTable_Deployables_CraftingBenches",
            "ItemTable_Deployables_Small",
            "ItemTable_FoodAndGibs",
            "ItemTable_Gear",
            "ItemTable_Pets",
            "ItemTable_Pickups",
            "ItemTable_Plants",
            "ItemTable_RecipeSubstitutes",
            "ItemTable_Weapons",
            "StringTable_Inventory",
            "StringTable_Objects",
            "StringTable_Materials",
            "DT_BenchUpgrades",
            "DT_ItemActions",
            "DT_ItemResearchFrames",
            "DT_ItemUseFlags",
            "DT_WeaponCoatings",
        },
    ),
    (
        "wave_3_systems_world",
        "Gameplay Systems, Buffs/Debuffs, Skills, Traits, Quests, Locations, NPCs & Sandbox",
        {
            "DT_BuffsDebuffs",
            "DT_SkillPerks",
            "StringTable_Skills",
            "DT_Traits",
            "StringTable_Traits",
            "DT_PhDs",
            "DT_Quests",
            "DT_QuestLines",
            "StringTable_Locations",
            "StringTable_Characters",
            "DT_NPCList",
            "DT_SandboxOptions",
            "DT_Assaults",
            "DT_WeatherEvents",
            "DT_Plants",
            "DT_Emotes",
            "DT_ArmorStandPose",
            "DT_HolsterStates",
            "DT_TeleporterTags",
            "DT_TextureVariants",
            "DT_Waypoints",
        },
    ),
    (
        "wave_4_lore_dialogue",
        "Dialogue, NPC Conversations, E-Mails, Compendium & Journal Entries",
        {
            "Dialogue",
            "DT_NPC_Conversations",
            "DT_Emails",
            "DT_Compendium",
            "DT_JournalEntries",
        },
    ),
]


def count_words(text: str) -> int:
    """Count human words in a localized string (ignoring inline <...> tags)."""
    return len(TAG_RE.sub(" ", text).split())


def safe_namespace_stem(namespace: str) -> str:
    """Convert a UE namespace name to a safe filesystem stem."""
    if not namespace:
        return "_root"
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", namespace).strip("_")
    return cleaned or "_root"


def classify_wave(namespace: str) -> str:
    """Return the Phase 3 wave ID for a namespace."""
    for wave_id, _desc, namespaces in WAVE_DEFINITIONS:
        if namespace in namespaces:
            return wave_id
    return "wave_3_systems_world"


def format_hash(value: int) -> str:
    return f"0x{value & 0xFFFFFFFF:08X}"


def is_shard_file(path: Path) -> bool:
    """Return True if path is a translation shard JSON (excludes _orphaned.json etc.)."""
    if path.suffix.lower() != ".json":
        return False
    if path.name == "_orphaned.json":
        return False
    if path.name.startswith("_") and path.name != "_root.json":
        return False
    return True


def load_existing_translations(
    translations_dir: Path,
) -> tuple[dict[tuple[str, str], dict[str, Any]], list[dict[str, Any]]]:
    """Load existing shard entries indexed by (namespace, key) and prior orphans."""
    existing: dict[tuple[str, str], dict[str, Any]] = {}
    prior_orphans: list[dict[str, Any]] = []

    if not translations_dir.exists():
        return existing, prior_orphans

    for json_path in sorted(translations_dir.glob("*.json")):
        if json_path.name == "_orphaned.json":
            payload = json.loads(json_path.read_text(encoding="utf-8"))
            prior_orphans = payload.get("entries", [])
            continue
        if not is_shard_file(json_path):
            continue
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        for item in payload.get("entries", []):
            key = (item["namespace"], item["key"])
            existing[key] = item

    return existing, prior_orphans


def shard_namespace_entries(
    namespace: str, entries: list[dict[str, Any]]
) -> list[tuple[str, int | None, list[dict[str, Any]], int]]:
    """Split a namespace's entries into deterministic shards.

    Returns list of (file_id, part_num_or_none, chunk_entries, chunk_words).
    """
    stem = safe_namespace_stem(namespace)
    entry_words = [count_words(e["source"]) for e in entries]
    total_words = sum(entry_words)

    if len(entries) <= SINGLE_FILE_MAX_ENTRIES and total_words <= SINGLE_FILE_MAX_WORDS:
        return [(stem, None, entries, total_words)]

    chunks: list[tuple[list[dict[str, Any]], int]] = []
    cur_entries: list[dict[str, Any]] = []
    cur_words = 0

    for item, w in zip(entries, entry_words):
        if cur_entries and (
            len(cur_entries) >= CHUNK_MAX_ENTRIES or cur_words + w > CHUNK_MAX_WORDS
        ):
            chunks.append((cur_entries, cur_words))
            cur_entries = []
            cur_words = 0
        cur_entries.append(item)
        cur_words += w

    if cur_entries:
        chunks.append((cur_entries, cur_words))

    result: list[tuple[str, int | None, list[dict[str, Any]], int]] = []
    for idx, (chunk, c_words) in enumerate(chunks, start=1):
        file_id = f"{stem}__part{idx:02d}"
        result.append((file_id, idx, chunk, c_words))
    return result


def sync_entry(
    loc_entry: LocResEntry, prev_item: dict[str, Any] | None
) -> dict[str, Any]:
    """Merge a LocResEntry with its previous translation record if present."""
    new_hash = format_hash(loc_entry.source_string_hash)
    new_source = loc_entry.localized_string

    if prev_item is None:
        return {
            "namespace": loc_entry.namespace,
            "key": loc_entry.key,
            "source_hash": new_hash,
            "source": new_source,
            "target": "",
            "status": "untranslated",
        }

    prev_source = prev_item.get("source", "")
    prev_hash = prev_item.get("source_hash", "")
    prev_target = prev_item.get("target", "")
    prev_status = prev_item.get("status", "untranslated")

    if prev_source == new_source and prev_hash == new_hash:
        merged: dict[str, Any] = {
            "namespace": loc_entry.namespace,
            "key": loc_entry.key,
            "source_hash": new_hash,
            "source": new_source,
            "target": prev_target,
            "status": prev_status,
        }
        if "prev_source" in prev_item:
            merged["prev_source"] = prev_item["prev_source"]
        if "prev_target" in prev_item:
            merged["prev_target"] = prev_item["prev_target"]
        return merged

    # Source text or hash changed
    if prev_target or prev_status != "untranslated":
        return {
            "namespace": loc_entry.namespace,
            "key": loc_entry.key,
            "source_hash": new_hash,
            "source": new_source,
            "target": prev_target,
            "status": "needs_update",
            "prev_source": prev_item.get("prev_source", prev_source),
            "prev_target": prev_item.get("prev_target", prev_target),
        }

    return {
        "namespace": loc_entry.namespace,
        "key": loc_entry.key,
        "source_hash": new_hash,
        "source": new_source,
        "target": "",
        "status": "untranslated",
    }


def sync_translations(
    en_locres_path: Path = DEFAULT_EN_LOCRES,
    translations_dir: Path = DEFAULT_TRANSLATIONS_DIR,
    batches_out: Path | None = DEFAULT_BATCHES_OUT,
) -> dict[str, Any]:
    """Sync extracted en/Game.locres into sharded JSON files under translations_dir."""
    locres = LocRes.from_file(en_locres_path)
    existing_map, prior_orphans = load_existing_translations(translations_dir)

    seen_keys: set[tuple[str, str]] = set()
    shards_to_write: list[tuple[str, str, int | None, list[dict[str, Any]], int]] = []
    stats = {
        "total_namespaces": locres.namespace_count,
        "total_entries": 0,
        "total_words": 0,
        "preserved": 0,
        "new_untranslated": 0,
        "needs_update": 0,
        "orphaned_added": 0,
        "shard_count": 0,
    }

    for ns in locres.namespaces:
        synced_entries: list[dict[str, Any]] = []
        for entry in ns.entries:
            k = (ns.name, entry.key)
            if k in seen_keys:
                raise ValueError(f"Duplicate key in locres: {k}")
            seen_keys.add(k)
            prev_item = existing_map.get(k)
            merged = sync_entry(entry, prev_item)
            synced_entries.append(merged)

            stats["total_entries"] += 1
            stats["total_words"] += count_words(merged["source"])
            if prev_item is None:
                stats["new_untranslated"] += 1
            elif merged["status"] == "needs_update" and (
                prev_item.get("source") != merged["source"]
                or prev_item.get("source_hash") != merged["source_hash"]
            ):
                stats["needs_update"] += 1
            else:
                stats["preserved"] += 1

        for file_id, part_num, chunk, c_words in shard_namespace_entries(
            ns.name, synced_entries
        ):
            shards_to_write.append((file_id, ns.name, part_num, chunk, c_words))

    # Archive removed translated entries to _orphaned.json
    orphan_index: dict[tuple[str, str], dict[str, Any]] = {
        (o["namespace"], o["key"]): o
        for o in prior_orphans
        if (o["namespace"], o["key"]) not in seen_keys
    }
    for k, prev_item in existing_map.items():
        if k not in seen_keys:
            if prev_item.get("target") or prev_item.get("status", "untranslated") != "untranslated":
                orphan_index[k] = prev_item
                stats["orphaned_added"] += 1

    translations_dir.mkdir(parents=True, exist_ok=True)
    # Remove old shard files cleanly before writing updated shard partitioning
    for old_json in translations_dir.glob("*.json"):
        if is_shard_file(old_json):
            old_json.unlink()

    waves_payload: dict[str, dict[str, Any]] = {
        wave_id: {
            "description": desc,
            "shard_count": 0,
            "entry_count": 0,
            "word_count": 0,
            "shards": [],
        }
        for wave_id, desc, _ns_set in WAVE_DEFINITIONS
    }

    for file_id, ns_name, part_num, chunk, c_words in shards_to_write:
        shard_path = translations_dir / f"{file_id}.json"
        payload = {
            "schema_version": SCHEMA_VERSION,
            "file_id": file_id,
            "namespace": ns_name,
            "part": part_num,
            "entries": chunk,
        }
        shard_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        stats["shard_count"] += 1

        wave_id = classify_wave(ns_name)
        wave = waves_payload[wave_id]
        wave["shard_count"] += 1
        wave["entry_count"] += len(chunk)
        wave["word_count"] += c_words
        try:
            rel_path = shard_path.relative_to(ROOT).as_posix()
        except ValueError:
            rel_path = shard_path.as_posix()
        wave["shards"].append(
            {
                "file_id": file_id,
                "path": rel_path,
                "namespace": ns_name,
                "part": part_num,
                "entry_count": len(chunk),
                "word_count": c_words,
            }
        )

    orphan_path = translations_dir / "_orphaned.json"
    if orphan_index:
        orphan_list = sorted(
            orphan_index.values(), key=lambda x: (x["namespace"], x["key"])
        )
        orphan_path.write_text(
            json.dumps(
                {"schema_version": SCHEMA_VERSION, "entries": orphan_list},
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
    elif orphan_path.exists():
        orphan_path.unlink()

    if batches_out is not None:
        batches_out.parent.mkdir(parents=True, exist_ok=True)
        manifest = {
            "schema_version": SCHEMA_VERSION,
            "total_shards": stats["shard_count"],
            "total_entries": stats["total_entries"],
            "total_words": stats["total_words"],
            "waves": waves_payload,
        }
        batches_out.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export/sync en/Game.locres into sharded JSON files under translations/tr/"
    )
    parser.add_argument(
        "--en-locres",
        type=Path,
        default=DEFAULT_EN_LOCRES,
        help=f"Source English Game.locres (default: {DEFAULT_EN_LOCRES})",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_TRANSLATIONS_DIR,
        help=f"Output translation shard directory (default: {DEFAULT_TRANSLATIONS_DIR})",
    )
    parser.add_argument(
        "--batches-out",
        type=Path,
        default=DEFAULT_BATCHES_OUT,
        help=f"Output wave/batch manifest JSON (default: {DEFAULT_BATCHES_OUT})",
    )
    args = parser.parse_args(argv)

    stats = sync_translations(
        en_locres_path=args.en_locres,
        translations_dir=args.out_dir,
        batches_out=args.batches_out,
    )
    print(
        f"Synced {stats['total_entries']:,} entries ({stats['total_words']:,} words) "
        f"across {stats['total_namespaces']} namespaces into {stats['shard_count']} shard(s)."
    )
    print(
        f"  new={stats['new_untranslated']:,}, preserved={stats['preserved']:,}, "
        f"needs_update={stats['needs_update']:,}, orphaned_added={stats['orphaned_added']:,}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
