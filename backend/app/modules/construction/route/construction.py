from sqlalchemy import  Text
from fastapi import APIRouter, HTTPException, status, Form, Depends
from typing import List
from ..services.get import GetServices
from ..schema.constuction import LineConstruction, ConstructionSync, SyncResult
from ..schema.manpower import AttendanceStatus
from ..schema.line_construction import LineConstructionSync
from ..services.post import PostServices
from ..schema.transformer import TransformerConstructionSync
from ..schema.manpower import ManpowerStatusSync
from ..schema.vehicle import VehicleSync
from ..schema.other_task import OtherTaskSync
from typing import Optional
router = APIRouter(prefix="/construction", tags=["Construction"])

# GET ALL LINE CONSTRUCTION
@router.get("/distribution_lines", status_code=status.HTTP_200_OK, response_model=List[LineConstruction])
async def get_line_construction(
    get_services: GetServices = Depends(GetServices)
):
    return await get_services.get_line_construction()
# GET ALL ATTENDANCE STATUS
@router.get("/attendance_status", response_model=List[AttendanceStatus], response_description="Attendance Status Successfuly Fetched")
async def attendance_status(
    get_service:GetServices = Depends(GetServices)
):
    return await get_service.get_attendance_status()

# SYNC ROUTES ========================================================================================================================
@router.post("/line_task/sync", response_model=SyncResult)
async def construct_primary_lines(
    service:PostServices = Depends(PostServices),
    data: LineConstructionSync = Form(...),
):
    """
    Synchronize a primary line construction task.

    This endpoint processes and synchronizes line construction data
    submitted through a multipart/form-data request.

    Args:
        service (PostServices): Service responsible for processing
            construction synchronization operations.
        data (LineConstructionSync): Line construction task data
            submitted through the request form.

    Returns:
        SyncResult: Result of the synchronization operation.
    """
    result = await service.synced_line_construction(data)
    return result

@router.post("/transformer_task/sync", response_model=SyncResult)
async def transformer_task_async(
    service: PostServices = Depends(),
    data: TransformerConstructionSync = Form(...),
):
    """
    Synchronize a transformer installation task.
    This endpoint processes and synchronizes transformer installation data
    Args:
        service (PostServices): Service responsible for processing construction synchronization operations.
        data (TransformerConstructionSync): Transformer installation task data submitted through the request form.
    Returns:
        SyncResult: Result of the synchronization operation.
    """
    result = await service.synced_transformer_construction(data)
    return result

# SYNC CONSTRUCTION ACTIVITY
@router.post("/sync", response_model=SyncResult)
async def sync_construction(
    services: PostServices = Depends(PostServices),
    data: ConstructionSync = Form(...), 
): 
    """
    Syncs a construction task with the backend system.
    This endpoint Sync and process Contruction Activity

    Args:
        services (PostServices): Service responsible for processing the construction data.
        data (ConstructionSync): Construction data sent through multipart/form-data format.
    Returns:
        SyncResult: Result of the synchronization operation.
    """
    result = await services.sync_constructions(data)
    return result
    
# SYNCE MANPOWER STATUS
@router.post("/manpower_status/sync",response_model=SyncResult)
async def sync_manpower_status(
    services:PostServices = Depends(PostServices),
    data: ManpowerStatusSync = Form(...)
):
    """
    Sync construction manpower status
    This end point Sync and process construction activity
    Args:
        services (PostServices, optional): Service responsible for processing the manpower data. Defaults to Depends(PostServices).
        data (ManpowerStatusSync, optional): Manpower Status Data sent through multipart/form-data format. Defaults to Form(...).
    
    Resturns:
        SyncResult: Result of the synchronization operation
    """
    
    result = await services.sync_manpower_status(data)
    return result

@router.post("/vehicle_report/sync", response_model=SyncResult)
async def sync_manpower_status(
    services: PostServices = Depends(PostServices),
    data: VehicleSync = Form(...)
):
    result = await services.sync_vehicle(data)
    return result

@router.post("/other_task/sync", response_model=SyncResult)
async def sync_other_task(
    services:PostServices = Depends(PostServices),
    data:OtherTaskSync = Form(...)
): 
    """Sync Other task and store the 

    Args:
        services (PostServices, optional): Service responsible for processing the data. Defaults to Depends(PostServices).
        data (OtherTaskSync, optional): Data send through multi-part/form . Defaults to Form(...).
    Returns:
        SyncResult: Result of the synchronization operation
    """
    
    result = await services.sync_other_task(data)
    print(result)
    return result

# SYNC ROUTES ========================================================================================================================
