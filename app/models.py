from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from app.database import Base


class Conversa(Base):
    __tablename__ = "conversas"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, index=True)
    canal = Column(String(30), default="web")
    external_user_id = Column(String(150), index=True)
    status = Column(String(30), default="bot", server_default="bot", nullable=False)
    assigned_agent = Column(String(100))
    etapa = Column(String(100), default="menu")
    dados = Column(Text, default="{}")
    erros = Column(Integer, default=0)
    ativa = Column(Integer, default=1)
    ultima_interacao = Column(DateTime(timezone=True), server_default=func.now())
    last_user_message = Column(DateTime(timezone=True))


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True)
    nome = Column(String(150))
    whatsapp = Column(String(30))
    tipo_projeto = Column(String(100))
    empresa = Column(String(200))
    segmento = Column(String(150))
    possui_site = Column(String(30))
    prazo = Column(String(50))
    criado_em = Column(DateTime(timezone=True), server_default=func.now())


class Parceria(Base):
    __tablename__ = "parcerias"

    id = Column(Integer, primary_key=True)
    nome = Column(String(150))
    empresa = Column(String(200))
    perfil = Column(String(100))
    modelo = Column(String(100))
    contato = Column(String(200))
    email = Column(String(200))
    criado_em = Column(DateTime(timezone=True), server_default=func.now())


class Chamado(Base):
    __tablename__ = "chamados"

    id = Column(Integer, primary_key=True)
    protocolo = Column(String(30), unique=True)
    categoria = Column(String(100))
    site = Column(String(255))
    descricao = Column(Text)
    prioridade = Column(String(50))
    status = Column(String(50), default="Aberto")
    criado_em = Column(DateTime(timezone=True), server_default=func.now())


class Mensagem(Base):
    __tablename__ = "mensagens"

    id = Column(Integer, primary_key=True)
    session_id = Column(String(100), index=True)
    remetente = Column(String(30))
    conteudo = Column(Text)
    external_message_id = Column(String(200), index=True)
    criado_em = Column(DateTime(timezone=True), server_default=func.now())


class Recado(Base):
    __tablename__ = "recados"

    id = Column(Integer, primary_key=True)
    session_id = Column(String(100), index=True)
    conteudo = Column(Text, nullable=False)
    criado_em = Column(DateTime(timezone=True), server_default=func.now())
