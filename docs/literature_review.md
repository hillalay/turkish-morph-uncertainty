# Literatür değerlendirmesi — İP1

Tarih: 13 Aralık 2026. Durum: **10 birincil kaynak; seçili yöntem bölümleri ve
yakın Türkçe çalışma karşılaştırması eklendi, ekip incelemesi bekliyor**.
Tarama kapsamlı veya sistematik literatür taraması olarak sunulmaz.

İlk sekiz kaynağın yayın bilgileri ve özetleri yayıncı sayfalarından kontrol edildi.
Başar ve Bisazza (2026) ile Arnett ve Bergen (2025) eklendi. Oflazer/Kuruöz ve
Malinin/Gales'in önceki PDF incelemesine ek olarak aşağıda belirtilen beş
çalışmanın seçili PDF bölümleri okundu. Bütün makalelerin bütün deneyleri
incelenmiş değildir; okuma kapsamı ayrıca belirtilir. Proje çıkarımları ekibin
yorumudur, Nafie deneyimiz için doğrudan doğrulama sayılmaz.

## Kaynak matrisi

| Kaynak | Yöntem / gözlem | Projeye katkısı ve aktarım sınırı |
| --- | --- | --- |
| Kemal Oflazer ve İlker Kuruöz (1994), [Tagging and Morphological Disambiguation of Turkish Text](https://aclanthology.org/A94-1024/), ANLP, 144–149; DOI: 10.3115/974358.974391 | Türkçe için iki düzeyli morfolojiye dayalı etiketleme ve bağlam kısıtlarıyla morfolojik belirsizliği giderme. Aynı yüzey biçiminin farklı çözümlemelerini örnekler. | Yüzey kelimesinden tek bir analizin kendiliğinden seçilemeyeceğini tartışmak için temel kaynak. Projede alternatifleri koruma ve bağlamsal insan incelemesi kararına dayanak sağlar. Zeyrek'in bu projedeki sürümünün doğruluk ölçümü değildir. |
| Ryan Cotterell, Christo Kirov, Mans Hulden ve Jason Eisner (2019), [On the Complexity and Typology of Inflectional Morphological Systems](https://aclanthology.org/Q19-1021/), TACL 7, 327–342; DOI: 10.1162/tacl_a_00271 | 36 dilde çekim paradigmalarını inceler; yüzey biçimlerinin lemmadan birlikte tahmin edilmesine dayalı koşullu entropy ile düzensizliği ölçer. | Morfolojik karmaşıklığı yalnız ek sayısıyla eşitlememek için kavramsal dayanak. Paradigma entropisi ile bizim bir dil modelinin hedef token konumlarındaki entropy ortalamamız farklı niceliklerdir. |
| Sabrina J. Mielke, Ryan Cotterell, Kyle Gorman, Brian Roark ve Jason Eisner (2019), [What Kind of Language Is Hard to Language-Model?](https://aclanthology.org/P19-1491/), ACL, 4975–4989; DOI: 10.18653/v1/P19-1491 | 69 dilde dil modelleme zorluğunu karşılaştırır; eşlenik örnekler ve karma etkilerle içerik farklarını ele alır. Daha geniş örnekte önceki morfolojik karmaşıklık gözlemini yeniden üretemediğini bildirir. | Ek sayısıyla model zorluğu arasında zorunlu, tek yönlü ilişki varsaymamak; içerik ve gözlem bağımlılığını kontrol etmek için önemli. Çapraz dil düzeyindeki sonuç doğrudan Türkçede kelime çekimleri düzeyine taşınamaz. |
| Kaj Bostrom ve Greg Durrett (2020), [Byte Pair Encoding is Suboptimal for Language Model Pretraining](https://aclanthology.org/2020.findings-emnlp.414/), Findings EMNLP, 4617–4624; DOI: 10.18653/v1/2020.findings-emnlp.414 | BPE ve unigram tokenizasyonunu İngilizce/Japonca masked LM ön eğitimi ve sonraki görevlerde karşılaştırır; unigram parçalarının morfolojiyle daha yakın hizalanabildiğini bildirir. | Morfem sayısı ile subword sayısının ayrı değişkenler olmasını gerekçelendirir. Nafie tokenizer'ını değiştirme veya Türkçe için unigramın üstünlüğünü kanıtlama sonucu çıkarılmaz. |
| Phillip Rust, Jonas Pfeiffer, Ivan Vulić, Sebastian Ruder ve Iryna Gurevych (2021), [How Good is Your Tokenizer? On the Monolingual Performance of Multilingual Language Models](https://aclanthology.org/2021.acl-long.243/), ACL-IJCNLP, 3118–3135; DOI: 10.18653/v1/2021.acl-long.243 | Dokuz dil ve beş görevde tek/çok dilli modelleri ve kontrollü tokenizer seçimlerini inceler; eğitim verisi yanında tokenizer'ın da görev performansına etkisini gösterir. | Token parçalanmasını ve dile özgü sözlük temsilini analizde görünür tutmayı destekler. Tokenizer başına ham NLL veya entropy'nin aynı ölçek olduğu anlamına gelmez; bizim çalışmamız tokenizer değiştirmeyecek. |
| Craig W. Schmidt ve diğerleri (2024), [Tokenization Is More Than Compression](https://aclanthology.org/2024.emnlp-main.40/), EMNLP, 678–702; DOI: 10.18653/v1/2024.emnlp-main.40 | PathPiece ile sabit sözlük altında az tokenlı bölümlemeyi sınar; 64 dil modeli üzerinden az token sayısının tek başına daha iyi sonraki görev performansı sağlamadığını bildirir. | Token sayısını başarı veya belirsizliğin tek açıklaması olarak ele almamak için kaynak. Ek sayısı, token sayısı ve bağlamın ayrı raporlanması proje tasarımına yönelik çıkarımdır. |
| Chuan Guo, Geoff Pleiss, Yu Sun ve Kilian Q. Weinberger (2017), [On Calibration of Modern Neural Networks](https://proceedings.mlr.press/v70/guo17a.html), ICML / PMLR 70, 1321–1330 | Görüntü/belge sınıflandırmada tahmin güveni ve gerçek doğruluk ilişkisinin kalibrasyonunu inceler; temperature scaling dahil yöntemleri değerlendirir. | Düşük entropy veya yüksek güveni otomatik olarak doğruluk saymamak için kavramsal kaynak. Bu projede kalibrasyon deneyi veya temperature scaling uygulanmış değildir; makale doğrudan token entropy metriğinin doğrulaması değildir. |
| Andrey Malinin ve Mark Gales (2018), [Predictive Uncertainty Estimation via Prior Networks](https://proceedings.neurips.cc/paper/2018/hash/3ea2db50e62ceefceaf70a9d9a56a6f4-Abstract.html), NeurIPS 31 | Model, veri ve dağılım kaynaklı belirsizliği ayıran Prior Networks çerçevesini sınıflandırma/OOD deneylerinde inceler. | Tek bir sabit LLM'nin sonraki-token dağılım entropisini bütün belirsizlik türleriyle eşitlememek için kaynak. Proje parametre posterioru, epistemik belirsizlik ayrıştırması veya OOD başarısı ölçmüyor. |
| Ezgi Başar ve Arianna Bisazza (2026), [A Morphology-Aware Evaluation of Turkish Syntax in Large Language Models](https://aclanthology.org/2026.sigturk-1.9/), SIGTURK, 95–102 | TurBLiMP üzerinde beş model; morfem/subword sayısı, uzunluk, morfolojik hizalama ve morfem dengesini inceler. Bazı modellerde morfem dengesinin değerlendirmeyi etkilediğini gösterir. | Doğrudan yakın çalışma. Bizim hedefimiz sözdizimsel kabul edilebilirlik doğruluğu yerine onaylı hedef biçimlerde NLL ve teacher-forced predictive entropy'dir. Kontrol değişkenleri ortak olsa da ölçülen sonuç farklıdır. |
| Catherine Arnett ve Benjamin K. Bergen (2025), [Why do language models perform worse for morphologically complex languages?](https://aclanthology.org/2025.coling-main.441/), COLING, 6607–6623 | Morfolojik tipolojiye göre model performansını, tokenizer hizalamasını ve eğitim verisi ölçeklerini karşılaştırır; MorphScore'u sunar. | Diller arası tipoloji sonucunu Türkçede ek sayısına doğrudan taşımamayı ve token/veri ölçüm birimini açık tutmayı gerektirir. MorphScore bizim metrik veya uygulamamız değildir. |

## Seçili PDF okumaları ve iddia izi

Sayfa numaraları yayın sayfasıdır; parantez içinde PDF sayfası verilmiştir.
Bu kayıtlar okunan bölümleri gösterir, tam makale incelemesi iddiası değildir.

| Kaynak | Okunan bölüm / sayfa | Protokole aktarım ve sınır |
| --- | --- | --- |
| Başar ve Bisazza (2026) | Giriş ve §3, s.95–96 (PDF 1–2); 19 Aralık ek okuması: §4–6 ve sınırlılıklar, s.97–101 (PDF 3–7) | Beş model ve Türkçe minimal çiftler bizim tek-model hedef-token tasarımından farklıdır. Ek, token ve karakter sayısı birlikte kaydedilir; morfem tercihleri denetlenir. §4’te beş model için ayrı doğrusal regresyonun çıktısı kabul edilebilir/edilemez cümlelerin log olasılık farkı; açıklayıcılar karakter, sözcük, subword ve morfem sayısı farklarıdır. §5’te dört ek ailesinden 400 kurulu biçim ve dört hizalama ölçütü kullanılır. §6’da altı olgu için morfem alternatifleri 1:1 dengelenir; Tablo 2 bağımsız örneklem t-testleri verir. Entropy ölçümü değildir; Türkçe ve beş model kapsamı korunur. |
| Arnett ve Bergen (2025) | §3.3–3.4, s.6610–6611 (PDF 4–5); §4.1/4.3, s.6611–6612 (PDF 5–6); 19 Aralık ek okuması: §5–6 ve sınırlılıklar, s.6612–6616 (PDF 6–10) | Eğitim verisinin tokenla eşitlenmesi ile başka birimlerle eşitlenmesi aynı değildir. Bu projede dil/model karşılaştırması yapılmayacak. §5’te 63 dilde eşlenik FLORES-200 metinleriyle CTC ve token frekansının Rényi entropisi (α=2,5) incelenir. Karma modelde morfolojik tip, Rényi ve CTC sabit; model büyüklüğü rastgele kesişimdir. Bu Rényi ölçüsü bizim next-token entropy’miz değildir. §6’da eğitim baytlarını eşitleme sonrası farkın istatistiksel olarak saptanmaması evrensel eşdeğerlik veya nedensellik kanıtı sayılmaz. Bu deneyler burada yeniden üretilmedi. |
| Mielke ve diğerleri (2019) | §2.3 ve §3 başlangıcı, s.4977–4978 (PDF 3–4) | Karakter/BPE modelleri ve cümle şaşırtıcılığını eşlenik gözlemlerle toplama yaklaşımı incelendi. Bizde de kök/bağlam tekrarları bağımsız örnek sayılmayacak. Karma modelin bütün türetimleri incelenmiş sayılmaz. |
| Cotterell ve diğerleri (2019) | §2.2.1–2.2.2, s.328–329 (PDF 2–3) | Paradigmanın ayrı yüzey biçimleriyle büyüklüğü ve düzenliliği ayrılır. Biz yalnız açık çekim segmentlerini sayıyoruz; paradigma entropisini ölçmüyoruz. Tahmin modelinin tüm uygulama ayrıntıları henüz incelenmedi. |
| Rust ve diğerleri (2021) | §3.1, s.3120–3121 (PDF 3–4); tokenizer tanıları, s.3122 (PDF 5) | Dokuz dil/beş görev çerçevesi ile kelime başına subword sayısı ve parçalanan kelime oranı ayrımı okundu. Bizim veri özetinde tek/çok tokenlı hedef ayrımı bulunacak; görev başarısıyla entropy eşitlenmeyecek. |

## Yakın çalışma karşısında araştırmanın konumu

Başar ve Bisazza (2026) nedeniyle "Türkçede morfoloji ve tokenizasyon etkisini ilk
kez inceliyoruz" iddiası kurulamaz. Bu projenin hedef katkısı, açık çekim sayısına
göre düzenlenmiş ve insan tarafından incelenmiş hedeflerde **NLL ile dağılım
entropy'sini birlikte ve birbirinden ayrı yorumlayarak** incelemektir. Kontrollü
kök/bağlam karşılaştırmaları ve ölçüm kayıtları bunun bir parçasıdır.

Bu fark bir **konumlandırma önerisidir**; alanın tamamında ilk olma veya yayın
özgünlüğü garantisi değildir. Sonuçlarda güçlü bir ilişki bulunması da projenin
başarı koşulu değildir. Yakın çalışma, "daha fazla ek mutlaka daha fazla
belirsizlik demektir" varsayımını doğrulayan kaynak olarak kullanılmaz.

## Araştırma protokolüne ilk etkiler

Bu bölüm kaynaklardan yapılan proje çıkarımlarını özetler; henüz ana deneyin
dondurulmuş analiz protokolü değildir.

1. Ek sayısı, kapsamı açık ve sınırlı bir morfolojik göstergedir; paradigma
   karmaşıklığı veya bütün dilin karmaşıklığı ile aynı kavram değildir.
2. Morfoloji çözümleyicisinin alternatifleri, seçilmiş bağlamsal yorum ve insan
   incelemesi ayrı kaydedilmelidir.
3. Token sayısı ve sözcük uzunluğu, ek sayısıyla birlikte raporlanmalıdır;
   tokenizer parçalarının morfem sınırları olduğu varsayılmamalıdır.
4. Kök, bağlam ve tekrarlanan şablon bağımlılığı dikkate alınmalıdır. İlişkinin
   yönü veya varlığı baştan sonuç olarak yazılmamalıdır.
5. Hedef NLL'si, sonraki-token entropy'si, doğruluk ve epistemik belirsizlik
   birbirinden ayrı yorumlanmalıdır.

## Tamamlanmayı bekleyen inceleme

- [x] İlk yakın Türkçe çalışma taramasını yap ve konumlandırmayı güncelle.
- [x] Beş ilgili kaynağın seçili yöntem/ölçüm bölümlerini sayfa iziyle karşılaştır.
- [x] Yukarıdaki yöntem iddialarını okunan bölümlerle eşleştir; kapsam sınırını kaydet.
- [x] Kullanılan yöntem iddiaları için Arnett/Bergen §5–6 ve Başar/Bisazza §4–6 okumalarını 19 Aralık’ta tamamla; tüm makalelerin eksiksiz okunduğu iddiası kurma.
- [ ] Kaynak matrisini diğer ekip üyesiyle değerlendir ve protokol kararlarını
  ayrı belgeye geçir.
