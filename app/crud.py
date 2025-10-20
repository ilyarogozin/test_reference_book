from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from sqlalchemy.orm import selectinload
from typing import List, Optional, Dict, Any

from app import models, schemas
from geoalchemy2.elements import WKTElement


# ---------- Helper utilities ----------
async def _get_building_coords(db: AsyncSession, building_id: int) -> Optional[Dict[str, Any]]:
    """
    Возвращает dict: {"id", "address", "latitude", "longitude"} или None
    Использует ST_X/ST_Y для извлечения из geom
    """
    sql = text(
        "SELECT id, address, ST_Y(geom) as latitude, ST_X(geom) as longitude "
        "FROM buildings WHERE id = :id"
    )
    r = await db.execute(sql, {"id": building_id})
    row = r.fetchone()
    if not row:
        return None
    return {"id": int(row[0]), "address": row[1], "latitude": float(row[2]), "longitude": float(row[3])}


def _serialize_phone(phone: models.PhoneNumber) -> Dict[str, Any]:
    return {"id": int(phone.id), "number": phone.number}


def _serialize_activity(activity: models.Activity) -> Dict[str, Any]:
    return {"id": int(activity.id), "name": activity.name, "parent_id": int(activity.parent_id) if activity.parent_id else None}


async def _serialize_organization(db: AsyncSession, org: models.Organization) -> Dict[str, Any]:
    """
    Возвращает dict соответствующий OrganizationOut:
    {
      "id": int,
      "name": str,
      "building": {id,address,latitude,longitude} | None,
      "phones": [ {id, number}, ... ],
      "activities": [ {id,name,parent_id}, ... ]
    }
    """
    building = None
    if org.building_id:
        building = await _get_building_coords(db, org.building_id)

    phones = [_serialize_phone(p) for p in (org.phones or [])]
    activities = [_serialize_activity(a) for a in (org.activities or [])]

    return {
        "id": int(org.id),
        "name": org.name,
        "building": building,
        "phones": phones,
        "activities": activities,
    }


# ---------- CRUD: Buildings ----------
async def create_building(db: AsyncSession, b: schemas.BuildingCreate) -> Dict[str, Any]:
    wkt = WKTElement(f"POINT({b.longitude} {b.latitude})", srid=4326)
    obj = models.Building(address=b.address, geom=wkt)
    db.add(obj)
    await db.flush()
    # return serialized building
    return await _get_building_coords(db, obj.id)


async def list_buildings(db: AsyncSession) -> List[Dict[str, Any]]:
    sql = text("SELECT id, address, ST_Y(geom) as latitude, ST_X(geom) as longitude FROM buildings")
    r = await db.execute(sql)
    rows = r.fetchall()
    return [{"id": int(row[0]), "address": row[1], "latitude": float(row[2]), "longitude": float(row[3])} for row in rows]


# ---------- CRUD: Activities ----------
async def create_activity(db: AsyncSession, a: schemas.ActivityCreate) -> Dict[str, Any]:
    obj = models.Activity(name=a.name, parent_id=a.parent_id)
    db.add(obj)
    await db.flush()
    return {"id": int(obj.id), "name": obj.name, "parent_id": int(obj.parent_id) if obj.parent_id else None}


async def get_activity(db: AsyncSession, activity_id: int) -> Optional[models.Activity]:
    res = await db.execute(select(models.Activity).where(models.Activity.id == activity_id))
    return res.scalar_one_or_none()


# ---------- CRUD: Organizations (create / read / lists) ----------
async def create_organization(db: AsyncSession, o: schemas.OrganizationCreate) -> Dict[str, Any]:
    org = models.Organization(name=o.name, building_id=o.building_id)
    db.add(org)
    await db.flush()
    # phones
    for p in o.phones or []:
        org.phones.append(models.PhoneNumber(number=p.number))
    # activities
    if o.activity_ids:
        rows = await db.execute(select(models.Activity).where(models.Activity.id.in_(o.activity_ids)))
        activities = rows.scalars().all()
        for a in activities:
            org.activities.append(a)
    await db.flush()
    # сериализуйте и верните
    await db.refresh(org)
    return await _serialize_organization(db, org)


async def get_organization(db: AsyncSession, org_id: int) -> Optional[Dict[str, Any]]:
    res = await db.execute(
        select(models.Organization)
        .options(selectinload(models.Organization.phones), selectinload(models.Organization.activities))
        .where(models.Organization.id == org_id)
    )
    org = res.scalar_one_or_none()
    if not org:
        return None
    return await _serialize_organization(db, org)


async def list_orgs_by_building(db: AsyncSession, building_id: int) -> List[Dict[str, Any]]:
    res = await db.execute(
        select(models.Organization)
        .options(selectinload(models.Organization.phones), selectinload(models.Organization.activities))
        .where(models.Organization.building_id == building_id)
    )
    orgs = res.scalars().all()
    return [await _serialize_organization(db, o) for o in orgs]


async def list_orgs_by_activity(db: AsyncSession, activity_id: int) -> List[Dict[str, Any]]:
    stmt = (
        select(models.Organization)
        .join(models.org_activity)
        .where(models.org_activity.c.activity_id == activity_id)
        .options(selectinload(models.Organization.phones), selectinload(models.Organization.activities))
    )
    res = await db.execute(stmt)
    orgs = res.scalars().all()
    return [await _serialize_organization(db, o) for o in orgs]


async def search_orgs_by_name(db: AsyncSession, q: str) -> List[Dict[str, Any]]:
    stmt = (
        select(models.Organization)
        .where(models.Organization.name.ilike(f"%{q}%"))
        .options(selectinload(models.Organization.phones), selectinload(models.Organization.activities))
    )
    res = await db.execute(stmt)
    orgs = res.scalars().all()
    return [await _serialize_organization(db, o) for o in orgs]


# ---------- Activities descendants (CTE limit 3) ----------
async def get_activity_descendants(db: AsyncSession, activity_id: int) -> List[int]:
    query = text(
        """
        WITH RECURSIVE descendants AS (
            SELECT id, parent_id, 1 AS depth FROM activities WHERE id = :root
            UNION ALL
            SELECT a.id, a.parent_id, d.depth + 1 FROM activities a
            JOIN descendants d ON a.parent_id = d.id
            WHERE d.depth < 3
        )
        SELECT id FROM descendants;
        """
    )
    res = await db.execute(query, {"root": activity_id})
    ids = [int(r[0]) for r in res.fetchall()]
    return ids


async def list_orgs_by_activity_with_descendants(db: AsyncSession, activity_id: int) -> List[Dict[str, Any]]:
    ids = await get_activity_descendants(db, activity_id)
    if not ids:
        return []
    stmt = (
        select(models.Organization)
        .join(models.org_activity)
        .where(models.org_activity.c.activity_id.in_(ids))
        .options(selectinload(models.Organization.phones), selectinload(models.Organization.activities))
        .distinct()
    )
    res = await db.execute(stmt)
    orgs = res.scalars().all()
    return [await _serialize_organization(db, o) for o in orgs]


# ---------- Geo queries (PostGIS) ----------
async def list_orgs_within_radius(db: AsyncSession, latitude: float, longitude: float, radius_meters: float) -> List[Dict[str, Any]]:
    """
    ST_DWithin(b.geom::geography, point::geography, radius_in_meters)
    возвращаем сериализованные организации
    """
    sql = text(
        """
        SELECT o.id
        FROM organizations o
        JOIN buildings b ON o.building_id = b.id
        WHERE ST_DWithin(
            b.geom::geography,
            ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
            :radius
        )
        """
    )
    rows = await db.execute(sql, {"lat": latitude, "lon": longitude, "radius": radius_meters})
    ids = [int(r[0]) for r in rows.fetchall()]
    if not ids:
        return []
    stmt = (
        select(models.Organization)
        .where(models.Organization.id.in_(ids))
        .options(selectinload(models.Organization.phones), selectinload(models.Organization.activities))
    )
    res = await db.execute(stmt)
    orgs = res.scalars().all()
    return [await _serialize_organization(db, o) for o in orgs]


async def list_orgs_within_rectangle(db: AsyncSession, lat_min: float, lat_max: float, lon_min: float, lon_max: float) -> List[Dict[str, Any]]:
    """
    Envelope: ST_MakeEnvelope(xmin, ymin, xmax, ymax, srid)
    NB: ST_MakeEnvelope принимает (xmin, ymin, xmax, ymax) в порядке (lon_min, lat_min, lon_max, lat_max)
    """
    sql = text(
        """
        SELECT o.id
        FROM organizations o
        JOIN buildings b ON o.building_id = b.id
        WHERE ST_Intersects(
            b.geom,
            ST_MakeEnvelope(:lon_min, :lat_min, :lon_max, :lat_max, 4326)
        )
        """
    )
    rows = await db.execute(sql, {"lat_min": lat_min, "lat_max": lat_max, "lon_min": lon_min, "lon_max": lon_max})
    ids = [int(r[0]) for r in rows.fetchall()]
    if not ids:
        return []
    stmt = (
        select(models.Organization)
        .where(models.Organization.id.in_(ids))
        .options(selectinload(models.Organization.phones), selectinload(models.Organization.activities))
    )
    res = await db.execute(stmt)
    orgs = res.scalars().all()
    return [await _serialize_organization(db, o) for o in orgs]
