from sqlalchemy import select, func, or_, cast, Text
from ..schema.requests import NewPrimaryLine
from fastapi import APIRouter, HTTPException, status, Form, Depends
from typing import List
from ..services.post import PostServices
from ..services.get import GetServices
from ..schema.constuction import LineConstruction, ConstructionSync, ConstructionSyncForm
from ..schema.manpower import AttendanceStatus
router = APIRouter(prefix="/construction", tags=["Construction"])


# GET ALL LINE CONSTRUCTION
@router.get("/distribution_lines", status_code=status.HTTP_200_OK, response_model=List[LineConstruction])
async def get_line_construction(
    get_services: GetServices = Depends(GetServices)
):
    return await get_services.get_line_construction()

@router.post("/primary_lines/sync", status_code=status.HTTP_201_CREATED)
async def construct_primary_lines(
    data: NewPrimaryLine = Form(...),
    post_service:PostServices = Depends(PostServices), 
    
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
    
    res = await post_service.synced_line_construciton(data=data)
    
    return res

@router.get("/attendance_status", response_model=List[AttendanceStatus], response_description="Attendance Status Successfuly Fetched")
async def attendance_status(
    get_service:GetServices = Depends(GetServices)
):
    return await get_service.get_attendance_status()
    
    
from pprint import pprint  
# SYNC CONSTRUCTION ACTIVITY
@router.post("/sync")
async def sync_construction(
    data: ConstructionSync = Form(...), 
): 
    pprint(data)