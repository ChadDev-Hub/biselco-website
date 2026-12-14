
from fastapi import HTTPException, status, Depends 
from sqlalchemy.ext.asyncio import AsyncSession
from .....dependencies.db_session import get_session
from ..schema.requests_model import NewConnectionSyncRequests
from ....gis.franchise_area.services.get_location import verifyLocation
from sqlalchemy.dialects.postgresql import insert
from .....dependencies.bucket3 import upload_image
from ..model.new_connection import NewConnection, NewConnectionImage
from .....dependencies.hash_image import hash_image
from sqlalchemy import select
from datetime import datetime
from pytz import timezone
class PutNewConnectionService:
    def __init__(self, session: AsyncSession = Depends(get_session)):
        self.session = session
        
    async def check_image_hash(self, image_hash, current_new_connection_id):
        is_image_already_associated = (await self.session.execute(
            select(NewConnectionImage)
            .where(NewConnectionImage.image_hash == image_hash, 
                   NewConnectionImage.new_connection_id != current_new_connection_id)
        )).scalar_one_or_none()
        if is_image_already_associated:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Image already exists")
        is_image_already_exists = (await self.session.execute(
            select(NewConnectionImage)
            .where(NewConnectionImage.image_hash == image_hash,NewConnectionImage.new_connection_id == current_new_connection_id)
        )).scalar_one_or_none()
        if is_image_already_exists:
            return True
        else:
            return False
        
    async def sync_new_connection(self, data:NewConnectionSyncRequests):
        try:
            location = await verifyLocation(lon=data.lon, lat=data.lat, session=self.session)
            insertdata = {
                "uuid": data.uuid,
                "form_id": 4,
                "date_accomplished": data.date_accomplished,
                "consumer_name": data.consumer_name,
                "meter_brand": data.meter_brand,
                "meter_serial_no": data.meter_serial_no,
                "meter_sealed": data.meter_sealed,
                "multiplier": data.multiplier,
                "initial_reading": data.initial_reading,
                "remarks": data.remarks,
                "accomplished_by": data.accomplished_by,
                "location": f"{location.village} | {location.municipality}",
                "geom": location.geom,
                "is_synced": True,
                "datetime_synced": datetime.now(),
                "sitio": data.sitio,
                "is_deleted": data.is_deleted,
                "datetime_deleted": data.datetime_deleted
                
            }
            insert_stmt = insert(NewConnection).values(insertdata)
            upsert_stmt = insert_stmt.on_conflict_do_update(
                index_elements=[NewConnection.uuid],
                set_={
                    NewConnection.form_id: insert_stmt.excluded.form_id,
                    NewConnection.date_accomplished: insert_stmt.excluded.date_accomplished,
                    NewConnection.location: insert_stmt.excluded.location,
                    NewConnection.consumer_name: insert_stmt.excluded.consumer_name,
                    NewConnection.meter_brand: insert_stmt.excluded.meter_brand,
                    NewConnection.meter_serial_no: insert_stmt.excluded.meter_serial_no,
                    NewConnection.meter_sealed: insert_stmt.excluded.meter_sealed,
                    NewConnection.multiplier: insert_stmt.excluded.multiplier,
                    NewConnection.initial_reading: insert_stmt.excluded.initial_reading,
                    NewConnection.remarks: insert_stmt.excluded.remarks,
                    NewConnection.accomplished_by: insert_stmt.excluded.accomplished_by,
                    NewConnection.is_synced: insert_stmt.excluded.is_synced,
                    NewConnection.datetime_synced: insert_stmt.excluded.datetime_synced,
                    NewConnection.sitio: insert_stmt.excluded.sitio,
                    NewConnection.geom: insert_stmt.excluded.geom,
                    NewConnection.is_deleted: insert_stmt.excluded.is_deleted,
                    NewConnection.datetime_deleted: insert_stmt.excluded.datetime_deleted
                    }
            ).returning(NewConnection.id, NewConnection.uuid, NewConnection.datetime_synced, NewConnection.is_synced)
            new_connection = (await self.session.execute(upsert_stmt)).one()
            
            if data.image:
                image_hash = hash_image(data.image.file)
            
            image_exists = await self.check_image_hash(image_hash=image_hash, current_new_connection_id=new_connection.id)
            
            
            
            if not image_exists:
                image_url = await upload_image(file=data.image, folder="new_connection")
                img_insrt = {
                    "new_connection_id": new_connection.id,
                    "image": image_url,
                    "image_hash": image_hash
                }
                insrt_tmt = insert(NewConnectionImage).values(img_insrt)
                await self.session.execute(insrt_tmt)
            await self.session.commit()
          
            # CREATE NEW CONNECTION DATA
            new_connection_data = {
                "uuid": new_connection.uuid,    
                "is_synced": new_connection.is_synced,
                "datetime_synced": (new_connection.datetime_synced.astimezone(timezone('Asia/Manila'))).strftime("%Y-%m-%d %I:%M %p"),
            }
            return new_connection_data
        except Exception as e:
            await self.session.rollback()
            print("Error", e)
            raise