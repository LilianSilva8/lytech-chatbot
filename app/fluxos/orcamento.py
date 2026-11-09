from app.models import Lead

PERGUNTAS = [
    ("lead_nome", "Vamos começar seu pedido de orçamento. Qual é o seu nome?"),
    ("lead_whatsapp", "Qual número de WhatsApp podemos usar para falar com você?"),
    ("lead_tipo_projeto", "Que tipo de projeto ou solução você precisa?"),
    ("lead_empresa", "Qual é o nome da empresa? Se não se aplica, responda ‘não se aplica’."),
    ("lead_segmento", "Em qual segmento sua empresa atua?"),
    ("lead_site", "Sua empresa já tem site? Se sim, informe o endereço. Se não, responda ‘não’."),
    ("lead_prazo", "Qual prazo você tem em mente para esse projeto?"),
]


def concluir(db, dados):
    db.add(Lead(
        nome=dados["lead_nome"],
        whatsapp=dados["lead_whatsapp"],
        tipo_projeto=dados["lead_tipo_projeto"],
        empresa=dados["lead_empresa"],
        segmento=dados["lead_segmento"],
        possui_site=dados["lead_site"],
        prazo=dados["lead_prazo"],
    ))
    return "Obrigado! Anotei todas as informações para que a nossa equipe entre em contato. Caso deseje retornar ao menu anterior basta digitar 0. Fico à disposição."