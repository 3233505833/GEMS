# GEMS
## 1. Prompts
Here we present the English versions of all prompts employed in our method.   Note: the first time each <></> block appears, its detailed content is shown in detail;   in all subsequent appearances its detailed content is omitted for brevity.

### Feature Reasoning Prompt

Your task is to infer a set of evaluation features based on the user’s search process and their eventual satisfaction level. You will first review some contextual information, then examine the user’s interaction with the retrieval system for one query. Background knowledge: A query process begins when the user submits a query and ends when the user finishes it. A session consists of the user completing a whole search task, often with multiple queries.  

1. Please read the contextual information below and analyze the search relation (RBCVS: Refinement, Broadening, Comparative, Verification, Shift), the search difficulty (LMH: Low, Medium, High), and the search type (NIT: Navigational, Informational, Transactional) as query context.  

<span style="color:#E63946; font-weight:bold">\<CONTEXTUAL INFORMATION OF THE QUERY></span>

#including contextual information in the previous/next query and entire search session.

- This was the {query_order}-th query in the session.  
- In this query, the user submitted: {query_str}.  
- The user made {click_num} clicks.
- The average rank of clicked documents was {avg_click_rank}.  
- The average reading time of clicked documents was {avg_time} seconds.  
- The maximum click depth was {click_depth}.  
- The total dwell time on this query was {query_dwell_time} seconds. 

- The user’s previous query dwell time was  {previous_dwell_time} seconds.
- The user’s next query dwell time was  {next_dwell_time} seconds.
- This {is_session_end} the last query of the entire search session.  
- ...
  

<span style="color:#E63946; font-weight:bold">\</CONTEXTUAL INFORMATION OF THE QUERY></span>

2. With the contextual factors in mind, examine the user’s interaction in this query and derive the reasons why the query was {query_label}. Consider document quality features and behavioral weighted document quality features that led to satisfaction or dissatisfaction.  

<span style="color:#1D3557; font-weight:bold"><SEARCH_PROCESSOF_THE_QUERY></span>
- The user submitted: {query_str}.  
- After the system responded, the user’s first click was on the result at rank {click_ranks[0]}, with title/summary {click_titles[0]}, and spent {click_dwell[0]} seconds reading.  
- The second click was on the result at rank {click_ranks[1]}, with title/summary {click_titles[1]}, and spent {click_dwell[1]} seconds reading.  
- ...
- The user then ended the query.  
  

<span style="color:#1D3557; font-weight:bold"></SEARCH_PROCESSOF_THE_QUERY></span>

Note, please propose no more than three concise evaluation features for judging single-query satisfaction. Present your answer strictly in the following format:  

<span style="color:#2A9D8F; font-weight:bold"><CONTEXTUAL_FACTORS></span>

Search Relation: {search_relation} 

Search Difficulty: {search_difficulty} 

Search Type: {search_type} 

<span style="color:#2A9D8F; font-weight:bold"></CONTEXTUAL_FACTORS></span>

<span style="color:#9333EA; font-weight:bold">\<RUBRICS></span>

1. [**Rubric 1**]
2. [**Rubric 2**]
3. [**Rubric 3**]
   

<span style="color:#9333EA; font-weight:bold">\</RUBRICS></span>

---
### Feature Summarization Prompt

I have a set of features with similar contextual factors. I hope to merge and summarize them into a concise version. The following is the feature list:

<span style="color:#2A9D8F; font-weight:bold"><CONTEXTUAL_FACTORS></span>
- ...
  

<span style="color:#2A9D8F; font-weight:bold"></CONTEXTUAL_FACTORS></span>

<span style="color:#9333EA; font-weight:bold">\<RUBRICS></span>

1. [**Rubric 1**]
2. [**Rubric 2**]
3. [**Rubric 3**]
   

<span style="color:#9333EA; font-weight:bold">\</RUBRICS></span>

<span style="color:#2A9D8F; font-weight:bold"><CONTEXTUAL_FACTORS></span>
- ...
  

<span style="color:#2A9D8F; font-weight:bold"></CONTEXTUAL_FACTORS></span>

<span style="color:#9333EA; font-weight:bold">\<RUBRICS></span>

1. [**Rubric 1**]
2. [**Rubric 2**]
3. [**Rubric 3**]
   

<span style="color:#9333EA; font-weight:bold">\</RUBRICS></span>

...  

In addition, I would like you to perform the following diagnostic evaluations:

**Deductive Consistency Evaluator**: Employ deductive reasoning to assess whether each feature stands in non-contradiction with the others.  

**Indiscriminate Confirmation Handler**: Apply normative inference to determine whether each feature aligns with generally accepted commonsense principles.  

**Generalization Checker**: Use inductive abstraction to evaluate whether a given feature subsumes others in scope, or whether a broader feature can be derived from it.  

**Triviality Detector**: Apply discriminative inference to judge whether the feature is non-trivial, i.e., a complete statement where antecedent and consequent are not semantically redundant.  

Do not output the reasoning or intermediate analytical process. Only output the final feature results. Please strictly follow the output format:  

<span style="color:#2A9D8F; font-weight:bold">\<CONTEXTUAL_FACTORS></span>

- ...
  

<span style="color:#2A9D8F; font-weight:bold">\</CONTEXTUAL_FACTORS></span>

<span style="color:#9333EA; font-weight:bold">\<RUBRICS></span>

1. [**Rubric 1**]
2. [**Rubric 2**]
3. [**Rubric 3**]
   

<span style="color:#9333EA; font-weight:bold">\</RUBRICS></span>

---
### Feature Value Extracting Prompt

Your task is to evaluate whether the given data matches the features.  

- Output 0 if it does not match.  
- Output 1 if it matches.  
- Provide only a list containing 0 or 1, without any additional content.  

This is the list of features: 

1. <span style="color:#2A9D8F; font-weight:bold"><CONTEXTUAL_FACTORS>...</CONTEXTUAL_FACTORS></span>
   <span style="color:#9333EA; font-weight:bold">\<RUBRICS></span> [**Rubric 1**] <span style="color:#9333EA; font-weight:bold">\</RUBRICS></span>

2. <span style="color:#2A9D8F; font-weight:bold"><CONTEXTUAL_FACTORS>...</CONTEXTUAL_FACTORS></span>
   <span style="color:#9333EA; font-weight:bold">\<RUBRICS></span> [**Rubric 2**] <span style="color:#9333EA; font-weight:bold">\</RUBRICS></span>

3. <span style="color:#2A9D8F; font-weight:bold"><CONTEXTUAL_FACTORS>...</CONTEXTUAL_FACTORS></span>
   <span style="color:#9333EA; font-weight:bold">\<RUBRICS></span> [**Rubric 3**] <span style="color:#9333EA; font-weight:bold">\</RUBRICS></span>
   ...

This is the current query: 

<span style="color:#E63946; font-weight:bold">\<CONTEXTUAL INFORMATION OF THE QUERY></span>

- ...
  

<span style="color:#E63946; font-weight:bold"></CONTEXTUAL INFORMATION OF THE QUERY></span>

<span style="color:#1D3557; font-weight:bold"><SEARCH_PROCESS_OF_THE_QUERY></span>

- ...
  

<span style="color:#1D3557; font-weight:bold"></SEARCH_PROCESS_OF_THE_QUERY></span>

Note: the features above form a list of length {rule_num}. Therefore, you must output a list of length {rule_num} containing only the digits 0 and 1. For example: [1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0]

---
## 2. Feature From GEMS
We present all the feature entries extracted using the GEMS method with deepseek-R1 from KDD19 dataset, they may not all be of high quality, but do not worry—they will subsequently undergo a feature-filtering step. The order in which we present them corresponds to Figure 1 in the paper.

**Rubric 1.**  R/B/C/V/S  L/M/H  I  [**Top-3 Precision**] If any of the top-3 clicked results is read with dwell time ≥ average document reading time and content covers the core entity, the query is judged as satisfied.  

**Rubric 2.**  R/V  M/H  I  [**Cross-Path Closure**] Query ends when (a) one document directly satisfies intent with dwell ≥ threshold, or (b) multiple documents together cover all dimensions with no redundant navigation.  

**Rubric 3.**  R/B/C/V/S  L/M/H  I  [**Depth Satisfaction Threshold**] A single click closes the query if dwell time ≥ max(average document reading time, baseline), or if total dwell time ≥ 5× baseline with no further interactions.  

**Rubric 4.**  R/V  M/H  I  [**Dynamic Depth Anchoring**] Single dwell ≥ 5× query mean (or ≥ 30s) satisfies intent; if rank ≥ 4 covers ≥ 50% core dimensions, treat as top-ranked equivalent.  

**Rubric 5.**  R/B/C/V  L/M/H  N/I/T  [**Efficiency Termination**] Query closes if first result dwell ≥ 2× average reading time or final click ≥ 50% of total query dwell time.  

**Rubric 6.**  R/B/C/V  L/M/H  N/I/T  [**Complementary Depth Threshold**] If dwell ≥ 150% of average document time, or cumulative dwell across complementary top-3 results exceeds baseline, the query closes.  

**Rubric 7.**  R/V  M/H  I  [**Termination Stratification**] Strong satisfaction if total dwell ≈ total query time or one click ≥ 60s; weak satisfaction if click decay ≥ 50% with complete coverage.  

**Rubric 8.**  R/B/C/V  L/M/H  N/I/T  [**Systematic Termination**] Reading an authoritative document ≥ threshold with no reformulation closes the query.  

**Rubric 9.**  R  L/M/H  I  [**Behavioral Closure**] The query closes if: (1) top result dwell ≥ 2× baseline and no further action, (2) complementary clicks cover dimensions, or (3) dwell fluctuation ≥ 20s and final authoritative dwell ≥ threshold.  

**Rubric 10.** R/B/C/V  L/M/H  N/I/T  [**Density-Matched Closure**] Query closes if dwell distribution matches information density (basic ≤ 15s / complex ≥ 50s) with contradiction resolution pattern (short validation + long confirmation).  

**Rubric 11.** R/B/C/V/S  L/M/H  N/I/T  [**Terminal Verification**] Final click dwell ≥ 80% of query time and ranking position matches search type (informational: top-3, transactional: mid/low rank).  

**Rubric 12.** B/V  M  I  [**Multi-Dimensional Coverage**] Query closes if (a) one document accounts for ≥ 50% of total dwell and contains clear scenario cues, or (b) multiple clicks cover ≥ 3 sub-questions.  

**Rubric 13.** R/B/C/V  M/H  I  [**Information Integrity Paradox**] If key data missing, contradictions unsolved, or dwell > 50s still requires further clicks, the query is incomplete.  

**Rubric 14.** R/B/C/V  L/M/H  N/I/T  [**Structured Match Closure**] Query closes if titles/abstracts precisely match core query terms and include structured content (tables, clauses, comparisons).  

**Rubric 15.** R/V/B  L/M/H  N/I/T  [**Interaction Entropy Paradox**] If total dwell > median but effective interaction density < 30% (no filtering, validation, or functions), or short clicks (< 3s) > 40%, demand unsatisfied.  

**Rubric 16.** R  L/M/H  I  [**Authoritative Closure**] High-authority docs (official/wiki) with dwell ≥ 5× baseline, or final click dwell > 150% of mean and matches core intent, satisfy demand (rank ≥ 5 requires semantic anchoring).  

**Rubric 17.** B/V  M  I  [**Verification Closure**] Query closes if dwell ≥ 80% above mean and content matches verification keywords.  

**Rubric 18.** R/B/V  L/M/H  N/I/T  [**Form-Cognition Mismatch**] If content form (QA/list/aggregation) mismatches intent goal, and unconventional exploration > 35% of total, trigger weight recalibration.  

**Rubric 19.** R  L/M/H  I  [**Cross-Source Validation**] Clicking ≥ 3 different ranks (incl. ≥ rank 5), integrating multiple dimensions (policy, case, transaction) with total dwell > baseline (info: 200s, transaction: 100s) closes the query.  

**Rubric 20.** R/B/C/V  L/M/H  N/I/T  [**Compensatory Termination**] Lower-ranked (≥ rank 5) document with dwell ≥ 120% of best higher result and covers core dimensions satisfies intent.  

**Rubric 21.** R/B/C/V  L/M/H  N/I/T  [**Coverage Failure**] If cross-document coverage < 50% and key content dwell < mean, the query is judged ineffective.  

**Rubric 22.** R/B/C/V/S  L/M/H  N/I/T  [**Implicit Integration**] Authoritative deep reading ≥ 3× baseline covering contradictions, or complementary docs (policy + case) with avg dwell ≥ 5× baseline, closes the query.  

**Rubric 23.** R/B/C/V  L/M/H  N/I/T  [**Mixed-Type Requirement**] Mixed-type queries require both navigational efficiency (≤ 2 reformulations) and informational completeness (≥ 80% dimension coverage).  

**Rubric 24.** R  L/M/H  I  [**Efficiency Compensation**] Later results (≥ rank 3) with dwell > 200% of mean or cross-anchor coverage increase diversity weight (exclude duplicates dwell ≤ 20%).  

**Rubric 25.** R/B/C/V  M/H  N/I/T  [**Timeliness Rejection**] If first screen lacks geo/time anchors, or includes outdated/unverified info (wrong price/stock/address), negative signal regardless of dwell.  

**Rubric 26.** B/V  M  I  [**Exploration Compensation**] If cumulative dwell on key positions (top-3 or last click) > 50% of total time during successive back-clicking, the query closes.  

**Rubric 27.** R/B/V  L/M/H  N/I/T  [**Core Demand Breakdown**] If click span ≥ 5 ranks with average dwell < baseline (info < 8s / nav < 5s), or top-3 triggers ≥ 3 compensatory deep clicks, query relevance collapsed.  

**Rubric 28.** R/B/V  L/M/H  N/I/T  [**Credibility Collapse**] If user must switch ≥ 2 authority levels (official/media/UGC) or re-query, and single dwell < threshold (policy < 10s / product < 15s), trust chain broken.  

**Rubric 29.** B/V  M  I  [**Cross-Source Closure**] If ≥ 2 documents with rank span ≥ 3 are clicked and ≥ 1 dwell > 150% mean while covering contradictions/complementary dimensions, the query is validated.  

**Rubric 30.** R/B/V  L/M/H  N/I/T  [**Decision Loop Failure**] If final effective reading occurs at rank ≥ 6 with new query, or ≥ 2 inter-query continuations, deep decision support is judged failed.  

**Rubric 31.** R/B/C/V/S  L/M/H  N/I/T  [**Behavior Compensation Threshold**] A query is invalid if ≥ 5 clicks with avg dwell ≤ 50% baseline, or repeated multi-source validation (e.g., price comparison).  

**Rubric 32.** R/V  M/H  I  [**Anomalous Path Detection**] If click span ≥ 5 ranks and average rank offset ≤ 0, enforce head–tail result correlation check (≥ 30%).  

**Rubric 33.** R/V  M/H  I  [**Multi-Source Convergence**] If ≥ 2 complementary docs (span ≥ 3 ranks) clicked, with total dwell ≥ 60s, must satisfy: (a) complementary type, (b) final dwell anchors dimension, (c) authoritative/multi-source coverage.  

**Rubric 34.** R/B/C/V  M/H  N/I/T  [**Cross-Dimensional Failure**] If rank span ≥ 3 with homogeneous/contradictory/missing info, or deep dwell ≫ high-rank dwell (e.g., rank6=40s vs rank1=8s), authority is insufficient.  

**Rubric 35.** R L/M/H  I  [**Interaction Decay Warning**] If deep tail clicks follow high-rank clicks (span ≥ 4) with dwell decay < 50%, or discontinuous jumps (e.g., rank1→10) with ≤ 5s abandon, the query is unstable.  

**Rubric 36.** R/B/C/V/S  L/M/H  N/I/T  [**Dynamic Contradiction Handling**] The query is incomplete if conflicts + short dwell (≤ 30% baseline) trigger re-query; if deep dwell drops ≥ 70% or exploration halts, closure detected.  

**Rubric 37.** B/V  M  I  [**Attribution Decay**] If dwell sequence decreases > 40%, test authority gap (≥ 30% correlation difference) and coverage integrity.  

**Rubric 38.** R/B/C/V/S  L/M/H  N/I/T  [**Sudden Drop Signal**] If dwell suddenly decreases ≥ 50% with no reformulation, the query is judged unsatisfied.  

**Rubric 39.** R/B/C/V/S  L/M/H  N/I/T  [**Instant Termination Decision**] If user stops after summary/snippet without clicks, raise weight of summary coverage features.  

**Rubric 40.** R/B/V  L/M/H  N/I/T  [**Timeliness Black Hole**] Docs older than update cycle (tech > 1y / policy > 2y) with no revision tag, or time mismatch > 20% between title and body, are demoted to low rank.

## 3. Usage

1. Set `num_combine`
   You can either fix the number of combinations by setting `num_combine = 4`, or stop the procedure automatically when the difference between the current round and the previous round is less than 1.
2. Execution Order
   - First run `Feature_design.py`
   - Then run `Feature_extraction.py`
3. Controlling Steps / Resuming
   Use the argument `--step_idx` (default: `"0-1-2-3"`) to specify which steps to execute.
   Change the numbers to skip stages or resume from a breakpoint.