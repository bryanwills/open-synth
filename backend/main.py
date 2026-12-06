from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from config import settings
from routes import api_router, brand_kit_router, music_router

app = FastAPI(
    title="AI Video Studio",
    description="Open-source Synthesia alternative for AI-generated videos",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API docs
app.include_router(api_router, prefix="/api")
app.include_router(music_router, prefix="/api")
app.include_router(brand_kit_router, prefix="/api")

# Health endpoint
@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}

app.mount("/videos", StaticFiles(directory="/tmp/videos"), name="videos")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
