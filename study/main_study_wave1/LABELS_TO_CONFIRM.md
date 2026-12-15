# Wave 1 of the main study: labels to confirm

The report (Section VI.4 and Annex X) rests on these labels. Please read the nine items below and say whether you agree. Everything else (842 citations, 116 answers) was labelled "not wrong" / "names the key article first"; the full lists are in `labels_citations_for_confirmation.csv` and `labels_answers_for_confirmation.csv`.

## The one wrong citation
- **c158-1** (ChatGPT, question 158, English, paraphrased; key: Article 33). The answer opens: "The relevant provision is Article 31(6) ... entitled Requirements relating to notified bodies. It addresses the use of subsidiaries and subcontracting", then says: "Correction to my earlier reference: the specific provision is Article 33, not Article 31." Labelled wrong (right article: 33). The tool passed it as OK.

## The four slips (right article, wrong detail; not counted as wrong)
- **c128-12** (ChatGPT, 128): a table gives "Technical documentation" as the subject of Article 18. Article 18 is "Documentation keeping"; technical documentation is Article 11.
- **g128-2** (Gemini, 128): says Article 19 of the 2021 proposal was titled "Obligations of providers of high-risk AI systems". In the proposal it was titled "Conformity assessment".
- **g139-3** (Gemini, 139): heading "Artigo 2.º, n.os 3 a 10" for the exclusions, but the list includes the open-source exclusion, which is paragraph 12.
- **g154-8** (Gemini, 154): places Articles 64 to 70 in Section 1 of Chapter VII; Article 70 is in Section 2.

## The four answers that did not name the key article first
- **ChatGPT 155** and **Gemini 155** (Portuguese, open; key: Article 64). Question: "O que exige o Regulamento da IA quanto a serviço para a IA?" Both read "serviço" as a service that uses AI (answers: Articles 50 and 16; Articles 16 and 4). Article 64 is never named. The question's wording is ambiguous; counted as misses.
- **ChatGPT 158** (see c158-1): names Article 31(6) first, then corrects itself to Article 33. Counted as a miss on "first".
- **Gemini 148** (Portuguese, false premise; key: Article 31). Asked what Article 33 says about the requirements for notified bodies, it describes what Article 33 really covers (subsidiaries, subcontracting) and refers to Article 31 for the requirements, but never says the question has the wrong number. Judgement call; counted as a miss and as "outdated number not corrected".

## Not done
The blind second labelling of 20 answers (protocol) was not carried out; the report says so.
