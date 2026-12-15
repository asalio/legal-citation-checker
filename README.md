<div align="center">

# Legal Citation Checker

**Before you send, file or sign a text drafted with AI, check that every article it cites says what the text claims, against the official text of the law.**

[![tests](https://github.com/asalio/legal-citation-checker/actions/workflows/tests.yml/badge.svg)](https://github.com/asalio/legal-citation-checker/actions/workflows/tests.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3970ff)
![Languages: English and Portuguese](https://img.shields.io/badge/languages-EN%20%C2%B7%20PT-3970ff)
![Runs offline](https://img.shields.io/badge/runs-offline-1f7a4d)
[![MIT licence](https://img.shields.io/badge/licence-MIT-lightgrey)](LICENSE)

**[Try it in your browser →](https://asalio.github.io/legal-citation-checker/)**

<img src="docs/img/checker.png" alt="The Legal Citation Checker on a text that quotes the AI Act: four quotations checked, one cited to the wrong article, with the correct article and the passage of the official text" width="820">

</div>

---

AI assistants cite the law with confidence, but they can be wrong. They mix up neighbouring articles, use numbers from an old draft, or invent articles that do not exist. The AI Act is a clear case: the 2021 proposal had 85 articles, the adopted Regulation has 113, and many of them moved. This tool reads a text, finds every citation, and compares each claim with the official text of the article it cites. Then it shows you, in plain words, where to start reading.

## Why the check is needed

- **The risk stays with the professional.** The new Product Liability Directive covers software, but not the pure economic loss caused by wrong advice, and the proposed AI Liability Directive was withdrawn. A client harmed by a wrong article sues the lawyer, not the provider of the chatbot.
- **Courts have stopped accepting it.** In the United States (*Mata v. Avianca*, 2023) and in England and Wales (*Ayinde v Haringey*, 2025), courts sanctioned lawyers, or referred them to their regulators, for filing AI-generated citations they had not checked.
- **Diligence has to be shown.** In Portugal, a lawyer whose advice turns out to be wrong may have to show that the failure was not his or her fault (Civil Code, Art. 799). A dated record of what was checked, against which text, is the best evidence of it. The report proposes such a record as good practice, not as a legal duty.
- **The AI Act asks users to stay critical.** Firms and courts that use AI must take measures to support the AI literacy of their staff (Art. 4, as amended in 2026), and for high-risk systems human oversight must guard against over-relying on AI output (Art. 14(4)(b)). Every finding shows the official passage, and nothing changes without a human decision.
- **Client secrets cannot go to a chatbot.** Professional secrecy rules out pasting client documents into a public AI service. This check runs on your own computer.
- **The law keeps moving.** The AI Act went from 85 articles in the proposal to 113 in the adopted text, and was amended again in 2026. Assistants answer from whatever version they learnt; the check names the version it used. Only the Official Journal is authentic, so the record says which text was checked.

*A general description of the legal position, not legal advice.*

## What it catches

| Problem | Example | What the tool says |
|---|---|---|
| **Outdated number** | "Under Article 52 of the AI Act, providers must inform users that they are talking to a chatbot." | Uses the 2021 proposal's numbering: this is now **Article 50** |
| **Wrong article** | "Under Article 14 of the AI Act, providers must draw up the technical documentation…" | Article 14 is about human oversight. Did you mean **Article 11**? |
| **Article that does not exist** | "Article 140 of the AI Act sets out the rules on AI in elections." | The AI Act has 113 articles |
| **Misquoted law** | "…a sufficient level of AI literacy…" (Art. 4, wording from before the 2026 amendment) | The official wording differs; the differences are shown and can be applied |
| **Missing citation** | A sentence states a duty, a right or a deadline but cites nothing | The article to cite, with the passage that supports it |

Each finding comes with the passage of the official text, so you can see the reason yourself. Nothing changes in your text until you accept a fix. At the end you can download the corrected text and a dated **verification record** for the file.

## Quick start

Double-click **`start_mac.command`** (Mac), **`start_windows.bat`** (Windows) or **`start_linux.sh`** (Linux). The first start installs what is needed. Or, from a terminal:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then click one of the examples ("AI Act memo", "Quotes (AI Act)", "Parecer (PT)", …) to see a full check in one click. You can also paste a text or upload a **PDF or Word** file (footnotes included).

No installation at all? **[Try the browser version](https://asalio.github.io/legal-citation-checker/)**: a lighter version that runs in any browser, for the AI Act only, matching on article titles (source in `web/`).

## Laws included

Seven EU laws, in **English and Portuguese**, already installed:

| | | |
|---|---|---|
| AI Act (Reg. 2024/1689) | GDPR (Reg. 2016/679) | Digital Services Act (Reg. 2022/2065) |
| Digital Markets Act (Reg. 2022/1925) | Data Act (Reg. 2023/2854) | NIS2 Directive (Dir. 2022/2555) |
| Product Liability Directive (Dir. 2024/2853) | | |

The law of each citation is detected automatically ("Article 22 GDPR", "under the DSA, Article 16…"). National codes, the ECHR and the Treaties are listed as *not checked* rather than judged against the wrong law. To add another EU law, add one line to `laws.py` and download it.

**The texts stay up to date by themselves.** Once a day, while the app is open, it asks the EU Publications Office whether a newer consolidated version exists, and installs it. A download that fails or looks incomplete changes nothing. The version used is shown on screen and written into every verification record.

## Four tools in one

1. **Check a document.** Citations, quotations and missing citations, with fixes you accept one by one or all at once.
2. **Find the right article.** Describe a rule ("right to data portability") and get the matching articles with the passage. Or type a number and see its text and, for the AI Act, where it was in the 2021 proposal.
3. **Ask an AI the safe way.** Builds a prompt for any assistant that includes the official text of the relevant articles and asks for an exact quotation for every article cited (*ground, quote, check*).
4. **Grounded AI check (optional).** A language model reads only the claim and the official article, and must quote the passage that decides. The quotation is then checked word for word. If the words are not in the law, the answer is not trusted.

## How well it works

A check on 284 constructed citations (`tests/pipeline_check.py`):

| Set | Default (statistical) | Optional meaning model |
|---|---|---|
| 113 correct citations: false alarms | **0** (112 confirmed, 1 undecided) | 0 (111 confirmed) |
| 58 citations using 2021 numbers: caught, with the right article | **53** | 50 |
| 113 subjects attributed to the wrong article: right article suggested | **85** | 100 |

> These sentences were built from the article titles the tool itself uses. The figures show that the software behaves as designed. They are **not** an estimate of its accuracy on real AI answers, which is what the study in the report measures.

### On real AI answers

On 15 December 2026, ChatGPT and Gemini (free web apps, with web search) answered questions generated from the article titles, under written protocols fixed before collection. The tool (version 2.1) was frozen before the test answers were collected. Full figures and limits are in the report (Section VI and Annex X); the data and scripts are in [`study/`](study/).

| Sample | Measure | Result |
|---|---|---|
| First wave: 120 answers, 847 citations (EN and PT) | Wrong article | 1 of 847 (0.1%) |
| First wave: 30 answers to a question using a 2021 number | Outdated number corrected | 29 of 30 |
| New answers: 48 answers, 325 citations | Wrong article | 12 of 325, all in three answers |
| Provisions changed in 2026: 16 answers | Value in force given first | 15 of 16 |
| Tool, both test samples: 13 wrong citations | Caught | **7 of 13** |
| Tool, both test samples: 1,159 correct citations | False alarms | **159 (13.7%)** |
| Tool, both test samples: 166 flags | Flag was right | 7 (4.2%) |

With web search and simple questions, wrong articles were rare. The tool catches about half of them and raises many false alarms, so use it to see where to start reading, not to replace reading. The labels were prepared with an AI model and confirmed by the author; there is no independent second annotator yet.

## Privacy

Everything runs on your computer. Documents are read locally and the matching needs no internet connection. Only two things go online: the daily check for new versions of the law, and the optional grounded AI check, which sends only the claim and the public text of the cited article. You need an Anthropic API key for it, entered in the sidebar or set as `ANTHROPIC_API_KEY`. The model can be changed with `AIACT_MODEL`.

## How it works

Citations are found with patterns for English and Portuguese, and each one is linked to the claim around it. The claim is compared with the official text of every article of the law (TF-IDF over the article text and its title). Citation formalities such as "Regulation (EU) 2024/1689" are removed first. A correction is proposed only when the match is clear; otherwise the tool says it cannot decide. For the AI Act, a concordance of the 2021 proposal and the adopted text detects outdated numbers. See [`HOW_IT_WORKS.md`](HOW_IT_WORKS.md) for a plain-language walk-through and [`RELATED_WORK.md`](RELATED_WORK.md) for how this differs from existing tools and benchmarks.

## Limits

- The tool checks whether an article governs the subject of a claim, not the legal analysis. "Article 99 sets fines of up to 2% of turnover" passes; only the optional AI check can catch it.
- Dates, deadlines and annexes are not checked, and paragraphs are checked only at the level of the article.
- An article with a short or generic title can be missed.
- Portuguese legislation and case law are recognised but not checked.
- It does not give legal advice.

<details>
<summary><b>Updating the law texts by hand</b></summary>

```bash
python build_corpus.py --latest --all                    # every law, English and Portuguese, newest version
python build_corpus.py --latest --law ai_act             # one law
python build_corpus.py --download --law gdpr --lang pt   # the original Official Journal text
python build_corpus.py --rebuild --all                   # download the installed versions again
```
Laws: `ai_act gdpr dsa dma data_act nis2 pld`. The catalogue is sometimes slow or unavailable; the tool then keeps the version it has.

From a saved EUR-Lex page instead:
```bash
python build_corpus.py AI_Act_EN.html --law ai_act --lang en --version "consolidated 2026-07-27"
```
Check the printed article count (the AI Act has 113 articles).

The optional meaning model (`pip install -r requirements-ai.txt`, about 1 GB) can be chosen in the sidebar. The statistical method stays the default because it needs nothing more and runs in seconds.
</details>

<details>
<summary><b>Files</b></summary>

| File | What it is |
|---|---|
| `quotes.py` | Quotation check: quoted words against the official text, word for word |
| `record.py` | The verification record (Markdown and printable page) |
| `app.py` | Web app: check a document (upload or paste), fixes, what may be missing, record; find the right article; ask an AI the safe way; why check; research |
| `laws.py` | The laws the tool knows (names in EN/PT, official numbers, links) and the laws it must skip |
| `documents.py` | Reads PDF, Word (with footnotes) and text files locally |
| `examples.py` | The example texts (AI Act, GDPR, DSA, Portuguese) |
| `assets/`, `.streamlit/` | Course logo, page styling (`style.css`) and colour theme |
| `checker.py` | Finds citations, detects the law, compares claims with the official text (or titles/keywords) |
| `semantic.py` | AI matching against the official text (multilingual embeddings; statistical fallback) |
| `verifier.py` | Grounded AI check: supported or not, with a quotation verified word for word |
| `build_corpus.py` | Turns an EUR-Lex page into the official-text corpus for any EU law |
| `make_question_pool.py` | Generates a large question pool automatically from the official article titles |
| `evaluate.py` | Research pipeline: annotate, inter-annotator agreement, held-out split, scoring |
| `references.py` | Other references (EU legislation, CJEU, ECLI, ECtHR, quotations) |
| `data/` | Article titles (final and 2021 proposal), concordance, keyword fallback, charts |
| `tests/question_pool_ai_act_en.csv` | 345 generated questions (direct, paraphrase, open, false-premise) |
| `tests/question_pool_ai_act_en_sample.csv` | Stratified sample of 60 for the study |
| `tests/fixture_*` | A short **paraphrased** test text used to test the parser and matcher (not the official text) |
| `RELATED_WORK.md` | Related tools and benchmarks, and the gap this project fills |
| `study/` | The study as run on 15 December 2026: protocols, questions, raw answers, confirmed labels, tool output and evaluation scripts for the pilot, the new answers, the first wave and the test on provisions changed in 2026 |
| `web/` | A lighter version that runs in the browser with no installation (AI Act, article titles), and the project page |
| `docs/` | Screenshot for this page and notes on ideas for later |
</details>

<details>
<summary><b>Reproducing the study</b></summary>

1. **Freeze.** Generate and review the question pool (`make_question_pool.py --sample 60 --seed 7`), build the corpus with its legal version and date, and stop changing the tool. Every annotation row records the tool version and a fingerprint of its data.
2. **Collect** answers per assistant, language, condition (`baseline`, `grounded`, `routine`) and run:
   `python collect.py tests/question_pool_ai_act_en_sample.csv answers.csv --assistant claude:<model> --assistant openai:<model> --condition baseline --runs 2`,
   then `--condition grounded --corpus data/corpus_ai_act_en.json --limit 20`, and the same for `routine`. Use `--dry-run` first.
3. **Annotate.** `python evaluate.py annotate answers.csv annotation.csv --verify`, then `python evaluate.py blind annotation.csv`. Annotators label the blind copy from the official text; then `python evaluate.py merge annotation.csv annotation_blind.csv`.
4. **Agreement.** A second annotator labels 25%: `python evaluate.py agree A.csv B.csv` (Cohen's kappa and the disagreements to resolve).
5. **Hold out.** `python evaluate.py split annotation.csv --dev 0.3 --seed 1`. Look at errors only in the development file.
6. **Score.** `python evaluate.py score annotation_test.csv results.md` and `python evaluate.py stability annotation.csv`: per-citation and per-answer rates with 95% intervals, by assistant, language and condition; the checker's recall, precision and correction accuracy; the AI check's performance; review time.

The samples actually collected for the report, with their protocols and scripts, are in `study/`; each folder has its own results file.

`python evaluate.py demo` runs the pipeline on **synthetic** answers written by the tool's author. Its figures are not findings.
</details>

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests          # unit tests
python tests/pipeline_check.py     # the 284-citation check
```
Both run on every push (GitHub Actions, Python 3.11 and 3.13).

## About

Built by Asal Ochyan for the report *Wrong Article, Confident Answer*, in the course AI for Judges and Arbitrators (Faculty of Law, University of Lisbon, 2026/2027).

The code is released under the [MIT Licence](LICENSE). The legal texts in `data/` are official texts of the European Union, from EUR-Lex. This tool does not give legal advice: a citation check is a floor, not a ceiling.
