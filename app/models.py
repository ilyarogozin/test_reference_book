from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    Table,
    Text,
)
from sqlalchemy.orm import relationship
from app.database import Base
from geoalchemy2 import Geometry

org_activity = Table(
    "org_activity",
    Base.metadata,
    Column("organization_id", Integer, ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True),
    Column("activity_id", Integer, ForeignKey("activities.id", ondelete="CASCADE"), primary_key=True),
)


class PhoneNumber(Base):
    __tablename__ = "phone_numbers"
    id = Column(Integer, primary_key=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    number = Column(String(64), nullable=False)


class Building(Base):
    __tablename__ = "buildings"
    id = Column(Integer, primary_key=True)
    address = Column(Text, nullable=False)
    geom = Column(Geometry("POINT", srid=4326), nullable=False)

    organizations = relationship("Organization", back_populates="building", cascade="all, delete")


class Activity(Base):
    __tablename__ = "activities"
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False, unique=False)
    parent_id = Column(Integer, ForeignKey("activities.id", ondelete="SET NULL"), nullable=True, index=True)
    parent = relationship("Activity", remote_side=[id], backref="children")


class Organization(Base):
    __tablename__ = "organizations"
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False, index=True)
    building_id = Column(Integer, ForeignKey("buildings.id", ondelete="SET NULL"), nullable=True, index=True)

    building = relationship("Building", back_populates="organizations")
    phones = relationship("PhoneNumber", cascade="all, delete", lazy="selectin")
    activities = relationship("Activity", secondary=org_activity, lazy="selectin")
