from uuid import uuid4

from app.models import Chamado

PERGUNTAS = [
    ("suporte_categoria", "Qual produto ou serviço está apresentando problema?"),
    ("suporte_site", "Qual site ou sistema foi afetado? Se não se aplica, responda ‘não se aplica’."),
    ("suporte_descricao", "Descreva o que aconteceu e, se possível, quando começou."),
    ("suporte_prioridade", "Qual a urgência: baixa, normal ou alta?"),
]


def concluir(db, dados):
    protocolo = "LY-" + uuid4().hex[:8].upper()
    db.add(Chamado(
        protocolo=protocolo,
        categoria=dados["suporte_categoria"],
        site=dados["suporte_site"],
        descricao=dados["suporte_descricao"],
        prioridade=dados["suporte_prioridade"],
        status="Aberto",
    ))
    return f"Chamado registrado com o protocolo {protocolo}. Guarde esse número para acompanhar o atendimento. Digite 0 para voltar ao menu."
