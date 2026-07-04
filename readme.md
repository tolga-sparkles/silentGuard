# SilentGuard

**Bilgisayar sağlığını ham sayılar yerine anlaşılır içgörülerle izleyen, gizlilik odaklı masaüstü uygulaması.**

**A privacy-first desktop app that explains computer health through clear insights instead of raw numbers.**

[Türkçe](#türkçe) | [English](#english)

<p align="center">
  <img src="silentguard/images/overview.png" alt="SilentGuard genel sağlık görünümü" width="420">
</p>

## Ekran Görüntüleri / Screenshots

| Performans / Performance | Günlük özet / Daily summary |
| --- | --- |
| <img src="silentguard/images/performance.png" alt="CPU, bellek, ağ, disk ve pil performans grafikleri" width="560"> | <img src="silentguard/images/daily-summary.png" alt="Günlük özet, süreçler ve öneriler" width="300"> |

<p align="center">
  <img src="silentguard/images/settings.png" alt="SilentGuard tema ayarları" width="560">
</p>

---

## Türkçe

SilentGuard; CPU, bellek, disk, ağ, pil ve çalışan süreçleri arka planda izler. Ölçümleri SQLite veritabanında yalnızca cihazınızda saklar ve teknik değerleri anlaşılır sağlık yorumlarına, zaman çizelgesine ve önerilere dönüştürür.

### Özellikler

- CPU, RAM, disk, ağ ve pil ölçümlerini düzenli toplama
- En çok kaynak tüketen süreçleri belirleme
- Bilgisayar sağlığı puanı ve günlük özet
- Son 1 saat, 24 saat ve daha uzun dönemler için performans grafikleri
- Yüksek CPU, kritik bellek, düşük pil ve azalan disk alanı uyarıları
- Olay geçmişi ve geriye dönük pik analizi
- HTML tanılama raporu oluşturma
- Açık ve koyu tema desteği
- Sistem tepsisinde sessiz çalışma
- Verileri üçüncü taraf sunuculara göndermeyen yerel mimari

### Gereksinimler

- Python 3.9 veya üzeri
- Windows, macOS ya da Linux
- Sistem tepsisi destekleyen bir masaüstü ortamı

### Kurulum

```bash
git clone https://github.com/tolga-sparkles/silentGuard.git
cd silentGuard
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Windows PowerShell üzerinde sanal ortamı şu komutla etkinleştirin:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -e .
```

### Çalıştırma

```bash
python -m silentguard
```

Geliştirici test panelini açmak için:

```bash
python -m silentguard --dev
```

macOS ve Linux üzerinde kurulum ile çalıştırmayı tek adımda yapmak için `./run.sh` komutu da kullanılabilir.

### Gizlilik

Performans ölçümleri ve süreç adları yerel SQLite veritabanında tutulur. Dosya içerikleri, klavye girişleri, ekran görüntüleri, parolalar ve internet geçmişi toplanmaz. Ayrıntılar için [PRIVACY.md](PRIVACY.md) belgesine bakın.

---

## English

SilentGuard monitors CPU, memory, disk, network, battery, and running processes in the background. It stores measurements only on your device in SQLite, then turns technical metrics into readable health summaries, a timeline, and practical recommendations.

### Features

- Periodic CPU, RAM, disk, network, and battery monitoring
- Detection of the most resource-intensive processes
- Computer health score and daily summary
- Performance charts for the last hour, 24 hours, and longer periods
- Alerts for sustained CPU load, critical memory use, low battery, and disk pressure
- Event history and retrospective peak analysis
- HTML diagnostic report generation
- Light and dark theme support
- Quiet operation from the system tray
- Local-first architecture with no telemetry sent to third-party servers

### Requirements

- Python 3.9 or newer
- Windows, macOS, or Linux
- A desktop environment with system tray support

### Installation

```bash
git clone https://github.com/tolga-sparkles/silentGuard.git
cd silentGuard
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

On Windows PowerShell, activate the virtual environment with:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -e .
```

### Run

```bash
python -m silentguard
```

To open the developer test panel:

```bash
python -m silentguard --dev
```

On macOS and Linux, you can also install and launch the app in one step with `./run.sh`.

### Privacy

Performance measurements and process names remain in a local SQLite database. SilentGuard does not collect file contents, keystrokes, screenshots, passwords, or browsing history. See [PRIVACY.md](PRIVACY.md) for details.

## Technology

- Python
- PySide6 / Qt
- psutil
- PyQtGraph
- SQLite
- Jinja2

## Project Structure

```text
silentguard/
├── alerts/          # Alert state engine
├── analytics/       # Baselines, health scores, peaks, commentary
├── collector/       # System metric collectors
├── config/          # Application settings
├── database/        # SQLite persistence
├── notifications/   # Desktop notifications
├── reports/         # Diagnostic report generation
├── timeline/        # Event recording
└── ui/              # PySide6 interface
```

## Development

Install development dependencies and run the prototype test:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

## License

SilentGuard is released under the MIT License.
