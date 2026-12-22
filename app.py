"""Compatibility entry point for old scripts, desktop links and tests."""
from studio.jobs import export_error
from main import main

__all__ = ["main", "export_error"]

if __name__ == "__main__":
    raise SystemExit(main())
