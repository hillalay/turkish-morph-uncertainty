# Proje iş planı — başlangıç kontrolünden final teslimine

20 Aralık 2026 · [Protokol v0.7](research_protocol_v0.7.md) nihai ekip
incelemesine hazır. [Karar kaydı](protocol_decisions_v0.7.md) ve
[inceleme formu](protocol_review.md) açık. Ceren v0.7 tam metnini onayladı (1/2 nihai kabul, `2026-12-20T19:17:59+03:00`); Hilal Ay soru çerçevesini ve ölçüt sırasını onayladı, tam metin kabulü bekleniyor.
Hilal’in v3 entropy/rank hattı, 40/40 örneklik Experiment
002 ve keşifsel analizleri main’e alındı. C1–C5 ve D1–D4 uygulandı; D5 iki tasarımın
bilimsel kullanımı ve analiz önerilerinin ortak kabulünü bekliyor.
RTX 4070 sapması A4 kapsamında açık. RTX 3060’da
Experiment 002’nin NLL değerleri eski 40 kaydın tamamıyla birebir eşleşiyor.

İP3'te 30 kök, 60 grup ve 180 karşıtlık içeren yeni aday teknik kontrollerden geçti.
Ceren'in 228 onayı korundu. Hilal Ay ortak incelemede değişen 12 kaydı onayladı.
[240/240 onay, 0 ret, 0 bekleyen](validation/controlled_human_review_2026-12-20.json).
Örnek başına bir gerçek insan incelemesi yeterli. Eski 120+120 bölüşümü
kaldırıldı. Değişen ve tartışmalı cümleler birlikte değerlendirilir.
[Denetim ve kalan kararlar](controlled_revision_audit.md).

[Ek veri kümesinde](length_matched_supplement.md) Hilal Ay 35 eşleştirilmiş
kök çiftinin 140 kaydını onayladı. Çekirdek ve ek küme ayrı taslaklardır.
İkisinin de dondurma kararı bekliyor. [Faz 2 doğrulamasında](validation/cohort_analysis_2026-12-20.json)
246 test geçti. Ayrı tasarım raporları hazır. Ölçüm testleri sentetiktir.

Ekip: Hilal Ay ve Ceren (`cerentolunay`), iki kişi. Bu ortak planlama aşamasından
önce repoda bulunan çalışmaların tamamı Hilal Ay'a aittir. Aşağıdaki başlangıç
kontrolleri önceki emeği yeniden üretilecek görev olarak tanımlamaz; yeni ortak
çalışma ortamının ve sonraki deneylerin güvenilirliğini doğrular.

Bu belge kalan işleri, bağımlılıklarını ve tamamlanma koşullarını izler.
Mevcut veri ve sonuç sözleşmelerini değiştirmez. Şema değişiklikleri ilgili
geliştirme aşamasında ayrıca uygulanıp doğrulanacaktır.

## 1. Amaç ve teslim kapsamı

Çalışma başlığı önerisi: **Türkçede Çekim Eki Sayısı ile Dil Modeli Tahmin
Belirsizliği Arasındaki İlişkinin İncelenmesi**.

**Türkçede çekimsel morfolojik yapı karmaşıklaştıkça sabit bir dil modelinin tahmin davranışı ve belirsizliği nasıl değişmektedir?**

Ek sayısı bu çalışmada morfolojik yapının sınırlı bir göstergesidir; bütün
morfolojik karmaşıklığı temsil ettiği varsayılmaz. Olumlu, olumsuz veya belirgin
ilişki göstermeyen bulgular aynı şekilde raporlanır. Nedensellik iddiası kurulmaz.

İlk paylaşılan ders yönergesi akademik yayın formatında belgeleme tarif ediyordu.
**13 Aralık 2026 kullanıcı açıklaması:** tarih baskısı yok; makale biçimi ve
belirli bir şablon zorunlu tutulmuyor. Güncel çalışma bu açıklamayı esas alır:
öncelik araştırma sorusu, yöntem, gerçek sonuçlar ve sınırları anlatan proje
raporudur. Akademik makaleye dönüştürme bir ekip hedefi olabilir. Projenin dönem
notuna katkısı %30, grup üst sınırı üç kişidir; mevcut ekip iki kişidir. Öğretim
elemanının konu onayına ilişkin bir kayıt paylaşılmadı; onay alınmış sayılmaz.
Sunum, ikinci model ve sabit veri sayısı zorunluluğu varsayılmıyor.

Projenin tamamlanması için hedeflenen paket:

- İnsan tarafından incelenmiş, sürümlü deney verisi ve veri açıklaması.
- Nafie-473M üzerinde NLL ve predictive entropy üreten doğrulanmış ölçüm hattı.
- Sabit model/tokenizer revizyonları ve çalışma ortamı bilgisiyle deney kayıtları.
- Tekrar üretilebilir analiz kodu, tablo ve grafikler.
- Yöntemi, bulguları ve sınırlılıkları açıklayan final proje raporu; uygun olursa makale sürümü.
- Kurulum ve tekrar üretim adımlarını içeren güncel README.

İkinci model, konferans/dergi başvurusu, kapsamlı türetim zincirleri ve uygulama
arayüzü ana teslim kapsamına alınmamıştır. İkinci model ancak ana teslim
tamamlandığında değerlendirilir. Yayına gönderim ayrıca kararlaştırılır.

## 2. Başlangıç durumu

Aşağıdaki başlangıç maddeleri Hilal'in kod ve kayıtlı raporlarına dayanır.
13 Aralık oturumunda 116 test ve veri/arşiv kontrolleri yeniden çalıştırıldı;
CUDA ortamında model yeniden çalıştırıldı, ancak ilk dört referans toleransı
aşıldığından 36 örnek denenmedi. Ayrıntılar [başlangıç doğrulamasında](baseline_check.md)
ve [GPU tekrar raporundadır](gpu_baseline_repeat.md).

| Bileşen | Repodaki durum | Dayanak |
| --- | --- | --- |
| Morfoloji | Zeyrek adapter'ı, özellik çıkarımı ve ek sayımı mevcut | `src/turkish_llm_morphology/morphology/`, `docs/morphology_pilot.md` |
| Veri | 10 lemma × 4 biçim, 40 onaylı örnek; 20 isim, 20 fiil | `data/pilot/morphology_pilot_dataset.jsonl`, review manifesti |
| Hizalama | Baştaki boşluğu hedefe dahil eden sürümlü politika mevcut | `docs/data_contract.md`, `token_boundary.py` |
| NLL | Teacher forcing ile hedef token olasılıkları ve NLL hesaplanıyor | `token_nll.py`, `docs/token_nll.md` |
| İlk deney | Kayıtlı raporda 40/40 başarılı sonuç ve 116 başarılı test var | `experiments/experiment_001_nafie_morphology/experiment_report.md` |
| Entropy/rank | v3 sözleşme, testler ve 40 başarılı ölçüm hazır | `result_contract.py`, Experiment 002 |
| Pilot analizi | Çevrimdışı doğrulama, betimsel/keşifsel analiz ve 11 grafik hazır | `analyze_results.py`, `explore_results.py`, `results/analysis/` |
| Yapılandırma | `configs/models.yaml` ve `configs/experiment.yaml` boş | İlgili dosyalar |
| Proje raporu | Giriş, ilgili çalışmalar ve yöntem taslağı açıldı; final rapor değil | `paper/outline.md` |

`data_contract.md` içindeki bazı yol haritası durumları morfoloji ve 40 örneklik
deneyden önceye aittir. Güncel uygulama durumu için kod ve son deney raporu
birlikte değerlendirilmelidir. Belgenin normatif kuralları geçerliliğini korur.

Arayüz bu araştırmanın tamamlanma koşulu değildir. Rapor, CSV/JSONL ve
üretilen grafikler inceleme/sunum için yeterlidir. İstenirse ana rapordan sonra
kayıtlı sonuçları okuyan küçük bir görüntüleyici değerlendirilebilir; bunun
için yeni zorunlu iş paketi açılmaz. İP3'te insan incelemesi tamamlandı.
Sıradaki iş protokol ve hesaplama profili kararlarının kaydedilmesidir.

## 3. Takvim ve çalışma biçimi

Tarih baskısı olmadığı belirtildiğinden aşağıdaki süreler iş yükü tahminidir.
Bir odaklı oturum yaklaşık 2–3 saat kabul edilmiştir. Veri incelemesi, model
indirmesi ve insan geri bildirimleri süreyi uzatabilir. Final tarihi öğrenilince
son 2–3 oturum teslim kontrolüne ayrılarak geriye doğru tarihlendirme yapılır.

| Aşama | Tahmini oturum | Önkoşul | Temel çıktı |
| --- | --- | --- | --- |
| A — Başlangıç doğrulaması | 1–2 | Yok | Ortam ve başlangıç kontrol kaydı |
| B — Literatür ve deney protokolü | 2–3 | A kanıtları ve pilot değerlendirmesi | Kaynak matrisi ve iki açık protokol kararı |
| C — Entropy ve sonuç sözleşmesi | 2–3 | A, B'nin metrik kararları | Test edilmiş ölçüm hattı |
| D — 40 örneklik genişletilmiş pilot | 1–2 | C tamamlandı. D5 için B kabulü bekleniyor | Pilot raporu ve devam kararı |
| E — İki veri kümesi | 3–5 | E1–E5 tamamlandı. E6 için ortak kabul ve D5 | İki ayrı sürüm kararı ve manifest |
| F — Deneyler | 1–2 | İlgili E6 kararı, doğrulanmış çalıştırıcı, ortam ve 4/4 kontrol | Küme başına ayrı sonuç arşivi |
| G — Analiz ve sağlamlık kontrolleri | 2–3 | F; analiz iskeleti D'de hazırlanır | Nihai tablo ve grafikler |
| H — Rapor ve teslim kontrolü | 3–4 | Yazım B'de başlar, bulgular G'den gelir | Final raporu ve teslim paketi |

Toplam başlangıç tahmini: 15–24 odaklı oturum. Öncelik, ana kapsamı tamamlamaktır.
Süre daralırsa ikinci model çıkarılır ve veri hedefi gerekçeli biçimde küçültülür;
veri incelemesi ve sonuç doğrulaması korunur.

## 4. Aşamalar ve kabul koşulları

### A — Ortamı ve başlangıç sonuçlarını doğrula

- [x] A1. Mevcut sanal ortamı kontrol et; yoksa repo içinde oluştur. Temel,
  morfoloji ve model bağımlılıklarını ayrı ayrı belirle; kurulu sürümleri kaydet.
- [x] A2. Mevcut testleri çalıştır; gerçek bağımlılıkla çalışan kontroller ile
  atlanan testleri ayırt et. Başarısızlıkları çöz veya açıkça kaydet.
- [x] A3. Mevcut veri, insan onayları, kayıtlı sonuçlar ve CSV/JSONL tutarlılığını
  doğrula. Şemayı deney zarfına değil, ilgili sonuç yüküne uygula.
- [x] A4a. RTX 3060 Laptop için Experiment 002'nin 40/40 uyumunu, güncel
  ortamın karşılaştırılabilir alanlarını ve yedi dosyanın hash'lerini doğrula.
  [Profil ve kanıt sınırı](research_protocol_v0.7.md) §7'de kayıtlı.
- [ ] A4b. K3 ile tek referans kararını kesinleştir. 4070'de cihazlar arası
  tekrar üretim doğrulanmadı. Bu tanının durumu ayrıca izlenir.
- [x] A5. Başlangıç kontrol kaydını ve eski belgelerdeki durum tutarsızlıklarını
  güncelle; eski deney çıktılarını koru.

**Bitti sayılması.** A4 için ekip tek profil kararını kaydeder ve
sınırları belgeler. K3 kabul edilirse 4070 sapmasının kök nedenini bulmak
3060 koşusunu bekletmez. F aşamasındaki gerçek koşu kontrolleri zorunludur.

13 Aralık kontrolü: CUDA kurulumu sonrası 116/116 test geçti, atlanan yok; veri
ve kayıtlı sonuçlar doğrulandı. `.venv` CUDA PyTorch içerir ve yedi model dosyası
doğrulandı. Gerçek GPU tekrarında ilk dört NLL hesabı başarılı, eski referanslarla
karşılaştırma 0/4; kalan 36 örnek çalıştırılmadı. 4070'de sayısal farkın nedeni ve
tam tekrar halen açık. Tolerans ve eski dosyalar değiştirilmedi.

Sonraki ayrı tanıda iki Python sürecinde 40'ar kayıt ölçüldü. Yerel sonuçlar
40/40 aynı; arşiv toleransına uyan kayıt 0/40, en büyük word NLL farkı
0,0171191692 nat. Yerel kararlılık doğrulandı; eski referans kabulü verilmedi.
13 Aralık test takımı 123/123 başarılıydı. Sonraki bütünleştirme kaydı
[19 Aralık kontrolündedir](integration_check_2026-12-19.md). [Pilot tasarım denetimi](validation/pilot_design_audit_2026-12-13.json)
31 tek tokenlı hedefi ve isimlerde aynı kök/prefix çift adayı olmadığını kaydeder.

### B — Literatürü ve deney protokolünü netleştir

- [ ] B1. Konu onayı, grup üyeleri, final tarihi ve varsa teslim şablonunu kaydet.
  Dersin gerektirmediği ek teslimler varsayma.
- [x] B2. Türkçe morfoloji, subword tokenizasyonu ve dil modeli belirsizliği üzerine
  ilgili birincil kaynakları tara. Başlangıç hedefi 6–10 kaynak; her biri için
  bağlantı, yöntem, temel bulgu ve bu çalışmayla ilişkisini kaydet.
- [x] B3. Pilotun ortalama predictive entropy ölçütünü ve token dizisini kaydet.
  Ortak prefix ilk-token dağılımını sabitler. V0.7 taslağı word NLL'yi ana,
  entropy, token başına NLL ve rank'i tamamlayıcı ölçüt olarak öneriyor.
  İki araştırmacının protokol kabulü bekleniyor.
- [x] B4. Baştaki boşluğun dahil olduğu ölçüm aralığını ve ilk tokenın anlamını
  protokole yaz. Entropy, teacher forcing altında ziyaret edilen konumlardaki
  sonraki-token dağılımlarından hesaplanır.
- [x] B5. Karşılaştırma gruplarını tanımla: kök ailesi, bağlam şablonu, karşılaştırma
  grubu ve geçerli çekim biçimleri. İsim/fiil analizlerini ayrı planla.
- [x] B6. Sözcük uzunluğu, token sayısı ve mümkünse sözcük sıklığının nasıl ele
  alınacağını belirle. Güvenilir sıklık verisi yoksa bunu sınırlılık olarak kaydet.
- [x] B7. Sıfır ekli kontrol grubunu karara bağla. İlk tercih mevcut 1–3 ek
  kapsamıdır; sıfır ekli kontrol ancak dilbilgisel karşılaştırılabilirliği ve
  sürümlü veri kapsamı tasarlanırsa eklenir.
- [x] B8. Veri dışlama kuralları, belirsizlik aralıkları, analiz yöntemi ve keşifsel
  analizlerin nasıl etiketleneceğini ana deneyden önce yazılı hale getir.

- [ ] B9. Hilal Ay ve Ceren'in K1–K4 kararlarını aynı metin, hash ve gerçek
  karar zamanlarıyla kaydet. Kaynak matrisinin kapsamını birlikte değerlendir.

19 Aralık güncellemesi: B2 başlangıç taraması 10 birincil kaynağı kapsar;
iddialarda kullanılan eksik Arnett/Bergen §5–6 ve Başar/Bisazza §4–6 yöntem
bölümleri okundu. B3–B8’in yazılı teknik tasarımı
[tarihsel v0.6](research_protocol.md) içinde yer aldı. Güncel öneri v0.7'dir. İşaretler bu tanımların yazıldığını
gösterir; iki ekip üyesinin protokol kabulü veya uygulamanın tamamlandığı anlamına
gelmez. B1 için tarih baskısı ve zorunlu şablon olmadığı kaydedildi; konu onay
kaydı paylaşılmadı. **B aşaması ortak inceleme bitmeden kapanmaz.**

**Metodolojik kontrol:** Aynı prefix için ilk hedef tokenından önceki entropy,
hedef kelime değişse de aynıdır. Tek tokenlı hedefte ortalama entropy de bu değere
eşittir. Bu nedenle aynı bağlamdaki iki hedef arasında ilk-token entropy farkı
beklenmez; bu ölçüt doğrudan hedefin eklerine tepki diye yorumlanmaz. Sonraki
tokenlar, tokenizasyon ve farklı bağlamlar ayrı değerlendirilir. Pilot, bu ölçütün
araştırma sorusuna ne kadar bilgi sağladığını sınar.

**Bilimsel kabul koşulu.** B9 kapsamında iki araştırmacı aynı metni kabul
eder. B1'deki ders bilgileri ayrı izlenir. Örnek incelemesi tekrar açılmaz.

### C — Entropy hesabını ve sürümlü çıktıyı geliştir

- [x] C1. Her hedef konumunda tam sözlük dağılımından
  `H = -sum(p * log(p))` hesapla. NLL ile aynı causal konumları kullan; mevcut
  FP32 log-softmax profilini ve hizalama kapısını koru.
- [x] C2. Token başına entropy ve ortalaması için alanları, sonlu sayı koşullarını,
  hata davranışını ve toleransları belirle. Önceki sonuç sürümleriyle uyumlu,
  açıkça sürümlenmiş yeni çıktı sözleşmesini uygula.
- [x] C3. Şema, doğrulayıcı, deney betiği ve belgeleri birlikte güncelle. Eski NLL
  kayıtlarını entropy ölçülmüş gibi yeniden etiketleme.
- [x] C4. Bilinen dağılımlarla anlamlı testler ekle: uniform dağılımda `log(V)`,
  yoğunlaşmış dağılımda sıfıra yakın değer, doğru causal kaydırma, token sayısı,
  özet tutarlılığı ve hizalama başarısızlığı. NLL regresyonlarını denetle.
- [x] C5. Ortam sürümlerini, veri/model/config kimliklerini kaydet. Genel config
  dosyaları kullanılacaksa gerçekten betiklere bağla ve ayar kaynağını tekleştir.

**Bitti sayılması:** Testler başarılıdır; eski NLL davranışı korunur; yeni sonuçlar
doğrulayıcıdan geçer. Entropy değerleri sayısal toleransla `0..log(V)` aralığındadır.

### D — Mevcut 40 örnekte pilotu çalıştır

- [x] D1. Ayrı bir deney dizininde 40 örneğin entropy ve NLL ölçümlerini al.
- [x] D2. Başarılı, hizalanamayan ve çalışma hatası veren kayıtları say; başarısız
  örnekleri sessizce analizden düşürme.
- [x] D3. Ek sayısı, POS, lemma, kelime uzunluğu ve token sayısına göre dağılımları
  çıkar. Tek tokenlı hedeflerde entropy yorumunu ayrıca kontrol et.
- [x] D4. İlk analiz betiğini ve tanı grafiklerini hazırla; mevcut 40 örneği
  betimsel pilot olarak değerlendir.
- [ ] D5. B9 sonrasında pilotun gerekçelendirdiği iki tasarımı, ölçüt
  hiyerarşisini ve ayrı analiz yöntemlerini kabul edilen sürümle kaydet.

**Bitti sayılması:** Pilot raporu, hata dökümü ve ana deney tasarımına geçiş kararı
vardır. Metrik bilgi vermiyorsa veya gruplar karşılaştırılamıyorsa önce tasarım
düzeltilir; veri sayısı artırılarak bu sorunların çözüldüğü varsayılmaz.

19 Aralık kanıtı: Hilal’in PR #9 ve #10 katkıları;
[Experiment 002](../experiments/experiment_002_nafie_morphology_uncertainty/experiment_report.md),
[v3 sözleşme](data_contract.md) ve
[pilot bilimsel raporu](../results/analysis/experiment_002_nafie_morphology_uncertainty/pilot_scientific_report.md).
C5 için metadata/config kimlikleri mevcut; boş YAML dosyaları ayar kaynağı
olarak kullanılmıyor. D5 ve protokol kabulü tamamlanmadan #4 kapatılmaz.

### E — Çekirdeği ve ek kümeyi ayrı hazırla ve dondur

- [x] E1. Yeni veri sürümü ve grup alanlarını şema/doğrulayıcıyla birlikte uygula.
  Yayımlanmış pilot kayıtları ve kimliklerini yerinde değiştirme.
- [x] E2. Başlangıç bütçesi olarak toplam 200–300 onaylı örneği değerlendir.
  Bu sayı ders şartı veya istatistiksel yeterlilik garantisi değildir. Aynı birkaç
  kökten çok sayıda örnek üretmek yerine kök çeşitliliğini ve grup dengesini gözet.
- [x] E3. İsim/fiil ve ek sayısı düzeylerini mümkün olduğunca dengele; eksik hücreleri
  kaydet. Bağlamları dilbilgisel ve anlamsal uygunluk açısından kontrol et.
- [x] E4. Morfoloji üretimini, alternatif analizlerin korunmasını ve tokenizer
  hizalamasını doğrula. Kaynak, üretim yöntemi ve kullanım izinlerini belgele.
- [x] E5. Her kaydın bağlamını, seçili analizini ve ek sayısını gerçek bir insan
  incelemesinden geçir. Otomatik kontrolü insan onayı olarak işaretleme.
- [ ] E6a. B9 ve D5 sonrası çekirdeğin yedi girdisini, grup üyeliğini ve
  onay bağlarını doğrula. Ayrı dondurma kararıyla manifesti sabitle.
- [ ] E6b. B9 ve D5 sonrası ek kümenin sekiz girdisini, ayrık kökleri,
  iki bağlamı ve karar bağlarını doğrula. Ayrı dondurma kararıyla manifesti sabitle.

**Bitti sayılması:** Bekleyen insan incelemesi yoktur; veri ve grup kontrolleri
başarılıdır; veri açıklaması ve sabit sürüm mevcuttur. İnsan incelemesi yapılmamış
kayıtlar ana deneyin onaylı veri setine girmez.

[V2 aday veri belgesi](controlled_main_dataset.md): 15 isim + 15 fiil kökü,
her birinde 4 biçim × 2 bağlam; 240 adayın tamamı teknik kontrollerden geçti.
E3 ve E5 tamamlandı. E6 kapsamındaki nihai dondurma kararı bekliyor.
Veri onayları protokol kabulü sağlamaz.

[İki küme için ayrı analiz kodu ve tasarım raporları](cohort_analysis.md)
hazırlandı. Ek küme deney çalıştırıcısı ve yöntem onayı bekleniyor. Önerilen
bootstrap birimi çekirdekte kök ailesi, ek kümede iki bağlamı birlikte taşıyan
tam kök çiftidir. Çekirdek çalıştırıcı ayarları yalnız çekirdek veriye bağlıdır.

### F — Çekirdek ve ek küme deneylerini ayrı çalıştır

- [ ] F0a. K4 sonrası çekirdek ayarlarını kabul edilen belgeye, sürüme,
  hash'e ve iki gerçek karara bağla. Mevcut ayar v0.6 taslağındadır.
- [ ] F0b. Ek küme için ayrı çalıştırıcı ve ayar desteğini uygula ve test et.
  U2 yalnız ek küme ölçümünü bekletir.
- [ ] F0c. İlgili E6 ve F0a veya F0b tamamlanınca hazırlık denetimini geçir.
  RTX 3060 Laptop ortamını ve tokenizer kimliklerini doğrula.

Kod hazırlığı: [kontrollü deney çalıştırıcısı](controlled_experiment.md),
çalıştırma config'i, veri/protokol kontrolü, dondurulmuş manifest bağı,
eski dört referans kontrolü ve kalıcı sonuç doğrulaması uygulandı. İlk çalıştırıcı
hazırlığında 196 test geçti. Test çıkarımları sentetiktir. İnsan incelemesi tamamlandı.
Protokol, hesaplama profili ve veri dondurma kararları bekliyor. Bu yüzden aşağıdaki gerçek deney
görevleri tamamlandı işaretlenmez.

- [ ] F1. Dondurulmuş veri, model/tokenizer revizyonları ve protokol kimliğiyle
  çalıştırma ayarlarını sabitle. Her koşuda yeni dizin kullan. Adaylardan
  önce özgün dört kontrolü geçir. Tek hatada aday ölçümlerini durdur.
- [ ] F2. NLL, entropy, hizalama, süre, hata sayıları ve ortam bilgilerini kaydet.
- [ ] F3. Sonuçları veriyle eşleştir; eksik/fazla/yinelenen kayıtları, sonlu değerleri,
  NLL denklemlerini, entropy özetlerini ve JSONL/CSV eşitliğini doğrula.
- [ ] F4. Farklı ek/token sayılarından seçilmiş küçük bir kontrol alt kümesini
  tekrar çalıştır; sayısal toleransları ve sapmaları raporla.

**Bitti sayılması:** Her veri kaydının sonucu veya açık hata durumu vardır;
doğrulama başarılıdır; tekrar üretim komutu ve kullanılan sürümler kayıtlıdır.

### G — Ana analiz ve sağlamlık kontrolleri

[Ayrı analiz yolları](cohort_analysis.md) çekirdekte `analyze_controlled_pairs.py`,
ek kümede `analyze_supplementary_pairs.py` ile uygulanır. Tasarım raporları
hazır. Eksik aileler ve çiftler ilgili özette ayrı listelenir. Gerçek ana ölçüm olmadığı için aşağıdaki
sonuç görevleri kapatılmaz. [Yöntem ve insan incelemesi](paired_analysis_and_shared_review.md).

- [ ] G1. POS, ek sayısı, kök ve token sayısı grupları için örnek sayıları,
  dağılımlar ve hizalama başarı oranlarını raporla.
- [ ] G2. Kabul edilen yöntemi her arşive ayrı uygula. V0.7 önerisinde
  çekirdekte tam aile, ek kümede tam çift örneklenir. İki bağlam birlikte
  kalır. 5.000 tekrar, tohum 20261213 ve %95 yüzdelik aralık önerilir.
  Eksik birimleri ve gerekçeleri raporla. İki tam birimin altında aralık yok.
- [ ] G3. NLL ve entropy sonuçlarını ayrı yorumla. Korelasyon varsa keşifsel
  gösterge olarak sun; tek başına nedensel açıklama yapma.
- [ ] G4. Sözcük uzunluğu ve token sayısını dikkate alan analizleri karşılaştır.
  Token sayısının olası bir ara mekanizma olduğunu da tartış; ayarlanmış ve
  ayarlanmamış sonuçların farklı sorulara cevap verdiğini belirt.
- [ ] G5. İsim/fiil ayrımı, tek/çok tokenlı hedefler, karşılaştırma grupları ve
  başarısız hizalanan örnekler için duyarlılık incelemesi yap. Sonuç sonrası
  eklenen analizleri keşifsel olarak etiketle.
- [ ] G6. Tek komutla üretilebilen tablo ve grafikler hazırla: veri dağılımı,
  ek sayısına göre entropy/NLL, token parçalanması ve grup içi karşılaştırmalar.

**Bitti sayılması:** Her bulgu bir tablo/grafik ve onu üreten kodla izlenebilir;
örnek sayıları, eksikler ve sınırlılıklar görünürdür. Olumsuz veya belirsiz
bulgular rapordan çıkarılmaz.

### H — Proje raporunu ve final paketini tamamla

- [ ] H1. Giriş, ilgili çalışmalar, veri, yöntem, deneyler, bulgular, tartışma,
  sınırlılıklar, sonuç ve kaynakça bölümlerini tamamla.
- [ ] H2. Zorunlu şablon olmadığı için tutarlı bir proje raporu düzeni kullan.
  Başlık ve özeti gerçek bulgularla uyumlu hale getir; makale biçimi ekip tercihidir.
- [ ] H3. Kaynakların bağlantılarını ve bibliyografik bilgilerini doğrula; atıfların
  ilgili iddiayı desteklediğini kontrol et. Veri/model kaynaklarını belirt.
- [ ] H4. Bağımlılıkları ve kurulum/çalıştırma/analiz komutlarını belgele. Kullanılan
  sürümleri sabitle; model ağırlıklarını ve sanal ortamı teslim paketine ekleme.
- [ ] H5. Testleri ve veri/sonuç doğrulamalarını son değişikliklerden sonra çalıştır.
  Mümkünse temiz ortamdan kurulum ve küçük bir tekrar üretim kontrolü yap;
  yapılamayan kontrolü açıkça belirt.
- [ ] H6. Makaledeki sayıları çıktı dosyalarıyla karşılaştır; PDF, şekil, tablo,
  Türkçe karakter, atıf ve dosya açılma kontrollerini yap.
- [ ] H7. Grup üyelerinin son okumasını tamamla; PDF ve istenen ek dosyaları dersin
  teslim kanalına hazırla. Gerçek teslim yapıldığında tarih ve kanalı kaydet.

**Bitti sayılması:** Son proje raporu ve tekrar üretim dosyaları hazırdır;
tamamlanmamış ana iş yoktur. Teslime hazır olma ile gerçek teslim ayrı kaydedilir.

## 5. İsteğe bağlı genişletmeler

Ana kapsam H aşamasına kadar tamamlanmadan aşağıdaki işler öncelik almaz:

- [ ] X1. İkinci bir modelde aynı protokolü çalıştır. Önce tokenizer hizalamasını
  doğrula; model başına kapsama oranını ve ortak örnek alt kümesini raporla.
  Farklı tokenizerların ham entropy/NLL ölçeklerini eşdeğer varsayma.
- [ ] X2. Sıfır ekli kontrol veya ek türü odaklı yeni alt deney tasarla.
- [ ] X3. Bulgular ve ekip isteği uygunsa danışmanla konferans/dergi sürümünü planla.

## 6. İş paketleri ve bağımlılıklar

A–H aşamaları ayrıntılı kabul kontrol listesidir. GitHub takibinde bunlar beş
iş paketinde gruplanır; her kutu için ayrı issue açılmaz. Önceki tamamlanmış
Hilal çalışmaları yeni bir açık issue olarak tekrar listelenmez.

| Paket | Bu plandaki kapsam | Önkoşul / kapanış koşulu |
| --- | --- | --- |
| [İP1 — Araştırma protokolü ve başlangıç doğrulaması](https://github.com/hillalay/turkish-morph-uncertainty/issues/3) | A + B | A4b ve B9 için aynı v0.7 metni üzerinde iki açık karar |
| [İP2 — Entropy ölçümü ve genişletilmiş pilot](https://github.com/hillalay/turkish-morph-uncertainty/issues/4) | C + D | Pilot tamamlandı. D5 için İP1 kabulü |
| [İP3 — Kontrollü ana veri seti](https://github.com/hillalay/turkish-morph-uncertainty/issues/5) | E | İnsan kararları tamam. B9 ve D5 sonrası E6a ve E6b ayrı |
| [İP4 — Ana deney ve istatistiksel analiz](https://github.com/hillalay/turkish-morph-uncertainty/issues/6) | F + G | D5 ve ilgili E6, F0a veya F0b, ardından F0c. Ayrı analizler |
| [İP5 — Akademik makale ve final teslim paketi](https://github.com/hillalay/turkish-morph-uncertainty/issues/7) | H | Erken yazım İP1 ile başlar; sonuçlar ve kapanış İP4'e bağlıdır |

Pilot ve iki adayın teknik hazırlığı tamamlandı.
Makalenin giriş, ilgili çalışmalar ve yöntem bölümleri deney sonucu beklemez.
Bu tablo yerel bağımlılıkları gösterir. GitHub durumları değiştirilmedi.

Kişi ataması ve süreler ekipçe kararlaştırılır. Her pakette uygulayan kişinin
yanında diğer ekip üyesinin sonuç incelemesi beklenir; mevcut insan onayları
korunur, yeni onaylar yalnız gerçek incelemeyle kaydedilir.

## 7. İş takibi ve sıradaki adım

| Alan | Güncel değer |
| --- | --- |
| Aktif aşama | B/D5 protokol ve E6 veri dondurma hazırlığı |
| İlk görev | Protokol/metrik ve hesaplama profili kararlarını kaydet |
| Takvim | Kullanıcıya göre tarih baskısı yok; kesin gün kaydedilmedi |
| Grup üyeleri / iş dağılımı | Hilal Ay ve Ceren (`cerentolunay`); paket atamaları ekipçe belirlenecek |
| Konu onayı / makale şablonu | Onay kaydı paylaşılmadı; zorunlu makale biçimi/şablonu yok |
| Veri büyüklükleri | Çekirdek 240/240, ek küme 140/140 onaylı. Her ikisi de aday |
| Tamamlanan yeni aşama | C1–C5, D1–D4: v3 ölçüm hattı, 40/40 entropy pilotu, keşifsel analiz ve 11 grafik |

Yerel ilerleme: [başlangıç doğrulaması](baseline_check.md),
[10 kaynaklık literatür değerlendirmesi](literature_review.md),
[protokol v0.7](research_protocol_v0.7.md) ve [proje raporu taslağı](../paper/outline.md).
Kullanılan iddialar için hedefli yöntem okumaları tamamlandı. Protokolün ekip
kabulü bekleniyor; yazılı taslak B aşamasının kapandığı anlamına gelmez.

### İP1 / #3 alt görevlerinin yerel kanıtı

| Alt görev | Durum | Kanıt / kalan iş |
| --- | --- | --- |
| Ortam, GPU ve mevcut testler | Kontrol edildi | [19 Aralık bütünleştirme kaydı](integration_check_2026-12-19.md); tarihsel 123 test kaydı ayrıca korunuyor |
| Veri, insan onayları ve baseline | Kısmi | 3060 pilotları 40/40 eşleşti. 4070 tanısında yerel 40/40 eşleşti, arşiv toleransında 0/40 |
| Başlangıç literatürü | İlk kapsam ve hedefli ek okumalar tamamlandı | 10 kaynak, yöntem bölümleri ve yakın Türkçe çalışma; ekip değerlendirmesi bekliyor |
| Soru ve metrik tanımları | Yazıldı, incelemede | v0.7 önerisi. Entropy/rank v3 ile kodlandı ve pilotta çalıştırıldı |
| İlk-token ve tek/çok token yorumu | Yazıldı, incelemede | Matematiksel eşitlik ve sayısal kontrol ayrıldı |
| Kök/bağlam grupları ve kontrol değişkenleri | Yazıldı, incelemede | 240 çekirdek ve 140 ek kayıt iki ayrı onaylı aday kümede |
| Sıfır ek, dışlama ve bağımlı gözlem analizi | Yazıldı, incelemede | Sıfır ek kapsam dışı. Aile ve çift düzeyinde ayrı bootstrap önerisi |
| Ders bilgisi ve yazı iskeleti | Kısmi | Güncel esneklik bilgisi kaydedildi; giriş/ilgili çalışmalar/yöntem taslağı var; konu onay belgesi paylaşılmadı |

Yerel kayıt GitHub issue kutularının güncellendiği anlamına gelmez. İP1 kapanışı
için donanımlar arası referans/profil kararı ve Hilal/Ceren inceleme kaydı açık.
İncelemeye sunulan kararlar [kısa inceleme formunda](protocol_review.md) bir aradadır.

Her aşama sonunda bu belgedeki kutular gerçek kontrol çıktısına göre güncellenir.
Çalıştırılmamış kontrol veya yapılmamış insan incelemesi tamamlandı sayılmaz.
Kod, veri, metrik veya protokol değişirse etkilenen sonraki kontroller tekrarlanır.
