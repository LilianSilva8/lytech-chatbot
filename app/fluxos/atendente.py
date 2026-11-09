from app.models import Lead, Recado

PERGUNTAS = [
    ("atendente_nome", "Qual é o seu nome?"),
    ("atendente_contato", "Qual telefone ou e-mail podemos usar para a equipe retornar?"),
    ("atendente_recado", "Deseja deixar um recado ou lembrete para a equipe? Escreva a mensagem ou digite ‘não’."),
]


def concluir(db, dados, session_id):
    db.add(Lead(
        nome=dados["atendente_nome"],
        whatsapp=dados["atendente_contato"],
        tipo_projeto="Solicitação de atendimento humano",
        prazo="A combinar",
    ))
    recado = dados["atendente_recado"].strip()
    if recado.casefold() not in {"não", "nao", "não tenho", "nao tenho", "nenhum", "nenhuma"}:
        db.add(Recado(session_id=session_id, conteudo=recado))
    return "Obrigado! Anotei suas informações e encaminhei a conversa para a nossa equipe. Você pode continuar escrevendo por aqui; uma pessoa dará sequência ao atendimento."
