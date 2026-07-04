# First Prompt

cpuLOG adında, bilgisayar kaynak kullanımını ham teknik veriler yerine anlaşılır yorumlarla anlatan hafif bir masaüstü uygulaması geliştir.

İlk sürüm Python ile yazılacak. Arayüz için PySide6, sistem ölçümleri için psutil, grafikler için PyQtGraph, veri saklama için SQLite kullanılacak. Uygulama bilgisayar açılınca sessizce çalışmalı, menü çubuğunda küçük bir ikon göstermeli ve CPU, RAM, disk, ağ, batarya ve aktif süreçleri düzenli olarak izlemelidir.

Ana hedef kullanıcıya "%67 CPU" gibi ham sayılar göstermek değil; "Bilgisayar son 15 dakikadır normalden fazla işlemci kullanıyor ve bunun nedeni büyük olasılıkla Visual Studio Code" gibi açıklayıcı içgörüler sunmaktır.

İlk MVP kapsamı:

- Anlık dashboard: CPU, RAM, disk, ağ, batarya ve uptime.
- Modern GUI: Sade, temiz, okunabilir, koyu/açık tema destekli ve menü çubuğu uygulamasına yakışan çağdaş masaüstü arayüzü.
- Arka plan ölçüm servisi: Her 5 saniyede sistem verilerini toplar.
- SQLite kayıt sistemi: Ölçümleri zaman damgasıyla saklar.
- Basit süreç analizi: En çok CPU/RAM kullanan uygulamaları belirler.
- Bildirim sistemi: Uzun süre yüksek CPU, kritik RAM, düşük batarya ve dolmak üzere olan disk için uyarı verir.
- Rapor ekranı: Günlük özet ve son 1 saat / 24 saat / 7 gün görünümü.
- Yorum motoru: Ölçümleri kullanıcı dostu Türkçe cümlelere dönüştürür.

Başlangıç klasör yapısı:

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

Öncelikler:

1. Uygulama hafif çalışmalı; hedef kullanım %1'in altında CPU ve 50-100 MB RAM aralığıdır.
2. Kod modüler ve çapraz platform olmalı; Windows, macOS ve Linux desteklenmelidir.
3. Platforma özel kod minimumda tutulmalı, mümkün olduğunca psutil kullanılmalıdır.
4. Kullanıcı arayüzü modern, sade, okunabilir ve tekrar kullanıma uygun olmalıdır.
5. Her özellik önce küçük ve çalışan bir sürüm olarak yapılmalı, sonra genişletilmelidir.

İlk görev olarak proje iskeletini oluştur, gerekli Python bağımlılıklarını tanımla, psutil ile çalışan temel veri toplama katmanını yaz ve örnek SQLite kaydı yapabilen minimal bir prototip hazırla.
