# O que ficou para trás e o que pode melhorar

## Pendente (depende do dono)
- [ ] **Configurar o grupo do Telegram** (passo a passo no `README.md` desta aba). Sem isso, ninguém consegue mandar pedidos.
- [ ] **Testar no Telegram de verdade.** Até agora tudo foi testado só com o Telegram simulado.

## Pode melhorar
- **Resposta mais rápida:** hoje o Claude confere a fila de hora em hora (tarefa agendada "Vinos Filmes: pedidos dos colaboradores"). Para sair em minutos, o bot precisaria de uma IA própria (chave da API do Claude, paga por uso).
- Cada rodada de hora em hora gasta um pouco do limite do Pro mesmo sem pedidos. Se pesar, dá para espaçar (ex.: de 2 em 2 horas).
- **Bot separado no Telegram:** dá para ter um bot só para colaboradores, com outro token criado no @BotFather.
- O bot verifica o Telegram a cada 15 minutos (GitHub Actions), então até o "Recebido!" pode levar alguns minutos.

- 23/12/2026: www.ingresso.com está bloqueado na rede da sessão do Claude, então prints de matérias do ingresso.com não podem ser conferidos direto na fonte. Liberar esse host no ambiente (ou pedir aos colaboradores que mandem o link em vez do print) evita recusas desnecessárias.
- 23/12/2026 (20h): segunda recusa seguida pelo mesmo motivo (link do ingresso.com, agora mandado como link). O preparar.py também não abre o ingresso.com. Sugestão ao dono: liberar www.ingresso.com nas configurações de rede do ambiente do Claude.
