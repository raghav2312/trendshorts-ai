# TrendShorts AI

**An evidence-aware pipeline that turns trending movie videos on YouTube into traceable research for Shorts, and a testbed for benchmarking AI agents on reliability, tokens, latency and cost.**

> **Status (December 2026): work in progress.**
> **Working:** YouTube trend discovery, embedding-based retrieval (MiniLM + FAISS), live research task generation, structured LLM research through interchangeable providers, evidence-reference validation, a one-revision feedback controller, and per-attempt usage logging.
> **Not yet built:** independent fact verification, script/video production, and YouTube publishing.

## Why this exists

A trending YouTube title is **not proof** that what it describes actually happened. TrendShorts AI keeps discovery, LLM generation, evidence checks and publication decisions separate, so a plausible LLM answer is never mistaken for verified news.

The project has two goals:

1. **Product:** find movie-related trend opportunities and, eventually, produce original, evidence-grounded, rights-cleared, human-approved 30–60 second Shorts.
2. **Agent engineering:** run comparable tasks through different coding agents and LLM providers, and measure schema compliance, evidence failures, token use, latency and cost.

## How it works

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
Pydantic schema validation → evidence-reference validation
    │                          │
    │ valid                    └─ invalid → feedback → ONE revision maximum
    ▼
Research-valid draft + SQLite usage record for EACH attempt
    │
    ▼
[PLANNED] Web retrieval (Tavily) → claim/evidence classifier
    │
    ▼
[PLANNED] Script/storyboard → voice/visuals → FFmpeg MP4
    │
    ▼
[PLANNED] Editorial review, rights checks, YouTube publishing
```

**Design rule:** only the orchestrator changes workflow state. LLM providers produce *proposals*; deterministic validators own schema, provenance, rights, budget and policy checks. A model can never mark its own output as `verified` or `ready_to_publish`.

> `status: passed` means the output satisfies the current schema and evidence-reference rules. It does **not** mean the claims are true or that a Short is safe to publish.

The full v1 design (LangGraph orchestration, verification routing, persistence, observability) is in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Example: a real run

On Nov 30, 2026, a live task was generated for **"Doctor Doom and Avengers: Doomsday trailer"** from four related YouTube videos. FAISS title similarities:

| Video title (shortened) | Similarity |
|---|---:|
| NR Podcast — Doomsday final trailers | 0.708 |
| Doomsday — X-Men TV spot | 0.698 |
| Weekly Planet — Doomsday trailer discussion | 0.577 |
| Doomsday — Cyclops, Gambit & Thor | 0.534 |

All four sources were marked `verified_official_source: false`.

- **First Groq run: rejected.** The model made claims about trailer footage but set `needs_external_verification: false`. The harness logged the tokens and rejected the output.
- **Later Groq run: passed on the first attempt.** The model proposed **"Avengers: Doomsday Quick Hits"** and flagged all four factual claims as needing external verification.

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

*Shortened from the actual run.* "Passed" here means the model **flagged uncertainty correctly**, not that the scenes were confirmed. No Short was generated or published.

When validation fails, the revision controller sends the errors and the previous output back to the same provider and allows **one** more attempt, for example:

```text
Claim requires external verification: '...'.
Referenced sources are not verified official evidence.
```

Every completed provider response is logged separately. A provider/API failure does **not** trigger a validation retry.

## Built with coding agents

This repo is developed with coding agents (Claude Code and Codex), and is set up so their work can be compared:

- **[`AGENTS.md`](AGENTS.md)**: shared rules for every agent: understand requirements first, validate external inputs, never expose credentials, don't touch unrelated files, run tests before claiming success, report token usage without inventing figures, and coordinate file ownership when agents work in parallel. [`CLAUDE.md`](CLAUDE.md) points Claude Code to the same rules.
- **Fixed benchmark specs**: [`BENCHMARK_TASK_001.MD`](BENCHMARK_TASK_001.MD) is a coding task (a ranked trends API with required tests and a completion report); [`benchmarks/task_002/task.json`](benchmarks/task_002/task.json) is a synthetic LLM research task.
- **Usage tracking**: `agent_harness/codex_importer.py` imports Codex CLI session logs into the same SQLite usage store, so coding-agent runs and in-app LLM calls can be compared.

## Project layout

```text
trendshorts-ai/
├── agent_harness/      # LLM provider adapters, research runner, revision controller,
│                       # usage/cost tracking, Codex log importer
├── discovery/          # YouTube ingestion, trend ranking, clustering, FAISS retrieval
├── research/           # Research task builder, schemas, evidence validator,
│                       # source retriever, publication gate (prototype)
├── domain/             # Domain models: topic, evidence, opportunity, workflow,
│                       # video, production
├── config/             # Niche configuration (movies)
├── backend/            # FastAPI proof of concept (Benchmark Task 001)
├── benchmarks/         # Fixed benchmark tasks
├── tests/              # Schema, evidence, controller, contract and API tests
├── data/               # Example topics; local snapshots/tasks are git-ignored
├── docs/               # Architecture blueprint
├── AGENTS.md           # Rules for coding agents
└── CLAUDE.md           # Claude Code entry point → AGENTS.md
```

## Components and limitations

| Component | Implementation | Current limitation |
|---|---|---|
| Video collection | YouTube Data API v3; append-only JSONL observations | API quotas; needs repeated snapshots |
| Trend growth | Views-over-time estimates; optional music exclusion | Short sample windows give unreliable growth rates |
| Semantic search | `all-MiniLM-L6-v2` (384-dim), normalized vectors, FAISS `IndexFlatIP` | Exact in-memory search; index not persisted |
| Incremental indexing | Adds unseen video IDs without a rebuild | No persisted state or title-update handling |
| LLM research | Groq (`openai/gpt-oss-20b`), OpenAI adapter, mock | Titles are not verified source content |
| Output contracts | Pydantic structured research schema | Schema-valid ≠ factually accurate |
| Evidence validator | Rejects unknown/missing video IDs and missing verification flags; collects all claim errors | Doesn't verify claims; hooks/angles only partly checked |
| Revision controller | Zero or one correction attempt on validation failure | Extra attempt costs tokens; no guaranteed improvement |
| Usage monitoring | SQLite token events, one run ID per attempt | Cost estimates and chain-level attribution incomplete |
| Web evidence | `SourceRetriever` interface with mock and Tavily implementations | Live Tavily retrieval not yet tested |
| Claim verification | Planned swappable classifier: `supports` / `contradicts` / `insufficient_evidence` | Not built; candidate is the Jev classifier, pending API verification, with a mock fallback |

## Setup (Windows / PowerShell)

**Prerequisites:** Python 3.11+ (developed on 3.14), Git, a YouTube Data API key, and a Groq API key. Optional: OpenAI and Tavily API keys.

```powershell
py -m pip install -r requirements.txt
```

Create a local, git-ignored `.env`:

```dotenv
YOUTUBE_API_KEY=your_youtube_key
GROQ_API_KEY=your_groq_key
OPENAI_API_KEY=your_optional_openai_key
TAVILY_API_KEY=your_optional_tavily_key
```

> Never commit `.env`, local SQLite databases, snapshots or any secrets.

### Run tests (no API calls)

```powershell
py -m pytest -q
```

### Collect YouTube observations

```powershell
py -m discovery.youtube_snapshot
# Later, refresh statistics for the same videos:
py -m discovery.youtube_tracker
```

Leave a meaningful interval between snapshots before reading growth rates.

### Build a live research task

```powershell
py -m research.live_task_builder
```

Writes `data/live_tasks/research_task.json`. The topic is currently hard-coded; automated topic selection is future work.

### Run research

```powershell
# Preview only, no LLM call:
py -m agent_harness.run_live_research --provider groq

# Real API call (one or two requests; uses credits/free tier):
py -m agent_harness.run_live_research --provider groq --execute
```

Use `--provider openai` to try the OpenAI adapter. (A first OpenAI run hit a rate-limit error, so a successful OpenAI run hasn't been confirmed yet.)

### Inspect token usage

```powershell
py -c "from agent_harness.usage_tracker import get_usage_summary; print(get_usage_summary())"
```

Usage is stored in `monitoring/usage.db` (git-ignored).

### Run the example API

```powershell
py -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/docs` and call `GET /api/trends`. This standalone proof of concept reads `data/trending_topics.json` and isn't yet connected to the live pipeline.

## Validation levels

| Level | Meaning | Available? |
|---|---|---|
| Schema-valid | LLM returned the expected structured fields | ✅ |
| Evidence-reference-valid | Every claim cites supplied video IDs, and unverified evidence is flagged | ✅ |
| Independently verified | Retrieved sources, claim-to-excerpt matching, reliability and contradiction checks | ❌ Planned |
| Publication-ready | Verified claims, reviewed script, licensed media, human approval | ❌ Planned |

`research/publication_gate.py` is a conservative prototype and always returns `publication_ready: false`.

## Roadmap

1. **Live web retrieval:** test Tavily results for relevance, duplicates and provenance; don't treat snippets as proof.
2. **Verification schemas:** stable source IDs, URLs, timestamps, extracted evidence and per-claim classification.
3. **Claim classifier:** integrate a swappable `supports` / `contradicts` / `insufficient_evidence` classifier and escalate contradictions to review.
4. **Orchestration:** move the pipeline onto a LangGraph state graph with checkpoints and human-review steps.
5. **Video production:** verified research → script → storyboard → original/licensed visuals and voice → captions → vertical MP4 via FFmpeg.
6. **Review and publishing:** human approval, rights checks, metadata, YouTube upload and post-publication metrics.
7. **Benchmarking:** fixed evaluation datasets with ground-truth labels, provider and coding-agent comparisons, per-chain cost and latency, and CI.

## Security

- Secrets live only in a git-ignored `.env`.
- Local databases, snapshots and generated live tasks are git-ignored; fixed benchmark tasks are versioned.
- Review `git status` and `git diff --cached` before every push.
- This is a local development project, not a production service or an autonomous publishing bot.

---

**Trending does not mean true, and an LLM acknowledging uncertainty does not make a claim verified.**