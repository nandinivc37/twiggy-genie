import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.database import Base, engine
from backend.app.models import Dish, Restaurant, User
from backend.app.api.restaurants import router as restaurants_router
from backend.app.api.menus import router as menus_router
from backend.app.api.auth import router as auth_router
from backend.app.api.cart import router as cart_router
from backend.app.api.orders import router as orders_router
from backend.app.api.agent import router as agent_router
from backend.app.mcp_server import mcp, mcp_asgi_app


@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.getenv("APP_ENV") != "test":
        Base.metadata.create_all(bind=engine)

    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform over MCP.",
    version="0.1.0",
    lifespan=lifespan,
)


app.include_router(restaurants_router)
app.include_router(menus_router)
app.include_router(auth_router)
app.include_router(cart_router)
app.include_router(orders_router)
app.include_router(agent_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://twiggy-genie-git-main-nandinivc37.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Twiggy Genie",
    }


@app.get("/")
def root():
    return {
        "message": "Welcome to Twiggy Genie!",
        "docs": "/docs",
    }


# Keep this LAST: FastMCP internally handles /mcp.
app.mount("/", mcp_asgi_app)
