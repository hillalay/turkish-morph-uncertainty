# Türkçe çekim biçimlerinde sözcük maliyeti ve tahmin belirsizliği

**Nafie-473M ve BERTurk karşılaştırması · Deney 005–007 · 25 Aralık 2026**

> Aynı kök ve ön bağlam içinde incelenen altı çekim karşıtlığının tümünde, daha fazla açık çekim eki taşıyan biçimin ortalama sözcük maliyeti her iki modelde de arttı. Buna karşılık ortalama entropi değişiminin yönü altı karşıtlığın dördünde örtüştü. Modelin gözlenen biçime verdiği desteğin azalması, tahmin dağılımının her durumda daha belirsiz hâle geldiği anlamına gelmedi.

## Yöntem

### Araştırma tasarımı

Nafie-473M için tamamlanan v0.7 analizinin ardından, gözlenen değişim yönlerinin Türkçe bir maskeli dil modelinde de görülüp görülmediğini araştırdık. Bu çalışma **sonradan eklenen keşifsel bir analizdir**. BERTurk tahminlerini üretmeden önce ek analiz planını zaman damgası ve SHA-256 özetiyle sabitledik. Bu sırada Nafie bulguları, BERTurk sözlüğüyle yapılan ön tokenizasyon denetimi ve bazı Nafie alt küme özetleri biliniyordu. İlk protokoldeki insan onayları dondurulmuş girdilere ilişkindir. Ek aşama için bağımsız bir ön kayıt veya yeni insan onayı iddiasında bulunmuyoruz.

Ana kümede 15 isim ve 15 fiil kökünün her biri için dört biçim ve iki ön bağlam kullandık (240 kayıt). İsimlerde yönelme durumu sabitken sayı ve birinci tekil kişi iyeliği, geçmiş zamanlı fiillerde kişi sabitken olumsuzluk değişti. Dört isim ve iki fiil karşıtlığının her biri 15 ailede ve iki bağlamda gözlendi (180 yönlü karşılaştırma). Ek kümede her biri iki ayrı kökten oluşan 35 çiftin iki biçimini iki bağlamda değerlendirdik (140 kayıt). Kümeleri ayrı analiz ettik. Ek kümede sözcük uzunluğu ve token sayısı eşleştirilirken kök değiştiği için bu iki tasarım farklı sorulara yanıt verir.

### Puanlama ve bağlam erişimi

Nafie-473M için deney 003 ve 004'te arşivlenen sözcük negatif log-olabilirliğini (NLL) kullandık. Model, gerçekleşmiş önceki tokenlara dayanarak bir sonraki tokenı tahmin eder. Hedefin başındaki ayırıcı boşluk da ölçülen diziye dahildir. BERTurk için büyük ve küçük harf ayrımını koruyan 32.000 birimli WordPiece sözlüğüyle aynı ön bağlamı ve yüzey biçimini işledik. Hedef sonrasına sözcük veya noktalama eklemedik.

[Kauf ve Ivanova (2023)](https://aclanthology.org/2023.acl-short.80/) tarafından önerilen **PLL-word-l2r** yöntemini yalnız hedef sözcüğe uyguladık. K parçalı hedefte i. adımda önceki parçaları gerçek değerleriyle gösterip i. parçadan son parçaya kadar tüm konumları maskeledik. İlk kalan maskede gerçek parçanın log olasılığını okuduk. Örneğin “evlerime” sözcüğü “evleri” ve “##me” olarak bölündü. İlk tahminde iki maske, ikinci tahminde “evleri” ve bir maske kullandık. Özel tokenları puanlamadık.

BERTurk maliyetini **−PLL = −Σᵢ ln pᵢ(tᵢ)** olarak hesapladık. Çift yönlü dikkat sayesinde BERTurk sağda kaç maske kaldığını ve dizi sonunu görür. Sağdaki gerçek parçalar gizli olsa da bu bilgi hedefin parça sayısını açığa çıkarır. Nafie'nin soldan sağa olasılık ayrıştırması böyle bir uzunluk bilgisi içermez. İki puanlama kuralı farklı koşullara dayanır. Bu nedenle ham puanları, modeller arası puan farklarını veya oranlarını başarı ölçütü olarak kullanmadık.

İkincil ölçütler, her sözcüğün maliyetinin kendi token sayısına bölümü ve hedef konumlarındaki tam sözlük entropilerinin ortalamasıdır. Her konumda H = −Σᵥ p(v) ln p(v) hesapladık. Nafie'de 65.536 olası sonraki token, BERTurk'te 32.000 olası maske yanıtı vardır. Entropi dağılımın yaygınlığını, sözcük maliyeti ise gerçekleşen hedefin desteğini ölçer.

### Etki büyüklüğü ve belirsizlik

Her bağlamda daha çok ekli biçimin değerinden daha az ekli biçimin değerini çıkardık. İki bağlam farkını aile veya kök çifti içinde ortaladık. Model içi etki büyüklüğü Δ, bu birim ortalamalarının eşit ağırlıklı ortalamasıdır. Her karşıtlık için aileleri veya kök çiftlerini yerine koyarak 5.000 kez yeniden örnekledik. Aynı birimin iki bağlamını birlikte tuttuk. %95 güven aralığını (GA) bootstrap ortalamalarının 2,5 ve 97,5 yüzdeliklerinden doğrusal enterpolasyonla hesapladık. v0.7'deki 20261213 başlangıç değerini ve karşıtlık bazındaki çekim düzenini koruduk.

Tablolarda **n** aile veya kök çifti sayısını, **uyum** ise iki modelde birim düzeyindeki farkları aynı yönde ve sıfırdan farklı olan birimlerin sayısını gösterir. Sıfırlar paydada kalır. Köşeli parantezler %95 GA'yı gösterir. Aralıklar karşıtlık bazındadır. Çoklu karşılaştırma düzeltmesi yapmadık. Aynı aile birden fazla satırda yer aldığından satırları bağımsız doğrulamalar olarak saymadık. Aralıkların örtüşmesinden modeller arası fark testi çıkarmadık.

## Ana küme bulguları

**Tablo 1. Aynı kök içinde sözcük maliyeti değişimi (nat). Nafie için Δ NLL, BERTurk için Δ negatif PLL.**

| Karşıtlık | Ek | n | Nafie-473M | BERTurk | Uyum |
| --- | --- | --- | --- | --- | --- |
| Çoğul · iyeliksiz | 1→2 | 15 | +4,56 [+3,81 – +5,37] | +4,42 [+3,72 – +5,21] | 15/15 |
| Çoğul · iyelikli | 2→3 | 15 | +5,48 [+4,03 – +7,03] | +3,58 [+2,75 – +4,49] | 15/15 |
| İyelik · tekil | 1→2 | 15 | +5,41 [+4,44 – +6,42] | +5,75 [+4,58 – +6,92] | 15/15 |
| İyelik · çoğul | 2→3 | 15 | +6,33 [+5,25 – +7,48] | +4,91 [+4,03 – +5,74] | 15/15 |
| Olumsuzluk · 3. tekil | 1→2 | 15 | +3,75 [+2,60 – +4,81] | +5,32 [+3,80 – +6,80] | 15/15 |
| Olumsuzluk · 1. tekil | 2→3 | 15 | +4,62 [+3,86 – +5,36] | +7,69 [+5,94 – +9,38] | 15/15 |

Altı karşıtlığın tamamında her iki modelin ortalama maliyet farkı pozitifti ve her aralığın alt sınırı sıfırın üzerindeydi. Karşıtlık başına 15 ailenin tümünde değişimin yönü iki modelde örtüştü. Bu uyum, her ailede maliyetin arttığı anlamına gelmez. Üçüncü tekil kişi olumsuzluğunda “bildi → bilmedi” geçişinde iki bağlamın ortalaması her iki modelde de negatifti. Diğer 14 ailede iki modelde de artış gözlendi.

![Ana ve ek kümelerde sözcük maliyetinin model içi değişimi](cost.png)

*Şekil 1. İşaretler birim ortalamalarının ortalamasını, çizgiler kümeli bootstrap %95 GA'yı gösterir. Parantez içinde birim sayıları verilmiştir. Üstte aynı köklü, altta iki modelde de eşleşen farklı köklü karşılaştırmalar yer alır. Panellerin yatay ölçekleri farklıdır. Her paneldeki değişim kendi sıfırına göre yorumlanır.*

**Tablo 2. Ana kümede token başına maliyet değişimi (nat/token).**

| Karşıtlık | Ek | n | Nafie-473M | BERTurk | Uyum |
| --- | --- | --- | --- | --- | --- |
| Çoğul · iyeliksiz | 1→2 | 15 | +0,89 [−0,77 – +2,54] | +0,60 [−0,53 – +1,63] | 4/15 |
| Çoğul · iyelikli | 2→3 | 15 | +2,35 [+1,44 – +3,26] | +1,49 [+1,09 – +1,88] | 15/15 |
| İyelik · tekil | 1→2 | 15 | −1,27 [−2,22 – −0,04] | +0,81 [−0,04 – +1,68] | 8/15 |
| İyelik · çoğul | 2→3 | 15 | +0,20 [−1,20 – +1,52] | +1,70 [+0,75 – +2,53] | 10/15 |
| Olumsuzluk · 3. tekil | 1→2 | 15 | +0,92 [−1,07 – +2,64] | +1,88 [+1,12 – +2,69] | 11/15 |
| Olumsuzluk · 1. tekil | 2→3 | 15 | +1,06 [+0,0017 – +2,22] | +2,33 [+1,45 – +3,26] | 11/15 |

Token başına ortalama değişim altı karşıtlığın beşinde aynı yöndeydi. Tekil isimlere iyelik eklendiğinde Nafie'de ortalama azaldı ve aralık sıfırın altında kaldı. BERTurk'te ortalama pozitifti ancak aralık sıfırı içerdi. İyeliksiz çoğullaştırmada iki ortalama da pozitif olmasına rağmen aile düzeyinde yalnız 4/15 işaret örtüştü. Bu nedenle ortalama yönü ile birim düzeyindeki tutarlılığı ayrı değerlendirdik.

**Tablo 3. Ana kümede hedef konumlarının ortalama entropi değişimi (nat/token).**

| Karşıtlık | Ek | n | Nafie-473M | BERTurk | Uyum |
| --- | --- | --- | --- | --- | --- |
| Çoğul · iyeliksiz | 1→2 | 15 | −0,65 [−1,10 – −0,25] | −0,29 [−0,48 – −0,11] | 1/15 |
| Çoğul · iyelikli | 2→3 | 15 | +0,46 [+0,14 – +0,81] | −0,04 [−0,20 – +0,08] | 5/15 |
| İyelik · tekil | 1→2 | 15 | −0,99 [−1,38 – −0,63] | −0,39 [−0,58 – −0,19] | 10/15 |
| İyelik · çoğul | 2→3 | 15 | +0,12 [−0,23 – +0,52] | −0,14 [−0,32 – +0,01] | 5/15 |
| Olumsuzluk · 3. tekil | 1→2 | 15 | −0,43 [−0,71 – −0,17] | −0,19 [−0,67 – +0,28] | 4/15 |
| Olumsuzluk · 1. tekil | 2→3 | 15 | −0,08 [−0,50 – +0,35] | −0,79 [−1,52 – −0,03] | 7/15 |

İyeliksiz çoğullaştırmada ve tekilde iyelik eklenirken iki modelde de ortalama entropi azaldı ve aralıklar sıfırın altında kaldı. İyeliksiz çoğullaştırmada 15 ailenin 14'ünde en az bir modelin entropi farkı sıfırdı. Bu nedenle tablodaki 1/15 uyum, kalan 14 ailenin zıt yönlerde değiştiği anlamına gelmez. İyelikli çoğullaştırmada ve çoğulda iyelik eklenirken Nafie'nin ortalaması pozitif, BERTurk'ünki negatifti. Bu iki karşıtlıkta BERTurk aralıkları sıfırı içerdi. Dolayısıyla işaret ayrışması, modellerin güvenilir biçimde zıt tepki verdiği sonucunu desteklemeye tek başına yetmez.

![Ana ve ek kümelerde ortalama entropi değişimi](entropy.png)

*Şekil 2. Model içi ortalama entropi değişimi ve %95 GA. Kesikli çizgi sıfır değişimi gösterir. Bir sözcüğün tek tokenla temsil edildiği durumlarda ortalama yalnız ilk dağılıma dayanır.*

## Ek küme bulguları

**35 kök çifti × 2 bağlam = 70 yönlü karşılaştırma.** Her yönlü karşılaştırmada iki hedef bulunduğu için 140 kayıt vardır. Nafie'de 35 çiftin hepsinin iki tarafı da iki tokendır. BERTurk'te 17 isim ve 15 fiil çifti, iki bağlamda da karakter ve token sayısı eşitliğini korudu. Bu 32 çift, 64 bağlamlı karşılaştırma ve 128 kayıt oluşturdu. Her iki model için aynı 32 çifti kullandık. Alt kümenin dışında kalan üç çift 140 kayıtlık tam analizde tutuldu.

| Çift | İki ekli biçim | Üç ekli biçim | Nafie token sayısı | BERTurk token sayısı |
| --- | --- | --- | --- | --- |
| N03 | çileklere | dutlarıma | 2 → 2 | 2 → 3 |
| V06 | doğradım | soymadım | 2 → 2 | 3 → 2 |
| V12 | kuruladım | yıkamadım | 2 → 2 | 3 → 2 |

**Tablo 4. İki modelde eşleşen ek kümede sözcük maliyeti değişimi (nat). Nafie için Δ NLL, BERTurk için Δ negatif PLL.**

| Karşıtlık | Ek | n | Nafie-473M | BERTurk | Uyum |
| --- | --- | --- | --- | --- | --- |
| İyelik · çoğul | 2→3 | 17 | +4,18 [+2,66 – +5,68] | +4,13 [+2,76 – +5,29] | 16/17 |
| Olumsuzluk · 1. tekil | 2→3 | 15 | +3,56 [+2,40 – +4,65] | +2,92 [+2,05 – +3,84] | 13/15 |

Eşleştirilmiş çiftlerde iki modelin de ortalama sözcük maliyeti çoğulda iyelik ve birinci tekil kişide olumsuzluk karşıtlıklarında arttı. Dört aralığın tamamı sıfırın üzerinde kaldı. Çift düzeyinde işaretler 17 isim çiftinin 16'sında ve 15 fiil çiftinin 13'ünde örtüştü. Bu sonuç, farklı kökler arasında yüzey uzunluğu ve token sayısı eşit tutulduğunda da aynı ortalama yönün görülebildiğini gösterir. Kök sıklığı, anlam ve bağlama uygunluk denetlenmedi. Üç ekli hedeflerin gövdeleri iki karakter daha kısaydı.

**Tablo 5. İki modelde eşleşen ek kümede token başına maliyet değişimi (nat/token).**

| Karşıtlık | Ek | n | Nafie-473M | BERTurk | Uyum |
| --- | --- | --- | --- | --- | --- |
| İyelik · çoğul | 2→3 | 17 | +2,09 [+1,33 – +2,84] | +2,07 [+1,38 – +2,64] | 16/17 |
| Olumsuzluk · 1. tekil | 2→3 | 15 | +1,78 [+1,20 – +2,32] | +1,46 [+1,03 – +1,92] | 13/15 |

Bu alt kümede her iki modelde de bütün hedefler iki tokendır. Dolayısıyla token başına maliyet farkı sözcük maliyeti farkının tam yarısıdır. İki tablo aynı bulgunun farklı ölçeklerini gösterir.

![Token başına maliyet değişimi](per_token.png)

*Şekil 3. Token başına maliyetin ortalama değişimi ve %95 GA. Önce her hedefin maliyeti o modeldeki token sayısına bölünmüş, ardından karşıtlık farkı alınmıştır.*

**Tablo 6. İki modelde eşleşen ek kümede ortalama entropi değişimi (nat/token).**

| Karşıtlık | Ek | n | Nafie-473M | BERTurk | Uyum |
| --- | --- | --- | --- | --- | --- |
| İyelik · çoğul | 2→3 | 17 | +0,31 [−0,15 – +0,77] | +0,10 [−0,07 – +0,25] | 11/17 |
| Olumsuzluk · 1. tekil | 2→3 | 15 | +0,38 [+0,14 – +0,62] | +0,41 [+0,07 – +0,77] | 8/15 |

Farklı köklerle kurulan birinci tekil kişi olumsuzluğu karşılaştırmasında her iki modelde ortalama entropi arttı ve her iki aralık da sıfırın üzerinde kaldı. Ana kümenin aynı kök içindeki olumsuzluk karşıtlığında iki ortalama da negatifti. Tasarımlar arasında kök kimliği ve eşleştirme birlikte değiştiğinden bu yön değişimini tek başına uzunluğa bağlayamayız. Ek kümedeki isim karşıtlığında her iki entropi aralığı da sıfırı içerdi.

## Duyarlılık analizleri

**Tablo 7. Ana kümede iki modelde de karşıtlığın iki tarafı eşit sayıda token içeren ailelerde sözcük maliyeti değişimi (nat).**

| Karşıtlık | Ek | n | Nafie-473M | BERTurk | Uyum |
| --- | --- | --- | --- | --- | --- |
| Çoğul · iyeliksiz | 1→2 | 3 | +5,18 [+4,03 – +6,35] | +3,78 [+3,27 – +4,38] | 3/3 |
| Çoğul · iyelikli | 2→3 | 14 | +5,27 [+3,75 – +6,83] | +3,24 [+2,63 – +3,91] | 14/14 |
| İyelik · tekil | 1→2 | 2 | +5,15 [+4,76 – +5,55] | +2,95 [+2,01 – +3,89] | 2/2 |
| İyelik · çoğul | 2→3 | 8 | +5,18 [+4,22 – +6,13] | +4,31 [+3,53 – +5,02] | 8/8 |
| Olumsuzluk · 3. tekil | 1→2 | 6 | +3,91 [+3,52 – +4,36] | +3,58 [+3,05 – +4,19] | 6/6 |
| Olumsuzluk · 1. tekil | 2→3 | 4 | +4,58 [+4,21 – +4,94] | +3,39 [+1,43 – +4,88] | 4/4 |

Altı karşıtlığın tümünde ortalama fark iki modelde de pozitif kaldı. Bu filtre, her modelin kendi içinde iki biçimin token sayısını eşitler. Karakter uzunluğunu veya token sınırlarını eşitlemez. Karşıtlık başına yalnız 2–14 aile kaldığı için özellikle küçük alt kümelerin aralıkları örneklem seçimine duyarlıdır.

**Tablo 8. Ek kümedeki 35 çiftin tamamında sözcük maliyeti değişimi (nat).**

| Karşıtlık | Ek | n | Nafie-473M | BERTurk | Uyum |
| --- | --- | --- | --- | --- | --- |
| İyelik · çoğul | 2→3 | 18 | +4,37 [+2,87 – +5,80] | +4,51 [+3,03 – +5,88] | 17/18 |
| Olumsuzluk · 1. tekil | 2→3 | 17 | +3,42 [+2,37 – +4,45] | +2,31 [+0,94 – +3,48] | 14/17 |

**Tablo 9. Ek kümedeki 35 çiftin tamamında token başına maliyet değişimi (nat/token).**

| Karşıtlık | Ek | n | Nafie-473M | BERTurk | Uyum |
| --- | --- | --- | --- | --- | --- |
| İyelik · çoğul | 2→3 | 18 | +2,18 [+1,44 – +2,90] | +1,99 [+1,32 – +2,58] | 17/18 |
| Olumsuzluk · 1. tekil | 2→3 | 17 | +1,71 [+1,18 – +2,22] | +1,52 [+1,05 – +1,99] | 15/17 |

**Tablo 10. Ek kümedeki 35 çiftin tamamında ortalama entropi değişimi (nat/token).**

| Karşıtlık | Ek | n | Nafie-473M | BERTurk | Uyum |
| --- | --- | --- | --- | --- | --- |
| İyelik · çoğul | 2→3 | 18 | +0,31 [−0,12 – +0,75] | +0,08 [−0,07 – +0,23] | 11/18 |
| Olumsuzluk · 1. tekil | 2→3 | 17 | +0,38 [+0,16 – +0,59] | +0,50 [+0,16 – +0,84] | 10/17 |

Token eşleşmesini kaybeden üç çifti de dahil ettiğimizde, her iki karşıtlık için ortalama sözcük maliyeti değişimi iki modelde de pozitif kaldı. Bu genişletilmiş analizde karakter uzunluğu eşittir. BERTurk için tüm çiftlerin token sayısının eşit olduğu varsayılamaz.

## Yorum ve sınırlılıklar

Bu örneklemde en tutarlı bulgu, aynı kök içinde çoğul, iyelik veya olumsuzluk eklendiğinde biçimin ortalama sözcük maliyetinin iki puanlama yönteminde de yükselmesidir. Entropi için bütün karşıtlıklara genellenebilen tek yönlü bir değişim gözlemedik. Belirli çekim özellikleri ek sayısıyla birlikte değiştiğinden gözlenen farklar yalnız ek sayısına atfedilemez. Hedefin olasılığı dilbilgisel doğruluğun ölçüsü değildir. İki modelin eğitim verisi, sözlüğü, mimarisi, sayısal hassasiyeti ve tahmin görevi birlikte değişir. İki modelden hareketle mimarinin nedensel etkisi hakkında çıkarım yapılamaz.

### Teknik doğrulama

BERTurk'te 240/240 ana ve 140/140 ek hedef eksiksiz hizalandı. Ana kümede 90 tek parçalı ve 150 iki parçalı hedef, ek kümede 134 iki parçalı ve 6 üç parçalı hedef vardı. BERTurk'te aynı ön bağlam ve aynı maske sayısıyla ilk entropi ana kümede 112/112, ek kümede 64/64 karşılaştırmada birebir eşitti. Maske sayısı farklı olduğunda ilk tahmin girdileri de değişti. Nafie'nin arşivlenmiş ilk entropi değerlerindeki küçük sayısal sapmalar korundu. İlk konum farkı bağımsız bir morfoloji bulgusu olarak yorumlanmadı.

Aynı ortamda ikinci tam BERTurk çalıştırmasında her iki sonuç kümesi ve karşılaştırma tabloları bayt düzeyinde yeniden üretildi. Arşivlenen Nafie sonuçlarından 24 tam küme tahmini ve güven aralığı yeniden elde edildi. Ayrı bir denetimde 676 konumun tümünde FP32 logitleri FP64 ile yeniden normalize ettik. En büyük mutlak fark log olasılıkta 0,00000120, entropide 0,00000124 natın altında kaldı. Hedef sıralarının tamamı eşleşti. Bu denetim yalnız normalizasyon ve entropi hesabının hassasiyetini sınar.

### Model ve yöntem kaynakları

- [Nafie-473M](https://huggingface.co/nafie-ai/nafie-473M) · 20477766abe4ca9e5ef3ef8891164a346887bba8 · Önceki çalıştırmaların FP16 ileri geçiş ve FP32 log-softmax sonuçları.
- [BERTurk, cased](https://huggingface.co/dbmdz/bert-base-turkish-cased/tree/b6e1de16c983e0f2c70664591ea3f22810072608) · b6e1de16c983e0f2c70664591ea3f22810072608 · Model ve tokenizer aynı revizyonda. Eğitim yapılmadı. Tek örnekli FP32 çıkarım, RTX 3060 Laptop GPU, CUDA 12.6, Python 3.13.5, PyTorch 2.14.1+cu126 ve Transformers 5.22.1 kullanıldı.
- Kauf, C. ve Ivanova, A. A. (2023). [A Better Way to Do Masked Language Model Scoring](https://aclanthology.org/2023.acl-short.80/). ACL 2023, 925–935. DOI 10.18653/v1/2023.acl-short.80.
