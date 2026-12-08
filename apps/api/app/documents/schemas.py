"""Response bodies of the documents API."""

from pydantic import BaseModel


class DocumentOut(BaseModel):
    id: str
    filename: str
    type: str
    version: int
    uploaded_at: str
    indexed: bool  # False: the document has no chunks, so it is not used for answers


class UploadError(BaseModel):
    error: str
    message: str
