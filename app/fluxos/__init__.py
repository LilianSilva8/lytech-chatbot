from app.fluxos import atendente, orcamento, parcerias, servicos, suporte

# Cada chave identifica o prefixo usado em Conversa.etapa.
POR_PREFIXO = {
    "lead_": orcamento,
    "parceria_": parcerias,
    "suporte_": suporte,
    "atendente_": atendente,
}

# Associa as opções do menu aos respectivos fluxos.
POR_OPCAO = {
    "2": orcamento,
    "3": parcerias,
    "4": suporte,
    "5": atendente,
}
