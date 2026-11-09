from pydantic import BaseModel, Field


class MensagemEntrada(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    mensagem: str = Field(min_length=1, max_length=2000)


class EncerrarConversaEntrada(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)


class MensagemResposta(BaseModel):
    session_id: str
    mensagem: str
    encerrada: bool = False
    aguardando_atendente: bool = False


class MenuResposta(BaseModel):
    mensagem: str


class ItemHistorico(BaseModel):
    id: int
    remetente: str
    mensagem: str
    criado_em: str | None = None


class HistoricoConversa(BaseModel):
    session_id: str
    mensagens: list[ItemHistorico]
    ativa: bool
    status: str
    tempo_restante_segundos: int


class RespostaAtendente(BaseModel):
    mensagem: str = Field(min_length=1, max_length=2000)


class AcaoAtendente(BaseModel):
    acao: str = Field(pattern="^(fechar|retomar_bot)$")
