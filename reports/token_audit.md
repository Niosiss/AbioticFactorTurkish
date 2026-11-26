# Token & Syntax Audit Report (`en/Game.locres`)

- **Source:** `extracted/AbioticFactor/Content/Localization/Game/en/Game.locres`
- **Format:** `.locres` v3 (`OPTIMIZED_CITYHASH64_UTF16`)
- **Scope:** `66` namespaces, `11,637` entries, `130,723` words (`0` empty entries)

---

## 1. Curly-Brace Placeholders (`{...}`)
- **Counts:** `181` entries containing `218` placeholder tokens (`73` unique tokens) across `12` namespaces.
- **UE Plural/Gender Modifiers (`|plural(...)`, `|gender(...)`, etc.):** **`0`** occurrences.
- **Unmatched `{` or `}`:** **`0`** occurrences.
- **Token Categories:**
  - **Positional numeric:** `{0}` (53), `{1}` (27), `{2}` (3) — e.g. `StringTable_Inventory/inventory_weight_armor`: `"Armor Weight: {1} / {2}"`.
  - **Named variables (including spaces):** `{CookedState}` (35), `{objectname}` (6), `{hidden}` (5), `{player}` (5), `{item}` (5), `{cost}` (4), `{itemname}` (3), `{playername}` (2), `{req}` (2), `{rec}` (2), `{actioned}` (2), `{container}` (2), `{liquidtype}` (2), `{object}` (2), `{Station}` (2), `{INGREDIENT}` (2), `{ammo type}` (1), `{bait type}` (1), plus 53 single-occurrence named tokens.
  - **UE formatting/strip directives:** `{rstrip}` (1), `{istrip}` (1) in `StringTable_Inventory/crafting_research_ideatitle` (`"{rstrip}{istrip}IDEA: {item}"`). Verified in `de/Game.locres` as preserved verbatim (`"{rstrip}{istrip}IDEE: {item}"`).
- **Namespace Distribution:** `StringTable_Inventory` (39), `ItemTable_FoodAndGibs` (35), `StringTable_Objects` (32), `StringTable_MenuText` (23), `StringTable_Interactions` (18), `StringTable_HUD` (16), `StringTable_UGC` (6), `DT_SandboxOptions` (5), `DT_Waypoints` (3), `StringTable_Notices` (2), `StringTable_Characters` (1), `StringTable_Errors` (1).
- **QA Rule:** **ERROR** (`--strict` blocker) unless the multiset of `{[^{}]+}` tokens in `target` exactly matches `source`.

---

## 2. Angle-Bracket Markup (`<Tag>`) & Stage Directions
- **UE Rich-Text Tags (`</>`, `<Bold>`, `<img ...>`, etc.):** **`0`** occurrences in `en/Game.locres` (also `0` verified in `de/Game.locres` and `fr/Game.locres`).
- **Prose Stage Direction:** `1` occurrence — `<catching his breath>` in `Dialogue/D5DB8F294486397A89EEBCB1A5035329_F5807AEF00000000`.
  - In official localizations, this is **translated** rather than treated as engine markup (`de`: `(Schnaufen)`, `fr`: `(Reprends sa respiration)`).
- **Plain-Text List Arrows:** `1` entry (`DT_JournalEntries/Dams_Elanor_Note`) uses `> ` at the start of 3 lines (`> Reboot Spillway Computer`, etc.).
- **QA Rule:** **ERROR** (`--strict` blocker) if any true UE rich-text tags (`</>` or `<tag>` / `</tag>` / `<tag attr="val">`, excluding multi-word prose like `<catching his breath>`) differ in multiset between `source` and `target`.

---

## 3. Square-Bracket Markers (`[...]`)
- **Total Tokens:** `2,311` across `en/Game.locres`, with **`0`** unmatched `[` or `]`.
- **Numeric Dialogue Timestamps (Immutable — `2,290` tokens across `631` `Dialogue` entries):**
  - Standard `[N]` / `[N.N]`: `2,288` tokens (e.g. `[1.0]`, `[2.18]`, `[7.00]`, `[15.0]`, `[25]`).
  - Colon variant: `1` token — `[2:18]` in `Dialogue/0CEF6CAA4523170FBE8BB1A298551827_F5807AEF00000000`.
  - Multi-dot variant: `1` token — `[34.7.0]` in `Dialogue/21D6BC4E47F65494FD4F9F9F324107A3_F5807AEF00000000`.
  - Both `[2:18]` and `[34.7.0]` are preserved verbatim in official `de/Game.locres`.
  - Regex `\[\d+(?:[.:]\d+)*\]` matches all `2,290` timestamps with `0` false positives on prose brackets.
- **Translatable Prose Brackets (`21` tokens across `10` unique strings, all outside `Dialogue`):**
  - `[DATA REDACTED]` (6), `[REDACTED]` (6), `[ REDACTED ]` (2), `[ DATA REDACTED ]` (1), `[REDACTION]` (1), `[THEORIZED]` (1), `[the late 1980s]` (1), `[UNTRANSLATEABLE]` (1).
  - Verified translated in official `de/Game.locres` (e.g. `[ZENSIERT]`, `[Theorie]`, `[Ende der 1980er Jahre]`).
- **QA Rule:** **ERROR** (`--strict` blocker) if the multiset of numeric timestamps (`\[\d+(?:[.:]\d+)*\]`) differs between `source` and `target`. Non-numeric prose brackets are **not** locked so translators can localize `[REDACTED]`, `[THEORIZED]`, etc.

---

## 4. Printf Tokens (`%s`, `%d`, `%f`, ...)
- **Count:** **`0`** real printf format specifiers in all `11,637` entries.
- **Note:** `25` occurrences of `%` followed by whitespace and a word (e.g. `"25% faster"`, `"83% sure"`, `"115% durability"`) are literal percentage signs, NOT printf tokens. QA must not treat `% <word>` as printf.

---

## 5. Line Breaks, Escapes & Control Characters
- **CRLF (`\r\n`):** `406` entries (multi-line emails, compendium entries, journal notes, HUD tooltips, and trailing `\r\n` in some `Dialogue` entries).
- **LF-only (`\n`):** `1` entry (`StringTable_Objects/object_bed_fulltitle`: `"{owner}'s\\\n{bedname} ({quality})"` — literal backslash before LF, preserved in `de` and `fr`).
- **Raw Tabs (`\t`) / Literal `\r`, `\t`:** `0` entries.
- **Disallowed Control Characters (`ord < 32` other than `\r`, `\n`, `\t`):** `0` entries.
- **QA Rules:**
  - **ERROR** (`--strict` blocker) for any disallowed control character (`\x00`–`\x1f` except `\r`, `\n`, `\t`, or `\x7f`).
  - **WARNING** for newline style mismatch (`\r\n` vs `\n`-only) or line count mismatch on multi-line entries.

---

## 6. Leading/Trailing Whitespace & Casing
- **Leading Spaces:** `2` entries (`DT_Emails/email_unknown_SubjectLineText`: `'        abe'`, `StringTable_MenuText/chat_notice_characterremoved`: `' has deleted their character.'`). The leading space in `chat_notice_characterremoved` prevents player-name concatenation glitches.
- **Trailing Spaces:** `127` entries (mostly `Dialogue` lines and UI concatenation prefixes like `'You {actioned} {target}. '`).
- **ALL-CAPS Entries:** `579` entries (length >= 3 with uppercase letters, e.g., `ACCESSIBILITY`, `YES`, `OFF`, `BAN`).
- **QA Rules:**
  - **WARNING** on leading or trailing whitespace mismatch (`source` has leading/trailing space and `target` drops it, or vice versa).
  - **WARNING** on Turkish ALL-CAPS ASCII-`I` mistakes (e.g., `ALL-CAPS` source translated into `ALL-CAPS` Turkish containing suspicious ASCII `I` in words where Turkish `İ` is expected, or lowercase `i` inside an ALL-CAPS Turkish word like `AYARLARi`).

---

## 7. Special Non-ASCII Unicode Symbols (`20` unique characters)
- **Typographic Punctuation:** `’` (67), `‘` (12), `…` (9), `–` (2), `“` (2), `”` (2), `—` (1).
- **Technical / Lore Symbols:** `▯` (U+25AF, 6 — glitch/missing-glyph blocks in `email_unknown`), `°` (U+00B0, 4 — degrees), `█` (U+2588, 2 — redaction block), `™` (U+2122, 2 — `Playstation™Network`).
- **Foreign-Language Dialogue/Item Accents:** `é` (18), `â` (4), `à` (3), `ê` (2), `û` (1), `è` (1), `ä` (1), `á` (1), `ï` (1) (mostly French/German lines and `Burned Glowing Gâteau`).
