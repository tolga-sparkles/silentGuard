"""Network metric collector using psutil."""
import time
import psutil
from typing import Dict, Any, Tuple, Optional


_prev_counters: Optional[Tuple[float, int, int]] = None  # (timestamp, sent, recv)


def collect_network() -> Dict[str, Any]:
    """Return network I/O metrics with delta speed (bytes/sec)."""
    global _prev_counters
    net_io = psutil.net_io_counters()
    sent = net_io.bytes_sent
    recv = net_io.bytes_recv
    now = time.time()

    result = {
        "sent_total": sent,
        "recv_total": recv,
        "sent": 0,
        "recv": 0,
        "sent_speed": 0.0,
        "recv_speed": 0.0,
    }

    if _prev_counters is not None:
        prev_ts, prev_sent, prev_recv = _prev_counters
        dt = now - prev_ts
        result["sent"] = max(0, sent - prev_sent)
        result["recv"] = max(0, recv - prev_recv)
        if dt > 0:
            result["sent_speed"] = result["sent"] / dt
            result["recv_speed"] = result["recv"] / dt

    _prev_counters = (now, sent, recv)
    return result
