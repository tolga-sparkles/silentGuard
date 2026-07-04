"""Shared utilities for SilentGuard."""


def format_bytes(size: float) -> str:
    """Convert byte size to human-readable string."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} PB"
