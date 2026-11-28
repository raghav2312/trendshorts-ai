
# Benchmark Task 001 — Trending Topic Ranking API

## Objective

Build a FastAPI endpoint that ranks trending topics from
a local JSON dataset.

## Requirements

1. Create a FastAPI application in `backend/main.py`.

2. Implement:
   GET /api/trends

3. Load topics from `data/trending_topics.json`.

4. Every topic contains:
   - id: string
   - title: string
   - views_24h: non-negative integer
   - likes_24h: non-negative integer
   - comments_24h: non-negative integer

5. Calculate the ranking score:

   score = (
       views_24h * 0.5
       + likes_24h * 0.3
       + comments_24h * 0.2
   )

6. Return topics sorted by score, highest first.

7. Each returned topic must include:
   - id
   - title
   - trend_score

8. Return HTTP 500 when the dataset cannot be loaded.

9. Write pytest tests covering:
   - Successful API response
   - Correct ranking order
   - Correct score calculation
   - Missing dataset
   - Empty dataset

10. Add comments explaining important implementation decisions.

## Constraints

- Use Python and FastAPI.
- Do not connect external APIs.
- Do not introduce PostgreSQL yet.
- Do not modify agent_harness files.
- Keep implementation modular.
- Run tests and report results.

## Completion Report

Report:
- Files created or modified
- Tests executed
- Number of tests passed and failed
- Known limitations
- Token usage, if available
