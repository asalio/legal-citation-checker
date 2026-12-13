"""
Legal Citation Checker - web app
Start: double-click start_mac.command (Mac) or start_windows.bat (Windows),
       or run:  pip install -r requirements.txt  then  streamlit run app.py
"""

import datetime
import hashlib
import html
import importlib.util
import json
import tempfile
import threading
import time
from pathlib import Path

import streamlit as st

import build_corpus as bc
from checker import (check_text, apply_fixes, detect_lang, guess_default_law, other_law_references,
                     missing_citations, missing_articles, version_profile, CONCORDANCE)
from laws import NAMES, FULL, FULL_PT, LAWS, link
from references import extract_references as extract_general, auto_check
from evaluate import score
from examples import EXAMPLES
from record import record_md, record_html, logo_b64, VERSION, COURSE
from quotes import check_quotations, quote_edits, diff_html, LABEL as QLABEL

HERE = Path(__file__).parent
LOGO = HERE / "assets" / "course_logo.png"

# verdict -> (label, colour, plain-language heading)
V = {
    "OUTDATED": ("Old number", "#c4302b", "Uses the numbering of an earlier draft"),
    "MISMATCH": ("Wrong article", "#c4302b", "This article governs something else"),
    "NON_EXISTENT": ("Does not exist", "#c4302b", "There is no such article"),
    "UNVERIFIED": ("Check by hand", "#9a6200", "Too little context to judge"),
    "OK": ("Matches", "#1f7a4d", "The article matches the claim"),
    "NO_CLAIM": ("Mention only", "#6b7280", "Mentioned without a claim to check"),
}
ATTENTION = ("OUTDATED", "MISMATCH", "NON_EXISTENT")
ORDER = {"OUTDATED": 0, "MISMATCH": 0, "NON_EXISTENT": 0, "UNVERIFIED": 1, "OK": 2, "NO_CLAIM": 3}
VB = {
    "SUPPORTED": ("#1f7a4d", "AI check: supported by the official text"),
    "PARTLY": ("#9a6200", "AI check: partly supported"),
    "NOT_SUPPORTED": ("#c4302b", "AI check: NOT supported by the official text"),
    "UNCONFIRMED": ("#9a6200", "AI check not confirmed (its quotation is not in the text)"),
    "ERROR": ("#6b7280", "AI check failed"),
}

st.set_page_config(page_title="Legal Citation Checker", page_icon=str(LOGO), layout="wide",
                   initial_sidebar_state="collapsed")

# --------------------------------------------------------------------------------------
# Look and feel: the course identity (logo blue #3970ff on white, near-black ink, monospaced labels)
# --------------------------------------------------------------------------------------
st.markdown(f"<style>{(HERE / 'assets' / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def pill(verdict: str) -> str:
    label, colour, _ = V[verdict]
    return f"<span class='pill' style='background:{colour}'>{label}</span>"


# --------------------------------------------------------------------------------------
# Official texts and matchers
# --------------------------------------------------------------------------------------
from semantic import available, load_corpus, Matcher  # noqa: E402


@st.cache_resource(show_spinner="Reading the official text…")
def _matcher(law: str, lang: str, backend: str, stamp: float):
    c = load_corpus(law, lang)
    return Matcher(c, backend=backend) if c else None


def get_matcher(law: str, lang: str, backend: str):
    # `stamp` is when the text file last changed: after an automatic update the new text is read
    # at once, without restarting the app.
    p = HERE / "data" / f"corpus_{law}_{lang}.json"
    return _matcher(law, lang, backend, p.stat().st_mtime if p.exists() else 0.0)


def loaded() -> dict:
    out = {}
    for law, lang in available():
        out.setdefault(law, []).append(lang)
    return out


def corpus_version(law: str, lang: str) -> str:
    c = load_corpus(law, lang)
    return (c or {}).get("legal_version", "") or "official text"


def matchers_for(text: str, backend: str) -> tuple[dict, str]:
    lang = detect_lang(text)
    ms = {}
    for law, langs in loaded().items():
        use = lang if lang in langs else langs[0]
        m = get_matcher(law, use, backend)
        if m:
            ms[law] = m
    return ms, lang


# --------------------------------------------------------------------------------------
# Sidebar: settings that most people never need
# --------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------
# Keeping the laws up to date: a check of the EU catalogue once a day, in the background
# --------------------------------------------------------------------------------------
CHECK_FILE = HERE / "data" / ".update_check.json"


_UPDATING = threading.Lock()


def _check_catalogue() -> None:
    """Ask the EU catalogue for the newest version of each law, then download and install every
    newer official text by itself. A download that fails or looks incomplete changes nothing
    (build_corpus refuses partial texts); it is tried again at the next check."""
    if not _UPDATING.acquire(blocking=False):  # a check is already running
        return
    try:
        try:
            found = bc.versions()
        except Exception:  # noqa: BLE001 - no internet: try again tomorrow
            return
        today = datetime.date.today().isoformat()
        log = json.loads(CHECK_FILE.read_text()) if CHECK_FILE.exists() else {}
        installed = log.get("installed", [])
        for law, lang in bc.outdated({law: v[0] for law, v in found.items()}):
            try:
                r = bc.update(law, lang, found[law])
            except Exception:  # noqa: BLE001 - try again at the next check
                continue
            if r.get("status") == "updated":
                installed.append({"law": law, "lang": lang, "celex": r["celex"], "on": today})
        CHECK_FILE.write_text(json.dumps({"checked": today, "newest": {law: v[0] for law, v in found.items()},
                                          "installed": installed[-20:]}))
    finally:
        _UPDATING.release()


@st.cache_resource(ttl=24 * 3600, show_spinner=False)
def daily_check() -> bool:
    """Start the daily catalogue check once per day; the app never waits for it."""
    last = json.loads(CHECK_FILE.read_text()).get("checked") if CHECK_FILE.exists() else ""
    if last != datetime.date.today().isoformat():
        threading.Thread(target=_check_catalogue, daemon=True).start()
    return True


def version_label(law: str, lang: str) -> str:
    d = bc.version_date(bc.current_celex(law, lang))
    return f"consolidated {datetime.date.fromisoformat(d):%d %b %Y}" if d else "original text"


daily_check()
have = loaded()
with st.sidebar:
    st.markdown("<div class='kicker'>Official texts on this computer</div>", unsafe_allow_html=True)
    for law in LAWS:
        langs = have.get(law, [])
        if langs:
            labels = {lang: version_label(law, lang) for lang in sorted(langs)}
            ver = (next(iter(labels.values())) if len(set(labels.values())) == 1
                   else " · ".join(f"{lang.upper()}: {v}" for lang, v in labels.items()))
            st.markdown(f"✓ **{NAMES[law]}** {' · '.join(l.upper() for l in sorted(langs))}  \n"
                        f"<span class='note'>{ver}</span>", unsafe_allow_html=True)
        else:
            st.markdown(f"– **{NAMES[law]}** not loaded")
    log = json.loads(CHECK_FILE.read_text()) if CHECK_FILE.exists() else {}
    recent = [u for u in log.get("installed", [])
              if u["on"] >= (datetime.date.today() - datetime.timedelta(days=7)).isoformat()]
    if recent:
        st.success("Installed automatically in the last 7 days: " + "; ".join(
            f"{NAMES[u['law']]} ({u['lang'].upper()}) on {datetime.date.fromisoformat(u['on']):%d %b}"
            for u in recent) + ". The versions are listed above.")
    old_texts = bc.outdated(log.get("newest", {}))
    if old_texts:
        # Only shown when the automatic install did not work: no internet, or (as for the DSA and the
        # Data Act in December 2026) the EU catalogue lists a consolidated version but serves no file for it.
        by_law = {}
        for law, lang in old_texts:
            by_law.setdefault(law, []).append(lang.upper())
        st.info("Listed by the EU but not yet downloadable: "
                + ", ".join(f"{NAMES[l]} ({', '.join(sorted(ls))})" for l, ls in sorted(by_law.items()))
                + ". The version shown above is used until then; the app tries again every day.")
        if st.button("Try again now"):
            with st.spinner("Downloading the newest official texts…"):
                for law, lang in old_texts:
                    bc.update(law, lang)
            st.rerun()
    if log:
        st.caption(f"Checked on {datetime.date.fromisoformat(log['checked']):%d %b %Y}. New versions of these "
                   "laws are downloaded and installed automatically, once a day.")
    if st.button("Check for new versions now"):
        with st.spinner("Asking the EU Publications Office and installing any new versions…"):
            _check_catalogue()
        st.rerun()
    has_model = importlib.util.find_spec("sentence_transformers") is not None
    method = st.radio("Matching method", ["Statistical (fast, recommended)", "Meaning model (multilingual)"],
                      index=0, disabled=not has_model,
                      help="Statistical matching compares words with the official text, together with the article "
                           "titles. The meaning model compares meaning across English and Portuguese; it needs the "
                           "optional install (requirements-ai.txt).")
    backend = "embeddings" if method.startswith("Meaning") and has_model else "tfidf"
    with st.expander("Update or add an official text"):
        law_dl = st.selectbox("Law", list(LAWS), format_func=lambda k: NAMES[k])
        lang_dl = st.radio("Language", ["en", "pt"], horizontal=True, format_func=str.upper)
        if st.button("Download from the EU Publications Office"):
            with st.spinner("Downloading…"):
                try:
                    r = bc.build(bc.download(law_dl, lang_dl), law_dl, lang_dl,
                                 f"Official Journal text, downloaded {datetime.date.today().isoformat()}",
                                 "Publications Office / EUR-Lex")
                    if "error" in r:
                        st.error(r["error"])
                    else:
                        st.cache_resource.clear()
                        st.success(f"{r['articles']} articles loaded.")
                except RuntimeError as e:
                    st.error(str(e))
        st.caption("New consolidated versions are installed automatically. If that does not work (for example "
                   "without internet access on this computer), save the text from EUR-Lex and upload it here.")
        up_c = st.file_uploader("Saved EUR-Lex page (HTML or text)", type=["html", "htm", "txt"])
        if up_c is not None:
            ver = st.text_input("Which version is it?", placeholder="e.g. consolidated text of 27 July 2026")
            if st.button("Load this text"):
                r = bc.build(up_c.getvalue().decode("utf-8", errors="ignore"), law_dl, lang_dl, ver, up_c.name)
                if "error" in r:
                    st.error(r["error"])
                else:
                    st.cache_resource.clear()
                    st.success(f"{r['articles']} articles loaded.")
    st.markdown("<div class='kicker' style='margin-top:14px'>Optional AI check</div>", unsafe_allow_html=True)
    api_key = st.text_input("Anthropic API key", type="password",
                            help="An AI model reads only the official text of each cited article and must quote it. "
                                 "Only the sentence and the public article text are sent. Kept for this session only.")
    use_ai = st.checkbox("Ask the AI to confirm each citation with a quotation", value=False, disabled=not api_key)
    st.caption(f"Version {VERSION} · matching runs on this computer; your document is not uploaded anywhere.")

# --------------------------------------------------------------------------------------
# Header
# --------------------------------------------------------------------------------------
st.markdown(f"""
<div class="hero">
  {'<img alt="University of Lisbon · AI in Legal Practice and its Regulation" src="data:image/png;base64,' + logo_b64() + '">' if LOGO.exists() else ''}
  <div>
    <div class="t">Legal Citation Checker</div>
    <div class="s">Before you send, file or sign a text drafted with AI: check that every article it cites says what
    the text claims, against the official text of the law. Get the fixes and a record of your check.</div>
  </div>
</div>
<div class="note">{COURSE} · Asal Ochyan</div>
""", unsafe_allow_html=True)

t_check, t_find, t_ask, t_why, t_more = st.tabs(
    ["① Check a document", "② Find the right article", "③ Ask an AI the safe way", "Why check?", "More"])


# --------------------------------------------------------------------------------------
# helpers for the results
# --------------------------------------------------------------------------------------
def marked_html(text: str, findings: list, order: dict) -> str:
    spans = sorted([(f.start, f.end, order[i], V[f.verdict][1]) for i, f in enumerate(findings) if f.start >= 0],
                   key=lambda x: x[0])
    out, pos = [], 0
    for s0, e0, num, colour in spans:
        if s0 < pos:
            continue
        out.append(html.escape(text[pos:s0]))
        out.append(f"<mark style='--c:{colour}'>{html.escape(text[s0:e0])}</mark><sup style='--c:{colour}'>{num}</sup>")
        pos = e0
    out.append(html.escape(text[pos:]))
    return "<div class='doc'>" + "".join(out) + "</div>"


# --------------------------------------------------------------------------------------
# ① Check a document
# --------------------------------------------------------------------------------------
# a shareable demo link: ?example=AI Act memo opens the app with that example already checked
_ex = st.query_params.get("example")
if _ex in EXAMPLES and st.session_state.get("_ex_loaded") != _ex:
    st.session_state.update(text_in=EXAMPLES[_ex], source=f"Example: {_ex}", _ex_loaded=_ex, _autorun=True)
    st.session_state.pop("findings", None)

with t_check:
    st.markdown("<div class='kicker'>Step 1 · Your text</div>", unsafe_allow_html=True)
    src_l, src_r = st.columns([3, 2], gap="large")
    with src_r:
        up = st.file_uploader("Upload a document", type=["pdf", "docx", "txt", "md"],
                              help="PDF, Word or text. It is read on this computer only.")
        st.caption("Or try an example:")
        ex_cols = st.columns(2)
        for k, name in enumerate(EXAMPLES):
            if ex_cols[k % 2].button(name, key=f"ex{k}", use_container_width=True):
                st.session_state["text_in"] = EXAMPLES[name]
                st.session_state["source"] = f"Example: {name}"
                st.session_state.pop("findings", None)
    if up is not None and st.session_state.get("upload_name") != up.name + str(up.size):
        from documents import read_upload
        try:
            st.session_state["text_in"] = read_upload(up.name, up.getvalue())
            st.session_state["source"] = up.name
            st.session_state["upload_name"] = up.name + str(up.size)
            st.session_state.pop("findings", None)
        except ValueError as e:
            st.error(str(e))
    with src_l:
        text = st.text_area("Paste the text (English or Portuguese)", key="text_in", height=230,
                            placeholder="e.g. Under Article 52 of the AI Act, providers must inform users that they are "
                                        "talking to a chatbot…")
    with st.expander("Options"):
        o1, o2 = st.columns(2)
        dl_opts = ["auto"] + list(LAWS)
        default_choice = o1.selectbox("Citations that name no law refer to", dl_opts,
                                      format_func=lambda k: "Detect from the text" if k == "auto" else NAMES[k])
        prior = o2.text_area("Your own first assessment (goes into the record)", height=68,
                             help="Writing down what you expect before checking makes the record more useful.")

    go = st.button("Check citations", type="primary", disabled=not (text or "").strip()) or st.session_state.pop("_autorun", False)
    if go:
        with st.spinner("Comparing every citation with the official text…"):
            ms, lang = matchers_for(text, backend)
            dflt = guess_default_law(text) if default_choice == "auto" else default_choice
            fs = check_text(text, ms, default_law=dflt)
        st.session_state.update(findings=fs, checked_text=text, t0=time.time(), ai={}, lang=lang, dflt=dflt,
                                run=st.session_state.get("run", 0) + 1, backend_used=backend)

    findings = st.session_state.get("findings")
    if findings is not None and st.session_state.get("checked_text") == text:
        run = st.session_state["run"]
        ms, lang = matchers_for(text, st.session_state.get("backend_used", backend))
        if use_ai and api_key:
            from verifier import verify
            with st.spinner("The AI is reading the official text of each cited article…"):
                for i, f in enumerate(findings):
                    art = ms.get(f.law) and ms[f.law].article(f.article)
                    if art and i not in st.session_state["ai"] and f.verdict != "NO_CLAIM":
                        st.session_state["ai"][i] = verify(f.context, f.article, art["title"], art["text"],
                                                           law=NAMES.get(f.law, f.law), api_key=api_key)
        ai = st.session_state.get("ai", {})
        idx = sorted(range(len(findings)), key=lambda i: (ORDER[findings[i].verdict], findings[i].start))
        number = {i: k + 1 for k, i in enumerate(sorted(range(len(findings)), key=lambda i: findings[i].start))}
        att = [i for i in idx if findings[i].verdict in ATTENTION or ai.get(i, {}).get("verdict") == "NOT_SUPPORTED"]
        unv = [i for i in idx if findings[i].verdict == "UNVERIFIED" and i not in att]
        ok = [i for i in idx if findings[i].verdict == "OK" and i not in att]
        nc = [i for i in idx if findings[i].verdict == "NO_CLAIM"]
        uncited = missing_citations(text, ms, st.session_state.get("dflt"))
        left_out = missing_articles(text, findings, ms, limit=4,
                                    exclude={(u["law"], u["article"]) for u in uncited})
        others = other_law_references(text)
        quotes = check_quotations(text, ms, st.session_state.get("dflt"))
        q_bad = [j for j, q in enumerate(quotes) if q.verdict != "QUOTED_EXACTLY"]
        q_ok = [j for j, q in enumerate(quotes) if q.verdict == "QUOTED_EXACTLY"]

        st.markdown("<div class='kicker' style='margin-top:18px'>Step 2 · What the check found</div>",
                    unsafe_allow_html=True)
        judged = len(findings) - len(nc)
        if not findings:
            st.info("No article citations found in this text.")
        else:
            if att:
                st.markdown(f"<p class='verdict-line' style='color:var(--red)'>{len(att)} of {judged} citation(s) "
                            f"need attention before this text is used.</p>", unsafe_allow_html=True)
            elif unv:
                st.markdown(f"<p class='verdict-line' style='color:var(--amber)'>No wrong citations found; "
                            f"{len(unv)} need a look by hand.</p>", unsafe_allow_html=True)
            else:
                st.markdown("<p class='verdict-line' style='color:var(--ok)'>Every citation matches the official "
                            "text.</p>", unsafe_allow_html=True)
            st.markdown(f"""<div class="sumbar">
<div><b style="color:var(--red)">{len(att)}</b><span>wrong or outdated</span></div>
<div><b style="color:var(--amber)">{len(unv)}</b><span>check by hand</span></div>
<div><b style="color:var(--ok)">{len(ok)}</b><span>match the official text</span></div>
<div><b style="color:var(--blue)">{len(uncited) + len(left_out)}</b><span>possibly missing</span></div></div>""", unsafe_allow_html=True)
            if quotes:
                colour = "var(--red)" if q_bad else "var(--ok)"
                st.markdown(f"<p style='color:{colour};font-weight:600;margin:0 0 8px'>Quotations: {len(quotes)} "
                            f"checked · {len(q_ok)} quoted exactly · {len(q_bad)} not word for word as in the law"
                            "</p>", unsafe_allow_html=True)
            vp = version_profile(findings)
            if vp["drift"]:
                st.warning(f"**Version drift.** This text partly relies on the 2021 draft of the AI Act. {vp['summary']}")
            laws_used = sorted({NAMES[f.law] for f in findings})
            st.caption(f"Laws detected: {', '.join(laws_used)} · language: {lang.upper()} · method: "
                       f"{'meaning model' if st.session_state.get('backend_used') == 'embeddings' else 'statistical'} "
                       "+ article titles")

            with st.expander("Show the text with the citations marked", expanded=len(text) < 2500):
                st.markdown(marked_html(text, findings, number), unsafe_allow_html=True)

            if att:
                b1, b2 = st.columns([1, 3])
                if b1.button("Accept all suggested fixes"):
                    for i in att:
                        if findings[i].suggestion:
                            st.session_state[f"dec{run}_{i}"] = "Accept the fix"
                    st.rerun()
                b2.caption("Or decide one by one below. Nothing changes in your text until you accept.")

        decisions = {}

        def card(i):
            f = findings[i]
            label, colour, heading = V[f.verdict]
            v = ai.get(i)
            if v and v["verdict"] == "NOT_SUPPORTED" and f.verdict == "OK":
                colour = "#c4302b"
            lawname = FULL.get(f.law, f.law)
            fix = ""
            if f.suggestion and f.verdict in ATTENTION:
                fix = (f"<p class='fix'><s>Article {f.article}</s> → <b>Article {f.suggestion}</b> · "
                       f"{html.escape(f.suggestion_title or '')}</p>")
            quote = f"<div class='quote'>“{html.escape(f.quote)}”</div>" if f.quote else ""
            st.markdown(f"""<div class="card" style="--c:{colour}">
<div class="h"><span class="cit">[{number[i]}] {html.escape(f.raw)}</span>{pill(f.verdict)}
<span class="law">{html.escape(lawname)}</span></div>
<blockquote>{html.escape(f.context)}</blockquote>
<div><b>{heading}.</b> {html.escape(f.explanation)}</div>{fix}{quote}</div>""", unsafe_allow_html=True)
            c1, c2 = st.columns([3, 2])
            with c1:
                if v:
                    vc, vl = VB.get(v["verdict"], VB["ERROR"])
                    st.markdown(f"<span class='pill' style='background:{vc}'>{vl}</span>", unsafe_allow_html=True)
                    if v.get("quote") and v.get("quote_verified"):
                        st.markdown(f"Official text: *“{v['quote']}”* ✓ found word for word")
                    st.caption(v.get("reason", ""))
                m = ms.get(f.law)
                target = f.suggestion or f.article
                art = m.article(target) if m else None
                if art:
                    with st.expander(f"Read Article {target} – {art['title']}"):
                        st.write(art["text"][:4000] + ("…" if len(art["text"]) > 4000 else ""))
                        st.markdown(f"[Open the official text]({link(f.law, target)})")
                if f.related:
                    st.caption("Also read: " + "; ".join(f"Art. {n} {t}" for n, t, _ in f.related))
            with c2:
                if f.verdict in ATTENTION and f.suggestion:
                    opts = ["Accept the fix", "Keep as it is", "Unsure"]
                else:
                    opts = ["Confirmed", "Needs a change", "Unsure"]
                d = st.radio("Your decision", opts, index=None, key=f"dec{run}_{i}", horizontal=True)
                note = st.text_input("Note", key=f"note{run}_{i}", label_visibility="collapsed",
                                     placeholder="Note (optional)")
                decisions[i] = (d or "Not reviewed", note)

        if att:
            st.markdown(f"#### Needs attention ({len(att)})")
            for i in att:
                card(i)
        if unv:
            st.markdown(f"#### Check by hand ({len(unv)})")
            st.caption("The sentence gives too little for an automatic verdict. Read the article and decide.")
            for i in unv:
                card(i)
        q_decisions = {}

        def quote_card(j):
            q = quotes[j]
            colour = {"QUOTED_EXACTLY": "#1f7a4d", "WORDING_DIFFERS": "#9a6200"}.get(q.verdict, "#c4302b")
            where = f"Article {q.cited_article}" if q.cited_article else "no article cited"
            official = ""
            if q.official:
                official = (f"<div style='margin-top:6px'><b>Official text of Article {q.found_article}:</b></div>"
                            f"<div class='quote qdiff'>{diff_html(q)}</div>")
            st.markdown(f"""<div class="card" style="--c:{colour}">
<div class="h"><span class="cit">“{html.escape(q.quote[:70])}{'…' if len(q.quote) > 70 else ''}”</span>
<span class='pill' style='background:{colour}'>{QLABEL[q.verdict]}</span>
<span class="law">{html.escape(NAMES.get(q.law, q.law))} · {where}</span></div>
<blockquote>{html.escape(q.sentence)}</blockquote>
<div>{html.escape(q.explanation)}</div>{official}</div>""", unsafe_allow_html=True)
            c1, c2 = st.columns([3, 2])
            with c1:
                m = ms.get(q.law)
                art = m.article(q.found_article) if m and q.found_article else None
                if art:
                    with st.expander(f"Read Article {q.found_article} – {art['title']}"):
                        st.write(art["text"][:4000] + ("…" if len(art["text"]) > 4000 else ""))
                        st.markdown(f"[Open the official text]({link(q.law, q.found_article)})")
                if any(op != "equal" for op, _, _ in q.diff):
                    st.caption("Struck through: in the quotation, not in the law. Underlined: in the law, not in "
                               "the quotation.")
            with c2:
                opts = {"WORDING_DIFFERS": ["Use the official wording", "Keep as it is", "Unsure"],
                        "FROM_ANOTHER_ARTICLE": [f"Cite Article {q.found_article} instead", "Keep as it is", "Unsure"],
                        }.get(q.verdict, ["Confirmed", "Needs a change", "Unsure"])
                d = st.radio("Your decision", opts, index=None, key=f"qdec{run}_{j}", horizontal=True)
                note = st.text_input("Note", key=f"qnote{run}_{j}", label_visibility="collapsed",
                                     placeholder="Note (optional)")
                q_decisions[j] = (d or "Not reviewed", note)

        if q_bad:
            st.markdown(f"#### Quotations that are not word for word ({len(q_bad)})")
            st.caption("Words put in quotation marks are compared with the official text of the article they are "
                       "attributed to, word for word.")
            for j in q_bad:
                quote_card(j)
        if q_ok:
            with st.expander(f"Quotations found word for word ({len(q_ok)})", expanded=not q_bad and len(q_ok) <= 4):
                for j in q_ok:
                    quote_card(j)
        if uncited or left_out:
            st.markdown(f"#### What may be missing ({len(uncited) + len(left_out)})")
            st.caption("Rules the text states without citing an article, and articles it may have left out. "
                       "Suggestions to read, not verdicts.")
            for u in uncited:
                q = f"<div class='quote'>“{html.escape(u['quote'])}”</div>" if u["quote"] else ""
                said = html.escape(u["sentence"])
                if u.get("clause") and u["clause"] != u["sentence"]:
                    said = said.replace(html.escape(u["clause"]), f"<u>{html.escape(u['clause'])}</u>", 1)
                st.markdown(f"<div class='card' style='--c:var(--blue)'><div class='h'>"
                            f"<span class='pill' style='background:var(--blue)'>No citation</span>"
                            f"<span class='law'>{html.escape(FULL[u['law']])}</span></div><blockquote>{said}"
                            f"</blockquote><div>This states a rule but cites no article. Consider citing "
                            f"<b>Article {u['article']}</b> · {html.escape(u['title'])}</div>{q}</div>",
                            unsafe_allow_html=True)
            if left_out:
                rows_lo = "".join(f"<li><b>Article {a['article']} {html.escape(NAMES[a['law']])}</b> · "
                                  f"{html.escape(a['title'])} <span class='note'>({html.escape(a['why'])})</span></li>"
                                  for a in left_out)
                st.markdown(f"<div class='card' style='--c:var(--blue)'><div class='h'>"
                            f"<span class='pill' style='background:var(--blue)'>Possibly left out</span></div>"
                            f"<ul style='margin:8px 0 10px'>{rows_lo}</ul></div>", unsafe_allow_html=True)
        if ok:
            with st.expander(f"Citations that match the official text ({len(ok)})", expanded=not att and len(ok) <= 6):
                for i in ok:
                    card(i)
        if nc:
            with st.expander(f"Mentioned without a claim to check ({len(nc)})"):
                st.caption("Table cells, headings, lists of sources and quoted examples. Listed for completeness.")
                st.write(", ".join(f"[{number[i]}] Art. {findings[i].article} {NAMES[findings[i].law]}" for i in nc))
        if others:
            with st.expander(f"Not checked: other laws ({len(others)})"):
                st.caption("National codes, the ECHR and other laws are outside the tool. Check these yourself.")
                for s in others[:40]:
                    st.markdown(f"- {s[:300]}")
        if findings or uncited or quotes:

            # ---------------- Step 3: corrected text + record ----------------
            st.markdown("<div class='kicker' style='margin-top:22px'>Step 3 · Corrected text and record</div>",
                        unsafe_allow_html=True)
            accepted = {i for i, (d, _) in decisions.items() if d == "Accept the fix"}
            q_choice = {j: ("wording" if d.startswith("Use the official") else "citation")
                        for j, (d, _) in q_decisions.items() if d.startswith(("Use the official", "Cite Article"))}
            fixed, changes = apply_fixes(text, findings, accepted, extra=quote_edits(text, quotes, q_choice))
            r1, r2 = st.columns(2, gap="large")
            with r1:
                st.markdown("**Corrected text**")
                if changes:
                    st.markdown("\n".join(f"- {c}" for c in changes))
                    st.download_button("Download corrected text", fixed, "corrected_text.txt", type="primary")
                    with st.expander("Preview"):
                        st.text(fixed[:6000])
                else:
                    st.caption("Accept a suggested fix, or choose the official wording for a quotation, and the "
                               "corrected text appears here.")
            with r2:
                st.markdown("**Verification record**")
                m1, m2 = st.columns(2)
                matter = m1.text_input("Matter / file reference")
                reviewer = m2.text_input("Reviewer")
                conclusion = st.text_area("Your conclusion", height=68)
                pending = sum(d == "Not reviewed" for d, _ in decisions.values())
                if pending:
                    st.caption(f"{pending} citation(s) not yet reviewed by you (shown as 'Not reviewed').")
                used = sorted({(f.law) for f in findings})
                lang_used = st.session_state.get("lang", "en")
                versions = "; ".join(f"{NAMES[l]} ({lang_used.upper()}): {corpus_version(l, lang_used if lang_used in have.get(l, []) else 'en')}"
                                     for l in used if l in have) or "article titles only"
                meta = {"matter": matter, "reviewer": reviewer,
                        "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "source": st.session_state.get("source", "pasted text"), "versions": versions,
                        "method": ("meaning model" if st.session_state.get("backend_used") == "embeddings"
                                   else "statistical") + " matching against the official text, plus article titles"
                                  + ("; AI check with verified quotation" if ai else ""),
                        "minutes": (time.time() - st.session_state.get("t0", time.time())) / 60,
                        "digest": hashlib.sha256(text.encode("utf-8")).hexdigest(), "prior": prior}
                rows = []
                for i in sorted(decisions, key=lambda i: number[i]):
                    f = findings[i]
                    d, note = decisions[i]
                    rows.append([number[i], f.raw, NAMES[f.law], V[f.verdict][0],
                                 f"Art. {f.suggestion}" if f.suggestion and f.verdict in ATTENTION else "",
                                 ai.get(i, {}).get("verdict", "-"), d, note])
                quote_rows = [[j + 1, q.quote[:120] + ("…" if len(q.quote) > 120 else ""),
                               f"Art. {q.cited_article}" if q.cited_article else "-", QLABEL[q.verdict],
                               f"Art. {q.found_article}" if q.found_article else "-", *q_decisions.get(j, ("Not reviewed", ""))]
                              for j, q in enumerate(quotes)]
                md = record_md(meta, rows, uncited, changes, conclusion, quote_rows)
                d1, d2 = st.columns(2)
                d1.download_button("Record (printable page)", record_html(md), "verification_record.html",
                                   mime="text/html", use_container_width=True)
                d2.download_button("Record (Markdown)", md, "verification_record.md", use_container_width=True)
                st.caption("Open the printable page and print it to PDF to file it with the matter.")

# --------------------------------------------------------------------------------------
# ② Find the right article
# --------------------------------------------------------------------------------------
with t_find:
    st.markdown("<div class='kicker'>Which article says this? · What does this article say?</div>",
                unsafe_allow_html=True)
    if not have:
        st.warning("No official text is loaded. Use the sidebar to download one.")
    else:
        f1, f2 = st.columns([1, 3])
        law_f = f1.selectbox("Law", [l for l in LAWS if l in have], format_func=lambda k: NAMES[k], key="law_f")
        lang_f = f1.radio("Language", sorted(have[law_f]), horizontal=True, format_func=str.upper, key="lang_f")
        q = f2.text_input("Describe the rule you are looking for, or type an article number",
                          placeholder="e.g. fundamental rights impact assessment · right to data portability · 26")
        m = get_matcher(law_f, lang_f, backend)
        if q.strip() and m:
            qs = q.strip().lower().removeprefix("article").removeprefix("art.").removeprefix("artigo").strip(" .º")
            if qs.isdigit():
                hits = [int(qs)]
            else:
                sc = m.scores(q)
                hits = sorted(sc, key=sc.get, reverse=True)[:5]
            for k, n in enumerate(hits):
                a = m.article(n)
                if not a:
                    st.error(f"The {NAMES[law_f]} has no Article {n}.")
                    continue
                hist = ""
                if law_f == "ai_act":
                    was = [p for p, e in CONCORDANCE.items() if e.get("final") == n and p != n]
                    old = CONCORDANCE.get(n, {})
                    if was:
                        hist += f"In the 2021 proposal this was Article {', '.join(map(str, was))}. "
                    if old.get("final") and old["final"] != n:
                        hist += f"Careful: Article {n} of the 2021 proposal ({old['proposal_title']}) is now Article {old['final']}."
                best = m.best_passage(q, n) if not qs.isdigit() else None
                st.markdown(f"""<div class="card" style="--c:{'var(--blue)' if k == 0 else 'var(--rule)'}">
<div class="h"><span class="cit">Article {n}</span><span class="law">{html.escape(NAMES[law_f])}</span></div>
<div style="font-weight:600;font-size:17px;margin:4px 0">{html.escape(a['title'])}</div>
{f"<div class='quote'>“{html.escape(best)}”</div>" if best else ''}
{f"<p class='note'>{html.escape(hist)}</p>" if hist else ''}</div>""", unsafe_allow_html=True)
                with st.expander(f"Full text of Article {n}"):
                    st.write(a["text"])
                    st.markdown(f"[Open the official text]({link(law_f, n, lang_f)})")
            if not qs.isdigit():
                st.caption("Ranked by how closely each article's official text matches your words. Read before citing.")

# --------------------------------------------------------------------------------------
# ③ Ask an AI the safe way
# --------------------------------------------------------------------------------------
with t_ask:
    st.markdown("<div class='kicker'>Ground · Quote · Check</div>", unsafe_allow_html=True)
    st.markdown("Most citation errors start with the question. This builds a prompt that gives the assistant the "
                "**official text** of the relevant articles and makes it **quote** what it relies on. Paste the "
                "prompt into ChatGPT, Claude, Copilot or any assistant, then bring the answer back to "
                "**① Check a document**.")
    if have:
        a1, a2 = st.columns([1, 3])
        law_a = a1.selectbox("Law", [l for l in LAWS if l in have], format_func=lambda k: NAMES[k], key="law_a")
        lang_a = a1.radio("Language of the answer", ["en", "pt"], horizontal=True, format_func=str.upper, key="lang_a")
        question = a2.text_area("Your question", height=90, key="ask_q",
                                placeholder="e.g. What must a law firm do before using an AI tool to screen job applicants?")
        n_art = a2.slider("Official articles to include", 0, 6, 3,
                          help="The most relevant articles are found automatically and pasted into the prompt.")
        if question.strip():
            use_lang = lang_a if lang_a in have[law_a] else sorted(have[law_a])[0]
            m = get_matcher(law_a, use_lang, backend)
            sc = m.scores(question) if m else {}
            top = sorted(sc, key=sc.get, reverse=True)[:n_art]
            ver = corpus_version(law_a, use_lang)
            grounding = "\n\n".join(f"--- Article {n}: {m.article(n)['title']} ---\n{m.article(n)['text'][:3000]}"
                                    for n in top)
            if lang_a == "pt":
                prompt = (f"Responda à pergunta abaixo sobre: {FULL_PT[law_a]}, na versão: {ver}.\n\nRegras:\n"
                          "1. Indique o número do artigo para cada regra que afirmar, segundo a numeração do texto "
                          "adotado em vigor (não a de propostas ou projetos anteriores).\n"
                          "2. Depois de cada citação, transcreva entre aspas as palavras exatas do artigo que a sustentam.\n"
                          "3. Se não tiver a certeza do número do artigo, escreva \"número do artigo incerto\" em vez de adivinhar.\n"
                          "4. Baseie-se apenas no texto oficial abaixo, quando fornecido; diga se a resposta exigir outros artigos.\n\n"
                          f"Pergunta: {question.strip()}")
                if top:
                    prompt += "\n\nTexto oficial dos artigos mais relevantes:\n\n" + grounding
            else:
                prompt = (f"Answer the question below about the {FULL[law_a]}, version: {ver}.\n\nRules:\n"
                          "1. Give the article number for every rule you state, using the numbering of the adopted text "
                          "in force (not that of earlier proposals or drafts).\n"
                          "2. After each citation, quote in quotation marks the exact words of the article that support it.\n"
                          "3. If you are not sure of an article number, write \"article number uncertain\" instead of guessing.\n"
                          "4. Rely only on the official text below where it is provided; say so if the answer needs other articles.\n\n"
                          f"Question: {question.strip()}")
                if top:
                    prompt += "\n\nOfficial text of the most relevant articles:\n\n" + grounding
            st.markdown("**Your prompt** (copy with the button in the corner)")
            st.code(prompt, language=None, wrap_lines=True)
            if top:
                st.caption("Included: " + "; ".join(f"Art. {n} – {m.article(n)['title']}" for n in top))

# --------------------------------------------------------------------------------------
# Why check?
# --------------------------------------------------------------------------------------
with t_why:
    w1, w2 = st.columns([3, 2], gap="large")
    with w1:
        st.markdown("""
### A wrong article looks right
AI assistants cite real articles. When the article number is wrong, nothing on the page shows it: the article
exists, so a quick look confirms the error. The AI Act was renumbered between the 2021 proposal (85 articles) and
Regulation (EU) 2024/1689 (113 articles), and amended again in 2026. An assistant trained on the old texts will
cite **Article 52** for chatbot transparency (now **Article 50**), **Article 29** for deployers (now **Article 26**)
and **Article 71** for fines (now **Article 99**).

### Who it is for, and when
| You are | The moment | The usual error |
|---|---|---|
| A lawyer | before a compliance memo or client e-mail goes out | old AI Act numbers; GDPR rights mixed up |
| A litigator | before a submission is filed | an article cited for a rule it does not contain |
| A judge or judicial assistant | before a decision is signed | a wrong number in otherwise sound reasoning |
| In-house counsel | before a policy is adopted | a duty stated with no source |

### Why a record helps
Under Portuguese law a lawyer's liability to the client is contractual and **fault is presumed**
(Código Civil, Art. 799). If advice turns out to rest on a wrong article, the lawyer must show diligence.
A dated record of what was checked, against which version of the law, is that proof. Courts in England,
the United States and France already expect authorities to be checked, and the Conselho Superior da
Magistratura (April 2026) asks judges to review AI output critically. This tool is one way to do it, and
to show that it was done.
""")
    with w2:
        img = HERE / "data" / "moved_articles.png"
        if img.exists():
            st.image(str(img), caption="Where the AI Act's articles moved between the 2021 proposal and the adopted text")
        st.markdown("""
**What it checks:** whether each cited article governs what the sentence says, against the official text,
for the AI Act, GDPR, DSA, DMA, Data Act, NIS2 and the Product Liability Directive, in English and Portuguese.

**What it does not check:** the legal analysis. A matching article can still be applied wrongly. National
codes and case law are listed but not checked.

**Privacy:** the matching runs on your computer. Nothing leaves it unless you switch on the optional AI check.
""")

# --------------------------------------------------------------------------------------
# More: other references, research, how it works
# --------------------------------------------------------------------------------------
with t_more:
    sub1, sub2, sub3 = st.tabs(["Other legal references", "Research (evaluation)", "How it works"])
    with sub1:
        st.write("Find other legal references (EU legislation, CJEU cases, ECLI, ECtHR applications, quotations) "
                 "with links to the official sources.")
        t2 = st.text_area("Text", height=160, key="refs_text")
        if st.button("Find references", disabled=not t2.strip()):
            refs = extract_general(t2)
            for r in refs:
                r["Automatic check"] = auto_check(r)
            st.dataframe([{"Type": r["type"], "Reference": r["reference"], "Automatic check": r["Automatic check"],
                           "Link": r["link"]} for r in refs],
                         column_config={"Link": st.column_config.LinkColumn("Link")}, hide_index=True)
    with sub2:
        st.write("For the study: upload an annotation sheet created with `python evaluate.py annotate ...` "
                 "and filled in by hand. The app computes error rates, the checker's and the AI check's performance, "
                 "and review time per condition.")
        up2 = st.file_uploader("Annotation CSV", type="csv")
        if st.button("Load demo (synthetic data)"):
            st.session_state["eval_path"] = str(HERE / "tests" / "demo_annotation.csv")
        if up2 is not None:
            tmp = Path(tempfile.gettempdir()) / "annotation_upload.csv"
            tmp.write_bytes(up2.getvalue())
            st.session_state["eval_path"] = str(tmp)
        if st.session_state.get("eval_path"):
            try:
                st.markdown(score(st.session_state["eval_path"]))
            except SystemExit as e:
                st.error(str(e))
    with sub3:
        st.markdown((HERE / "HOW_IT_WORKS.md").read_text(encoding="utf-8"))
