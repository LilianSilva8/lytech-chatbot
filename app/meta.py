import hashlib
import hmac
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class MetaAPIError(RuntimeError):
    pass


def verify_signature(body: bytes, signature: str | None) -> bool:
    secret = os.getenv("META_APP_SECRET", "")
    if not secret or not signature or not signature.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_token_matches(token: str | None) -> bool:
    expected = os.getenv("META_WEBHOOK_VERIFY_TOKEN", "")
    return bool(expected and token and hmac.compare_digest(expected, token))


def _texto_meta(message: dict) -> str | None:
    value = message.get("text")
    if isinstance(value, dict) and value.get("body"):
        return value["body"]
    if isinstance(value, str) and value:
        return value
    interactive = message.get("interactive", {})
    if interactive.get("button_reply", {}).get("title"):
        return interactive["button_reply"]["title"]
    if interactive.get("list_reply", {}).get("title"):
        return interactive["list_reply"]["title"]
    if message.get("attachments"):
        return "Recebi uma mídia ou arquivo. Por favor, descreva por texto como posso ajudar."
    return None


def mensagens_entrantes(payload: dict):
    if payload.get("object") == "whatsapp_business_account":
        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                for message in value.get("messages", []):
                    texto = _texto_meta(message)
                    sender = message.get("from")
                    if sender and texto:
                        yield {"canal": "whatsapp", "sender": sender, "message_id": message.get("id"), "texto": texto}
    elif payload.get("object") == "instagram":
        for entry in payload.get("entry", []):
            for event in entry.get("messaging", []):
                message = event.get("message", {})
                if message.get("is_echo"):
                    continue
                texto = _texto_meta(message)
                sender = event.get("sender", {}).get("id")
                if sender and texto:
                    yield {"canal": "instagram", "sender": sender, "message_id": message.get("mid"), "texto": texto}


def _post_json(url: str, token: str, payload: dict) -> dict:
    req = Request(url, data=json.dumps(payload).encode("utf-8"),
                  headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(req, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise MetaAPIError(f"Meta API respondeu HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError) as exc:
        raise MetaAPIError(f"Não foi possível conectar à API da Meta: {exc}") from exc


def enviar_mensagem(canal: str, recipient: str | None, texto: str) -> str | None:
    version = os.getenv("META_GRAPH_VERSION", "v26.0")
    if not recipient:
        raise MetaAPIError("A conversa não tem um identificador externo válido.")
    if canal == "whatsapp":
        token = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
        phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
        if not token or not phone_id:
            raise MetaAPIError("Configure WHATSAPP_ACCESS_TOKEN e WHATSAPP_PHONE_NUMBER_ID.")
        url = f"https://graph.facebook.com/{version}/{phone_id}/messages"
        result = _post_json(url, token, {"messaging_product": "whatsapp", "recipient_type": "individual",
                                         "to": recipient, "type": "text",
                                         "text": {"preview_url": False, "body": texto}})
        messages = result.get("messages", [])
        return messages[0].get("id") if messages else None
    if canal == "instagram":
        token = os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip().strip('"').strip('\' ')
        account_id = os.getenv("INSTAGRAM_ACCOUNT_ID", "")
        base = os.getenv("INSTAGRAM_GRAPH_BASE_URL", "https://graph.instagram.com").rstrip("/")
        if not token or not account_id:
            raise MetaAPIError("Configure INSTAGRAM_ACCESS_TOKEN e INSTAGRAM_ACCOUNT_ID.")
        url = f"{base}/{version}/{account_id}/messages"
        result = _post_json(url, token, {"recipient": {"id": recipient}, "message": {"text": texto}})
        return result.get("message_id")
    return None
