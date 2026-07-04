Uygulama bilgisayar açılınca sessizce çalışır.
Menü çubuğunda küçük bir ikon olur.
CPU, RAM ve bataryayı sürekli izler.
Bilgisayar yavaşlarsa "Son 10 dakikada Chrome %85 CPU kullandı." gibi açıklayıcı bildirim verir.
Günlük ve haftalık rapor oluşturur.
"Bugün ortalama CPU: %18", "En çok pil tüketen uygulama: X", "Toplam ekran açık süresi: 7 saat" gibi özetler gösterir.

Geçmişe dönük analiz: "Bilgisayar neden dün 14:30'da yavaşladı?"
Pil sağlığı raporu: Son 30 günde pil tüketim trendi.
Yapay zekâ destekli yorum: "RAM kullanımınız son haftaya göre %35 arttı. Muhtemel sebep Docker'ın sürekli açık kalması."
Oyun/iş profilleri: Oyun oynarken veya çalışırken kaynak kullanımını ayrı raporlama.
Tek tıkla rapor paylaşma: Teknik destek için HTML/PDF raporu oluşturma.

En önemli nokta ise ham veriyi değil yorumu göstermek. Çoğu kullanıcı "%67 CPU" bilgisini anlamaz; ama "Bilgisayar son 15 dakikadır normalden daha fazla işlemci kullanıyor ve bunun nedeni büyük olasılıkla Visual Studio Code" gibi açıklamaları anlar.
Olur. Hatta ilk sürüm için Python çok mantıklı. Sonra ihtiyaç olursa Rust veya Go'ya taşırsın.

Ben olsam şu teknolojileri seçerdim:

| Amaç             | Teknoloji                      |
| ---------------- | ------------------------------ |
| Arayüz           | PySide6 (Qt)                   |
| Sistem bilgileri | psutil                         |
| Batarya          | psutil                         |
| Grafikler        | PyQtGraph                      |
| Veritabanı       | SQLite                         |
| Rapor            | Jinja2 + WeasyPrint (HTML/PDF) |
| Arka plan görevi | QThread veya asyncio           |
| Kurulum          | PyInstaller                    |

## Özellikler

### Dashboard

* Anlık CPU
* RAM
* Disk
* Ağ
* Batarya
* Çalışma süresi (uptime)

### Arka planda log

Her 5 saniyede:

```
09:00:00
CPU: %18
RAM: %42
Battery: %78
Network: 120 KB/s
Top Process: Chrome
```

SQLite'a kaydedilir.

### Grafikler

* Son 1 saat
* Son 24 saat
* Son 7 gün
* Son 30 gün

### Rapor

```
1 Temmuz

CPU Ortalama: %16
CPU Maksimum: %92

RAM Ortalama: %54

En fazla CPU kullanan:

Chrome      2 saat
Discord     45 dk
Spotify     20 dk

Batarya

Başlangıç %100
Bitiş %37

Tahmini kullanım:
8 saat 14 dakika
```

### Bildirimler

Örneğin:

* CPU 5 dakika boyunca %90 üstünde
* RAM %95 oldu
* Disk dolmak üzere
* Batarya %15

Kullanıcıya bildirim gönderilir.

---

## Klasör yapısı

```text
monitor/
│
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

## Çapraz platform

Bu yapı **Windows, macOS ve Linux**'ta çalışır. Platforma özel kodu minimumda tutarsın; `psutil` zaten üç işletim sistemini de büyük ölçüde destekler.

Bence ilk hedef **hafif ve sessiz çalışan** bir uygulama olmalı. Kendi uygulamanın arka planda **%1'in altında CPU ve 50-100 MB RAM** kullanması, son kullanıcı açısından önemli bir avantaj sağlar.

