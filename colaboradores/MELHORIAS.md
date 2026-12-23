# O que ficou para trás e o que pode melhorar

## Pendente (depende do dono)
- [ ] **Configurar o grupo do Telegram** (passo a passo no `README.md` desta aba). Sem isso, ninguém consegue mandar pedidos.
- [ ] **Testar no Telegram de verdade.** Até agora tudo foi testado só com o Telegram simulado.
- [ ] **Decidir como o Claude vai atender a fila:** hoje não há nenhuma rodada agendada só para esta aba (veja abaixo).

## Pode melhorar
- **Resposta imediata:** hoje o post só sai na rodada do Claude. Para sair em minutos, o bot precisaria de uma IA própria (chave da API do Claude, paga por uso) ou de rodadas agendadas mais frequentes (gastam o limite do plano Pro).
- **Bot separado no Telegram:** dá para ter um bot só para colaboradores, com outro token criado no @BotFather.
- O bot verifica o Telegram a cada 15 minutos (GitHub Actions), então até o "Recebido!" pode levar alguns minutos.
