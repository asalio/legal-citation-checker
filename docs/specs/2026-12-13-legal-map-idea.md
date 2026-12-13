# Idea: a "legal map" for any text (brainstorm, 13 December 2026)

Status: **idea agreed in conversation, not yet designed or built.** Deferred until after the report is
submitted. Next step: choose how to build it (approaches below), then a short design and a plan.

## Why
Feedback on the tool: a citation checker answers a lawyer's narrow question, not what people need. The
same infrastructure (the official text of each law, matched passage by passage and quoted word for word)
can help companies and individuals understand the law around their situation.

## Who it is for
Companies and individuals dealing with AI and the law: consultancies, firms that build or use AI, people
affected by AI decisions. Deliberately left open: it should help with **any text that is dropped in**.

## What goes in
One box. Drop in or paste anything: a description of a situation in plain words, an e-mail, a contract or
terms of service, an internal policy, an AI-generated answer. The tool works out what kind of text it is.

## What people walk away with
- **For them:** every provision that may apply or support their position, so they see all their options.
- **Against them / limits:** exceptions, derogations ("by way of derogation from…", "shall not apply
  where…") and conditions they may not meet. Found in the official text itself, which names the provision
  each exception limits, not guessed.
- **Companies:** the obligations that apply to their role (e.g. provider or deployer under the AI Act).
- **Individuals:** the rights they may have and who can help (CNPD, consumer centre, a lawyer).
- **Contracts:** each clause next to the provisions it touches; "possible conflict: have it checked" where
  a clause excludes a right or liability the law protects; and **required contents** ticked off where a law
  lists them (e.g. GDPR Art. 28(3) for processor contracts), with the missing items named.
- **The existing checks:** citations and quotations in the text, verified against the official text.

Sketch:

```
Your situation: "The bank's AI refused my loan and won't explain why."
FOR YOU                                   AGAINST YOU / LIMITS
GDPR Art. 22  automated decisions         GDPR Art. 22(2)  exceptions: contract, law, consent
GDPR Art. 15  right of access             AI Act Art. 86  limits in its own text
AI Act Art. 86 right to an explanation
Where to go: CNPD · a lawyer              ⚠ information, not legal advice
```

(Article references in the sketch are illustrations to be checked against the official text when built.)

## Rules (anti-goals)
- Official text only: every provision is shown with its official wording; no invented summaries.
- Information, not advice: "this provision may be relevant; here is what it says", never "you are entitled
  to X". In Portugal legal consultation is reserved to lawyers and solicitors (Lei n.º 49/2004; check the
  exact provision before relying on it).
- Never say a clause *is* illegal; flag possible conflicts for a professional to check.

## Known gaps
- Plain language: the default matcher works with the law's own words; everyday words miss
  ("screen job applicants" vs "deployers of high-risk AI systems").
- Coverage: seven EU laws; everyday disputes (rent, work, consumer purchases) are national law.

## Approaches to decide between (not yet chosen)
1. **Offline only:** the multilingual meaning model plus a published map of everyday phrases to legal terms.
   Private and reproducible; weakest on unusual wording.
2. **Optional AI translator:** an AI model only rewrites the situation in the law's vocabulary; the
   provisions and quotations still come from the official text and are verified word for word. Best on
   plain language; sends the description to a provider, so it stays optional, like the AI check today.
3. **Both:** offline by default, AI translator as an opt-in. (Leaning towards this.)
