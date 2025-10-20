from pydantic import BaseModel, constr
from typing import List, Optional


class PhoneNumberCreate(BaseModel):
    number: constr(min_length=1, max_length=64)


class PhoneNumberOut(BaseModel):
    id: int
    number: str

    class Config:
        orm_mode = True


class BuildingCreate(BaseModel):
    address: str
    latitude: float
    longitude: float


class BuildingOut(BaseModel):
    id: int
    address: str
    latitude: float
    longitude: float

    class Config:
        orm_mode = True


class ActivityCreate(BaseModel):
    name: str
    parent_id: Optional[int] = None


class ActivityOut(BaseModel):
    id: int
    name: str
    parent_id: Optional[int]

    class Config:
        orm_mode = True


class OrganizationCreate(BaseModel):
    name: str
    building_id: int
    phones: Optional[List[PhoneNumberCreate]] = []
    activity_ids: Optional[List[int]] = []


class OrganizationOut(BaseModel):
    id: int
    name: str
    building: Optional[BuildingOut]
    phones: List[PhoneNumberOut]
    activities: List[ActivityOut]

    class Config:
        orm_mode = True
