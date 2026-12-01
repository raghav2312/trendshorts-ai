# TrendShorts AI — Architecture Blueprint v1.0

**Status:** proposed baseline / implementation contract  
**Date:** 2026-12-01  
**Scope:** Movie trailers, studio announcements, trailer analysis, and attributable fan discussion  
**Goal:** Detect opportunities in movie-related YouTube trends; produce an original, evidence-grounded, rights-cleared, human-approved 30–60 second Short; benchmark agent quality, cost, latency, and reliability.  
**Non-goals for v1:** fully autonomous publishing, scraping or reusing third-party clips without authorization, general-purpose coverage of every niche, claims of fully automated legal or factual verification, training our own large models.

## 1. Architectural decisions (frozen for v1)

| Decision | Choice | Rationale |
|---|---|---|
| Orchestration | **LangGraph StateGraph**, conditional edges, checkpoints | Explicit, testable routing, failure recovery, human review; retain existing Python services |
| System boundary | **Modular monolith**, background worker when needed | One Python repo and one deployable service initially; no Kafka/microservices |
| Discovery | YouTube Data API, scheduled collection, topic discovery and embeddings | Trending topics outlive individual uploads |
| Topic retrieval | Existing MiniLM + FAISS for candidate retrieval; identity and relevance validation after retrieval | Similarity is not truth or a topic label; avoid forced top-k assignment |
| Persistence | **SQLite for local prototype** (including harness), **PostgreSQL target** for multi-user/durable operational records | Avoid premature migration; define repository interfaces now |
| Video understanding | Gemini adapter for selected YouTube URLs/allowed media, with timestamped outputs | Analyze actual content beyond titles; subject to provider support and access |
| Research | Existing Groq adapter; structured output + one bounded revision | Reuse what works; don't let agent certify its own facts |
| Verification | **Claim-adaptive**: direct API/primary evidence → internal evidence retrieval → Tavily external retrieval → Jev or interchangeable classifier | Fast for straightforward claims, deeper when needed |
| Video production | Original scripts/storyboards/assets, TTS, captions, FFmpeg; optional video-generation API later | Produce a demonstrable MP4 without depending on expensive generative video |
| Publication | Rights gate + editorial review + explicit human approval | Research-valid is never the same as publishable |
| Observability | Provider-independent harness; every attempt, model, token, cost/credit, latency, validation error and artifact ID | Central hackathon deliverable |

**Implementation rule:** Only the orchestrator owns state transitions. Providers produce proposals and evidence assessments. Deterministic validators own schema, provenance, rights, budget and policy checks. A provider response never sets its own `verified` or `ready_to_publish` status.

## 2. Overall system / data flow

```mermaid
flowchart TD
    Y[YouTube API + scheduled collectors] --> O[(Video observations)]
    O --> D[Discovery and candidate enrichment]
    D --> T[Topic identity + cluster membership]
    T --> M[Momentum / lifecycle scoring]
    M --> Q{Opportunity worth analysis?}
    Q -- no --> X[Archive + observe]
    Q -- yes --> V[Gemini video understanding]
    V --> R[Groq idea and claim generation]
    R --> E{Claim evidence router}
    E -- direct metadata/primary evidence --> P[Primary-source checks]
    E -- indexed evidence --> G[Video evidence RAG]
    E -- missing/conflicted evidence --> W[Tavily web search/extraction]
    P --> A[Evidence assessment]
    G --> A
    W --> A
    A --> J[Jev/classifier optional]
    J --> C[Deterministic verification controller]
    A --> C
    C --> F{Enough supported material?}
    F -- no --> H[Revise angle / hold / discard]
    H --> R
    F -- yes --> S[Script and storyboard agent]
    S --> I[Asset production + provenance registry]
    I --> L{Rights and policy gate}
    L -- fail --> I
    L -- pass --> MP4[Render captions + voice + original visuals]
    MP4 --> QA[Accuracy, quality, disclosure checks]
    QA --> HU{Human editorial approval}
    HU -- revise --> S
    HU -- approve --> READY[Ready-to-publish artifact]
    READY --> UP[Manual upload first; YouTube API later]
    UP --> PERF[Post-publication analytics]
    PERF --> O
    H -. bounded loop .-> X
```

**Cross-cutting:** LangGraph coordinator, SQL state/checkpoints, artifact store, provider registry, structured logs, cost and quota budget, evaluation harness.

## 3. Separation of responsibilities

1. **Deterministic services** (YouTube collector, FAISS, momentum calculations, metadata validator, rights policy engine, renderer) run without LLMs and expose typed inputs/outputs.
2. **Agents** (video analyst, researcher, verifier, creative director) interpret evidence and propose constrained artifacts. Every agent has an explicit tool allowlist, schema, budget, timeout and retry cap.
3. **Orchestrator** executes the workflow, chooses a branch, checkpoints state, handles failures and requests human approval. Start with *rule-based conditional routing*, not a free-form LLM supervisor. An LLM planner can be benchmarked later against this baseline.
4. **Harness** wraps all model calls with usage/latency/error accounting; never mixes task logic with provider-specific telemetry.
5. **Publication controller** only approves a final video when claims in the approved script are supported, rights are cleared, required disclosures are recorded and a human approves.

## 4. Core domain model (logical schema)

All IDs are stable and independent of display titles.

| Entity | Essential fields | Purpose |
|---|---|---|
| `videos` | `video_id` (YouTube ID), `channel_id`, title, description, published_at, category, url, discovered_at | Immutable identity + slowly changing metadata |
| `video_observations` | video_id, observed_at UTC, views, likes, comments, collection_run_id | Append-only cumulative statistics |
| `topics` | topic_id, canonical name, aliases, niche, active_since, optional external movie ID | One subject across many videos |
| `topic_video_links` | topic_id, video_id, relevance score, assignment method, confidence/margin, reviewed status | Many-to-many, no forced one-topic assignment |
| `topic_observations` | topic_id, window_start/end, velocity, acceleration, new_uploads, active_video_count, coverage | Time-series topic momentum |
| `source_registry` | source_id, URL/video ID, owner/channel ID, source type, authentication method/result, retrieved_at, content hash | Provenance, not just 'verified' boolean |
| `evidence_chunks` | evidence_id, source_id, modality, timestamp_start/end or page location, text/description, embedding version, content hash | Retrieval and citations for claims |
| `claims` | claim_id, topic_id, exact wording, claim_type, originating_run_id | Stable, granular propositions |
| `claim_assessments` | claim_id, evidence IDs, decision, model/method, reasoning summary, reviewed_at, policy result | Auditable evidence assessment |
| `opportunities` | opportunity_id, topic_id, concept, rationale, priority, status, created_at | Connect trend to production choice |
| `storyboards` / `assets` / `renders` | project/run ID, versions, prompts, source licences, hashes, paths, rendering metadata | Reproducible content production |
| `rights_reviews` / `approvals` | asset/render IDs, reviewer, outcome, justification, terms/attribution, timestamps | Explicit publish gate |
| `workflow_runs` / `agent_calls` | workflow_id, node, provider, model, input/output refs, tokens, cost, duration, attempt, error/status | Benchmarking and recovery |

**Database constraints:** observations unique by `(video_id, observed_at)` or a stable ingestion ID; all time stamps UTC; check nonnegative counters; idempotent upserts for videos; immutable evidence and asset content hashes; store source text only where permitted by terms. Large media lives in object/file storage, not database BLOBs.

## 5. Topic discovery and momentum: the first product problem

### 5.1 Discovery inputs
- Keep `videos.list(chart=mostPopular)` for a regional sample, **but it is not an exhaustive trend firehose**.
- Add scheduled/targeted discovery of movie-related uploads and trusted studio channels as quota permits. Persist query/collector source to understand sampling bias.
- Use video titles + descriptions + channel metadata to propose movie relevance. Avoid keyword-only prefiltering that discards indirect discussions.
- Seed the first benchmark with a handful of movie subjects (Avengers is *one* example), then use candidate discovery plus topic registry. Do **not** let a fixed three-seed list become the product.

### 5.2 Topic assignment
1. Embed enriched video representations using the same model version.
2. FAISS retrieves top candidate topics or related videos.
3. Calculate absolute relevance, top-versus-second margin, title/entity compatibility, and source context.
4. Assign **one or several topics**, or mark `unassigned`/`ambiguous`; a top-k result is never automatic membership.
5. Review borderline cases in labeled evaluation data; tune thresholds from labels, not from arbitrary illustrative values.
6. Preserve topic aliases and merge/split history (e.g. movie vs franchise vs actor discussions).

### 5.3 Historical metrics (never extrapolate 35-second snapshots as reliable trend velocity)
- Per video per comparable window: `delta_views = max(0, last_views - first_views)`; rate = delta / observed hours; track elapsed time and observation count.
- Sample over meaningful windows (e.g. 6 h, 24 h, 7 d) with adequate coverage; mark metrics **insufficient_data** otherwise.
- Topic momentum combines contributing video velocities, recent upload counts, breadth of channels and changes versus an earlier comparable window. Prevent one video from dominating without labeling the effect.
- Measure acceleration as the change in window-normalized rate, not total views.
- Lifecycle labels `emerging | accelerating | sustained | declining | insufficient_data`; **calibrate against actual longitudinal snapshots**.
- Rank *opportunities*, not merely views: novelty, strength of evidence, timing relative to event, saturation, originality feasibility and anticipated cost.

### 5.4 Discovery acceptance test
Using a fixed labeled set with movie and nonmovie titles (including ambiguity cases), output topic candidates with evidence scores and an unassigned option. After collecting sufficient historical snapshots, compute reproducible time-window momentum for multiple videos in one topic. Never claim a topic is accelerating on inadequate data.

## 6. Video understanding: what the source actually contains

**Input:** `video_id`, canonical URL, authenticated uploader status (if known), question list, max budget.  
**Output:** `VideoAnalysis` containing summary, timestamped scenes, transcript references where accessible, uncertainties, detected type (`trailer | commentary | fan_edit | interview | unknown`), and proposed review points.  
**Provider:** Gemini adapter (YouTube URL / video processing support is provider- and model-dependent; handle unsupported/blocked videos explicitly).  
**Rules:** A model describing a scene is an *observation claim*, not proof the video is official. Retain video ID, timestamp, model, analysis date. Prefer direct metadata for upload identity. If video access fails, return `unavailable`, not an invented summary. Process a *selected representative sample*, not every video, to manage cost.

## 7. Verification: fast when direct, deep when necessary

### Claim taxonomy and routing
| Claim type | First evidence path | Escalation |
|---|---|---|
| Uploaded by a studio at a date/time | YouTube metadata + authenticated **channel ID registry** | official site/manual verification if channel identity uncertain |
| A specific moment appears in the uploaded video | timestamped video/audio evidence and independent review | human inspection / additional primary evidence; web not a substitute for viewing |
| Cast/release/marketing announcement | studio announcement or authoritative primary website | Tavily search/extract + source corroboration |
| Fan theory/speculation | accurately attribute to creator and separate inference from fact | RAG / Tavily as needed; never silently promote to fact |
| Contradictory claim | multiple independent sources | Jev comparison + manual review |

### Hybrid retrieval implementation
- Local RAG = index **actual timestamped transcript/visual evidence**, distinct from our current title-only FAISS index; retrieval constrained by topic, provenance, dates, modality.
- External retrieval = Tavily search and extraction; deduplicate by canonical URL, publisher and content hash. Never treat multiple reposts as independent corroboration.
- Jev (pending **SDK/API availability and model contract verification**) is a swappable evidence relation classifier: `supports | contradicts | insufficient_evidence`. If Jev integration is unavailable, use a deterministic mock and/or a second structured model for the benchmark. Do not make architecture depend on an unverified vendor feature.
- Controller joins assessments to *retrieved source IDs*, validates quotes/timestamps, weighs primary/secondary evidence, handles conflicts. Model confidence is not factual certainty.
- Unsupported original claims may be **omitted or reframed as attributed speculation**; only claims actually used in the final script must clear their relevant policy checks. Do not let changing `needs_external_verification` to `true` count as substantiation.

## 8. Content generation, copyright and publishing

1. **Creative agent** receives an approved evidence packet and produces a Pydantic-validated 30–60s script + scene-by-scene storyboard, exact claim IDs and planned visual source for each scene.
2. **Asset service** uses original graphics, generative visuals, appropriately licensed stock media, TTS, original or properly licensed music. No automatic download/reuse of trailer clips, music, movie stills, recognizable franchise artworks or other unlicensed assets.
3. **Rights ledger** for every asset: origin, rights holder/provider, licence/terms URL, allowed uses, commercial use, attribution, territory, acquisition timestamp, approval status and any known trademark/likeness risk. AI-generated does **not** imply free of third-party IP risk.
4. **Render service** produces vertical MP4 (target 1080×1920), voice/caption alignment, subtitles and provenance manifest; FFmpeg handles composition. Tests inspect dimensions, duration, audio presence and caption timings.
5. **Policy gate** checks final-script assertions, rights, required disclosures, attribution, misleading synthetic media, copyright, reused-content risks and YouTube content rules; cannot offer a blanket legal determination.
6. **Human review checkpoint** must explicitly approve the exact artifact version before any publish action. For v1, the deliverable is a reviewable MP4 with metadata; auto-upload is out of scope. Approval expires if the video/assets/script materially change.
7. **Publishing later:** YouTube API adapter with dry-run, idempotency, user permission scopes, platform disclosure controls and an explicit upload action.

## 9. Orchestration contract and state machine

**Workflow granularity:** one `opportunity_id` produces one candidate Short; discovery collection runs separately on a schedule. Graph state stores references, not raw video blobs.

```python
# Illustrative contract, not a drop-in implementation.
class TrendShortsState(TypedDict, total=False):
    workflow_id: str
    opportunity_id: str
    topic_id: str
    selected_video_ids: list[str]
    video_analysis_refs: list[str]
    research_ref: str
    verified_evidence_packet_ref: str
    storyboard_ref: str
    render_ref: str
    rights_review_ref: str
    human_approval_ref: str
    status: str
    errors: list[str]
    attempt_counts: dict[str, int]
    budget_remaining_usd: float
```

**Allowed status transitions:**

`discovered → shortlisted → understanding → research → verification → storyboard → asset_review → rendering → final_review → ready_to_publish`

Side states: `insufficient_data`, `needs_research`, `needs_revision`, `blocked_rights`, `awaiting_human`, `discarded`, `failed`. A side state returns to an approved stage or stops; it never bypasses checks.

**Routing decisions:**
- `topic_score < calibrated threshold` or insufficient measurement → archive/collect more; no LLM call.
- Official source **only validates uploader identity**, not the content of all asserted claims.
- Research schema/evidence failure → at most one correction attempt (reuse current controller), then human hold or discard.
- Unresolved claim necessary to the script → more evidence or rewrite/omit; never pass directly to rendering.
- Missing asset rights → replace asset or hold.
- Any provider timeout/quota error → bounded retry for transient errors only; no retry storm on billing error.
- Exceeded run budget → checkpoint and stop safely.
- Only a human approval of the final version transitions to `ready_to_publish`.

**Idempotency:** durable per-stage artifact keys `(workflow_id, stage, input_hash, revision)`; retries must not duplicate paid rendering, writes or uploads. Checkpoint before/after costly side effects.

## 10. Agent contracts (must be defined and tested before implementation)

| Component | Required input | Output | Failure / acceptance condition |
|---|---|---|---|
| Discovery service | collection policy, observations | VideoCandidate + topic candidates | missing history → `insufficient_data` |
| Opportunity selector | topic metrics + topic registry | opportunity ID + rationale | no sufficiently distinct opportunity → discard |
| Video-understanding agent | accessible URL + question set | grounded scenes/timestamps + uncertainties | inaccessible footage → `unavailable` |
| Research agent (Groq) | video analyses + task + evidence | claims, angle, idea, citations | missing/unknown evidence → validation failure |
| Evidence router | claim type + available sources | retrieval plan + reason | unsupported primary path → escalate |
| Relation classifier (Jev or alternate) | exact claim + source excerpt/locator | support/contradict/insufficient | no source IDs → invalid |
| Verification controller | claims + assessments + provenance | approved evidence packet or unresolved list | conflicting/weak evidence → hold |
| Script/storyboard agent | approved packet + style guide | timed script, scene/asset plan with claim IDs | unsupported new assertions → fail |
| Asset/renderer services | approved plan + rights-cleared assets | MP4 + manifest | unclear licence or invalid render → block |
| Human reviewer | exact MP4+manifest+claims | approve/revise/reject | no approval → no publish |

## 11. Repository layout (target; **do not relocate code merely to match tree**)

```text
trendshorts-ai/
  config/                 movie_niche.py, policies, source_registry
  discovery/              existing youtube_*, trend_analyzer, faiss_index, incremental_index;
                          new topic_registry, topic_assignment, momentum
  understanding/          gemini_video_adapter, video_analysis_schema
  research/               existing schemas, evidence_validator, source_retriever,
                          live_task_builder; new evidence_index, evidence_router,
                          verification_controller, relation_classifier
  production/             creative_agent, storyboard, asset_registry, tts, renderer
  publishing/             rights_gate, human_review, youtube_publisher (later)
  orchestration/          state, nodes, graph, routing, checkpoints
  agent_harness/          existing providers, runners, revision_controller,
                          usage_tracker, pricing, tracing, benchmark adapters
  storage/                sqlite/postgres repositories, migrations, artifacts
  backend/                existing FastAPI; later run/status/review endpoints
  benchmarks/             immutable test inputs, golden datasets, eval reports
  tests/                  unit, contract, integration, policy, graph, e2e
  docs/                   ARCHITECTURE.md, DECISIONS.md, ROADMAP.md
  data/                   gitignored snapshots, live tasks, downloaded artifacts
```

**Current assets preserved:** YouTube snapshots and growth calculation, category ranking, FAISS title index, incremental index, Groq/OpenAI/mock providers, one-revision flow, Pydantic/evidence validators, usage SQLite, Tavily retriever, research task builder, tests (24 passing at last user-run). The local ZIP snapshot inspected was older than later GitHub commit `ae5798f`; use the user's current repo as source of truth for implementation. New movie config/topic retriever/debug code on the user's PC is not yet independently reviewed here.

## 12. Implementation sequence: fixed gates

**Rule:** Finish and test one gate before the next. Each PR includes contract, tests, metrics, updated documentation; do not add a new external provider solely to fix a domain problem.

| Gate | Deliverable | Acceptance criterion | Dependencies |
|---|---|---|---|
| **G0 — Baseline and contracts** | Freeze architecture + audit current code, `requirements`/lock, source configs, 24-test baseline, smoke-test script, data contracts | Local clean tests; `README` commands work; no secrets tracked; architecture version committed | Current repo |
| **G1 — Movie topic identity** | Realistic labeled dataset, topic registry/aliases, embedding-based candidate retrieval, unassigned/ambiguous policy | Correctly handles Avengers, unrelated superhero, game trailers, indirect titles; evaluate precision/recall on held-out examples | G0 |
| **G2 — Historical momentum** | Persist observations and topic links; 6h/24h/7d coverage-aware calculations, shortlist logic | Reproducible metrics on fixture timelines; no 35-second extrapolation; sustained vs renewed spike distinguishable | G1 |
| **G3 — Stateful orchestration skeleton** | LangGraph state, nodes wrapping discovery/selection + mock analysis/research + validation, checkpoint and replay | Conditional branches, one retry max, failed call recovery, trace IDs, no paid API needed | G0–G2 |
| **G4 — Video understanding** | Gemini adapter + real URL analysis + timestamped schema + source ID linkage | 1 official, 1 commentary, 1 inaccessible/fan case evaluated; hallucination/availability fallback tested | G3 |
| **G5 — Hybrid evidence verification** | Primary-source checks + timestamped evidence index + Tavily fallback + Jev/alternate relation classifier | Benchmark RAG-only/web-only/hybrid on labeled claims; no unsupported claim auto-approved | G4 |
| **G6 — Original creative production** | Research-to-script/storyboard → original media/TTS → FFmpeg MP4 | One 30–60 s vertical MP4, timings, provenance/rights metadata, budget cap | G5 |
| **G7 — Human-reviewed release candidate** | Full copyright gate, disclosure checklist, approval interrupt, publishability state machine | Unlicensed assets and unsupported factual claims block; exact approved MP4 only | G6 |
| **G8 — Hackathon evaluation** | Replay suite comparing 2+ configurations/providers, dashboard/report, failure demos, cost/latency/quality measures | Reproducible benchmark with per-agent traces, spending and accuracy reporting | G3–G7 |
| **G9 — Optional upload and scale** | YouTube publishing, analytics feedback, PostgreSQL/object storage/worker deployment | Only after explicit approval, required scopes, rights audit, reliable retries | G7–G8 |

**Do not start with G4/G5/G6 until G0–G3 contracts are stable.** The existing prototype may be demonstrated throughout, but it is not a substitute for these gates.

## 13. Evaluation and hackathon demonstration

### Required evaluations
- **Discovery:** movie vs nonmovie precision/recall, topic assignment accuracy, false clusters, unassigned recall, topic freshness coverage.
- **Momentum:** stability across windows, minimum-observation coverage, lead time versus a reference event, false spike rate.
- **Understanding:** scene/timestamp correctness, source availability, unsupported details.
- **Verification:** claim-level precision/recall (supported/contradicted/insufficient), citation validity, primary-source authenticity, disagreement handling.
- **Production:** editorial quality (human rubric), originality, duration/audio/caption checks, rights blocking tests.
- **Harness:** per-stage p50/p95 latency, calls, tokens, costs or credits, retry rate, failure recovery, end-to-end budget and approval trace.

### Experiments
A/B/C: `title-only baseline` vs `video-understanding` vs `video-understanding + hybrid verification`. For evidence validation compare `local RAG` vs `Tavily` vs `hybrid`; same frozen claims and evaluation rubric. Fix datasets and model versions. Do not mistake a validator pass for factual correctness.

**Hackathon demo:** (a) trailer trend and a fan-theory video are clustered; (b) an unsupported assertion is rejected with evidence; (c) pipeline chooses conditional source retrieval; (d) a grounded storyboard becomes an original MP4; (e) a copyrighted asset is blocked; (f) a human approves the compliant render; (g) dashboard shows calls, cost, retries, and reliability.

## 14. Operational rules

- Run discovery on a schedule; never rely solely on one API `mostPopular` sample or a narrow two-snapshot observation window.
- Use `.env` locally, never in Git; explicit provider billing budget and user-approved external actions; keep source-credential access in provider adapters.
- Network tools may fail. Retry only recoverable errors with exponential backoff, bounded attempts and circuit-breaking; return `unavailable` instead of fabricating evidence.
- Record exact model IDs, prompt/schema versions, embedding versions, data snapshot IDs and rights decisions for reproducibility.
- Observe external API terms, website robots/restrictions, YouTube API policies, retention rules and copyright law; do not treat scraped text/footage as redistributable assets.
- Require manual approval of publication; avoid making synthetic footage look like official or leaked studio footage. Apply required realistic-AI disclosure where applicable.
- Architecture changes require a short ADR: context, decision, alternatives, impact, and tests. Increment `v1.x` for compatible changes; only change major version for a new niche/workflow contract.

## 15. Immediate next action

**G0, not another agent implementation.** In `docs/ARCHITECTURE.md`, commit this blueprint. Then audit the live repository against the map, record exactly which files are implemented vs planned, freeze typed data contracts for `Video`, `Observation`, `Topic`, `TopicVideoLink`, `Opportunity`, `EvidenceChunk`, `Claim`, `Storyboard`, `Run`, and `Approval`, and add focused contract tests. The first coding change after that should be **G1 topic identity** (not keyword filtering, Gemini integration or LangGraph installation). The graph skeleton follows as G3 once G1/G2 have stable outputs.

## 16. Official reference points (verified 2026-12-01)

- LangGraph durable state and human review: https://docs.langchain.com/oss/python/langgraph/overview and https://docs.langchain.com/oss/python/langgraph/interrupts
- YouTube Data API `videos.list`: https://developers.google.com/youtube/v3/docs/videos/list
- Gemini video understanding: https://ai.google.dev/gemini-api/docs/video-understanding
- Tavily search/content extraction: https://docs.tavily.com/documentation/api-reference/endpoint/search
- YouTube monetization/reused content: https://support.google.com/youtube/answer/1311392
- YouTube altered/synthetic media disclosure: https://support.google.com/youtube/answer/14328491
