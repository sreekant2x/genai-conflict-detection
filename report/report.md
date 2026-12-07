---
title: "Assignment 1: Detecting Scientific Conflicts with Prompting"
---

<p class="sub">Engineering with Generative AI, WiSe 2026/27 · Sreekant Saha · Student ID 434096 · 7 December 2026</p>

## 1. Paper pairs: how they were found and why they conflict

I searched for computer-science papers that re-evaluate a published result, as the brief suggests: papers whose title or abstract says "revisited", "still outperform" or "compute-optimal" and that cite the earlier work they challenge. I kept a pair only if both full texts are on arXiv and the disagreement is about a result, not wording. A fourth candidate (Reinhart & Rogoff vs Herndon et al.) was dropped because the second abstract already states the cause, which would make the prompting test trivial.

- **Pair 1, Kaplan et al. 2020 vs Hoffmann et al. 2022 (effect-size disagreement).** Both fit power laws to decide how to split a compute budget. Kaplan finds optimal parameters grow as C^0.73 and data as C^0.27 (Sec. 6.1, Table 6); Hoffmann finds ≈C^0.5 for both (Table 2) and traces the gap to Kaplan's fixed learning-rate schedule and mostly small models (Sec. 2, App. B).
- **Pair 2, He et al. 2017 (NCF) vs Rendle et al. 2020 (contradictory results).** He et al. report that an MLP-learned interaction beats dot-product MF (Sec. 4.2, Fig. 4). Rendle et al. use the same splits and evaluation code and find a tuned dot product beats MLP and NeuMF at every embedding size (Sec. 3.3, Fig. 2, Table 1). They reuse NCF's numbers, so the scores are not disputed and this is not a replication failure; the conclusion flips because of the tuning of the baseline.
- **Pair 3, Kadra et al. 2021 vs Grinsztajn et al. 2022 (definition/scope mismatch).** Kadra: MLPs with a 13-regularizer cocktail beat XGBoost on 40 OpenML datasets (Table 2, Fig. 2b). Grinsztajn: trees beat deep models on 45 curated datasets truncated to 10k rows, with deterministic, too-easy and imbalanced data removed (Sec. 3). Grinsztajn's App. A.5 itself says the dataset collections differ.

Gold labels (`gold_labels/saha-pair{1,2,3}.json`) were written from the full PDFs before any prompt was run.

## 2. Prompting strategies

The same two abstracts, labelled Paper A and Paper B, go into both prompts. Exact rendered prompts are in `prompts/rendered/`.

**S1, zero-shot (direct instruction).** *"You are given the abstracts of two scientific papers that address the same research question. Paper A: "{title}" «abstract» Paper B: "{title}" «abstract». Identify the main scientific claim on which Paper A and Paper B disagree. Return only a JSON object with exactly these keys: conflicting_claim (one sentence), conflict_type (one of contradictory_results, methodological_disagreement, replication_failure, definition_scope_mismatch, effect_size_disagreement, outdated_information), explanation (two to four sentences)."*

**S2, structured comparison + worked example.** Adds (i) a one-line definition of each conflict type, (ii) a two-step procedure: *"Step 1: for each paper note (a) its main finding, (b) data/population/benchmark, (c) method compared, (d) size and direction of the effect; then state whether the findings point in opposite directions, the same direction with different magnitude, or apply to different conditions. Step 2: pick the type that best fits. Prefer definition_scope_mismatch or effect_size_disagreement over contradictory_results when the comparison shows different conditions or the same direction. Say explicitly when the abstracts do not state the cause."*, and (iii) one worked example from another field (a drug lowering blood pressure by 12 vs 3 mmHg in different age groups → effect_size_disagreement). It returns an extra `comparison` field.

## 3. Results

Model: Claude Opus 5.5. Type is an exact match with the gold label; claim and explanation (1 = wrong, 5 = as good as my reference) are my manual scores.

| Pair | Strategy | Gold type | Model type | Type | Claim | Expl. |
|---|---|---|---|---|---|---|
| 1 Kaplan/Hoffmann | S1 zero-shot | effect_size | contradictory_results | ✗ | ✓ | 3 |
| 2 NCF/Rendle | S1 zero-shot | contradictory | replication_failure | ✗ | ✓ | 4 |
| 3 Kadra/Grinsztajn | S1 zero-shot | scope_mismatch | contradictory_results | ✗ | ✓ | 3 |
| 1 Kaplan/Hoffmann | S2 structured | effect_size | effect_size_disagreement | ✓ | ✓ | 3 |
| 2 NCF/Rendle | S2 structured | contradictory | contradictory_results | ✓ | ✓ | 4 |
| 3 Kadra/Grinsztajn | S2 structured | scope_mismatch | definition_scope_mismatch | ✓ | ✓ | 4 |
| **Total** | S1 / S2 | | | **0/3 · 3/3** | **3/3 · 3/3** | **3.33 · 3.67** |

Both strategies found the right point of disagreement every time; the abstracts make the claim easy to see. The difference is in the label. Zero-shot falls back on the most surface-level reading ("they say opposite things" → contradictory; "we revisit the experiments" → replication failure). Forcing a direction-and-conditions comparison before classifying fixed all three labels. Explanation quality barely moved, because both prompts can only explain with what is in the abstracts.

## 4. Failure case: zero-shot on Pair 1

The model labelled Kaplan vs Hoffmann *contradictory_results* and explained the conflict by Hoffmann's remark that the field "scaled models while keeping data constant". Both parts are wrong. The papers agree on the direction (model size should grow with compute) and differ in the exponent (0.73 vs ≈0.5), so it is an effect-size disagreement. And the real cause, given only in Hoffmann's full text (Sec. 2, App. B, Fig. A1), is methodological: Kaplan used one cosine learning-rate schedule for all runs, which overstates the loss of shorter runs, and fitted mostly models under 100M parameters where the compute frontier is curved. **Why it went wrong:** Kaplan's abstract gives no numbers, only "very large models on a relatively modest amount of data", which reads as the opposite of "scale equally". The only causal sentence in either abstract is Hoffmann's comment about industry practice, so the model used it as the explanation. S2 fixed the label but still could not name the cause; it correctly said the abstracts do not state it.

A second, softer error: zero-shot called Pair 2 a *replication_failure*, cued by "we revisit the experiments of the NCF paper". The brief's own example ("Paper B repeats the evaluation using stronger baselines") is close to this pair, so the label is defensible; I keep *contradictory_results* because Rendle never fails to reproduce NCF's numbers.

## 5. Can a conflict be identified from abstracts alone?

Partly. The **what** is visible in the abstracts for all three pairs: each states its headline finding, and the opposing findings are easy to match. The **type** and the **why** are mostly not. What was missing:

- **Numbers.** Kaplan's abstract has no exponents, so "different magnitude" cannot be told apart from "opposite" (Pair 1).
- **Experimental conditions.** Grinsztajn's filters (10k-row truncation, removal of deterministic and too-easy datasets, binarised balanced classes) and Kadra's large, game-like datasets appear only in the methods sections, yet they are the reason the results differ (Pair 3).
- **Baseline tuning and comparison units.** That NCF tuned MF only over the learning rate, and that it compared models at "predictive factors" rather than equal embedding size, is in Rendle's appendix (Pair 2).
- **The papers' own discussion of each other.** Hoffmann Sec. 2 and Grinsztajn App. A.5 explain the conflict directly but never reach the abstract.

So abstracts are enough to find the conflicting claim, but explaining it needs retrieval from methods sections, tables and appendices. That is the gap Assignment 2 (RAG) should close.

## 6. Limitations and AI tools used

**Limitation:** no LLM API key was available while preparing this submission, so the six model answers were written by Claude Opus 5.5 inside a Claude Code session, answering each rendered prompt from the abstract text only. That same session had read the full papers for the gold labels, so the outputs are not fully independent; S2's perfect labels should be read with that in mind. The code calls the Claude API (`--backend anthropic`) when a key is set, and the outputs can be regenerated with the same prompts; a manual mode lets any chat model be used. With three pairs, the numbers above are anecdotes, not statistics.

**AI tools used:** Claude Code (Claude Opus 5.5, Anthropic) was used to locate evidence passages in the full papers, draft the gold-label JSON (checked against the papers), write `conflict_detect.py` and `evaluate.py`, produce the model outputs described above, and draft this report and the README.
