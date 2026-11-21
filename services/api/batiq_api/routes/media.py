from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse

from ..deps import storage_dep
from ..errors import APIError
from ..storage import ARTIFACTS, LocalStorage

router = APIRouter(prefix="/api/v1/media", tags=["media"])


@router.get("/{session_id}/{name}", summary="Signed, short-lived media access (supports Range requests)")
def media(
    session_id: str,
    name: str,
    exp: Annotated[int, Query()],
    sig: Annotated[str, Query(max_length=64)],
    storage: LocalStorage = Depends(storage_dep),
) -> FileResponse:
    if not storage.verify(session_id, name, exp, sig):
        raise APIError("MEDIA_LINK_EXPIRED")
    path = storage.path(session_id, name)
    if not path.exists():
        raise APIError("NOT_FOUND", "Media not found.")
    return FileResponse(path, media_type=ARTIFACTS[name], headers={"Cache-Control": "private, max-age=600", "X-Content-Type-Options": "nosniff"})
