from pydantic import BaseModel
from typing import Optional
from datetime import date as date_type
from fastapi import UploadFile

class TransformerConstructionSync(BaseModel): 
    id: int
    uuid: str;
    cuuid: Optional[str] = None;
    task: str;
    date: date_type;
    pct_acc: Optional[float] = None; 
    transformer_type: int;
    use_type: str;
    phasing: str;
    lat: float;
    lon: float;
    # is_synced:Optional[bool] = None;
    # datetime_synced: Optional[date_type] = None;
    # is_deleted: Optional[bool] = None;
    # datetime_deleted: Optional[bool] = None;
    # image: UploadFile;
    