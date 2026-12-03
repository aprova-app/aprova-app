# Desafio diario

## Etapa 1: armazenamento e selecao

O servico `obter_ou_criar_desafio(usuario_id)` cria um simulado de cinco
questoes e retorna `(simulado_id, criado)`. Se ja existir um desafio para
o usuario naquele dia, retorna o mesmo simulado e `False`.

- O dia segue o fuso `America/Sao_Paulo`.
- Considera as duas materias com maior taxa de erros em simulados finalizados.
- Com duas materias, sorteia tres questoes de uma e duas da outra.
- Com apenas uma materia com erros, sorteia as cinco dela.
- Sem erros registrados, sorteia entre todas as questoes validas.
- Usa o mesmo filtro de alternativas completas e gabarito unico da pratica.
- Se faltar questao em uma materia, informa o erro sem gravar um simulado incompleto.

A migration `0006_desafio_diario` adiciona `t_desafio_diario`, sem apagar
ou alterar as questoes existentes. Essa tabela guarda o usuario, a data
e o simulado, impedindo repeticao por usuario e dia. As questoes e sua
ordem continuam em `t_simulado_questao`.

A criacao ocorre em uma unica transacao, com bloqueio do usuario para
evitar dois desafios em requisicoes simultaneas.

Para aplicar a estrutura, execute no ambiente do backend:

```sh
python manage.py migrate
```

Para testar em um banco de testes PostgreSQL:

```sh
python manage.py test apps.enem.tests.test_desafio_diario apps.enem.tests.test_mock_exam_api
```

## Etapa 2: API e pontos

As rotas exigem login e usam apenas o usuario autenticado. Nao e preciso
enviar filtros, data ou identificador de usuario.

### GET /api/v1/daily-challenge/

Consulta o desafio de hoje, sem criar um simulado. Retorna HTTP 200:

```json
{
  "id": null,
  "reference_date": "2026-10-19",
  "status": "AVAILABLE",
  "question_count": 5,
  "reward_points": 50,
  "points": 0
}
```

Os estados sao `AVAILABLE` (ainda nao criado), `IN_PROGRESS` (criado)
e `COMPLETED` (finalizado). O campo `id` identifica o simulado criado.

### POST /api/v1/daily-challenge/

Envie um corpo vazio `{}`. Retorna o mesmo formato do GET, com o `id`
preenchido. Na primeira criacao retorna HTTP 201; se ja existir, HTTP 200
com o mesmo simulado, inclusive se ele ja estiver finalizado.

Se nao houver questoes suficientes, retorna HTTP 422 com `detail`,
sem deixar registros incompletos. O frontend deve exibir essa mensagem.

### Questoes, envio e resultado

Use as rotas de simulados existentes com o `id` retornado:

- `GET /api/v1/mock-exams/{id}/`: busca as questoes sem expor o gabarito.
- `POST /api/v1/mock-exams/{id}/submit/`: envia as cinco respostas.
- `GET /api/v1/mock-exams/{id}/result/`: consulta a correcao salva.

Exemplo de envio (substitua pelos IDs reais das questoes e alternativas):

```json
{
  "answers": [
    {"question_id": 10, "alternative_id": 51},
    {"question_id": 11, "alternative_id": 53},
    {"question_id": 12, "alternative_id": 55},
    {"question_id": 13, "alternative_id": 57},
    {"question_id": 14, "alternative_id": 59}
  ]
}
```

Na finalizacao, recebe 50 pontos independentemente dos acertos, em vez
da pontuacao por dificuldade. Respostas incompletas ou invalidas nao
creditam pontos. Outro envio apos finalizar retorna HTTP 409, inclusive
em requisicoes simultaneas. O total de pontos e o historico usam os
mesmos resultados dos demais simulados.

## Etapa 3: painel

O card do desafio consulta o estado ao abrir o painel, ao voltar para
a janela e a cada minuto. O botao permite comecar, continuar ou ver o
resultado, conforme o estado retornado pela API.

Ao clicar, o frontend chama o POST para recuperar o desafio atual,
mesmo se o dia mudou com o painel aberto. Depois abre a tela existente
de exercicios ou de resultado usando o identificador do simulado.

O fluxo usa os mesmos cookies de sessao e token CSRF dos demais
simulados. Enquanto a requisicao esta em andamento, o botao fica
bloqueado. Mensagens de erro da API aparecem no card.

Para executar os testes de navegador, com o frontend rodando:

```sh
npm run test:daily-challenge
```

O endereco padrao dos testes e `http://localhost:5174`. Para usar outra
porta, configure `TEST_BASE_URL`. Os testes usam Chrome e respostas
simuladas da API, sem criar dados no banco do projeto.

## Verificacao final

O teste `front-end/tests/daily-challenge-real.test.cjs` usa API e banco
reais. Ele cria uma conta de teste, faz login com cookies e CSRF, responde
as cinco questoes pela interface e verifica resultado, historico e pontos.
Tambem confere que o resultado continua salvo depois de recarregar.

Execute esse teste somente em um ambiente descartavel, nunca em producao:

1. Crie um PostgreSQL temporario com o banco `desafio_testes`, sem montar o volume do projeto.
2. Aponte um backend temporario para esse banco e execute `python manage.py migrate`.
3. Nesse banco vazio, carregue `apps/enem/tests/fixtures/desafio_diario.sql` usando `psql -v ON_ERROR_STOP=1 -f`.
4. Inicie a API temporaria, por exemplo em `http://localhost:18001`, com CORS e CSRF permitindo `http://localhost:5175`.
5. Inicie outro frontend com `VITE_API_URL=http://localhost:18001/api/usuarios` e `VITE_MOCK_EXAM_API_URL=http://localhost:18001/api/v1`, na porta 5175.
6. No terminal do frontend, execute os comandos abaixo.
7. Ao terminar, encerre os servidores temporarios e remova o PostgreSQL descartavel.

```powershell
$env:TEST_REAL_API_URL = "http://localhost:18001"
$env:TEST_BASE_URL = "http://localhost:5175"
npm.cmd run test:daily-challenge:real
```

Sem `TEST_REAL_API_URL`, o teste real e ignorado. A fixture inclui apenas
15 questoes ficticias e recusa outros nomes de banco. Ela nao deve ser
usada para popular o banco do projeto.

Para testar normalmente no projeto, basta aplicar a migration
`0006_desafio_diario`, iniciar backend e frontend e abrir o painel com
um usuario autenticado. O banco precisa ter cinco questoes validas nas
materias selecionadas; caso contrario, a API retorna HTTP 422.

Um desafio em andamento pode ser reaberto com as alternativas ja salvas.
Cada escolha e gravada durante a resolucao, como nos demais simulados.
Aguarde o termino do salvamento antes de sair. A correcao e os pontos
continuam ocorrendo somente na finalizacao.
