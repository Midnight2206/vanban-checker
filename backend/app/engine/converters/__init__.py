"""Legacy charset codecs. Register a new one in registry.py; the walker stays the same."""

from app.engine.converters.registry import build_registry

__all__ = ["build_registry"]
