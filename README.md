# Assignment 1: Detecting scientific conflicts with prompting

Engineering with Generative AI, WiSe 2026/27, Sreekant Saha (434096).

The code gives an LLM the abstracts of two papers that disagree, asks it to return
`conflicting_claim`, `conflict_type` and `explanation` as JSON, and compares the answers with hand-written gold labels.
Two prompting strategies are run on all three pairs with the same abstract text.

## Paper pairs

| Pair | Paper A | Paper B | Gold conflict type |
|---|---|---|---|
| saha-pair1 | Kaplan et al. 2020, *Scaling Laws for Neural Language Models* (arXiv:2001.08361) | Hoffmann et al. 2022, *Training Compute-Optimal Large Language Models* (arXiv:2203.15556) | methodological_disagreement |
| saha-pair2 | He et al. 2017, *Neural Collaborative Filtering* (arXiv:1708.05031) | Rendle et al. 2020, *NCF vs. Matrix Factorization Revisited* (arXiv:2005.09683) | methodological_disagreement |
| saha-pair3 | Kadra et al. 2021, *Well-tuned Simple Nets Excel on Tabular Datasets* (arXiv:2106.11189) | Grinsztajn et al. 2022, *Why do tree-based models still outperform deep learning on tabular data?* (arXiv:2207.08815) | definition_scope_mismatch |

All six papers are open access on arXiv. Full bibliographic details and evidence are in `gold_labels/`.

## Layout

```
gold_labels/            three gold-label JSON files (brief's schema)
data/pairs.json         pair ids, arXiv ids, titles
data/abstracts/         the abstract text sent to the model (cached)
prompts/zero_shot.txt            strategy 1: direct zero-shot instruction
prompts/structured_fewshot.txt   strategy 2: category definitions + structured comparison + one worked example
prompts/rendered/       the exact prompts sent, one per strategy and pair
responses/              raw model text, one per strategy and pair (see responses/PROVENANCE.md)
outputs/                parsed JSON output, one per strategy and pair
evaluation/manual_scores.csv   my manual judgements (claim correct, explanation 1-5)
evaluation/results.md|csv      results table produced by evaluate.py
conflict_detect.py      fetch abstracts, render prompts, call the model, parse JSON
evaluate.py             compare outputs with gold labels
report/report.pdf       two-page report
```

## How to run

Python 3.9+.

```bash
pip install -r requirements.txt

# 1. (optional) download the abstracts again from the arXiv API; they are already cached in data/abstracts/
python conflict_detect.py fetch --refresh

# 2a. reproduce the submitted outputs from the saved raw responses (no API key needed)
python conflict_detect.py run --backend replay

# 2b. or run the prompts against the Claude API (overwrites responses/ and outputs/)
export ANTHROPIC_API_KEY=...            # CLAUDE_MODEL=... to pick another model, default claude-opus-5-5
python conflict_detect.py run --backend anthropic

# 2c. or use any chat model by hand: writes the prompts, then paste each answer into responses/<strategy>/<pair>.txt
python conflict_detect.py run --backend manual
python conflict_detect.py run --backend replay

# 3. build the results table
python evaluate.py
```

`--strategy zero_shot` or `--strategy structured_fewshot` runs one strategy only. API calls use temperature 0.

## How the submitted outputs were produced

No API key was available, so the submitted responses were produced by Claude Opus 5.5 answering each rendered prompt
inside a Claude Code session, and then parsed with `--backend replay`. The same session had read the full papers
for the gold labels, which is a leakage risk; see `responses/PROVENANCE.md`. A run with `--backend anthropic`
gives independent outputs with the same code.

## Results (abstracts only)

Scored against the revised gold labels (7 Dec 2026). The table is produced by `python evaluate.py` into `evaluation/results.md`.

| Pair | Strategy | Gold type | Model type | Type ok | Claim ok | Expl. (1-5) |
|---|---|---|---|---|---|---|
| saha-pair1 | zero_shot | methodological_disagreement | contradictory_results | no | yes | 3 |
| saha-pair2 | zero_shot | methodological_disagreement | replication_failure | no | yes | 3 |
| saha-pair3 | zero_shot | definition_scope_mismatch | contradictory_results | no | yes | 3 |
| saha-pair1 | structured_fewshot | methodological_disagreement | effect_size_disagreement | no | yes | 2 |
| saha-pair2 | structured_fewshot | methodological_disagreement | contradictory_results | no | yes | 4 |
| saha-pair3 | structured_fewshot | definition_scope_mismatch | definition_scope_mismatch | yes | yes | 4 |

- **structured_fewshot**: type 1/3, claim 3/3, mean explanation 3.33
- **zero_shot**: type 0/3, claim 3/3, mean explanation 3.00
