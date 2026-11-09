import hmac
import os
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

basic = HTTPBasic(auto_error=False)


def exigir_atendente(credentials: HTTPBasicCredentials | None = Depends(basic)):
    username = os.getenv("AGENT_USERNAME", "")
    password = os.getenv("AGENT_PASSWORD", "")
    if not username or not password:
        raise HTTPException(status_code=503, detail="Configure AGENT_USERNAME e AGENT_PASSWORD para habilitar a área da equipe.")
    if credentials is None or not (
        hmac.compare_digest(credentials.username, username)
        and hmac.compare_digest(credentials.password, password)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticação da equipe necessária.",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username
