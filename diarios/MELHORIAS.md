# O que ficou para trás e o que pode melhorar

## Problemas recorrentes
- **Wikimedia Commons recusa pedidos ("429 Too Many Requests")** quase todo dia. As fotos de pessoas acabam vindo do TMDB, que funciona bem, mas o crédito muda. Dá para melhorar esperando alguns segundos entre as buscas.
- **Foto do formato destaque nem sempre é a foto da notícia** (ex.: 23/12, foto de tapete vermelho em vez da primeira imagem oficial de "Play Dead"). O Telegram mostra uma sugestão de foto para troca manual.
- A geração dos cards às vezes demora (23/12: cerca de 3 minutos).

- **Cuidado com contexto que não está na matéria:** em 29/12 e 30/12 o Claude acrescentou à legenda explicações de conhecimento geral (ex.: quem é o Dalai Lama) e precisou corrigir antes de enviar. Regra reforçada: só fatos da notícia.

- **Imagens do Collider não abrem:** o servidor de imagens `static0.colliderimages.com` é bloqueado na rede do Claude (01/01). Quando a matéria for do Collider, usar imagem do TMDB. Se quiser, o dono pode pedir para liberar esse endereço.

## Pendente (depende do dono)
- [ ] Chaves da Meta não configuradas: os posts ainda são publicados à mão (modo manual).
- [ ] Exemplos de legendas no `ESTILO.md` ainda estão em branco.
