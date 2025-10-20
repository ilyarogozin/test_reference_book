from app.database import AsyncSessionLocal, engine, Base
from app import models
from geoalchemy2 import WKTElement
from sqlalchemy import select


async def seed():
    async with AsyncSessionLocal() as db:
        async with engine.begin() as conn:
            # create tables if not exist (dev convenience)
            await conn.run_sync(Base.metadata.create_all)

        res = await db.execute(select(models.Organization).limit(1))
        if res.scalar_one_or_none():
            return

        # buildings
        b1 = models.Building(address="г. Москва, ул. Ленина 1, офис 3", geom=WKTElement("POINT(37.6173 55.7558)", srid=4326))
        b2 = models.Building(address="г. Санкт-Петербург, Невский пр., 10", geom=WKTElement("POINT(30.3351 59.9343)", srid=4326))
        db.add_all([b1, b2])
        await db.flush()

        # activities
        food = models.Activity(name="Еда")
        meat = models.Activity(name="Мясная продукция", parent=food)
        dairy = models.Activity(name="Молочная продукция", parent=food)
        cars = models.Activity(name="Автомобили")
        cargo = models.Activity(name="Грузовые", parent=cars)
        passenger = models.Activity(name="Легковые")
        parts = models.Activity(name="Запчасти", parent=passenger)
        accessories = models.Activity(name="Аксессуары", parent=passenger)
        db.add_all([food, meat, dairy, cars, cargo, passenger, parts, accessories])
        await db.flush()

        # organizations
        o1 = models.Organization(name='ООО "Рога и Копыта"', building=b1)
        o1.phones = [models.PhoneNumber(number="2-222-222"), models.PhoneNumber(number="8-923-666-13-13")]
        o1.activities = [meat, dairy]
        o2 = models.Organization(name='ИП Петров', building=b1)
        o2.phones = [models.PhoneNumber(number="3-333-333")]
        o2.activities = [dairy]
        o3 = models.Organization(name='АвтоМир', building=b2)
        o3.phones = [models.PhoneNumber(number="7-777-777")]
        o3.activities = [cargo, parts]
        db.add_all([o1, o2, o3])
        await db.commit()
