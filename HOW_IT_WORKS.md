## How it works (for lawyers)

**The problem.** AI assistants answer questions about EU law fluently and cite specific articles. Laws change: the AI Act was renumbered between the 2021 proposal and the adopted Regulation (EU) 2024/1689, and it has been amended since. An assistant may cite a number that exists but now governs something else. Because the article exists, the error is easy to miss.

**Three layers of checking.**

1. **Find every article cited** in English or Portuguese ("Article 26", "Art. 50(1)", "artigo 99.º"), and work out which law it belongs to (AI Act, GDPR, DSA…). References to laws with no official text loaded are listed as "not checked".
2. **Compare the claim with the official text.** With the official text loaded (`build_corpus.py`), an AI language model compares the sentence that cites the article with the **full official text of every article** and asks: which article is this sentence really about? No hand-written keyword lists are involved. Without the official text, the tool falls back to article titles and a keyword list.
3. **Optional AI check against the official text.** With an API key, an AI model reads *only* the official text of the cited article and must say whether it supports the claim, **with an exact quotation**. The quotation is then checked word for word: if the words are not in the official text, the AI's answer is marked "not confirmed". This catches what the other layers cannot: the right article used for a wrong statement.

**Which law?** Each citation is assigned to the law named right after it ("Article 22 GDPR"), or the closest law named before it in the sentence, or the main law of the document. Seven EU laws are checked (AI Act, GDPR, DSA, DMA, Data Act, NIS2, Product Liability Directive), in English and Portuguese. National codes, the ECHR and treaties are listed as "not checked".

**Mentions are not claims.** A table cell ("Art. 29"), a heading, a list of sources or a quoted example has nothing to check, so it is shown as "mention only", not as an error.

**What may be missing.** Sentences that state a rule (an obligation, right, prohibition, deadline or sanction) without citing any article are matched against the official text, clause by clause, and the article to cite is suggested with a passage. Articles usually read with the ones cited are listed too.

**Quotations.** When a text puts words of the law in quotation marks (at least eight words), the tool finds the article the sentence attributes them to and looks for the words in its official text, ignoring case, punctuation and the style of quotation marks. An ellipsis ("…", "[…]") means words were left out: the parts around it must appear in that order. The result is *quoted exactly*; *wording differs* (the article has a similar passage, often from an earlier version of the law, shown with the differences marked); *from another article* (the words are in a different article, which is suggested); or *not in the law*. A quotation with no article cited is only reported if it is found in the law, because it may quote someone else, such as a client or a court.

**What you see.**
- **OK**, **outdated number** (it matches the 2021 proposal's numbering), **wrong article**, **does not exist**, or **check manually**, with a "did you mean Article X?" suggestion.
- A **version check**: "2 of 3 citations follow the 2021 proposal's numbering". In other words, which version of the law the AI is relying on.
- The official text of each cited article, one click away.
- Your own decision on each citation, then a **verification record**: date, legal text and version checked, review time, results, and a fingerprint of the text.

**Why it is built this way.**
- **Explainable:** every verdict comes with its reason and similarity score; the AI check must quote the law.
- **Reproducible:** the same text gives the same result, and every result records the tool version.
- **Confidential:** the matching runs on your own computer. Only the optional AI check sends the claim and the public article text to the AI provider.

**What it cannot do.** It checks whether the right article is cited for a claim. It does not check whether the legal analysis is correct. A clear "OK" is not a legal opinion.


## The decision rule, precisely
- **OK**: the cited article is the closest match to the claim, or it is among the 3 closest *and* scores within 25% of the best match.
- **OUTDATED**: not OK, and the article that the 2021 proposal's number became is among the 3 closest and scores higher than the cited one.
- **MISMATCH**: the best match leads the cited article by 25% or more; the best match is suggested.
- **NON_EXISTENT**: the law has no article with that number.
- **NO_CLAIM** (shown as "mention only"): the article is mentioned with nothing checkable.
- A correction is proposed only when the best match is clear (statistical similarity at least 0.14; meaning model 0.42). If the sentence is unclear, the next sentence may confirm the citation but never correct it.
- **UNVERIFIED**: the claim is too vague (best score below the floor) or the gap is too small to decide. Never counted as correct.

Long articles are split into ~500-character passages (the model reads ~128 words at a time); an article's score is its best passage.

## Tests
`python tests/test_checker.py` (or `python -m pytest tests/`) runs 29 unit tests: extraction in English and Portuguese, other laws, annexes, the verdicts, passage matching and the grounded AI check.


## Related articles
For each citation the tool lists up to three provisions commonly read together with the article the claim is about (`data/related.json`, a short hand-made map you can edit), then other articles that strongly match the claim. For the whole answer it lists up to three "possibly missing" articles: ones the wording points to but that are neither cited nor suggested. These are reading suggestions, not verdicts.

## Claims with no citation
Sentences that state a rule of any of the seven laws but cite no article are flagged (`missing_citations` in `checker.py`), clause by clause, with the best-matching article and, when the official-text corpus is loaded, the passage of that article you could quote (`Matcher.best_passage`). OK and corrected citations also get a quotable passage in that mode.
