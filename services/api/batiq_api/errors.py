"""Uniform error envelope: ``{"error": {"code", "message", "fix", "detail"}}``."""

from __future__ import annotations

from typing import Any

from batiq_analysis.errors import ERROR_CATALOG, AnalysisError
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

API_ERRORS: dict[str, tuple[int, str, str | None]] = {
    "NOT_FOUND": (404, "Not found.", None),
    "CONSENT_REQUIRED": (403, "Please review and accept the data and privacy notice before uploading.", "Open Settings → Privacy and accept the notice."),
    "INVALID_REQUEST": (422, "The request was not valid.", None),
    "SESSION_NOT_READY": (409, "This session has not finished processing yet.", "Wait for processing to complete."),
    "SESSION_BUSY": (409, "This session is already being processed.", "Wait for the current job to finish."),
    "ORIGINAL_NOT_RETAINED": (409, "The original upload was not kept, so the clip cannot be re-trimmed.", "Upload the clip again to choose a different section, or enable 'Keep originals' in Settings."),
    "EVENT_NOT_EDITABLE": (422, "That event cannot be corrected.", None),
    "EVENT_ORDER": (422, "Corrected events must stay in order.", "Keep the top of the backlift and the front-foot landing before impact."),
    "EVENT_OUT_OF_RANGE": (422, "The corrected time is outside the analysed clip.", None),
    "INVALID_TRIM": (422, "The trim range is not valid for this clip.", "Choose a start before the end, inside the clip."),
    "MEDIA_LINK_EXPIRED": (403, "This media link has expired or is invalid.", "Reload the page to get a fresh link."),
    "IDEMPOTENCY_CONFLICT": (409, "This upload key was already used for a different request.", "Retry with a new upload."),
    "RATE_LIMITED": (429, "Too many requests.", "Wait a moment and try again."),
}

ANALYSIS_STATUS = {
    "EMPTY_FILE": 400,
    "FILE_TOO_LARGE": 413,
    "UNSUPPORTED_FORMAT": 415,
    "DECODE_FAILED": 422,
    "VIDEO_TOO_SHORT": 422,
    "VIDEO_TOO_LONG": 422,
    "LOW_FRAME_RATE": 422,
}


class APIError(Exception):
    def __init__(self, code: str, message: str | None = None, *, status: int | None = None, fix: str | None = None, **detail: Any) -> None:
        if code in API_ERRORS:
            st, msg, fx = API_ERRORS[code]
        elif code in ERROR_CATALOG:
            st, (msg, fx) = ANALYSIS_STATUS.get(code, 422), ERROR_CATALOG[code]
        else:
            st, msg, fx = 400, code.replace("_", " ").capitalize(), None
        self.status = status or st
        self.code = code
        self.message = message or msg
        self.fix = fix or fx
        self.detail = detail
        super().__init__(self.message)

    @classmethod
    def from_analysis(cls, e: AnalysisError) -> APIError:
        d = e.to_dict()
        return cls(d["code"], d["message"], fix=d.get("fix"), **(d.get("detail") or {}))

    def body(self) -> dict[str, Any]:
        return {"error": {"code": self.code, "message": self.message, "fix": self.fix, "detail": self.detail}}


def install_handlers(app: FastAPI) -> None:
    @app.exception_handler(APIError)
    async def _api(_: Request, e: APIError):
        return JSONResponse(e.body(), status_code=e.status)

    @app.exception_handler(AnalysisError)
    async def _analysis(_: Request, e: AnalysisError):
        err = APIError.from_analysis(e)
        return JSONResponse(err.body(), status_code=err.status)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, e: RequestValidationError):
        errs = [{"loc": list(x.get("loc", [])), "msg": x.get("msg")} for x in e.errors()][:10]
        err = APIError("INVALID_REQUEST", errors=errs)
        return JSONResponse(err.body(), status_code=422)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, e: StarletteHTTPException):
        code = "NOT_FOUND" if e.status_code == 404 else "HTTP_ERROR"
        return JSONResponse({"error": {"code": code, "message": str(e.detail), "fix": None, "detail": {}}}, status_code=e.status_code)
