# 🎬 Automação de notícias de cinema

Busca as principais notícias de cinema (Deadline, The Hollywood Reporter, Variety, IndieWire, TheWrap e Collider), escolhe as mais relevantes, reescreve em português com o Claude, cria a imagem do post e **te manda no Telegram para aprovar**. Quando você toca em **✅ Publicar**, ela posta no Facebook e no Instagram.

## Como funciona no dia a dia

Nos horários do `config.py` (por padrão 9h, 12h, 15h, 18h e 21h), você recebe no Telegram:

1. a imagem do post, com a fonte, o link original e o motivo da escolha;
2. a legenda pronta, com três botões:
   - **✅ Publicar**: posta no Facebook e no Instagram;
   - **🔄 Outra notícia**: descarta esta e prepara outra;
   - **🗑️ Descartar**: descarta e espera o próximo horário.

Outras coisas que você pode fazer:
- **Editar a legenda:** use "Responder" na mensagem da legenda e mande o texto novo. Depois toque em ✅ Publicar.
- **Pedir um post fora de hora:** mande `/agora` para o bot.

> ⏱️ A automação roda a cada 15 minutos. Por isso, depois que você aprova, o post pode levar até uns 15 minutos para sair.

---

## Configuração (uma vez só)

Você vai criar 4 "chaves" e guardar todas no GitHub. Separe uns 40 minutos.

### 1. GitHub (onde a automação mora e roda)

1. Crie uma conta em https://github.com, se ainda não tiver.
2. Crie um repositório novo e envie todos os arquivos desta pasta para ele.
   - **Público ou privado?** No repositório público, o GitHub Actions é grátis e ilimitado. As suas chaves continuam secretas, mas qualquer pessoa pode ver o código e os rascunhos. No privado, o plano grátis dá 2.000 minutos por mês, e esta automação usa algo perto disso. Se escolher o privado, acompanhe o uso em *Settings → Billing*.

### 2. Chave do Claude (a IA que escreve)

1. Entre em https://console.anthropic.com e crie uma conta. Ela é separada da assinatura do Claude.
2. Em **Billing**, coloque créditos. Uns US$ 10 já dão para começar.
3. Em **API Keys**, clique em **Create Key** e copie a chave (começa com `sk-ant-`).
4. Guarde como **`ANTHROPIC_API_KEY`** (passo 5).

💰 **Custo estimado:** uns US$ 0,05 a 0,10 por post preparado, ou seja, de US$ 10 a 20 por mês com 5 posts por dia. Para gastar cerca da metade, troque `MODELO_CLAUDE` no `config.py` para `"claude-sonnet-5-5"`.

### 3. Bot do Telegram (onde você aprova)

1. No Telegram, abra uma conversa com **@BotFather** e mande `/newbot`.
2. Escolha um nome e um usuário para o bot (o usuário precisa terminar em `bot`).
3. O BotFather te dá um **token** (algo como `123456:ABC-...`). Guarde como **`TELEGRAM_BOT_TOKEN`**.
4. O **`TELEGRAM_CHAT_ID`** você pega depois, no passo 6.

### 4. Facebook e Instagram (a parte mais chata, mas é só uma vez)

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

### 5. Guarde as chaves no GitHub

No seu repositório, vá em **Settings → Secrets and variables → Actions → New repository secret** e crie um segredo para cada chave:

| Nome | O que é |
|---|---|
| `ANTHROPIC_API_KEY` | chave do Claude |
| `TELEGRAM_BOT_TOKEN` | token do BotFather |
| `TELEGRAM_CHAT_ID` | o seu número no Telegram (passo 6) |
| `META_PAGE_TOKEN` | token da Página |
| `META_PAGE_ID` | id da Página |
| `META_IG_USER_ID` | id do Instagram |
| `TMDB_API_KEY` | *(opcional, ver abaixo)* |

### 6. Ligue e teste

1. No repositório, abra a aba **Actions** e, se o GitHub pedir, clique em **"I understand my workflows, go ahead and enable them"**.
2. No Telegram, abra o seu bot e mande `/start`.
3. Em **Actions → Automação de cinema → Run workflow**, rode a automação na hora. Em 1 ou 2 minutos, o bot te responde com o seu **chat id**. Salve esse número como `TELEGRAM_CHAT_ID` (passo 5).
4. Mande `/agora` para o bot e rode o workflow de novo. Você deve receber o primeiro rascunho. 🎉

---

## Personalizar

Tudo fica no **`config.py`**: nome e @ da página, tom das legendas, exemplos de estilo, cores do card, horários e fontes de notícias.

### Fotos de filmes no fundo do card (opcional)

Sem configuração extra, o card usa um fundo com degradê. Se você criar uma chave gratuita do TMDB (https://www.themoviedb.org/settings/api) e salvar como `TMDB_API_KEY`, o card passa a usar uma imagem oficial do filme como fundo. Leia os termos de uso do TMDB, que pedem atribuição e têm regras para uso comercial.

## Cuidados

- **Direitos autorais:** a automação reescreve as notícias com outras palavras, cita a fonte e não usa as fotos dos sites. Mesmo assim, revise o texto antes de aprovar.
- **Confira os fatos:** a IA foi instruída a não inventar nada, mas pode errar. Você é o editor. Se precisar, use o link no rascunho para checar.
- **Facebook e Instagram:** a Meta vê com desconfiança contas que postam de forma muito robotizada. Por isso, é bom manter a aprovação manual e postar em ritmo regular.
