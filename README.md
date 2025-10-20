# TEST Reference Book (FastAPI + SQLAlchemy async + Alembic)

Запуск (локально, с Docker):

1. Установите Docker и docker-compose.
2. Из корня проекта выполните:
   docker-compose up --build -d

Сервис будет доступен по http://localhost:8000

API ключ:
- По умолчанию в docker-compose: X-API-Key: super-secret-key

Важные эндпоинты:
- POST /buildings
- GET  /buildings
- POST /activities
- POST /organizations
- GET  /organizations/{org_id}
- GET  /organizations/by-building/{building_id}
- GET  /organizations/by-activity/{activity_id}
- GET  /organizations/by-activity-tree/{activity_id}
- GET  /organizations/search?q=...
- GET  /organizations/within-radius?lat=...&lon=...&radius_meters=...
- GET  /organizations/within-rect?lat_min=...&lat_max=...&lon_min=...&lon_max=...

Миграции (alembic):
- Файлы миграций лежат в alembic/.
- Чтобы применить миграции вручную (если хотите), настройте переменную окружения SQLAlchemy URL и выполните:
  alembic upgrade head
- НО в общем случае миграции выполняются автоматически
