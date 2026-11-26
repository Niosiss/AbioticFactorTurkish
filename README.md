# Abiotic Factor — Türkçe Yama (Turkish Localization)

**Abiotic Factor** (Steam AppID: `427410`, Unreal Engine `5.4.4`) için **%100 Türkçe yerelleştirme** modu.

Orijinal **İngilizce** metinlerin üzerine yazmaz; oyunun yerelleştirme sistemine (`Game.locmeta` + `tr/Game.locres`) yerel **`tr` (Türkçe)** dil seçeneği ekler. Oyunu Türkçe veya İngilizce oynamaya dilediğiniz zaman devam edebilirsiniz.

---

## Öne Çıkan Özellikler

- **%100 Kapsam:** `66` ad alanında (namespace) toplam `11.637` satır (`130.723` kelime) eksiksiz Türkçeleştirildi.
- **Tutarlı Bilim-Kurgu Terminolojisi:** GATE tesis terminolojisi, eşyalar, tarifler, etkiler ve mekanikler için `245` kanonik terimlik sözlük (`glossary/glossary_tr.json`).
- **Kusursuz Diyalog & Altyazı Senkronu:** `2.290/2.290` diyalog altyazı zaman damgası (timestamp) birebir korundu.
- **Tam Türkçe Karakter Desteği:** Tüm Türkçe harfler (`ç, ğ, ı, İ, ö, ş, ü`) oyun içinde doğrulandı.
- **Sıfır QA Hatası:** Otomatik kalite kontrol (`qa_check.py --strict`) ile `0` hata; yer tutucular (`{0}`, `{CookedState}` vb.) ve satır sonları eksiksiz korundu.
- **İngilizce Korunur:** İngilizce (`en`) dil paketi bozulmaz; oyun içinden dilediğiniz zaman dil değiştirebilirsiniz.

---

## Doğrulanmış Çeviri Kapsamı

| Dalga (Wave) | İçerik | Dosya (Shard) | Satır | Kelime | Durum |
| :--- | :--- | ---: | ---: | ---: | :---: |
| **Wave 1** (`wave_1_ui_core`) | Ana Menü, Ayarlar, HUD, Etkileşimler, Hatalar, Uyarılar, Eğitimler & Mod Arayüzü | 22 | 1.532 | 8.971 | %100 |
| **Wave 2** (`wave_2_items_craft`) | Eşyalar, Silahlar, Ekipmanlar, Yiyecekler, Yerleştirilebilirler, Üretim & Envanter | 34 | 4.319 | 28.398 | %100 |
| **Wave 3** (`wave_3_systems_world`) | Oynanış Sistemleri, Buff/Debuff, Yetenekler, Özellikler, Görevler, Konumlar, NPC & Sandbox | 24 | 1.803 | 11.759 | %100 |
| **Wave 4** (`wave_4_lore_dialogue`) | Diyaloglar, NPC Konuşmaları, E-Postalar, Kompendiyum & Günlük Kayıtları | 26 | 3.983 | 81.595 | %100 |
| **Toplam** | **66 Ad Alanı (Namespace)** | **106** | **11.637** | **130.723** | **%100** |

---

## 30 Saniyede Kurulum

### Seçenek A: Vortex Mod Manager (Önerilen)

1. Nexus Mods sayfasından **Mod Manager Download (Vortex)** butonuna tıklayın.
2. Vortex içinde modu **Enable (Etkinleştir)** ve **Deploy** yapın.
3. Oyunu başlatın ve **Settings > Accessibility > Language** menüsünden **Türkçe** seçeneğini seçin.

### Seçenek B: Manuel Kurulum

1. [Releases](https://github.com/Niosiss/AbioticFactorTurkish/releases) veya Nexus Mods üzerinden `AbioticFactorTurkish_v1.0.0.zip` arşivini indirin.
2. Steam'de **Abiotic Factor** > sağ tık > **Yönet > Yerel dosyalara göz at** (*Manage > Browse local files*) yolunu izleyin.
3. Arşiv içindeki `AbioticFactor` klasörünü doğrudan oyun ana klasörüne çıkarın. Nihai dosya yolu şu şekilde olmalıdır:
   ```text
   <SteamKütüphanesi>\steamapps\common\AbioticFactor\AbioticFactor\Content\Paks\~mods\AbioticFactorTurkish_P.pak
   ```
   *(Not: `~mods` klasörü yoksa otomatik oluşur veya kendiniz oluşturabilirsiniz.)*
4. Oyunu başlatın: **Settings > Accessibility > Language > Türkçe** seçeneğini seçin.

### Kaldırma (Uninstall)

- **Vortex:** Modu Vortex'ten devre dışı bırakın veya kaldırın.
- **Manuel:** `AbioticFactor\Content\Paks\~mods\AbioticFactorTurkish_P.pak` dosyasını silin. Oyun doğrudan orijinal haline döner.

---

## Co-op / Çok Oyunculu & Anti-Hile (EAC) Güvenliği

- Bu mod **yalnızca istemci taraflı (client-only)** bir `.pak` yerelleştirme dosyasıdır (`~2.13 MB`).
- İçerisinde hiçbir `.exe`, `.dll` veya çalıştırılabilir kod **bulunmaz** (antivirüs yanlış pozitif riski yoktur).
- Yalnızca metin/dil dosyalarını içerdiği için **Co-op / Çok Oyunculu** oturumlarda sunucu veya diğer oyuncuların bu yamayı kurmasına gerek yoktur; Türkçe oynamaya devam ederken İngilizce veya başka dillerdeki arkadaşlarınızla sorunsuz oynayabilirsiniz.

---

## Geliştiriciler / Bakımcılar İçin (Developer & Maintainer Guide)

Bu depo telif hakkı nedeniyle oyunun orijinal `.pak` / `.locres` dosyalarını veya derlenmiş `.pak` / `.zip` çıktılarını içermez; yalnızca açık kaynaklı Python araçları, sözlük (`glossary/glossary_tr.json`) ve çeviri shard'ları (`translations/tr/*.json`) barındırır.

### Gereksinimler

- Python 3.10+
- Yerel Steam kurulumunuzdan çıkarılmış oyun yerelleştirme dosyaları (`extracted/AbioticFactor/Content/Localization/Game/Game.locmeta` ve `en/Game.locres`)
- `tools/repak/repak.exe` (UE 5.4 `.pak` paketleme için)

### Oyun Güncellemesi Sonrası İş Akışı

1. **Yerel Steam Kopyasından Dosya Çıkarma:**
   `AbioticFactor\Content\Paks\pakchunk0-Windows.pak` içerisinden `Game.locmeta` ve `en/Game.locres` dosyalarını `extracted/AbioticFactor/Content/Localization/Game/` altına çıkarın.
2. **Yeni/Değişen Satırları Eşitleme:**
   ```bash
   python scripts/sync_translations.py
   ```
   Bu komut mevcut Türkçe çevirileri koruyarak yeni veya değişen İngilizce satırları `translations/tr/*.json` dosyalarına ve `reports/translation_batches.json` raporuna işler.
3. **Katı Kalite Kontrolü (QA):**
   ```bash
   python scripts/qa_check.py translations/tr/ --strict --glossary glossary/glossary_tr.json --en-locres extracted/AbioticFactor/Content/Localization/Game/en/Game.locres
   ```
4. **Mod `.pak` Dosyasını Derleme:**
   ```bash
   python scripts/build_mod.py --qa --strict
   ```
   Çıktı: `dist/AbioticFactorTurkish_P.pak`
5. **Sürüm Arşivi Oluşturma:**
   ```bash
   python scripts/package_release.py --version 1.0.0
   ```
   Çıktı: `dist/AbioticFactorTurkish_v1.0.0.zip` (`AbioticFactor/Content/Paks/~mods/AbioticFactorTurkish_P.pak` + `KURULUM.txt`) ve `dist/SHA256SUMS.txt`.
6. **Birim Testlerini Çalıştırma:**
   ```bash
   python -m unittest discover -s tests -v
   ```

---

## Katkıda Bulunma & Hata Bildirimi

Çeviri hatası, yazım yanlışı, arayüz taşması veya oyun güncellemesi sonrası çevrilmemiş yeni bir metin fark ederseniz lütfen [GitHub Issues](https://github.com/Niosiss/AbioticFactorTurkish/issues) üzerinden bildirin.

---

## English Summary

**Abiotic Factor — Turkish Translation (Türkçe Yama)** is a 100% Turkish localization mod for **Abiotic Factor** (Steam AppID `427410`, Unreal Engine `5.4.4`).

- **Coverage:** `11,637` entries across `66` namespaces (`130,723` words) — 100% translated with `0` QA errors, `245` canonical glossary terms, and all `2,290/2,290` dialogue subtitle timestamps preserved.
- **Non-destructive:** Adds a native `tr` culture via `Game.locmeta` and `tr/Game.locres` without overwriting English. Select **Türkçe** under **Settings > Accessibility > Language**.
- **Client-only & Co-op Safe:** Pure `.pak` localization file (`~2.13 MB`), no `.exe`/`.dll` binaries. Safe for Co-op/multiplayer even if other players do not install the mod.
- **Install:** Use **Vortex** or extract `AbioticFactor/Content/Paks/~mods/AbioticFactorTurkish_P.pak` into your Steam `AbioticFactor` root directory.
- **Issues & Contributions:** Report translation bugs or post-patch untranslated strings via [GitHub Issues](https://github.com/Niosiss/AbioticFactorTurkish/issues).

---

Lisans: [MIT](LICENSE)
