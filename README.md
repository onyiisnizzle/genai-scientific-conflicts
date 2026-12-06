# Detecting Scientific Conflicts with Generative AI

Course project for *Engineering with Generative AI* (RPTU, Winter Semester 2026/27). The same repository is used for all three assignments:

1. **Prompting** (this assignment): give an LLM the abstracts of two papers and ask it to identify and explain their conflict.
2. Retrieval-augmented generation (RAG): retrieve evidence from the full papers.
3. Agentic AI: use agents to analyse and check the proposed conflict.

## Repository layout

```
data/
  pairs/<pair>/          paper_a.pdf, paper_b.pdf, abstract_a.txt, abstract_b.txt
  gold/                  chukwudi-pair{1,2,3}.json  (gold labels)
  examples/insects/      worked example for the few-shot prompt (not a test pair)
prompts/                 system.txt + one template per strategy
src/
  config.py              paths, model, pair list, strategy list
  schema.py              allowed conflict types + output validation
  llm.py                 thin Gemini wrapper (and a mock client for testing)
  run_prompting.py       runs every strategy on every pair -> outputs/a1/
  evaluate.py            compares outputs with gold labels -> results/
outputs/a1/<strategy>/   one JSON output + the exact prompt sent, per pair
results/                 a1_scores.csv, a1_results_table.md
```

## Paper pairs

| Pair | Domain | Conflict type (gold) |
|---|---|---|
| `chukwudi-pair1`: DANMASK-19 vs. Bangladesh community masking trial | Public health | definition_scope_mismatch |
| `chukwudi-pair2`: *Attention is not Explanation* vs. *Attention is not not Explanation* | Computer science (NLP) | methodological_disagreement |
| `chukwudi-pair3`: Reinhart & Rogoff vs. Herndon, Ash & Pollin | Economics | replication_failure |

Full references are in `data/pairs/README.md` and in each gold-label file.

## Prompting strategies

All strategies use the same system prompt, the same abstracts and the same list of conflict types (from the assignment brief), so differences in results come from the prompt strategy alone.

| Strategy | File | Idea |
|---|---|---|
| `zero_shot` | `prompts/zero_shot.txt` | Direct instruction with the category definitions. |
| `few_shot` | `prompts/few_shot.txt` | Same instruction plus one worked example (the insect-decline pair). |
| `structured_cot` | `prompts/structured_cot.txt` | The model first fills in a structured comparison (each paper's claim, setup and key differences), then gives its answer. |

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
# then put your Gemini API key in .env
```

The default model is `gemini-3.7-flash` (the one used for the reported results). To use another, set `GEMINI_MODEL` in `.env`. To list the models your key can access:

```bash
python -m src.llm
```

## Reproducing the outputs

```bash
# 1. Run all strategies on all pairs (writes outputs/a1/<strategy>/<pair_id>.json)
python -m src.run_prompting

# 2. Score against the gold labels (writes results/a1_scores.csv and results/a1_results_table.md)
python -m src.evaluate
```

Then fill in the manual columns in `results/a1_scores.csv` (`claim_match`: yes / partial / no; `explanation_score`: 1 to 5; `notes`) and run `python -m src.evaluate` again to update the table. Your manual scores are kept when you re-run.

Useful options:

```bash
python -m src.run_prompting --strategies zero_shot few_shot
python -m src.run_prompting --pairs chukwudi-pair2
python -m src.run_prompting --model gemini-2.5-flash
python -m src.run_prompting --mock     # test the pipeline without an API key
```

Each output file records the model name, temperature, timestamp, the parsed prediction, validation results and the raw response. The exact prompt sent is saved next to it as `<pair_id>.prompt.txt`.

**Reproducibility:** temperature is 0 and the model is set in one place (`GEMINI_MODEL`). Even at temperature 0, hosted models can vary slightly between runs, and Google may serve a requested model name with a newer version, so the committed outputs in `outputs/a1/` are the ones reported. Each output records both the requested model (`model`) and the version that actually answered (`model_version`).

**Free-tier limits:** the Gemini free tier allows about 5 requests per minute and 20 per day per model. A full run is 9 requests. If you hit a `429 RESOURCE_EXHAUSTED` error, wait or switch model with `--model`.

## Results

Reported run: 5 December 2026, temperature 0. All 9 outputs are valid JSON with an allowed conflict type.

| Strategy | Conflict type correct | Claim correct | Mean explanation score (1-5) |
|---|---|---|---|
| zero_shot | 3/3 | 3/3 | 4.0 |
| few_shot | 3/3 | 3/3 | 3.7 |
| structured_cot | 3/3 | 3/3 | 4.3 |

Per-pair scores and notes are in `results/a1_scores.csv`; the full table is in `results/a1_results_table.md`. Claim correctness and explanation scores were assigned by hand against the gold labels. The analysis, including failure cases, is in the separately submitted report.

## Model used

- Requested model: `gemini-3.7-flash` (Google Gemini API, free tier)
- Model that answered, according to the API's `model_version` field: `gemini-3.8-flash`
- Temperature: 0
- Run date: 5 December 2026

## Use of AI tools

I used Claude (Anthropic) as an assistant: to suggest candidate paper pairs and check the downloaded PDFs, to review my gold labels against the papers, to write the initial version of this repository's code and README (which I ran, debugged and adapted), to suggest explanation scores (which I reviewed), and to help structure the report and check it against my results, which I then edited and finalised. Google Gemini is the model under evaluation, not an assistant.
