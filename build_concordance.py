"""Builds data/concordance.json: for each article of the 2021 proposal, the article of the
final AI Act with the most similar title. Automatic matches are then reviewed by hand
(OVERRIDES below) where titles changed too much to match automatically."""
import json, re, difflib

F = {int(k): v for k, v in json.load(open('data/final_articles.json'))['articles'].items()}
P = {int(k): v for k, v in json.load(open('data/proposal_articles.json'))['articles'].items()}

STOP = set("of the and for to a in an with on by or under this certain".split())
def toks(s):
    s = s.lower().replace('users', 'deployers').replace('user', 'deployer')
    return {w for w in re.findall(r"[a-z0-9/]+", s) if w not in STOP}

def score(a, b):
    ta, tb = toks(a), toks(b)
    jac = len(ta & tb) / max(1, len(ta | tb))
    seq = difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio()
    return 0.6 * jac + 0.4 * seq

# Hand-reviewed cases: (final article or None, relation, note)
OVERRIDES = {
    4:  (None, "deleted", "Power to amend Annex I is not carried over as a separate article"),
    18: (11, "merged", "Duty to draw up technical documentation now in Arts. 11 and 16"),
    19: (43, "merged", "Conformity assessment duty now in Arts. 16 and 43"),
    21: (20, "merged", "Corrective actions and duty of information merged into Art. 20"),
    22: (20, "merged", "Corrective actions and duty of information merged into Art. 20"),
    24: (25, "merged", "Product manufacturers now covered by Art. 25 (value chain)"),
    25: (22, "renumbered", ""),
    28: (25, "renumbered", "Responsibilities along the AI value chain"),
    29: (26, "renumbered", "'Users' became 'deployers'"),
    33: (31, "renumbered", ""),
    45: (44, "merged", "Appeal against notified bodies' decisions now within Art. 44"),
    50: (18, "renumbered", "Document retention became 'Documentation keeping'"),
    51: (49, "renumbered", ""),
    52: (50, "renumbered", "Transparency obligations (chatbots, deepfakes)"),
    53: (57, "renumbered", ""),
    55: (62, "renumbered", "Small-scale providers became SMEs and start-ups"),
    56: (65, "merged", "Board establishment and structure merged into Art. 65"),
    57: (65, "merged", "Board establishment and structure merged into Art. 65"),
    58: (66, "renumbered", ""),
    59: (70, "renumbered", ""),
    60: (71, "renumbered", ""),
    62: (73, "renumbered", ""),
    64: (74, "merged", "Access to data and documentation now within Art. 74"),
    65: (79, "renumbered", ""),
    69: (95, "renumbered", ""),
    70: (78, "renumbered", ""),
    71: (99, "renumbered", ""),
    72: (100, "renumbered", ""),
    73: (97, "renumbered", ""),
    74: (98, "renumbered", ""),
    83: (111, "renumbered", ""),
}

conc = {}
for p, pt in P.items():
    best = max(F, key=lambda f: score(pt, F[f]))
    auto = (best, round(score(pt, F[best]), 2))
    if p in OVERRIDES:
        f, rel, note = OVERRIDES[p]
        src = "reviewed"
    else:
        f, rel, note, src = best, ("same number" if best == p else "renumbered"), "", "automatic"
    conc[p] = {"proposal_title": pt, "final": f, "final_title": F.get(f), "relation": rel,
               "note": note, "method": src, "auto_match": auto[0], "auto_score": auto[1]}

json.dump(conc, open('data/concordance.json', 'w'), indent=1, ensure_ascii=False)
if __name__ == "__main__":
    for p, c in conc.items():
        flag = "" if c["method"] == "reviewed" or c["auto_score"] >= 0.75 else "   <-- CHECK"
        print(f"P{p:>3} -> F{str(c['final']):>4} [{c['method'][:4]} {c['relation']}] {c['proposal_title'][:45]:45} | {str(c['final_title'])[:45]}{flag}")
