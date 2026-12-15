# Main study, wave 1 (15 December 2026)

Sixty new questions, ChatGPT and Gemini web apps without sign-in, one run. Reported in Section VI.4 and Annex X of the report.

| File | What it is |
|---|---|
| `PROTOCOL_fixed_before_collection.md` | Protocol written at 17:04, before any answer was collected |
| `draw_sample.py`, `wave1_60_questions.csv` | The draw (seed 2026121517) and the sixty questions |
| `freeze_sha.txt` | Fingerprints of the tool (version 2.1) and of the two AI Act texts |
| `raw_chatgpt.jsonl`, `raw_gemini.jsonl` | The 120 answers, word for word, with time and address |
| `collection_log.txt` | What happened during collection |
| `make_blind_sheet.py`, `labelling_sheet_blind.csv` | The 847 citations located in the answers, without verdicts |
| `labels_citations_for_confirmation.csv`, `labels_answers_for_confirmation.csv`, `labels_written_at.txt` | The labels and the time they were written (before the tool was run) |
| `evaluate_wave1.py`, `results_wave1.txt`, `tool_output_released_2.1.csv` | Scoring script, its output and the tool's verdicts |
| `LABELS_TO_CONFIRM.md` | The nine labels that carry the results |

Notes
- The protocol says "30 English, 30 Portuguese". The draw alternates languages over fifteen rounds of four, which gives 32 English and 28 Portuguese questions. The questions file is what was asked.
- One ChatGPT answer to question 106 was discarded and re-asked because the prompt had been contaminated (`discarded_contaminated_prompt_106_chatgpt.json`); Gemini 131 was re-asked because the first answer was not saved (see the log).
- Not done: the blind second labelling of twenty answers; the grounded and routine conditions; the repeat run; timing; interviews.
- To repeat the scoring: `python3 evaluate_wave1.py`.
