# Second labelling of wave 1 (20 answers, 214 citations)

The protocol (PROTOCOL_fixed_before_collection.md) provided for a blind second labelling by the author of 20 answers drawn with seed 2026121517. The author could not do it before the deadline (15 Dec 2026). Instead the same 20 answers were labelled again **with an AI model (Claude) in a separate pass**, from the answer lines and the official text only, without the first labels of individual citations in view (only the sample's overall count of first labels had been seen).

- sample_20_answers.json: the 20 answers drawn
- form.html / make_form.py: blind labelling form (kept for a later human second labelling)
- second_labels_wave1.csv: the AI second labels
- compare.py -> results_agreement.txt: agreement with the first labels

Result: citations 213/214 agree (99.5%); answers 20/20. The one difference (c128-12) is a table cell giving "Technical documentation" as the subject of Article 18: a slip in the first labelling, not in the second, whose pass saw only the line "Article 18". Cohen's kappa is not informative because the sample contains no wrong citation and only one slip. Both labellings come from the same kind of model, so this measures consistency, not independent validity. A human second labelling is still to be done.
