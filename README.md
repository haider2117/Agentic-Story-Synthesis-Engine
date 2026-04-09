# The Writer's Room 

A multi-agent autonomous story and image generation system built with:

- Groq LLM via LangChain
- LangGraph StateGraph orchestration
- ChromaDB persistent memory
- Stable Diffusion via Automatic1111 REST API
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

2. Validator Agent (agents/validator.py)
- Role: validate manual input structure
- Returns failure errors and correction suggestions
- Converts valid manual input into canonical script JSON

3. HITL Agent (agents/hitl.py)
- Role: human approval gate
- Prints script summary
- Pauses execution with input prompts
- On rejection, captures revised prompt and loops back

4. Character Designer Agent (agents/character_designer.py)
- Role: extract character profiles and preserve consistency
- Uses memory query + merge for identity reconciliation
- Normalizes scene character naming to canonical identities

5. Image Synthesizer Agent (agents/image_synthesizer.py)
- Role: create character images
- Calls Stable Diffusion via MCP-discovered image tool
- Falls back to readable placeholder images if SD is unavailable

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

C:\Users\Haider\Desktop\Agentic A3\writers_room

## 2) Create and activate virtual environment

PowerShell:

py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1

If script execution is blocked:

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1

## 3) Install dependencies

python -m pip install -r requirements.txt

## 4) Configure environment

Create a local .env from .env.example, then edit .env:

Copy-Item .env.example .env

- GROQ_API_KEY=your_real_key
- GROQ_MODEL=llama-3.3-70b-versatile
- CHROMA_PERSIST_DIR=./chroma_db
- SD_API_URL=http://127.0.0.1:7860

## 5) Run application

python main.py

## Runtime Notes

- Preflight checks display Groq readiness and SD API availability.
- If SD is offline, placeholder images are generated so the pipeline does not break.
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
