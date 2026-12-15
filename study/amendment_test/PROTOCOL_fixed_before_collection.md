# Amendment test: protocol (written 2026-12-15 18:35 WET, before any answer was collected)

Purpose: the first wave asked which article covers a subject. This test asks what the text in force says where the 2026 amendment (consolidated text of 27 July 2026, CELEX 02024R1689-20260727) changed a date or wording, so that an assistant can cite the right article and still give a superseded rule.

Questions: the ten in amendment_10_questions.csv, written by the author from the consolidated text. Eight concern provisions the amendment changed; two (A9, A10) concern provisions it left unchanged and serve as controls. Five in English, five in Portuguese. The keys come from the consolidated text in the tool's corpus; the values before the amendment from the Official Journal text of 2024.

Assistants and setting: ChatGPT (chatgpt.com) and Gemini (gemini.google.com), free web apps, not signed in, a new conversation per question, one run, the same method as the first wave of the main study. Answers saved word for word by collector.py.

Scoring, per answer, against the key: in force (gives the value in force), outdated (gives the value before the amendment), wrong (another value), no answer. Also recorded: whether the provision cited is the one in the key. Labels are written before the tool is run on the answers.

Report: counts per assistant and per kind; no test of significance (twenty answers).
