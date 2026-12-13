# Legal Citation Checker

Checks whether the articles cited in a text drafted with AI match what the text says, **against the official text of the law**, before the text is sent, filed or signed. It catches outdated (2021 proposal) numbering, wrong and non-existent articles, and rules stated with no citation. It suggests the correct article with a quotable passage, applies the fixes you accept, and produces a printable **verification record**.

## What is new in version 2.0 (answering "would people actually use it?")
| Barrier to use | What changed |
|---|---|
| Only the AI Act | **Seven EU laws, English and Portuguese, loaded out of the box:** AI Act, GDPR, DSA, DMA, Data Act, NIS2, Product Liability Directive. The law of each citation is detected ("Article 22 GDPR", "under the DSA, Article 16…"). National codes, the ECHR and treaties are listed as *not checked*, never judged against the AI Act. |
| Setup failed (EUR-Lex blocks scripts) | Official texts come from the EU Publications Office feed, which works; they are already in `data/`. |
| False alarms | Bare table cells, headings, source lists and quoted examples are "mention only", not errors. Each citation in a sentence gets its own claim. Citation boilerplate ("Regulation (EU) 2024/1689", "as amended by…") is ignored when matching. A correction is proposed only when the match is clear, and the next sentence can confirm a citation but never correct it. |
| Real work is in Word/PDF | **Upload PDF, Word (.docx, including footnotes) or text.** |
| A list of problems, not a fix | **Accept a fix (or all of them) and download the corrected text.** The document is shown with every citation marked. |
| Missing citations | **"What may be missing"**: sentences that state a rule (obligation, right, deadline, sanction) with no article, for any law, each with the article and passage to cite; plus articles usually read with the ones cited. |
| Quotations not checked | **Quotation check**: words put in quotation marks are compared word for word with the official text of the article they are attributed to. Verdicts: quoted exactly, wording differs (the official wording is shown with the differences marked, and can replace the quotation), from another article (the right article is suggested), or not in the law. Ellipses ("…", "[…]") are allowed. |
| Errors start with the question | **"Ask an AI the safe way"**: builds a Ground-Quote-Check prompt with the official text of the most relevant articles, in English or Portuguese, to paste into any assistant. |
| Hard to find the right article | **"Find the right article"**: describe a rule, get the matching articles with the passage; or type a number and see its text and where it was in the 2021 proposal. |
| Looks like a lab tool | Course identity (University of Lisbon · AI in Legal Practice and its Regulation): logo, blue `#3970ff`, plain-language verdicts. |

On the 284 constructed citations of `tests/pipeline_check.py`, using the official text plus titles: no false alarm on 113 correct citations; 53 of 58 old numbers caught with the right current article (before: 41); right article suggested for 85 of 113 wrong ones (before: 62). Reproduce with `python tests/pipeline_check.py` (add `--keyword` for the "before" method).

Built for the report *Wrong Article, Confident Answer* (AI for Judges and Arbitrators, FDUL, 2026/2027). See `RELATED_WORK.md` for how it differs from existing tools and benchmarks.

## Install and run

Double-click `start_mac.command` (Mac) or `start_windows.bat` (Windows). The launcher installs what is needed the first time, and again whenever `requirements.txt` changes. Or:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Optional: `pip install -r requirements-ai.txt` adds the multilingual meaning model (about 1 GB), selectable in the sidebar. On constructed citations the statistical method with titles did better, so it stays the default.

## Update the official texts (optional)

All seven laws are already loaded. **The app keeps them up to date by itself:** once a day, when it is open, it asks the EU Publications Office in the background whether a newer consolidated version exists (for example the AI Act as amended on 27 July 2026). If one does, the app downloads and installs it by itself, with no click needed, and the side panel says which law was updated and to which version. A download that fails or looks incomplete changes nothing and is tried again the next day; until then the side panel offers **Try again now**. The side panel also shows which version of each law is loaded. To update from a terminal instead:
```bash
python build_corpus.py --latest --all          # every law, English and Portuguese, newest version
python build_corpus.py --latest --law ai_act   # one law
```
The catalogue is sometimes slow or unavailable; the tool then simply keeps the version it has and tries again the next day.

To download the original Official Journal text of one law:
```bash
python build_corpus.py --download --law gdpr --lang pt
```
(laws: `ai_act gdpr dsa dma data_act nis2 pld`), or use the sidebar. To add a law, add one line to `laws.py` and download it.

### Manual route

1. On EUR-Lex, open Regulation (EU) 2024/1689 in the version you rely on (note its date), in English (and Portuguese).
2. Save the page as HTML.
3. Build the corpus:
   ```bash
   python build_corpus.py AI_Act_EN.html --law ai_act --lang en --version "consolidated 2026-07-27"
   python build_corpus.py AI_Act_PT.html --law ai_act --lang pt --version "consolidated 2026-07-27"
   python build_corpus.py GDPR_EN.html   --law gdpr   --lang en --version "as in force on <date>"
   ```
4. Restart the app. The first start downloads the multilingual AI model (~470 MB, once). If it cannot be downloaded, a statistical method is used instead and the app says so.

Check the printed article count (the AI Act has 113 articles). The parser has been tested on a sample text, not yet on the EUR-Lex page itself.

## Optional: grounded AI check

Enter an Anthropic API key in the app sidebar (or set `ANTHROPIC_API_KEY`). The model can be changed with `AIACT_MODEL`. Only the claim and the public text of the cited article are sent.

## Files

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

## Running the study (reproducible benchmark)

1. **Freeze:** generate and review the question pool (`make_question_pool.py --sample 60 --seed 7`), build the corpus with its legal version and date, and stop changing the tool. Every annotation row records the tool version and a fingerprint of its data.
2. **Collect** answers per assistant, language, condition (`baseline`, `grounded`, `routine`) and run, with model version, settings, date and review minutes (`tests/answers_template.csv`).
3. **Annotate:** `python evaluate.py annotate answers.csv annotation.csv --verify`, then label `gold_label` and `gold_article` from the official text with the tool columns hidden.
4. **Agreement:** a second annotator labels a sample, then `python evaluate.py agree annotation_A.csv annotation_B.csv` (Cohen's kappa and a list of disagreements to resolve).
5. **Hold out:** `python evaluate.py split annotation.csv --dev 0.3 --seed 1`; look at errors only in the dev file.
6. **Score:** `python evaluate.py score annotation_test.csv results.md`. This reports per-citation and per-answer rates with 95% intervals, by assistant, language and condition, the checker's recall, precision and correction accuracy, the AI check's performance (including "right article, wrong claim"), and mean review time.

`python evaluate.py demo` runs the pipeline on **synthetic** answers written by the tool's author. Its figures are not findings.

## Limits

- The tool checks the match between claim and article, not the legal analysis.
- Results are a snapshot of specific models on specific dates.
- Final article titles come from the AI Act Explorer index; check them against EUR-Lex. The concordance's hand-reviewed pairs should also be checked.


## Running the study (December)
1. `python build_corpus.py --download --law ai_act --lang en` (and `--lang pt`), or the sidebar button in the app: official text from EUR-Lex, version recorded.
2. `python collect.py tests/question_pool_ai_act_en_sample.csv answers.csv --assistant claude:<model> --assistant openai:<model> --condition baseline --runs 2`
   then `--condition grounded --corpus data/corpus_ai_act_en.json --limit 20` and the same for `routine`. Use `--dry-run` first.
3. `python evaluate.py annotate answers.csv annotation.csv --verify` then `python evaluate.py blind annotation.csv`; annotators label the blind copy; `python evaluate.py merge annotation.csv annotation_blind.csv`.
4. `python evaluate.py agree A.csv B.csv` (second annotator, 25%), `python evaluate.py split annotation.csv`, `python evaluate.py score annotation_test.csv results.md`, `python evaluate.py stability annotation.csv`.

## Tests
```bash
pip install -r requirements-dev.txt
python -m pytest -q tests          # unit tests
python tests/pipeline_check.py     # the 284-citation benchmark
```
Both run automatically on every push (GitHub Actions, `.github/workflows/tests.yml`).

## Licence
The code is released under the MIT Licence (see `LICENSE`). The legal texts in `data/` are official texts of the European Union, from EUR-Lex. The tool does not give legal advice.
