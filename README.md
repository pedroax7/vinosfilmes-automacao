# 🎬 Automação de notícias de cinema

Todo dia de manhã, o **Claude (pelo seu plano Pro, sem chave paga)** lê as principais notícias de cinema (Deadline, The Hollywood Reporter, Variety, IndieWire, TheWrap e Collider), escolhe as 5 melhores, escreve as legendas em português e cria as imagens. Os rascunhos chegam no seu **Telegram**. Quando você toca em **✅ Publicar**, o post sai no **Facebook e no Instagram**.

## Quem faz o quê

| Quem | Quando | O que faz | Custo |
|---|---|---|---|
| Claude (tarefa agendada no Claude Code) | 1 vez por dia, de manhã | Escolhe as notícias, escreve as legendas, cria os cards e salva tudo no GitHub | Já incluso no Pro (usa parte do seu limite de uso) |
| GitHub Actions (`main.py`, sem IA) | A cada 15 minutos | Manda os rascunhos para o Telegram, lê seus botões e publica | Grátis |

## No dia a dia

> **Modo manual (o atual):** enquanto as chaves da Meta não estiverem configuradas, a automação **não posta sozinha**. Ela te entrega no Telegram a arte (segure a imagem e toque em "Salvar") e a legenda (segure e toque em "Copiar"). Você posta no Instagram e no Facebook como já faz hoje. Depois toque em **✅ Postei** ou **🗑️ Não vou usar**: isso só serve para o Claude saber o que já saiu e não repetir assuntos.
>
> O texto abaixo descreve o modo automático, que passa a valer se um dia você configurar a Meta (passo 3).

De manhã chegam 5 rascunhos no Telegram, cada um com a imagem, a fonte, o link original, o motivo da escolha e a legenda com dois botões:

- **✅ Publicar**: posta no Facebook e no Instagram (em até ~15 minutos). Dá para aprovar todos de uma vez ou ir soltando ao longo do dia.
- **🗑️ Descartar**: não posta.

Outras coisas que você pode fazer:
- **Editar a legenda:** use "Responder" na mensagem da legenda e mande o texto novo **completo**, com as hashtags. Depois toque em ✅ Publicar.
- **`/pendentes`:** reenvia os rascunhos que ainda não foram respondidos.

Rascunhos com mais de 7 dias são apagados automaticamente.

### Grupo com colaboradores (recomendado)

Em vez de cada um falar com o bot no privado, dá para usar um grupo com você, o colaborador e o bot. Tudo chega uma vez só, no grupo, e vocês dois veem.

1. Crie o grupo no Telegram com você e o colaborador.
2. No **@BotFather**, mande `/setprivacy`, escolha o bot e toque em **Disable** (assim o bot consegue ler os links mandados no grupo).
3. Adicione o bot ao grupo (se ele já estava lá, tire e adicione de novo depois do passo 2).
4. Mande `/start` no grupo. O bot responde com o chat id do grupo (um número negativo, como `-1001234567890`).
5. No GitHub, troque o segredo **`TELEGRAM_CHAT_ID`** por esse número. O `TELEGRAM_COLABORADORES` não é necessário no grupo.

A partir daí, os 5 rascunhos diários chegam no grupo, e qualquer link ou print mandado no grupo vira pedido de post. Mensagens só de texto são conversa normal, e o bot ignora. Os dois podem tocar nos botões e editar a legenda.

### Colaboradores mandando notícias

Um colaborador pode mandar links de notícias para o bot, que devolve a arte e a legenda prontas, no mesmo layout dos posts diários.

1. O colaborador abre o bot no Telegram e manda `/start`. O bot responde com o **chat id** dele.
2. No GitHub, em *Settings → Secrets and variables → Actions*, crie (ou edite) o segredo **`TELEGRAM_COLABORADORES`** com esse número. Para mais de um colaborador, separe por vírgula: `111111,222222`.
3. Pronto. Agora ele manda o link (ou o texto) da notícia e recebe "📥 Recebido!". Você recebe um aviso.
4. Na próxima rodada do Claude (de manhã), a notícia vira post. O colaborador recebe a arte e a legenda, e você recebe o rascunho com os botões de sempre, marcado "📥 Enviada por …".

Se em 3 dias não der para fazer o post (link quebrado, assunto fora de cinema), o bot avisa os dois.

**Prints:** também dá para mandar um print (foto ou imagem) da notícia, no grupo ou no privado. Nesse caso o Claude primeiro confere se a notícia é verdadeira em sites confiáveis. Se confirmar, faz o post usando o site confiável como fonte. Se não confirmar, o bot responde "🔎 Não vou fazer o post desta notícia" com o motivo.

---

## Configuração (uma vez só)

Você vai criar algumas "chaves" e guardar todas no GitHub. Separe uns 40 minutos.

### 1. GitHub (onde a automação mora e roda)

1. Crie uma conta em https://github.com, se ainda não tiver.
2. Crie um repositório novo e envie todos os arquivos desta pasta para ele.
   - **Público ou privado?** No repositório público, o GitHub Actions é grátis e ilimitado. As suas chaves continuam secretas, mas qualquer pessoa pode ver o código e os rascunhos. No privado, o plano grátis dá 2.000 minutos por mês, e esta automação usa algo perto disso. Se escolher o privado, acompanhe o uso em *Settings → Billing*.

### 2. Bot do Telegram (onde você aprova)

1. No Telegram, abra uma conversa com **@BotFather** e mande `/newbot`.
2. Escolha um nome e um usuário para o bot (o usuário precisa terminar em `bot`).
3. O BotFather te dá um **token** (algo como `123456:ABC-...`). Guarde como **`TELEGRAM_BOT_TOKEN`**.
4. O **`TELEGRAM_CHAT_ID`** você pega depois, no passo 5.

### 3. Facebook e Instagram (opcional: só para postar automaticamente)

> Os menus da Meta mudam de nome com frequência. Se algo estiver diferente, me pergunte que eu te ajudo.

**a) Prepare as contas**
- O Instagram precisa ser **conta profissional** (Criador de conteúdo ou Empresa). No app do Instagram: *Configurações → Tipo de conta e ferramentas*.
- O Instagram precisa estar **vinculado à sua Página do Facebook**. Na Página: *Configurações → Contas vinculadas → Instagram*.

**b) Crie o app de desenvolvedor**
1. Acesse https://developers.facebook.com, entre com o seu Facebook e clique em **Meus apps → Criar app**.
2. Escolha o tipo/caso de uso **Empresa (Business)** ou **"Gerenciar tudo na sua Página"**.
3. No painel do app, adicione o produto **Instagram** (API do Instagram com login do Facebook).
4. Deixe o app em **modo de desenvolvimento**. Não precisa de análise da Meta, porque só você (administrador do app e da página) vai usar.

**c) Gere o token da Página**
1. Abra o **Graph API Explorer**: https://developers.facebook.com/tools/explorer
2. À direita, em "Meta App", escolha o seu app.
3. Em **Permissões**, adicione: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`, `instagram_content_publish` e `business_management`.
4. Clique em **Generate Access Token** e autorize, marcando a sua Página e o seu Instagram.
5. Esse token dura só 1 hora. Para estendê-lo, abra o **Depurador de token**: https://developers.facebook.com/tools/debug/accesstoken. Cole o token, clique em **Depurar** e depois em **Estender token de acesso**. Copie o token novo.
6. Volte ao Graph API Explorer, cole o token estendido no campo de token e consulte: `me/accounts`
7. A resposta mostra a sua Página com:
   - `id` → guarde como **`META_PAGE_ID`**
   - `access_token` → guarde como **`META_PAGE_TOKEN`** (esse token da página **não expira**)
8. Agora consulte: `SEU_PAGE_ID?fields=instagram_business_account` (troque pelo número da página).
   - O `id` que aparece → guarde como **`META_IG_USER_ID`**

### 4. Guarde as chaves no GitHub

No seu repositório, vá em **Settings → Secrets and variables → Actions → New repository secret** e crie um segredo para cada chave:

| Nome | O que é |
|---|---|
| `TELEGRAM_BOT_TOKEN` | token do BotFather |
| `TELEGRAM_CHAT_ID` | o seu número no Telegram (passo 5) |
| `META_PAGE_TOKEN` | token da Página |
| `META_PAGE_ID` | id da Página |
| `META_IG_USER_ID` | id do Instagram |

### 5. Ligue e teste

1. No repositório, abra a aba **Actions** e, se o GitHub pedir, clique em **"I understand my workflows, go ahead and enable them"**.
2. No Telegram, abra o seu bot e mande `/start`.
3. Em **Actions → Automação de cinema → Run workflow**, rode a automação na hora. Em 1 ou 2 minutos, o bot te responde com o seu **chat id**. Salve esse número como `TELEGRAM_CHAT_ID` (passo 4).

### 6. Fotos dos cards (TMDB e Wikimedia)

- **Filmes e séries:** vêm do TMDB. Crie uma conta grátis em https://www.themoviedb.org, abra *Configurações → API* e peça uma chave (uso pessoal). Copie o **"Token de leitura da API"** (API Read Access Token), o texto longo que começa com `eyJ`.
  - Esse token não vai no GitHub: quem usa é o Claude, de manhã. Ele vai te pedir o token num formulário seguro.
- **Atores e diretores:** vêm do Wikimedia Commons (fotos com licença livre). Não precisa de conta. O crédito do fotógrafo sai automaticamente no card.
- Se nenhuma imagem boa for encontrada, o card sai só com texto, com a logo e o fundo escuro.

### 7. Tarefa agendada do Claude

Essa parte o Claude configura com você numa conversa do Claude Code: ele cria uma tarefa diária que segue o arquivo `INSTRUCOES_CLAUDE.md`. Para mudar o horário ou pausar, peça na conversa.

---

## Personalizar

- **`config.py`:** nome e @ da página, cores do card, quantidade de posts por dia e fontes de notícias.
- **`ESTILO.md`:** tom, assuntos preferidos, formato e exemplos de legendas. É texto normal; escreva como se explicasse para uma pessoa.

## Cuidados

- **Direitos autorais:** a automação reescreve as notícias com outras palavras, cita a fonte não usa as fotos dos sites de notícias e coloca o crédito das imagens do TMDB e do Wikimedia no card. Mesmo assim, revise o texto antes de aprovar.
- **Confira os fatos:** a IA foi instruída a não inventar nada, mas pode errar. Você é o editor. Se precisar, use o link no rascunho para checar.
- **Facebook e Instagram:** a Meta vê com desconfiança contas que postam de forma muito robotizada. Por isso, é bom manter a aprovação manual e postar em ritmo regular.
