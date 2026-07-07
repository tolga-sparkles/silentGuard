# SilentGuard Log Event Verisini PowerShell ile Gönderme Planı

## Amaç

SilentGuard içinde oluşan bazı önemli log satırlarını merkezi sunucuya göndermek istiyoruz.

Örnek log satırı:

```text
2026-07-07 10:39:06,453 [INFO] silentguard.analytics.peaks: Peak resolved: ram peak=76.4 duration=10s severity=1
```

Bu satır normalde sadece lokal log dosyasında kalır. Kurumsal kullanımda ise bu olayın merkezi sisteme düşmesi gerekir. Böylece Command Center üzerinde şu bilgiler görülebilir:

- Hangi cihazda RAM peak oluştu?
- Peak ne zaman başladı veya çözüldü?
- En yüksek değer kaçtı?
- Olay kaç saniye sürdü?
- Severity seviyesi neydi?
- Cihaz bu olayı düzenli şekilde sunucuya iletebiliyor mu?

Bu dokümanın amacı PowerShell ile hızlı bir gönderim planı çıkarmaktır. Ancak uzun vadeli doğru çözüm PowerShell değil, SilentGuard agent'ın kendi event sender mekanizmasıdır.

---

## Temel Yaklaşım

Log satırını sunucuya ham metin olarak göndermek yerine structured event haline çevirmek gerekir.

Yanlış yaklaşım:

```json
{
  "message": "2026-07-07 10:39:06,453 [INFO] silentguard.analytics.peaks: Peak resolved: ram peak=76.4 duration=10s severity=1"
}
```

Doğru yaklaşım:

```json
{
  "event_type": "peak_resolved",
  "metric": "ram",
  "peak": 76.4,
  "duration_sec": 10,
  "severity": 1,
  "level": "INFO",
  "source": "silentguard.analytics.peaks",
  "occurred_at": "2026-07-07T10:39:06.453+03:00",
  "hostname": "DESKTOP-001",
  "agent": "silentguard"
}
```

Bu sayede sunucu tarafında filtreleme, raporlama, alert timeline ve dashboard gösterimi çok daha düzgün yapılır.

---

## Gönderilecek Event Şeması

Önerilen event payload:

```json
{
  "event_id": "DESKTOP-001-20260707103906453-8f2a",
  "device_id": "optional-client-device-id",
  "hostname": "DESKTOP-001",
  "agent_name": "silentguard",
  "agent_version": "0.1.0",
  "event_type": "peak_resolved",
  "metric": "ram",
  "level": "INFO",
  "source": "silentguard.analytics.peaks",
  "message": "Peak resolved: ram peak=76.4 duration=10s severity=1",
  "raw_message": "2026-07-07 10:39:06,453 [INFO] silentguard.analytics.peaks: Peak resolved: ram peak=76.4 duration=10s severity=1",
  "occurred_at": "2026-07-07T10:39:06.453+03:00",
  "received_from": "powershell-log-forwarder",
  "data": {
    "peak": 76.4,
    "duration_sec": 10,
    "severity": 1
  }
}
```

### Alan Açıklamaları

| Alan | Açıklama |
|---|---|
| `event_id` | Aynı event'in tekrar işlenmesini önlemek için benzersiz ID |
| `device_id` | Agent tarafında üretilmiş kalıcı cihaz ID'si varsa gönderilir |
| `hostname` | Windows cihaz adı |
| `agent_name` | Veriyi üreten uygulama |
| `agent_version` | SilentGuard sürümü |
| `event_type` | `peak_resolved`, `peak_detected`, `alert_opened`, `alert_resolved` gibi tip |
| `metric` | `cpu`, `ram`, `disk`, `network` gibi metrik |
| `level` | Log seviyesi |
| `source` | Python logger adı |
| `message` | Parse edilmiş kısa mesaj |
| `raw_message` | Orijinal log satırı |
| `occurred_at` | Olayın gerçekleştiği zaman |
| `received_from` | Bu event'in PowerShell köprüsüyle geldiğini belirtir |
| `data` | Event tipine göre değişen detay alanları |

---

## Sunucu Endpoint Planı

PowerShell'in göndereceği endpoint genel event endpoint'i olmalıdır.

Önerilen endpoint:

```text
POST /api/v1/agent/events
```

Alternatif ama daha dar endpoint:

```text
POST /api/v1/agent/peaks
```

Tercih edilmesi gereken:

```text
POST /api/v1/agent/events
```

Çünkü ileride sadece peak event'leri değil, şu event'ler de gönderilebilir:

- Agent başlatıldı
- Agent durdu
- Agent yeniden başladı
- Offline buffer doldu
- Queue overflow oldu
- Collector hata verdi
- Config değişti
- Token yenilendi
- Alert açıldı
- Alert çözüldü
- Process snapshot alındı

Bu yüzden endpoint'in genel event modeliyle tasarlanması daha sağlıklı olur.

---

## Authentication Planı

PowerShell request'leri token olmadan gönderilmemelidir.

HTTP header:

```text
Authorization: Bearer <agent-token>
Content-Type: application/json
```

İlk pilot aşamasında token şu dosyadan okunabilir:

```text
C:\ProgramData\SilentGuard\config.json
```

Örnek config:

```json
{
  "server_url": "https://monitor.belediye.local/api/v1",
  "agent_token": "example-token",
  "device_id": "device-uuid",
  "agent_version": "0.1.0"
}
```

Production aşamasında token düz metin olarak tutulmamalıdır. Windows tarafında en doğru yaklaşım:

- Token'ı DPAPI ile korumak
- Config dosyasına sadece encrypted token yazmak
- Dosya ACL'ini sadece SYSTEM ve local admin okuyacak şekilde sınırlandırmak
- Token revoke ve rotate desteği eklemek

---

## PowerShell ile Manuel Test Planı

İlk aşamada log dosyasını dinlemeden, tek bir satırı manuel olarak göndererek API doğrulanır.

Örnek mantık:

```powershell
$ServerUrl = "https://monitor.belediye.local/api/v1/agent/events"
$Token = "example-token"

$Payload = @{
    event_id = "manual-test-001"
    hostname = $env:COMPUTERNAME
    agent_name = "silentguard"
    agent_version = "0.1.0"
    event_type = "peak_resolved"
    metric = "ram"
    level = "INFO"
    source = "silentguard.analytics.peaks"
    message = "Peak resolved: ram peak=76.4 duration=10s severity=1"
    raw_message = "2026-07-07 10:39:06,453 [INFO] silentguard.analytics.peaks: Peak resolved: ram peak=76.4 duration=10s severity=1"
    occurred_at = "2026-07-07T10:39:06.453+03:00"
    received_from = "powershell-log-forwarder"
    data = @{
        peak = 76.4
        duration_sec = 10
        severity = 1
    }
} | ConvertTo-Json -Depth 5

Invoke-RestMethod `
    -Method Post `
    -Uri $ServerUrl `
    -Headers @{ Authorization = "Bearer $Token" } `
    -ContentType "application/json" `
    -Body $Payload
```

Bu testin amacı:

- Endpoint çalışıyor mu?
- Token doğrulanıyor mu?
- JSON formatı kabul ediliyor mu?
- Sunucu event'i DB'ye yazıyor mu?
- Dashboard veya API üzerinden event görülebiliyor mu?

---

## Log Satırı Parse Planı

Örnek log satırı:

```text
2026-07-07 10:39:06,453 [INFO] silentguard.analytics.peaks: Peak resolved: ram peak=76.4 duration=10s severity=1
```

Parçalanacak alanlar:

| Parça | Değer |
|---|---|
| timestamp | `2026-07-07 10:39:06,453` |
| level | `INFO` |
| logger | `silentguard.analytics.peaks` |
| event name | `Peak resolved` |
| metric | `ram` |
| peak | `76.4` |
| duration | `10s` |
| severity | `1` |

PowerShell regex mantığı:

```powershell
$Pattern = '^(?<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) \[(?<level>[A-Z]+)\] (?<source>[^:]+): (?<event>Peak resolved): (?<metric>\w+) peak=(?<peak>[\d\.]+) duration=(?<duration>\d+)s severity=(?<severity>\d+)'
```

Parse başarılı olursa structured JSON üretilir.

Parse başarısız olursa satır tamamen çöpe atılmamalıdır. Bunun yerine şu tipte bir event gönderilebilir:

```json
{
  "event_type": "unparsed_log",
  "level": "INFO",
  "source": "powershell-log-forwarder",
  "raw_message": "orijinal satır",
  "parse_error": true
}
```

Bu yaklaşım ileride log formatı değiştiğinde veri kaybını azaltır.

---

## Log Dosyasını Canlı Dinleme Planı

Pilot aşamasında PowerShell, SilentGuard log dosyasını canlı takip edebilir.

Örnek log yolu:

```text
C:\ProgramData\SilentGuard\logs\silentguard.log
```

PowerShell mantığı:

```powershell
Get-Content "C:\ProgramData\SilentGuard\logs\silentguard.log" -Wait -Tail 0
```

Bu komut yeni eklenen satırları takip eder.

Akış:

1. Script başlar.
2. Config dosyasından server URL ve token okunur.
3. Log dosyası `Get-Content -Wait` ile dinlenir.
4. Her yeni satır regex ile kontrol edilir.
5. Sadece anlamlı SilentGuard event satırları seçilir.
6. Event JSON'a dönüştürülür.
7. Sunucuya POST edilir.
8. Başarısız olursa offline queue dosyasına yazılır.

---

## Hangi Loglar Gönderilmeli?

Her log satırını göndermek doğru değildir. Kurumsal sistemde gereksiz log taşımak hem maliyet hem de KVKK açısından risk doğurur.

İlk aşamada sadece şu event'ler gönderilmelidir:

| Log Olayı | Event Tipi |
|---|---|
| `Peak detected` | `peak_detected` |
| `Peak resolved` | `peak_resolved` |
| `Alert opened` | `alert_opened` |
| `Alert resolved` | `alert_resolved` |
| `Collector failed` | `collector_failed` |
| `Offline buffer overflow` | `offline_buffer_overflow` |
| `Agent started` | `agent_started` |
| `Agent stopped` | `agent_stopped` |
| `Config updated` | `config_updated` |

Gönderilmemesi gerekenler:

- Debug logları
- Tam command line bilgileri
- Dosya yolları ve kullanıcı doküman adları
- Browser geçmişi
- Ekran görüntüsü
- Pencere başlığı
- Gereksiz tekrar eden heartbeat logları

---

## Offline Queue ve Retry Planı

PowerShell script'i sunucuya her zaman ulaşamayabilir.

Olası sorunlar:

- Sunucu kapalı
- Ağ bağlantısı yok
- Sertifika hatası var
- Token geçersiz
- Endpoint geçici hata veriyor

Bu yüzden başarısız gönderimler lokal queue dosyasına yazılmalıdır.

Önerilen queue dosyası:

```text
C:\ProgramData\SilentGuard\event-queue.jsonl
```

Neden JSONL?

- Her satır ayrı JSON event olur
- Append etmek kolaydır
- Script crash olursa dosyanın tamamı bozulmaz
- Sonradan batch olarak göndermek kolaydır

Retry davranışı:

1. Script başlarken önce queue dosyasındaki bekleyen event'leri göndermeyi dener.
2. Başarılı olan event'ler queue'dan çıkarılır.
3. Yeni event gönderimi başarısız olursa queue'ya eklenir.
4. Queue limiti aşılırsa en eski event'ler drop edilir.
5. Drop olayı ayrıca `queue_overflow` event'i olarak raporlanır.

Önerilen limit:

```text
Maksimum 1000 event veya maksimum 10 MB queue dosyası
```

---

## Duplicate Event Önleme

Aynı event birden fazla kez gönderilebilir. Bu normaldir; retry mekanizmasının doğal sonucudur.

Bu yüzden her event'e deterministik `event_id` verilmelidir.

Örnek event ID üretim mantığı:

```text
hostname + timestamp + source + raw_message hash
```

Örnek:

```text
DESKTOP-001-20260707103906453-a91f7c2b
```

Sunucu tarafı aynı `event_id` tekrar gelirse:

- Duplicate insert yapmamalı
- Başarılı response dönebilir
- Event'i ikinci kez alert timeline'a yazmamalı

---

## Sunucu Tarafı Kayıt Modeli

Önerilen tablo:

```sql
CREATE TABLE agent_events (
    event_id        TEXT PRIMARY KEY,
    device_id       UUID NULL,
    hostname        TEXT NOT NULL,
    agent_name      TEXT NOT NULL,
    agent_version   TEXT NULL,
    event_type      TEXT NOT NULL,
    metric          TEXT NULL,
    severity        INTEGER NULL,
    level           TEXT NULL,
    source          TEXT NULL,
    message         TEXT NULL,
    raw_message     TEXT NULL,
    data            JSONB NOT NULL DEFAULT '{}'::jsonb,
    received_from   TEXT NULL,
    occurred_at     TIMESTAMPTZ NOT NULL,
    ingested_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

Index önerileri:

```sql
CREATE INDEX idx_agent_events_device_time ON agent_events(device_id, occurred_at DESC);
CREATE INDEX idx_agent_events_hostname_time ON agent_events(hostname, occurred_at DESC);
CREATE INDEX idx_agent_events_type_time ON agent_events(event_type, occurred_at DESC);
CREATE INDEX idx_agent_events_severity_time ON agent_events(severity, occurred_at DESC);
```

Bu tablo Command Center'da şu ekranları besleyebilir:

- Cihaz detay event timeline
- Son uyarılar
- Agent health geçmişi
- Collector hata geçmişi
- Peak geçmişi
- Audit'e yakın operasyon olayları

---

## Command Center Gösterim Planı

Bu event Command Center'da cihaz detayında timeline olarak görünmelidir.

Örnek gösterim:

```text
10:39:06  RAM peak resolved
Peak: %76.4
Duration: 10s
Severity: Warning
Source: silentguard.analytics.peaks
```

Ana dashboard'da ise sadece anlamlı özet gösterilmeli:

- Son 15 dakikada kaç peak çözüldü?
- Hangi cihazlarda tekrar eden RAM peak var?
- Hangi departmanda uyarı yoğunluğu arttı?
- Agent event gönderimi sağlıklı mı?

Her log satırını ana ekrana yığmak yanlış olur. Ana ekran özet, cihaz detayı ise timeline odaklı olmalıdır.

---

## Güvenlik ve KVKK Notları

Bu yapı dikkatli tasarlanmalıdır çünkü loglar hassas bilgi içerebilir.

Kurallar:

- HTTPS zorunlu olmalı
- Token kullanılmalı
- Token düz metin kalıcı saklanmamalı
- Process isimleri hassas kabul edilmeli
- Tam command line gönderilmemeli
- Dosya yolu, kullanıcı dokümanı, pencere başlığı gönderilmemeli
- Sadece operasyonel olarak gerekli event'ler gönderilmeli
- Sunucu tarafında RBAC uygulanmalı
- Hassas event görüntüleme audit log'a yazılmalı

PowerShell köprüsü sadece geçici/pilot çözüm olduğu için yetkileri dar tutulmalıdır.

---

## PowerShell Çözümünün Artıları

- Hızlı test edilir
- Agent koduna hemen dokunmadan pilot yapılabilir
- Windows ortamına doğal uyumludur
- API tasarımını erkenden doğrular
- Log formatından structured event üretme mantığı test edilir
- Kurumsal deployment öncesi küçük makinelerde denenebilir

---

## PowerShell Çözümünün Eksileri

- Kalıcı mimari için ideal değildir
- Ayrı script yönetimi gerekir
- Servis olarak çalıştırma ve restart yönetimi ek yük getirir
- Token saklama dikkat ister
- Log formatı değişirse parser kırılabilir
- Çok sayıda bilgisayarda script versiyon yönetimi zorlaşır
- Agent'ın kendi queue ve sender sistemiyle çift kayıt riski doğabilir

Bu yüzden PowerShell çözümü geçiş aracı olarak görülmelidir.

---

## Nihai Mimari Hedef

Uzun vadede hedef şu olmalıdır:

```text
SilentGuard analytics
    -> internal event object
    -> local event queue
    -> agent sender
    -> POST /api/v1/agent/events
    -> server ingest
    -> PostgreSQL agent_events
    -> Command Center timeline
```

Yani log dosyasını dışarıdan okumak yerine SilentGuard'ın kendi içinde event üretmesi daha sağlıklı olur.

PowerShell sadece geçici köprü:

```text
SilentGuard log file
    -> PowerShell parser
    -> POST /api/v1/agent/events
```

---

## Uygulama Sırası

### Faz 1: API Kontratını Netleştir

- `POST /api/v1/agent/events` endpoint'i belirlenir.
- Event JSON şeması kesinleştirilir.
- Required ve optional alanlar ayrılır.
- Duplicate event davranışı kararlaştırılır.

### Faz 2: Manuel PowerShell POST Testi

- Tek event JSON manuel gönderilir.
- Token header test edilir.
- Sunucuda kayıt oluştuğu doğrulanır.
- Hatalı token, eksik alan ve duplicate event test edilir.

### Faz 3: Regex Parser

- `Peak resolved` satırları parse edilir.
- `Peak detected` satırları eklenir.
- Parse edilemeyen satırlar `unparsed_log` olarak ele alınır.
- Unit seviyesinde farklı log satırı örnekleriyle test edilir.

### Faz 4: Log Tail Script

- Log dosyası `Get-Content -Wait` ile dinlenir.
- Sadece izinli event tipleri gönderilir.
- Gereksiz INFO/DEBUG satırları filtrelenir.

### Faz 5: Offline Queue

- Başarısız POST event'i JSONL dosyasına yazılır.
- Script başlangıcında queue flush denenir.
- Queue boyut limiti eklenir.
- Queue overflow event'i üretilir.

### Faz 6: Windows Servis veya Scheduled Task

- Pilot için Scheduled Task yeterli olabilir.
- Daha kalıcı kullanım için NSSM ile servis yapılabilir.
- Script crash olursa yeniden başlama davranışı eklenir.

### Faz 7: Agent İçine Taşıma

- PowerShell parser ile doğrulanan event şeması Python sender'a taşınır.
- SilentGuard log üretmek yerine internal event objesi üretir.
- Event queue ve metric queue birlikte yönetilir.
- PowerShell çözümü kapatılır.

---

## Kabul Kriterleri

Bu iş başarılı sayılmak için:

- Tek bir `Peak resolved` log satırı JSON event'e dönüştürülebilmeli
- Event token'lı şekilde sunucuya gönderilebilmeli
- Sunucu duplicate event'i ikinci kez yazmamalı
- Sunucu kapalıyken event lokal queue'ya düşmeli
- Bağlantı gelince queue temizlenmeli
- Parse edilemeyen satır veri kaybına uğramadan raw event olarak saklanabilmeli
- Command Center cihaz detayında event timeline'da görülebilmeli
- Hassas veri gönderilmediği doğrulanmalı

---

## Kısa Sonuç

PowerShell ile bu veriyi göndermek mümkündür ve pilot için mantıklıdır. Fakat ham log satırı göndermek yerine structured event payload oluşturulmalıdır.

Doğru akış:

```text
Log satırı -> PowerShell parser -> JSON event -> token'lı POST -> server -> Command Center
```

Kalıcı doğru çözüm:

```text
SilentGuard internal event -> agent queue -> sender -> server -> Command Center
```

Bu nedenle PowerShell kısa vadeli test ve köprü çözümüdür; nihai hedef SilentGuard agent'ın kendi event sender modülünü geliştirmektir.
