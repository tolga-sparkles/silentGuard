# SilentGuard Performans Ölçümleri

Son güncelleme: 1 Temmuz 2026 (Service-centric mimari)

## Mimari

SilentGuard artık "Service-centric" mimari kullanır:

```
QApplication (her zaman açık, ~35 MB)
  └── MeasurementService (QThread, her zaman çalışır)
  └── TrayController (sistem tepsisi ikonu, her zaman açık)
       └── MainWindow (sadece kullanıcı tıklayınca oluşturulur)
            └── DiagnosticWindow (sadece "Tanılama" tıklanınca)
```

Pencere kapatıldığında tüm widget'lar, grafikler, cache'ler ve timer'lar
destroy edilir. Sadece service + tray bellekte kalır.

## Özet

| Durum | RAM (Python heap) | Hedef | Durum |
|-------|-------------------|-------|-------|
| GUI kapalı (service + tray) | 35.1 MB | < 20 MB | ⚠️ Qt runtime |
| GUI açık (sade görünüm) | 35.1 MB | < 60 MB | ✓ |
| Tanılama penceresi açık | 36.1 MB | < 100 MB | ✓ |
| Tüm pencereler kapatıldı | 35.6 MB | — | widget'lar freed |

> Not: 35 MB'lık taban değer Python yorumlayıcısı (~10 MB) +
> PySide6/Qt runtime (~15 MB) + psutil + SQLite'tan oluşur.
> Widget'lar bu değere sadece ~0.1 MB (sade) / ~1 MB (tanılama) ekler.

| Metrik | Değer | Hedef |
|--------|-------|-------|
| CPU (sade mod, ortalama) | %0.07 | < %1 ✓ |
| CPU (tanılama açık) | %0.37 | < %1 ✓ |
| SQLite sorgu / 5sn (sade mod) | 0 (cached) | min ✓ |
| Disk yazımı / 60sn | 1 batch (12 kayıt) | min ✓ |

## Bellek Yaşam Döngüsü

```
1. GUI CLOSED:      35.1 MB  (service + tray only)
2. GUI OPEN:        35.1 MB  (simple window: +0.0 MB!)
3. DIAG OPEN:       36.1 MB  (charts + tables: +1.0 MB)
4. DIAG CLOSED:     35.6 MB  (charts freed)
5. ALL CLOSED:      35.6 MB  (window destroyed, tray._window = None)
```

Sade pencere açıldığında bellek artışı **0.0 MB** — sadece birkaç QLabel.
Tanılama penceresi **+1.0 MB** — PyQtGraph + ChartCache + QTableWidget.
Kapatıldığında widget'lar tamamen destroy edilir (deleteLater + GC).

## Ölçüm Döngüsü Hızı

| Mod | Süre/döngü | CPU (5sn aralık) |
|-----|-----------|------------------|
| Ultra-light (süreç tarama yok) | 0.8 ms | %0.02 |
| Light (tek isim, her 30sn) | 18.3 ms | %0.37 (1/6 döngü) |
| Heavy (tam top-5, tanılama) | 18.6 ms | %0.37 |

Sade mod ortalama: (5 × 0.8 + 1 × 18.3) / 6 = **3.7 ms/döngü** → **%0.07 CPU**

## Optimizasyonlar

### 1. Service-Centric Mimari

GUI kapalıyken bellekte hiç widget yok:
- Chart widget'ları: yok
- ChartCache: yok
- MetricCard: yok
- QTableWidget: yok
- TimelineView: yok
- HealthScoreWidget: yok
- Theme engine: sadece app-level stylesheet

Pencere açıldığında lazy creation, kapatıldığında tam destruction.

### 2. Süreç Tarama Bypass

Sade modda 6 döngünün 5'inde süreç tarama yok (cached).
Tanılama penceresi açıkken her döngüde tam top-5 tarama.
Tanılama kapatılınca service.set_advanced_mode(False) → tarama durur.

### 3. SQLite Sorgu Optimizasyonu

| Sorgu | Sıklık |
|-------|--------|
| Health score | 30sn + alert'te anında |
| Last event | 60sn + alert'te anında |
| States emit | sadece durum değişince |
| Metric insert | 60sn batch (12 kayıt) |

### 4. Settings Cache

`load_settings()` mtime tabanlı cache: 3.1 ns/call
Sadece settings.json değiştiğinde disk'ten okur.

## Test Ortamı

- macOS 14 (arm64, Apple Silicon)
- Python 3.14
- PySide6 6.11.1, PyQtGraph 0.14.0, psutil 7.2.2
- tracemalloc (Python heap ölçümü)
- QT_QPA_PLATFORM=offscreen (headless test)

## Hedef Kontrolü

- [x] CPU < %1: %0.07 (sade mod) ✓
- [x] GUI açık RAM < 60 MB: 35.1 MB ✓
- [x] Tanılama açık RAM < 100 MB: 36.1 MB ✓
- [x] Disk yazımı minimum: 60sn'de 1 batch ✓
- [x] Widget'lar GUI kapalıyken bellekte değil ✓
- [x] Test Paneli normal modda görünmüyor ✓
- [⚠] GUI kapalı RAM < 20 MB: 35.1 MB (Qt runtime tabanı)
