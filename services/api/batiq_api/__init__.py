"""BatIQ API service.

Thin orchestration around :mod:`batiq_analysis`: it owns persistence, media
storage, background jobs, privacy controls and coaching feedback, but never
computes biomechanics itself.
"""

API_VERSION = "v1"
SCHEMA_VERSION = "2026-11-01"
