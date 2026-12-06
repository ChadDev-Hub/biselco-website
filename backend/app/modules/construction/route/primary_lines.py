from sqlalchemy import  Text
from fastapi import APIRouter, HTTPException, status, Form, Depends
from typing import List
from ..services.get import GetServices
from ..schema.constuction import LineConstruction, ConstructionSync, SyncResult
from ..schema.manpower import AttendanceStatus
from ..schema.line_construction import LineConstructionSync
from ..services.post import PostServices
router = APIRouter(prefix="/construction", tags=["Construction"])

# GET ALL LINE CONSTRUCTION
@router.get("/distribution_lines", status_code=status.HTTP_200_OK, response_model=List[LineConstruction])
async def get_line_construction(
    get_services: GetServices = Depends(GetServices)
):
    return await get_services.get_line_construction()

@router.post("/line_task/sync", response_model=SyncResult)
async def construct_primary_lines(
    service:PostServices = Depends(PostServices),
    data: LineConstructionSync = Form(...),
):
    """
    It will get data from the request Body. 
    Args:
        data (NewPrimaryLine): New Construction Primary Line Includes the following fields:
            - activity: Literal["Line Construction"] = "Line Construction"
            - date_accomplished:date
            - type: Literal['Line Extension', 'New Line']
            - line_type: Literal['Primary', 'Secondary', 'Underbuilt']
            - phasing: str
            - pole_assembly: Optional[str] = None
            - conductor: str
            - neutral: Optional[str]
            - lat: float
            - lon: float
            - image: UploadFile
    """
    
    result = await service.synced_line_construction(data)
    return result

@router.get("/attendance_status", response_model=List[AttendanceStatus], response_description="Attendance Status Successfuly Fetched")
async def attendance_status(
    get_service:GetServices = Depends(GetServices)
):
    return await get_service.get_attendance_status()
    
    

# SYNC CONSTRUCTION ACTIVITY
@router.post("/sync", response_model=SyncResult)
async def sync_construction(
    services: PostServices = Depends(PostServices),
    data: ConstructionSync = Form(...), 
): 
    result = await services.sync_constructions(data)
    return result
    
