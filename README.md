# Conclave

Jogo independente de influência e blefe para 2 a 6 pessoas. A interface em português roda no navegador. O servidor mantém a mão, o baralho e o resultado das jogadas no MySQL. Uma sala só precisa de uma pessoa hospedando o serviço. Os convidados abrem o link.

## Começar no Windows com Docker e CMD

Instale e abra o Docker Desktop com contêineres Linux. Extraia o ZIP. Abra o CMD dentro da pasta que contém compose.yaml. Escolha uma senha nova, longa, com letras e números. Substitua o valor de exemplo. Guarde a mesma senha para as próximas execuções, pois o volume do banco persiste.

```bat
set "DB_PASSWORD=TROQUEporUmaSenhaLongaAleatoria"
docker compose up --build
```

Aguarde o Uvicorn iniciar e abra http://localhost:8000. Para parar, use Ctrl+C. Para iniciar de novo em outro CMD, repita o comando set com a mesma senha e rode docker compose up. O MySQL fica na rede interna do Compose.

Para testar na mesma rede doméstica, execute ipconfig, localize o IPv4 do adaptador ativo e abra http://IP_DO_PC:8000 nos dois aparelhos. Use esse endereço já na criação da sala para o convite funcionar. Se solicitado, autorize o acesso apenas em redes privadas. Não exponha a porta do banco. O endereço localhost sempre aponta para o próprio aparelho. Para jogar pela internet, use HTTPS na hospedagem abaixo.

## Alternativa pelo CMD com MySQL instalado

Pré-requisitos usados nos testes são Python 3.12, Node 24 com npm e MySQL 8.4. Entre na pasta extraída. Com o MySQL em execução, rode mysql -u root -p e execute o SQL abaixo com uma senha própria.

```sql
CREATE DATABASE conclave CHARACTER SET utf8mb4;
CREATE USER 'conclave'@'localhost' IDENTIFIED BY 'SENHA_LOCAL';
GRANT ALL ON conclave.* TO 'conclave'@'localhost';
EXIT;
```

```bat
py -3.12 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
npm ci
npm run build
copy .env.example .env
notepad .env
```

Troque SENHA_LOCAL pela senha acima. Codifique caracteres reservados na URL, por exemplo @ como %40. Salve e rode o comando abaixo. A inicialização aplica os arquivos SQL versionados de migrations em ordem. Se ocorrer erro de conexão, confira usuário, senha, porta e se o serviço MySQL foi iniciado. A aplicação exige MySQL.

```bat
python -m uvicorn server:app --host 0.0.0.0 --port 8000 --workers 1 --ws-max-size 4096 --no-access-log
```

Abra http://localhost:8000. Após editar a interface, execute npm run build outra vez. Os testes do navegador usam a porta 8051.

## Jogar

1. Escolha **Criar sala**, apelido, avatar e tempo. Compartilhe **Copiar convite** em privado. O código dá acesso ao lobby. A entrada de novos participantes fecha ao começar.
2. Cada participante marca **Estou pronto**. O anfitrião inicia. Na sala ele também pode remover participantes ou delegar a liderança.
3. Tente conservar uma carta ativa até todos os rivais perderem as duas. Os custos, poderes e seis exercícios estão em **Como jogar**. Em **Jogar → Treinamento** escolha o bot fácil ou difícil.
4. Você pode alegar qualquer papel. Primeiro a mesa decide sobre o desafio, depois sobre o bloqueio e o eventual desafio ao bloqueio. A primeira resposta decisiva válida na ordem do servidor prevalece. Aceitar a primeira janela ainda permite bloquear na próxima.
5. Clique na própria carta para ampliar. Quando precisar revelar uma, clique na carta que deseja perder. Na troca, selecione as duas que serão devolvidas. As cartas cinzas já foram reveladas.
6. O botão **Revanche** reabre a mesma sala e marca quem clicou como pronto. Os demais confirmam presença e o anfitrião inicia a nova partida.

Guarde o código. Para retomar, use o mesmo navegador, perfil e endereço com cookies habilitados. A sessão dura 30 dias. Atualizar a página retoma a mesa. Abrir a mesma sala em outra aba do mesmo perfil substitui a conexão anterior. A sala preserva as cartas durante uma queda. Após GRACE_SECONDS (90 por padrão), a liderança pode mudar e um bot passa a responder enquanto o jogador estiver ausente. Sem humanos conectados, a mesa fica suspensa. No reinício do serviço, a decisão pendente ganha um novo prazo.

Sem cronômetro, respostas humanas aguardam confirmação. Com 15, 30 ou 60 segundos, esgotar o prazo aceita uma reação, mantém a mão na troca, revela a primeira carta em uma perda, recebe renda ou aplica o golpe obrigatório no primeiro adversário ativo. Em duelos, o primeiro jogador recebe uma moeda. A ação paga desmentida é reembolsada e o bloqueio mantém o custo.

## GitHub e Render

Crie um repositório vazio pelo GitHub. No CMD, com Git instalado, substitua SEU_USUARIO e revise os arquivos listados antes do commit. Nunca envie .env, certificados privados, dumps ou capturas de partidas reais.

```bat
git init
git branch -M main
git add .
git status
git commit -m "Primeira versão do Conclave"
git remote add origin https://github.com/SEU_USUARIO/conclave.git
git push -u origin main
```

1. Provisione um MySQL externo com acesso remoto, tabelas JSON e permissão de criar tabelas. Copie host, porta, base, usuário e senha. Confira se o provedor oferece TLS verificado. Para produção use conexão verificada e configure MYSQL_CA apontando para o arquivo de CA do provedor em Secret Files, por exemplo /etc/secrets/ca.pem. Sem essa opção, o aplicativo não força verificação de certificado.
2. No Render crie um Blueprint a partir do repositório com render.yaml ou um Web Service Docker gratuito na raiz usando o Dockerfile. Escolha um nome disponível e mantenha uma única instância e um processo. A imagem compila o Vite e o FastAPI serve os arquivos e WebSockets na mesma porta.
3. Registre DATABASE_URL nos segredos do serviço no formato mysql+pymysql://USUARIO:SENHA@HOST:PORTA/BANCO. Ajuste GRACE_SECONDS se desejar. Não use localhost para um banco externo. O Compose é para execução local.
4. Após o deploy, abra /health e confira a resposta ok. Entre pelo endereço HTTPS do serviço e valide a lista de testes manuais abaixo. Para atualizar, faça novo commit e push. As migrações rodam ao iniciar. Faça backup antes de alterações de esquema.

### Limites consultados

- [Render Free](https://render.com/docs/free) oferece 750 horas por mês por workspace, compartilhadas entre serviços. O serviço pode dormir depois de 15 minutos sem tráfego recebido. A primeira conexão pode demorar. O disco local é efêmero.
- [Filess.io](https://docs.filess.io/docs/pricing/plans/) anuncia dois bancos gratuitos de 10 MB e cinco conexões MySQL por banco. O pool usa até quatro. É uma opção para avaliar em testes pequenos. A compatibilidade com o provedor não foi testada. Monitore uso, histórico e backups. Não há expurgo automático.
- MySQL Community local dispensa assinatura. A oferta gratuita dos provedores pode mudar. Consulte os painéis antes de confirmar qualquer cobrança.

## Testes

Use uma base MySQL separada para testes, com as mesmas permissões. Os testes gravam dados. Com o ambiente Python ativado, configure DATABASE_URL no CMD para a base de teste, usando seus próprios valores.

```bat
set "DATABASE_URL=mysql+pymysql://USUARIO:SENHA@127.0.0.1:3306/conclave_test"
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
npm ci
npm run build
npm test
python -m pytest -q
python browser_test.py
```

O último script inicia e reinicia um servidor local, abre contextos independentes e gera capturas locais. Para encerrar a seleção da base de teste, feche o CMD. Antes de convidar pessoas, repita em dois aparelhos reais com a URL publicada. Verifique convite, prontidão, desafio, bloqueio, perda, troca, queda de rede, retorno, vitória e revanche.

## Arquitetura e manutenção

- game.py implementa turn, challenge, block, counter, lose, exchange e over. As transições imediatas são funções. O alvo integra a ação atômica. O bot recebe a mesma projeção filtrada que o jogador.
- server.py valida origem, sessão, disponibilidade, etapa, alvo e custos. A fila serializa as decisões. A versão da sala ordena as réplicas. Uma etapa separada evita que o chat invalide uma decisão. A unicidade do evento no banco impede a reaplicação. O chat guarda as últimas 80 mensagens.
- db.py usa SQLAlchemy e PyMySQL. A transação persiste um retrato privado da sala, entradas públicas, participantes e resultado. Só conceda acesso ao banco a administradores de confiança. As mãos ficam em claro no banco. Não publique seu conteúdo.
- main.tsx, ui.ts, useRoom.ts, style.css e sound.ts separam interface, disponibilidade, comunicação, visual e som. A trilha é sintetizada localmente. A ilustração da corte é original, gerada por IA. Licenças das fontes em public.
- O jogo usa as regras fornecidas no projeto, com consulta ao [manual em português](https://www.fclar.unesp.br/Home/Biblioteca/jogos-coup-manual.pdf). O nome Conclave é provisório. Não há associação oficial com a editora.

Consulte STATUS.md para resultados e limites da validação.
