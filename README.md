# TrendShorts AI

**An experimental, evidence-aware pipeline for discovering YouTube trends, researching Short concepts with interchangeable LLMs, and benchmarking AI-agent reliability and cost.**

> **Status (November 30, 2026):** Trend discovery, embedding-based retrieval, live research task generation, structured LLM research, evidence-reference validation, a single-revision controller, and local usage logging have been exercised. External fact verification, automated script/video production, and YouTube publishing are **not yet implemented**. The Tavily retriever has been initialized locally, but a live Tavily search and Jev evaluation have **not yet been run**.

## What problem does this solve?

A popular YouTube title is **not proof** that the event described actually happened. TrendShorts AI aims to turn signals from trending content into *traceable research*, and eventually original, reviewed, ready-to-upload Shorts. It separates discovery, generation, evidence evaluation, and publication decisions so that a plausible LLM response is never mistaken for verified news.

The project also acts as an **AI-agent engineering benchmark**: different coding assistants and LLM providers can attempt comparable tasks while the project tracks schema compliance, evidence failures, token consumption, execution time, and (where implemented) API cost.

## Current workflow

```text
YouTube Data API
    │  Popular videos in Canada + periodic statistics snapshots
    ▼
Trend discovery (growth estimates, category filtering)
    │
    ▼
SentenceTransformer embeddings → FAISS IndexFlatIP
    │  Similar video titles + cosine similarity
    ▼
Live research task (video IDs, titles, URLs, growth context)
    │
    ▼
Interchangeable LLM provider (Groq / OpenAI / mock)
    │  Structured research proposal
    ▼
Pydantic schema validation → Evidence-reference validation
    │                         │
    │ valid                   └─ invalid → feedback → ONE revision maximum
    ▼
Research-valid draft + SQLite usage record for EACH attempt
    │
    ▼
[PLANNED] Independent web retrieval (Tavily) → Jev evidence assessment
    │
    ▼
[PLANNED] Evidence-backed script/storyboard → voice/visuals → FFmpeg MP4
    │
    ▼
[PLANNED] Editorial review, rights checks, and YouTube publishing
```

**`status: passed` means the output satisfies the *current automated schema and evidence-reference rules*. It does not mean the claims are true or the Short is safe to publish.**

## Project layout

```text
trendshorts-ai/
├── agent_harness/          # LLM adapters, runners, feedback control, token/cost tracking
│   ├── providers.py
│   ├── groq_provider.py
│   ├── openai_provider.py
│   ├── research_runner.py
│   ├── revision_controller.py
│   ├── run_live_research.py
│   ├── usage_tracker.py
│   ├── usage_service.py
│   ├── pricing.py
│   ├── pricing_catalog.py
│   └── codex_importer.py
├── discovery/              # YouTube ingestion, trend ranking, clustering, FAISS
│   ├── youtube_client.py
│   ├── youtube_snapshot.py
│   ├── youtube_tracker.py
│   ├── trend_analyzer.py
│   ├── category_ranker.py
│   ├── faiss_index.py
│   ├── incremental_index.py
│   ├── semantic_cluster.py
│   └── topic_cluster.py
├── research/               # Research task creation, schemas, evidence rules
│   ├── live_task_builder.py
│   ├── schemas.py
│   ├── evidence_validator.py
│   ├── source_retriever.py  # Added locally after latest shared ZIP
│   └── publication_gate.py # Prototype; does not authorize publication
├── backend/                # FastAPI proof of concept
│   └── main.py
├── benchmarks/task_002/    # Fixed synthetic LLM research benchmark
│   └── task.json
├── tests/                  # Schema, evidence, controller, and API tests
├── data/                   # Example topics + ignored local snapshots/tasks
├── monitoring/             # Ignored local SQLite usage DB
├── production/             # Reserved for future video creation
└── publishing/             # Reserved for future review and upload
```

> The architecture was reorganized from `integrations/` to `discovery/`, and research-specific modules were moved out of `agent_harness/` on Nov 30. Make sure the latest local code uses `discovery.*` and `research.*` imports. Some modules remain proof-of-concept implementations.

## Technical highlights

| Component | Implementation | Important limitation |
|---|---|---|
| Video collection | YouTube Data API v3; append-only JSONL observations | API quotas; repeated snapshots required |
| Trend growth | Views-over-time estimates; optional exclusion of music | A ~35-second sample window is unreliable for meaningful growth ranking |
| Semantic search | `all-MiniLM-L6-v2` sentence embeddings, 384 dimensions; normalized vectors, FAISS `IndexFlatIP` | Exact search in RAM; no persisted index |
| Incremental indexing | Add previously unseen video IDs without rebuilding within one process | No persisted state or title-update handling yet |
| LLM research | Groq-hosted `openai/gpt-oss-20b`; OpenAI adapter; mock | A title is not verified source content |
| Output contracts | Pydantic structured research schema | Schema validity ≠ factual accuracy |
| Evidence validator | Rejects unknown/missing video IDs and missing verification flags; aggregates claim errors | Does not verify claims; hooks/angles aren't fully checked |
| Revision controller | Zero or one correction attempt on validation failure | Additional attempt costs tokens; no guarantee of improvement |
| Monitoring | SQLite token/accounting events, one run ID per attempt | Real-cost estimation and chain-level attribution are incomplete |
| Web evidence | Tavily SDK and `TavilySourceRetriever` initialized | Live retrieval and source validation still to be tested |
| Jev verification | Planned classification: `supports` / `contradicts` / `insufficient_evidence` | No deployed/validated Jev verifier yet |

## Example: from YouTube titles to research

On Nov 30, a live task was generated for **“Doctor Doom and Avengers Doomsday trailer”** from four related YouTube videos. FAISS returned the following title similarities:

| Video title (shortened) | Similarity |
|---|---:|
| NR Podcast — Doomsday final trailers | 0.708 |
| Doomsday — X-Men TV spot | 0.698 |
| Weekly Planet — Doomsday trailer discussion | 0.577 |
| Doomsday — Cyclops, Gambit & Thor | 0.534 |

All four source records were marked `verified_official_source: false`.

**First Groq test: evidence validation failed.** The model proposed claims about trailers and film footage but incorrectly set `needs_external_verification: false`. The harness logged the tokens and rejected the result.

**Subsequent Groq test: validation passed on its first attempt.** The model proposed **“Avengers: Doomsday Quick Hits”** and marked all four factual claims as requiring external verification:

```json
{
  "status": "passed",
  "attempts": [
    {
      "provider": "groq",
      "model": "openai/gpt-oss-20b",
      "input_tokens": 1016,
      "output_tokens": 1042,
      "duration_seconds": 1.975319,
      "status": "passed",
      "content": {
        "short_title": "Avengers: Doomsday Quick Hits",
        "claims": [
          {
            "claim": "The 'Avengers: Doomsday' TV spot includes X-Men characters.",
            "evidence_video_ids": ["lfgVGMsokn8"],
            "confidence": "low",
            "needs_external_verification": true
          }
        ]
      }
    }
  ]
}
```

*This is a shortened example from the actual run, not a complete schema response.* **Four of four generated claims remained unverified.** The successful status means the model *flagged uncertainty correctly*, **not** that the claimed movie scenes were confirmed. No Short was generated or published.

### Validation feedback example

```text
Claim requires external verification: '...'.
Referenced sources are not verified official evidence.
```

If the initial response fails schema/evidence validation, the revision controller provides errors and previous output to the same provider and permits **one additional attempt**. Each completed provider response is logged separately to SQLite. A provider/API failure does **not** trigger a validation retry.

## Setup (Windows / PowerShell)

### Prerequisites

- Python 3.11+ (the current development environment has used Python 3.14)
- Git and a GitHub account
- YouTube Data API key for live collection
- Groq API key for the free-tier research path (subject to account limits)
- Optional OpenAI API key for paid-provider comparison
- Optional Tavily API key for web evidence retrieval

From the project root:

```powershell
py -m pip install fastapi uvicorn httpx pytest pydantic python-dotenv `
    openai faiss-cpu sentence-transformers numpy tavily-python
```

Set your secrets in **a local, Git-ignored `.env`**:

```dotenv
YOUTUBE_API_KEY=your_youtube_key
GROQ_API_KEY=your_groq_key
OPENAI_API_KEY=your_optional_openai_key
TAVILY_API_KEY=your_optional_tavily_key
```

> Never commit or share `.env`, local SQLite databases, downloaded snapshots, or secrets. API access and model limits/pricing can change.

### Run tests (no paid API calls)

```powershell
py -m pytest -q
```

**Latest locally reported result (Nov 30): `24 passed`.** The provided ZIP is an earlier snapshot; the user's local checkout subsequently fixed imports and added the Tavily retriever.

### Collect YouTube observations (live API)

```powershell
py -m discovery.youtube_snapshot
# Later, to refresh statistics for the same discovered video IDs:
py -m discovery.youtube_tracker
```

Run snapshots with a meaningful interval before interpreting growth per hour. A pair of snapshots just seconds apart can produce misleading rates.

### Build a live research task (local FAISS embeddings)

```powershell
py -m research.live_task_builder
```

This writes `data/live_tasks/research_task.json`. The example topic is currently hard-coded in the builder. Automating topic discovery and selection is future work.

### Preview the task without using LLM credits

```powershell
py -m agent_harness.run_live_research --provider groq
```

### Execute research (real API request)

```powershell
py -m agent_harness.run_live_research --provider groq --execute
```

The execution calls the LLM **one or two times** (second call only on a validation failure). It generates a **research proposal, not a finished video**. The `--execute` flag may consume API credits/free-tier allowance.

To compare with the OpenAI adapter, select `--provider openai` and configure API billing; the first test on Nov 30 returned a `RateLimitError`, so successful OpenAI execution has **not** yet been established.

### Inspect local token summaries

```powershell
py -c "from agent_harness.usage_tracker import get_usage_summary; print(get_usage_summary())"
```

Local usage logs live at `monitoring/usage.db` and should stay out of version control.

### Run the example API

```powershell
py -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/docs` and call `GET /api/trends`. This is a **separate proof-of-concept endpoint** reading `data/trending_topics.json`; it is not yet wired to the live FAISS/Groq workflow.

## Current validation and publication boundaries

- **Schema-valid:** The LLM generated the expected structured fields.
- **Evidence-reference-valid:** Every claim points to supplied video IDs, and unverified evidence is acknowledged as such.
- **Independently verified:** *Not available yet.* Requires authenticated retrieval, claim-to-excerpt matching, source reliability and contradiction checks.
- **Publication-ready:** *Not available yet.* Requires verified or responsibly omitted claims, review of hooks/angles/scripts, licensed media, and human editorial approval.

`publication_gate.py` is a conservative prototype: it currently returns `publication_ready: false`. It should not be treated as a completed publishing controller.

## Next development steps

1. **Test live Tavily retrieval.** Inspect actual text, metadata, domain, relevance, duplicates, and provenance; avoid treating search snippets as proof.
2. **Define verification schemas.** Use stable `source_id`, URL, timestamps, extracted evidence, per-claim classification, and independent provenance validation.
3. **Integrate Jev.** Classify each claim/evidence pair as `supports`, `contradicts`, or `insufficient_evidence`, with confidence if available. Verify Jev's actual API/SDK before implementation.
4. **Implement verification controller.** Do not equate an AI `supports` classification with an independently confirmed fact. Escalate contradictions and uncertainty.
5. **Generate video.** Verified research → script → scene-by-scene storyboard → original/licensed visuals and voice → captions → vertical MP4 via FFmpeg.
6. **Introduce review/publishing.** Human approvals, copyright checks, metadata, YouTube upload/scheduling, and post-publication metrics.
7. **Strengthen benchmarking.** Fixed synthetic evaluation datasets, factual-verification labels, provider comparison, per-chain costs, latency, accuracy, and CI.

## Security and reproducibility

- Keep fixed benchmark tasks (`benchmarks/`) versioned; keep local live research tasks out of Git.
- Add these patterns to `.gitignore` if missing:

```gitignore
.env
.env.*
!.env.example
__pycache__/
*.py[cod]
.pytest_cache/
monitoring/*.db
monitoring/*.db-*
data/snapshots/*.jsonl
data/live_tasks/
```

- Review `git status` and `git diff --cached` before each push.
- The repo currently targets local development, not a production deployment or an autonomous publishing bot.

## Development log — November 30, 2026

- Ingested real Canadian YouTube popular-video snapshots; removed synthetic observations from the live dataset.
- Ranked videos by observed views growth, filtered categories, and built normalized 384D semantic embeddings with FAISS exact inner-product retrieval.
- Added an incremental in-memory index prototype.
- Built a live task from four Avengers-related videos and kept fixed synthetic benchmark inputs separate.
- Implemented Pydantic research schemas, evidence-ID checks, uncertainty flags, and multi-claim error collection.
- Integrated Groq (`openai/gpt-oss-20b`) and a configurable OpenAI adapter; the first OpenAI request failed with a rate-limit/quota-style error.
- Logged Groq outputs and measured usage (first failed validation, later passed evidence-reference rules); implemented and tested a maximum-one-revision feedback controller.
- Refactored discovery and research modules into their own folders, repaired imports, and confirmed **24 passing tests** in the updated local checkout.
- Began external retrieval using Tavily: installed/configured SDK and initialized `TavilySourceRetriever` without a live search. Jev verification remains planned.
- Defined a future path for source-based fact verification, human editorial approval, and AI-assisted video creation.

---

**Reminder:** Trending does not mean true; an LLM acknowledging uncertainty does not establish that a claim is verified.
