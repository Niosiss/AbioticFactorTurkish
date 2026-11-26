# Abiotic Factor — Türkçe Yerelleştirme Stil Rehberi (Faz 3)

Bu rehber, **Abiotic Factor** Türkçe yerelleştirme projesinin (11.637 metin girdisi, 130.723 kelime) tüm çeviri ve inceleme aşamalarında ton, terim ve teknik biçim tutarlılığını sağlamak için hazırlanmıştır. Kanonik terim listesi için [glossary_tr.json](file:///c:/Projeler/AbioticFactorTurkish/glossary/glossary_tr.json) dosyasını esas alın.

---

## 1. Oyunun Tonu ve Ses Kayıtları (Voice & Register)

Abiotic Factor, **1990'lar Half-Life esintili bilimsel hayatta kalma ve kara mizah** atmosferine sahiptir. Çeviri yaparken metnin hangi bağlamdan geldiğine göre şu dört ses tonunu net biçimde ayırın:

1. **GATE Resmî Kurum Dili (`DT_Compendium`, anonslar, `StringTable_Notices`)**
   - **Ton:** Soğukkanlı, klinik, bürokratik ama durumun absürtlüğüyle kontrast oluşturan ciddi bir bilim kurumu üslubu.
   - **Hitap:** Resmî **"siz"** kipi ve edilgen/kurumsal ifadeler.
   - **Örnek:** `"Please listen carefully to, and follow, all security instructions."` → `"Lütfen tüm güvenlik talimatlarını dikkatle dinleyiniz ve uygulayınız."`

2. **Bilim İnsanları ve E-posta Yazışmaları (`Dialogue`, `DT_Emails`, `DT_JournalEntries`)**
   - **Ton:** 90'lar ofis mizahı, bıkkın akademisyen sitemleri, şaşkınlık ve meslektaş samimiyeti (`Doom`, `Fermat'nın Son Teoremi`, `OSHA` gibi dönem göndermeleri korunur).
   - **Hitap:** Eşit düzeydeki meslektaşlar arasında (Abe ↔ Janet, güvenlik görevlileri) **"sen"**; hiyerarşik veya resmî raporlarda (Dr. Manse ↔ Dr. Garrick / Keystone) **"siz"**.
   - **Not:** Ölüm mesajları (`killedbymessage_*`) kuru, esprili ve kısa tutulmalıdır (`"forgot about gravity."` → `"yerçekimini unuttu."`).

3. **Düzen (`The Order`) ve Geçit Bekçileri (`Gatekeepers`)**
   - **Düzen (`The Order`):** Latince kökenli, törensel, buyurgan ve militan tarikat tonu. `Divinitor`, `Legate`, `Inquisitor`, `Agnosco`, `Bonum est` gibi Latince unvan ve selamlamalar atmosfer gereği korunur veya Latince ağırlığı hissedilecek biçimde aktarılır.
   - **Geçit Bekçileri (`Gatekeepers`):** Gizemli, yarı-okült ama acımasız paralı asker üslubu.

4. **Sistem Mesajları, HUD ve Düğmeler (`StringTable_HUD`, `StringTable_MenuText`, `StringTable_Interactions`, `StringTable_Inventory`, `DT_SandboxOptions`)**
   - **Sistem/Öğretici Açıklamaları:** Net, doğrudan ve oyuncuya **"sen"** diye hitap eden veya nesnel bildirim dili (`"Şarj İstasyonu'nda şarj et."`, `"Envanterin çok ağırsa hareket hızın düşer."`).
   - **Düğmeler ve Etkileşim Etiketleri:** Çok kısa, eylem odaklı emir kipi veya ad tamlaması (`"Kuşan"`, `"Parçala"`, `"Paketle"`, `"Oyun Kur"`, `"Tarifi Ekrana Sabitle"`).
   - **Uzunluk Sınırı:** Kısa arayüz/HUD metinlerinde taşmayı önlemek için çeviri uzunluğu mümkünse İngilizce kaynağın **1.5 katını aşmamalıdır** (2.0x üzeri otomatik QA uyarısı üretir).

---

## 2. Teknik Kurallar ve Sözdizimi Güvenliği

`en/Game.locres` üzerinde yapılan tam sözdizimi denetimine (`reports/token_audit.md`) göre aşağıdaki kurallar **zorunludur** (`--strict` derleme engelleyicidir):

### 2.1. Süslü Parantez Değişkenleri (`{...}`)
- Oyunda 181 girdide toplam **218 adet** `{0}`, `{1}`, `{item}`, `{itemname}`, `{objectname}`, `{player}`, `{playername}`, `{CookedState}`, `{Station}`, `{INGREDIENT}`, `{ammo type}`, `{bait type}`, `{cost}`, `{rstrip}`, `{istrip}` gibi değişken bulunur.
- **KURAL:** Tüm `{...}` belirteçleri **harfi harfine, aynı büyük/küçük harfle ve aynı sayıda** korunmalıdır. İçleri **asla çevrilmez**.
- `{rstrip}{istrip}IDEA: {item}` gibi UE biçimlendirme belirteçleri başa bitişik bırakılır: `{rstrip}{istrip}FİKİR: {item}`.
- Oyunda UE `|plural(...)` veya `|gender(...)` sözdizimi **yoktur**.

### 2.2. Diyalog Zaman Damgaları (`[2.18]`, `[2:18]`, `[34.7.0]`)
- `Dialogue` alanında toplam **2.290 adet** sayısal zaman damgası (`[1.0]`, `[2.18]`, `[2:18]`, `[34.7.0]`) vardır.
- **KURAL:** Sayısal köşeli parantez zaman damgaları **değiştirilmez, silinmez ve kaydırılmaz**; ilgili Türkçe cümlenin başlangıç zamanında birebir korunur.
- **Örnek:**
  - Kaynak: `Dr. Derek Manse, Cascade. [2.18]I'm concerned that the Gatekeepers' Shadowgate facility is operating with limited oversight...`
  - Doğru: `Dr. Derek Manse, Cascade. [2.18]Geçit Bekçileri'nin Shadowgate tesisinin kısıtlı denetimle faaliyet göstermesinden endişeliyim...`

### 2.3. Çevrilecek Köşeli Parantezler ve Sahne Yönlendirmeleri
- Sayısal olmayan metin içi köşeli parantezler **çevrilir**:
  - `[DATA REDACTED]` / `[ DATA REDACTED ]` → `[VERİ SANSÜRLENDİ]` / `[ VERİ SANSÜRLENDİ ]`
  - `[REDACTED]` / `[REDACTION]` → `[SANSÜRLENDİ]` / `[SANSÜR]`
  - `[THEORIZED]` → `[TEORİK]`
  - `[the late 1980s]` → `[1980'lerin sonu]`
- Oyundaki tek açılı parantez ifadesi gerçek UE zengin metin etiketi değil, bir sahne yönlendirmesidir (`<catching his breath>`). Diğer resmî dillerde olduğu gibi Türkçeye çevrilir: **`(Nefes nefese)`**.
- Diyaloglardaki `(Groan)`, `(Grunt)`, `(Heavy breathing)`, `(Humming)` gibi ses betimlemeleri çevrilir: `(İnilti)`, `(Homurtu)`, `(Ağır nefes alma)`, `(Mırıldanma)`.

### 2.4. Satır Sonları, Boşluklar ve Özel Semboller
- **Satır Sonları:** Çok satırlı metinlerde kaynak hangi satır sonunu kullanıyorsa (`\r\n` — 406 girdi; veya `object_bed_fulltitle` içindeki `\\\n` — 1 girdi) **aynen korunur** ve satır sayısı değiştirilmez.
- **Baştaki ve Sondaki Boşluklar:** Kaynaktaki baş/son boşluklar **korunur**. Özellikle:
  - `' has deleted their character.'` → `' karakterini sildi.'` (baştaki boşluk oyuncu adıyla bitişmeyi önler)
  - `'You {actioned} {target}. '` → sondaki boşluk korunur.
- **Özel Karakterler:** `▯` (bozuk glif efekti), `█` (sansür bloğu), `°`, `™` olduğu gibi korunur. `Dams_Elanor_Note` içindeki `> ` madde işaretleri korunur.

---

## 3. Türkçe Yazım, Büyük Harf (ALL-CAPS) ve Font Kuralları

- **ALL-CAPS `i -> İ` ve `ı -> I` Kuralı:** Oyunda `579` adet tamamı büyük harfli başlık/düğme vardır (`ACCESSIBILITY`, `BLEEDING OUT`, `ITEM BROKEN`).
  - Türkçe büyük harf dönüşümünde **`i` → `İ`**, **`ı` → `I`** olmalıdır.
  - **Hatalı:** `ERISILEBILIRLIK`, `KAN KAYBI` yerine `KAN KAYBi`, `AYARLARI` yerine `AYARLARİ`
  - **Doğru:** `ERİŞİLEBİLİRLİK`, `EŞYA KIRILDI`, `KANAMA`, `AYARLAR`, `KAPALI`, `AÇIK`
- **Yerleşik Font Desteği:** Oyunun kendi fontları `ç, ğ, ı, İ, ö, ş, ü, Ç, Ğ, I, Ö, Ş, Ü` harflerinin tamamını sorunsuz göstermektedir; ASCII yedekleme yapmayın.
- **Düzeltme İşareti (`â, î, û`):** TDK yazım kurallarına uygun olarak `Tezgâh`, `Kâğıt`, `Karargâh`, `Rüzgâr` gibi kelimelerde şapka kullanılır.

---

## 4. `{placeholder}` İle Türkçe Ek Uyumu (Çekim Eki Kuralları)

`{item}`, `{player}`, `{objectname}`, `{Station}`, `{owner}` gibi yer tutucular oyun içinde rastgele İngilizce veya Türkçe isimlerle dolacağı için **kesme işaretiyle ünlü/ünsüz uyumu gerektiren ekler doğrudan eklenmemelidir**:

- **YASAK:** `{player}'nın Eşyası`, `{item}'i kullan`, `{Station}'a geri çağır` (ünlü uyumu bozulur).
- **DOĞRU YAKLAŞIMLAR:**
  1. **Yalın + etiket/iki nokta/parantez:**
     - `{player}'s Death Bag` → `Ölüm Çantası ({player})` veya `{player} — Ölüm Çantası`
     - `{owner}'s\\\n{bedname} ({quality})` → `{owner}\\\n{bedname} ({quality})` (veya `{bedname} — {owner} ({quality})`)
     - `recall tram from {Station}` → `Tramvayı geri çağır: {Station}`
     - `send tram to {Station}` → `Tramvayı gönder: {Station}`
  2. **Belirtisiz/yalın nesne kullanımı:**
     - `You used a {itemname}.` → `{itemname} kullandın.` (veya `Kullanılan eşya: {itemname}.`)
     - `Add {objectname} to pot of soup` → `Çorba tenceresine şunu ekle: {objectname}` (veya `Tencereye {objectname} ekle`)
     - `{container} cannot be filled with {liquidtype}.` → `Bu kap ({container}) şu sıvıyla doldurulamaz: {liquidtype}.`
  3. **Sıfat tamlaması sırası:**
     - `{CookedState} Baked Potato` → `{CookedState} Fırınlanmış Patates` (`{CookedState}` değerleri "Çiğ", "Az Pişmiş", "Pişmiş", "Yanmış" olarak çevrildiğinde tamlama doğrudan doğal olur).

---

## 5. Özel Adlar, Kısaltmalar, Birimler ve Cinsiyet Tarafsızlığı

- **Özel Adlar (Çevrilmez):**
  - Kurumlar ve birimler: `GATE`, `Keystone`, `Synaptic Labs`, `TransRecon`, `GATEPal`, `GISP`, `G.A.D.D.`, `G.A.I.A.`, `G.A.S.S.`, `G.E.A.R.`, `STOLAS`.
  - Kişi adları: `Dr. Derek Manse`, `Warren Bunning`, `Dr. Abe Stern`, `Dr. Janet Ross`, `Dr. A. Cahn`, `Dr. Lenora Riggs`, `Dr. Annette Garrick`, `Dr. Stewart Wakeman`, `Sarah Frake`, `Kylie Muir`, `Hasta Tria`, `Marion`, `Niketas`.
  - Özel mekân ve yaratık adları: `Anteverse`, `Flathill`, `Canaan`, `Voussoir`, `Shadowgate`, `Praetorium`, `Torii`, `Albatross`, `Leyak`, `Krasue`, `Exor`, `Tarasque`, `Skink`, `Yeti`, `Antejuice`.
  - Özel adlara gelen Türkçe çekim ekleri kesme işaretiyle ayrılır: `GATE'in`, `Flathill'de`, `Dr. Manse'in`, `Anteverse 2'ye`.
- **IS Kodları:** `IS-0091`, `IS-0173-A`, `IS-0017` biçimi olduğu gibi korunur (`IS` harfleri Türkçeleştirilmez). Tam ad geçtiğinde `Immurement Subject` → **`Tecrit Öznesi`** olarak çevrilir.
- **Ölçü Birimleri ve Süreler:**
  - Metrik birimler korunur (`mL`, `kg`, `m`, `°C`, `TeV`).
  - Süre kısaltmaları: `{h}h {m}m` → `{h} sa {m} dk`, `{0}y ago` → `{0} yıl önce`, `{1}m ago` → `{1} ay önce`, `{2}d ago` → `{2} gün önce`.
  - Para birimi `$` (`${cost}`) değiştirilmez.
- **Cinsiyet Tarafsızlığı:**
  - Oyuncu karakteri her cinsiyetten olabileceği için `"he/she/they"` geçen sistem mesajlarında cinsiyetçi varsayım yapılmaz:
  - `"A Player was revived by an Admin."` → `"Bir oyuncu Yönetici tarafından canlandırıldı."`
  - `"forgot to keep their blood inside their body."` → `"kanını vücudunun içinde tutmayı unuttu."`

---

## 6. Kritik Terim Ayrımı (Karıştırılmaması Gereken Çiftler)

| İngilizce | Türkçe | Neden Önemli? |
| :--- | :--- | :--- |
| **Crafting** | **Üretim** | Oyuncu yeteneği ve `Üretim Tezgâhı` (`Crafting Bench`) için kullanılır. |
| **Manufacturing** | **İmalat** | Sektör adı için kullanılır (`Batı İmalat`, `İmalat Sektörü`). |
| **Stamina** | **Kondisyon** | Koşma/bloklama/savaş enerjisi çubuğudur. |
| **Fortitude** | **Dayanıklılık** | Can ve hasar direncini artıran yetenektir. |
| **Durability** | **Sağlamlık** | Eşya aşınma/hasar durumudur (`Stamina`/`Fortitude` ile karışmaz). |
| **Containment** | **Muhafaza** | `Muhafaza Bloğu`, `Muhafaza Robotu`, `Acil Muhafaza Protokolleri`. |
| **Immurement** | **Tecrit** | `Immurement Subject` → `Tecrit Öznesi (IS)`. |
| **The Order** | **Düzen** | Tarikat benzeri düşman askerî örgütü (genel "order/emir" kelimesiyle karıştırmayın). |
| **Gatekeepers** | **Geçit Bekçileri** | GATE'in okült özel muhafaza birimi. |
