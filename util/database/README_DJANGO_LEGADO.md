# Django com banco existente

Este arquivo explica como usar o Django com um banco que ja existe no projeto,
sem precisar apagar as tabelas ou perder os dados carregados.

## Objetivo

O banco do projeto ja possui algumas tabelas principais, como:

- `t_exame`
- `t_edicao`
- `t_disciplina`
- `t_idioma`
- `t_nivel_dificuldade`
- `t_questao`
- `t_alternativa`

Essas tabelas fazem parte da estrutura do banco que ja foi montada. A ideia e
fazer o Django usar essas tabelas, em vez de tentar criar tudo de novo.

## Como o Django usa essas tabelas

Quando uma tabela ja existe no banco, o model do Django precisa apontar para o
nome real dessa tabela. Exemplo:

```python
class Meta:
    managed = False
    db_table = "t_exame"
```

Essa configuracao basicamente informa que:

- a tabela existe no banco;
- o Django pode usar essa tabela nas consultas;
- o Django nao deve tentar criar, alterar ou apagar essa tabela pelas migrations.

Isso e importante porque a estrutura principal do banco ja vem dos scripts SQL
do projeto.

No projeto, os models principais ja estao com o nome da tabela definido:

| Model Django | Tabela no banco |
|:-------------|:----------------|
| `Exame` | `t_exame` |
| `Edicao` | `t_edicao` |
| `Disciplina` | `t_disciplina` |
| `Idioma` | `t_idioma` |
| `NivelDificuldade` | `t_nivel_dificuldade` |
| `Questao` | `t_questao` |
| `SimuladoBanco` | `t_simulado` |
| `SimuladoQuestaoBanco` | `t_simulado_questao` |

Tambem existe o model `Usuario`, que aponta para a tabela `usuarios`. Essa
tabela fica por conta das migrations do Django.

## Como gerar models a partir do banco

Se for necessario gerar um model baseado em uma tabela que ja existe, pode ser
usado:

```bash
python manage.py inspectdb
```

Para gerar somente uma tabela especifica:

```bash
python manage.py inspectdb t_questao
```

Depois disso, o ideal e revisar:

- nomes dos campos;
- chaves primarias;
- relacionamentos;
- tipos de dados;
- `db_table`;
- `managed = False`.

## Migrations sem apagar o banco

Nao precisa apagar o banco para configurar migrations.

O cuidado principal e separar duas coisas:

1. Tabelas que ja existem:
   - devem usar `managed = False`;
   - nao devem ser criadas ou alteradas pelo Django.

2. Tabelas novas do Django:
   - podem usar migrations normalmente;
   - exemplos: usuarios, sessoes, tokens e outras tabelas da aplicacao.

Em alguns casos, quando a tabela ja existe e o Django so precisa registrar a
migration, podem ser usados:

```bash
python manage.py migrate --fake
```

ou:

```bash
python manage.py migrate --fake-initial
```

Esses comandos precisam ser usados com cuidado, porque eles podem marcar uma
migration como aplicada sem criar tabela nenhuma. Antes de usar, confira se a
tabela no banco realmente bate com o que o Django espera.

## Problema que pode acontecer

O erro abaixo pode aparecer quando o banco ja tinha migrations antigas antes da
criacao do usuario customizado:

```text
InconsistentMigrationHistory:
Migration admin.0001_initial is applied before its dependency usuarios.0001_initial
```

Isso acontece porque o projeto atual usa:

```python
AUTH_USER_MODEL = "usuarios.Usuario"
```

Nesse caso, o `admin` do Django depende da migration do app `usuarios`. Se o
banco registrou as migrations em outra ordem, o Django trava o `migrate`.

## Como corrigir no ambiente local

O `script.sh` tem um comando para corrigir esse caso sem apagar as tabelas
principais do projeto.

Fluxo recomendado no Linux, Git Bash ou WSL:

```bash
./script.sh start-db
./script.sh check-db
./script.sh repair-migrations
./script.sh start-app
```

Fluxo recomendado no Windows PowerShell:

```powershell
.\script.ps1 start-db
.\script.ps1 check-db
.\script.ps1 repair-migrations
.\script.ps1 start-app
```

O comando `repair-migrations` faz o seguinte:

1. Gera backup do banco em `util/database/backups`.
2. Para o backend, caso ele esteja reiniciando sozinho.
3. Remove apenas a tabela `django_admin_log`.
4. Remove do historico apenas as migrations do app `admin`.
5. Roda as migrations atuais do Django novamente.

Ele nao remove as tabelas principais do projeto:

- `t_exame`
- `t_edicao`
- `t_disciplina`
- `t_idioma`
- `t_nivel_dificuldade`
- `t_questao`
- `t_alternativa`

## Conferir se existem dados

Use:

```bash
./script.sh check-db
```

No PowerShell:

```powershell
.\script.ps1 check-db
```

Esse comando mostra as tabelas principais e quantos registros existem em cada
uma.

Exemplo quando o seed esta carregado:

```text
t_exame               15
t_questao             2758
t_disciplina          4
t_idioma              3
t_nivel_dificuldade   3
```

## Gerar backup

Use:

```bash
./script.sh backup-db
```

No PowerShell:

```powershell
.\script.ps1 backup-db
```

Os arquivos sao criados em:

```text
util/database/backups
```

## Restaurar seed

O seed do projeto fica em:

```text
util/database/seed/aprova-app-seed.dump
```

O script de restore fica em:

```text
util/database/scripts/01-restore-seed.sh
```

Importante: o restore do seed usa `pg_restore --clean`, entao ele pode
substituir objetos existentes no banco. Use somente quando a intencao for
restaurar os dados do seed.

## Cuidados importantes

- Nunca rode `dropdb` para corrigir migrations sem backup e aprovacao explicita.
- Nunca apague tabelas principais para resolver problema de migration.
- Separe models de tabelas ja existentes (`managed = False`) dos models criados pelo Django.
- Sempre confira o banco com `./script.sh check-db` antes de reparar.
- Sempre gere backup antes de qualquer reparo.

## Resumo

O Django pode funcionar em cima de um banco que ja existe. Para isso:

1. As tabelas existentes ficam com `managed = False`.
2. As migrations ficam responsaveis pelas tabelas novas.
3. Problemas de historico devem ser corrigidos sem apagar o banco inteiro.
4. Antes de qualquer reparo, deve ser feito backup.
