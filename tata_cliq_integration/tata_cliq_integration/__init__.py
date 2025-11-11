"""
Tata CLiQ marketplace integration toolkit.

This package provides a composable client, domain models, service abstractions,
and webhook helpers for connecting ERP platforms to the Tata CLiQ seller API.
"""

from __future__ import annotations

from importlib import metadata

try:  # pragma: no cover - fallback for editable installs
    __version__ = metadata.version("tata-cliq-integration")
except metadata.PackageNotFoundError:  # pragma: no cover
    __version__ = "0.1.0"

__all__ = ["__version__"]
