# Project state
Updated: 2026-12-05 by Claude

## Done
- Designed complete architecture (frontend, backend, infra)
- Built frontend SPA with video editor UI, avatar/voice pickers, template selection
- Built backend API: user auth, video generation, job management, avatar library, voices, templates, brand kits, downloads
- Created infrastructure configs: Docker Compose, Nginx, CI/CD pipelines (prod/test)
- Created documentation: README, API spec, architecture docs
- Fixed backend import issue (`from routes import api_router` → `from routes.api import api_router`)
- Fixed moviepy 2.x API compatibility issues (size vs fontsize, text_align vs align, use CompositeVideoClip instead of .overlay())
- Fixed video generation failure due to bg_color="transparent" (use None instead)
- Fixed text layout issue due to float size tuple (cast to int)
- Updated download endpoint to use FileResponse instead of JSON URL
- Created video generation with working Celery worker (TTS + moviepy compositing)
- Verified end-to-end video generation with successful completion and actual MP4 download
- Wrote and ran comprehensive API integration tests (9 tests) - all passing
- Wrote comprehensive video generation integration tests - all passing

## Next
- Implement job persistence (Redis backend instead of in-memory)
- Implement user authentication (JWT tokens)
- Test avatar video generation end-to-end via actual user workflow (frontend + backend interaction)
- Add CI/CD pipeline integration tests
- Add actual avatar video generation (not just text overlay on static image)

## Open questions
- How should custom avatar creation work? (upload video, face tracking, etc.)
- Should we support multiple language subtitles?
- What about video transcoding options (format, quality, bitrate)?

## Decisions (and why)
- React + FastAPI + PostgreSQL stack for scalable architecture
- Prebuilt avatar presets for MVP, custom avatars added later
- Celery + Redis for async video job processing
- edge-tts for free high-quality neural TTS
- moviepy for programmatic video editing
- FileResponse for download endpoint (returns actual video file)

## Technical Notes
- moviepy 2.x API changes: use `size` and `text_align` instead of `fontsize` and `align`
- Use `CompositeVideoClip` instead of `.overlay()` for video compositing
- Use `bg_color=None` instead of `bg_color="transparent"` for transparent backgrounds
- Always cast float values to int for moviepy size/width/height parameters
