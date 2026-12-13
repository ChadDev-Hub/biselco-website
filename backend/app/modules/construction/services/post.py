from fastapi import HTTPException, status, Depends
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select, update
from ..model.construction import LineConstruction, TransformerInstallation, Construction, LineConstructionImage, TransformerInstallationImage, ManpowerStatus, VehicleReport, OtherTask, OtherTaskImage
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
from ..schema.manpower import ManpowerStatusSync
from ..schema.vehicle import VehicleSync
from ..schema.other_task import OtherTaskSync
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

    async def verify_existing_transformer_image(self, image_hash, transformer_construction_id):
        """
        Methods for Verifying transformer Image.
        It check withere the image exists in the transformer image table and not associated with the transformer construction id or already associated. 
        Args:
            image_hash (sha64): Unique image hash created
            transformer_construction_id (int): Newly inserted trasnformer construction id
        Returns:
            boolean or Http Exception: Result of the process can be a True or False if image already associated with the specified transformer_construction_id if not associated but exists(associated with other transformer construction id) then raise Http exception that the image already exists  
        """
        existing_hash_image = (await self.session.execute(
            select(TransformerInstallationImage)
            .where(TransformerInstallationImage.transformer_installation_id != transformer_construction_id, TransformerInstallationImage.image_hash == image_hash)
        )).scalar_one_or_none()
        if existing_hash_image:
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Image already exists"
            )
        image_already_exists = (await self.session.execute(
            select(TransformerInstallationImage)
            .where(TransformerInstallationImage.transformer_installation_id == transformer_construction_id)
        )).scalar_one_or_none()
        if (image_already_exists):
            return True
        else:
            return False

    async def verifiy_existing_othertask_image(self, image_hash,other_task_id, other_task_description):
        existing_hash_image = (await self.session.execute(
            select(OtherTaskImage)
            .where(OtherTaskImage.image_hash == image_hash, OtherTaskImage.other_task_id != other_task_id)
        )).scalar_one_or_none()
        if(existing_hash_image):
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail=f"Other Task: {other_task_description} Image Already Exists"
            )
        image_already_exists = (await self.session.execute(
            select(OtherTaskImage)
            .where(OtherTaskImage.image_hash == image_hash, OtherTaskImage.other_task_id == other_task_id)
        )).scalar_one_or_none()
        if (image_already_exists):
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
                LineConstruction.pct_acc: data.pct_acc,
                LineConstruction.datetime_synced : datetime.now()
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
                    LineConstruction.pct_acc: insrt_stmt.excluded.pct_acc,
                    LineConstruction.datetime_synced : insrt_stmt.excluded.datetime_synced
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
                }).on_conflict_do_nothing()
                await self.session.execute(insrt_image)

            # VERIFY IMAGE HASH  ===========================================================
            await self.session.commit()
            return {
                "uuid": str(result['uuid']),
                "datetime_synced": (result['datetime_synced'].astimezone(self.manilaTimezone)),
                "is_synced": result["is_synced"]
            }
        except Exception as e:
            await self.session.rollback()
            raise

    async def synced_transformer_construction(self, data: TransformerConstructionSync):
        """
        Method for syncing transformer construction into the database and verifying the image hash, locations, and other details. 

        Args:
            data (TransformerConstructionSync): The data to be synced into the database.
        Returns:
            dict: A dictionary containing the result of the operations.
        """

        try:
            # VERIFY LOCATIONS ===========================================================
            location = await verifyLocation(data.lon, data.lat, self.session)
            construction_id = (await self.session.execute(select(Construction.id).where(Construction.uuid == data.cuuid))).scalar_one()

            # VERIFY LOCATIONS ===========================================================

            # INSERT CONSTRUCTIONS INTO THE DATABASE
            insrt_stmt = insert(TransformerInstallation).values({
                TransformerInstallation.uuid: data.uuid,
                TransformerInstallation.construction_id: construction_id,
                TransformerInstallation.transformer_type_id: data.transformer_type,
                TransformerInstallation.use_type: data.use_type,
                TransformerInstallation.phasing: data.phasing,
                TransformerInstallation.geometry: ST_Point(data.lon, data.lat),
                TransformerInstallation.village_id: location.village_id,
                TransformerInstallation.municipality_id: location.municipal_id,
                TransformerInstallation.is_synced: True,
                TransformerInstallation.date: data.date,
                TransformerInstallation.pct_acc: data.pct_acc,
                TransformerInstallation.datetime_synced : datetime.now()
            })

            upsrt_stmt = insrt_stmt.on_conflict_do_update(
                index_elements=[TransformerInstallation.uuid],
                set_={
                    TransformerInstallation.uuid: insrt_stmt.excluded.uuid,
                    TransformerInstallation.construction_id: insrt_stmt.excluded.construction_id,
                    TransformerInstallation.transformer_type_id: insrt_stmt.excluded.transformer_type_id,
                    TransformerInstallation.use_type: insrt_stmt.excluded.use_type,
                    TransformerInstallation.phasing: insrt_stmt.excluded.phasing,
                    TransformerInstallation.geometry: insrt_stmt.excluded.geometry,
                    TransformerInstallation.village_id: insrt_stmt.excluded.village_id,
                    TransformerInstallation.municipality_id: insrt_stmt.excluded.municipality_id,
                    TransformerInstallation.is_synced: True,
                    TransformerInstallation.date: insrt_stmt.excluded.date,
                    TransformerInstallation.pct_acc: insrt_stmt.excluded.pct_acc,
                    TransformerInstallation.datetime_synced : insrt_stmt.excluded.datetime_synced
                }
            ).returning(
                TransformerInstallation.id, TransformerInstallation.uuid, TransformerInstallation.is_synced, TransformerInstallation.datetime_synced
            )
            result = (await self.session.execute(upsrt_stmt)).mappings().one()

            # PROCESS AND HASH IMAGE AND VERIFY IT
            image_hash = hash_image(data.image.file)
            verified = await self.verify_existing_transformer_image(image_hash, result['id'])
         
            if not verified:
                image_url = await upload_image(data.image, folder="transformer_constructions")
                img_stmt = insert(TransformerInstallationImage).values(
                    {TransformerInstallationImage.transformer_installation_id: result['id'],
                     TransformerInstallationImage.image: image_url,
                     TransformerInstallationImage.image_hash: image_hash,
                     }
                )
                await self.session.execute(img_stmt)
            await self.session.commit()

            return {
                "uuid": str(result['uuid']),
                "datetime_synced": result['datetime_synced'].astimezone(self.manilaTimezone),
                "is_synced": result['is_synced']
            }
        except Exception as e:
            await self.session.rollback()
            raise

    async def sync_manpower_status(self, data: ManpowerStatusSync):
        """
        Method for Processing Manpower Status Data.
        It process ManpowerStatus Data and insert into the database including
        Args:
            data (ManpowerStatusSync): The data to processs and insert into the dabase. Default to ManpowerStatusSync
        Returns:
            dict: A dictionary containing the result of the operation. default dict.
        """
        try:
            construction_id = (await self.session.execute(select(Construction.id).where(Construction.uuid == data.cuuid))).scalar_one()
            insrt_stmt = insert(ManpowerStatus).values({
                ManpowerStatus.uuid: data.uuid,
                ManpowerStatus.construction_id: construction_id,
                ManpowerStatus.assigned_personnel: data.assigned_personnel,
                ManpowerStatus.attendance_status_id: data.attendance_status,
                ManpowerStatus.reason_of_absence: data.reason_of_absence,
                ManpowerStatus.is_synced: True,
                ManpowerStatus.datetime_synced: datetime.now()
                
            })
            upsrt_stmt = insrt_stmt.on_conflict_do_update(
                index_elements=[ManpowerStatus.uuid],
                set_={
                    ManpowerStatus.construction_id: insrt_stmt.excluded.construction_id,
                    ManpowerStatus.assigned_personnel: insrt_stmt.excluded.assigned_personnel,
                    ManpowerStatus.attendance_status_id: insrt_stmt.excluded.attendance_status_id,
                    ManpowerStatus.reason_of_absence: insrt_stmt.excluded.reason_of_absence,
                    ManpowerStatus.is_synced: insrt_stmt.excluded.is_synced,
                    ManpowerStatus.datetime_synced: insrt_stmt.excluded.datetime_synced
                }
            ).returning(ManpowerStatus.id, ManpowerStatus.uuid, ManpowerStatus.datetime_synced, ManpowerStatus.is_synced)
            result = (await self.session.execute(upsrt_stmt)).mappings().one()
            return {
                "uuid" : str(result['uuid']),
                "is_synced" : result['is_synced'],
                "datetime_synced": result['datetime_synced'].astimezone(self.manilaTimezone)
             }
        except Exception as e:
            await self.session.rollback()
            raise

    async def sync_constructions(self, data: ConstructionSync):
        try:
            # INSERT CONSTRUCTIONS INTO THE DATABASE
            insrt_stmt = insert(Construction).values({
                Construction.uuid: data.uuid,
                Construction.form_id: 2,
                Construction.activity: data.activity,
                Construction.date_accomplished: data.date,
                Construction.description: data.description,
                Construction.is_synced: True,
                Construction.datetime_synced: datetime.now()
            })
            upsrt_stmt = insrt_stmt.on_conflict_do_update(
                index_elements=["uuid"],
                set_={
                    Construction.activity: insrt_stmt.excluded.activity,
                    Construction.date_accomplished: insrt_stmt.excluded.date_accomplished,
                    Construction.description: insrt_stmt.excluded.description,
                    Construction.is_synced: insrt_stmt.excluded.is_synced,
                    Construction.datetime_synced : insrt_stmt.excluded.datetime_synced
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
            await self.session.rollback()
            raise 

    async def sync_vehicle(self, data: VehicleSync):
        """Sync and Store Vehicle Report
        Args:
            data (VehicleSync): VehicleSync object containing vehicle report details
        Returns:
            dict: Vehicle report details after sync
        """
        try:
            construction_id  = (await self.session.execute(select(Construction.id).where(Construction.uuid == data.cuuid))).scalar_one()
            
            insrt_stmt = insert(VehicleReport).values({
                VehicleReport.construction_id : construction_id,
                VehicleReport.uuid : data.uuid,
                VehicleReport.vehicle_name : data.vehicle_name,
                VehicleReport.mileage_start : data.mileage_start,
                VehicleReport.mileage_end : data.mileage_end,
                VehicleReport.is_synced : True,
                VehicleReport.datetime_synced : datetime.now()

            })
            upsrt_stmt = insrt_stmt.on_conflict_do_update(
                index_elements=[VehicleReport.uuid],
                set_={
                    VehicleReport.construction_id : insrt_stmt.excluded.construction_id,
                    VehicleReport.vehicle_name : insrt_stmt.excluded.vehicle_name,
                    VehicleReport.mileage_end : insrt_stmt.excluded.mileage_end,
                    VehicleReport.mileage_start : insrt_stmt.excluded.mileage_start,
                    VehicleReport.is_synced : insrt_stmt.excluded.is_synced,
                    VehicleReport.datetime_synced : insrt_stmt.excluded.datetime_synced
                }
            ).returning(VehicleReport.id, VehicleReport.uuid, VehicleReport.is_synced, VehicleReport.datetime_synced)
            result = (await self.session.execute(upsrt_stmt)).one()
            await self.session.commit()
            return {
                "uuid" : str(result.uuid),
                "is_synced" : result.is_synced,
                "datetime_synced" : result.datetime_synced.astimezone(self.manilaTimezone)
            }
        except Exception as e:
            self.session.rollback()
            raise
        
    async def sync_other_task(self, data: OtherTaskSync):
        """Sync Other task
                Args:
                    data (OtherTaskSync): Other task data
                Returns:
                    dict: Other Task Data
        """
        try:
            # SELECT THE EXISTING CONSTRUCTION RECORD
            construction_id = (await self.session.execute(select(Construction.id).where(Construction.uuid == data.cuuid))).scalar_one()
            
            # VERIFY LOCATION 
            location = await verifyLocation(data.lon, data.lat, self.session)
            
            # INSERT OTHER TASK
            insrt_stmt = insert(OtherTask).values({
                OtherTask.uuid : data.uuid,
                OtherTask.date : data.date, 
                OtherTask.construction_id : construction_id,
                OtherTask.description : data.description,
                OtherTask.is_synced : True,
                OtherTask.is_deleted : False,
                OtherTask.pct_acc : data.pct_acc,
                OtherTask.village_id : location.village_id,
                OtherTask.municipality_id : location.municipal_id,
                OtherTask.geometry : ST_Point(data.lon, data.lat)
            })
            
            uprt_stmt = insrt_stmt.on_conflict_do_update(
                index_elements=[OtherTask.uuid],
                set_={
                    OtherTask.construction_id : insrt_stmt.excluded.construction_id,
                    OtherTask.date: insrt_stmt.excluded.date,
                    OtherTask.description : insrt_stmt.excluded.description,
                    OtherTask.is_synced : insrt_stmt.excluded.is_synced,
                    OtherTask.is_deleted : insrt_stmt.excluded.is_deleted,
                    OtherTask.pct_acc : insrt_stmt.excluded.pct_acc,
                    OtherTask.village_id : insrt_stmt.excluded.village_id,
                    OtherTask.municipality_id : insrt_stmt.excluded.municipality_id,
                    OtherTask.geometry : insrt_stmt.excluded.geometry
                }
            ).returning(OtherTask.id, OtherTask.uuid,OtherTask.datetime_synced,OtherTask.is_synced, OtherTask.description)
            result = (await self.session.execute(uprt_stmt)).one()
            hashed_image= hash_image(data.image.file)
            verify_image = await self.verifiy_existing_othertask_image(hashed_image,result.id, result.description)
            if not verify_image:
                image_url = await upload_image(data.image, folder="other_task")
                insrt_image = insert(OtherTaskImage).values(
                    {   OtherTaskImage.other_task_id: result.id,
                        OtherTaskImage.image : image_url,
                        OtherTaskImage.image_hash : hashed_image,
                    }
                )
                await self.session.execute(insrt_image)
            await self.session.commit()
            return {
                "uuid" : str(result.uuid),
                "is_synced" : result.is_synced,
                "datetime_synced" : result.datetime_synced.astimezone(self.manilaTimezone),
            }
        except Exception as e:
            await self.session.rollback()
            raise