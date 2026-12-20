# Protokol v0.6 inceleme kaydı

Güncelleme: 19 Aralık 2026. Kapsam: [İP1 / #3](https://github.com/hillalay/turkish-morph-uncertainty/issues/3).
Bu belge incelemeyi kolaylaştırır; aşağıdaki kararlar henüz ortak kabul değildir.
Tam öneri [araştırma protokolündedir](research_protocol.md).

| Karar | İncelemeye sunulan öneri | Kontrol edilecek nokta |
| --- | --- | --- |
| Araştırma ve metrik | Teknik öneri: word NLL ana; token başına NLL, entropy ve rank tamamlayıcı; ortak prefix/konum tanıları ayrı | Entropy hedef olasılığı veya doğruluk değildir; kapsamdan çıkarılmadı. |
| İlk pilot | Mevcut 40 onaylı kayıtla tamamlanan Experiment 002 ve metrik tanısı | 31 hedef tek tokenlı; isimlerde aynı kök/prefix çift adayı yok. Bu pilot ana araştırma sonucuna yeterli sayılmayacak. |
| Ana veri adayı | Pilot sonrası kesinleşecek yaklaşık 240 kayıt: 30 kök × 4 biçim × 2 bağlam | Gerçek insan incelemesi ve karşıtlık dengesi gerekli; sayı zorunluluk veya güç garantisi değil. |
| Analiz | Çift farkları; POS/karşıtlık ayrı; önce kök içinde, sonra eşit kök ağırlığı; eksik çiftli aile ilgili özette eksik sayılır | Kod hazır; bootstrap 5.000 tekrar, seed `20261213`; az kökte iddialar sınırlı. |
| Sayısal referans | Eski arşiv ve tolerans korunacak; farkın nedeni araştırılacak | Yerelde 40/40 tekrar eşit ama arşivle 0/40 tolerans içinde. Yeni donanım referansı kabulü otomatik yapılmadı. |
| Ders teslimi | Öncelik anlaşılır, tekrar üretilebilir proje raporu | Kullanıcıya göre tarih baskısı ve zorunlu makale şablonu yok. |

## İnsan kararları

Kullanıcı 19 Aralık'ta aday incelemesini Ceren ve Hilal'in paylaşacağını belirtti.
120+120 kayıt atandı; aynı kökün sekiz örneği bölünmedi. Bu iş bölümü protokol
kabulü veya 240 veriye insan onayı değildir. [İnceleme paketi ve analiz yöntemi](paired_analysis_and_shared_review.md).

| İnceleyen | Durum | Karar ve tarih |
| --- | --- | --- |
| Ceren | Tasarımın ana hatları sohbet içinde incelemeye sunuldu; yanıt bekleniyor | Henüz kaydedilmedi |
| Hilal Ay | İnceleme bekleniyor | Henüz kaydedilmedi |

Sohbette ana tasarıma verilen yanıt, bütün teknik ayrıntıların veya diğer ekip
üyesinin kabulü olarak yorumlanmayacak. Her kişi için yalnız gerçek yanıt ve
incelenen kapsam yazılacak. Buradan otomatik onay manifesti oluşturulmaz.

## Kapanış için gereken kanıtlar

- [x] Yerel 40 kayıt iki ayrı süreçte karşılaştırıldı; sayısal farkın kapsamı kayıtlı.
- [x] Mevcut pilotun token ve karşılaştırma kapsamı denetlendi.
- [ ] Eski RTX 3060 ortamının tanı çıktısı incelendi veya referans/profil politikası gerekçeli olarak ortak karara bağlandı.
- [x] Kullanılan iddialar için literatür matrisindeki hedefli yöntem okumaları tamamlandı.
- [ ] Ceren'in incelediği kapsam ve kararı kaydedildi.
- [ ] Hilal'in incelediği kapsam ve kararı kaydedildi.

Hilal’in v3 uygulaması ve RTX 3060 Experiment 002 kaydı incelendi: 40/40
başarılı; eski NLL alanlarıyla 40/40 birebir eşleşme var. Bu, yeni protokolün
Hilal tarafından açıkça kabul edildiğini göstermez; RTX 4070 profil kararı
hâlâ bekliyor. Arayüz ana teslimin kabul koşulu değildir.

Son iki kutu gerçek insan incelemesi gerektirir. İlk iki yeni tanı tamamlandı
diye #3 kapatılmaz; özgün baseline kabul kapısı halen başarısızdır.
