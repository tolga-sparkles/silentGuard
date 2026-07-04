# AI Development Guide

## Proje Özeti

cpuLOG, bilgisayarın CPU, RAM, disk, ağ, batarya ve süreç kullanımını arka planda izleyen hafif bir masaüstü uygulamasıdır. Uygulamanın ana farkı, ham sistem verilerini doğrudan göstermek yerine kullanıcıya anlaşılır yorumlar sunmasıdır.

Örnek:

- Kötü: `CPU: %87`
- İyi: `Bilgisayar son 10 dakikadır normalden fazla işlemci kullanıyor. Bunun ana nedeni büyük olasılıkla Chrome.`

Bu projede geliştirilen her özellik bu ürün fikrine hizmet etmelidir: teknik veriyi anlaşılır, eyleme dönük ve sade bir kullanıcı deneyimine çevirmek.

## Ürün Hedefi

İlk hedef, bilgisayar açıldığında sessizce çalışan, sistem kaynaklarını düzenli izleyen ve gerektiğinde açıklayıcı bildirimler gönderen bir MVP oluşturmaktır.

Uygulama şunları yapmalıdır:

- Menü çubuğunda veya sistem tepsisinde küçük bir ikonla çalışmak.
- CPU, RAM, disk, ağ, batarya ve aktif süreçleri izlemek.
- Modern, sade ve okunabilir bir masaüstü arayüzü sunmak.
- Ölçümleri SQLite veritabanına kaydetmek.
- Günlük ve haftalık özet raporlar üretmek.
- Yüksek kaynak kullanımını açıklayıcı bildirimlerle kullanıcıya anlatmak.
- Teknik destek için HTML/PDF rapor üretmeye uygun bir veri yapısı kurmak.

## Teknoloji Tercihleri

İlk sürüm Python ile geliştirilecektir.

| Amaç | Teknoloji |
| --- | --- |
| Arayüz | PySide6 |
| Sistem bilgileri | psutil |
| Batarya | psutil |
| Grafikler | PyQtGraph |
| Veritabanı | SQLite |
| Rapor | Jinja2 + WeasyPrint |
| Arka plan görevi | QThread veya asyncio |
| Paketleme | PyInstaller |

Yeni teknoloji eklemeden önce mevcut kapsamın bu araçlarla çözülüp çözülemeyeceği değerlendirilmelidir.

## Mimari İlkeler

- Veri toplama, analiz, raporlama ve arayüz katmanları ayrı tutulmalıdır.
- Platforma özel kod minimumda olmalıdır.
- `psutil` desteklediği sürece Windows, macOS ve Linux için ortak kod tercih edilmelidir.
- Arka plan ölçüm döngüsü kullanıcı arayüzünü kilitlememelidir.
- Ölçüm sıklığı ilk sürümde 5 saniye olmalıdır.
- Uygulamanın kendisi hafif kalmalıdır; hedef %1'in altında CPU ve 50-100 MB RAM kullanımıdır.
- Veritabanı şeması raporlama ve geçmiş analiz ihtiyaçlarını destekleyecek şekilde tasarlanmalıdır.

## Arayüz İlkeleri

- GUI modern, sade ve masaüstü kullanımına uygun olmalıdır.
- Dashboard yoğun ama okunabilir olmalı; kartlar, grafikler ve durum göstergeleri gereksiz kalabalık yaratmamalıdır.
- Koyu ve açık tema desteği düşünülmelidir.
- Kritik uyarılar renk, ikon ve kısa metinle hızlı anlaşılmalıdır.
- Grafikler son 1 saat, 24 saat, 7 gün ve 30 gün analizlerini rahat okumayı sağlamalıdır.
- Arayüz teknik kullanıcıya değil, bilgisayarının neden yavaşladığını anlamak isteyen günlük kullanıcıya göre tasarlanmalıdır.
- Menü çubuğu veya sistem tepsisi deneyimi küçük, hızlı ve rahatsız etmeyen bir etkileşim sunmalıdır.

## Önerilen Klasör Yapısı

```text
monitor/
├── app.py
├── ui/
├── collector/
│   ├── cpu.py
│   ├── memory.py
│   ├── battery.py
│   ├── network.py
│   └── process.py
├── database/
├── reports/
├── settings/
└── assets/
```

Klasörlerin sorumlulukları:

- `collector/`: Sistem metriklerini toplar.
- `database/`: SQLite bağlantısı, şema ve kayıt işlemlerini yönetir.
- `ui/`: PySide6 arayüz bileşenlerini içerir.
- `reports/`: Günlük, haftalık, HTML ve PDF rapor üretimini içerir.
- `settings/`: Kullanıcı ayarları, eşik değerleri ve uygulama tercihleri.
- `assets/`: İkon, görsel ve statik kaynaklar.

## MVP Kapsamı

İlk çalışan sürümde şu özellikler bulunmalıdır:

- Dashboard:
  - Anlık CPU
  - RAM
  - Disk
  - Ağ
  - Batarya
  - Uptime
  - Modern ve temiz metrik kartları
  - Koyu/açık tema uyumu

- Arka plan log:
  - Her 5 saniyede ölçüm
  - Zaman damgası
  - CPU yüzdesi
  - RAM yüzdesi
  - Batarya yüzdesi
  - Ağ hızı
  - En çok kaynak kullanan süreç

- Bildirimler:
  - CPU 5 dakika boyunca %90 üstündeyse
  - RAM %95 seviyesine ulaşırsa
  - Disk dolmak üzereyse
  - Batarya %15 altına düşerse

- Raporlar:
  - Günlük ortalama CPU
  - Günlük maksimum CPU
  - Ortalama RAM
  - En fazla CPU kullanan uygulamalar
  - Batarya başlangıç ve bitiş yüzdesi
  - Tahmini kullanım süresi

## Yorum Motoru

Yorum motoru projenin en önemli katmanıdır. Görevi, ölçüm sonuçlarını sade Türkçe açıklamalara dönüştürmektir.

Örnek yorumlar:

- `Son 10 dakikada Chrome ortalama %85 CPU kullandı. Bu, yavaşlamanın ana nedeni olabilir.`
- `RAM kullanımınız son haftaya göre %35 arttı. Muhtemel sebep Docker'ın uzun süre açık kalması.`
- `Batarya tüketimi son 30 günde artmış görünüyor. En çok tüketim yapan uygulama X.`
- `Bugün ortalama CPU kullanımı %18. Bu değer normal aralıkta.`

Yorumlar kısa, net ve teknik olmayan kullanıcıların anlayacağı şekilde yazılmalıdır.

## Kodlama Kuralları

- Kod okunabilir, küçük modüllere ayrılmış ve test edilebilir olmalıdır.
- Fonksiyonlar tek sorumluluk taşımalıdır.
- Yan etkili işlemler, özellikle veritabanı yazımı ve sistem bildirimi, ayrı servislerde tutulmalıdır.
- Sabit eşik değerleri doğrudan kod içine dağılmamalı; ayar katmanından okunmalıdır.
- Kullanıcıya gösterilen metinler Türkçe olmalıdır.
- Hata durumları sessizce yutulmamalı; loglanmalı ve gerekirse kullanıcı dostu mesajlara dönüştürülmelidir.
- Gereksiz soyutlama yapılmamalıdır; önce çalışan sade çözüm tercih edilmelidir.

## İlk Geliştirme Sırası

1. Proje iskeletini oluştur.
2. Gerekli bağımlılıkları tanımla.
3. `psutil` ile CPU, RAM, batarya, disk, ağ ve süreç verilerini topla.
4. SQLite şemasını oluştur.
5. Her 5 saniyede ölçüm alıp veritabanına yazan arka plan servisini geliştir.
6. Basit dashboard ekranını oluştur.
7. Eşik bazlı ilk bildirimleri ekle.
8. Günlük özet rapor üret.
9. Yorum motorunun ilk kurallarını ekle.

## Kalite Kontrol

Her geliştirme sonunda şunlar kontrol edilmelidir:

- Uygulama başlatılabiliyor mu?
- Ölçüm döngüsü arayüzü dondurmadan çalışıyor mu?
- SQLite kayıtları doğru oluşuyor mu?
- CPU ve RAM kullanımı hedef aralıkta mı?
- Kullanıcıya gösterilen yorumlar ham veri yerine anlamlı açıklama sunuyor mu?
- Windows, macOS ve Linux davranışları için platforma özel risk var mı?

## Geliştirici Notu

Bu proje bir sistem izleme aracı gibi görünse de asıl ürün değeri "yorumlayan bilgisayar günlüğü" fikridir. Kod yazarken her zaman şu soruyu sor:

`Bu özellik kullanıcıya bilgisayarının neden yavaşladığını, pilinin neden hızlı bittiğini veya hangi uygulamanın sorun çıkardığını daha anlaşılır biçimde anlatıyor mu?`
