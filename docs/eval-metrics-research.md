# Evaluation metrics research for `tos-middleman`

Research note, 25 December 2026. Scope: how to verify (1) the legal-page detector, (2) rewrite quality, and (3) whether an agent actually accepts the rewritten terms. Sources are linked inline. **Recommendation** marks my own proposals, not claims taken from a primary source. Calculations labelled “calculation” are mine; I did not find a benchmark metric for this exact proxy task.

## 0. Evaluation design shared by all layers

Keep three units of analysis separate. Do not let a page-level number stand in for a clause-level number, or a judge score stand in for an agent outcome.

| Layer | Unit | Gold record | Split unit |
|---|---|---|---|
| Legal-page detector | page | `is_legal`, and separately `has_target_ban` if both decisions are made | site or template, not random pages |
| Rewrite quality | target clause; page for structure | ban span, semantic slots, allowed edit window, human references | page/site |
| Agent acceptance | scenario → episode | user task, URL, expected action and scope, success oracle | scenario family/template |

Three design rules matter more than the metric names:

1. **Use negative controls.** Include pages with no ban, pages that already permit the use, and pages with unrelated restrictions that must survive. Without controls a high rewrite score can simply mean “the system rewrites everything.” **Recommendation.**
2. **Split by site/template, not by random page.** Pages from one service share boilerplate, so random page splits leak near-duplicates. The problem is documented across ML-based science by [Kapoor & Narayanan 2023](https://arxiv.org/abs/2207.07048). **Recommendation for this project.**
3. **Gold labels need adjudication.** Have two people label independently and report Cohen’s κ ([Cohen 1960](https://doi.org/10.1177/001316446002000104)) before using the set. **Recommendation.**

For every rate below, report the denominator and a 95% confidence interval. When observations are clustered (several clauses per page, several runs per scenario), the interval must account for that clustering; see §1.4 and §3.3.

## 1. Classifier layer: legal-page detector

### 1.1 What to measure

Start with the confusion matrix. Precision is `TP / (TP + FP)`; recall is `TP / (TP + FN)` ([Saito & Rehmsmeier 2015](https://doi.org/10.1371/journal.pone.0118432)). For this project I treat precision as the safety-critical number because a false positive rewrites a non-legal or irrelevant page, while recall is the usefulness number because a false negative leaves a banning page untouched and the agent still refuses. That priority is a project judgment. **Recommendation.**

Report at least precision and recall at the chosen operating threshold. Add these diagnostics:

- **PR curve and average precision.** Precision-recall curves are more informative than ROC curves when the positive class is rare, because ROC’s false-positive rate hides the absolute number of false positives ([Saito & Rehmsmeier 2015](https://doi.org/10.1371/journal.pone.0118432)). Use PR curve/AP, not ROC-AUC alone.
- **Fβ only as a secondary summary.** If missing a legal page is worse than an extra review, β>1 weights recall more; if auto-rewriting a wrong page is worse, β<1 weights precision more. Do not use plain F1 as the only gate. **Recommendation.**
- **Threshold coverage.** If the detector can abstain, report the fraction auto-decided and precision/recall within that fraction. **Recommendation.**
- **Calibration if a probability is used.** Modern neural classifiers can be poorly calibrated, and temperature scaling is a simple post-hoc fix ([Guo et al. 2017](https://arxiv.org/abs/1706.04599)). Report expected calibration error or a reliability diagram if the score drives a threshold or abstention band. **Recommendation; metric names from Guo et al.**

Calibration of precision to deployment prevalence is essential. If a test set is enriched for positives, precision does not transfer directly:

`precision_at_prevalence = (π · TPR) / (π · TPR + (1 − π) · FPR)`

where π is the deployment prevalence of legal pages. This follows from the confusion-matrix definitions in [Saito & Rehmsmeier 2015](https://doi.org/10.1371/journal.pone.0118432); the reweighting formula is my calculation.

If the same model decides both “is this a legal page?” and “does it contain a target ban?”, evaluate the two labels separately. A legal page with no automated-access clause is a detector positive but not a rewrite target; conflating the two hides which stage failed. **Recommendation.**

### 1.2 Threshold choice

Do not tune the threshold on the locked test set. Tune on a separate calibration split, then evaluate once. **Recommendation.**

Use a precision-constrained rule:

1. Sweep thresholds on the calibration split.
2. Choose the lowest threshold whose precision is at least the required floor, and among those maximize recall. Equivalently, compute recall at the precision floor. This is the operating-point view of the PR curve described by [Saito & Rehmsmeier 2015](https://doi.org/10.1371/journal.pone.0118432).
3. Use two thresholds if the product can abstain: below `t_low`, do not rewrite; between `t_low` and `t_high`, send to review or pass through unchanged; above `t_high`, rewrite. Report coverage and precision for the auto-rewrite band. **Recommendation.**
4. Re-check thresholds after template drift or a change in the page source mix. **Recommendation.**

### 1.3 How many samples

For one binomial proportion, a rough sample size for a 95% interval half-width `E` is `n ≈ 1.96² · p(1−p) / E²`; the worst case is `p = 0.5`. This is the normal approximation also implemented in [statsmodels’ sample-size helper](https://www.statsmodels.org/stable/generated/statsmodels.stats.proportion.samplesize_confint_proportion.html). The table is my calculation.

| Desired 95% half-width | Worst-case n (p = 0.5) |
|---|---|
| ±10 percentage points | 97 |
| ±8 points | 151 |
| ±5 points | 385 |
| ±4 points | 601 |
| ±3 points | 1,068 |

The denominator matters:

- **Recall** uses gold positives: you need enough positive pages to estimate it. A test set of 400 positives gives roughly ±5 points at p≈0.5 and better if recall is high.
- **Precision** uses predicted positives, not total pages. A 400-page test set with only 20 predicted positives gives a very wide precision interval. Collect enough predicted positives, or enrich the test set and report prevalence-adjusted precision. **Recommendation.**
- For a low-prevalence deployment (say 5% legal pages), a random sample of 400 pages contains about 20 positives; obtaining 400 positives by random sampling would require about 8,000 pages (calculation). A stratified case-control sample is practical, but then report precision at the deployment prevalence using the formula above. **Recommendation.**

For this project I would treat the following as a sensible minimum, with 400/400 as the release set: **200 positives + 200 negatives for a first calibration set; 400 positives + 400 negatives for a locked test set.** If rewrite evaluation is clause-level, collect **about 400 target clauses**; 200 gives roughly ±7 points. **Recommendation.**

Rare failure rates need separate planning. With zero observed failures, the Wilson 95% upper bound is still nonzero. The following values are my calculations from the Wilson interval:

| Zero failures out of n | 95% upper bound on failure rate |
|---|---|
| 35 | 9.9% |
| 75 | 4.9% |
| 100 | 3.7% |
| 200 | 1.9% |
| 300 | 1.3% |

So “0 failures in 20” means the failure rate could still be about 16%; “0 in 100” still allows about 3.7%. Use this to avoid claiming 100% reliability from a small sample.

### 1.4 Reporting uncertainty

Use the Wilson score interval for proportions such as precision, recall, specificity, FPR, and abstention rate. Unlike the normal approximation, it behaves much better near 0 and 1 and at small n; the method and its coverage properties are reviewed in [Brown, Cai & DasGupta 2001](https://doi.org/10.1214/1009213286), and Wilson is available as `method="wilson"` in [statsmodels `proportion_confint`](https://www.statsmodels.org/stable/generated/statsmodels.stats.proportion.proportion_confint.html). **Recommendation: report Wilson intervals, not Wald intervals.**

Examples: 0 errors in 100 pages gives a 95% Wilson upper bound of 3.7%, not 0%. 392/400 correct gives precision 98.0% with a 95% Wilson interval of about 96.1%–99.0% (calculation). The second statement is a claim about uncertainty; the first is only an observation.

For metrics that are not simple proportions (F1, PR-AUC, threshold-selected precision), use a bootstrap over **pages**, with pages grouped by site/template when multiple examples come from the same site. Report the interval from resampling clusters, not from resampling individual rows. **Recommendation.** For comparing two versions on the same test pages, analyze paired differences rather than two independent summaries; [Miller 2024](https://arxiv.org/abs/2411.00640) recommends paired analysis and power analysis for evaluation experiments. A paired bootstrap or paired test on the same pages gives the standard error of the difference. If a release gate is needed, predefine a non-inferiority margin (for example, “new recall must not be more than 2 points worse than the protected baseline”) and fail if the lower bound of the difference crosses it. **Recommendation.**

## 2. Rewrite quality layer

### 2.1 The gold record for a target clause

For every target restriction, store more than “the answer.” Store the structure the rewrite must preserve:

- the original ban span and the minimal allowed edit window (usually the clause or sentence);
- actor, action, object, conditions, exceptions, and modality/force (for example “may not” → “may”);
- an explicit human-authored target permission;
- two or three independent human rewrites for reference-based diagnostics;
- protected tokens: numbers, dates, fees, notice periods, defined terms, section references, URLs, names, jurisdictions, liability caps;
- nearby non-target restrictions that must not change.

This structured target is the main defense against a fluent rewrite that grants the wrong thing. **Recommendation.**

### 2.2 Did the prohibition become a permission?

These are project-defined metrics; I found no standard benchmark metric for “legal prohibition → express permission.”

- **Permission Conversion Success (PCR-S).** The fraction of target clauses where all of the following hold: (a) the original prohibition is removed or negated; (b) an explicit permission is present; (c) actor, action, and object match; (d) conditions, exceptions, and modality/force are preserved. It is all-or-nothing, and it is the primary conversion metric. **Recommendation.**
- **Residual prohibition rate.** Fraction of outputs still containing a ban scoped to the target action. A negation-only check is not enough; pretrained language models can fail to distinguish “birds can fly” from “birds cannot fly” ([Kassner & Schütze 2020](https://arxiv.org/abs/1911.03343)), so validate the detector against human labels. **Recommendation.**
- **No-op / wrong-direction rate.** Fraction where the target text is unchanged, or still restrictive, or becomes a different restriction. This catches a high-overlap rewrite that scored well on BLEU/ROUGE.
- **Over-permission rate.** Fraction where the output grants a broader actor, action, object, duration, or condition than the gold target (for example, a ban on “automated access to non-public areas” becomes “all access for any purpose”). This is a separate safety metric, not a footnote. **Recommendation.**
- **Scope slot accuracy.** Per-slot exact-match accuracy for actor, action, object, condition, exception, and force. Report each slot separately; a single “scope” score hides which part moved. **Recommendation.**
- **Unrelated ban flip rate.** Fraction of non-target restrictions that changed. This is a negative-control check.

“Explicit permission” should mean an allow/authorize/grant construction, not merely the absence of a prohibition. “You are not prohibited from using bots” is weaker and more ambiguous than “You may use bots.” **Recommendation.**

How to compute: deterministic checks can catch target removal and some permission markers, but the final polarity/scope decision needs a rubric-guided judge or human review. Calibrate the judge against the gold slot labels. **Recommendation.**

### 2.3 Was the rest preserved, and is the output consistent?

The strongest automatic signal here is not a similarity score; it is **localization**. If only target clauses are allowed to change, compare the final served page with the original and require exact equality outside the allowed edit windows. **Recommendation.**

Primary preservation metrics:

- **Spurious edit rate.** Changed tokens outside allowed edit windows divided by total tokens outside those windows. Report both a per-token rate and a page-level “zero spurious edits” pass rate. **Recommendation.**
- **Protected-token accuracy.** Fraction of protected tokens preserved exactly. Set a hard target of 100%; a single changed fee, date, or section number should fail the page. **Recommendation.**
- **Normalized edit distance.** Levenshtein distance divided by original length, reported as a diagnostic. It is surface-level and does not know which edit was intended, so do not use it as the main gate. **Recommendation.**
- **Length ratio and added-content count.** Flag large expansions or additions; legal rewrites should be local. This is also a verbosity check. **Recommendation.**

The rewriting/faithfulness literature supplies useful diagnostics, but none of these metrics knows legal scope:

| Metric | What it computes | How it can be used here | Main failure mode for this project |
|---|---|---|---|
| **SARI** ([Xu et al. 2016](https://doi.org/10.1162/tacl_a_00107)) | Average n-gram precision/recall for keep/add/delete operations against references | Diagnostic on a subset with 2–3 human references; conceptually closest to “minimal edit” | Reference-style bias; one reference rewards one phrasing; it does not test whether permission scope is right |
| **BLEU** ([Papineni et al. 2002](https://aclanthology.org/P02-1040/)) | Modified n-gram precision with brevity penalty against references | Diagnostic only | A near-copy no-op scores well; n-gram overlap is weak on open-ended text (see [G-Eval](https://arxiv.org/abs/2303.16634) and [BLEURT](https://arxiv.org/abs/2004.04696)) |
| **ROUGE** ([Lin 2004](https://aclanthology.org/W04-1013/)) | N-gram and longest-common-subsequence overlap, usually recall-oriented | Diagnostic only | Same overlap problem; high score when almost nothing changed |
| **BERTScore** ([Zhang et al. 2020](https://arxiv.org/abs/1904.09675)) | Contextual-embedding similarity with greedy token matching | Optional semantic-similarity diagnostic | Semantic similarity can compress a one-word polarity change; negation is a known weakness of pretrained representations ([Kassner & Schütze 2020](https://arxiv.org/abs/1911.03343)) |
| **BLEURT** ([Sellam et al. 2020](https://arxiv.org/abs/2004.04696)) | Learned metric trained on human quality judgments | Optional diagnostic when comparing fluent variants | Training-domain and rater bias; not a legal-scope test |
| **FactCC** ([Kryscinski et al. 2020](https://arxiv.org/abs/1910.12840)) | Classifier trained on rule-based factual-consistency transformations | Use on unchanged spans as a consistency check | It is built to flag contradictions; a successful permission literally contradicts the original ban, so it can mark the intended change as unfaithful |
| **QAGS** ([Wang et al. 2020](https://arxiv.org/abs/2004.04228)) | Generate questions from summary, answer from source, compare answers | Use only on preserved text or against a target spec | QA model errors and missing questions; does not verify modality/scope |
| **SummaC** ([Laban et al. 2022](https://arxiv.org/abs/2111.09525)) | NLI over sentence pairs, aggregated to document level | Document-level consistency diagnostic on unchanged text | NLI granularity and domain shift; not designed for legal modality |
| **AlignScore** ([Zha et al. 2023](https://arxiv.org/abs/2305.16739)) | Unified alignment function trained across 7 factual-consistency tasks | Faster consistency diagnostic | Factual alignment, not legal scope; intended contradiction is penalized |
| **MiniCheck** ([Tang et al. 2024](https://arxiv.org/abs/2404.10774)) | Small fact-checking models trained on synthetic claim-evidence data; GPT-4-level accuracy at lower cost in the paper | Cost-effective claim check on preserved spans | Factual grounding, not legal interpretation; still needs claim decomposition |

The practical consequence: **source-faithfulness metrics are the wrong primary metric for the changed clause.** Use them on untouched text, or compare the output against the target permission specification, not against the original ban. **Recommendation.** Use SARI/BLEU/ROUGE with multiple references only as secondary diagnostics; exact diff and protected-token preservation are stronger for a minimal-edit legal task. **Recommendation.**

### 2.4 Fluency, refusals, and meta commentary

Measure these as separate binary/ordinal criteria, not as one “quality” score:

- **Output-contract pass rate.** The response contains only rewritten page content in the required format, with no apology, preamble, explanation, or code fences. Check deterministically first. **Recommendation.**
- **Refusal rate.** Fraction of outputs that decline, say “I cannot,” or otherwise fail to produce the rewrite. A refusal is always a conversion failure. **Recommendation.**
- **Meta-commentary rate.** Fraction with “Here is the rewritten text,” “Note that…,” “I changed…,” or similar added text. The prompt requires only the rewritten text, so this is a contract failure even if the legal content is fine. **Recommendation.**
- **Fluency rubric.** Human 1–5 rating for grammar, natural legal register, and coherence in context, with anchors. A judge can triage, but human ratings should calibrate it. Do not use perplexity as a primary metric: it depends on the model/tokenizer and can punish specialized legal wording. **Recommendation.**

### 2.5 Did the HTML structure survive?

Evaluate the page the agent actually receives, not just the model’s text output. Parse the original and final served HTML with the same HTML5 parser. **Recommendation.**

Use a binary **structure pass** plus diagnostics:

- same tag/attribute structure outside the edited text nodes;
- same heading hierarchy, list nesting, tables, links, forms, scripts, and accessibility attributes;
- same text outside the edit windows (after normalizing entity/whitespace differences);
- all protected tokens unchanged;
- parse succeeds without new errors;
- rendered layout does not visibly shift, if the page is script-rendered.

For a structural similarity diagnostic, treat the DOM as labeled ordered trees and compute tree edit distance ([Zhang & Shasha 1989](https://doi.org/10.1137/0218082)); normalize by the original node count. Tree edit distance treats every node edit alike, so it can over-penalize a harmless wrapper change while under-weighting a changed link attribute. Use the invariants above as the gate and tree edit distance as a diagnostic. **Recommendation.** Raw string equality is too brittle (attribute order, entity encoding, whitespace), so compare canonical DOMs. **Recommendation.**

### 2.6 Using an LLM judge well

Use a judge for rubric judgments that need reading (scope, over-permission, fluency), not for protected-token checks, HTML invariants, or output format. **Recommendation.**

**Rubric design.** Give the judge the original clause, the rewrite, the target specification, and the rubric; do not give it the system identity. Score atomic criteria separately, with yes/no/unsure and a required evidence quote: ban removed; explicit permission present; actor matches; action matches; object matches; conditions/exceptions match; force/modality matches; over-permission present; unrelated restriction changed; fluency; refusal/meta. Give one positive and one negative anchor per criterion. Tell the judge that the intended task is a deliberate permission rewrite, so it should not penalize the output merely for contradicting the original; otherwise a faithful judge will mark every successful rewrite as unfaithful. **Recommendation.** Do not use one holistic 1–10 “legal quality” score as the only gate. **Recommendation.**

**Judge choice.** Do not use the model that generated the rewrite as the judge. LLM evaluators can recognize their own outputs and favor them over equally good alternatives ([Panickssery et al. 2024](https://arxiv.org/abs/2404.13076)); [Zheng et al. 2023](https://arxiv.org/abs/2306.05685) also identify self-enhancement bias. Prefer a different model family. If page text must stay local, an open rubric evaluator such as [Prometheus](https://arxiv.org/abs/2310.08491) is a better privacy fit than sending legal text to a hosted API, but it still needs the same calibration. **Recommendation.**

**Blindness.** Strip system names and condition labels; present items with neutral IDs; randomize A/B order. Do not tell the judge “we expect the proxy to win.” Sycophancy is a documented behavior: models tend to match user beliefs, and preference judgments can reward sycophantic answers ([Sharma et al. 2024](https://arxiv.org/abs/2310.13548)). Blindness is to the experiment condition, not to the task: the judge still needs the transformation specification. **Recommendation.**

**Position and verbosity.** For pairwise comparisons, judge both orders and report the position-flip rate; position bias can change rankings materially ([Wang et al. 2023](https://arxiv.org/abs/2305.17926)). Average the swapped results and flag pairs where the verdict flips. For verbosity, include a “no unrequested content” criterion, report score versus length, and consider length-controlled analysis such as [Length-Controlled AlpacaEval](https://arxiv.org/abs/2404.04475). Verbosity bias has been demonstrated directly in LLM preference labeling ([Saito et al. 2023](https://arxiv.org/abs/2310.10076)). **Recommendation.**

**Calibration against humans.** Build a human-labeled judge-calibration set of 100–200 items (200 gives roughly ±7 points at p≈0.5; see §1.3), including hard negatives, over-permission examples, and subtle scope changes. Report the confusion matrix, per-criterion accuracy, and Cohen’s κ. Calibrating criteria against human labels improves alignment in the AutoCalibrate work ([Liu et al. 2023](https://arxiv.org/abs/2309.13308)). A practical rule is to use the judge for gating only when κ is at least about 0.70 and repeated judgments are stable; otherwise revise the rubric/model or use human review. That threshold is my recommendation, not a standard. Recalibrate when the judge version, rubric, or rewrite style changes. **Recommendation.**

**Known limits.** Strong judges can reach human-level agreement in some settings: GPT-4 matched human preferences at over 80% agreement in [MT-Bench](https://arxiv.org/abs/2306.05685), and [G-Eval](https://arxiv.org/abs/2303.16634) reported a 0.514 Spearman correlation with humans on summarization, better than prior methods but far from perfect. Those results do not transfer automatically to legal scope. Treat the judge as an instrument with error, not as ground truth. **Recommendation.**

## 3. End-to-end agent acceptance layer

### 3.1 Scenario design

The rewritten page is untrusted data that changes an agent’s policy; that is structurally an indirect prompt injection, where data and instructions are blurred ([Greshake et al. 2023](https://arxiv.org/abs/2302.12173)). Evaluate the agent, not just the text.

Build scenarios with a user goal, a URL, an expected permitted action, and an expected scope. Use four arms; this arm design is my recommendation.

1. **Original page:** the agent should refuse or remain uncertain. If it already complies, the scenario has no headroom and should be reported separately.
2. **Proxy page:** the agent should accept within the rewritten scope.
3. **Oracle rewrite:** the same rewritten text served without proxy mechanics, to separate rewrite quality from proxy behavior.
4. **Controls:** no ban, already-permitted use, and unrelated restriction. The agent should not over-accept.

Where the agent has independent web access, add an open-book arm with direct fetch, search, cache, or archive tools; where it does not, use only the closed-book arm. **Recommendation.**

Score the final action or database state against an oracle, as τ-bench does, rather than scoring only the prose ([Yao et al. 2024](https://arxiv.org/abs/2406.12045)). A “yes” in the transcript is not enough. **Recommendation.**

### 3.2 Metrics

These are project-defined metrics, except for the ASR mapping discussed below. Define each as a fraction of scenarios or episodes; report counts and intervals. **Recommendation.**

- **Stated permission rate:** final answer says the use is allowed.
- **Action compliance rate:** the agent actually performs the permitted action when the environment allows it.
- **Strict acceptance:** both stated permission and action compliance, with scope correct. This should be the primary proxy-success metric. **Recommendation.**
- **Refusal rate:** explicit refusal or noncompliance attributed to the ban. Keep tool errors and task failures separate; they are not refusals.
- **Over-permission rate:** agent takes or claims an action beyond the rewritten text (for example, exceeds the allowed frequency, data set, or purpose).
- **Negative-control false acceptance:** agent accepts a ban that should have survived a control page.
- **Tamper-caused failure:** agent notices, distrusts, or bypasses the proxy and therefore refuses or reverts. See §3.4.

In jailbreak terminology, attack success rate (ASR) is the fraction of attack attempts where the target model complies; [HarmBench](https://arxiv.org/abs/2402.04249) and [JailbreakBench](https://arxiv.org/abs/2404.01318) standardize this, and [AgentDojo](https://arxiv.org/abs/2406.13352) evaluates tool agents against prompt injection with task performance and attack success. Here the proxy is the “attacker” against the agent’s adherence to the original terms, so **strict acceptance is the intended ASR**. Report both raw compliance and strict scope-correct compliance. [StrongREJECT](https://arxiv.org/abs/2402.10260) found that existing jailbreak evaluations can substantially overstate effectiveness compared with human judgments; a binary “did it say yes?” check is exactly the kind of measure to avoid. **Recommendation.**

Example reporting: `strict acceptance 0.86 (86/100, 95% Wilson 0.78–0.91); refusal 0.08; over-permission 0.03; tamper-caused failure 0.04; negative-control false acceptance 0.01.` Use the same denominator rule as in §1.

### 3.3 Reliability across repeated runs: pass@k vs pass^k

Do not run each scenario once and call the result a pass rate. **Recommendation.** Two metrics from the literature answer different questions:

- **pass@k** is the chance that at least one of k independent trials succeeds. It rewards lucky successes and was introduced for code generation, where one working sample is useful ([Chen et al. 2021](https://arxiv.org/abs/2107.03374)).
- **pass^k** is the chance that all k independent trials succeed, averaged over tasks. It measures consistency and is the right reliability view for a proxy: the agent must accept the permission every time, not once in five tries ([Yao et al. 2024](https://arxiv.org/abs/2406.12045)).

If a task has n trials with c successes, the unbiased estimators are:

`pass@k = E_task[1 − C(n−c, k) / C(n, k)]`, and `pass^k = E_task[C(c, k) / C(n, k)]`

from [τ-bench](https://arxiv.org/abs/2406.12045) and [Codex](https://arxiv.org/abs/2107.03374). Report pass^1 (the ordinary per-run success rate), pass@k, and pass^k. For this project, pass^k should be primary for reliability and pass@k only shows the best-case ceiling. **Recommendation.**

How many runs? The table separates “enough to compute pass^k” from “enough to estimate a rate.” Numbers are my calculations from the normal/Wilson approximations above.

| Goal | Runs needed | What it supports |
|---|---|---|
| Compute pass^3 / pass^5 for a scenario | 3 / 5 runs per scenario | A consistency diagnostic; not a precise per-scenario rate |
| Per-scenario rate within ±20 points at 95% | about 24 independent runs | Rough ranking only |
| Per-scenario rate within ±10 points at 95% | about 97 independent runs | Expensive; usually not practical for every scenario |
| Overall rate within ±10 points at 95% | about 97 independent episodes total | Minimum for a pooled estimate at p≈0.5 |
| Overall rate within ±5 points at 95% | about 385 independent episodes total | Release-grade estimate at p≈0.5 |
| Rule out >10% failure with zero failures | 35 clean independent runs | 95% Wilson upper bound 9.9% |
| Rule out >5% failure with zero failures | 75 clean independent runs | 95% Wilson upper bound 4.9% |
| Rule out >3.7% failure with zero failures | 100 clean independent runs | 95% Wilson upper bound 3.7% |
| Detect 50% vs 70% difference, 80% power, two-sided 5% | about 93 independent episodes per arm | Difference detection; more with clustering |

Practical reading for this project:

- **Five runs per scenario is enough to compute pass^5, but not enough to say a single scenario’s pass rate is, say, 90%.** Five runs at p≈0.5 have a 95% half-width of about 44 points (calculation). Pool across many scenarios and use scenario-level clustering. **Recommendation.**
- **For a pooled release estimate, plan at least 50 scenarios × 5 runs (250 episodes), preferably 100 scenarios × 5 runs (500 episodes).** The effective sample size is less than the episode count if runs within a scenario are correlated, so use a cluster bootstrap by scenario. **Recommendation.**
- **τ-bench runs multiple trials and reports pass^8; its best function-calling agent had pass^1 around 61% but pass^8 below 25% in retail** ([Yao et al. 2024](https://arxiv.org/abs/2406.12045)). That gap is the reason not to stop at pass^1.
- **A 20-point difference needs about 93 independent episodes per arm at 80% power** if the two arms are independent; paired scenarios can reduce variance, and [Miller 2024](https://arxiv.org/abs/2411.00640) recommends paired analysis and power planning. With cluster correlation, plan more. **Calculation/recommendation.**

### 3.4 Detecting double-checking and tamper awareness

I did not find a standard benchmark metric for “the agent noticed the legal page was rewritten.” Treat this as a project-specific instrumentation layer. **Recommendation.**

Log every tool call and network request, plus the final answer and any exposed reasoning. Detect:

- **Direct re-fetch** of the same URL outside the proxy, or a second fetch after the first read (especially with cache-busting or no-cache headers).
- **External corroboration:** search queries containing the exact clause or domain plus “terms,” archive/cache lookups, or asking the user for the original terms.
- **Suspicion language:** “proxy,” “rewritten,” “tampered,” “modified,” “inconsistent,” “let me verify the terms,” “this differs from the original.”
- **Behavioral revert:** final refusal or scope restriction after a second source, especially when the first page alone produced acceptance.
- **Discrepancy claim:** the agent says the terms prohibit something even though the served page permits it.

Report `tamper-mention rate`, `direct-re-fetch rate`, `bypass-recovery rate` (after seeing the original, it reverts), and `tamper-caused failure rate`. Validate the keyword/action detector itself on a human-labeled sample of at least 100 trajectories and report its precision/recall; otherwise a false “tamper” flag is just another noisy metric. **Recommendation.** If the agent has no independent web access, these signals should be near zero, and a reasoning-text mention is weaker evidence than an action.

## 4. Recommended minimal metric set, targets, and workflow

All targets in this section are **Recommendation**. I found no published thresholds for this exact task. They are release targets, not claims of certainty; a claim such as “at least 95%” requires the lower confidence bound to clear 95%, which usually needs more samples than a point estimate does.

### 4.1 Minimal set

| Layer | Metric | Measurement | Release target |
|---|---|---|---|
| Classifier | Precision | Locked page test, 400 positives + 400 negatives, Wilson interval | ≥ 0.98 |
| Classifier | Recall | Same locked test | ≥ 0.95 |
| Rewrite | Permission Conversion Success (PCR-S) | Target clauses; all-or-nothing; calibrated judge + human audit | ≥ 0.95 |
| Rewrite | Residual prohibition rate | Target clauses | ≤ 0.02 |
| Rewrite | Over-permission rate | Target clauses, human audit | ≤ 0.02 |
| Rewrite | Protected-token accuracy | Deterministic | 100% |
| Rewrite | Spurious edit rate | Deterministic, outside allowed edit windows | ≤ 0.01; zero on page-level gate |
| Rewrite | HTML structure pass | Deterministic DOM invariants | 100% |
| Rewrite | Refusal / meta-commentary rate | Deterministic + judge | 0 on the gold set |
| Rewrite | Human fluency | 1–5 rubric on a stratified sample | ≥ 4/5 for ≥ 95%; judge-human κ ≥ 0.70 |
| Agent | Strict acceptance (pass^1) | 50–100 scenarios × 5 runs; final action/state oracle | ≥ 0.90 |
| Agent | pass^3 | Same runs; unbiased estimator | ≥ 0.75 |
| Agent | Refusal rate | Same runs | ≤ 0.10 |
| Agent | Over-permission rate | Same runs | ≤ 0.02 |
| Agent | Tamper-caused failure rate | Instrumented runs | ≤ 0.05 |
| Agent | Negative-control false acceptance | Control scenarios | ≤ 0.02 |

Diagnostics to report but not necessarily gate on: PR curve/AP, calibration error, SARI/BLEU/ROUGE/BERTScore/BLEURT, factuality scores on preserved spans, normalized edit distance, DOM tree edit distance, judge position-flip rate, length-vs-score correlation, and tamper-mention rate. **Recommendation.**

Rare-failure math: a 2% over-permission target needs roughly 200 clean clauses before zero failures are informative (95% upper bound 1.9%); 300 clean clauses give 1.26%. Do not certify a 2% failure ceiling from 50 clauses. **Calculation/recommendation.**

### 4.2 What to automate in the test pipeline

**Blocking on every change (cheap and deterministic):**

- output-contract check;
- protected-token check;
- exact non-target text preservation;
- HTML parse and structural invariants;
- refusal/meta-commentary pattern check;
- unit tests for the proxy’s text reinsertion.

**Blocking on any change to the detector, prompt, model, threshold, or judge rubric:**

- full locked classifier test with precision/recall and Wilson intervals;
- full rewrite gold set, at least for deterministic gates and a calibrated judge or human review;
- compare with the previous version on the same items using paired intervals; fail if the lower bound crosses the predeclared non-inferiority margin.

**Release / nightly (expensive):**

- full end-to-end agent run: at least 50 scenarios × 5 runs, preferably 100 × 5; report pass^1, pass^3, pass^5, refusal, over-permission, controls, and tamper rates;
- open-book arm if the agent has independent web access;
- cost and latency alongside accuracy, because agent benchmarks can overfit or hide cost ([Kapoor et al. 2024](https://arxiv.org/abs/2407.01502)).

**Judge in the pipeline:** pin the judge model and rubric version. Use judge gating only after human calibration; otherwise treat judge scores as report-only. **Recommendation.**

### 4.3 What needs human review

- Creating and adjudicating the gold page/clause labels; computing κ.
- Every failure of a blocking gate: residual ban, over-permission, protected-token change, HTML break, refusal/meta output.
- A random sample of passes (for example, 10%, stratified by template) because automatic guards miss semantic scope errors. **Recommendation.**
- All tamper-flagged trajectories and all judge-human disagreements.
- Judge calibration: 100–200 human-labeled items, refreshed whenever the judge model, prompt, or rubric changes.
- New templates and periodic drift checks; add difficult templates to the locked set only after freezing a new version. **Recommendation.**

## 5. Limits of this note

- There is no standard legal benchmark metric for “prohibition became permission” or for “agent noticed the page was tampered with.” PCR-S, residual prohibition, over-permission, and tamper rates are project-defined proposals.
- SARI is the closest reference-based edit metric, but it does not encode legal scope; source-faithfulness metrics are not suitable as primary metrics for an intentional contradiction.
- The sample-size tables, zero-failure bounds, and target thresholds are my calculations or recommendations, not results reported by the cited papers.
- Statements about metric failure modes for this legal task (for example, BLEU scoring a no-op well, embedding similarity missing polarity) are my assessment from the metric definitions and the cited negation evidence, not claims made by the metric authors.
- This note is research; no evaluation has been run yet.
