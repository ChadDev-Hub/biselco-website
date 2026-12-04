from pydantic import BaseModel
from typing import Optional
from datetime import date
class AttendanceStatus(BaseModel):
    id: int
    status: str



class Manpower(BaseModel):
    id: int
    assined_personnel: str
    reason_of_absence: str
    attendance_status: AttendanceStatus
    
    
class ManpowerStatusSync(BaseModel):
    id: int;
    uuid: str;
    cuuid: str;
    assigned_personnel: str;
    attendance_status: Optional[int] = None;
    reason_of_absence: Optional[str] = None;
    is_deleted: Optional[bool] = None;
    is_synced: Optional[bool] = None;
    datetime_deleted:Optional[date] = None;
    datetime_synced:Optional[str] = None;