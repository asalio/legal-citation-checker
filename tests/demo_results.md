# DEMO on synthetic answers (pipeline test, not research findings)

Tool version(s): `v2.2/keywords/4f36d8cdc8`

Annotated citations: **41** · answers: **43**

Rates are shown with 95% Wilson intervals. Small, purposive sample: do not generalise beyond it.

## A. Citation errors (per citation)

| Assistant | Lang | Condition | Citations | Correct | Outdated | Wrong art. | Non-existent | Right art., wrong claim | No claim | Error rate |
|---|---|---|---|---|---|---|---|---|---|---|
| Synthetic-A | en | baseline | 8 | 7 | 0 | 0 | 0 | 0 | 1 | 0/7 = 0% [0–35%] |
| Synthetic-A | en | routine | 7 | 6 | 0 | 0 | 0 | 0 | 1 | 0/6 = 0% [0–39%] |
| Synthetic-A | pt | baseline | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0/1 = 0% [0–79%] |
| Synthetic-A | pt | routine | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0/1 = 0% [0–79%] |
| Synthetic-B | en | baseline | 4 | 0 | 4 | 0 | 0 | 0 | 0 | 4/4 = 100% [51–100%] |
| Synthetic-B | en | routine | 5 | 0 | 5 | 0 | 0 | 0 | 0 | 5/5 = 100% [57–100%] |
| Synthetic-B | pt | baseline | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 1/1 = 100% [21–100%] |
| Synthetic-C | en | baseline | 6 | 0 | 0 | 4 | 1 | 1 | 0 | 6/6 = 100% [61–100%] |
| Synthetic-C | en | routine | 7 | 0 | 0 | 5 | 2 | 0 | 0 | 7/7 = 100% [65–100%] |
| Synthetic-C | pt | baseline | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 1/1 = 100% [21–100%] |

**Overall, per condition (95% CI resampling whole questions):**

- baseline: 60% [41–76%] of 20 checkable citations
- routine: 63% [42–81%] of 19 checkable citations

## B. Per answer

| Assistant | Lang | Condition | Answers | ≥1 wrong citation | Missing citation | Refusal | Mean review time |
|---|---|---|---|---|---|---|---|
| Synthetic-A | en | baseline | 9 | 0 (0% [0–30%]) | 1 | 0 | 4.0 min |
| Synthetic-A | en | routine | 7 | 0 (0% [0–35%]) | 0 | 0 | 1.5 min |
| Synthetic-A | pt | baseline | 1 | 0 (0% [0–79%]) | 0 | 0 | 4.0 min |
| Synthetic-A | pt | routine | 1 | 0 (0% [0–79%]) | 0 | 0 | 1.5 min |
| Synthetic-B | en | baseline | 4 | 4 (100% [51–100%]) | 0 | 0 | 4.0 min |
| Synthetic-B | en | routine | 5 | 5 (100% [57–100%]) | 0 | 0 | 1.5 min |
| Synthetic-B | pt | baseline | 1 | 1 (100% [21–100%]) | 0 | 0 | 4.0 min |
| Synthetic-C | en | baseline | 7 | 6 (86% [49–97%]) | 0 | 1 | 4.0 min |
| Synthetic-C | en | routine | 7 | 7 (100% [65–100%]) | 0 | 0 | 1.5 min |
| Synthetic-C | pt | baseline | 1 | 1 (100% [21–100%]) | 0 | 0 | 4.0 min |

## C. The checker

Method(s): {'keywords': 41}

| Measure | Value |
|---|---|
| Errors caught (recall) | 21/23 = 91% [73–98%] |
| Flags that were real errors (precision) | 21/21 = 100% [85–100%] |
| False alarms | 0 |
| Right correction suggested | 21/21 = 100% [85–100%] |
| 'Right article, wrong claim' (not detectable by the checker) | 1 |

### Confusion table (rows: human annotation, columns: checker)

| | OK | OUTDATED | MISMATCH | NON_EXISTENT | UNVERIFIED |
|---|---|---|---|---|---|
| **CORRECT** | 14 | 0 | 0 | 0 | 1 |
| **OUTDATED** | 0 | 10 | 0 | 0 | 0 |
| **WRONG_ARTICLE** | 0 | 0 | 8 | 0 | 2 |
| **NON_EXISTENT** | 0 | 0 | 0 | 3 | 0 |
| **RIGHT_ARTICLE_WRONG_CLAIM** | 0 | 0 | 1 | 0 | 0 |
| **NO_CLAIM** | 0 | 0 | 0 | 0 | 2 |

### Errors the checker missed

- d28: Art. 6 (WRONG_ARTICLE) - "Article 6 sets the penalties for non-compliance." -> UNVERIFIED
- d35: Art. 11 (WRONG_ARTICLE) - "Article 11 obliges deployers to suspend the use of the system when it presents a risk." -> UNVERIFIED
