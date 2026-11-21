"""BatIQ analysis package.

Layering (outer layers may import inner ones, never the reverse):

    pipeline            orchestration, progress, error codes
    pose / video        I/O: decoding, model inference (replaceable adapters)
    quality, tracking   athlete selection, label repair, camera/view checks
    phases, metrics     temporal event detection and metric definitions
    geometry, signal    pure, deterministic numeric functions (no I/O)
"""

ANALYSIS_VERSION = "2.1.0"
"""Semantic version of the analysis method. Bump MAJOR when metric formulas or event rules
change in a way that makes results incomparable with earlier sessions (trends only join
sessions with the same major version); MINOR and PATCH for changes that keep them comparable."""

__all__ = ["ANALYSIS_VERSION"]
