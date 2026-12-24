# Versões do bot de colaboradores

## v2.4 · 24/12/2026
- **Posts diários e posts de colaboradores em conversas separadas:** novo segredo `TELEGRAM_GRUPO_ID`. Os diários vão para o privado do dono (`TELEGRAM_CHAT_ID`); os pedidos e os posts dos colaboradores, para o grupo. Os botões funcionam nos dois lugares.
- Sem `TELEGRAM_GRUPO_ID`, tudo continua indo para a conversa do `TELEGRAM_CHAT_ID`, como antes.

## v2.2 · 23/12/2026
- Notícia que não deu para confirmar **vira post do mesmo jeito**, com o aviso "⚠️ Não consegui confirmar a veracidade…" no Telegram (fora da legenda).
- Link que não abre não é mais motivo para recusar: o Claude procura em outro site ou usa o texto da mensagem.
- Liberados na rede do Claude: ingresso.com, Omelete, AdoroCinema, CinePOP, Jovem Nerd, g1, Papelpop, Legião dos Heróis, Screen Rant, Empire e Rotten Tomatoes.
- Recusa só para notícia comprovadamente falsa, mensagem sem informação ou assunto fora de cinema e séries.

## v2.1 · 23/12/2026
- Tarefa agendada própria: o Claude confere a fila **de hora em hora, das 8h à 1h**, numa sessão separada dos posts diários.
- A tarefa da manhã agora também atualiza a aba `diarios/` (histórico, agenda e melhorias).

## v2.0 · 23/12/2026
- Virou uma **aba separada** dos posts diários: pasta `colaboradores/` com código, fila, prints, rascunhos, instruções e documentação próprios.
- A fila saiu do `estado.json` e foi para `colaboradores/fila.json` (pedidos antigos migram sozinhos).
- Os posts dos colaboradores ficam em `colaboradores/rascunhos/`, separados dos diários.
- Comandos do Claude agora em `colaboradores/preparar.py`.

## v1.2 · 23/12/2026
- O bot aceita **prints** (foto ou imagem enviada como arquivo).
- O Claude confere a notícia do print em fonte confiável antes de postar; se não confirmar, o bot avisa o motivo.
- Novo comando para recusar um pedido com motivo (vale também para link quebrado ou assunto fora de cinema).

## v1.1 · 23/12/2026
- Funciona num **grupo do Telegram** com o dono e os colaboradores: links mandados no grupo viram pedidos e o post pronto chega uma vez só, no grupo.

## v1.0 · 23/12/2026
- Colaboradores (segredo `TELEGRAM_COLABORADORES`) mandam links ao bot; o Claude faz o post na rodada da manhã e o bot entrega arte + legenda ao colaborador e ao dono.
- Pedidos sem resposta expiram em 3 dias, com aviso.
