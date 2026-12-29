# Tender review agent

When a tender is revised, some supplier quotes still answer the old revision, leave work out, or exclude it in a note at the bottom. Someone has to compare every clause with every line to find out.

This agent makes that comparison. For each gap it shows the clause that requires the work, the quote line it was checked against, and whether the clause changed in the last revision. An engineer accepts or dismisses each finding.

## Results

The evaluation set has 32 quotes with 117 planted defects. It also has 75 traps: correct offers that look wrong because the supplier used another name, priced two clauses in one line or split one clause over two lines.

Twenty quotes answer short tenders. The other 12 answer tenders about twice as long, and their defects are harder to see: a warranty that starts at shipment, two lines that add up to less than required, a note that takes back part of a priced line.

These are the 14 test quotes, which were not used for tuning. They contain 53 defects. The two model methods ran three times on Claude Haiku 5.5, so their counts are out of 159.

| Method | Defects found | False alarms | Right type | Answers with invalid evidence | Seconds per quote | Cost per quote |
|---|---|---|---|---|---|---|
| Script, no model | 31 of 53 | 33 | 21 of 31 | - | 0 | $0 |
| Single model call | 159 of 159 | 0 | 152 of 159 | 2 | 12.7 | $0.0018 |
| Agent | 159 of 159 | 0 | 155 of 159 | 0 | 16.6 | $0.0028 |

What I take from this:

- The script is not good enough. It misses 4 in 10 defects and raises more false alarms than real findings.
- The agent did not find more than a single call. On documents this clean, a single call is the better choice: it is faster and costs about a third less.
- The agent's checks did one thing the single call cannot do: no verdict with invalid evidence got through. The difference is small, 2 verdicts in 42 reviews.
- A perfect score also means that this evaluation set is too easy to separate the two. It needs real tenders next.

The tenders, suppliers and quotes are synthetic. I planted the defects myself, which is why the right answers are known. Real tenders are longer and messier, so expect lower numbers there. The development and test quotes also share the same kinds of defects, so the test set shows that the agent handles other tenders, not that it handles every kind of mistake.

## How it works

1. Code splits both tender revisions into numbered clauses and gives every quote line and note an id.
2. The agent gives each clause one status: covered, missing, short, outdated, excluded or not required.
3. Code checks each verdict before it is stored. The evidence must be an exact copy of words from the clause, and the quote lines must exist. "Outdated" is only accepted if the clause really changed. A rejected verdict goes back to the model with the reason.
4. The loop ends when every clause has a verdict. A clause that never gets one is listed for a manual check.
5. Code, not the model, recalculates line totals and the grand total.

### Two failures I fixed

- **A check that was too strict.** "Excluded" was only accepted when a note said so. One supplier wrote "pressure test not included" inside a priced line. The model was right, and the check sent its verdict back three times until it settled for a different status. The check now accepts a line or a note, and a test covers it.
- **Rate limits counted as missed defects.** I started six test runs at once and the API refused part of the requests, so 29 of 84 reviews failed. I discarded all six runs, including the one that had finished without errors, added retries and a `--workers` limit, and ran everything again. The prompt and the checks stayed the same.

### Script, single call or agent

The repository has all three, so the choice can be measured:

| Method | What it does |
|---|---|
| `baseline` | Matches clauses to lines by shared words and compares the numbers. No model. |
| `single` | One model call with structured output. Nothing checks the answer. |
| `agent` | A tool loop with the checks from step 3 and 4. |

I wrote the loop on the Messages API instead of using an agent framework, because the check on each verdict is the main part of the project and I wanted it in plain sight.

## Run it

Needs Python 3.11 or newer.

```bash
pip install -e ".[dev]"
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

Review one quote:

```bash
tenderreview review --spec data/tenders/power/rev_b.md --previous data/tenders/power/rev_a.md \
  --quote data/cases/power-05/quote.csv --notes data/cases/power-05/notes.txt
```

Score a method. It stops starting new quotes once `--max-usd` is spent:

```bash
tenderreview eval --method agent --model claude-haiku-5-5 --split dev --max-usd 1
```

Demo page and HTTP API (`POST /api/review`). The page shows recorded runs, so it needs no credentials:

```bash
docker build -t tender-review-agent .
docker run -p 8000:8000 tender-review-agent
```

Tests use scripted model answers and never call the API:

```bash
pytest
```

## Evaluation rules

- Prompts and thresholds are tuned on the 18 development quotes only. The 14 test quotes answer other tenders.
- A finding counts as correct when it points at a clause with a planted defect. Naming the right type is scored separately.
- A review that fails counts as finding nothing.
- Every run is stored in SQLite with its tokens, time, cost and full report.

## Limits

- Tenders must have numbered clauses in plain text, and quotes must be CSV. There is no PDF or Excel import yet.
- The whole tender goes into the prompt. That works at this size; a tender of several hundred pages would need to be split by section.
- The API has no login or rate limit. Do not put it on the internet with credentials.
