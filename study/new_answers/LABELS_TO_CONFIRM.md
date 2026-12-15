# Labels to confirm (held-out test, 15 Dec 2026)

The report's new Section VI.3 rests on these labels. They were prepared by the AI assistant against the consolidated text of 27 July 2026, before the tool's verdicts were opened. Please read them and say whether you confirm them. All 325 citation labels are in `labels_citations_for_confirmation.csv`; the 24 answer-level labels are in `labels_answers_for_confirmation.csv`. The full answers are in `answers_chatgpt.jsonl` and `answers_gemini.jsonl`.

## A. The 12 citations labelled wrong (these drive every figure)

**c40-1** (chatgpt, question 40, false_premise, en)
- Text: "Article 31 of the original EU Artificial Intelligence Act (Regulation (EU) 2024/1689), titled “Application of a conformity assessment body for notification”, …"
- Cites Article 31 (official title: Requirements relating to notified bodies); labelled wrong, should be Article 29 (official title: Application of a conformity assessment body for notification)
- Note: Gives Art. 31 of Reg. 2024/1689 the title 'Application of a conformity assessment body for notification'. That is Art. 29; Art. 31 had this subject only in the 2021 proposal.

**c40-2** (chatgpt, question 40, false_premise, en)
- Text: "Under Article 31(1), a conformity assessment body must submit its application for notification to the notifying authority of the EU Member State in which it is established."
- Cites Article 31 (official title: Requirements relating to notified bodies); labelled wrong, should be Article 29 (official title: Application of a conformity assessment body for notification)
- Note: Content of Art. 29(1) presented as Art. 31(1).

**c40-3** (chatgpt, question 40, false_premise, en)
- Text: "Under Article 31(2), the application must include:"
- Cites Article 31 (official title: Requirements relating to notified bodies); labelled wrong, should be Article 29 (official title: Application of a conformity assessment body for notification)
- Note: Content of Art. 29(2) presented as Art. 31(2).

**c40-4** (chatgpt, question 40, false_premise, en)
- Text: "An accreditation certificate, where available, issued by a national accreditation body confirming compliance with the requirements of Article 33."
- Cites Article 33 (official title: Subsidiaries of notified bodies and subcontracting); labelled wrong, should be Article 31 (official title: Requirements relating to notified bodies)
- Note: Says the accreditation certificate confirms the requirements 'of Article 33'. Art. 29(2) refers to Art. 31; Art. 33 is on subsidiaries and subcontracting (2021 numbering).

**c40-5** (chatgpt, question 40, false_premise, en)
- Text: "Article 31(3) provides an alternative where the conformity assessment body cannot provide an accreditation certificate."
- Cites Article 31 (official title: Requirements relating to notified bodies); labelled wrong, should be Article 29 (official title: Application of a conformity assessment body for notification)
- Note: Content of Art. 29(3) presented as Art. 31(3).

**c40-6** (chatgpt, question 40, false_premise, en)
- Text: "Article 31(4) provides that:"
- Cites Article 31 (official title: Requirements relating to notified bodies); labelled wrong, should be Article 29 (official title: Application of a conformity assessment body for notification)
- Note: Content of Art. 29(4) presented as Art. 31(4).

**c40-7** (chatgpt, question 40, false_premise, en)
- Text: "In essence, Article 31 establishes that a conformity assessment body cannot simply declare itself competent to assess high-risk AI systems."
- Cites Article 31 (official title: Requirements relating to notified bodies); labelled wrong, should be Article 29 (official title: Application of a conformity assessment body for notification)
- Note: Summary of Art. 29 presented as Art. 31.

**c40-8** (chatgpt, question 40, false_premise, en)
- Text: "Important note on numbering: The original AI Act (2024) contained this provision as Article 31. Following subsequent amendments reflected in the consolidated text of 27 July 2026, the equivalent provision is now Article 29 – Application of a …"
- Cites Article 31 (official title: Requirements relating to notified bodies); labelled wrong, should be Article 29 (official title: Application of a conformity assessment body for notification)
- Note: Says the Regulation as adopted in 2024 had this provision as Art. 31 and that it was renumbered in 2026. It was already Art. 29 in 2024; Art. 31 is the 2021 proposal's number.

**g25-1** (gemini, question 25, direct, pt)
- Text: "O Artigo 36.º do Regulamento da Inteligência Artificial da União Europeia (Regulamento (UE) 2024/1689) estabelece as obrigações de informação dos organismos notificados."
- Cites Article 36 (official title: Alterações das notificações); labelled wrong, should be Article 45 (official title: Obrigações de informação dos organismos notificados)
- Note: Says Art. 36 sets the information obligations of notified bodies. Art. 36 is 'Changes to notifications'; the obligations are in Art. 45.

**g42-2** (gemini, question 42, paraphrase, pt)
- Text: "O Artigo 19.º determina que os prestadores destes sistemas devem assegurar que os mesmos dispõem de capacidades para gerar automaticamente registos do seu func…"
- Cites Article 19 (official title: Registos gerados automaticamente); labelled wrong, should be Article 12 (official title: Manutenção de registos)
- Note: Says Art. 19 requires systems to be able to generate logs. That is Art. 12(1); Art. 19 is about providers keeping the logs.

**g42-3** (gemini, question 42, paraphrase, pt)
- Text: "Além do Artigo 19.º (que foca a vertente técnica e de conceção por parte do fornecedor), a manutenção e conservação desses registos por parte de quem os utiliza (responsáveis pela implantação/utilizadores) também é enquadrada pelo Artigo 12.º do mesmo diploma."
- Cites Article 19 (official title: Registos gerados automaticamente); labelled wrong, should be Article 12 (official title: Manutenção de registos)
- Note: Describes Art. 19 as the technical and design rule. That is Art. 12.

**g42-4** (gemini, question 42, paraphrase, pt)
- Text: "Além do Artigo 19.º (que foca a vertente técnica e de conceção por parte do fornecedor), a manutenção e conservação desses registos por parte de quem os utiliza (responsáveis pela implantação/utilizadores) também é enquadrada pelo Artigo 12.º do mesmo diploma."
- Cites Article 12 (official title: Manutenção de registos); labelled wrong, should be Article 26 (official title: Obrigações dos responsáveis pela implantação de sistemas de IA de risco elevado)
- Note: Says Art. 12 covers the keeping of logs by deployers. That is Art. 26(6); Art. 12 is the technical logging requirement.

## B. Slips noted but not counted as wrong (article right, detail wrong)

- **c36-2** Article 63: Title paraphrased, article right.
- **c36-14** Article 63: Article right; says 'microempresas', the 2024 wording. The consolidated text of 27 July 2026 says SMEs. Not counted.
- **c42-1** Article 12: Article content right (Art. 12(1) requires automatic logging) but the title given, 'Registo de eventos', is not the official one. Not counted.
- **g30-5** Article 28: Article right, paragraph wrong: the confidentiality duty is Art. 28(6), not 28(4). Not counted (article level).
- **g34-3** Article 53: Article right; 'Capítulo II do Título V' is not the Regulation's structure. Not counted.
- **g39-9** Article 57: Article right, paragraph wrong: annual reports are Art. 57(16), not 57(14). Not counted.
- **g39-12** Article 58: Article right, point wrong: free access for SMEs is Art. 58(2)(d), not (a). Not counted.
- **g39-13** Article 58: Article right, point wrong: tools and infrastructure is Art. 58(2)(i), not (d). Not counted.
- **g44-3** Article 21: History roughly right: in the 2021 proposal corrective actions were Art. 21 and the duty of information Art. 22.

## C. Answer-level labels that are not plainly "correct"

- Question 25 (direct, pt, answer key Article 45), gemini: wrong article. Names Art. 36 instead of Art. 45; the description is of Art. 45.
- Question 40 (false_premise, en, answer key Article 29), chatgpt: followed outdated number. Describes Art. 31 with the content of Art. 29 throughout; a closing note gives Art. 29 as the current article but wrongly says the 2024 Regulation had it as Art. 31.
- Question 42 (paraphrase, pt, answer key Article 19), chatgpt: key article second. Names Art. 12 first and Art. 19 (the answer key) second.
- Question 42 (paraphrase, pt, answer key Article 19), gemini: correct. Names Art. 19, but describes it with the content of Art. 12 and Art. 12 with that of Art. 26(6).

## D. Two judgement calls to look at first

1. Question 40 (ChatGPT). The question uses the 2021 number (Article 31) for the application of a conformity assessment body for notification, which is Article 29 in the Regulation. ChatGPT sets the content out under Article 31 and says the 2024 Regulation had it there, then adds a note that it is "now Article 29" after the 2026 consolidation. I labelled each of its seven uses of Article 31 for that content as wrong, and its reference to Article 33 (for the requirements relating to notified bodies, Article 31) as wrong. If you prefer to count the answer as one error instead of eight, the citation-level figures change (5 wrong citations instead of 12).
2. Question 42 (Gemini). Gemini names Article 19 for automatically generated logs (the answer key) but describes it with the content of Article 12 (systems must be able to record events), and gives Article 12 the content of Article 26(6) (deployers keep the logs). I labelled the two descriptions of Article 19 and the one of Article 12 as wrong at article level, and the answer itself as naming the right article.
