
from fastapi import FastAPI

from backend.app.database import Base, engine
from backend.app.models import Dish, Restaurant

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform over MCP.",
    version="0.1.0",
)


@app.on_event("startup")
def create_tables():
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
