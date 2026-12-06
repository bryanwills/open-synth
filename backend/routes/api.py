from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
import json
import uuid
import os
from celery_app import app as celery_app
from workers.video import generate_video
from services.tts import generate_speech
from services.captions import generate_captions
from services.script_writer import generate_script, vary_script, improve_script
from config import settings

router = APIRouter()

# In-memory job store
jobs = {}

AVATARS = [
    {"id": "business_woman", "name": "Sarah", "preview": "https://ui-avatars.com/api/?name=Sarah+Wilson&background=E5BCEB&color=FFFFFF&size=180", "category": "professional"},
    {"id": "business_man", "name": "John", "preview": "https://ui-avatars.com/api/?name=John+Davis&background=4C9AFF&color=FFFFFF&size=180", "category": "professional"},
    {"id": "casual_woman", "name": "Emma", "preview": "https://ui-avatars.com/api/?name=Emma+Clark&background=AADDFF&color=FFFFFF&size=180", "category": "casual"},
    {"id": "casual_man", "name": "Mike", "preview": "https://ui-avatars.com/api/?name=Mike+Turner&background=99CCFF&color=FFFFFF&size=180", "category": "casual"},
    {"id": "teacher_woman", "name": "Ms. Johnson", "preview": "https://ui-avatars.com/api/?name=Ms.+Johnson&background=F0E68C&color=FFFFFF&size=180", "category": "professional"},
]

VOICES = [
    {"id": "en-US-GuyNeural", "name": "Guy", "language": "English (US)", "gender": "Male"},
    {"id": "en-US-JennyNeural", "name": "Jenny", "language": "English (US)", "gender": "Female"},
    {"id": "en-GB-RyanNeural", "name": "Ryan", "language": "English (UK)", "gender": "Male"},
]

TEMPLATES = [
    {
        "id": "onboarding",
        "name": "Employee Onboarding",
        "category": "training",
        "description": "Welcome new employees and orient them on company culture and policies.",
        "script": "Welcome to our team. As a new employee, you'll become an integral part of our company. We're proud of the culture we've built on trust, collaboration, and excellence. This training will help you understand our key values, policies, and the tools and systems we use every day. We look forward to working with you.",
        "avatar": "business_woman",
        "voice": "en-US-JennyNeural",
    },
    {
        "id": "product_demo",
        "name": "Product Demo",
        "category": "sales",
        "description": "Showcase your product features with a professional demonstration.",
        "script": "Our product simplifies how your team manages complex workflows. You can organize projects, assign tasks, and track progress in real time. We've designed an interface that is intuitive and powerful. Start a free trial today and see the difference our tool makes.",
        "avatar": "business_man",
        "voice": "en-US-GuyNeural",
    },
    {
        "id": "sales_pitch",
        "name": "Sales Pitch",
        "category": "sales",
        "description": "Persuasive sales presentation to convert prospective clients.",
        "script": "Investing in our product gives your business a competitive advantage. We combine cutting-edge technology with a personalized approach tailored to your needs. Our clients consistently report improved productivity and measurable growth. Book a free consultation and we'll show you exactly how we can help.",
        "avatar": "business_woman",
        "voice": "en-US-JennyNeural",
    },
    {
        "id": "customer_testimonial",
        "name": "Customer Testimonial",
        "category": "marketing",
        "description": "Share a compelling customer success story.",
        "script": "Since we started using this platform, our team has saved over fifty hours every month. The workflow features are seamless and the support has been outstanding. I'd highly recommend it to any organization looking to grow.",
        "avatar": "casual_woman",
        "voice": "en-US-JennyNeural",
    },
]


@router.post("/scripts/generate")
async def api_scripts_generate(request: Request):
    """Generate a video script using Claude AI."""
    body = await request.json()
    topic = body.get("topic")
    if not topic:
        raise HTTPException(status_code=422, detail="topic is required")

    tone = body.get("tone", "professional")
    length = body.get("length", "medium")

    try:
        result = generate_script(topic, tone, length)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Script generation failed: {e}")

    return {"script": result, "topic": topic, "tone": tone, "length": length}


@router.post("/scripts/vary")
async def api_scripts_vary(request: Request):
    """Generate a variation of an existing script."""
    body = await request.json()
    script = body.get("script")
    if not script:
        raise HTTPException(status_code=422, detail="script is required")

    style = body.get("style", "slightly shorter")

    try:
        result = vary_script(script, style)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Script variation failed: {e}")

    return {"script": result, "style": style}


@router.post("/scripts/improve")
async def api_scripts_improve(request: Request):
    """Improve an existing script based on optional feedback."""
    body = await request.json()
    script = body.get("script")
    if not script:
        raise HTTPException(status_code=422, detail="script is required")

    feedback = body.get("feedback", "")

    try:
        result = improve_script(script, feedback)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Script improvement failed: {e}")

    return {"script": result, "feedback": feedback}


@router.get("/avatars")
def list_avatars():
    return AVATARS


@router.get("/avatars/{avatar_id}")
def get_avatar(avatar_id: str):
    for avatar in AVATARS:
        if avatar["id"] == avatar_id:
            return avatar
    raise HTTPException(status_code=404, detail=f"Avatar '{avatar_id}' not found")


@router.get("/voices")
def list_voices():
    return VOICES


@router.get("/voices/{voice_id}")
def get_voice(voice_id: str):
    for voice in VOICES:
        if voice["id"] == voice_id:
            return voice
    raise HTTPException(status_code=404, detail=f"Voice '{voice_id}' not found")


@router.get("/templates")
def list_templates():
    return TEMPLATES


@router.get("/templates/{template_id}")
def get_template(template_id: str):
    for template in TEMPLATES:
        if template["id"] == template_id:
            return template
    raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found")


@router.post("/videos/create")
async def create_video(request: Request):
    """Submit a video generation job with JSON payload."""
    body = await request.json()
    job_id = str(uuid.uuid4())
    
    segments = body.get("segments")
    script = body.get("script")
    
    # Validate inputs - either single script or segments array
    if not segments:
        if not script or len(str(script).strip()) == 0:
            raise HTTPException(status_code=422, detail="Script cannot be empty")
    else:
        if not isinstance(segments, list) or len(segments) == 0:
            raise HTTPException(status_code=422, detail="Segments must be a non-empty array")
        for i, seg in enumerate(segments):
            if not seg.get("script") or len(str(seg["script"]).strip()) == 0:
                raise HTTPException(status_code=422, detail=f"Segment {i} script cannot be empty")
    
    # Support both avatar/avatar_id fields
    avatar_id = body.get("avatar") or body.get("avatar_id") or "business_woman"
    voice_id = body.get("voice") or body.get("voice_id") or "en-US-GuyNeural"
    
    # Music parameters
    music_id = body.get("music") or body.get("music_id")
    music_volume = 0.5  # default 50%
    if body.get("music_volume") is not None:
        try:
            music_volume = float(body.get("music_volume"))
            music_volume = max(0.0, min(1.0, music_volume))
        except (TypeError, ValueError):
            pass
    
    # Validate avatar and voice exist
    valid_avatars = [a["id"] for a in AVATARS]
    valid_voices = [v["id"] for v in VOICES]
    
    if avatar_id not in valid_avatars:
        raise HTTPException(status_code=422, detail=f"Invalid avatar '{avatar_id}'")
    if voice_id not in valid_voices:
        raise HTTPException(status_code=422, detail=f"Invalid voice '{voice_id}'")
    
    # Validate music track exists
    if music_id:
        from services.music import get_track
        if not get_track(music_id):
            raise HTTPException(status_code=422, detail=f"Invalid music track '{music_id}'")
    
    # Brand kit parameters
    brand_kit = body.get("brand_kit")
    
    # Submit the Celery task
    if segments:
        task = generate_video.delay(
            script=script or "",
            avatar_id=avatar_id,
            voice_id=voice_id,
            music_path=music_id,
            segments=segments,
        )
    else:
        task = generate_video.delay(
            script=script,
            avatar_id=avatar_id,
            voice_id=voice_id,
            music_id=music_id,
            music_volume=music_volume,
            brand_kit=brand_kit,
        )
    
    # Store job info
    jobs[job_id] = {
        "id": job_id,
        "task_id": task.id,
        "status": "pending",
        "script": script,
        "avatar_id": avatar_id,
        "voice_id": voice_id,
        "music_id": music_id,
        "download_url": None,
    }
    
    return {"id": job_id, "status": "pending"}


@router.get("/videos/{video_id}")
async def get_video_status(video_id: str):
    """Check video generation job status."""
    job = jobs.get(video_id)
    
    if not job:
        return {"id": video_id, "status": "not_found"}
    
    # Check task state
    task = celery_app.AsyncResult(job["task_id"])
    
    if task.state == "READY":  # Not started yet
        status = "pending"
    elif task.state == "PENDING":  # Not started, in queue
        status = "pending"
    elif task.state == "STARTED":  # Celery task running
        status = "processing"
    elif task.state == "SUCCESS":
        status = "completed"
        job["status"] = "completed"
        job["download_url"] = f"/api/videos/{video_id}/download"
    else:
        status = task.state
        job["status"] = status
    
    return {
        "id": video_id,
        "status": status,
        "download_url": job["download_url"],
    }


@router.get("/videos/{video_id}/download")
async def download_video(video_id: str):
    """Download the completed video file."""
    job = jobs.get(video_id)
    
    if not job:
        raise HTTPException(status_code=404, detail=f"Video '{video_id}' not found")
    
    # Check task state and get results
    task = celery_app.AsyncResult(job["task_id"])
    
    if task.state != "SUCCESS":
        raise HTTPException(status_code=404, detail=f"Video '{video_id}' not ready")
    
    result = task.get()
    
    # Video path is absolute path from generator
    video_path = result["video_path"]
    
    if not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail=f"Video file not found")
    
    return FileResponse(
        path=video_path,
        filename=f"video_{video_id}.mp4",
        media_type="video/mp4",
    )


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config import get_redis
    jobs_store = get_redis()
