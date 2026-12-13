"""Example texts for the 'Try an example' buttons: realistic AI-drafted passages, each with known errors."""

EXAMPLES = {
    "AI Act memo": (
        "Your CV-screening tool is a high-risk AI system under Article 6(2) and Annex III, point 4. As a deployer, "
        "your client must use the system in accordance with the instructions for use and assign human oversight to "
        "competent persons, as required by Article 29. Before putting the system into service at the workplace, the "
        "employer must inform workers' representatives and the affected workers. If the system interacts with "
        "candidates through a chatbot, Article 52 requires that they are told they are interacting with an AI system. "
        "Breaches can lead to fines under Article 71."),
    "GDPR e-mail": (
        "Dear client, as discussed, the processing must rest on one of the lawful bases in Article 6 GDPR. Candidates "
        "have the right to obtain a copy of their data under Article 15 GDPR and the right to data portability under "
        "Article 15 GDPR as well. Because the tool takes decisions without human involvement, Article 22 GDPR applies. "
        "Before deployment you must carry out a data protection impact assessment under Article 30 GDPR, and any "
        "personal data breach must be notified to the CNPD within 72 hours under Article 33 GDPR."),
    "DSA advice": (
        "As a hosting service, the platform must put in place notice and action mechanisms under Article 16 of the "
        "DSA and give a statement of reasons to affected users under Article 17 of the DSA. Once designated as a very "
        "large online platform, it must carry out a systemic risk assessment under Article 24 of the DSA and put "
        "mitigation measures in place under Article 35 of the DSA. Online protection of minors is addressed in "
        "Article 28 of the DSA."),
    "Parecer (PT)": (
        "Nos termos do artigo 52.º do Regulamento da IA, os prestadores devem garantir que as pessoas são informadas "
        "de que estão a interagir com um sistema de IA. Os responsáveis pela implantação de sistemas de IA de risco "
        "elevado devem atribuir a supervisão humana a pessoas singulares com a competência necessária, nos termos do "
        "artigo 26.º do Regulamento da IA. As coimas aplicáveis estão previstas no artigo 71.º do Regulamento da IA. "
        "Nos termos do artigo 799.º do Código Civil, presume-se a culpa do devedor."),
    "Quotes (AI Act)": (
        "Under Article 50(1) of the AI Act, \u201cproviders shall ensure that AI systems intended to interact directly "
        "with natural persons are designed and developed in such a way that the natural persons concerned are informed "
        "that they are interacting with an AI system\u201d. As a deployer, the firm must also comply with Article 26, "
        "which provides that \u201cdeployers shall assign human oversight to natural persons who have the necessary "
        "competence and experience\u201d. Under Article 4, providers and deployers \u201cshall take measures to ensure, "
        "to their best extent, a sufficient level of AI literacy of their staff\u201d. Article 14 states that "
        "\u201chigh-risk AI systems shall be accompanied by instructions for use in an appropriate digital format\u201d."),
    "All correct": (
        "Article 50 requires providers to ensure that people know they are interacting with an AI system. Article 26 "
        "sets out the obligations of deployers of high-risk AI systems, including monitoring and keeping logs. "
        "Article 99 lays down the penalties. Human oversight of high-risk AI systems is regulated in Article 14."),
}
