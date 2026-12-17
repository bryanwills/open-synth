# open-synth integration plan: Nexus and MealForge

Branch: `claude/nexus-mealforge-integration` (docs only, nothing deployed, main untouched)
Written: 2026-12-17 by Claude
Status of claims: anything marked UNVERIFIED was read in code or docs but not run.

The idea in one line: open-synth becomes Bryan's "face and voice" render service. Nexus asks it for videos
(and later a live talking avatar), and MealForge asks it for premium step-by-step cooking videos.
Both talk to one API. The clone does not have to be finished for Phase 0 to be useful.

---

## 0. Where things stand today (what I read)

| Piece | Where I looked | What is true today |
|---|---|---|
| open-synth (the Synthesia clone) | `bryanwills/open-synth`, branch `claude/music-mixing` (0b7127c, Dec 12). There is no `main` branch on GitHub. | FastAPI + Celery/Redis + Postgres + React. A video is a **static avatar image** + text + TTS audio + music, composited with moviepy. Multi-segment videos work (`POST /api/videos` with `segments`). No talking head, no lip sync, no voice cloning. |
| open-synth voice | `backend/services/tts.py`, `backend/services/voice_generation.py` | edge-tts only (Microsoft's online read-aloud voices). "Custom voice" uploads are stored in `/tmp` and an in-memory dict and fall back to a stock voice. |
| open-synth avatars | `backend/workers/video.py` `AVATAR_URLS` | The four "avatars" are downloaded from `avatars.githubusercontent.com/u/1..4`, which are real GitHub users' profile pictures. Must be replaced (see Risks). |
| open-synth service API | `backend/routes/api_service.py`, `backend/workers/tasks.py`, `backend/celery_app.py` | Probably broken (UNVERIFIED, not run): it sends Celery task `generate_video` with 13 positional args, but the only task with that name is in `workers/tasks.py`, which takes 3 args, imports a `create_video` function that `services/video.py` does not define, and is not in the Celery `include` list. The working path is `POST /api/videos`. |
| open-synth limits | `backend/celery_app.py` | `task_time_limit=300` (5 minutes). A lip-synced cooking video will take longer. Redis URL is hard-coded to localhost. |
| open-synth scripts | `backend/services/script_writer.py` | Uses Anthropic Haiku (cloud). |
| Nexus iPhone app | `bryanwills/nexusassistant` README and `implementation_plan.md` | Talks to Ollama over Tailscale. Supports **MCP plugins over Streamable HTTP** and Kokoro voices from `server/kokoro` (Kokoro-FastAPI, OpenAI-compatible `/v1/audio/speech`, port 8880, voice `bm_george`). |
| Nexus brain | `/mnt/project-files/nexus-jobs/README.md` | `nexus-auto` router on ai-nuc. 27B model at 64k context uses about 22 GB of the 3090 Ti's 24 GB when loaded; small model about 6 to 7 GB. |
| Nexus voice server | `/mnt/project-files/jarvis-mvp/docs/NAMES-VOICES-BRAIN.md` | Kokoro (Apache 2.0) chosen; Chatterbox (MIT) noted as the clean path to a cloned voice with consent. |
| MealForge | `bryanwills/mealforge` (2ea4025, Dec 6) | Next.js web + Expo 52 mobile + Prisma/Postgres. `Recipe` has `instructions String[]`, `difficulty`, times, servings; ingredients in `RecipeIngredient` (quantity, unit, notes). **No plan/premium field anywhere.** `docs/ai-video-generation-system.md` describes "Overhead / AI Person / Hybrid" videos, but **no generation code exists**. The `Video*` models are for importing recipes from videos, not making them. |
| Feature ideas | `/mnt/project-files/mealforge/feature-ideas.md` | Premium "Show me how to make this" button at the user's skill level; output as ingredient pictures, step stills, or an AI presenter; body doubling mode for ADHD cooks. |

What I could not reach: ai-nuc and netcup themselves (I can't see what is actually running, so whether
Kokoro is deployed on :8880 is UNVERIFIED), the `mimik` fork (not opened), and VRAM numbers for MuseTalk on a
3090 Ti (no published figure found; the spike in Phase 1 measures it).

---

## 1. The clone as Bryan's avatar inside Nexus

### 1.1 Roles

- **Nexus** decides and acts (tools, jobs, memory). It never renders video itself.
- **open-synth** renders: text in, voice + face + overlays out, as an MP4 (now) or a live stream (later).
- **Avatar profile** = a short reference video of Bryan, a voice profile, and a signed consent record.
  Nothing renders Bryan's face or voice without a consent record on file (see Risks).

### 1.2 Where it runs

```
iPhone Nexus app ──MCP (Tailscale)──┐
Mac app (planned) ──MCP / WebRTC────┤
nexus-jobs (netcup) ──HTTP──────────┤
MealForge backend ──HTTP + webhook──┤
                                    ▼
                    open-synth API  (ai-nuc, tailnet only, :8000)
                    Postgres + Redis (ai-nuc, same compose)
                         │
           ┌─────────────┴──────────────┐
   queue "cpu" worker             queue "gpu" worker (concurrency 1)
   Kokoro TTS calls,              MuseTalk lip sync on the 3090 Ti,
   moviepy compose, overlays      Chatterbox voice clone (Phase 2)
```

Why ai-nuc for all of it at first: the GPU is there, files stay on one disk, and everything is already on the
tailnet. Later the API can move to netcup with object storage between them (Phase 3).

### 1.3 Local vs cloud on the 3090 Ti

| Step | Engine | Runs on | Cost | Notes |
|---|---|---|---|---|
| Script | Ollama via `nexus-auto` (small model) | ai-nuc GPU | free | Replace the Anthropic call in `script_writer.py` with an OpenAI-compatible call to the router; keep Anthropic as an optional fallback. |
| Voice, stock | Kokoro `bm_george` (Apache 2.0) | ai-nuc CPU container :8880 | free | Same voice Nexus already uses, so the avatar sounds like Nexus. |
| Voice, Bryan's own | Chatterbox (MIT) | ai-nuc GPU | free | Phase 2, only with Bryan's recorded consent. |
| Lip sync | MuseTalk 1.5 (code MIT, weights "any purpose, even commercially") | ai-nuc GPU | free | Real time is claimed at 30 fps+ on a V100; a 3090 Ti should be in that range (UNVERIFIED, measure in the spike). |
| Compose | moviepy + ffmpeg (already in open-synth) | ai-nuc CPU | free | Overlays, captions, music. |

GPU sharing rule: the 27B model takes about 22 GB when loaded, so a lip-sync job and the 27B cannot run
together. The `gpu` worker runs one job at a time and, before starting, checks free VRAM with `nvidia-smi`.
If there isn't enough, it waits and retries (Celery `retry(countdown=60)`), up to a cap, then fails the job
with a clear message. It never unloads Bryan's models on its own. Overnight pre-renders (MealForge) are the
main way around this.

### 1.4 API contract (new, versioned, used by both Nexus and MealForge)

Auth: `X-API-Key` per app (the existing `services/api_service.py` key store). Tailnet only until Phase 3.
Schema file: `docs/contracts/render-request.schema.json`.

`POST /api/v1/renders` returns `202 {"render_id": "...", "status": "queued"}`

```json
{
  "source": "mealforge",
  "idempotency_key": "recipe-cmabc123-beginner-presenter-v3f9a",
  "avatar": { "id": "bryan-v1", "layout_default": "corner" },
  "voice": { "engine": "kokoro", "id": "bm_george", "speed": 1.0 },
  "aspect": "9:16",
  "captions": true,
  "music": { "id": null, "volume": 0.0 },
  "scenes": [
    {
      "id": "intro",
      "say": "Tonight we're making a one-pan lemon chicken. It takes about 35 minutes.",
      "layout": "avatar_full",
      "overlay": { "title": "One-pan lemon chicken", "lines": ["35 min", "Serves 4"] }
    },
    {
      "id": "step-1",
      "say": "Pat the chicken dry, then season both sides with the salt and pepper.",
      "layout": "avatar_corner",
      "image_url": null,
      "overlay": { "title": "Step 1 of 6", "lines": ["4 chicken thighs", "1 teaspoon salt", "1/2 teaspoon pepper"] },
      "timer_seconds": null,
      "pause_after": true
    }
  ],
  "callback_url": "https://mealforge.example/api/webhooks/open-synth",
  "metadata": { "recipe_id": "cmabc123", "skill_level": "beginner" }
}
```

Field rules:
- `layout`: `avatar_full`, `avatar_corner` (picture in picture over the step card or image), `card_only`
  (no face; works today and is the fallback when no avatar or no GPU).
- `voice.engine`: `kokoro` (default), `edge` (existing, dev only, see Risks), `chatterbox` (Phase 2, needs
  `profile_id` and a consent record).
- `pause_after`: the player stops after this scene for body doubling mode. The renderer writes chapter
  marks; it does not need to cut separate files.
- `idempotency_key`: same key returns the existing render instead of rendering twice.

`GET /api/v1/renders/{id}`

```json
{
  "render_id": "r_01J...", "status": "rendering", "progress": 0.45,
  "scenes_done": 3, "scenes_total": 7,
  "video_url": null, "duration_seconds": null,
  "chapters": [{ "scene_id": "intro", "start": 0.0, "end": 6.2 }],
  "error": null
}
```

Statuses: `queued`, `waiting_for_gpu`, `rendering`, `composing`, `completed`, `failed`, `cancelled`.

`GET /api/v1/renders/{id}/video` streams the MP4. `POST /api/v1/renders/{id}/cancel` revokes it.

Webhook (when `callback_url` is set): `POST` the same body as GET, header
`X-OpenSynth-Signature: sha256=<hex HMAC of the raw body with the app's webhook secret>`. Retries 5 times with
backoff. MealForge must verify the signature and treat the callback as a hint, then GET the render to confirm.

### 1.5 Nexus side

1. **MCP server in open-synth** (`backend/mcp_server.py`, Streamable HTTP on `:8765/mcp`, Python `mcp`
   package). Tools:
   - `make_video(script | topic, avatar="bryan-v1", voice="bm_george", aspect="16:9")` returns `render_id`
   - `video_status(render_id)` returns status and, when done, the tailnet URL
   - `list_avatars()` and `list_voices()`
   In the Nexus app: Settings > Plugins > add `http://100.73.71.29:8765/mcp` (ai-nuc's tailnet IP from the
   Nexus README; confirm with `tailscale ip -4` on ai-nuc).
2. **nexus-jobs** can call `POST /api/v1/renders` directly for long jobs ("make a 60-second update video
   about X"), then ntfy Bryan the link when the webhook arrives.
3. **Voice path stays the same voice everywhere**: Nexus speaks with Kokoro `bm_george` from :8880, and the
   avatar renders with the same server, so "Nexus" and "Bryan's avatar" can share one voice until Bryan
   decides on his own cloned voice.
4. **Live avatar (Phase 4)**: Nexus reply text streams sentence by sentence to Kokoro, then to MuseTalk in
   real-time mode, out as WebRTC to the Mac app. Needs the 27B unloaded or the small model only, so it is a
   Mac-app feature, not a phone default.

---

## 2. MealForge cooking video pipeline

### 2.1 Flow

```
User taps "Show me how to make this" (premium)
  → MealForge API checks entitlement and cache (RecipeVideo by recipe hash + skill level + style)
  → cache hit: play it
  → cache miss: build script from Recipe + RecipeIngredient + instructions[]
  → POST /api/v1/renders (scenes with step overlays, pause_after on every step)
  → status "Making your video" in the app (poll or push)
  → webhook → MealForge downloads MP4 → Supabase Storage → RecipeVideo.status = ready
  → player with chapters, "Pause after each step", "Repeat step", "I'm done with this step"
```

### 2.2 Script builder (MealForge side)

File: `packages/shared/src/video/build-render-request.ts`

- Input: recipe, ingredients, `skillLevel` (`beginner`, `home_cook`, `confident`), `style`
  (`cards`, `presenter`).
- Scene 1: intro (title, total time, servings). Scene 2: ingredients list as overlay lines, in real kitchen
  units and fractions, never decimals (format `quantity` with a fraction helper: 0.125 → "1/8").
- One scene per instruction. Beginner adds a short "how" sentence for techniques it recognizes from a fixed
  list (dice, fold, sear, simmer) and repeats the quantities used in that step on the overlay.
- Wording pass: the small Ollama model via `nexus-auto` rewrites each step for the chosen skill level, with a
  hard rule that it may not add, drop or change any quantity, time or temperature. The builder compares numbers
  before and after and falls back to the original text if anything changed.
- Food safety: internal temperatures come only from a fixed reviewed table in code (for example poultry 165 F),
  never from the model.

### 2.3 Database (MealForge Prisma, `packages/database/prisma/schema.prisma`)

```prisma
model User {
  // existing fields...
  plan          String   @default("free") // free | premium
  planSource    String?  // app_store | play | web
  planExpiresAt DateTime?
  recipeVideos  RecipeVideo[]
}

model Recipe {
  // existing fields...
  videos RecipeVideo[]
}

model RecipeVideo {
  id              String   @id @default(cuid())
  recipeId        String
  requestedById   String?
  skillLevel      String   // beginner | home_cook | confident
  style           String   // cards | presenter
  recipeHash      String   // sha256 of title + ingredients + instructions, so edits re-render
  renderId        String?  @unique
  status          String   @default("queued") // queued | rendering | ready | failed
  videoUrl        String?
  durationSeconds Int?
  chapters        Json?
  error           String?
  createdAt       DateTime @default(now())
  updatedAt       DateTime @updatedAt

  recipe      Recipe @relation(fields: [recipeId], references: [id], onDelete: Cascade)
  requestedBy User?  @relation(fields: [requestedById], references: [id], onDelete: SetNull)

  @@unique([recipeId, skillLevel, style, recipeHash])
  @@map("recipe_videos")
}
```

### 2.4 Premium hook

- One server-side check, `requirePremium(userId)` in `apps/web/src/lib/entitlements.ts`, used by
  `POST /api/recipes/[id]/video` (`apps/web/src/app/api/recipes/[id]/video/route.ts`). The mobile app calls
  the same route.
- Free users see a sample video (one public recipe, pre-rendered) and the button shows the premium sheet.
- Purchases: on iPhone a digital subscription has to go through Apple in-app purchase. Pick the purchase
  provider later; the only thing this plan needs is that it ends up setting `User.plan` and `planExpiresAt`
  from a server-side receipt check.
- Cost control: one render per recipe + skill level + style + recipe version, shared by every premium user
  of a public recipe. Private recipes render per user. Add a per-user daily cap (for example 5 new renders).

### 2.5 Webhook route

`apps/web/src/app/api/webhooks/open-synth/route.ts`: verify `X-OpenSynth-Signature` with
`OPEN_SYNTH_WEBHOOK_SECRET`, look up `RecipeVideo` by `renderId`, GET the render to confirm, download the MP4,
upload to Supabase Storage bucket `recipe-videos`, set `videoUrl`, `chapters`, `status = ready`.

---

## 3. Phases

Each phase ends with something Bryan can see. Code lands on its own `claude/` branch per phase.

### Phase 0: works without the clone (no GPU, no face)

Goal: a real narrated step-card cooking video from a real MealForge recipe, and a "make me a video" tool in
Nexus. Output is `layout: card_only` with Kokoro voice.

open-synth (branch `claude/render-api-v1`):
1. `backend/services/tts.py`: add a `kokoro` engine (POST `http://<ai-nuc>:8880/v1/audio/speech`,
   `{"model":"kokoro","input":...,"voice":"bm_george","response_format":"mp3"}`), make it the default,
   keep `edge` for dev. Env: `TTS_ENGINE=kokoro`, `KOKORO_URL=http://127.0.0.1:8880`.
2. `backend/routes/render_v1.py` + `backend/workers/render.py`: the `/api/v1/renders` contract above,
   scene overlays (title + lines + step number), chapters, idempotency, webhook with HMAC.
3. Fix or remove the broken `/api/service/videos` path and `workers/tasks.py`.
4. `backend/celery_app.py`: read `REDIS_URL` from env, raise `task_time_limit` for the render task
   (for example 1800 s), add queues `cpu` and `gpu`.
5. Replace the GitHub-avatar images with `layout: card_only` defaults and an avatar folder
   `backend/avatars/<id>/` (empty until Phase 1).
6. `backend/mcp_server.py`: the MCP tools in 1.5.
7. `backend/services/script_writer.py`: OpenAI-compatible client to `nexus-auto`, Anthropic optional.

MealForge (branch `claude/premium-cooking-videos`):
1. Prisma changes in 2.3 + migration.
2. `packages/shared/src/video/build-render-request.ts` + fraction formatter + tests.
3. `apps/web/src/app/api/recipes/[id]/video/route.ts`, webhook route, `entitlements.ts`, behind a
   `FEATURE_RECIPE_VIDEO=true` flag. Premium check can be a hard-coded allowlist of Bryan's user id until
   purchases exist.
4. Player component with chapters and "Pause after each step" (web first, mobile second).

Done when: Bryan taps the button on one of his recipes and gets a narrated step-card video in the app.

### Phase 1: Bryan's face (GPU spike, then the gpu worker)

1. Spike on ai-nuc (commands in section 5.3): install MuseTalk in its own venv, lip-sync a 20-second clip,
   record VRAM with `nvidia-smi` and render time, with the small model loaded and with the 27B loaded.
2. Record the reference video (section 5.4) and write the consent record `backend/avatars/bryan-v1/consent.json`.
3. `backend/workers/lipsync.py` on queue `gpu`, concurrency 1, VRAM check before start.
4. Turn on `avatar_corner` and `avatar_full` layouts.

Done when: the Phase 0 recipe video re-renders with Bryan in the corner, lips in sync.

### Phase 2: Bryan's voice (optional, his call)

1. Record 5 to 10 minutes of clean speech (section 5.4).
2. Chatterbox on the `gpu` queue, `voice.engine = chatterbox`, `profile_id = bryan-voice-v1`.
3. A/B test against `bm_george`; Bryan picks which one MealForge uses. Kokoro stays the fallback.

### Phase 3: MealForge premium launch readiness

1. Purchases set `User.plan` from a server-side receipt check.
2. Nightly pre-render of the top public recipes at all three skill levels (runs when the 27B is idle).
3. Object storage between ai-nuc and the API, and a decision on a rented cloud GPU as overflow when the queue
   is long (cost check with Bryan first; nothing bought by this plan).
4. Public-facing API on netcup behind Caddy with rate limits; ai-nuc stays tailnet-only and pulls jobs.

### Phase 4: live avatar for Nexus on the Mac

Streaming Kokoro + MuseTalk real-time + WebRTC to the Mac app. Experimental; only after Phases 0 to 2 are solid.

---

## 4. Risks

| Risk | Why it matters | What the plan does |
|---|---|---|
| Likeness and voice consent | A realistic copy of a person's face or voice needs that person's permission, and several US states have laws on digital replicas and voice. | Only Bryan's own face and voice. A `consent.json` per avatar and voice profile (who, what it may be used for, date, signature) that the worker checks before rendering. No celebrity voices or faces, including the "Theo James style" idea; that stays "hire a voice actor with a written cloning license" as already noted in `NAMES-VOICES-BRAIN.md`. |
| Current placeholder avatars are real people | `AVATAR_URLS` downloads GitHub profile pictures of real users. | Remove them in Phase 0 (`card_only` default) and use generated or licensed stock avatars. |
| Disclosure | Viewers may assume a real recording. App stores and some laws expect AI-generated media to be labeled. | Burn a small "AI-generated" tag into every rendered video and say it in MealForge's premium sheet. Chatterbox also adds its own audio watermark, per its docs (UNVERIFIED for the current release). |
| edge-tts in a paid product | edge-tts uses Microsoft's Edge read-aloud service without an official API agreement. | Dev only. Kokoro is the default for anything a customer sees. |
| Model licenses | Some popular models look free but their weights are non-commercial. | Table below. Use only the "OK" column for MealForge. |
| Food safety | A model can invent a wrong temperature or time. | Numbers in the script must match the recipe exactly; temperatures only from a fixed table. |
| Home GPU as production | One 3090 Ti, shared with Nexus, behind a home connection. | Cache and pre-render; queue with honest "making your video" status; cloud overflow is a Phase 3 decision. |
| VRAM contention with the 27B | Both won't fit. | One gpu job at a time, wait-and-retry, never unload Bryan's models automatically. |
| MealForge name | A live Google Play app already uses "MealForge" (Dec 3 case study). | Not a blocker for this work; keep names in config so a rename is cheap. |
| Secrets | API keys, webhook secret, Supabase keys. | `.env` files only, never committed. |

### Model licenses (checked Dec 17, 2026 on each model's Hugging Face page)

| Model | Use | License on its page | OK for paid MealForge? |
|---|---|---|---|
| Kokoro-82M | TTS | Apache 2.0 | Yes |
| Chatterbox (Resemble AI) | TTS + voice clone | MIT | Yes |
| MuseTalk 1.5 | Lip sync | Code MIT; page says weights "available for any purpose, even commercially" | Yes, but it also pulls sd-vae-ft-mse, whisper-tiny, dwpose, face-parse-bisent, resnet18, which "must comply with their license" (each not yet checked, UNVERIFIED) |
| LatentSync 1.6 (ByteDance) | Lip sync | OpenRAIL++ | Probably, with the use restrictions OpenRAIL carries; read before use |
| Hallo2 (Fudan) | Portrait animation | MIT | Probably; slower, check dependencies |
| SadTalker | Portrait animation | MIT | Older quality; fallback only |
| LivePortrait | Face reenactment | MIT on its page, but it ships InsightFace `buffalo_l` models, which as far as I know are for non-commercial research only (UNVERIFIED) | Not without replacing the face detector |
| F5-TTS | Voice clone | CC BY-NC 4.0 | No (non-commercial) |
| XTTS-v2 (Coqui) | Voice clone | Coqui Public Model License (non-commercial) | No |
| EchoMimic v2 | Half-body animation | No license on its model page | No, until a license is confirmed |
| Wav2Lip | Lip sync | Known as research / non-commercial | No |

---

## 5. Commands

All run as Bryan on the named host. Nothing here changes Nexus, Ollama or prod services; ai-nuc steps are
for an evening, per the "no change commands during the day" rule.

### 5.1 Get the branch (Mac or ai-nuc)

```bash
mkdir -p ~/src && cd ~/src
git clone https://github.com/bryanwills/open-synth.git 2>/dev/null || (cd ~/src/open-synth && git fetch origin)
cd ~/src/open-synth
git switch claude/nexus-mealforge-integration
less docs/INTEGRATION-NEXUS-MEALFORGE.md
```

### 5.2 Check what Phase 0 needs on ai-nuc (read-only)

```bash
# Kokoro voice server from server/kokoro in the Nexus repo
curl -s http://127.0.0.1:8880/v1/audio/voices | head -c 400; echo
curl -s -X POST http://127.0.0.1:8880/v1/audio/speech \
  -H 'Content-Type: application/json' \
  -d '{"model":"kokoro","input":"Step one. Pat the chicken dry.","voice":"bm_george","response_format":"mp3"}' \
  -o /tmp/kokoro-test.mp3 && ls -l /tmp/kokoro-test.mp3

# GPU and loaded models
nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv
ollama ps

# Tailnet address to use in Nexus Settings > Plugins later
tailscale ip -4
```

If Kokoro is not running, it is the existing compose file: `cd ~/src/nexusassistant/server/kokoro && docker compose up -d`.

### 5.3 Phase 1 MuseTalk spike on ai-nuc (evening, its own folder, nothing else touched)

```bash
mkdir -p ~/spikes && cd ~/spikes
git clone https://github.com/TMElyralab/MuseTalk.git
cd ~/spikes/MuseTalk
python3 -m venv .venv && source .venv/bin/activate
# Follow the repo README's install section for torch/mmcv versions; then download weights:
less README.md
# While a test render runs, log VRAM every second in a second terminal:
nvidia-smi --query-gpu=timestamp,memory.used --format=csv -l 1 | tee ~/spikes/musetalk-vram.csv
```

Record: peak VRAM, seconds of render per second of video, and whether it works with the small model loaded
and with the 27B loaded. Put the numbers in `PROJECT_STATE.md`.

### 5.4 Recording the reference video and voice (Mac or phone)

- Video: 60 seconds, face the camera, shoulders up, even front light, plain background, mouth closed at
  rest between sentences, no hands in front of the face, 1080p 30 fps.
- Voice (Phase 2): 5 to 10 minutes reading varied text in a quiet room, same mic each time.
- Normalize on the Mac:

```bash
mkdir -p ~/src/open-synth/backend/avatars/bryan-v1
ffmpeg -i ~/Movies/bryan-reference.mov -vf "scale=-2:1080,fps=30" -c:v libx264 -crf 18 -an \
  ~/src/open-synth/backend/avatars/bryan-v1/reference.mp4
ffmpeg -i ~/Movies/bryan-reference.mov -vn -ac 1 -ar 24000 \
  ~/src/open-synth/backend/avatars/bryan-v1/reference.wav
```

Add `backend/avatars/*/reference.*` to `.gitignore`; his face and voice never go to GitHub.

### 5.5 Consent record template

`~/src/open-synth/backend/avatars/bryan-v1/consent.json`

```json
{
  "avatar_id": "bryan-v1",
  "person": "Bryan Wills",
  "is_self": true,
  "allowed_uses": ["nexus_personal", "mealforge_premium_videos"],
  "voice_clone_allowed": false,
  "disclosure_required": true,
  "signed": "YYYY-MM-DD",
  "revoked": null
}
```

---

## 6. Open questions for Bryan

1. MealForge presenter: Bryan's own face, or a stock / generated chef avatar with Bryan's avatar kept for Nexus?
2. Voice for MealForge: `bm_george`, or Bryan's cloned voice after Phase 2?
3. Where premium videos are stored and served from (Supabase Storage is already a MealForge dependency).
