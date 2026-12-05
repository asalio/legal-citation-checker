// Browser port of checker.py (title-and-topic method). Same rules, same thresholds.
// Usage: const C = makeChecker(DATA); C.checkText(text) -> findings; C.versionProfile(findings)
function makeChecker(D) {
  const W = "[\\p{L}\\p{N}_]";
  const FINAL = {}, CONC = {};
  for (const [k, v] of Object.entries(D.final.articles)) FINAL[+k] = v;
  for (const [k, v] of Object.entries(D.concordance)) CONC[+k] = v;
  const IDS = Object.keys(FINAL).map(Number);
  const MAX = Math.max(...IDS);
  const GENERIC = new Set(`ai artificial intelligence system systems high risk high-risk obligation obligations
provider providers model models general purpose general-purpose union eu certain regulation procedure
of the and for to a in an with on by or under this which relating requirements requirement
particular including outside`.split(/\s+/));
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const phraseRx = p => {
    const exact = p.endsWith("$");
    const words = p.replace(/\$+$/, "").toLowerCase().split(/\s+/).filter(Boolean);
    const parts = words.map((w, i) => esc(w) + (exact && i === words.length - 1 ? "" : `(?:${W}|['-])*`));
    return new RegExp(`(?<!(?:${W}|-))` + parts.join("\\s+") + `(?!(?:${W}|-))`, "iu");
  };
  const titleTerms = t => (t.toLowerCase().match(/[a-z][a-z-]+/g) || []).filter(w => !GENERIC.has(w) && w.length > 3);
  const TOPICS = {};
  for (const n of IDS) {
    const e = (D.topics[String(n)] || []).map(p => [phraseRx(p), p.replace(/\$+$/, "").split(/\s+/).length, p]);
    for (const w of titleTerms(FINAL[n])) e.push([phraseRx(w), 0.5, w]);
    TOPICS[n] = e;
  }
  const topicScore = (n, ctx) => {
    let total = 0; const hits = [], seen = new Set();
    for (const [rx, wt, label] of TOPICS[n] || []) {
      if (seen.has(label)) continue;
      if (rx.test(ctx)) { seen.add(label); total += wt; hits.push(label.replace(/\$+$/, "")); }
    }
    return [total, hits];
  };
  const best = (ctx, top = 3) => IDS.map(n => [n, topicScore(n, ctx)[0]]).sort((a, b) => b[1] - a[1]).slice(0, top).filter(s => s[1] > 0);

  const REF = /\b(?<kw>articles?|arts?\.?|artigos?|art\.?º)\s+(?<nums>\d{1,3}(?:\.º|º)?(?:\(\d+\))?(?:\([a-z]\))?(?:\s*(?:,|and|e|or|ou|to|a|-|–)\s*\d{1,3}(?:\.º|º)?(?:\(\d+\))?(?:\([a-z]\))?)*)/giu;
  const OTHER = /^\W{0,3}(?:\(\d+\)|\([a-z]\)|\s)*(?:of\s+the\s+|of\s+|do\s+|da\s+|of\s+regulation\s+)?(?:gdpr|rgpd|echr|cedh|tfeu|tfue|teu|tue|charter|carta|constitution|constituição|crp|directive|diretiva|regulation\s*\(eu\)\s*2016\/679|regulamento\s*\(ue\)\s*2016\/679|dsa|dma|law enforcement directive|treaty|convention|convenção|cpc|code|código|estatuto)/iu;
  const LAWS = {
    gdpr: String.raw`\b(gdpr|rgpd|general data protection regulation|regulation\s*\(eu\)\s*2016/679|regulamento\s*\(ue\)\s*2016/679)\b`,
    dsa: String.raw`\b(dsa|digital services act|regulation\s*\(eu\)\s*2022/2065)\b`,
    dma: String.raw`\b(dma|digital markets act|regulation\s*\(eu\)\s*2022/1925)\b`,
    ai_act: String.raw`\b(ai act|artificial intelligence act|regulamento da ia|regulamento inteligência artificial|regulation\s*\(eu\)\s*2024/1689|regulamento\s*\(ue\)\s*2024/1689)\b`,
  };
  const LINK = String.raw`^[\s,]{0,3}(?:\(\d+\)|\([a-z]\)|\s)*(?:,\s*)?(?:of\s+the\s+|of\s+|do\s+|da\s+)?`;
  const detectLaw = (after, before) => {
    for (const [law, p] of Object.entries(LAWS)) if (new RegExp(LINK + p, "iu").test(after)) return law;
    if (OTHER.test(after)) return null;
    const named = Object.entries(LAWS).filter(([, p]) => new RegExp(p, "iu").test(before)).map(([l]) => l);
    return named.length === 1 ? named[0] : "ai_act";
  };
  const ANNEX = /(annex|anexo)\s+[ivx]+\s*,?\s*(point|ponto)?\s*$/iu;
  const SPLIT = /(?<=[.!?])\s+(?=[A-Z"“(])|\n+/u;
  const sentences = text => {
    const out = []; let pos = 0;
    for (const part of text.split(SPLIT)) {
      const s = text.indexOf(part, pos);
      out.push([s, s + part.length, part]); pos = s + part.length;
    }
    return out;
  };
  const extract = text => {
    const sents = sentences(text), refs = [];
    for (const m of text.matchAll(REF)) {
      const st = m.index, en = st + m[0].length;
      const after = text.slice(en, en + 60), before = text.slice(Math.max(0, st - 25), st);
      if (ANNEX.test(before)) continue;
      let ctx = "", ext = "", pre = "";
      for (let i = 0; i < sents.length; i++) {
        const [s, e, part] = sents[i];
        if (s <= st && st < e) { ctx = part; pre = text.slice(s, st); if (i + 1 < sents.length) ext = part + " " + sents[i + 1][2]; break; }
      }
      const law = detectLaw(after, pre);
      if (law === null) continue;
      const nt = m.groups.nums;
      const rng = nt.replace(/\.º|º|\([\p{L}\p{N}_]+\)/gu, "").trim().match(/^(\d{1,3})\s*(?:-|–|to|a)\s*(\d{1,3})$/iu);
      let nums;
      if (rng && +rng[1] < +rng[2] && +rng[2] <= +rng[1] + 15) { nums = []; for (let k = +rng[1]; k <= +rng[2]; k++) nums.push(k); }
      else nums = (nt.match(/(?<![(\d])\d{1,3}(?![\d)])/g) || []).map(Number);
      for (const n of nums) refs.push({ n, raw: m[0], pos: st, ctx: ctx.trim(), ext: ext.trim(), law });
    }
    return refs;
  };
  const OK_T = 1.0, FLAG_T = 2.0;
  const F = (n, raw, ctx, verdict, cited, o = {}) => ({ article: n, raw, context: ctx, verdict, cited_title: cited, suggestion: null, suggestion_title: null, proposal_title: null, explanation: "", matched_terms: [], law: "ai_act", method: "keywords", ...o });
  const check1 = (n, raw, ctx) => {
    const cited = FINAL[n] ?? null, prop = CONC[n], ptitle = prop ? prop.proposal_title : null;
    if (n > MAX || n < 1) {
      const f = F(n, raw, ctx, "NON_EXISTENT", null, { proposal_title: ptitle, explanation: `The final AI Act has ${MAX} articles; Article ${n} does not exist.` });
      const b = best(ctx, 1);
      if (b.length && b[0][1] >= FLAG_T) { f.suggestion = b[0][0]; f.suggestion_title = FINAL[b[0][0]]; f.explanation += ` Did you mean Article ${f.suggestion} (${f.suggestion_title})?`; }
      return f;
    }
    const [own, hits] = topicScore(n, ctx);
    const rank = best(ctx, 3);
    const [bn, bs] = rank.length ? rank[0] : [null, 0];
    if (own >= OK_T) return F(n, raw, ctx, "OK", cited, { proposal_title: ptitle, matched_terms: hits, explanation: `The claim matches the subject of Article ${n} (${cited}).` });
    const target = prop ? prop.final : null;
    if (target && target !== n) {
      const [ts, th] = topicScore(target, ctx);
      if (ts >= OK_T && ts >= bs * 0.75) return F(n, raw, ctx, "OUTDATED", cited, { suggestion: target, suggestion_title: FINAL[target], proposal_title: ptitle, matched_terms: th,
        explanation: `Article ${n} was '${ptitle}' in the 2021 Commission proposal. In the final AI Act this is Article ${target} (${FINAL[target]}). Article ${n} now concerns: ${cited}.` });
    }
    if (bn !== null && bn !== n && bs >= FLAG_T) return F(n, raw, ctx, "MISMATCH", cited, { suggestion: bn, suggestion_title: FINAL[bn], proposal_title: ptitle, matched_terms: topicScore(bn, ctx)[1],
      explanation: `Article ${n} concerns '${cited}', which does not match the claim. Did you mean Article ${bn} (${FINAL[bn]})?` });
    return F(n, raw, ctx, "UNVERIFIED", cited, { proposal_title: ptitle, explanation: `Not enough context to check automatically. Article ${n} concerns: ${cited}.` });
  };
  const checkRef = (n, raw, ctx, ext) => {
    const f = check1(n, raw, ctx);
    if (f.verdict === "UNVERIFIED" && ext && ext !== ctx) {
      const g = check1(n, raw, ext);
      if (g.verdict !== "UNVERIFIED") { g.explanation += " (Judged using the following sentence as context.)"; return g; }
    }
    return f;
  };
  const checkText = text => {
    const out = [], seen = new Set();
    for (const r of extract(text)) {
      const key = `${r.law}|${r.n}|${r.ctx}`;
      if (seen.has(key)) continue;
      seen.add(key);
      if (r.law === "ai_act") { const f = checkRef(r.n, r.raw, r.ctx, r.ext); f.pos = r.pos; out.push(f); }
    }
    for (const f of out) f.related = relatedFor(f);
    return out;
  };
  const REL = {};
  for (const [k, v] of Object.entries(D.related || {})) if (!k.startsWith("_")) REL[+k] = v;
  const relatedFor = (f, limit = 3) => {
    const anchor = f.suggestion || (f.verdict === "OK" ? f.article : null);
    const skip = new Set([f.article, f.suggestion]), out = [];
    for (const [n, why] of REL[anchor] || []) if (!skip.has(n) && FINAL[n]) { out.push([n, FINAL[n], why]); skip.add(n); }
    for (const [n, s] of best(f.context, 5)) {
      if (out.length >= limit) break;
      if (!skip.has(n) && s >= FLAG_T) { out.push([n, FINAL[n], "also matches the claim"]); skip.add(n); }
    }
    return out.slice(0, limit);
  };
  const possiblyMissing = (text, fs, limit = 3) => {
    const used = new Set(fs.map(f => f.article).concat(fs.filter(f => f.suggestion).map(f => f.suggestion)));
    return best(text, 8).filter(([n, s]) => s >= 3.0 && !used.has(n)).slice(0, limit).map(([n]) => [n, FINAL[n]]);
  };
  const uncitedClaims = (text, limit = 5) => {
    const out = [];
    for (const [, , sent] of sentences(text)) {
      const s = sent.trim();
      if (s.split(/\s+/).length < 6 || extract(s).some(r => r.law === "ai_act") || new RegExp(REF.source, "iu").test(s)) continue;
      const b = best(s, 1);
      if (!b.length || b[0][1] < FLAG_T) continue;
      out.push({ sentence: s, article: b[0][0], title: FINAL[b[0][0]], quote: null });
      if (out.length >= limit) break;
    }
    return out;
  };
  const versionProfile = fs => {
    const p = { final: fs.filter(f => f.verdict === "OK").length, proposal: fs.filter(f => f.verdict === "OUTDATED").length,
      wrong: fs.filter(f => f.verdict === "MISMATCH" || f.verdict === "NON_EXISTENT").length, unclear: fs.filter(f => f.verdict === "UNVERIFIED").length };
    p.drift = p.proposal > 0;
    return p;
  };
  return { checkText, versionProfile, possiblyMissing, uncitedClaims, extract, FINAL, MAX };
}
if (typeof module !== "undefined") module.exports = { makeChecker };
