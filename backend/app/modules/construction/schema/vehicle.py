from pydantic import BaseModel
from typing import Optional
from datetime import datetime




class VehicleSync(BaseModel):
    id: int;
    uuid: str;
    cuuid: str;
    vehicle_name: str;
    mileage_start: float;
    mileage_end: float;
    total_mileage: float;
    is_synced: Optional[bool] = None;
    datetime_synced: Optional[bool] = None;
    is_deleted: Optional[bool] = None;
    datetime_deleted: Optional[bool] = None;
