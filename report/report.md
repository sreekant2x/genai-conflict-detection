---
title: "Assignment 1: Detecting Scientific Conflicts with Prompting"
---

<p class="sub">Engineering with Generative AI, WiSe 2026/27 · Sreekant Saha · Student ID 434096 · 7 December 2026</p>

## 1. The three pairs

The first pair I had in mind, Reinhart & Rogoff (2010) vs Herndon et al. (2014), got dropped. Herndon's abstract already says what went wrong (the spreadsheet error, the excluded years), so a model would only have to copy it out. I wanted pairs where the cause is buried in the paper. So I looked for papers that re-run someone else's benchmark: titles with "revisited", "still outperform" or "compute-optimal" that cite the paper they push back on. All three ended up in machine learning, where that kind of paper is common. Assignment 2 needs the full PDFs, so every paper also had to be on arXiv.

- **Pair 1: Kaplan et al. 2020 vs Hoffmann et al. 2022 (methodological).** Both ask how to split a compute budget between parameters and data. Kaplan gets parameters ∝ C^0.73 and data ∝ C^0.27 (Sec. 6.1, Eq. 6.1). Hoffmann gets about C^0.5 for both with three separate fitting methods (Table 2). The practical advice is opposite, and Hoffmann traces it to Kaplan's setup: a fixed token count and a learning-rate schedule not matched to each run's length (Sec. 2). My proposal called this an effect-size disagreement. I relabelled it once I saw that Hoffmann et al. name the cause themselves.
- **Pair 2: He et al. 2017 (NCF) vs Rendle et al. 2020 (methodological).** He et al. find NeuMF beats MF baselines by 4.5 to 4.9% (Sec. 4.2, Figs. 4-5). Rendle et al. tune a dot-product MF properly and beat both MLP and NeuMF on every metric (Sec. 3.3, Fig. 2; Table 1: MovieLens HR@10 0.7294 vs 0.7093). Rendle et al. take NeuMF's published numbers as given, so nothing failed to replicate. What changed is how carefully the MF baseline was tuned.
- **Pair 3: Kadra et al. 2021 vs Grinsztajn et al. 2022 (scope mismatch).** Kadra's MLPs with a 13-regularizer cocktail beat XGBoost on 40 OpenML datasets (Table 2, Fig. 2b). Grinsztajn's trees beat deep models on 45 datasets cut to 10k training rows, with deterministic, too-easy and imbalanced data removed (Sec. 3). Grinsztajn admits in App. A.5 that the two dataset collections are "quite different".

I wrote the gold labels (`gold_labels/saha-pair{1,2,3}.json`) from the full PDFs before running any prompt. After the run I checked every cited section against the PDFs and changed Pairs 1 and 2 to *methodological_disagreement*. The model outputs were not changed, and the scores below use the revised labels.

## 2. Prompts

Both prompts get exactly the same two abstracts, marked Paper A and Paper B. The rendered versions are in `prompts/rendered/`.

**S1, zero-shot.** *"You are given the abstracts of two scientific papers that address the same research question. Paper A: "{title}" «abstract» Paper B: "{title}" «abstract». Identify the main scientific claim on which Paper A and Paper B disagree. Return only a JSON object with exactly these keys: conflicting_claim (one sentence), conflict_type (one of contradictory_results, methodological_disagreement, replication_failure, definition_scope_mismatch, effect_size_disagreement, outdated_information), explanation (two to four sentences)."*

**S2, structured comparison with a worked example.** Same input, plus a one-line definition of each type and two steps: *"Step 1: for each paper note (a) its main finding, (b) data/population/benchmark, (c) method compared, (d) size and direction of the effect; then state whether the findings point in opposite directions, the same direction with different magnitude, or apply to different conditions. Step 2: pick the type that best fits. Prefer definition_scope_mismatch or effect_size_disagreement over contradictory_results when the comparison shows different conditions or the same direction. Say explicitly when the abstracts do not state the cause."* The worked example is deliberately from medicine (a drug lowering blood pressure by 12 mmHg in 40 to 60-year-olds and 3 mmHg in over-75s, labelled effect_size_disagreement), so it can't leak an answer. S2 also returns a `comparison` field.

## 3. Results

Model: Claude Opus 5.5 (see section 6 for how). "Type" is an exact match with my gold label. "Claim" and "Expl." (1 = wrong, 5 = as good as mine) are my own judgement.

| Pair | Strategy | Gold type | Model type | Type | Claim | Expl. |
|---|---|---|---|---|---|---|
| 1 Kaplan/Hoffmann | S1 zero-shot | methodological | contradictory_results | ✗ | ✓ | 3 |
| 2 NCF/Rendle | S1 zero-shot | methodological | replication_failure | ✗ | ✓ | 3 |
| 3 Kadra/Grinsztajn | S1 zero-shot | scope_mismatch | contradictory_results | ✗ | ✓ | 3 |
| 1 Kaplan/Hoffmann | S2 structured | methodological | effect_size_disagreement | ✗ | ✓ | 2 |
| 2 NCF/Rendle | S2 structured | methodological | contradictory_results | ✗ | ✓ | 4 |
| 3 Kadra/Grinsztajn | S2 structured | scope_mismatch | definition_scope_mismatch | ✓ | ✓ | 4 |
| **Total** | S1 / S2 | | | **0/3 · 1/3** | **3/3 · 3/3** | **3.00 · 3.33** |

The claim was never the hard part. Every abstract states its headline result, so both prompts found the disagreement all six times. The labels were the problem: 1 correct out of 6. Zero-shot went with the surface reading each time, so opposite-sounding papers became "contradictory" and Rendle's "we revisit the experiments" became "replication failure". S2 fixed the scope case (Pair 3) but no run ever chose *methodological_disagreement*, which is the gold type for two of the three pairs. S2's explanations were a bit better (3.33 vs 3.00), mostly on Pairs 2 and 3, and worse on Pair 1.

## 4. Where it went wrong

**S2 on Pair 2: the cause was in the abstract, and the model still mislabelled it.** Rendle's abstract says "with a proper hyperparameter selection, a simple dot product substantially outperforms" the MLP. The S2 output even names that as the cause in its explanation, then labels the pair *contradictory_results*. I think my prompt caused this. Step 1 only lets the model say the findings are "opposite", "same direction, different magnitude" or "different conditions". None of those options means "the methods differ", so a methodological conflict gets pushed into "opposite", which maps to contradictory. The rule to "prefer scope or effect size over contradictory" made it worse on Pair 1, where S2 picked *effect_size_disagreement* because both papers say model size should grow with compute. I haven't changed the prompt, since that would mean tuning it to my own gold labels after seeing the results, but the next version needs a "different method or setup" option in Step 1.

**S1 on Pair 1: wrong cause.** Zero-shot explained the Kaplan/Hoffmann conflict with Hoffmann's remark that the field "scaled models while keeping data constant". That's a comment about industry practice. The real diagnosis is in Hoffmann Sec. 2 and App. B (Fig. A1): one cosine schedule for every run overstates the loss of short runs, and Kaplan fitted mostly models under 100M parameters. Kaplan's abstract has no numbers and Hoffmann's gives no methodological reason, so the only causal-sounding sentence available was the wrong one.

## 5. Are abstracts enough?

For finding the claim, yes. For the type and the reason, mostly no. Here is what I needed from the full papers and the model never saw:

- **The methodological cause.** *methodological_disagreement* is only a safe label if you know which setup choice caused the gap. For Pair 1 that's Kaplan's learning-rate schedule and fixed token count (Hoffmann Sec. 2), which neither abstract mentions. Kaplan's abstract doesn't even give its exponents.
- **Experimental conditions.** Grinsztajn's filters (10k-row cap, no deterministic or too-easy datasets, binarised balanced classes) and Kadra's large game-like datasets are only in the methods sections, and they are why the results differ (Pair 3).
- **Baseline details.** NCF tuned MF only over the learning rate and compared models by "predictive factor" instead of embedding size. Both facts are in Rendle's appendix (Pair 2).
- **What the papers say about each other.** Hoffmann Sec. 2 and Grinsztajn App. A.5 come close to explaining the conflict outright, and neither makes it into the abstract.

For Assignment 2, retrieval has to reach the methods sections and appendices, not just the introduction. I don't yet know whether a retriever will pull up App. A.5 for a query about "tabular benchmark", which is where the most useful sentence in Pair 3 is.

## 6. Limitations and AI tools used

**How the outputs were made.** I had no LLM API key when I prepared this, so the six answers were written by Claude Opus 5.5 inside a Claude Code session, answering each rendered prompt from the abstract text only. The same session had already read the full papers to write the gold labels, so the answers aren't independent of them. If anything that should have pushed the scores up, and the labels still came out 1 of 6 correct. The code calls the Claude API with `--backend anthropic` once a key is set, and a manual mode lets any chat model be plugged in. Three pairs is also far too few for the numbers to mean much.

**AI tools.** Claude Code (Claude Opus 5.5, Anthropic) found evidence passages in the papers, drafted the gold-label JSON (I checked it against the papers), wrote `conflict_detect.py` and `evaluate.py`, produced the model outputs above, and drafted this report and the README.
