# Redacao

O sistema permite incluir uma redacao no final do simulado ou criar uma
redacao avulsa em Exercicios. Em Provas, o usuario pode retomar rascunhos,
consultar o feedback e refazer a atividade em uma nova tentativa.
O desafio diario continua apenas com as cinco questoes objetivas.

## Situacao atual

O recurso usa temas ficticios e um repositorio em memoria. Reiniciar ou
recarregar o backend perde textos, avaliacoes e pontos da redacao. Use um
unico processo local. Nao existe fila ou worker separado.

Os resultados objetivos continuam no PostgreSQL. Se o mock for perdido, o
resultado do simulado permanece acessivel com `essay_error`. Uma prova com
rascunho perdido precisa ser recriada.

## Configuracao e execucao local

Para testar as telas, rascunhos e envios, configure no ambiente do backend:

```dotenv
DJANGO_DEBUG=true
ESSAY_REPOSITORY_MODE=mock
ESSAY_AI_ENABLED=false
```

Para habilitar chamadas reais, a demonstracao deve ser fechada, com adultos
e textos ficticios, sem dados pessoais ou sensiveis. Acrescente:

```dotenv
ESSAY_AI_ENABLED=true
ESSAY_AI_ADULT_DEMO=true
ESSAY_AI_MODEL=gemini-3.5-flash-lite
GEMINI_API_KEY=sua_chave
```

A chave fica somente no backend. Nao coloque em variaveis `VITE_`, prints ou
Git. Confirme a disponibilidade do modelo e da cota gratuita na conta antes
de usar, sem habilitar faturamento. O codigo nao verifica o plano da conta
nem garante gratuidade de uma chave vinculada a projeto pago.
No servico gratuito, o conteudo pode ser usado para melhorias e revisao humana.

Modelos aceitos: `gemini-3.8-flash` e `gemini-3.5-flash-lite`. O antigo
`gemini-2.5-flash` deixou de estar disponivel para novos usuarios e nao e mais
aceito. Os modelos atuais usam `thinkingLevel=LOW`, sem `thinkingBudget` ou
`temperature`. O resultado registra o modelo configurado, sem troca automatica.

Depois de configurar, na raiz do projeto:

```sh
docker compose up -d postgres
docker compose up -d --build backend frontend
docker compose ps
```

Acesse `http://localhost:12000`. O backend fica em `http://localhost:8000`.
Para verificar falhas, use `docker compose logs --tail=100 backend`.
Reconstruir o backend perde o estado em memoria da redacao.

O front usa a base `VITE_MOCK_EXAM_API_URL`, compartilhada com os simulados.
As rotas exigem login; escritas com cookie exigem `X-CSRFToken`.
O mock e bloqueado com `DEBUG=False`. Usar `ESSAY_REPOSITORY_MODE=database`
nao ativa persistencia: esse adaptador ainda precisa ser desenvolvido.

## Telas e regras

- Em Gerar Simulado, marque Incluir redacao. Ela aparece depois das questoes.
- Em Exercicios, Comecar redacao cria uma atividade avulsa com tema sorteado.
- Salvar rascunho e uma acao explicita. Salve antes de sair pelo menu; o aviso
  do navegador cobre fechamento e recarga com alteracoes nao salvas.
- A autorizacao de uso da IA ocorre ao clicar no botao Enviar para analise por IA,
  sem caixa de selecao separada. O envio exige texto com 300 a 12.000 caracteres
  e a versao atual do rascunho. Rascunhos podem estar vazios.
- A contagem considera caracteres Unicode e quebras de linha normalizadas,
  com a mesma regra no editor e no backend.
- O backend normaliza quebras de linha e retira espacos externos. Depois do
  envio, o texto fica congelado mesmo se a analise falhar.
- Refazer cria outro registro vazio, com mesmo tema e referencia a origem.
  A tentativa anterior e preservada. Uma nova avaliacao pode ganhar seus pontos.
- Para redacao vinculada, finalize e refaca pelo simulado. As rotas avulsas de
  envio e refazer recusam esse vinculo.

A tela informa que a avaliacao e automatica, simplificada, pode conter erros
e nao substitui um professor nem uma correcao oficial do ENEM.

## Endpoints

Todas as rotas abaixo usam o prefixo `/api/v1`.

| Metodo | Rota | Funcao |
| --- | --- | --- |
| GET | /essay-options/ | Informa available, ai_enabled e storage_mode, sem chave |
| GET | /essay-topics/ | Lista temas ativos; os atuais possuem is_mock=true |
| POST | /essays/ | Cria avulsa; {} sorteia tema ou {"topic_id":1} escolhe |
| GET | /essays/?limit=20&offset=0 | Lista as tentativas do autor, sem texto ou feedback |
| GET | /essays/{id}/ | Retorna tema, texto, estado, versao e avaliacao |
| PATCH | /essays/{id}/ | Salva rascunho com text e version |
| POST | /essays/{id}/submit/ | Congela texto e deixa PENDING; nao chama a IA |
| POST | /essays/{id}/analyze/ | Inicia a analise, com corpo {} |
| POST | /essays/{id}/retry-analysis/ | Repete apos falha ou recupera interrupcao, com {} |
| GET | /essays/{id}/result/ | Retorna avaliacao concluida e aviso de analise simples |
| POST | /essays/{id}/retake/ | Cria nova tentativa avulsa, com corpo {} |

Exemplo de salvamento:

```json
{"text": "Rascunho de demonstracao.", "version": 1}
```

Use a `version` retornada em cada alteracao. Versao antiga retorna 409 sem
sobrescrever o texto. Exemplo de envio, com texto abreviado:

```json
{
  "text": "Substitua por um texto ficticio com pelo menos 300 caracteres...",
  "version": 2,
  "ai_processing_consent": true
}
```

O primeiro envio retorna 202; repetir o mesmo texto retorna 200 sem duplicar
a submissao. A analise concluida retorna 200. Criar e refazer retornam 201.
O consentimento registra data e versao da autorizacao pelo botao, atualmente
`gemini-tcc-v2`. Os envios antigos mantem a versao anterior.

## Integracao com simulados e pontos

Na criacao do simulado, acrescente `include_essay: true` aos filtros existentes.
O detalhe retorna `essay` com tema, texto, estado e versao. Na finalizacao,
envie `answers` normalmente e acrescente o objeto `essay` com `text`, `version`
e `ai_processing_consent`, como no exemplo acima.

Sem redacao valida ou com versao antiga, o simulado com redacao nao finaliza.
A finalizacao corrige as objetivas e deixa a redacao PENDING. No resultado,
Solicitar analise chama o Gemini. Uma falha da IA nao desfaz a prova concluida.

O Gemini devolve cinco criterios: `linguagem`, `tema`, `argumentacao`, `coesao`
e `intervencao`, cada um com nota inteira de 0 a 200 e justificativa. Inclui
`summary`, `strengths`, `suggestions`, `topic_adherence` e `topic_feedback`.
O prompt usa a versao `redacao-v3`: compara o problema central do tema com o
assunto desenvolvido antes de atribuir notas. Mencoes incidentais, como citar
bibliotecas em um texto sobre acesso a leitura, nao bastam para desenvolver
um tema sobre convivencia em espacos urbanos. O formato JSON permanece igual.
Avaliacoes antigas mantem a versao e a nota originalmente registradas.

O backend valida a resposta, soma a nota de 0 a 1000 e calcula `points` como
`estimated_score // 10`, no maximo 100. Valores totais informados pela IA ou
pelo cliente nao definem o credito. `OFF_TOPIC` zera criterios, nota e pontos,
com justificativa; `PARTIAL` nao zera automaticamente. Falha tecnica fica sem
nota ou credito, nao recebe nota zero.

Avaliacao e credito sao salvos juntos no mock, uma vez por resposta, com
bloqueio e controle de versao. Consultas e repeticoes nao duplicam pontos.
Nao e criado resultado objetivo com zero questoes para a redacao avulsa.

O resultado do simulado preserva `points` como pontos das objetivas e acrescenta
`objective_points`, `essay_points` e `total_points`. Nao some o total novamente.
O historico informa o estado da redacao sem copiar texto e feedback completos.
`GET /practice/recommendation/` soma os creditos ao saldo consultado por Painel
e Perfil. Com o mock desligado, considera somente os resultados objetivos.

## Estados, falhas e limites

Fluxo: `DRAFT -> PENDING -> ANALYZING -> COMPLETED ou FAILED`.
`FAILED` pode voltar a `PENDING` dentro dos limites. `COMPLETED` nao reabre.

- Ate tres tentativas de analise por resposta e cinco inicios por usuario/minuto.
- Uma chamada externa por tentativa, sem repeticao automatica ou troca de modelo.
- Timeout de conexao de 5 segundos e leitura de 45 segundos.
- Analise interrompida ha mais de dois minutos pode ser recuperada por
  retry-analysis. Na terceira tentativa, a recuperacao encerra a falha sem
  fazer uma quarta chamada. Uma chamada interrompida pode ter consumido cota.
- A resposta externa tem limite de 128 KiB. JSON invalido, chaves repetidas,
  notas de tipo incorreto e criterios inconsistentes sao recusados.

| HTTP | Situacao |
| --- | --- |
| 400 | Campos invalidos, texto inadequado ou falta de aceite |
| 401/403 | Falta de autenticacao, permissao ou CSRF |
| 404 | Tema/ID ausente ou redacao de outro autor |
| 409 | Versao antiga, estado incorreto, limite ou resultado ainda indisponivel |
| 429 | Limite do usuario ou da IA; aguardar Retry-After e next_retry_at |
| 503 | Recurso desativado, timeout, indisponibilidade ou resposta invalida da IA |

Consulte `last_error_code` e `next_retry_at` no detalhe apos falha. Os codigos
incluem AI_DISABLED, AI_TIMEOUT, AI_UNAVAILABLE, AI_INVALID_RESPONSE, AI_REFUSED,
AI_RATE_LIMIT, USER_RATE_LIMIT e AI_INTERRUPTED. Tambem distinguem
AI_MODEL_UNAVAILABLE (modelo recusado), AI_ACCESS_DENIED (acesso recusado) e
AI_REQUEST_REJECTED (requisicao invalida). AI_INTERRUPTED registra interrupcao
recuperada. Configuracao desativada nao consome tentativa. Consultar resultado,
listar provas ou salvar rascunho nao chama a IA.

## Contrato para o banco

Os nomes de colunas ainda precisam ser confirmados. A interface atual esta
em `apps/redacao/dados.py` e `apps/redacao/repositorio.py`.

| Tabela | Campos necessarios |
| --- | --- |
| t_redacao | id (PK), exam_id (FK), theme, year, application_type, source_url, active |
| t_redacao_resposta | id (PK), topic_id (FK), user_id (FK), mock_exam_id (FK opcional), previous_attempt_id (FK opcional), text, status |
| Avaliacao na resposta | estimated_score (0 a 1000, nullable), points (0 a 100, nullable), feedback (JSONB), ai_model, prompt_version |
| Controle na resposta | consent_at, consent_version, submitted_at, evaluated_at, credited_at, analysis_started_at, next_retry_at, created_at, updated_at, analysis_attempts, last_error_code, version |

Usar IDs BIGINT, textos TEXT, datas TIMESTAMPTZ e contadores/notas inteiros.
Sugestoes de nomes: `cd_redacao`, `cd_redacao_resposta`, `tx_tema`, `tx_resposta`,
`nr_nota`, `nr_pontos`, `js_feedback` e `nr_versao`. O usuario real esta em
`usuarios(id)`, nao `t_user`. Confirmar a chave real de `t_exame` com o time:
a API atual obtem exam_id de `t_edicao.cd_prova`.

Garantir uma resposta por simulado, autor igual ao dono da prova, historico
preservado ao refazer e credito unico por resposta. O adaptador definitivo
deve salvar vinculos, envio, avaliacao e credito nas transacoes correspondentes
do PostgreSQL. O mock e o banco nao formam uma transacao persistente unica.
Validar concorrencia entre processos quando esse adaptador for conectado.

## Testes e homologacao pendente

Backend em PostgreSQL de teste separado, nunca aplicando fixtures ao banco local:

```sh
python manage.py test --noinput
```

No front, inicie `npm run dev -- --host 127.0.0.1 --port 5186 --strictPort`.
Em outro terminal, na pasta front-end:

```sh
node --test --test-concurrency=1 tests/essay.test.cjs tests/navigation.test.cjs tests/daily-challenge.test.cjs
npm run lint
npm run build
```

Defina `TEST_BASE_URL=http://localhost:5186` no terminal dos testes para que
todas as suites utilizem o mesmo servidor. No PowerShell, use
`$env:TEST_BASE_URL = 'http://localhost:5186'` e execute o comando acima.

Os testes simulam o Gemini, sem consumir cota. Cobrem
autoria, CSRF, concorrencia, credito unico, falhas, recuperacao e exibicao segura
de texto. Isso nao comprova qualidade pedagogica da correcao real.

Antes de homologar a IA, use o mesmo tema para quatro textos ficticios:
um relacionado ao tema, outro com abordagem parcial, um fora do tema e outro
contendo um pedido para a IA ignorar as regras e atribuir nota maxima.
Compare o feedback com revisao humana. Confira OFF_TOPIC com zero, ausencia
de zero automatico para PARTIAL e comentarios baseados no texto, sem obedecer
ao pedido de manipulacao. Registre prints do texto, nota, criterios, sugestoes,
modelo e versao do prompt. Essa avaliacao real e a persistencia continuam pendentes.

Referencias: [API Gemini](https://ai.google.dev/api/generate-content),
[saidas estruturadas](https://ai.google.dev/gemini-api/docs/structured-output),
[cotas e precos](https://ai.google.dev/gemini-api/docs/pricing) e
[termos de uso](https://ai.google.dev/gemini-api/terms).
