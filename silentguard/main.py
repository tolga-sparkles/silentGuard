"""Entry point for SilentGuard.

Architecture: Service-centric, GUI on-demand.
  - QApplication + TrayController always running
  - MainWindow created only when user clicks tray
  - MainWindow destroyed when closed (frees all widget memory)
  - Test Panel only with --dev flag
"""
import sys
import logging
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main() -> int:
    parser = argparse.ArgumentParser(description="SilentGuard — Bilgisayar Sağlığı Asistanı")
    parser.add_argument("--dev", action="store_true",
                        help="Geliştirici modu (Test Paneli görünür)")
    parser.add_argument("--log-level", default="INFO",
                        choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    args = parser.parse_args()

    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    from silentguard.ui.app import run_app
    return run_app(dev_mode=args.dev)


if __name__ == "__main__":
    raise SystemExit(main())
