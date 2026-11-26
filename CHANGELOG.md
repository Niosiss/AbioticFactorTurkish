# Changelog

Bu projedeki tüm önemli değişiklikler bu dosyada belgelenir.
Format [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) standardını izler.

## [1.0.0] - 2026-11-26

### Added
- **%100 Türkçe Yerelleştirme (`tr`):** `66` ad alanında toplam `11.637` satır (`130.723` kelime) 4 dalga halinde eksiksiz Türkçeleştirildi:
  - Wave 1 (`wave_1_ui_core`): 22 dosya, 1.532 satır, 8.971 kelime (Ana Menü, Ayarlar, HUD, Etkileşimler, Hatalar, Uyarılar, Eğitimler, Mod Arayüzü)
  - Wave 2 (`wave_2_items_craft`): 34 dosya, 4.319 satır, 28.398 kelime (Eşyalar, Silahlar, Ekipmanlar, Yiyecekler, Yerleştirilebilirler, Üretim, Envanter)
  - Wave 3 (`wave_3_systems_world`): 24 dosya, 1.803 satır, 11.759 kelime (Sistemler, Buff/Debuff, Yetenekler, Özellikler, Görevler, Konumlar, NPC, Sandbox)
  - Wave 4 (`wave_4_lore_dialogue`): 26 dosya, 3.983 satır, 81.595 kelime (Diyaloglar, NPC Konuşmaları, E-Postalar, Kompendiyum, Günlük Kayıtları)
- **Yerel `tr` Kültür Desteği:** `Game.locmeta` ve `tr/Game.locres` ile İngilizce metinleri ezmeden **Settings > Accessibility > Language > Türkçe** seçeneği eklendi.
- **Kanonik Terminoloji Sözlüğü:** GATE tesis terimleri ve oyun mekanikleri için `245` terimlik `glossary/glossary_tr.json` oluşturuldu.
- **Zaman Damgası & Biçim Koruması:** `2.290/2.290` diyalog altyazı zaman damgası, tüm `{Placeholder}` yer tutucuları ve `\r\n` satır sonları birebir korundu.
- **Oyun İçi Doğrulama:** Tüm Türkçe karakterlerin (`ç, ğ, ı, İ, ö, ş, ü`) Unreal Engine `5.4.4` arayüzünde doğru görüntülendiği doğrulandı.
- **Sürüm Paketi & Araçlar:** `scripts/sync_translations.py`, `scripts/qa_check.py`, `scripts/build_mod.py` ve `scripts/package_release.py` ile `dist/AbioticFactorTurkish_v1.0.0.zip` (`AbioticFactorTurkish_P.pak` + `KURULUM.txt`) ve `dist/SHA256SUMS.txt` üretildi.
