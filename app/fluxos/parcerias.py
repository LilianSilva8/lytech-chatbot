from app.models import Parceria

PERGUNTAS = [
    ("parceria_nome", "Qual é o seu nome?"),
    ("parceria_empresa", "Qual é o nome da sua empresa ou organização?"),
    ("parceria_perfil", "Conte brevemente sobre seu perfil ou área de atuação."),
    ("parceria_modelo", "Que tipo de parceria você gostaria de propor?"),
    ("parceria_contato", "Qual telefone ou outro contato podemos usar?"),
    ("parceria_email", "Qual é o seu e-mail?"),
]


def concluir(db, dados):
    db.add(Parceria(
        nome=dados["parceria_nome"],
        empresa=dados["parceria_empresa"],
        perfil=dados["parceria_perfil"],
        modelo=dados["parceria_modelo"],
        contato=dados["parceria_contato"],
        email=dados["parceria_email"],
    ))
    return "Obrigado! Sua proposta de parceria foi registrada para análise da equipe. Digite 0 para voltar ao menu."
