# Kontrollü ana veri — v2 çekirdek sürümü

21 Aralık 2026 · [İP3 / #5](https://github.com/hillalay/turkish-morph-uncertainty/issues/5)

**240/240 onay, 0 bekleyen, 0 ret.** [E6a sürümü](../data/releases/protocol_v0.7/core/manifest.json) donduruldu.
Ana deney yapılmadı. [v0.7 kabul ve doğrulama kaydı](protocol_review.md).
[İnceleme paketi](../data/review_batches/controlled_v2_dukkan_koy_revision/review_packet.md) ·
[Denetim raporu](controlled_revision_audit.md) ·
[Son inceleme kaydı](validation/controlled_human_review_2026-12-20.json)

Hilal Ay'ın Zeyrek adapter'ı, ek sayımı, v1 sözleşmesi ve tokenizer hizalaması
yeniden kullanıldı. İnsan tarafından onaylı 40 örnek ve iki pilot deneyin
içeriği korunuyor. Yeni adaylar mevcut pilotun onaylarını devralmaz.

## Tasarım ve neden bu şekilde kurulduğu

Pilot, aynı tokenlaşmış prefix altında ilk-token entropy'nin hedef biçimden
bağımsız olduğunu gösterdi. Ana tasarım ortak prefix'i hedefe özgü NLL/rank
karşılaştırmaları için korur. Entropy'nin ortalaması ve sonraki-token değerleri
token yoluyla birlikte incelenmelidir. Birincil metrik tercihi protokolün ortak
incelemesinde kesinleşecek; bu veri hazırlığı tercihi otomatik değiştirmez.

15 isim ve 15 fiil kökü × 4 biçim × 2 bağlam = **240 aday**. Her POS için ek
sayısı 1/2/3 düzeylerinde **30/60/30** kayıt vardır. Toplam dağılım 60/120/60'tır;
üç ek düzeyi eşit büyüklükte değildir. İsim/fiil hücrelerinin birbiriyle dengesi
amaçlanmıştır. 30 kök ailesi, 60 karşılaştırma grubu ve 180 yönlü karşıtlık
bulunur; bunlar 240 bağımsız gözlem veya 180 bağımsız etki değildir.

| Biçim | İsim örneği | Ek | Fiil örneği | Ek |
| --- | --- | ---: | --- | ---: |
| f1 | eve: A3sg + Dat | 1 | geldi: Past + A3sg | 1 |
| f2 | evlere: A3pl + Dat | 2 | geldim: Past + A1sg | 2 |
| f3 | evime: A3sg + P1sg + Dat | 2 | gelmedi: Neg + Past + A3sg | 2 |
| f4 | evlerime: A3pl + P1sg + Dat | 3 | gelmedim: Neg + Past + A1sg | 3 |

Sıfır yüzeyli A3sg açık ek sayılmaz. İsimde durum dative olarak sabittir.
Çoğulluk f1→f2 ve f3→f4; iyelik f1→f3 ve f2→f4 ile ayrı karşılaştırılır.
Fiilde üçüncü tekil f1→f3 ve birinci tekil f2→f4 olumlu→olumsuz karşıtlıkları
kullanılır. Kişi değişimi birincil karşıtlık olarak eklenmedi.

İsimler mekân bildiren köklerden seçildi; aynı iki prefix bütün isimlerde
kullanılır. Fiillerin iki prefix'i köke göre yazıldı ve aynı dört çekimde
korundu. `continuation_for_review`, bağlam uygunluğunu incelemeye yardımcı bir
cümle devamıdır; **model girdisine eklenmez**. Ölçüm girdisi hâlâ `prefix + target`.
Özellikle çoğul ve iyelikli mekânların doğallığı insan incelemesi gerektirir.
Gerekirse uygun olmayan kök/bağlam değiştirilecek ve yeni sürüm yeniden incelenecek.

120 hedef tek, 120 hedef iki tokenlıdır. Karakter uzunluğu 3–12 aralığındadır.
Bu dağılım sonuç metriklerine göre seçilmedi; NLL/entropy hesaplanmadı. Token
sayısı, biçim uzunluğu ve ek sayısı birlikte değişebilir. Sıklık kontrolü yoktur.
Sıfır ek, türetim, klitik ve ek-fiil önceki kapsam uyarınca dahil edilmedi.

180 karşıtlığın 36'sı tek→tek, 92'si tek→iki, 52'si iki→iki tokenlıdır.
Tek→tek çiftlerde ortak prefix altında entropy farkı hedef morfolojisini
ayıramaz. Bu ayrımlar analizde ayrı raporlanmalıdır; yalnız veri büyütmek bu
metrik sınırını çözmez. Eski pilotla tam prefix/hedef eşleşen üç aday vardır:
`main-v01-c01-f2`, `main-v01-c01-f4`, `main-v04-c01-f2`. Bu veri bağımsız bir
held-out doğrulama kümesi değildir; pilot ve ana veri birlikte toplanarak
örnek sayısı büyütülmez. [İlk taslağın kaydı](validation/controlled_dataset_2026-12-19.json).

## Sürüm ve dosyalar

Güncel sürüm `controlled-main-v2-dukkan-koy-revision-2026-12-20` için
[kaynak plan](../data/design/controlled_main_plan.dukkan_koy_revision.v1.json) kullanılır.
Kökler, dört açık hedef biçimi, bağlamlar ve inceleme devamları bu dosyadadır.
Kaynak metinler proje için yazılmış adaylardır; dış bir metin derleminden
aktarılmadı. Yeni bir dış veri lisansı varsayılmıyor. Zeyrek ve Nafie gibi
bağımlılıkların kendi koşulları geçerlidir; ağırlıklar veri paketinde dağıtılmaz.

[data/main/controlled_v2_dukkan_koy_revision/](../data/main/controlled_v2_dukkan_koy_revision/) içeriği:

| Dosya | İşlev |
| --- | --- |
| `dataset.jsonl` | V2 zarf içinde değişmeden kullanılan v1 `sample`, grup alanları ve gerçek tokenizer çıktısı |
| `groups.json` | Dört biçimin grup üyeliği; açık düşük/yüksek ekli çift kimlikleri |
| `analyses.jsonl` | Gerçek Zeyrek analizleri, alternatifler ve seçili v1 örneğinin hash'i |
| `review_sheet.csv` | İnsan incelemesi için aday metin, morfem yolu, token sayısı, içerik hash'i ve boş karar hücreleri |
| `review.json` | Her tam v2 kayda ve grup manifestine bağlı insan kararları; Ceren 228, Hilal Ay 12 |
| `summary.json` | Aday dağılımları ve sınırlılıklar; onaylı deney sonucu değildir |
| `metadata.json` | Kaynak/çıktı hash'leri, bağımlılıklar, tokenizer revizyonu/backend hash'i ve ayarlar |

[dataset.v2.schema.json](../data/schema/dataset.v2.schema.json) ayrı bir şemadır.
`sample`, v1 şemasına referans verir. Eski `dataset.schema.json`, CSV hattı,
pilot kimlikleri ve eski sonuç sürümleri değişmedi. V2 doğrulayıcı ayrıca
morfem yolunu, kontrol edilen özellikleri, tam grup üyeliğini, çift yönlerini,
gerçek prefix token ID eşitliğini ve hizalama aralıklarını kontrol eder.
Kontrollü çalıştırıcı ölçümde yalnız `sample` kullanır ve çıktıyı tam v2 kayıt
hash'ine bağlar.

## Kararların sürümler arasında taşınması

1. [İlk taslak](../data/main/controlled_v2_draft/) için Ceren'in
   [birleşik tablosunda](../data/review_batches/controlled_v2_shared/birlesik.csv)
   233 onay, 7 ret vardı. İlk boş manifest tarihsel haliyle korundu.
2. [Sev düzeltmesinde](../data/main/controlled_v2_sev_revision/) 236 değişmeyen
   karar ve Ceren'in dört yeni onayı ile 237 onay, 3 ret oluştu.
   `Deneyince bu oyunu ` ve `İlk karşılaşmada bu şehri ` bağlamlarında
   sevdi, sevdim, sevmedi, sevmedim ve kararları korundu.
3. Sokak ailesinin (`main-n05`) yerine `main-n16` geldi. Zeyrek'in sözlük
   lemması **dükkân**, yüzey gövdesi **dükkan**. `dükkana`, `dükkanlara`,
   `dükkanıma` ve `dükkanlarıma` biçimlerinde iki özgün bağlam da korundu.
   Köyün ikinci bağlamında yalnız inceleme devamı değişti. Paylaşılan şablonun
   diğer kullanımları etkilenmesin diye yeni kimlik `noun-koy-direction-02` verildi.
   Son cümle **Bir süre sonra köylerime gittim.** Dört girdinin prefix, hedef
   ve token kimlikleri aynı kaldı. Her iki ailede ek sayıları sırasıyla 1, 2, 2, 3.

[Geçiş aracı](../scripts/revise_controlled_dataset.py) kaynak paketi yeniden
doğrular ve Ceren'in karar CSV'siyle manifestin eşleşmesini zorunlu tutar.
Sürüm değişikliği bütün tam kayıt hash'lerini değiştirir. Araç yalnız
`dataset_version` alanını yeni değerle eşitleyerek tam kayıt hash'ini karşılaştırır.
Örnek kimliği ve ait olduğu grubun üyeleri, bağlam kimliği ve karşıtlıkları da
eşleşirse durum, ad, tarih ve not aynen taşınır. Yeni manifest güncel kayıt
hash'lerine ve tüm grupların kanonik hash'ine bağlıdır. Değişen 9 onay ve
3 ret yerine 12 boş karar oluştu. `review_sheet.csv` her zaman boş şablondur.
Ortak inceleme sonunda Hilal Ay sekiz dükkân ve dört köy kaydını onayladı.
Ceren'in 228 kararı aynen korundu. Son durum `review.json` içindedir.

## Tekrar üretim ve inceleme

Sabit tokenizer önbelleği ve metadata'daki paket sürümleri gerekir.
Aşağıdaki ilk kontrol salt okunurdur. İkinci komut ilk geçişi iki yeni
dizinde tekrarlar. Var olan dizinler kullanılamaz. Model ağırlıkları yüklenmez.

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$plan = 'data/design/controlled_main_plan.dukkan_koy_revision.v1.json'
$data = 'data/main/controlled_v2_dukkan_koy_revision'
.venv/Scripts/python.exe -B scripts/build_controlled_dataset.py --plan $plan --output-dir $data --check --require-reviewed
.venv/Scripts/python.exe -B scripts/revise_controlled_dataset.py --plan $plan --output-dir .cache/rebuild/data --packet-dir .cache/rebuild/packet
```

Kaynak hash'leri UTF-8 LF ile, çıktı hash'leri dosya baytlarıyla hesaplanır.
Eski betiklerin varsayılan yolları ilk taslağa aittir. Güncel planı ve veri
yolunu açıkça verin. [Hilal Ay’ın kararlarını kopyada doğrulama](paired_analysis_and_shared_review.md)
adımlarını izleyin. Önceki 120+120 ataması yürürlükten kalktı. Her örnekte
bir gerçek insan kararı yeterlidir. Değişen ve tartışmalı örnekler birlikte ele alınır.

## Ana deneye geçiş

İnsan incelemesi ve protokol kabulü tamamlandı. Ana deney için
[dondurulan yedi girdiyi](../data/releases/protocol_v0.7/core/inputs/)
ve E6a manifestini kullanan [ayar doğrulandı](../configs/core_experiment.v0.7.json). RTX 3060 Laptop
ortamı ve dört tarihsel kontrol aynı koşuda doğrulanmalıdır.

Bağımsız üretimde iki ilk inceleme dosyası ve kayıtlı kararlar aktarıldıktan
sonra yedi veri dosyası bayt düzeyinde eşleşti. `--require-reviewed` geçti.
Protokol kabulü ayrı bir adımdır.
