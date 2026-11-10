import hmac
import logging
import os
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, PlainTextResponse
from sqlalchemy.orm import Session

from app.config import carregar_arquivo_env

# Carrega o .env antes de inicializar o banco e os demais módulos.
carregar_arquivo_env()

from app import models
from app.agent_auth import exigir_atendente
from app.database import get_db, init_database
from app.engine import (
    MENU, agora_utc, encerrar_conversa, encerrar_por_inatividade,
    iniciar_conversa, receber_mensagem, responder, segundos_ate_expirar,
)
from app.meta import MetaAPIError, enviar_mensagem, mensagens_entrantes, verify_signature, verify_token_matches
from app.schemas import (
    AcaoAtendente, EncerrarConversaEntrada, HistoricoConversa, MenuResposta,
    MensagemEntrada, MensagemResposta, RespostaAtendente,
)

logger = logging.getLogger("lytech")
init_database()
app = FastAPI(title="Ly Tech Chatbot", description="Assistente virtual da Ly Tech Solutions", version="1.0.0")


def _mensagens_da_conversa(db: Session, session_id: str):
    mensagens = (db.query(models.Mensagem)
                 .filter(models.Mensagem.session_id == session_id)
                 .order_by(models.Mensagem.id.asc()).all())
    return [{"id": item.id, "remetente": item.remetente, "mensagem": item.conteudo,
             "criado_em": item.criado_em.isoformat() if item.criado_em else None}
            for item in mensagens]


def _enviar_resposta_canal(db: Session, conversa, texto: str):
    if conversa.canal not in {"whatsapp", "instagram"} or not texto:
        return
    external_id = enviar_mensagem(conversa.canal, conversa.external_user_id, texto)
    if external_id:
        last_outbound = (db.query(models.Mensagem)
                         .filter_by(session_id=conversa.session_id, remetente="bot", external_message_id=None)
                         .order_by(models.Mensagem.id.desc()).first())
        if last_outbound:
            last_outbound.external_message_id = external_id
            db.commit()


@app.get("/", include_in_schema=False)
def inicio():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/equipe", include_in_schema=False)
def area_equipe(_atendente: str = Depends(exigir_atendente)):
    return FileResponse(Path(__file__).parent / "static" / "atendente.html")


@app.get("/menu", response_model=MenuResposta)
def menu_principal():
    return {"mensagem": MENU}


@app.post("/conversa/iniciar", response_model=MensagemResposta)
def nova_conversa(db: Session = Depends(get_db)):
    return iniciar_conversa(db)


@app.post("/conversa/responder", response_model=MensagemResposta)
def responder_mensagem(entrada: MensagemEntrada, db: Session = Depends(get_db)):
    resultado = responder(db, entrada.session_id, entrada.mensagem)
    if resultado is None:
        raise HTTPException(status_code=404, detail="Conversa não encontrada. Inicie uma nova conversa.")
    return resultado


@app.post("/conversa/encerrar", response_model=MensagemResposta)
def encerrar(entrada: EncerrarConversaEntrada, db: Session = Depends(get_db)):
    resultado = encerrar_conversa(db, entrada.session_id)
    if resultado is None:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")
    return resultado


@app.get("/conversa/{session_id}/mensagens", response_model=HistoricoConversa)
def historico_conversa(session_id: str, db: Session = Depends(get_db)):
    conversa = db.query(models.Conversa).filter(models.Conversa.session_id == session_id).first()
    if conversa is None:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")
    encerrar_por_inatividade(db, conversa)
    db.refresh(conversa)
    return {"session_id": session_id, "ativa": bool(conversa.ativa), "status": conversa.status,
            "tempo_restante_segundos": segundos_ate_expirar(conversa),
            "mensagens": _mensagens_da_conversa(db, session_id)}


@app.get("/webhooks/meta")
def verificar_webhook_meta(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
):
    if not os.getenv("META_WEBHOOK_VERIFY_TOKEN"):
        raise HTTPException(status_code=503, detail="Webhook Meta ainda não foi configurado.")
    if hub_mode == "subscribe" and verify_token_matches(hub_verify_token):
        return PlainTextResponse(hub_challenge or "")
    raise HTTPException(status_code=403, detail="Token de verificação inválido.")


@app.post("/webhooks/meta")
async def receber_webhook_meta(request: Request, db: Session = Depends(get_db)):
    raw_body = await request.body()
    if not verify_signature(raw_body, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(status_code=403, detail="Assinatura do webhook inválida.")
    try:
        payload = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Payload JSON inválido.") from exc

    menu_options = {"0", "1", "2", "3", "4", "5", "6"}
    for incoming in mensagens_entrantes(payload):
        canal, sender = incoming["canal"], incoming["sender"]
        conversa = (db.query(models.Conversa)
                    .filter_by(canal=canal, external_user_id=sender, ativa=1)
                    .order_by(models.Conversa.id.desc()).first())
        nova = conversa is None
        if nova:
            started = iniciar_conversa(db, canal=canal, external_user_id=sender, enviar_boas_vindas=False)
            conversa = db.query(models.Conversa).filter_by(session_id=started["session_id"]).one()

        texto = incoming["texto"].strip()
        if nova and texto not in menu_options:
            if incoming.get("message_id") and db.query(models.Mensagem.id).filter_by(external_message_id=incoming["message_id"]).first():
                continue
            now = agora_utc()
            db.add(models.Mensagem(session_id=conversa.session_id, remetente="usuario", conteudo=texto,
                                   external_message_id=incoming.get("message_id")))
            db.add(models.Mensagem(session_id=conversa.session_id, remetente="bot", conteudo=MENU))
            conversa.ultima_interacao = now
            conversa.last_user_message = now
            db.commit()
            try:
                _enviar_resposta_canal(db, conversa, MENU)
            except MetaAPIError:
                logger.exception("Falha ao enviar menu inicial pelo canal %s", canal)
            continue

        resultado = receber_mensagem(db, conversa, texto, incoming.get("message_id"))
        if not resultado or not resultado.get("mensagem"):
            continue
        try:
            _enviar_resposta_canal(db, conversa, resultado["mensagem"])
        except MetaAPIError:
            logger.exception("Falha ao enviar resposta pelo canal %s", canal)
    return {"ok": True}


def _conversa_equipe(db: Session, session_id: str):
    conversa = db.query(models.Conversa).filter_by(session_id=session_id).first()
    if conversa is None:
        raise HTTPException(status_code=404, detail="Conversa não encontrada.")
    return conversa


@app.get("/api/equipe/conversas")
def listar_conversas_equipe(db: Session = Depends(get_db), _atendente: str = Depends(exigir_atendente)):
    conversas = (db.query(models.Conversa)
                 .filter(models.Conversa.ativa == 1,
                         models.Conversa.status.in_(["aguardando_atendente", "em_atendimento"]))
                 .order_by(models.Conversa.ultima_interacao.desc()).all())
    resultado = []
    for conversa in conversas:
        ultima = (db.query(models.Mensagem).filter_by(session_id=conversa.session_id)
                  .order_by(models.Mensagem.id.desc()).first())
        resultado.append({"session_id": conversa.session_id, "canal": conversa.canal,
                          "external_user_id": conversa.external_user_id, "status": conversa.status,
                          "atendente": conversa.assigned_agent,
                          "ultima_mensagem": ultima.conteudo if ultima else "",
                          "ultima_interacao": conversa.ultima_interacao.isoformat() if conversa.ultima_interacao else None})
    return resultado


@app.get("/api/equipe/conversas/{session_id}", response_model=HistoricoConversa)
def mensagens_equipe(session_id: str, db: Session = Depends(get_db), _atendente: str = Depends(exigir_atendente)):
    conversa = _conversa_equipe(db, session_id)
    encerrar_por_inatividade(db, conversa)
    db.refresh(conversa)
    return {"session_id": session_id, "ativa": bool(conversa.ativa), "status": conversa.status,
            "tempo_restante_segundos": segundos_ate_expirar(conversa),
            "mensagens": _mensagens_da_conversa(db, session_id)}


@app.post("/api/equipe/conversas/{session_id}/mensagens")
def responder_como_atendente(session_id: str, entrada: RespostaAtendente,
                             db: Session = Depends(get_db), atendente: str = Depends(exigir_atendente)):
    conversa = _conversa_equipe(db, session_id)
    if not conversa.ativa or conversa.status not in {"aguardando_atendente", "em_atendimento"}:
        raise HTTPException(status_code=409, detail="A conversa não está aguardando atendimento humano.")
    try:
        external_id = enviar_mensagem(conversa.canal, conversa.external_user_id, entrada.mensagem) if conversa.canal in {"whatsapp", "instagram"} else None
    except MetaAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    db.add(models.Mensagem(session_id=session_id, remetente="atendente", conteudo=entrada.mensagem,
                           external_message_id=external_id))
    conversa.status = "em_atendimento"
    conversa.assigned_agent = atendente
    conversa.ultima_interacao = ahora_utc()
    db.commit()
    return {"ok": True}


@app.post("/api/equipe/conversas/{session_id}/acao")
def acao_equipe(session_id: str, entrada: AcaoAtendente,
                db: Session = Depends(get_db), atendente: str = Depends(exigir_atendente)):
    conversa = _conversa_equipe(db, session_id)
    if not conversa.ativa:
        raise HTTPException(status_code=409, detail="Esta conversa já está encerrada.")
    if entrada.acao == "retomar_bot":
        texto = "O atendimento automático foi retomado. Digite sua mensagem para continuar."
        try:
            external_id = enviar_mensagem(conversa.canal, conversa.external_user_id, texto) if conversa.canal in {"whatsapp", "instagram"} else None
        except MetaAPIError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        conversa.status = "bot"
        conversa.assigned_agent = None
        conversa.etapa = "menu"
        conversa.dados = "{}"
        conversa.ultima_interacao = ahora_utc()
        db.add(models.Mensagem(session_id=session_id, remetente="bot", conteudo=texto, external_message_id=external_id))
        db.commit()
        return {"ok": True, "mensagem": texto}

    texto = "Este atendimento foi encerrado pela equipe. Se precisar, envie uma nova mensagem para iniciar outro atendimento."
    try:
        external_id = enviar_mensagem(conversa.canal, conversa.external_user_id, texto) if conversa.canal in {"whatsapp", "instagram"} else None
    except MetaAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    db.add(models.Mensagem(session_id=session_id, remetente="atendente", conteudo=texto, external_message_id=external_id))
    conversa.ativa = 0
    conversa.status = "encerrada"
    conversa.assigned_agent = atendente
    conversa.ultima_interacao = ahora_utc()
    db.commit()
    return {"ok": True, "mensagem": texto}

