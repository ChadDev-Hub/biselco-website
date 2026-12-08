from fastapi import HTTPException, status, Depends
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select, update
from ..model.construction import LineConstruction, TransformerInstallation, Construction, LineConstructionImage, TransformerInstallationImage
from ....dependencies.hash_image import hash_image
from ....dependencies.bucket3 import upload_image
from ....dependencies.db_session import get_session
from datetime import datetime
from ...gis.franchise_area.services.get_location import verifyLocation
from sqlalchemy.ext.asyncio import AsyncSession
from ..schema.line_construction import LineConstructionSync
from geoalchemy2.functions import ST_Point
from pprint import pprint
from pytz import timezone
from ..schema.constuction import ConstructionSync
from ..schema.transformer import TransformerConstructionSync

class PostServices:
    def __init__(self, session: AsyncSession = Depends(get_session)):
        self.session = session
        self.manilaTimezone = timezone("Asia/Manila")

    async def verify_existing_image_hash(self, image_hash, current_line_id):
        # CHECK IF THE IMAGE IS ALREADY EXISTS AND ASSOCIATED TO OTHER LINE ID IF SO RETURN HHTTP EXCEPTION AND ROLLBACK THE SESSION
        existing_hash_image = (await self.session.execute(
            select(LineConstructionImage).where(
                LineConstructionImage.image_hash == image_hash,
                LineConstructionImage.line_construction_id != current_line_id
            )
        )).scalar_one_or_none()
        if existing_hash_image:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Image already exists")

        # CHECK IF IMAGE ALREADY EXIST AND ALREADY ASSOCIATED TO CURRENT LINE ID
        image_already_exist = (await self.session.execute(
            select(LineConstructionImage).where(
                LineConstructionImage.line_construction_id == current_line_id
            )
        )).scalar_one_or_none()

        if image_already_exist:
            return True
        else:
            return False

    async def synced_line_construction(self, data: LineConstructionSync):
        """
        Method for handling the data of a synced line construction and updating the database accordingly. It verifies the location of the line construction, inserts the task into the database, and updates the status of the construction. It also checks if the line construction already exists in the database and returns.
        Args:
            data (LineConstructionSync): The data to be inserted into the databse. default LineConstructionSync.

        Returns:
            dict: A dictionary containing the result of the operation. default dict.
        """
        try:
            # VERIFY LOCATION
            location = await verifyLocation(lat=data.lat, lon=data.lon, session=self.session)

            # INSERT LINE CONSTRUCTION TASK INTO THE DATABASE
            # FETCH THE CONSTRUCTION id by cuuid

            construction_id = (await self.session.execute(select(Construction.id).where(Construction.uuid == data.cuuid))).scalar_one()

            # INSERT STATTEMTNT
            insrt_stmt = insert(LineConstruction).values({
                LineConstruction.uuid: data.uuid,
                LineConstruction.construction_id: construction_id,
                LineConstruction.type: data.type,
                LineConstruction.line_type: data.line_type,
                LineConstruction.phasing: data.phasing,
                LineConstruction.pole_assembly: data.pole_assembly,
                LineConstruction.conductor: data.conductor,
                LineConstruction.neutral: data.neutral,
                LineConstruction.geometry: ST_Point(data.lon, data.lat),
                LineConstruction.village_id: location.village_id,
                LineConstruction.municipality_id: location.municipal_id,
                LineConstruction.is_synced: True,
                LineConstruction.date: data.date_accomplished,
                LineConstruction.pct_acc: data.pct_acc

            })
            # UPSERT STATEMENT
            upsrt_stmt = insrt_stmt.on_conflict_do_update(
                index_elements=["uuid"],
                set_={
                    LineConstruction.construction_id: insrt_stmt.excluded.construction_id,
                    LineConstruction.type: insrt_stmt.excluded.type,
                    LineConstruction.line_type: insrt_stmt.excluded.line_type,
                    LineConstruction.phasing: insrt_stmt.excluded.phasing,
                    LineConstruction.pole_assembly: insrt_stmt.excluded.pole_assembly,
                    LineConstruction.conductor: insrt_stmt.excluded.conductor,
                    LineConstruction.neutral: insrt_stmt.excluded.neutral,
                    LineConstruction.geometry: insrt_stmt.excluded.geometry,
                    LineConstruction.is_synced: insrt_stmt.excluded.is_synced,
                    LineConstruction.date: insrt_stmt.excluded.date,
                    LineConstruction.pct_acc: insrt_stmt.excluded.pct_acc
                }
            ).returning(LineConstruction.id, LineConstruction.uuid, LineConstruction.is_synced, LineConstruction.datetime_synced)

            result = (await self.session.execute(upsrt_stmt)).mappings().one()

            # VERIFY IMAGE HASH  ===========================================================
            image_hash = hash_image(data.image.file)

            verified = await self.verify_existing_image_hash(image_hash, result['id'])

            # UPLOAD IMAGE IF THE IMAGE IS NOT ASSOCIATED TO OTHER LINE ID OR THERE IS NO IMAGE

            if not verified:
                image_url = await upload_image(data.image, "line_construction")
                insrt_image = insert(LineConstructionImage).values({
                    LineConstructionImage.line_construction_id: result['id'],
                    LineConstructionImage.image: image_url,
                    LineConstructionImage.image_hash: image_hash
                })
                upsrt_image = insrt_image.on_conflict_do_update(
                    index_elements=[LineConstructionImage.id],
                    set_={
                        LineConstructionImage.line_construction_id: insrt_image.excluded.line_construction_id,
                        LineConstructionImage.image: insrt_image.excluded.image,
                        LineConstructionImage.image_hash: insrt_image.excluded.image_hash
                    }
                )
                await self.session.execute(upsrt_image)

            # VERIFY IMAGE HASH  ===========================================================
            await self.session.commit()
            return {
                "uuid": str(result['uuid']),
                "datetime_synced": (result['datetime_synced'].astimezone(self.manilaTimezone)),
                "is_synced": result["is_synced"]
            }
        except Exception as e:
            raise
    
    async def synced_transformer_construction(self, data:TransformerConstructionSync):
        """
        Method for syncing transformer construction into the database and verifying the image hash, locations, and other details. 

        Args:
            data (TransformerConstructionSync): The data to be synced into the database.
        Returns:
            dict: A dictionary containing the result of the operations.
        """
        # VERIFY LOCATIONS ===========================================================
        location = await verifyLocation(data.lon, data.lat)
        construction_id = (await self.session.execute(select(Construction.id).where(Construction.uuid == data.cuuid))).scalar_one()
        print(construction_id)
        # VERIFY LOCATIONS ===========================================================
     
        # INSERT CONSTRUCTIONS INTO THE DATABASE
        insrt_stmt = insert(TransformerInstallation).value({
            TransformerInstallation.uuid: data.uuid,
            TransformerInstallation.construction_id: construction_id,
            TransformerInstallation.transformer_type : data.transformer_type,
            TransformerInstallation.use_type : data.use_type,
            TransformerInstallation.phasing : data.phasing,
            TransformerInstallation.geometry : ST_Point(data.lon, data.lat),
            TransformerInstallation.village_id : location.village_id,
            TransformerInstallation.municipality_id : location.municipal_id,
            TransformerInstallation.is_synced: True,
            TransformerInstallation.date : data.date,
            TransformerInstallation.pct_acc : data.pct_acc
        })
        
       
            

        
        
    async def sync_constructions(self, data: ConstructionSync):
        try:
            # INSERT CONSTRUCTIONS INTO THE DATABASE
            insrt_stmt = insert(Construction).values({
                Construction.uuid: data.uuid,
                Construction.form_id: 2,
                Construction.activity: data.activity,
                Construction.date_accomplished: data.date,
                Construction.description: data.description,
                Construction.is_synced: True
            })
            upsrt_stmt = insrt_stmt.on_conflict_do_update(
                index_elements=["uuid"],
                set_={
                    Construction.activity: insrt_stmt.excluded.activity,
                    Construction.date_accomplished: insrt_stmt.excluded.date_accomplished,
                    Construction.description: insrt_stmt.excluded.description,
                    Construction.is_synced: insrt_stmt.excluded.is_synced
                }
            ).returning(Construction.is_synced, Construction.uuid, Construction.datetime_synced)
            result = (await self.session.execute(upsrt_stmt)).mappings().one()
            await self.session.commit()

            return {
                "uuid": str(result["uuid"]),
                "datetime_synced": result['datetime_synced'],
                "is_synced": result["is_synced"]
            }
        except Exception as e:
            print(e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=e)
