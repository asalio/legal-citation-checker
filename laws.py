"""
The laws the checker knows: names, official numbers, how they are named in English and Portuguese,
and where to read them. Add a law here, build its corpus (build_corpus.py --download --law <key>),
and the whole tool picks it up.
"""

from __future__ import annotations

import re

# key: (short name, full name, CELEX number, aliases regex (EN + PT), link to one article or None)
LAWS = {
    "ai_act": ("AI Act", "Regulation (EU) 2024/1689 (Artificial Intelligence Act)", "32024R1689",
               r"ai act|artificial intelligence act|regulamento (?:europeu )?(?:da|sobre a) (?:ia|intelig[eê]ncia artificial)"
               r"|regulamento ia|aia|(?:regulation|regulamento)\s*\((?:eu|ue)\)\s*(?:n\.?\s*º\s*)?2024/1689",
               "https://artificialintelligenceact.eu/article/{n}/"),
    "gdpr": ("GDPR", "Regulation (EU) 2016/679 (General Data Protection Regulation)", "32016R0679",
             r"gdpr|rgpd|general data protection regulation|regulamento geral (?:sobre a|de) prote[cç][aã]o de dados"
             r"|(?:regulation|regulamento)\s*\((?:eu|ue)\)\s*(?:n\.?\s*º\s*)?2016/679",
             "https://gdpr-info.eu/art-{n}-gdpr/"),
    "dsa": ("DSA", "Regulation (EU) 2022/2065 (Digital Services Act)", "32022R2065",
            r"dsa|digital services act|regulamento (?:dos|de) servi[cç]os digitais"
            r"|(?:regulation|regulamento)\s*\((?:eu|ue)\)\s*(?:n\.?\s*º\s*)?2022/2065", None),
    "dma": ("DMA", "Regulation (EU) 2022/1925 (Digital Markets Act)", "32022R1925",
            r"dma|digital markets act|regulamento (?:dos|de) mercados digitais"
            r"|(?:regulation|regulamento)\s*\((?:eu|ue)\)\s*(?:n\.?\s*º\s*)?2022/1925", None),
    "data_act": ("Data Act", "Regulation (EU) 2023/2854 (Data Act)", "32023R2854",
                 r"data act|regulamento (?:dos|de) dados"
                 r"|(?:regulation|regulamento)\s*\((?:eu|ue)\)\s*(?:n\.?\s*º\s*)?2023/2854", None),
    "nis2": ("NIS2", "Directive (EU) 2022/2555 (NIS2 Directive)", "32022L2555",
             r"nis\s?2(?: directive)?|diretiva nis\s?2|(?:directive|diretiva)\s*\((?:eu|ue)\)\s*2022/2555", None),
    "pld": ("Product Liability Directive", "Directive (EU) 2024/2853 (Product Liability Directive)", "32024L2853",
            r"product liability directive|pld|liability for defective products|diretiva (?:relativa à )?responsabilidade (?:decorrente )?(?:dos|por) produtos defeituosos"
            r"|(?:directive|diretiva)\s*\((?:eu|ue)\)\s*2024/2853", None),
}

NAMES = {k: v[0] for k, v in LAWS.items()}
FULL = {k: v[1] for k, v in LAWS.items()}
CELEX = {k: v[2] for k, v in LAWS.items()}
ALIAS = {k: re.compile(r"(?<![\w/])(?:" + v[3] + r")(?![\w/])", re.I) for k, v in LAWS.items()}


def link(law: str, n: int | None = None, lang: str = "en") -> str:
    """Where a reader can open the official text (one article where a stable link exists)."""
    tpl = LAWS.get(law, (None,) * 5)[4]
    if n is not None and tpl and lang == "en":
        return tpl.format(n=n)
    celex = CELEX.get(law)
    return f"https://eur-lex.europa.eu/legal-content/{lang.upper()}/TXT/?uri=CELEX:{celex}" if celex else ""


# References to laws the tool does NOT check: they must be skipped, never judged against the AI Act.
# Portuguese and other national codes, treaties, the ECHR, case law.
OTHER = re.compile(
    r"(?<![\w])(?:echr|cedh|ecthr|tedh|human rights|direitos humanos|tfeu|tfue|teu|tue|charter|carta(?: dos direitos)?|constitution|constitui[cç][aã]o|crp|"
    r"directive|diretiva|treaty|tratado|convention|conven[cç][aã]o|c[oó]digo|cc|cpc|cpp|cp|ctrab|ct|"
    r"(?:civil|penal|criminal|labour|labor|commercial|procedure|procedural) code|code of (?:civil|criminal) procedure|"
    r"estatuto|eoa|lei|decreto(?:-lei)?|dl|portaria|ley|loi|bgb|stgb|u\.s\.c|usc|"
    r"regulation\s*\((?:eu|ec|eec)\)\s*(?:no\s*)?\d{2,4}/\d+|regulamento\s*\((?:ue|ce|cee)\)\s*(?:n\.?\s*º\s*)?\d{2,4}/\d+)"
    r"(?![\w])", re.I)

FULL_PT = {
    "ai_act": "Regulamento (UE) 2024/1689 (Regulamento da Inteligência Artificial)",
    "gdpr": "Regulamento (UE) 2016/679 (Regulamento Geral sobre a Proteção de Dados)",
    "dsa": "Regulamento (UE) 2022/2065 (Regulamento dos Serviços Digitais)",
    "dma": "Regulamento (UE) 2022/1925 (Regulamento dos Mercados Digitais)",
    "data_act": "Regulamento (UE) 2023/2854 (Regulamento dos Dados)",
    "nis2": "Diretiva (UE) 2022/2555 (Diretiva SRI 2)",
    "pld": "Diretiva (UE) 2024/2853 (responsabilidade decorrente dos produtos defeituosos)",
}
