# Related work, and what is new here

Checked 26 November 2026. Verify each source before citing it in the report.

## 1. Commercial citation checkers (US case law)

Clearbrief, CiteCheck AI (LawDroid), CiteSentinel, CiteProof and Benchly's "Beyond Assure" check briefs for hallucinated **case** citations: whether a case exists, whether its name matches the reporter citation, and whether quotations are accurate. They rely on US case-law databases. Some flag statutes, but none is built around **EU legislation**, version changes of a statute, or Portuguese.

## 2. Research benchmarks on citation verification

- **LePhantomCite** (Princeton CITP, 2026): 1,300 US federal appellate brief excerpts with injected hallucinations, in five categories: non-existent citation, case-name mismatch, incorrect pincite, verbatim misquote, content misrepresentation. Agentic GPT-5 reached about 83% recall. US case law only; statutes and EU law are not addressed.
- **Dahl et al. 2024, "Large Legal Fictions"** and **Magesh et al. 2025, "Hallucination-Free?"**: hallucination rates of general and legal-research LLMs (US case law).
- **Harvey LAB, "Legal Agent Benchmark"** (documentation site "Atlas"): an open-source benchmark of about 1,660 realistic legal tasks with rubrics, for LLM agents doing legal work. It measures task quality broadly, not statutory citation accuracy.

## 3. EU AI Act benchmarks

- **regenold EU AI Act Q&A Challenge** (Virgolin, Haszprunar, Regenold, arXiv 2611.04546): 110 expert questions on Regulation 2024/1689; scores answer and **reference correctness** (loose: article level; strict: sub-level). Findings: neighbouring-article and missing-reference errors are common, and answer correctness correlates only weakly with reference correctness (ρ = 0.18). English only; scoped to the text as of 1 May 2026; renumbering and proposal numbering are not discussed; one annotator plus a reviewer.
- **AI Act Evaluation Benchmark** (Davvetas et al., arXiv 2603.09435): open dataset for risk-level classification, article retrieval, obligation generation and QA, aimed at RAG systems.
- **AIReg-Bench** (arXiv 2510.01474): can LLMs assess whether an AI system complies with the AI Act, against expert labels.

## 4. The gap this project fills

| | Commercial checkers | LePhantomCite | EU AI Act benchmarks | **This project** |
|---|---|---|---|---|
| Statutory (EU legislation) citations | partly | no | yes | **yes** |
| Version drift (2021 proposal → adopted text → amendments) | no | no | no (fixed date) | **yes: detected and labelled** |
| Portuguese as well as English | no | no | no | **yes** |
| Fixes the error, not only measures it | yes | no | no | **yes: "did you mean"** |
| Grounded AI check with a quotation verified word for word | some | agentic search | no | **yes** |
| Explainable, deterministic, runs locally (client confidentiality) | no (cloud) | n/a | n/a | **yes** |
| Auditable verification record | some | no | no | **yes** |
| Linked to the legal duty to verify (doctrinal analysis) | no | policy discussion | no | **yes** |
| Measures review time / benefit for professionals | marketing claims | no | speed only | **yes** |

**In one sentence:** existing tools check whether US *cases* exist, and existing AI Act benchmarks score answers against one fixed text in English; this project detects **which version of an EU statute an AI answer relies on**, corrects it against the official text in English and Portuguese, verifies the AI's own check with an exact quotation, and links the result to what the duty to verify requires.
