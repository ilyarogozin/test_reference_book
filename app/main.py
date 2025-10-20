from fastapi import FastAPI, Depends, HTTPException, Query
from app import crud, schemas
from app.dependencies import api_key_required, get_db
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import uvicorn
import os

app = FastAPI(title="Org Catalog API")


@app.on_event("startup")
async def startup_event():
    # optional: seed DB if env var set
    if os.getenv("SEED_DB", "1") == "1":
        from app.seed_data import seed
        await seed()


# Buildings
@app.post("/buildings", response_model=schemas.BuildingOut, dependencies=[Depends(api_key_required)])
async def create_building(b: schemas.BuildingCreate, db: AsyncSession = Depends(get_db)):
    return await crud.create_building(db, b)


@app.get("/buildings", response_model=List[schemas.BuildingOut], dependencies=[Depends(api_key_required)])
async def list_buildings(db: AsyncSession = Depends(get_db)):
    return await crud.list_buildings(db)


# Activities
@app.post("/activities", response_model=schemas.ActivityOut, dependencies=[Depends(api_key_required)])
async def create_activity(a: schemas.ActivityCreate, db: AsyncSession = Depends(get_db)):
    # enforce max nesting of 3 levels
    if a.parent_id:
        parent = await crud.get_activity(db, a.parent_id)
        if not parent:
            raise HTTPException(status_code=400, detail="parent activity not found")
        # compute depth by walking up
        depth = 1
        cur = parent
        while cur and cur.parent_id:
            depth += 1
            if depth >= 3:
                break
            cur = await crud.get_activity(db, cur.parent_id)
        if depth >= 3:
            raise HTTPException(status_code=400, detail="Max activity nesting (3) exceeded")
    return await crud.create_activity(db, a)


# Organizations
@app.post("/organizations", response_model=schemas.OrganizationOut, dependencies=[Depends(api_key_required)])
async def create_org(o: schemas.OrganizationCreate, db: AsyncSession = Depends(get_db)):
    # basic validation building exists
    b = await db.get(type=crud.models.Building, ident=o.building_id) if hasattr(crud, "models") else None
    res = await db.execute(select(crud.models.Building).where(crud.models.Building.id == o.building_id))
    if res.scalar_one_or_none() is None:
        raise HTTPException(status_code=400, detail="building not found")
    return await crud.create_organization(db, o)


@app.get("/organizations/{org_id}", response_model=schemas.OrganizationOut, dependencies=[Depends(api_key_required)])
async def get_org(org_id: int, db: AsyncSession = Depends(get_db)):
    org = await crud.get_organization(db, org_id)
    if not org:
        raise HTTPException(status_code=404, detail="organization not found")
    return org


@app.get("/organizations/by-building/{building_id}", response_model=List[schemas.OrganizationOut], dependencies=[Depends(api_key_required)])
async def get_orgs_by_building(building_id: int, db: AsyncSession = Depends(get_db)):
    return await crud.list_orgs_by_building(db, building_id)


@app.get("/organizations/by-activity/{activity_id}", response_model=List[schemas.OrganizationOut], dependencies=[Depends(api_key_required)])
async def get_orgs_by_activity(activity_id: int, db: AsyncSession = Depends(get_db)):
    return await crud.list_orgs_by_activity(db, activity_id)


@app.get("/organizations/by-activity-tree/{activity_id}", response_model=List[schemas.OrganizationOut], dependencies=[Depends(api_key_required)])
async def get_orgs_by_activity_tree(activity_id: int, db: AsyncSession = Depends(get_db)):
    return await crud.list_orgs_by_activity_with_descendants(db, activity_id)


@app.get("/organizations/search", response_model=List[schemas.OrganizationOut], dependencies=[Depends(api_key_required)])
async def search_orgs(q: str = Query(..., min_length=1), db: AsyncSession = Depends(get_db)):
    return await crud.search_orgs_by_name(db, q)


@app.get("/organizations/within-radius", response_model=List[schemas.OrganizationOut], dependencies=[Depends(api_key_required)])
async def orgs_within_radius(
    lat: float = Query(...), lon: float = Query(...), radius_meters: float = Query(..., gt=0), db: AsyncSession = Depends(get_db)
):
    return await crud.list_orgs_within_radius(db, lat, lon, radius_meters)


@app.get("/organizations/within-rect", response_model=List[schemas.OrganizationOut], dependencies=[Depends(api_key_required)])
async def orgs_within_rect(
    lat_min: float = Query(...), lat_max: float = Query(...), lon_min: float = Query(...), lon_max: float = Query(...), db: AsyncSession = Depends(get_db)
):
    return await crud.list_orgs_within_rectangle(db, lat_min, lat_max, lon_min, lon_max)

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.getenv("PORT", 8000)), reload=True)
