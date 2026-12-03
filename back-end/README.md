# Aprova App Backend

API REST em Django 5 e Django REST Framework para buscar questões textuais do ENEM em `https://enem.dev/` e gerar simulados personalizados.

Para publicar a aplicação por meio do Nginx, consulte
[`README-PROXY-REVERSO.md`](README-PROXY-REVERSO.md). O documento informa as
rotas, variáveis de ambiente, cabeçalhos e testes necessários.

## Requisitos

- Python 3.12+
- PostgreSQL

### Chaves de autenticacao

Em producao (`DJANGO_DEBUG=False`), `DJANGO_SECRET_KEY` deve ter pelo menos
32 bytes e ser gerada aleatoriamente. Se configurar `SIMPLE_JWT_SIGNING_KEY`
separadamente, ela tambem precisa ter pelo menos 32 bytes. Quando essa variavel
estiver vazia, o JWT usa `DJANGO_SECRET_KEY`.

Para gerar uma chave no ambiente Python:

```sh
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Guarde o valor no ambiente do servidor, nunca no Git. A chave padrao de
desenvolvimento nao deve ser usada em producao. Trocar uma chave em uso
invalida os tokens anteriores e exige novo login.

### Testes de autenticacao

Os testes limpam o cache antes e depois de cada caso para nao compartilhar
as tentativas de login. O limite da aplicacao continua sendo cinco logins
por minuto; ele nao foi aumentado para fazer os testes passarem.

## Instalação local

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Copie `.env.example` para `.env`, gere a dev secret com o seguinte comando: "`python -c 'import secrets; print(secrets.token_urlsafe(64))'`" e ajuste se necessario:

```env
DJANGO_SECRET_KEY=dev-secret
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
FRONTEND_URL=http://localhost:5173
POSTGRES_DB=aprova_app
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
ENEM_API_BASE_URL=https://api.enem.dev/v1
ENEM_API_TIMEOUT_SECONDS=10
ENEM_API_PAGE_SIZE=50
```

Execute:

```bash
python manage.py migrate
python manage.py runserver
```

## Autenticação

As credenciais de autenticação são emitidas somente como cookies HttpOnly. Antes de
enviar uma requisição `POST`, o frontend deve solicitar `GET /api/usuarios/csrf/`
e reenviar o valor do cookie `csrftoken` no cabeçalho `X-CSRFToken`.

- `POST /api/usuarios/registro/` — cria uma conta (`nome`, `email`, `password`, `password2`)
- `POST /api/usuarios/login/` — inicia a sessão (`email`, `password`)
- `POST /api/usuarios/token/refresh/` — renova a sessão por cookie, com rotação e blacklist
- `POST /api/usuarios/logout/` — encerra a sessão e invalida o refresh token
- `GET /api/usuarios/me/` — retorna o usuário da sessão atual

Ou suba PostgreSQL e backend com Docker:

```bash
docker compose up --build
```

O serviço `backend` aplica automaticamente todas as migrations pendentes antes
de iniciar o Django. Essa etapa é segura para bancos compatíveis e não apaga
dados.

### Banco antigo incompatível

Quem já possuía o banco criado antes da introdução do modelo
`usuarios.Usuario` pode ver um erro de histórico de migrations, como:

```text
InconsistentMigrationHistory:
Migration admin.0001_initial is applied before its dependency usuarios.0001_initial
```

Esse erro não significa que existe um usuário padrão salvo no banco. Ele indica
que a ordem registrada das migrations não corresponde à configuração atual do
projeto.

O Django registra as migrations aplicadas na tabela `django_migrations`. Como o
projeto define:

```python
AUTH_USER_MODEL = "usuarios.Usuario"
```

as migrations que dependem de um usuário, como a migration inicial do admin,
passam a depender de `usuarios.0001_initial`. Um banco criado anteriormente
pode ter registrado `admin.0001_initial` antes de `usuarios.0001_initial`,
quando o usuário padrão do Django ainda estava ativo.

Apagar registros de usuários ou somente a tabela `auth_user` não corrige o
problema, porque o erro está no histórico de `django_migrations` e também pode
envolver tabelas e relações criadas com o modelo de usuário anterior. O uso de
`migrate --fake` também não é recomendado: ele apenas marca migrations como
aplicadas sem criar ou corrigir as tabelas necessárias.

No Compose, o backend executa `migrate` antes de iniciar o servidor. Se essa
etapa falhar, o processo termina e a política `restart: unless-stopped` faz o
Docker tentar iniciá-lo novamente, causando um loop de reinicialização.

Em ambiente de **desenvolvimento**, após fazer backup se necessário, recrie o
banco uma única vez. Isso apaga os dados locais, mas também recria
`django_migrations` e permite que todas as migrations sejam aplicadas na ordem
correta desde o início:

```bash
docker compose stop backend
docker compose exec postgres sh -c 'dropdb --force -U "$POSTGRES_USER" "$POSTGRES_DB"'
docker compose exec postgres sh -c 'createdb -U "$POSTGRES_USER" -O "$POSTGRES_USER" "$POSTGRES_DB"'
docker compose up --build -d backend
```

Não execute esse procedimento em produção. Para preservar dados, é necessário
planejar uma migração para o modelo `usuarios.Usuario`, incluindo a transferência
dos usuários e a revisão das relações existentes. O modelo de usuário deve ser
definido antes da primeira execução de `migrate`; alterá-lo depois que o banco já
possui migrations aplicadas é uma operação sensível.

Em seguida, crie o administrador:

```bash
docker compose exec backend python manage.py createsuperuser
```

## Endpoints

### Buscar questões

`GET /api/enem/questoes?ano=2023&disciplina=Matemática&tema=Geometria&quantidade=10`

`ano` e `tema` sao opcionais. Sem `ano`, a API busca provas disponiveis na `enem.dev` e pode retornar questoes de anos diferentes.

Resposta:

```json
{
  "count": 10,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "123",
      "titulo": "Questão 123 - ENEM 2023",
      "enunciado": "...",
      "ano": 2023,
      "disciplina": "matematica",
      "alternativas": [
        {"letra": "A", "texto": "...", "correta": false}
      ]
    }
  ]
}
```

### Gerar simulado

`POST /api/enem/simulados`

```json
{
  "disciplina": "Matemática",
  "quantidade": 10
}
```

Resposta:

```json
{
  "simulado_id": 1,
  "quantidade": 10,
  "questoes": [
    {
      "id": "123",
      "titulo": "Questão 123 - ENEM 2023",
      "enunciado": "...",
      "ano": 2023,
      "disciplina": "matematica",
      "alternativas": [
        {"letra": "A", "texto": "...", "correta": false}
      ]
    }
  ]
}
```

Quando a API externa não possuir questões textuais suficientes para os filtros, a resposta será:

```json
{
  "detail": "Nao existem questoes suficientes para os filtros selecionados."
}
```

## Observações

A service layer descarta automaticamente questões com `files`, `file`, `image`, `media`, tags HTML `<img>`, imagens em Markdown e URLs com extensões comuns de imagem.
