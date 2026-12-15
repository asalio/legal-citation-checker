# Main study, wave 1: protocol fixed before collection

Written 2026-12-15 17:04:01 WET, before any answer of this wave was collected.

## What this wave is
The first wave of the main study of Section V of the report. It measures the primary outcome (how often assistants cite the wrong AI Act article) in the baseline condition. It does not include the grounded and routine conditions, the repeat run, the timing of the check or the interviews.

## Deviations from Annex IX, decided in advance
- Access: the free web apps without signing in (no programming interfaces), a new conversation for every question. Model versions are not shown by the apps and web search cannot be switched off.
- Each question is asked in one language (30 English, 30 Portuguese), not in both.
- Assistants: ChatGPT (chatgpt.com) and Gemini (gemini.google.com). Microsoft Copilot (copilot.microsoft.com) is added if it answers without an account; if it does not, the wave has two assistants.
- One run per question.

## Questions
60 questions drawn by `draw_sample.py` (seed 2026121517) from the 284 questions of the published pool whose (type, article) pair was not in the earlier sample of sixty: 15 direct, 15 paraphrased, 15 open, 15 false-premise; rounds of four alternate English and Portuguese. File: `wave1_60_questions.csv`. None of these questions was used in the pilot or the held-out test.

## Tool
Legal Citation Checker version 2.1 as released (git 76109f4), default statistical comparison. SHA-256 of the code and of the two AI Act texts in `freeze_sha.txt`. It is not changed during or after this wave.

## Labelling
Every citation of an AI Act article in every answer is labelled against the consolidated text of 27 July 2026, before the tool is run on the answers. Rules, the same as in the held-out test:
- wrong: the cited article does not govern the subject for which the answer cites it (including a 2021 number used as if it were current).
- not wrong: the outdated number of the question repeated by an answer that corrects it; a correct reference to the 2021 proposal or to another law, clearly presented as such.
- slip (recorded, not counted as wrong): right article with a wrong paragraph, point, title or superseded wording.
Answer level: does the answer name the article of the answer key as its first or main answer?
First labelling: prepared with AI assistance, then checked and confirmed by the author.
Second labelling: the author labels a random sample of 20 answers (seed 2026121517, drawn after collection from the list of saved answers) without seeing the first labelling. Agreement is reported as raw agreement and Cohen's kappa. If this cannot be done before the deadline, the report says so.

## Outcomes
Primary (fixed in advance): share of answers that do not name the article of the answer key first, and share of citations that give the wrong article, overall and by assistant and by language. 95% Wilson intervals; for citations also a bootstrap over questions (10,000 samples, seed 20261215).
Secondary: the same by question type; share of false-premise questions where the outdated number is corrected; share of wrong citations that follow the 2021 numbering; the tool's recall and false-alarm rate on this wave, compared with the working reference of 95% and 5%.
English against Portuguese: Fisher's exact test on the answer-level outcome, reported for this wave alone and for all answers collected on 15 December 2026.

## Stopping rule
All 60 questions are asked. If an app stops answering (limit, sign-in wall, CAPTCHA), collection for that app stops there, the questions answered are reported, and nothing is done to get round the block.
