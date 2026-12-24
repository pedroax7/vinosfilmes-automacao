# 📥 Aba: bot de colaboradores

Separada dos posts diários. Aqui você ou um colaborador mandam uma notícia para o bot do Telegram (link, texto ou **print**) e recebem de volta a arte e a legenda prontas, no mesmo layout da página.

## Como funciona

1. Alguém manda a notícia para o bot (no grupo ou no privado do bot).
2. O bot responde "📥 Recebido!" e guarda o pedido na fila (`fila.json`).
3. O Claude confere a fila **de hora em hora, das 8h à 1h** (horário de Brasília), e o pedido vira post. **Prints são conferidos antes** em sites confiáveis. Se não der para confirmar, o post sai do mesmo jeito, com o aviso "⚠️ Não consegui confirmar a veracidade…".
4. O post pronto chega no Telegram, marcado "📥 Enviada por …". Se o Claude não confirmar a notícia, o bot responde "🔎 Não vou fazer o post desta notícia" com o motivo.
5. Pedido que ficar 3 dias sem resposta expira, e o bot avisa.

> O bot do Telegram é o mesmo dos posts diários (um bot só, um token só). A separação é de código, fila, rascunhos e documentação.

## Configuração

**Jeito recomendado: grupo**
1. Crie um grupo no Telegram com você e o colaborador.
2. No **@BotFather**: `/setprivacy` → escolha o bot → **Disable** (para o bot ler os links e prints do grupo).
3. Adicione o bot ao grupo (se já estava, tire e adicione de novo depois do passo 2).
4. Mande `/start` no grupo. O bot responde com o chat id do grupo (número negativo).
5. No GitHub (*Settings → Secrets and variables → Actions*), crie o segredo **`TELEGRAM_GRUPO_ID`** com esse número (com o `-`).
6. Deixe o **`TELEGRAM_CHAT_ID`** com o número do **seu privado** com o bot (mande `/start` no privado para ver). Assim os posts diários continuam chegando no seu privado, e só os pedidos e posts dos colaboradores vão para o grupo.

No grupo, links e prints viram pedidos. Mensagens só de texto são conversa normal, e o bot ignora.

**Alternativa: cada um no privado do bot**
O colaborador manda `/start` ao bot e passa o número para você. Crie o segredo **`TELEGRAM_COLABORADORES`** com ele (vários: separe por vírgula).

## Arquivos desta aba

| Arquivo | O que é | Quem mexe |
|---|---|---|
| `INSTRUCOES_CLAUDE.md` | Passo a passo do Claude para atender pedidos | Dono |
| `bot.py` | Parte do bot que recebe pedidos e entrega posts | — |
| `preparar.py` | Comandos do Claude (`pedidos`, `gerar`, `recusar`) | — |
| `fila.json`, `prints/` | Pedidos recebidos | Só o bot |
| `rascunhos/`, `recusas/` | Posts prontos e pedidos recusados | Claude |
| `CHANGELOG.md` | Versões do bot de colaboradores | Claude |
| `HISTORICO.md` | Pedidos atendidos e recusados | Claude |
| `MELHORIAS.md` | O que ficou para trás e o que pode melhorar | Claude e dono |
