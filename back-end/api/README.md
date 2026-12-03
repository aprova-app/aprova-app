<!--============================================================================
 Projeto       : TCC - Aprova-app
 Modulo        : Back-end
 Camada        : API REST

 Arquivo       : README.md
 Tipo          : Documentacao de API

 Objeto        : Endpoints
 Nome          : APIs para Geracao de Simulados

 Descricao     : Documento responsavel por descrever os endpoints da API
                 utilizados para carregar a tela de geracao de simulados e
                 criar um novo simulado a partir dos filtros selecionados pelo
                 usuario.

 Autor         : Equipe Aprova App
 Data Criacao  : 22/08/2026
 Versao        : 1.0.0

 Dependencias  :
    - Back-end Django REST Framework.
    - Banco de dados PostgreSQL.
    - Tabelas de exames, edicoes, disciplinas, idiomas, niveis de dificuldade,
      questoes, simulados e relacionamento entre simulados e questoes.

 Observacoes   :
    - Este documento descreve a API de geracao de simulados.
    - O prefixo definido para os endpoints e /api/v1.
    - Os endpoints aqui descritos devem ser utilizados pelo front-end para
      carregar filtros e solicitar a geracao de simulados.

----------------------------------------------------------------------------
 Historico de Alteracoes
----------------------------------------------------------------------------
 Versao   Data         Autor              Descricao
 -------  ----------   -----------------  
 v1       24/08/2026   Davi Munhoz       Realizei a documentação considerando todos os endpoints a serem desenvolvidos
 v1       27/08/2026   Davi Munhoz       Adiciona passo a passo de como realizar os testes localmente
 -----------------------------------
 1.0.0    22/08/2026   Equipe Aprova App  Criacao inicial da documentacao.
============================================================================-->

# Documentacao das APIs - Geracao de Simulados

## Dashboard - acompanhamento do progresso

`GET /api/v1/dashboard/` exige login e consulta somente atividades finalizadas
do usuario autenticado. Nao aceita um identificador de usuario para trocar
o proprietario da consulta. A resposta usa `Cache-Control: no-store`.

```json
{
  "completed_exams": 2,
  "answered_questions": 15,
  "correct_answers": 11,
  "incorrect_answers": 4,
  "accuracy_percentage": 73.33,
  "subjects": [
    {
      "subject_id": 4,
      "name": "matematica",
      "answered_questions": 10,
      "correct_answers": 8,
      "incorrect_answers": 2,
      "accuracy_percentage": 80
    },
    {
      "subject_id": 3,
      "name": "linguagens",
      "answered_questions": 5,
      "correct_answers": 3,
      "incorrect_answers": 2,
      "accuracy_percentage": 60
    }
  ],
  "recent_exams": [
    {
      "id": 2,
      "finished_at": "2026-01-02T12:00:00+00:00",
      "question_count": 5,
      "correct_answers": 4,
      "incorrect_answers": 1,
      "accuracy_percentage": 80,
      "kind": "MOCK_EXAM",
      "retake_of": null
    },
    {
      "id": 1,
      "finished_at": "2026-01-01T12:00:00+00:00",
      "question_count": 10,
      "correct_answers": 7,
      "incorrect_answers": 3,
      "accuracy_percentage": 70,
      "kind": "MOCK_EXAM",
      "retake_of": null
    }
  ]
}
```

`accuracy_percentage` e a soma dos acertos dividida pela soma das questoes
respondidas em atividades concluidas, vezes cem, arredondada para duas casas.
Nao e a media simples dos percentuais das provas. As areas usam seus proprios
conjuntos de respostas corrigidas. A consulta usa o codigo da disciplina quando
essa coluna existe; no catalogo antigo sem codigo, usa a mesma ordenacao
alfabetica das APIs existentes. A interface identifica as quatro areas pelo nome,
sem depender de IDs fixos. Nao e necessario alterar o schema para essa consulta.

`recent_exams` retorna ate dez conclusoes, da mais recente para a mais antiga,
com `id`, `finished_at`, `question_count`, `correct_answers`,
`incorrect_answers`, `accuracy_percentage`, `kind` e `retake_of`.
Os totais abrangem todo o historico, nao apenas essas dez atividades.
Simulados, praticas e desafios finalizados sao atividades consideradas;
redacoes nao entram nos totais de questoes objetivas. Provas em andamento
e simulados inativos nao entram nos indicadores.

Sem historico, os totais e o percentual sao zero e as listas ficam vazias.
Uma falha de banco e tratada como erro, nao como um historico vazio.
A consulta nao altera tabelas e nao depende da memoria usada pela redacao.

No painel, as cinco conclusoes mais recentes aparecem em Atividades recentes.
O perfil concentra os totais e a evolucao das ultimas dez conclusoes, em ordem
cronologica. O inicio mantem pontuacao, desafio diario, desempenho por materia
e atividades recentes, com o botao Ver meu desempenho direcionando ao perfil.
Cada item abre seu resultado, e Ver historico completo abre a aba Provas. Uma nova tentativa
possui outro ID e preserva a anterior. O painel consulta novamente ao ser
aberto e quando a janela recebe foco. Pontos e desafio continuam disponiveis,
mas nao sao indicadores novos do escopo da Sprint 4.

Para verificar: `python manage.py test apps.enem.tests.test_dashboard`
em um banco de testes e, no front-end, `npm run test:dashboard`, com Vite
em `http://localhost:5176` ou `TEST_BASE_URL` apontando para o servidor de teste.
Os testes de interface simulam as respostas HTTP; os testes Django consultam
um PostgreSQL de teste. A homologacao manual dos 18 casos do documento deve
registrar seus proprios prints, contas e resultados conhecidos.

## Numeracao dos simulados por usuario

O campo `id` continua sendo o identificador global do banco, usado nas URLs
e nas requisicoes. O campo `number` e o numero exibido ao usuario: cada conta
comeca em 1, independentemente dos simulados criados por outras contas.
Historico, detalhes, resultados e atividades do dashboard retornam essa numeracao.
`retake_number` identifica o numero visivel da prova original; `retake_of`
continua contendo seu ID global. A paginacao nao reinicia a sequencia.
Simulados, praticas e desafios compartilham a sequencia da conta, incluindo
provas em andamento e inativas. Nenhum registro ou ID existente e alterado.

## Exclusao definitiva de conta

`DELETE /api/usuarios/me/` remove a conta autenticada. Envie o cookie de sessao,
o cabecalho `X-CSRFToken` e o JSON:

```json
{"password": "senha atual do usuario", "confirm": true}
```

O retorno de sucesso e `204 No Content`. A exclusao remove os simulados,
vinculos com questoes, respostas, resultados, desafios e tokens da conta.
As redacoes do repositorio mock tambem sao removidas do processo em execucao.
Os catalogos de questoes e os dados de outros usuarios sao preservados.
O banco e alterado em uma transacao; uma falha reverte a exclusao.
Nao ha alteracao de schema nem migration para este recurso.

Senha incorreta ou confirmacao ausente retorna `400`, sem sessao retorna `401`,
CSRF invalido retorna `403` e excesso de tentativas retorna `429` (5 por hora).
Os cookies de autenticacao sao limpos e os tokens antigos deixam de acessar a conta.
No perfil, a acao exige abrir o formulario, informar a senha e marcar a confirmacao.
Teste usando uma conta descartavel: essa operacao nao pode ser desfeita.

A exclusao cobre os dados mantidos pelo aplicativo. Ela nao apaga backups,
logs externos ou textos que ja tenham sido enviados ao provedor de IA.
Quando o adaptador de redacao em banco substituir o mock, ele tambem deve
implementar a remocao das respostas do usuario. O mock atual e local e por processo.

Testes: `python manage.py test apps.usuarios.tests.test_account_deletion`
e, na pasta do frontend, `npm.cmd run test:account` com o Vite na porta 5176.

## Redacao opcional - em desenvolvimento

Configuracao, endpoints, regras, contrato de dados e testes estao reunidos em
[Redacao](redacao.md). O recurso funciona no modo mock; a persistencia real
e a homologacao da correcao com Gemini continuam pendentes.

## Salvar respostas durante a resolucao

`PUT /api/v1/mock-exams/{id}/answers/{question_id}/` salva ou substitui
a resposta de uma questao da tentativa em andamento. Exige login e token CSRF.

```json
{"alternative_id": 51}
```

Retorna HTTP 200 com `question_id` e `alternative_id`. Recusa alternativa
de outra questao (400), acesso de outro usuario (403), simulado inexistente
(404) e edicao apos finalizar (409).

`GET /api/v1/mock-exams/{id}/` inclui `answers`, uma lista com esses mesmos
campos. O frontend recupera as marcacoes ao reabrir ou recarregar a prova.
Cada clique e salvo; enquanto a API responde, aparece "Salvando resposta...".
Se houver falha, a selecao anterior e restaurada e a tela pede nova tentativa.
Antes de sair, aguarde o termino do salvamento.

As respostas usam `t_resposta`, sem nova migration. Enquanto nao existe
resultado, `in_acertou` e apenas FALSE provisoriamente, nao um erro corrigido.
Na finalizacao, as escolhas enviadas sao validadas e esses registros sao
atualizados com a correcao. Pontos e desempenho so consideram tentativas
com registro em `t_resultado_simulado`. Refazer uma prova nao copia respostas.

## Refazer um simulado salvo

`POST /api/v1/mock-exams/{id}/retake/` cria uma nova tentativa de um
simulado concluido do usuario autenticado. Envie um corpo vazio `{}`.

Retorno HTTP 201:

```json
{"id": 42, "question_count": 5, "status": "CREATED", "retake_of": 12}
```

A nova tentativa mantem as mesmas questoes, ordem e filtros, sem copiar
respostas ou resultado. O simulado anterior permanece no historico.
Use o novo `id` nas rotas de consulta, envio de respostas e resultado.
O campo `parameters.retake_of` no historico identifica a tentativa anterior.

Retornos de erro: 403 para outro usuario, 404 para simulado inexistente,
409 para simulado ainda nao finalizado e 422 quando alguma questao nao
esta mais disponivel ou tem alternativas incompletas. Sem login, a
requisicao e recusada pela autenticacao da API.

Tentativas comuns mantem a regra de pontos do simulado de origem.
Refazer um desafio diario permite praticar e salvar outra correcao,
mas nao concede novamente os 50 pontos nem substitui o desafio do dia.
Nao ha alteracao de schema ou nova migration para esta funcionalidade.

## Desafio diario

`GET /api/v1/daily-challenge/` consulta o estado do desafio de hoje.
`POST /api/v1/daily-challenge/` cria ou recupera o desafio do usuario autenticado.
Veja os retornos, regras e envio das respostas em [Desafio diario](desafio-diario.md).

## URL Base

Em ambiente local, considerando o back-end Django exposto na porta `8000`, a URL
base da API e:

```text
http://127.0.0.1:8000/api/v1
```

## Como Testar Localmente

Para testar os endpoints localmente, o back-end deve estar em execucao na porta
`8000`.

Caso utilize Docker, execute na raiz do projeto:

```powershell
docker compose up -d backend
```

Em seguida, confira se o container do back-end esta em execucao:

```powershell
docker compose ps
```

Com o back-end ativo, os endpoints podem ser testados pelo PowerShell com
`Invoke-RestMethod`.

### Testes dos Endpoints GET

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/exams/" -Method GET
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/exams/1/editions/" -Method GET
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/subjects/" -Method GET
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/languages/" -Method GET
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/difficulty-levels/" -Method GET
```

Como o banco ainda pode estar sem dados cadastrados, os endpoints de consulta
podem retornar uma lista vazia:

```json
[]
```

Esse retorno indica que a rota esta funcionando, mesmo sem registros
disponiveis nas tabelas consultadas.

### Teste do Endpoint POST

O POST exige login. A chamada abaixo so funciona se a sessao incluir os
cookies de autenticacao e o token CSRF obtidos no login. Sem isso, a API
retorna `401` ou `403`.

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/mock-exams/" -Method POST -ContentType "application/json" -Body '{"exam_id":1,"edition_id":1,"subject_id":1,"language_id":1,"difficulty_level_id":1,"question_count":20,"user_id":1}'
```

Enquanto o banco estiver sem questoes cadastradas, o retorno esperado e:

```json
{
  "id": null,
  "question_count": 0,
  "status": "NO_QUESTIONS_AVAILABLE",
  "detail": "Nao existem questoes suficientes para os filtros informados."
}
```

Esse retorno tambem utiliza status HTTP `200 OK`, pois a requisicao foi recebida
e processada corretamente, mas nao havia questoes disponiveis para criar o
simulado.

### Observacoes sobre Erros Comuns

Se ocorrer erro de conexao, verifique se o back-end esta realmente em execucao
na porta `8000`.

Se ocorrer `404 Not Found` em todos os endpoints, verifique se a porta `8000`
nao esta sendo utilizada por outro projeto.

As URLs devem ser usadas em formato puro, sem sintaxe de link Markdown.

## Objetivo

A API disponibiliza os endpoints necessarios para que a tela de geracao de
simulados carregue seus filtros dinamicamente e solicite a criacao de um novo
simulado personalizado.

A API permite consultar:

- exames disponiveis;
- edicoes de um exame;
- disciplinas;
- idiomas;
- niveis de dificuldade.

Tambem permite criar um simulado com base nos filtros escolhidos pelo usuario.

## Endpoints Disponiveis

### Historico, pontos e pratica

- `GET /api/v1/mock-exams/history/?page=1`: lista os simulados e praticas do
  usuario autenticado, com 20 registros por pagina. Inclui os nao finalizados.
- `GET /api/v1/practice/recommendation/`: retorna a materia com maior taxa de
  erro, desempenho por materia e total de pontos. Empates usam maior quantidade
  de respostas e depois o ID da materia. Sem erros, a recomendacao e nula.
- `POST /api/v1/practice/`: cria uma pratica entre todas as edicoes do banco.
  O corpo aceita `mode` (`recommended` ou `random`) e `question_count` (1 a 180).
  A materia recomendada e calculada no servidor. Sem questoes suficientes,
  retorna `422` com `available_questions` e nao cria uma pratica parcial.

```json
{"mode": "recommended", "question_count": 10}
```

A pratica usa os mesmos endpoints de consulta, envio e resultado dos simulados.
Cada finalizacao salva `points` no resultado. A regra inicial e 10 pontos por
acerto facil, 20 por medio e 30 por dificil. Em praticas com dificuldades
misturadas, cada questao correta usa seu proprio nivel. Um segundo envio retorna
`409` e nao concede mais pontos. O total e a soma dos resultados salvos.

As variaveis `SIMULADO_PONTOS_FACIL`, `SIMULADO_PONTOS_MEDIO` e
`SIMULADO_PONTOS_DIFICIL` permitem alterar a regra para novas finalizacoes.
A migration de pontos calcula os resultados anteriores com a regra inicial.
Resultados ja salvos nao mudam quando os valores configurados mudam.

O seed atual classifica por materia, nao por tema especifico. Por isso a
recomendacao usa materias. Questões de pratica precisam ter alternativas com
texto ou imagem e exatamente um gabarito correto. A existencia de uma URL nao
garante que a imagem externa esteja disponivel.

### Validacao com o seed local

Com os containers ligados, execute na raiz do projeto:

```powershell
docker cp back-end/apps/enem/tests/validar_seed_local.py aprova-backend:/tmp/validar_seed_local.py
docker compose exec -T backend python manage.py shell -c "exec(open('/tmp/validar_seed_local.py').read())"
```

Esse teste usa as questoes reais do seed para conferir os dois modos de geracao,
correcao e persistencia. Os registros de teste sao revertidos no final. Execute
somente no ambiente local com o seed carregado.

| Metodo | Endpoint | Descricao |
|---|---|---|
| `GET` | `/api/v1/exams` | Lista os exames disponiveis. |
| `GET` | `/api/v1/exams/{exam_id}/editions` | Lista as edicoes de um exame especifico. |
| `GET` | `/api/v1/subjects` | Lista as disciplinas disponiveis. |
| `GET` | `/api/v1/languages` | Lista os idiomas disponiveis. |
| `GET` | `/api/v1/difficulty-levels` | Lista os niveis de dificuldade. |
| `POST` | `/api/v1/mock-exams` | Cria um novo simulado com base nos filtros informados. |
| `GET` | `/api/v1/mock-exams/{id}/` | Consulta as questoes e alternativas de um simulado criado. |
| `POST` | `/api/v1/mock-exams/{id}/submit/` | Envia as respostas e finaliza o simulado. |
| `GET` | `/api/v1/mock-exams/{id}/result/` | Consulta o resultado salvo de um simulado finalizado. |

## GET /api/v1/exams

### Descricao

Lista os exames disponiveis para selecao na tela de geracao de simulados.

### Exemplo de Requisicao

```http
GET /api/v1/exams
```

### Status de Sucesso

```text
200 OK
```

### Exemplo de Retorno

```json
[
  {
    "id": 1,
    "name": "ENEM"
  },
  {
    "id": 2,
    "name": "FUVEST"
  }
]
```

## GET /api/v1/exams/{exam_id}/editions

### Descricao

Lista as edicoes vinculadas a um exame especifico. E utilizado apos o
usuario selecionar um exame.

### Parametros de Rota

| Parametro | Tipo | Obrigatorio | Descricao |
|---|---|---|---|
| `exam_id` | integer | Sim | Identificador do exame. |

### Exemplo de Requisicao

```http
GET /api/v1/exams/1/editions
```

### Status de Sucesso

```text
200 OK
```

### Exemplo de Retorno

```json
[
  {
    "id": 12,
    "name": "2025"
  },
  {
    "id": 11,
    "name": "2024"
  }
]
```

## GET /api/v1/subjects

### Descricao

Lista as disciplinas disponiveis para filtro na criacao do simulado.

### Exemplo de Requisicao

```http
GET /api/v1/subjects
```

### Status de Sucesso

```text
200 OK
```

### Exemplo de Retorno

```json
[
  {
    "id": 5,
    "name": "Matematica"
  },
  {
    "id": 8,
    "name": "Fisica"
  }
]
```

## GET /api/v1/languages

### Descricao

Lista os idiomas disponiveis para filtro na criacao do simulado.

### Exemplo de Requisicao

```http
GET /api/v1/languages
```

### Status de Sucesso

```text
200 OK
```

### Exemplo de Retorno

```json
[
  {
    "id": 1,
    "name": "Portugues"
  },
  {
    "id": 2,
    "name": "Ingles"
  },
  {
    "id": 3,
    "name": "Espanhol"
  }
]
```

## GET /api/v1/difficulty-levels

### Descricao

Lista os niveis de dificuldade disponiveis para filtro na criacao do simulado.

### Exemplo de Requisicao

```http
GET /api/v1/difficulty-levels
```

### Status de Sucesso

```text
200 OK
```

### Exemplo de Retorno

```json
[
  {
    "id": 1,
    "name": "Facil"
  },
  {
    "id": 2,
    "name": "Medio"
  },
  {
    "id": 3,
    "name": "Dificil"
  }
]
```

## POST /api/v1/mock-exams

### Descricao

Cria um novo simulado com base nos filtros informados pelo usuario. A API valida
os parametros recebidos, busca questoes elegiveis, sorteia a quantidade
solicitada, cria o registro do simulado e associa as questoes selecionadas ao
simulado criado.

### Corpo da Requisicao

```json
{
  "exam_id": 1,
  "edition_id": 12,
  "subject_ids": [3, 5],
  "language_id": 1,
  "difficulty_level_id": 2,
  "question_count": 20,
  "user_id": 256413
}
```

### Campos da Requisicao

| Campo | Tipo | Obrigatorio | Descricao |
|---|---|---|---|
| `exam_id` | integer | Sim | Identificador do exame selecionado. |
| `edition_id` | integer | Sim | Identificador da edicao selecionada. |
| `subject_ids` | array de integer | Sim* | Identificadores das disciplinas selecionadas. |
| `subject_id` | integer | Sim* | Identificador de uma unica disciplina, mantido para compatibilidade. |
| `subject_question_counts` | array | Sim* | Quantidade de questoes definida para cada disciplina. |
| `language_id` | integer | Sim | Identificador do idioma selecionado. |
| `difficulty_level_id` | integer | Sim | Identificador do nivel de dificuldade selecionado. |
| `question_count` | integer | Sim* | Quantidade total de questoes solicitadas. |
| `user_id` | integer | Nao | Se enviado, deve ser o ID do usuario autenticado. |

*Existem dois formatos possiveis para definir as disciplinas. No formato de
quantidade total, envie `subject_ids` ou `subject_id` junto com `question_count`.
A API garante ao menos uma questao por materia e sorteia as demais entre todas
as questoes elegiveis. No formato de quantidade por materia, envie apenas
`subject_question_counts`; a quantidade total sera a soma dos valores enviados.

### Exemplo: quantidade por materia

```json
{
  "exam_id": 1,
  "edition_id": 12,
  "subject_question_counts": [
    {"subject_id": 3, "question_count": 12},
    {"subject_id": 5, "question_count": 8}
  ],
  "language_id": 1,
  "difficulty_level_id": 2
}
```

Nesse exemplo, o simulado tera exatamente 12 questoes da disciplina `3` e 8 da
disciplina `5`. Os dois formatos nao podem ser enviados juntos.

### Status de Sucesso

```text
201 Created
```

### Exemplo de Retorno

```json
{
  "id": 845,
  "question_count": 20,
  "status": "CREATED"
}
```

O ID retornado pode ser usado em `GET /api/v1/mock-exams/{id}/` para montar
um formulario de resolucao. A criacao exige login; o usuario e identificado
pelo cookie de autenticacao, e requisicoes feitas no navegador precisam enviar
o token CSRF.

## GET /api/v1/mock-exams/{id}/

Retorna o simulado criado, seus parametros e as questoes na ordem sorteada.
Cada questao contem `id`, `number`, `statement`, `introduction`, `image_url`
e `alternatives`. Cada alternativa contem `id`, `letter`, `text` e `image_url`.
O campo que indica a resposta correta nao e enviado.

```json
{
  "id": 845,
  "question_count": 1,
  "status": "CREATED",
  "parameters": {
    "exam_id": 1,
    "edition_id": 1,
    "subject_ids": [3, 4],
    "language_id": 2,
    "difficulty_level_id": 2,
    "question_count": 1
  },
  "questions": [
    {
      "nr_ordem": 1,
      "id": 10,
      "number": 10,
      "statement": "Enunciado da questao",
      "introduction": null,
      "image_url": null,
      "alternatives": [
        {"id": 50, "letter": "A", "text": "Texto da alternativa", "image_url": null}
      ]
    }
  ]
}
```

Somente o usuario que criou o simulado pode consulta-lo. Um ID inexistente
retorna `404`; um simulado de outro usuario retorna `403`.

## GET /api/v1/mock-exams/{id}/result/

Retorna a correcao e o resultado de um simulado ja finalizado. A resposta inclui
o total de acertos, erros, percentual e as alternativas selecionada e correta de
cada questao. Somente o usuario que criou o simulado pode consultar o resultado.

```json
{
  "id": 845,
  "status": "COMPLETED",
  "total_questions": 2,
  "answered_questions": 2,
  "correct_answers": 1,
  "incorrect_answers": 1,
  "score_percentage": 50.0,
  "finished_at": "2026-10-13T15:00:00-03:00",
  "answers": [
    {
      "nr_ordem": 1,
      "question_id": 10,
      "selected_alternative_id": 50,
      "correct_alternative_id": 51,
      "is_correct": false
    }
  ]
}
```

Quando um identificador enviado no POST nao existir, a API retorna `404` e
informa os campos invalidos:

```json
{
  "detail": "Um ou mais filtros informados nao foram encontrados.",
  "fields": ["language_id", "subject_ids"]
}
```

Quando nao existirem questoes suficientes para os filtros informados, a API
tambem retorna `200 OK`, indicando que a requisicao foi processada corretamente,
mas que nenhum simulado foi criado por falta de questoes elegiveis.

```json
{
  "id": null,
  "question_count": 0,
  "status": "NO_QUESTIONS_AVAILABLE",
  "detail": "Nao existem questoes suficientes para os filtros informados."
}
```

## Regras de Negocio para Geracao do Simulado

Ao receber a solicitacao de criacao de um simulado, a API executa as seguintes
etapas:

1. Validar os parametros recebidos na requisicao.
2. Verificar a existencia do exame, edicao, disciplinas, idioma e nivel de
   dificuldade informados.
3. Construir uma consulta aplicando todos os filtros selecionados pelo usuario:
   exame, edicao, disciplinas, idioma e nivel de dificuldade.
4. Recuperar todas as questoes que atendam simultaneamente aos criterios
   informados e que estejam ativas e disponiveis para utilizacao.
5. Quando houver quantidade por materia, verificar se cada disciplina possui a
   quantidade solicitada e sortear exatamente esse total.
6. Quando houver somente quantidade total, reservar uma questao para cada
   disciplina e sortear as demais entre todas as questoes elegiveis.
7. Caso nao existam questoes suficientes, interromper o processamento e retornar
   erro informando a indisponibilidade.
8. Embaralhar a ordem das questoes selecionadas para permitir simulados com
   sequencias diferentes.
9. Criar o registro do simulado.
10. Associar as questoes selecionadas ao simulado, preservando a ordem definida
    no embaralhamento.
11. Persistir todas as informacoes em uma unica transacao para garantir
    consistencia dos dados.
12. Retornar ao cliente o identificador do simulado criado.

## Codigos de Resposta

| Status | Descricao |
|---|---|
| `200 OK` | Consulta realizada ou tentativa processada sem questoes suficientes. |
| `201 Created` | Simulado criado. |
| `400 Bad Request` | Dados invalidos ou inconsistentes na requisicao. |
| `401 Unauthorized` | Usuario nao autenticado. |
| `403 Forbidden` | Usuario autenticado, porem sem permissao para criar simulados. |
| `404 Not Found` | Algum identificador informado nao foi encontrado. |
| `422 Unprocessable Entity` | Nao existem questoes suficientes para atender aos criterios informados. |
| `500 Internal Server Error` | Erro interno durante a geracao do simulado. |

## Observacoes para Integracao com o Front-end

Para carregar a tela de geracao de simulados, o front-end consome os
endpoints de consulta antes de permitir a criacao do simulado:

1. Carregar exames em `/api/v1/exams`.
2. Carregar edicoes em `/api/v1/exams/{exam_id}/editions` apos selecionar o
   exame.
3. Carregar disciplinas em `/api/v1/subjects`.
4. Carregar idiomas em `/api/v1/languages`.
5. Carregar niveis de dificuldade em `/api/v1/difficulty-levels`.
6. Enviar os filtros selecionados para `/api/v1/mock-exams`.

Exemplo de URL base no front-end:

```javascript
const API_URL = "http://127.0.0.1:8000/api/v1";
```

Exemplo de chamada para criacao de simulado:

```javascript
export async function criarSimulado(dados) {
  const response = await fetch(`${API_URL}/mock-exams`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(dados),
  });

  if (!response.ok) {
    const erro = await response.json();
    throw new Error(erro.detail || "Erro ao criar simulado.");
  }

  return response.json();
}
```
