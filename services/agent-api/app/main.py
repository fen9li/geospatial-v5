from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.api.health import router as health_router
from app.api.agent import router as agent_router
from app.integrations.postgis import init_pool, close_pool

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_pool()
    yield
    # Shutdown
    await close_pool()

app = FastAPI(title="Geospatial Agent API", lifespan=lifespan)

app.include_router(health_router)
app.include_router(agent_router)
