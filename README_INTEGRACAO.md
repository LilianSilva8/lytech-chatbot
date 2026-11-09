# Ly Tech Chatbot: integração de canais e atendimento humano

## Estado do projeto

O projeto recebe conversas pelo chat web, WhatsApp Cloud API e Instagram Messaging API. A opção **Falar com um atendente** encaminha a conversa para a área da equipe em `/equipe`. Enquanto houver um atendente aguardando ou respondendo, o bot fica pausado. A equipe pode responder, devolver o atendimento ao bot ou encerrar a conversa.

O chat web continua disponível em `/`. O histórico, contatos e recados são salvos no SQLite local por padrão.

## Configuração local

1. Copie `.env.example` para `.env` e preencha as credenciais. O `.env` é ignorado pelo Git.
2. Defina `AGENT_USERNAME` e `AGENT_PASSWORD` para proteger a área da equipe. Sem essas variáveis, `/equipe` fica desabilitado.
3. Inicie o servidor na pasta do projeto:

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Acesse `http://127.0.0.1:8000/` para o chat e `http://127.0.0.1:8000/equipe` para a caixa da equipe. O navegador pedirá usuário e senha da equipe.

## WhatsApp Business Platform

1. Crie um app Business no Meta for Developers e adicione WhatsApp.
2. Configure uma conta WhatsApp Business e um número elegível. Copie o token de acesso e o **Phone Number ID** para `.env`.
3. Publique este serviço num domínio com HTTPS público. `127.0.0.1` só funciona no seu computador e não recebe webhooks da Meta.
4. No painel do app Meta, configure o callback `https://SEU-DOMINIO/webhooks/meta`, use o valor de `META_WEBHOOK_VERIFY_TOKEN` e assine o campo `messages` do WhatsApp Business Account.
5. Preencha `META_APP_SECRET`; o endpoint valida a assinatura `X-Hub-Signature-256`.

A API oficial exige configuração e permissões do negócio. Para tráfego real, a Meta pode exigir revisão do app e permissões de produção. Respostas enviadas fora da janela de atendimento permitida podem ser rejeitadas pela plataforma.

## Instagram Direct

1. Use uma conta profissional do Instagram (Business ou Creator) e configure um app Meta com o produto de mensagens do Instagram.
2. Gere um token com permissão de mensagens e copie o ID da conta profissional para `.env`.
3. Configure o mesmo callback público HTTPS `https://SEU-DOMINIO/webhooks/meta`, o mesmo verify token e assine os eventos de mensagens do Instagram.
4. Adicione testadores no app durante o desenvolvimento. Para clientes reais, conclua as permissões/revisões exigidas pela Meta.

O código usa por padrão `https://graph.instagram.com` e a versão Graph configurada em `META_GRAPH_VERSION`. Se a configuração do seu app usar outro fluxo de login da Meta, ajuste `INSTAGRAM_GRAPH_BASE_URL` conforme a documentação exibida no painel.

## Variáveis de ambiente

Veja `.env.example`. Não envie tokens ou segredos pelo chat, não os publique em repositórios e mantenha `.env` fora do Git. O projeto carrega esse arquivo automaticamente ao iniciar.

## Comportamento da equipe

- Conversas aguardando atendimento aparecem primeiro em `/equipe`.
- A pessoa da equipe responde ali; a resposta é salva no histórico e enviada pelo mesmo canal de origem.
- **Devolver ao bot** reativa o fluxo automático.
- **Encerrar** fecha a conversa e envia uma mensagem de encerramento.
- O timeout de 30 minutos se aplica ao atendimento automático; conversas em fila humana não expiram automaticamente.

## Limites atuais

Os webhooks processam texto, respostas rápidas/listas do WhatsApp e notificam o cliente quando uma mídia não é interpretada. O app não transcreve áudio, não interpreta imagens, não envia notificações externas à equipe e ainda não tem recuperação de token OAuth. A fila da equipe e as respostas humanas ficam dentro desta aplicação.
