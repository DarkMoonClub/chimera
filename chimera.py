#!/usr/bin/env python3
"""Convenience launcher so you can run ./chimera.py without installing."""
from chimera.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
