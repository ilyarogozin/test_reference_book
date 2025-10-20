from fastapi import Header, HTTPException
from app.database import AsyncSessionLocal
from sqlalchemy.ext.asyncio import AsyncSession
import os
from typing import Optional

API_KEY = os.getenv("API_KEY", "super-secret-key")


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
        await session.commit()


def api_key_required(x_api_key: Optional[str] = Header(None)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    return True
