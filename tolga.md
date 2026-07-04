.venv/bin/python -m silentguard          # normal mod
.venv/bin/python -m silentguard --dev    # geliştirici modu (Test Paneli)

en çok ram cpu ve batarya tüketenleri bir yere yazalım günlük özet normal panelde de olsun bir çok yerde yazılar taşıyor örneğin son olay bellek kullanımı normale döndü kısmındaki şey taşıyor okunmuyor rapor oluştur sekmesi tam olarak doğru çalışmıyor 

süreçler kısmında logoları görebilelim

performans kısmında da daha basit bir gösterim tercih edelim ki
gelen verilerrin tamamını bir anda alamadığımız için oradaki bekleme
süresini minimize edebilelim

rapor oluştur sekmesinde sorun var sil çalışmıyor html rapor oluşturda çalışmıyor 

pik yapan yerleri tutalım ki geriye dönük veri ilerde işimize yarasın


Ölü Kod (3 dosya + 8 bileşen/metot)
Dosya/Bileşen	Durum
ui/animation.py	Tamamen ölü — hiçbir yerde import edilmiyor
ui/timeline_view.py	Tamamen ölü — TimelineWidget'ın duplikatı
SparklineWidget	Ölü — metric kartlar silindi, hiç kullanılmıyor
StatusBadge	Ölü — hiç instantiate edilmemiş
SettingsWindow	Ulaşılamaz — tanımlı ama hiçbir yerden açılmıyor
service.states_changed sinyali	Ölü — emit ediliyor ama connect edilmemiş
RecommendationCard action butonu	Boş — tıklanınca hiçbir şey olmaz
cache.get_timestamps(), db.get_column_range(), db.get_events_range(), peaks.get_summary(), alerts.is_all_normal(), timeline.record_system()	Ölü metotlar

Tasarım Sistemi İhlalleri
İhlal	Dosya
9 inline hex renk	process_table.py
5 inline hex renk	diagnostic.py
3 inline hex renk	status_badge.py
Emoji kullanımı	status_card.py:97-99
Magic numbers	12+ dosya
ASCII Türkçe	home.py
Eksik Özellikler
Hedef	Durum
Ayarlar sayfası	Kodu yazıldı ama hiçbir yerden açılmıyor
Peaks tablosu UI'da görünmüyor	Veri toplanıyor ama kullanıcı göremiyor
Animasyon sistemi	Kod var ama hiç kullanılmıyor
Öneri butonu aksiyonu	"Ayrıntılar" butonu boş
Günlük özet ↓	commentary.py:133 ASCII fallback
Mimari Sorunlar
Sorun
service.stop() GUI thread'ini blokları
_refresh_health service thread ile data race
aggregate_and_cleanup returns (raw, 0, 0) — 2nd/3rd değer placeholder
peaks.py 500 en son alert'i çekip Python'da filtreliyor
reload_settings export edilmemiş
Özet Skor
Alan	Durum
Mimari	%85
Component sistemi	%70
Tasarım sistemi	%60
Türkçe tutarlılık	%75
Test kapsamı	%40
Özellik tamamlığı	%75
Öncelik Sırası
Hemen düzelt:
1. Notifications "off" bug
2. HTML rapor IndexError
3. ReportCard FileNotFoundError
4. RecommendationCard buton boş
5. home.py Türkçe karakterler
Temizle:
6. animation.py, timeline_view.py, SparklineWidget, StatusBadge sil
7. status_card.py emoji → SVG
8. process_table.py inline renkler → palette
9. Ölü metotları temizle
Tamamla:
10. Settings penceresini tray menüye bağla
11. Peaks verisini Tanılama'da göster
12. Süreç tablosu sıralamayı düzelt
Hangisinden başlayalım?