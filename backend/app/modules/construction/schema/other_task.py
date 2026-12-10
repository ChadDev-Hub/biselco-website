
from pydantic import BaseModel
from datetime import date as date_type
from fastapi import UploadFile
from typing import Optional


class OtherTaskSync(BaseModel):
    id: int
    uuid: str
    cuuid: str
    date: date_type
    description: str
    latitude: float
    longitude: float
    image: UploadFile
    is_synced: Optional[bool] = None
    datetime_synced: Optional[str] = None
    is_deleted: Optional[bool] = None
    datetime_deleted: Optional[str] = None
    pct_acc: Optional[float] = None
    