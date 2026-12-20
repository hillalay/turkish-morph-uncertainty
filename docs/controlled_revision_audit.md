# Kontrollü veri ve araştırma denetimi

20 Aralık 2026 · `work/controlled-dataset-final-revision` · başlangıç `9a6415088bd177b759b5bdca5d099748faaa1576`

**İnsan incelemesi tamamlandı. Ana deney için protokol ve dondurma kararları bekleniyor.**
Ceren'in 228 onayı korundu. Hilal Ay ortak incelemede [12 değişen kaydı](../data/review_batches/controlled_v2_dukkan_koy_revision/hilal_decisions.csv)
onayladı. [Son kontrol](validation/controlled_human_review_2026-12-20.json) 240/240 onayı doğruladı.
Aşağıdaki ilk denetim kayıtları inceleme öncesindeki geçişe aittir.
Nafie ağırlıkları yüklenmedi, gerçek çıkarım veya yeni GPU deneyi yapılmadı.

[Makine kaydı](validation/controlled_revision_2026-12-20.json) ·
[Üretim ve inceleme](controlled_main_dataset.md) ·
[Protokol kararları](protocol_review.md)

## Birleştirilen çalışmalar

Başlangıçta yerel ve uzak main aynı commit'teydi. Çalışma ağacı temizdi.
Aşağıdaki PR'ların tümü HEAD geçmişinde. #16, #15'in geçmişinde yer alıyor.
Katkılar, birleştirmeyi yapan kullanıcıdan ayrı olarak commit yazarları ve
dosya farkları üzerinden incelendi.

| PR | Ceren'in katkısı | Kanıt ve sınır |
| --- | --- | --- |
| #8 | Araştırma amacını, Hilal'in önceki çalışmalarını ve beş iş paketinin bağımlılıklarını belgeledi | `446e0ac`, `439bd03`. Plan bir sonuç kaydı değildir. |
| #11 | Protokol ve hedefli literatür incelemesini, başlangıç doğrulamasını, sayısal sapma ve pilot tasarım tanılarını ekledi. V3 pilotunu plana işledi. | `21553b0`, `329c255`, `aa9d6d5`. GPU nedeni açık. |
| #12 | V1 örneğini koruyan v2 şema, plan, gerçek analiz ve token kanıtı, karşıtlık grupları, hash bağlı insan incelemesi ve testler | `3b4fc3b`. Boş CSV karar kaynağı değildir. |
| #13 | Kontrollü çalıştırıcıya hazırlık, protokol ve veri dondurma kontrolleri, dört referans, kalıcı sonuç ve kesinti kaydı ekledi | `e52512a`. Hazırlık ile model çalıştırma ayrı. |
| #14 | Kısmi karar aktarımı, tarihsel aile bazlı dağılım, çift analizi, kök bootstrap ve grafikler. RTX 4070 tekrarını ve v0.6 önerisini kaydetti. | `ffdcc1c`. Sentetik akış testleri gerçek GPU doğrulaması sağlamaz. |
| #15 | Tüm 240 örneğe ait insan kararlarını ve ret gerekçelerini ayrı kaydetti | `dc8213f`. 233 onay, 7 ret. İlk taslağın boş manifesti korunmuş. |
| #16 | Sev bağlamını yeniledi. 236 değişmeyen kararı taşıdı ve dört yeni onayı kaydetti. Satır sonlarını korudu. | `4c50a39`, `3bc4778`. 237 onay, 3 ret. [Karar izi](../data/review_batches/controlled_v2_sev_revision/revision_evidence.json) |

Hilal'in morfoloji, hizalama ve baseline altyapısı ile #9–#10 kapsamındaki
v3 ölçüm hattı, Experiment 002 ve keşifsel raporu sonraki çalışmalara temel oldu.
[On kaynaklık taramanın](literature_review.md) yayıncı özeti ve seçili PDF
bölümleriyle sınırlı kapsamı korundu. Paradigma belirsizliği, diller arası
şaşırtıcılık, tokenizer verimi, kalibrasyon ve Türkçe minimal çift çalışmaları
buradaki koşullu sonraki-token entropisini doğrudan doğrulamaz. Başar ve Bisazza'nın
minimal çiftleri ile Arnett ve Bergen'in token sıklığına dayalı Rényi ölçüsü
ayrı sorulara aittir. Sistematik tarama veya yayınlardaki deneylerin tekrarı yapılmadı.

## Arşiv ve ölçüm denetimi

- Experiment 001 ve 002 ayrı ayrı 40/40 başarılı. Arşiv analizi, token sayısı,
  sıralı log olasılıklar, word NLL ve normalize NLL için 40/40 tam eşleşti.
  RTX 3060 Laptop üzerindeki v3 pilotunda ortalama word NLL 8,214675 nat,
  ortalama predictive entropy 4,453541 nat. 31 tek, 9 iki tokenlı hedef var.
  Altı tekrarlı prefix grubunda ilk-token entropy değerleri kendi içlerinde aynı.
  [Pilot raporu](../results/analysis/experiment_002_nafie_morphology_uncertainty/pilot_scientific_report.md)
  ve 11 grafik betimseldir. Pilot ve ana veri birlikte havuzlanamaz.
- `token_boundary.py` baştaki tek boşlukla ölçülen aralığı, prefix ID'lerini,
  kesintisiz ofsetleri ve geri çözülen metni denetler. `token_nll.py` önceki
  konumun logits değerlerini kullanır. NLL gözlenen hedef yolunu puanlar.
  Entropy tam sonraki-token dağılımını özetler. Düşük entropy doğruluk veya
  dilbilgisel uygunluk göstermez. Tek tokenlı hedefte sonraki konum ortalaması
  tanımsızdır ve `null` kalır. Çok tokenlı hedefte sonraki dağılım önceki
  gerçek hedef tokenlarına da bağlıdır.
- [RTX 4070 tekrarında](gpu_baseline_repeat.md) ilk dört fark yaklaşık
  +0,002605, +0,002605, +0,001285, −0,002621 nat. 0/4 geçti, 36 denenmedi.
  Ayrı tanıda iki bağımsız süreç 40/40 aynı yerel sonucu verdi, arşivle 0/40
  tolerans içinde kaldı. Maksimum mutlak fark 0,017119 nat. Tarihsel
  `abs_tol=1e-4`, `rel_tol=1e-5` ve referanslar değişmedi. Math SDPA ile
  değerlerin değişmesi tek başına nedeni saptamaz. İki cihazda CUDA, PyTorch,
  SDPA, kernel ve hassasiyet koşulları karşılaştırılmalı.

## Düzeltilen sorunlar ve kabul edilen kararlar

Örnek başına bir gerçek insan kararı yeterlidir. Eski 120+120 dağılımı arşivde
kaldı. Hilal'e ikinci bir toplu inceleme atanmadı. Ceren'in sev sonrası karar
CSV'si kaynak manifestiyle birebir uyuştu. Değişen veya tartışmalı kayıtlar
birlikte çözülecek. Bu kural araştırma protokolünün kabulü sağlamaz.

[Plan](../data/design/controlled_main_plan.dukkan_koy_revision.v1.json) ve
[yeni aday](../data/main/controlled_v2_dukkan_koy_revision/) sürümü
`controlled-main-v2-dukkan-koy-revision-2026-12-20`.
Gerçek Zeyrek 0.1.3 sözlük lemması `dükkân` kullanıcı kararıyla korundu.
Hedefler `dükkana / dükkanlara / dükkanıma / dükkanlarıma`. Sekiz kayıtta
birer analiz bulundu. İki bağlamda da ek sayıları 1/2/2/3, token sayıları
1/2/2/2. Köy biçimleri 1/2/2/3 ek ve 1/1/2/2 token içerir. `köye` için
`Kö_Noun_Abbrv` alternatifi korunur ve `köy_Noun` seçilir.
İkinci köy grubunda inceleme devamı ve ona bağlı şablon kimliği değişti.
Dört model girdisi ve hizalama aynı kaldı. Sekiz sev kaydının tamamı korundu.

| Karar kaynağı | Onay | Ret | Bekleyen |
| --- | ---: | ---: | ---: |
| Ceren'in ilk birleşik CSV'si | 233 | 7 | 0 |
| Sev manifesti | 237 | 3 | 0 |
| Geçişten hemen sonra | 228 | 0 | 12 |
| Hilal Ay'ın kararları aktarıldıktan sonra | 240 | 0 | 0 |

Eski araç sürümler arası geçiş komutu sunmuyordu. Yeni yardımcı yalnız yeni
dizinlere üretir. Önce kaynak plan, analizler, tokenizer, metadata ve insan
kararlarını doğrular. Aynı ID için yalnız sürüm etiketi eşitlenmiş tam içerik
ve yerel grup karşılaştırılır. Değişmeyen kararın dört insan alanı korunur.
Yeni kayıt hash'leri ile kanonik grup hash'i yeniden hesaplanır.
`review.json` değişebilir olduğundan üretici metadata'sı dışında tutulur.
Denetim kaydı yedi dosyanın o andaki gerçek bayt hash'lerini içerir.
Dondurma aşamasında yedi dosya yeniden doğrulanmalıdır.

Eski config ilk taslağa bakıyordu. Yalnız iki girdi yolu güncellendi.
İlk geçişte `--require-reviewed` 12 bekleyen kayıt nedeniyle durdu.
Ortak inceleme sonrasında bu kontrol geçti. Hazırlık komutu hâlâ 2 döndürüyor.
Protokol taslak, kabul edilen belge hash'i ve iki ekip kararı eksik.
Sürüm ve manifest henüz dondurulmadı.
Derleme komutlarının varsayılanları tarihsel taslağa ait olduğundan güncel
kılavuz açık yollar kullanıyor.

## Bilimsel sınırlamalar ve onay bekleyen öneriler

- 30 aile, 60 grup ve 180 yönlü karşıtlık doğrulandı. POS başına 15 kök ve
  1/2/3 ek düzeylerinde 30/60/30 kayıt var. 240 benzersiz ID planla eşleşti.
  240/240 gerçek hizalama başarılı. 178 kayıtta tek, 62 kayıtta birden fazla
  analiz var. Sözcükler 3–12 karakter. Önceki 122/118 tek/iki token dağılımı
  120/120 oldu. Üç prefix-hedef çifti pilotla örtüşüyor.
- 36 tek→tek çiftte ortak prefix hedefi entropy ile ayırmayı engeller.
  92 tek→iki ve 52 iki→iki çift var. Bir ekli 60 hedefin 58'i tek tokenlı,
  üç ekli 60 hedefin 54'ü iki tokenlı. Toplam token dengesi ek düzeylerinde
  denge sağlamıyor. 170 çiftte yüksek ekli hedef daha uzun. Eşit uzunluklu
  10 çift yalnız tekil iyelikte beş köke ait. Örneğin `odaya → odama`.
  Sıklık denetlenmiyor. Ek kimliği, anlam, uzunluk ve token yolu birlikte
  değişebildiği için ek sayısına nedensel etki atfedilemez.
- V0.6 önerisinde birincil ölçüt word NLL. Token başına NLL, predictive entropy
  ve hedef sırası tamamlayıcı. İlk ve sonraki konumlar ayrı raporlanır.
  [Çift analizi](paired_analysis_and_shared_review.md) yüksek eksi düşük
  farkları POS, karşıtlık ve token tabakası içinde önce kök başına ortalar.
  Kökler eşit ağırlıklıdır. İlgili özette bir çifti eksik, hatalı veya tanımsız
  aile dışlanır ve kaydı korunur. 5.000 kök bootstrap tekrarı, seed
  `20261213`, %95 percentile aralığı öneridir. Tek ailede aralık üretilmez.
  240 satır bağımsız sayılamaz. Anlamlılık testi eklenmedi.
- Açık uygulama eksiği olarak çift CSV'si iki hedefin karakter uzunluklarını
  doğrudan çıkarmıyor. Alanlar v2 kaydında var. Protokolün uzunluk raporu
  için ID üzerinden birleştirme ve doğrulama gerekir. Çalıştırıcı ortam
  kaydı tek başına seçilen kernel ve hassasiyet koşullarını açıklamıyor.
  RTX 3060 Laptop teknik varsayılan önerisi ekip kararını bekliyor.

## Doğrulama ve dosya bütünlüğü

İkinci süreçte `PYTHONHASHSEED=152` ile üretilen 7/7 aday ve 2/2 inceleme
dosyası bayt düzeyinde aynı. Boş kısmi tablo aktarımı kararları değiştirmedi.
Başlangıçtaki 112 izlenen veri, deney, sonuç ve doğrulama dosyasının bayt
hash'leri işlem sonunda aynı kaldı. Eski veri ve deneyler yerinde değiştirilmedi.

İlk sandbox denemesinde geçici dizin izinleri ve arşiv hash'leri nedeniyle
215 testte 34 hata görüldü. Son test eklendikten ve geçici dizin erişimi
sağlandıktan sonra mevcut Windows çalışma ağacında 216 test koştu,
0 başarısız doğrulama, 3 hata, 0 atlama vardı. Experiment 002 ve analizinin
CRLF baytları bir testi ve iki sınıfın kurulumunu durdurdu. Tarihsel 4070
dosyaları dahil yalnız LF dönüşümüyle eşleşen 15 yol makine kaydında listelendi.

Ayrı Git kopyalarında güncel değişikliklerle **222/222 geçti, 0 başarısız,
0 hata, 0 atlama**. Tarihsel dosyaların üzerine yazılmadı. LF kopyasında
10 deney çıktısı ve 30 analiz dosyası arşiv hash'leriyle doğrudan eşleşti.
Çevrimdışı pilot analizinin üç çıktısı birebir yeniden üretildi. Denetimde
temiz kopya şu şekilde oluşturuldu. Komut yalnız index içeriğini alır.
Henüz index'e girmeyen çalışma dosyaları denetim kopyasına ayrıca aktarıldı.

```powershell
git -c core.autocrlf=false -c core.eol=lf checkout-index --all --prefix=.cache/revision_lf/
$python = (Resolve-Path .venv/Scripts/python.exe).Path
Push-Location .cache/revision_lf
& $python -B -m unittest discover -s tests -v
Pop-Location
```

## Bağımlılık sırasıyla kalan işler

1. #3 ve #4 için pilot değerlendirmesini, metrikleri, karşıtlıkları, eksik
   aile ve uzunluk raporunu, GPU tanısı ve hesaplama profilini karara bağlayın.
   İki araştırmacının gerçek protokol kabulünü ve belge hash'ini kaydedin.
2. #5 için veri, karar ve tekrar üretim kontrollerini yeniden çalıştırın.
   Hepsi onaylandığında doğrulanmış yedi dosyayı ayrı bir config ile dondurun.
3. #6 için seçilen ortamda dört tarihsel referans geçerse ana ölçüme geçin.
   Kapsam, tekrar, çift analizi ve sınırlılıkları doğrulayın.
4. #7 için gerçek bulguları ve yeniden üretim ekini rapora ekleyin.
   Bu denetimde hiçbir issue kapatılmadı, push veya merge yapılmadı.

## İlk veri revizyonunda değişen dosyalar

- `README.md`
- `configs/controlled_experiment.v1.json`
- `data/design/controlled_main_plan.dukkan_koy_revision.v1.json`
- `data/main/controlled_v2_dukkan_koy_revision/analyses.jsonl`
- `data/main/controlled_v2_dukkan_koy_revision/dataset.jsonl`
- `data/main/controlled_v2_dukkan_koy_revision/groups.json`
- `data/main/controlled_v2_dukkan_koy_revision/metadata.json`
- `data/main/controlled_v2_dukkan_koy_revision/review.json`
- `data/main/controlled_v2_dukkan_koy_revision/review_sheet.csv`
- `data/main/controlled_v2_dukkan_koy_revision/summary.json`
- `data/review_batches/controlled_v2_dukkan_koy_revision/pending.csv`
- `data/review_batches/controlled_v2_dukkan_koy_revision/review_packet.md`
- `docs/controlled_experiment.md`
- `docs/controlled_main_dataset.md`
- `docs/controlled_revision_audit.md`
- `docs/paired_analysis_and_shared_review.md`
- `docs/project_plan.md`
- `docs/protocol_review.md`
- `docs/research_protocol.md`
- `docs/validation/controlled_revision_2026-12-20.json`
- `paper/outline.md`
- `scripts/revise_controlled_dataset.py`
- `tests/test_revise_controlled_dataset.py`
