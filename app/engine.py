import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from app.fluxos import POR_OPCAO, POR_PREFIXO, servicos
from app.models import Conversa, Mensagem, Recado

TEMPO_INATIVIDADE = timedelta(minutes=30)
MENSAGEM_ENCERRADA = "Conversa encerrada. Obrigado por falar com a Ly Tech Solutions. Se precisar de ajuda novamente, inicie uma nova conversa."
MENSAGEM_INATIVIDADE = "Esta conversa foi encerrada após 30 minutos sem atividade. Inicie uma nova conversa para continuar."
MENU = """Olá! Sou o assistente virtual da Ly Tech Solutions. Como posso ajudar?
1. Conhecer nossos serviços
2. Solicitar um orçamento
3. Falar sobre parcerias
4. Suporte técnico
5. Falar com um atendente
6. Encerrar conversa

Digite o número da opção desejada."""
OPCAO_INVALIDA = """Desculpe, eu não reconheci essa opção.

Vamos retornar ao menu anterior. Como posso ajudar?
(Digite o número da opção que deseja atendimento)

1. Conhecer nossos serviços
2. Solicitar um orçamento
3. Falar sobre parcerias
4. Suporte técnico
5. Falar com um atendente
6. Encerrar conversa"""


def agora_utc():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)


def _normalizar_data(value):
    from datetime import timezone
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _fluxo_da_etapa(etapa):
    for prefixo, fluxo in POR_PREFIXO.items():
        if etapa.startswith(prefixo):
            return fluxo
    return None


def segundos_ate_expirar(conversa):
    if not conversa.ativa or conversa.status != "bot":
        return 0
    ultima = _normalizar_data(conversa.ultima_interacao)
    if ultima is None:
        return int(TEMPO_INATIVIDADE.total_seconds())
    restante = TEMPO_INATIVIDADE - (agora_utc() - ultima)
    return max(0, int(restante.total_seconds()))


def _encerrar(db, conversa, motivo="manual", remetente="bot", texto=None):
    conversa.ativa = 0
    conversa.status = "encerrada"
    conversa.ultima_interacao = agora_utc()
    texto = texto or (MENSAGEM_INATIVIDADE if motivo == "inatividade" else MENSAGEM_ENCERRADA)
    db.add(Mensagem(session_id=conversa.session_id, remetente=remetente, conteudo=texto))
    db.commit()
    return {"session_id": conversa.session_id, "mensagem": texto, "encerrada": True, "aguardando_atendente": False}


def encerrar_por_inatividade(db: Session, conversa: Conversa):
    if conversa.ativa and conversa.status == "bot" and segundos_ate_expirar(conversa) <= 0:
        return _encerrar(db, conversa, "inatividade")
    return None


def encerrar_conversa(db: Session, session_id: str):
    conversa = db.query(Conversa).filter(Conversa.session_id == session_id).first()
    if conversa is None:
        return None
    if not conversa.ativa:
        return {"session_id": session_id, "mensagem": "Esta conversa já foi encerrada. Inicie uma nova conversa para continuar.", "encerrada": True, "aguardando_atendente": False}
    if conversa.status in {"aguardando_atendente", "em_atendimento"}:
        return {"session_id": session_id, "mensagem": "Sua conversa está com a equipe. Peça ao atendente para encerrá-la quando terminarem.", "encerrada": False, "aguardando_atendente": True}
    return _encerrar(db, conversa)


def iniciar_conversa(db: Session, canal="web", external_user_id=None, enviar_boas_vindas=True):
    session_id = str(uuid4())
    conversa = Conversa(session_id=session_id, canal=canal, external_user_id=external_user_id,
                        status="bot", etapa="menu", dados="{}", ultima_interacao=agora_utc())
    db.add(conversa)
    if enviar_boas_vindas:
        db.add(Mensagem(session_id=session_id, remetente="bot", conteudo=MENU))
    db.commit()
    return {"session_id": session_id, "mensagem": MENU if enviar_boas_vindas else "", "encerrada": False,
            "aguardando_atendente": False}


def receber_mensagem(db: Session, conversa: Conversa, mensagem: str, external_message_id=None):
    if external_message_id and db.query(Mensagem.id).filter_by(external_message_id=external_message_id).first():
        return None
    texto = mensagem.strip()
    if not texto:
        return None
    if not conversa.ativa:
        return None
    if conversa.status == "bot" and segundos_ate_expirar(conversa) <= 0:
        return _encerrar(db, conversa, "inatividade")
    agora = agora_utc()
    db.add(Mensagem(session_id=conversa.session_id, remetente="usuario", conteudo=texto,
                    external_message_id=external_message_id))
    conversa.ultima_interacao = agora
    conversa.last_user_message = agora
    if conversa.status in {"aguardando_atendente", "em_atendimento"}:
        db.commit()
        return {"session_id": conversa.session_id, "mensagem": "", "encerrada": False,
                "aguardando_atendente": True}
    db.commit()
    return responder(db, conversa.session_id, texto, mensagem_usuario_ja_salva=True)


def responder(db: Session, session_id: str, mensagem: str, mensagem_usuario_ja_salva=False):
    conversa = db.query(Conversa).filter(Conversa.session_id == session_id).first()
    if conversa is None:
        return None
    if not conversa.ativa or conversa.status == "encerrada":
        return {"session_id": session_id, "mensagem": "Esta conversa já foi encerrada. Inicie uma nova conversa para continuar.",
                "encerrada": True, "aguardando_atendente": False}
    expiracao = encerrar_por_inatividade(db, conversa)
    if expiracao:
        return expiracao

    texto = mensagem.strip()
    if not texto:
        return {"session_id": session_id, "mensagem": "Digite uma mensagem para continuar.", "encerrada": False,
                "aguardando_atendente": False}
    if conversa.status in {"aguardando_atendente", "em_atendimento"}:
        if not mensagem_usuario_ja_salva:
            agora = agora_utc()
            db.add(Mensagem(session_id=session_id, remetente="usuario", conteudo=texto))
            conversa.ultima_interacao = agora
            conversa.last_user_message = agora
            db.commit()
        return {"session_id": session_id, "mensagem": "", "encerrada": False, "aguardando_atendente": True}

    if not mensagem_usuario_ja_salva:
        agora = agora_utc()
        db.add(Mensagem(session_id=session_id, remetente="usuario", conteudo=texto))
        conversa.ultima_interacao = agora
        conversa.last_user_message = agora
    try:
        dados = json.loads(conversa.dados or "{}")
    except (TypeError, json.JSONDecodeError):
        dados = {}

    etapa = conversa.etapa or "menu"
    if texto == "6":
        conversa.ativa = 0
        conversa.status = "encerrada"
        resposta = MENSAGEM_ENCERRADA
    elif texto == "0":
        conversa.etapa, conversa.dados = "menu", "{}"
        resposta = MENU
    elif etapa == "atendente_posfluxo":
        db.add(Recado(session_id=session_id, conteudo=texto))
        conversa.status = "aguardando_atendente"
        resposta = "Anotei seu recado. A conversa foi encaminhada para a equipe, que poderá continuar por aqui."
    elif etapa == "menu":
        if texto == "1":
            resposta = servicos.MENSAGEM
        elif texto in POR_OPCAO:
            fluxo = POR_OPCAO[texto]
            conversa.etapa, resposta = fluxo.PERGUNTAS[0]
        else:
            resposta = OPCAO_INVALIDA
    else:
        fluxo = _fluxo_da_etapa(etapa)
        perguntas = fluxo.PERGUNTAS if fluxo else []
        if fluxo and getattr(fluxo, "PERGUNTAS_LEGADAS", None):
            etapas_legadas = {"lead_tipo_projeto", "lead_empresa"}
            usa_fluxo_legado = etapa in etapas_legadas or any(
                campo in dados for campo in ("lead_tipo_projeto", "lead_empresa")
            )
            if usa_fluxo_legado:
                perguntas = fluxo.PERGUNTAS_LEGADAS
        etapas = [codigo for codigo, _ in perguntas]
        if etapa not in etapas:
            conversa.etapa, conversa.dados = "menu", "{}"
            resposta = MENU
        else:
            dados[etapa] = texto
            indice = etapas.index(etapa)
            if indice + 1 < len(perguntas):
                conversa.etapa, resposta = perguntas[indice + 1]
                conversa.dados = json.dumps(dados, ensure_ascii=False)
            else:
                if etapa.startswith("atendente_"):
                    resposta = fluxo.concluir(db, dados, session_id)
                    conversa.etapa = "atendente_posfluxo"
                    conversa.status = "aguardando_atendente"
                else:
                    resposta = fluxo.concluir(db, dados)
                    conversa.etapa = "menu"
                conversa.dados = "{}"

    db.add(Mensagem(session_id=session_id, remetente="bot", conteudo=resposta))
    db.commit()
    return {"session_id": session_id, "mensagem": resposta, "encerrada": not bool(conversa.ativa),
            "aguardando_atendente": conversa.status in {"aguardando_atendente", "em_atendimento"}}




