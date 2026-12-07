---
title: "Assignment 1: Detecting Scientific Conflicts with Prompting"
---

<p class="sub">Engineering with Generative AI, WiSe 2026/27 · Sreekant Saha · Student ID 434096 · 7 December 2026</p>

## 1. The three pairs

The first pair I had in mind, Reinhart & Rogoff (2010) vs Herndon et al. (2014), got dropped. Herndon's abstract already says what went wrong (the spreadsheet error, the excluded years), so a model would only have to copy it out. I wanted pairs where the cause is buried in the paper. So I looked for papers that re-run someone else's benchmark: titles with "revisited", "still outperform" or "compute-optimal" that cite the paper they push back on. All three ended up in machine learning, where that kind of paper is common. Both PDFs had to be on arXiv for Assignment 2.

- **Pair 1: Kaplan et al. 2020 vs Hoffmann et al. 2022 (effect size).** Both ask how to split a compute budget between parameters and data. Kaplan gets parameters ∝ C^0.73 and data ∝ C^0.27 (Sec. 6.1, Table 6). Hoffmann gets about C^0.5 for both (Table 2). Same direction, very different size, and Hoffmann blames Kaplan's single learning-rate schedule and small models (Sec. 2, App. B).
- **Pair 2: He et al. 2017 (NCF) vs Rendle et al. 2020 (contradictory results).** He et al. find an MLP interaction beats dot-product MF (Sec. 4.2, Fig. 4). Rendle et al. use the same splits and evaluation code and get the opposite at every embedding size (Sec. 3.3, Fig. 2, Table 1). I did think about calling this a replication failure, but Rendle copies NCF's numbers instead of failing to reproduce them. What changes is how well the baseline was tuned.
- **Pair 3: Kadra et al. 2021 vs Grinsztajn et al. 2022 (scope mismatch).** Kadra's MLPs with a 13-regularizer cocktail beat XGBoost on 40 OpenML datasets (Table 2, Fig. 2b). Grinsztajn's trees beat deep models on 45 datasets cut to 10k training rows, with deterministic, too-easy and imbalanced data removed (Sec. 3). Grinsztajn admits in App. A.5 that the two dataset collections are "quite different".

I wrote the gold labels (`gold_labels/saha-pair{1,2,3}.json`) from the full PDFs before running any prompt.

## 2. Prompts

Both prompts get exactly the same two abstracts, marked Paper A and Paper B. The rendered versions are in `prompts/rendered/`.

**S1, zero-shot.** *"You are given the abstracts of two scientific papers that address the same research question. Paper A: "{title}" «abstract» Paper B: "{title}" «abstract». Identify the main scientific claim on which Paper A and Paper B disagree. Return only a JSON object with exactly these keys: conflicting_claim (one sentence), conflict_type (one of contradictory_results, methodological_disagreement, replication_failure, definition_scope_mismatch, effect_size_disagreement, outdated_information), explanation (two to four sentences)."*

**S2, structured comparison with a worked example.** Same input, plus a one-line definition of each type and two steps: *"Step 1: for each paper note (a) its main finding, (b) data/population/benchmark, (c) method compared, (d) size and direction of the effect; then state whether the findings point in opposite directions, the same direction with different magnitude, or apply to different conditions. Step 2: pick the type that best fits. Prefer definition_scope_mismatch or effect_size_disagreement over contradictory_results when the comparison shows different conditions or the same direction. Say explicitly when the abstracts do not state the cause."* The worked example is deliberately from medicine (a drug lowering blood pressure by 12 mmHg in 40 to 60-year-olds and 3 mmHg in over-75s, labelled effect_size_disagreement), so it can't leak an answer. S2 also returns a `comparison` field.

## 3. Results

Model: Claude Opus 5.5 (see section 6 for how). "Type" is an exact match with my gold label. "Claim" and "Expl." (1 = wrong, 5 = as good as mine) are my own judgement.

| Pair | Strategy | Gold type | Model type | Type | Claim | Expl. |
|---|---|---|---|---|---|---|
| 1 Kaplan/Hoffmann | S1 zero-shot | effect_size | contradictory_results | ✗ | ✓ | 3 |
| 2 NCF/Rendle | S1 zero-shot | contradictory | replication_failure | ✗ | ✓ | 4 |
| 3 Kadra/Grinsztajn | S1 zero-shot | scope_mismatch | contradictory_results | ✗ | ✓ | 3 |
| 1 Kaplan/Hoffmann | S2 structured | effect_size | effect_size_disagreement | ✓ | ✓ | 3 |
| 2 NCF/Rendle | S2 structured | contradictory | contradictory_results | ✓ | ✓ | 4 |
| 3 Kadra/Grinsztajn | S2 structured | scope_mismatch | definition_scope_mismatch | ✓ | ✓ | 4 |
| **Total** | S1 / S2 | | | **0/3 · 3/3** | **3/3 · 3/3** | **3.33 · 3.67** |

The claim was never the hard part. Every abstract states its headline result, so both prompts found the disagreement all six times. The labels were the problem. Zero-shot went with the surface reading each time: two papers saying opposite things became "contradictory", and Rendle's "we revisit the experiments" became "replication failure". Making the model compare direction and conditions first got all three labels right. The explanations only improved a little, from 3.33 to 3.67, and I think that's because neither prompt can explain more than the abstracts say.

## 4. Where it went wrong: zero-shot on Pair 1

Zero-shot labelled Kaplan vs Hoffmann *contradictory_results* and explained it with Hoffmann's comment that the field "scaled models while keeping data constant". The label is wrong because both papers say model size should grow with compute; they only disagree on how fast (0.73 vs about 0.5). The explanation is wrong too. Hoffmann's actual diagnosis is in Sec. 2 and App. B (Fig. A1): Kaplan ran one cosine learning-rate schedule for every run, which overstates the loss of short runs, and fitted mostly models under 100M parameters, where the frontier is curved.

I can see why the model did this. Kaplan's abstract has no numbers at all, just "very large models on a relatively modest amount of data", which really does sound like the opposite of "scale equally". And the only sentence in either abstract that looks like a cause is Hoffmann's remark about industry practice, so the model used it. S2 got the label right but couldn't name the cause either. It did at least say the abstracts don't give one, which is more honest than inventing one.

Zero-shot also called Pair 2 a *replication_failure*. I scored that as wrong, though I'm not fully comfortable doing so: the brief's own example ("Paper B repeats the evaluation using stronger baselines") is close to this pair. I stuck with *contradictory_results* because Rendle never fails to reproduce NCF's numbers.

## 5. Are abstracts enough?

For finding the claim, yes. For the type and the reason, mostly no. Here is what I needed from the full papers and the model never saw:

- **Numbers.** Without Kaplan's exponents you can't tell "different size" from "opposite" (Pair 1).
- **Experimental conditions.** Grinsztajn's filters (10k-row cap, no deterministic or too-easy datasets, binarised balanced classes) and Kadra's large game-like datasets are only in the methods sections, and they are why the results differ (Pair 3).
- **Baseline details.** NCF tuned MF only over the learning rate and compared models by "predictive factor" instead of embedding size. Both facts are in Rendle's appendix (Pair 2).
- **What the papers say about each other.** Hoffmann Sec. 2 and Grinsztajn App. A.5 basically explain the conflict, and neither makes it into the abstract.

For Assignment 2, retrieval has to reach the methods sections and appendices, not just the introduction. I don't yet know whether a retriever will pull up App. A.5 for a query about "tabular benchmark", which is where the most useful sentence in Pair 3 is.

## 6. Limitations and AI tools used

**How the outputs were made.** I had no LLM API key when I prepared this, so the six answers were written by Claude Opus 5.5 inside a Claude Code session, answering each rendered prompt from the abstract text only. The same session had read the full papers for the gold labels, so the answers are not independent of them, and you should treat S2's 3/3 with suspicion for that reason. The code calls the Claude API with `--backend anthropic` once a key is set, and a manual mode lets any chat model be plugged in. Three pairs is also far too few for the numbers to mean much.

**AI tools.** Claude Code (Claude Opus 5.5, Anthropic) found evidence passages in the papers, drafted the gold-label JSON (I checked it against the papers), wrote `conflict_detect.py` and `evaluate.py`, produced the model outputs above, and drafted this report and the README.
