import os
import asyncpg
import logging

logger = logging.getLogger(__name__)

DATABASE_URL = os.environ["DATABASE_URL"]

_pool = None

async def init_pool():
    global _pool
    if _pool is None:
        try:
            _pool = await asyncpg.create_pool(DATABASE_URL)
            logger.info("Connected to PostGIS successfully.")
            await init_schema()
        except Exception as e:
            logger.error(f"Failed to connect to PostGIS: {e}")
            raise e

async def get_pool():
    if _pool is None:
        await init_pool()
    return _pool

async def close_pool():
    global _pool
    if _pool:
        await _pool.close()
        _pool = None
        logger.info("Closed PostGIS connection pool.")

async def init_schema():
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute("CREATE EXTENSION IF NOT EXISTS postgis;")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS routes (
                id SERIAL PRIMARY KEY,
                start_point geometry(Point, 4326),
                end_point geometry(Point, 4326),
                geometry geometry(LineString, 4326),
                distance numeric,
                duration numeric,
                created_at timestamp DEFAULT current_timestamp
            );
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_routes_start_point ON routes USING GIST(start_point);
            CREATE INDEX IF NOT EXISTS idx_routes_end_point ON routes USING GIST(end_point);
        """)
        logger.info("PostGIS schema initialized.")