from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import settings
from database import init_db
from routes import api_router, brand_kit_router, music_router, voice_generation_router
from routes.api_service import router as api_service_router
from services.api_service import router as api_keys_router

app = FastAPI(
    title="AI Video Studio",
    description="AI-generated videos from text",
    version="1.0.0"
)

# Initialize database schema on startup
init_db()

# Initialize API keys table
from services.api_service import init_api_keys_db
init_api_keys_db()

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
app.include_router(voice_generation_router, prefix="/api")
app.include_router(api_service_router)
app.include_router(api_keys_router, prefix="/api")

# Health endpoint
@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}

app.mount("/videos", StaticFiles(directory="/tmp/videos"), name="videos")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
