"""Actionable, user-safe error codes raised by the analysis pipeline."""

from __future__ import annotations

from typing import Any

# code -> (default user message, suggested fix)
ERROR_CATALOG: dict[str, tuple[str, str]] = {
    "EMPTY_FILE": (
        "The uploaded file is empty.",
        "Re-export the clip from your camera roll and upload it again.",
    ),
    "FILE_TOO_LARGE": (
        "The file is larger than the upload limit.",
        "Trim the clip to a single shot (2–6 seconds) before uploading.",
    ),
    "UNSUPPORTED_FORMAT": (
        "This file type is not supported.",
        "Upload an MP4 or MOV video recorded on your phone.",
    ),
    "DECODE_FAILED": (
        "The video could not be decoded. It may be corrupt or use an unusual codec.",
        "Re-record or re-export the clip as a standard MP4/MOV and try again.",
    ),
    "VIDEO_TOO_SHORT": (
        "The clip is too short to analyse.",
        "Include the whole shot: the stance, the backlift, the swing and the follow-through.",
    ),
    "VIDEO_TOO_LONG": (
        "The selected clip is longer than the supported range.",
        "Use the trim handles to select a single shot.",
    ),
    "LOW_FRAME_RATE": (
        "The frame rate is too low to time the action reliably.",
        "Record at 30 fps or higher — 60 fps is better.",
    ),
    "NO_PERSON_DETECTED": (
        "No batter could be detected in the clip.",
        "Make sure the whole body is in frame, the light is good, and nothing (nets, other players) blocks the view.",
    ),
    "LOW_VISIBILITY": (
        "Key body points were not visible clearly enough to analyse.",
        "Film closer with the full body in frame, avoid strong backlight, and keep the camera still.",
    ),
    "UNSUITABLE_VIEW": (
        "The camera angle does not suit this analysis.",
        "Film from straight behind the bowler, or square of the batter, at about hip height.",
    ),
    "MULTIPLE_PEOPLE": (
        "More than one person is clearly visible and the batter could not be identified confidently.",
        "Record a clip where the batter is the most prominent person in frame.",
    ),
    "ANALYSIS_FAILED": (
        "Something went wrong while analysing the clip.",
        "Try again. If it keeps failing, record a new clip following the capture guide.",
    ),
}


class AnalysisError(Exception):
    """Raised for expected, explainable failures (bad input, unusable footage)."""

    def __init__(self, code: str, message: str | None = None, **detail: Any) -> None:
        if code not in ERROR_CATALOG:
            code = "ANALYSIS_FAILED"
        default_msg, fix = ERROR_CATALOG[code]
        self.code = code
        self.message = message or default_msg
        self.fix = fix
        self.detail = detail
        super().__init__(f"{code}: {self.message}")

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "fix": self.fix, "detail": self.detail}
