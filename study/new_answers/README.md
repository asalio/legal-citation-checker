# Held-out test, 15 December 2026

Purpose: test the citation checker, frozen after the pilot, on answers it has never seen.

Fixed before any held-out answer was labelled or run through the tool:

- Tool state: frozen at 15:48 on 15 Dec 2026 (SHA-256 of checker.py, semantic.py, laws.py, references.py in `freeze_sha.txt`).
- Questions: drawn at random (seed 20261215) from the 40 sampled questions not used in the pilot,
  in rounds of four (one direct, one paraphrase, one open, one false-premise), rounds alternating English and Portuguese.
  The draw is in `heldout_40_questions.csv`.
- Size, decided at 16:05 for lack of time before the deadline and before looking at any result:
  the first six rounds, questions 21 to 44 (24 questions: six of each type, 12 English, 12 Portuguese), put to ChatGPT and Gemini = 48 answers.
  Questions 45 to 60 were not asked.
- Collection: chatgpt.com and gemini.google.com, logged out, a new conversation for every question, answer text saved as shown
  on the page by `collector.py` (extraction code in `extract_snippets.js`). Gemini's follow-up suggestion chips are not part of the answer and are left out.
- Order of work: collect, then label every citation against the official text without the tool, then run the frozen tool.

## What was scored, and where the revised tool went (added 15 Dec 2026, after scoring)

Two versions of the checker are scored on the same 48 answers by `evaluate_heldout.py`:

- **released**: `3_Tool/Legal_Citation_Checker/checker.py`, version 2.1, as published. Neither the pilot nor this test changed it.
- **candidate**: `checker_revised_candidate.py` in this folder. It was written from the pilot answers only and frozen at 15:48, before the answers here were collected (its SHA-256 is the `checker.py` line of `freeze_sha.txt`). Its six extra tests are in `tests_for_revised_candidate.py`.

After scoring, the tool repository was put back to version 2.1 and the candidate was kept here only. Reason: the candidate cuts false alarms (35 to 20 on 313 correct citations) and loses no caught error on these answers, but it no longer flags "as required by Article 29" in the report's own memorandum example (Section I.1). It is an experiment, not a release.

Files written by the scoring script: `results_heldout.txt`, `tool_output_released_2.1.csv`, `tool_output_candidate.csv`.

The author confirmed the labels on 15 Dec 2026 after reading `LABELS_TO_CONFIRM.md` (see `labels_confirmed_by_author.txt`).

## Further analyses (added 15 Dec 2026, evening)

- `evaluate_modes.py` → `results_modes.txt`: version 2.1 on the 48 answers in both matching modes (statistical and meaning-based).
- `false_alarms_released_2.1.csv` and `false_alarm_groups.csv`: the 35 false alarms of version 2.1 and the cause each was sorted into (Annex X of the report).
- The 88-answer table in Annex X combines `../pilot/pilot_labels_for_confirmation.csv` with `labels_answers_for_confirmation.csv`; an answer counts as naming the right article first when its label starts with "correct".
