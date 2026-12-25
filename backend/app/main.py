
import os

from fastapi import FastAPI

from backend.app.database import Base, engine
from backend.app.models import Dish, Restaurant
from backend.app.api.restaurants import router as restaurants_router
from backend.app.api.menus import router as menus_router
from backend.app.models import User
from backend.app.api.auth import router as auth_router

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform over MCP.",
    version="0.1.0",
)


app.include_router(restaurants_router)
app.include_router(menus_router)
app.include_router(auth_router)



@app.on_event("startup")
def create_tables():
    if os.getenv("APP_ENV") != "test":
        Base.metadata.create_all(bind=engine)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Twiggy Genie API",
    }


@app.get("/")
def root():
    return {
        "message": "Welcome to Twiggy Genie!",
        "docs": "/docs",
    }
