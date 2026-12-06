# Project state
Updated: 2026-12-05 by Claude

All 18 tests pass (18/18):
- 9 API integration tests
- 9 video generation integration tests (each generates a real MP4 video, takes ~2 minutes total)

## Done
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

## Next
- Implement job persistence (Redis backend instead of in-memory store)
- Implement user authentication (JWT tokens)
- Optimize avatar display (currently static image, not real avatar video)
- Test avatar video generation end-to-end from browser

## Open questions
- How should custom avatar creation work? (upload video, face tracking, etc.)

## Decisions (and why)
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