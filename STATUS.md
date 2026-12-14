# Registro da versão 1.0.0

## Trabalho executado

1. Conferência das regras enviadas com o manual, incluindo duelo, bloqueio pago e desafio.
2. Motor no servidor, testes de transições, contabilidade de cartas e simulações.
3. Salas, sessões sem cadastro, restauração MySQL, chat e WebSocket.
4. Tema bordô, cartas ilustradas, mesa responsiva e controles por teclado.
5. Preferências locais, som e trilha sintetizados, histórico e chat separados.
6. Treinamento individual em dois níveis e tutorial de seis perguntas com feedback.
7. Testes de integração no Chromium e de seis sessões WebSocket no servidor.
8. Build Vite, arquivos Docker, blueprint para Render e instruções de publicação.

## Evidências locais

- npm ci e npm run build passaram com Node 24.24.0 e TypeScript. Três testes de frontend passaram.
- Python 3.12, MySQL Community 8.4.13, 29 testes passaram. A suíte executou 100 partidas para cada tamanho de mesa de dois a seis jogadores, com contagem das 15 cartas em cada transição. Dois avisos de depreciação das dependências de teste (AnyIO/pytest e Starlette/httpx).
- Integração com seis sessões verificou projeções secretas, entrada tardia, ação fora de turno e dois desafios para a mesma etapa. O banco rejeitou a segunda gravação com o mesmo evento.
- Playwright e Chromium local em dois contextos isolados de 1280 × 810 e 390 × 844. Convite, chat, reinício do servidor, recuperação das mãos após recarga, bloqueio, desafio, perda, golpe, vitória e revanche passaram. Um terceiro contexto abriu o treinamento e recebeu uma decisão.
- Foi necessário usar MySQL por TCP e Chromium alternativo no ambiente. O horário de início foi ajustado para segundos inteiros depois que um teste detectou divergência de frações de segundo ao reler o JSON.

## Antes de considerar a publicação concluída

- Executar Docker Compose e o Blueprint no ambiente de destino. Docker não estava instalado no ambiente de teste. Nenhum repositório ou serviço externo foi criado. Nenhuma credencial acompanha a entrega.
- Validar HTTPS, TLS do banco, WebSockets, Android/iOS, dois dispositivos físicos, troca de rede e retorno automático sem recarga. As dimensões móveis foram testadas por emulação de janela.
- O teste de navegador não percorre todas as ações. A troca, os pagamentos e as combinações de bloqueio foram verificados no motor. Prazos, substituição por bot, transferência de liderança e opções de acessibilidade ainda precisam de validação completa em uso real.
- O tutorial é um quiz guiado. A mesa usa indicadores de baralho e banco e adversários agrupados acima da mão. A prova do papel fica registrada no histórico. As estatísticas são totais da partida.
- A versão usa uma instância e serializa as salas em uma fila global. Salas e eventos persistem sem expiração automática. Avaliar retenção, rate limiting por IP, testes de carga, monitoramento e auditoria de segurança antes de abrir ao público em escala. O código de convite é a autorização de entrada no lobby. Remover alguém não invalida o convite.
