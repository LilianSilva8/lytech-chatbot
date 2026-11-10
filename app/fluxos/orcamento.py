import re

from app.models import Lead

PERGUNTA_EMPRESA_PROJETO = (
    "Informe, por gentileza, algumas informações em uma única mensagem:\n\n"
    "- Nome da empresa (ou responda ‘não se aplica’)\n"
    "- Qual projeto ou solução você precisa?\n\n"
    "Exemplo: Empresa: Doces da Lili; Projeto: site institucional."
)

PERGUNTAS = [
    ("lead_nome", "Vamos começar seu pedido de orçamento. Qual é o seu nome?"),
    ("lead_whatsapp", "Qual número de WhatsApp podemos usar para falar com você?"),
    ("lead_empresa_projeto", PERGUNTA_EMPRESA_PROJETO),
    ("lead_segmento", "Em qual segmento sua empresa atua?"),
    ("lead_site", "Sua empresa já tem site? Se sim, informe o endereço. Se não, responda ‘não’."),
    ("lead_prazo", "Qual prazo você tem em mente para esse projeto?"),
]

# Conversas que já estavam nessa etapa continuam pelo roteiro anterior.
PERGUNTAS_LEGADAS = [
    ("lead_nome", "Vamos começar seu pedido de orçamento. Qual é o seu nome?"),
    ("lead_whatsapp", "Qual número de WhatsApp podemos usar para falar com você?"),
    ("lead_tipo_projeto", "Que tipo de projeto ou solução você precisa?"),
    ("lead_empresa", "Qual é o nome da empresa? Se não se aplica, responda ‘não se aplica’."),
    ("lead_segmento", "Em qual segmento sua empresa atua?"),
    ("lead_site", "Sua empresa já tem site? Se sim, informe o endereço. Se não, responda ‘não’."),
    ("lead_prazo", "Qual prazo você tem em mente para esse projeto?"),
]


def _separar_empresa_projeto(resposta):
    texto = resposta.strip()
    empresa = None
    projeto = None

    for linha in re.split(r"[\n;]+", texto):
        linha = linha.strip()
        empresa_match = re.match(r"^(?:nome\s+da\s+)?empresa\s*[:\-]\s*(.+)$", linha, re.IGNORECASE)
        projeto_match = re.match(r"^(?:projeto|solu[cç][aã]o)\s*[:\-]\s*(.+)$", linha, re.IGNORECASE)
        if empresa_match:
            empresa = empresa_match.group(1).strip()
        if projeto_match:
            projeto = projeto_match.group(1).strip()

    if empresa is None:
        empresa_match = re.search(
            r"(?:nome\s+da\s+)?empresa\s+(?:se\s+chama|é|e)\s+(.+?)(?=[,;.]?\s+(?:e\s+)?(?:preciso|quero|necessito|projeto|solu[cç][aã]o)\b|$)",
            texto,
            re.IGNORECASE,
        )
        if empresa_match:
            empresa = empresa_match.group(1).strip(" .,;")

    if projeto is None:
        projeto_match = re.search(
            r"(?:projeto|solu[cç][aã]o)(?:\s+que\s+você\s+precisa)?\s*(?:é|:|-)\s*(.+)$",
            texto,
            re.IGNORECASE,
        )
        if projeto_match:
            projeto = projeto_match.group(1).strip()

    if empresa is None:
        empresa = "Não se aplica" if re.search(r"\bnão\s+se\s+aplica\b", texto, re.IGNORECASE) else "Informada junto à descrição do projeto"
    if projeto is None:
        projeto = texto

    return empresa[:200], projeto[:100]


def concluir(db, dados):
    if "lead_empresa_projeto" in dados:
        empresa, tipo_projeto = _separar_empresa_projeto(dados["lead_empresa_projeto"])
    else:
        # Compatibilidade com conversas iniciadas antes da mudança.
        empresa = dados["lead_empresa"]
        tipo_projeto = dados["lead_tipo_projeto"]

    db.add(Lead(
        nome=dados["lead_nome"],
        whatsapp=dados["lead_whatsapp"],
        tipo_projeto=tipo_projeto,
        empresa=empresa,
        segmento=dados["lead_segmento"],
        possui_site=dados["lead_site"],
        prazo=dados["lead_prazo"],
    ))
    return "Obrigado! Anotei todas as informações para que a nossa equipe entre em contato. Caso deseje retornar ao menu anterior basta digitar 0. Fico à disposição."
