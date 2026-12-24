# Instruções para o Claude: atender os pedidos dos colaboradores

Esta aba é separada dos posts diários. Aqui chegam notícias (links, textos ou prints) que o dono ou os colaboradores mandaram para o bot do Telegram. Cada pedido vira **um post**, no mesmo layout e com as mesmas regras de escrita dos posts diários (`ESTILO.md` e as regras do `INSTRUCOES_CLAUDE.md` da raiz). Trabalhe de forma enxuta: o plano do dono tem limite de uso.

1. `git pull --rebase` e `pip install -q -r requirements.txt` (se ainda não fez nesta rodada).
2. Rode `python colaboradores/preparar.py pedidos`. Se não houver pedidos, pare aqui.
3. Para cada pedido:
   - **Link ou texto:** use o texto da matéria que a saída mostra.
   - **PRINT** (a saída mostra `PRINT: <caminho>`): olhe a imagem e **confira se a notícia é verdadeira antes de fazer o post**. Procure a mesma informação em fonte confiável: primeiro em `python preparar.py noticias`; se não estiver lá, faça no máximo 2 buscas na web. Conta como confirmação um site de notícias conhecido ou o canal oficial do estúdio, da distribuidora ou da pessoa. Print de rede social, de fã-clube ou de site desconhecido não confirma nada sozinho. Se confirmar, use como fonte o site confiável (não o print) e só os fatos que ele confirma. **Se não conseguir confirmar, faça o post do mesmo jeito** com o que o print mostra (fonte: o site que aparece no print, ou "print enviado por colaborador") e ponha no post o campo `"aviso": "Não consegui confirmar a veracidade desta notícia: <motivo curto>"`. O aviso aparece no Telegram, não na legenda. Na legenda, não afirme como certo o que não foi confirmado.
   - **Link que não abre** (site bloqueado na rede ou fora do ar): não recuse por isso. Use o texto da mensagem, procure a mesma notícia em outro site (no máximo 2 buscas) e, se não achar, faça o post com o que tiver e o `aviso` explicando.
   - **Não dá para fazer** (notícia comprovadamente falsa, mensagem sem nenhuma informação utilizável, assunto fora de cinema e séries): rode `python colaboradores/preparar.py recusar <id> "motivo curto"` (ex.: "Não encontrei essa notícia em nenhum site confiável; parece boato."). O bot avisa quem mandou.
   - **TROCAR FOTO** (o dono respondeu "outra foto" a um card no Telegram): rode o comando que a saída mostra (`python colaboradores/preparar.py trocar-foto <id>`). Ele refaz o card com outra imagem e o card novo substitui o antigo no Telegram. Se o card for antigo e não tiver a busca guardada, passe `filme|serie|pessoa "nome" [ano]` escolhendo pelo título. Se não houver outra foto ou o card não existir mais, recuse com o motivo. Não precisa escrever `posts.json` para esse pedido.
   - Faça o post mesmo que o assunto se pareça com algum post recente: a pessoa está esperando a resposta.
4. Escreva `posts.json` como nos posts diários (card normal), mas cada post leva `"pedido": "<id>"` e, no lugar de `numero`, `"noticia": {"fonte": "nome do site", "link": "link", "titulo": "título da notícia"}`.
5. Rode `python colaboradores/preparar.py gerar posts.json`. Os cards vão para `colaboradores/rascunhos/`. Se for conferir foto, olhe no máximo 2 cards. Depois apague `posts.json` e `teste_imagem.jpg`.
6. Atualize a documentação desta aba:
   - `colaboradores/HISTORICO.md`: uma linha por pedido atendido ou recusado (data, quem mandou, título ou motivo).
   - `colaboradores/MELHORIAS.md`: só se algo deu errado ou você notou algo que pode melhorar.
7. Salve no GitHub:
   ```
   git add colaboradores/rascunhos/ colaboradores/recusas/ colaboradores/HISTORICO.md colaboradores/MELHORIAS.md
   git commit -m "Pedidos dos colaboradores"
   git push
   ```
   Se o push for recusado, rode `git pull --rebase` e tente de novo. Não mexa em `colaboradores/fila.json` nem em `colaboradores/prints/` (são do bot).
8. Termine com a lista dos pedidos atendidos e recusados (com o motivo).
