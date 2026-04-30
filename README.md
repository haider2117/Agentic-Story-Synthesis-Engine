# The Writer's Room

A multi-agent autonomous story and image generation system built with:

- Groq LLM via LangChain
- LangGraph StateGraph orchestration
- ChromaDB persistent memory
- Character images via Hugging Face Inference Providers (cloud; no local GPU)
- Python 3.10+

## What This Project Does

The system accepts either:

1. Auto mode prompt input, or
2. Manual script input

It then runs a full agentic pipeline:

1. Script generation and memory commit
2. Human-in-the-loop approval checkpoint
3. Character extraction and identity reconciliation
4. Character image synthesis
5. Output artifact export

## Architecture

### Shared State

The pipeline uses a typed shared state defined in state.py:

- input_mode
- raw_input
- script
- characters
- images
- validation_errors
- hitl_approved
- status
- memory_committed

### Agents

1. Scriptwriter Agent (agents/scriptwriter.py)

- Role: interpret prompt, decompose beats, generate scenes, attach visual context
- Uses MCP-discovered tools only
- Commits generated script to memory

1. Validator Agent (agents/validator.py)

- Role: validate manual input structure
- Returns failure errors and correction suggestions
- Converts valid manual input into canonical script JSON

1. HITL Agent (agents/hitl.py)

- Role: human approval gate
- Prints script summary
- Pauses execution with input prompts
- On rejection, captures revised prompt and loops back

1. Character Designer Agent (agents/character_designer.py)

- Role: extract character profiles and preserve consistency
- Uses memory query + merge for identity reconciliation
- Normalizes scene character naming to canonical identities

1. Image Synthesizer Agent (agents/image_synthesizer.py)

- Role: create character images
- Calls Hugging Face text-to-image via MCP-discovered image tool
- Falls back to readable placeholder images if the API is unavailable or misconfigured

### MCP Registry

mcp_registry.py provides dynamic tool discovery.

Registered tools:

- generate_script_segment
- validate_script_structure
- extract_characters
- commit_memory
- query_memory
- generate_character_image

All agents use discover_tool("tool_name") and do not import tools directly.

### LangGraph Workflow

graph.py uses StateGraph with the following nodes:

- mode_selector
- validator
- scriptwriter
- hitl
- character_designer
- image_synthesizer
- memory_commit

Routing highlights:

- manual -> validator
- auto -> scriptwriter
- validator rejected -> END
- scriptwriter -> hitl
- hitl approved -> character_designer
- hitl rejected -> scriptwriter (loop)
- image_synthesizer -> memory_commit -> END

## Project Structure

writers_room/

- main.py
- state.py
- graph.py
- mcp_registry.py
- .env
- requirements.txt
- README.md
- agents/
- memory/
- tools/
- outputs/

## Setup

## 1) Open project folder

Use this as your working directory:

C:\Users. ... \writers_room

## 2) Create and activate virtual environment

PowerShell:

py -3 -m venv .venv
.venv\Scripts\Activate.ps1

If script execution is blocked:

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1

## 3) Install dependencies

python -m pip install -r requirements.txt

## 4) Configure environment

Create a local .env from .env.example, then edit .env:

Copy-Item .env.example .env

- GROQ_API_KEY=your_real_key
- GROQ_MODEL=llama-3.3-70b-versatile
- CHROMA_PERSIST_DIR=./chroma_db
- HF_TOKEN=from https://huggingface.co/settings/tokens (required for real character images)
- Optional: HF_PROVIDER (default `hf-inference`)
- Optional: HF_IMAGE_MODEL (default `black-forest-labs/FLUX.1-schnell`)
- ELEVENLABS_API_KEY=for voice synthesis
- FREESOUND_API_KEY=for ambience metadata/source lookup
- PEXELS_API_KEY=for stock scene videos

## 5) Run application

python main.py

## Runtime Notes

- Preflight checks display Groq/HF/ElevenLabs/Freesound/Pexels readiness.
- If media APIs fail, fallback artifacts are still generated so the pipeline does not break.
- If Groq fails, fallback behavior is logged explicitly.

## End-to-End Test Plan

### Test A: Auto mode success

1. Run python main.py
2. Select 2
3. Enter prompt: A detective investigates disappearing memories in a neon city
4. Approve with yes

Expected:

- Scriptwriter, HITL, Character Designer, Image Synthesizer all run
- Status is complete
- outputs/scene_manifest.json updated
- outputs/character_db.json updated
- outputs/images contains character PNG files

### Test B: Manual mode rejection

1. Run python main.py
2. Select 1
3. Enter: hello world

Expected:

- Validator rejects
- Status is rejected
- Validation errors shown in summary

### Test C: HITL regeneration loop

1. Run python main.py
2. Select 2
3. Enter any prompt
4. At approval enter no
5. Enter revised feedback
6. Approve with yes

Expected:

- Flow loops back to scriptwriter after no
- New script summary appears
- Final completion succeeds

## Output Artifacts

Generated at runtime:

- outputs/scene_manifest.json
- outputs/character_db.json
- outputs/images/*.png
- outputs/audio/*.wav
- outputs/raw_scenes/*.mp4
- outputs/task_graph/task_graph.json
- outputs/logs/phase2_run.json

## Phase 2: Studio Floor (Assignment 4)

Phase 2 extends the flow into a multimodal audiovisual pipeline after character image generation.

### Phase 2 Nodes

- `scene_parser` -> builds scene task graph
- `voice_synth` -> generates dialogue audio per scene (ElevenLabs) and optional ambience layer
- `video_gen` -> retrieves stock video per scene and extracts intermediate frame sequences
- `face_swap` -> validates identity and performs lightweight character portrait mapping overlay
- `lip_sync` -> aligns/muxes scene video with audio track using ffmpeg
- `phase2_artifacts` -> writes task graph and run logs

Parallel branching uses LangGraph `Send()` from `scene_parser` into both `voice_synth` and `video_gen` branches before synchronization.

### Additional API Keys

Add these keys in `.env`:

- `ELEVENLABS_API_KEY`
- `FREESOUND_API_KEY`
- `PEXELS_API_KEY`

Optional free-credit hooks:

- `FACE_SWAP_API_KEY`
- `LIPSYNC_API_KEY`

### Phase 2 Deliverables

- `outputs/raw_scenes/scene_XX.mp4` (and/or `_lipsynced.mp4`)
- `outputs/audio/scene_XX.wav`
- `outputs/frames/scene_XX/*` and `outputs/frames/scene_XX_lipsync/*`
- `outputs/task_graph/task_graph.json`
- `outputs/logs/phase2_run.json`

### Rubric-Aligned Test Plan (Phase 2)

1. Run `python main.py`, choose auto mode, approve script.
2. Confirm `scene_parser`, `voice_synth`, `video_gen`, `face_swap`, `lip_sync` logs appear.
3. Verify:
   - Audio branch artifacts in `outputs/audio`
   - Video branch artifacts in `outputs/raw_scenes`
   - Sync/log artifacts in `outputs/task_graph` and `outputs/logs`
4. Fault tolerance check:
   - Temporarily remove one key (for example `PEXELS_API_KEY`)
   - Re-run and verify pipeline still reaches `Status: complete` with fallback files/logs.

## Memory

ChromaDB is persisted locally in:

- ./chroma_db

Collections:

- scripts
- characters

## Assignment Rubric Mapping Summary

- Agent definition: implemented with explicit roles and HITL checkpoint
- Script generation quality: multi-scene JSON with schema normalization
- MCP integration: centralized tool registry with runtime discovery
- LangGraph workflow: StateGraph with conditional routes and HITL loopback
- Human-in-the-loop: true blocking input gate in dedicated node
- Output completeness: manifest, character DB, and image files are written automatically

## Known Caveat

Python 3.14 may show a LangChain Pydantic V1 compatibility warning. The project runs, but Python 3.11 or 3.12 is recommended for best stability.