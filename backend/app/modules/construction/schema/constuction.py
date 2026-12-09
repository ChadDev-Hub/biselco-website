from pydantic import BaseModel, field_validator
from .line_construction import Line
from typing import List,Optional, Generic, TypeVar
from datetime import date, datetime
from .manpower import Manpower
from .line_construction import LineConstructionSync
from .transformer import TransformerConstructionSync
from .vehicle import VehicleSync
from .manpower import ManpowerStatusSync
import json
from datetime import date as date_type

T = TypeVar("T", bound=BaseModel)
class FeatureCollection(BaseModel,Generic[T]):
    type: str
    features: List[T]

class Feature(BaseModel):
    type: str
    coordinates: List[float]

class Constructions(BaseModel,Generic[T]):
    id: int
    activity: str
    description: str
    date_accomplished: date
    centroid:Optional[Feature] = None
    feature_collection: FeatureCollection[T]
    
    @field_validator("centroid", mode="before")
    @classmethod
    def validate_centroid(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        
class LineConstruction(BaseModel):
    construction: Constructions[Line]
    
class ConstructionSync(BaseModel):
    id: int;
    uuid: str;
    activity: str;
    description: str;
    date: date_type;
    is_synced: Optional[bool] = None;
    is_deleted: Optional[bool] = None;
    datetime_deleted: Optional[str] = None;
    datetime_synced: Optional[str] = None;
    
class ConstructionSyncForm(BaseModel):
    construction: str
    
    
class SyncResult(BaseModel):
    uuid: str;
    is_synced: bool;
    datetime_synced: str;
    
    @field_validator("datetime_synced", mode="before")
    @classmethod
    def convert_date_to_str(cls, v):
        if isinstance(v, datetime):
            return v.strftime("%b %d, %Y %I:%M %p")
