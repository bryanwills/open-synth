Updated: 2026-12-07 by Claude

# Project state

## 2026-12-17: Nexus + MealForge integration plan (branch claude/nexus-mealforge-integration, docs only)

### Done
- docs/INTEGRATION-NEXUS-MEALFORGE.md: plan for open-synth as the render service for Nexus (avatar, MCP tools) and MealForge (premium step-by-step cooking videos), phases 0 to 4, risks, model licenses, commands.
- docs/contracts/render-request.schema.json: v1 render request contract (example in the plan validates against it).

### Next
- Phase 0 on its own branch (claude/render-api-v1): Kokoro TTS engine, /api/v1/renders with scene overlays and chapters, webhook with HMAC, MCP server, REDIS_URL from env, longer task time limit, gpu/cpu queues.
- Replace the GitHub profile-picture placeholder avatars (real people) with card_only defaults.

### Open questions
- Presenter for MealForge: Bryan's face or a stock/generated chef avatar?
- Voice for MealForge: Kokoro bm_george or Bryan's cloned voice (Phase 2)?

### Decisions
- Kokoro (Apache 2.0) is the default voice; edge-tts is dev only.
- MuseTalk 1.5 is the first lip-sync candidate (MIT code, weights allowed commercially per its model page).
- Non-commercial models (F5-TTS, XTTS-v2, Wav2Lip) are not used for MealForge.

### UNVERIFIED
- /api/service/videos looks broken (task name and args do not match workers/video.py; workers/tasks.py is not in the Celery include list). Not run.
- Whether Kokoro is running on ai-nuc :8880. MuseTalk VRAM and speed on a 3090 Ti. Licenses of MuseTalk's dependency weights. InsightFace buffalo_l (used by LivePortrait) being non-commercial.
Updated: 2026-12-07 by Claude

All 18 tests pass (18/18):
- 9 API integration tests
- 9 video generation integration tests (each generates a real MP4 video, takes ~2 minutes total)

## Done
- Added job persistence with PostgreSQL via SQLAlchemy ORM and Job model
- Worker tasks now track job completion status in database
- API routes use database job storage instead of in-memory store
- init_db() called automatically on FastAPI startup
- Updated config.py with enhanced environment variable support
- All original features (APIs, avatars, voices, templates, music, brand kits, voice gen)
- Created backend service: backend/services/script_writer.py
- Added three API endpoints: POST /api/scripts/generate, POST /api/scripts/vary, POST /api/scripts/improve
- Added anthropic to backend/requirements.txt
- Created frontend ScriptWriter component in frontend/src/ScriptWriter.tsx integrated into Step 1 of the editor
- Added integration tests for scripts API in backend/tests/test_scripts.py
- Designed complete architecture (frontend, backend, infra)
- Built frontend SPA with video editor UI, avatar/voice pickers, template selection
- Built backend API: user auth, video generation, job management, avatar library, voices, templates, brand kits, downloads
- Created infrastructure configs: Docker Compose, Nginx, CI/CD pipelines (prod/test)
- Created documentation: README, API spec, architecture docs
- Fixed backend import issue (`from routes import api_router` → `from routes.api import api_router`)
- Fixed moviepy 2.x API compatibility issues:
  - Use `size` instead of `fontsize` parameter
  - Use `text_align` instead of `align` parameter
  - Use `bg_color=None` instead of `bg_color="transparent"` for transparent backgrounds
  - Use `CompositeVideoClip` instead of `.overlay()` method for video compositing
  - Cast float size values to `int` to avoid TypeError
- Updated API response format: `{"id": ..., "status": "pending"}`
- Updated download endpoint to use `FileResponse` instead of JSON URL for actual MP4 file download
- Verified end-to-end video generation:
  - Video jobs complete successfully
  - Generated videos can be downloaded as real MP4 files
  - TTS generates speech, moviepy composites avatar + text + audio
- Added teacher_woman avatar to complete test coverage (test_avatar_selection test)
- Updated config.py with enhanced environment variable support (API_HOST, API_PORT, SECRET_KEY, ANTHROPIC_API_KEY)
- Added job persistence with PostgreSQL via SQLAlchemy ORM and Job model
- Worker tasks now track job completion status in database
- API routes use database job storage instead of in-memory store
- init_db() called automatically on FastAPI startup

## Next
- Run integration tests for scripts API (requires ANTHROPIC_API_KEY)
- Implement user authentication (JWT tokens)
- Optimize avatar display (currently static image, not real avatar video)
- Test avatar video generation end-to-end from browser
- Expand avatar library with more prebuilt avatar choices
- Add random avatar selection endpoint
- Add music/soundtrack selection and generation capabilities
- Update API documentation for new features

## Next
- Run integration tests for scripts API (requires ANTHROPIC_API_KEY)
- Implement job persistence (Redis backend instead of in-memory store)
- Implement user authentication (JWT tokens)
- Optimize avatar display (currently static image, not real avatar video)
- Test avatar video generation end-to-end from browser

## Open questions
- How should custom avatar creation work? (upload video, face tracking, etc.)

## Decisions (and why)
- Anthropic Claude 3 Haiku (claude-3-haiku-20240307) for AI script writing: fast, cheap, good at copywriting, and easy to integrate
- Script generation integrated in editor workflow Step 1 (before avatar selection)
- API key read from ANTHROPIC_API_KEY environment variable
- React + FastAPI + PostgreSQL stack for scalable architecture
- Prebuilt avatar presets for MVP, custom avatars added later
- Celery + Redis for async video job processing
- moviepy 2.x for programmatic video editing (current industry standard)
- edge-tts for free high-quality neural TTS (Microsoft's model, no API key)
- FileResponse for download endpoint so frontend can actually download MP4 files

## Technical Notes
- moviepy 2.x is significantly different from 1.x - parameter names and method names changed
- `fontsize` → `font_size` (or `size` as a tuple)
- `text_align` is named in this version, not `align`
- Transparent backgrounds use `None` not `"transparent"`
- Must cast floats to ints for size/width/height parameters
- Celery workers are separate processes - must be restarted after backend code changes
- Backend in-memory job store is reset when server restarts