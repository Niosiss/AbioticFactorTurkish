# Abiotic Factor Turkish QA Report

- **Status:** PASS
- **Files Checked:** 106
- **Entries Checked:** 11,637
- **Translated/Reviewed/Locked Checked:** 11,637
- **Glossary Terms Loaded:** 245
- **Errors:** 0
- **Warnings:** 14

## Rule Breakdown

| Rule | Count |
| --- | ---: |
| `glossary_drift` | 10 |
| `turkish_casing` | 1 |
| `ui_length_overflow` | 1 |
| `untranslated_target` | 2 |

## Warnings (14)

- **`glossary_drift`** `Dialogue/8E0BD41342D77B291A312B8134C68FA1_1FF8065E00000000` (Dialogue__part05.json): Glossary term 'GATE' -> 'GATE' not found in target
- **`glossary_drift`** `Dialogue/CAAC30784BFDF212298CAE83078741B6_09B430A600000000` (Dialogue__part07.json): Glossary term 'Flathill' -> 'Flathill' not found in target
- **`glossary_drift`** `Dialogue/83C6395C41D1501FF2576B92027AB670_7E44BA3100000000` (Dialogue__part08.json): Glossary term 'Power Services' -> 'Güç Hizmetleri' not found in target
- **`glossary_drift`** `Dialogue/9D0A31F149E4D84F8B539A87EF6ADCD0_96C2A83A00000000` (Dialogue__part08.json): Glossary term 'GATE' -> 'GATE' not found in target
- **`untranslated_target`** `DT_Compendium/Signal_Title` (DT_Compendium__part01.json): Target is identical to English source (len=26) while status='translated'
- **`glossary_drift`** `DT_Compendium/VolatilePeccary_Sections_Index0_SectionText` (DT_Compendium__part02.json): Glossary term 'The Order' -> 'Düzen' not found in target
- **`untranslated_target`** `DT_Emails/email_OrderLodestone_01_EmailSections_Index2_EmailText` (DT_Emails__part01.json): Target is identical to English source (len=34) while status='translated'
- **`glossary_drift`** `DT_Emails/email_EndBioData_EmailSections_Index1_EmailText` (DT_Emails__part02.json): Glossary term 'Albatross' -> 'Albatross' not found in target
- **`glossary_drift`** `DT_Emails/Email_MF_Entertainment_EmailSections_Index2_EmailText` (DT_Emails__part03.json): Glossary term 'GATE' -> 'GATE' not found in target
- **`glossary_drift`** `DT_Quests/tutorial_elevator_QuestDescription` (DT_Quests.json): Glossary term 'GATE' -> 'GATE' not found in target
- **`glossary_drift`** `ItemTable_Deployables/cubicle_gate_ItemName` (ItemTable_Deployables__part02.json): Glossary term 'GATE' -> 'GATE' not found in target
- **`glossary_drift`** `ItemTable_Deployables/cubicle_gate_half_ItemName` (ItemTable_Deployables__part02.json): Glossary term 'GATE' -> 'GATE' not found in target
- **`turkish_casing`** `StringTable_HUD/hud_medical_noitems` (StringTable_HUD.json): ALL-CAPS Turkish word 'TIBBİ' mixes front vowels with ASCII 'I' (possible missing 'İ')
- **`ui_length_overflow`** `StringTable_Settings/category_hotbar` (StringTable_Settings.json): UI string expanded 2.33x (6 -> 14 chars)

