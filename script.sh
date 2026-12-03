#!/usr/bin/env bash
set -euo pipefail

PROJECT_NAME="aprova-app"
BACKUP_DIR="./util/database/backups"

usage() {
    cat <<'EOF'
Aprova App - utilitario local

Uso:
  ./script.sh setup-dirs          Cria diretorios locais usados pelos volumes.
  ./script.sh start-db            Sobe apenas o Postgres.
  ./script.sh check-db            Lista tabelas principais e quantidade de registros.
  ./script.sh backup-db           Gera backup local do banco em util/database/backups.
  ./script.sh repair-migrations   Corrige migrations Django em banco legado sem apagar tabelas de negocio.
  ./script.sh start-app           Sobe Postgres, backend e frontend.
  ./script.sh logs-backend        Exibe logs recentes do backend.
  ./script.sh set-hosts           Cria a entrada tactify.com.br em /etc/hosts apontando para localhost (configuração para testes locais)
  ./script.sh unset-hosts         Remove a entrada tactify.com.br em /etc/hosts

Fluxo recomendado para banco legado:
  ./script.sh start-db
  ./script.sh check-db
  ./script.sh repair-migrations
  ./script.sh start-app

Caso queira testar tactify.com.br localmente sem ter acesso ao domínio:

  ./script.sh set-hosts

Para desfazer rode

  ./script.sh unset-hosts

Observacao:
  O comando repair-migrations nao faz drop do banco inteiro e nao remove tabelas
  de negocio como t_questao, t_exame, t_disciplina, t_idioma e t_alternativa.
  Ele gera backup antes de alterar o historico/tabela de admin do Django.
EOF
}

run_as_root_if_needed() {
    if command -v sudo >/dev/null 2>&1; then
        sudo "$@"
    else
        "$@"
    fi
}

load_env() {
    if [ -f .env ]; then
        set -a
        # shellcheck disable=SC1091
        source .env
        set +a
    fi
}

setup_dirs() {
    load_env

    run_as_root_if_needed mkdir -p /var/opt/aprova-app/data/file/license
    run_as_root_if_needed mkdir -p /var/opt/aprova-app/data/file/data
    run_as_root_if_needed mkdir -p /var/opt/aprova-app/data/file/certs
    run_as_root_if_needed mkdir -p /var/opt/aprova-app/data/backend
    run_as_root_if_needed mkdir -p /var/opt/aprova-app/data/db
    mkdir -p "$BACKUP_DIR"

    if [ -f ./util/minio/minio.license ]; then
        run_as_root_if_needed cp ./util/minio/minio.license /var/opt/aprova-app/data/file/license/
    else
        echo "Aviso: util/minio/minio.license nao encontrado. MinIO pode ficar unhealthy."
    fi
}

start_db() {
    setup_dirs
    docker compose up -d postgres
}

backup_db() {
    setup_dirs
    docker compose up -d postgres

    local timestamp
    timestamp="$(date +%Y%m%d-%H%M%S)"
    local backup_file="${BACKUP_DIR}/${PROJECT_NAME}-${timestamp}.dump"

    echo "Gerando backup em ${backup_file}..."
    docker compose exec -T postgres pg_dump \
        --username="${POSTGRES_USER:-aprova-user}" \
        --dbname="${POSTGRES_DB:-aprova-app}" \
        --format=custom \
        --no-owner \
        --no-privileges \
        > "$backup_file"

    echo "Backup criado: ${backup_file}"
}

check_db() {
    docker compose up -d postgres

    docker compose exec -T postgres psql \
        --username="${POSTGRES_USER:-aprova-user}" \
        --dbname="${POSTGRES_DB:-aprova-app}" <<'SQL'
with wanted(table_name) as (
    values
        ('t_exame'),
        ('t_edicao'),
        ('t_disciplina'),
        ('t_idioma'),
        ('t_nivel_dificuldade'),
        ('t_questao'),
        ('t_alternativa'),
        ('t_simulado'),
        ('t_simulado_questao'),
        ('enem_simulado'),
        ('enem_simuladoquestao'),
        ('usuarios'),
        ('auth_user'),
        ('django_migrations')
)
select
    case
        when to_regclass('public.' || table_name) is null
            then format('select %L as tabela, %L as registros', table_name, 'nao existe')
        else
            format('select %L as tabela, count(*)::text as registros from %I', table_name, table_name)
    end
from wanted
\gexec
SQL
}

repair_migrations() {
    echo "Este comando preserva as tabelas de negocio e corrige apenas a parte de migrations/admin do Django."
    echo "Um backup sera gerado antes de qualquer alteracao."

    backup_db

    docker compose stop backend >/dev/null 2>&1 || true

    echo "Removendo somente a tabela/historico do Django admin para reprocessar na ordem correta..."
    docker compose exec -T postgres psql \
        --username="${POSTGRES_USER:-aprova-user}" \
        --dbname="${POSTGRES_DB:-aprova-app}" <<'SQL'
drop table if exists django_admin_log cascade;
delete from django_migrations where app = 'admin';
SQL

    echo "Aplicando migrations atuais do Django..."
    docker compose build backend
    docker compose run --rm --no-deps backend python manage.py migrate --noinput

    echo "Reparo concluido. Execute './script.sh start-app' para subir a aplicacao."
}

start_app() {
    setup_dirs
    docker compose up -d postgres backend minio-load frontend nginx
}

logs_backend() {
    docker compose logs backend --tail=200
}

set-hosts() {
	grep -q tactify.com.br /etc/hosts && echo "o registro tactify.com.br já existe em /etc/hosts" || echo "127.0.0.1 tactify.com.br www.tactify.com.br" | sudo tee -a /etc/hosts
}

unset-hosts() {
    grep -q tactify.com.br /etc/hosts && sudo sed -i '/tactify\.com\.br/d' /etc/hosts && echo "registro removido"
}


case "${1:-help}" in
    setup-dirs)
        setup_dirs
        ;;
    start-db)
        start_db
        ;;
    check-db)
        check_db
        ;;
    backup-db)
        backup_db
        ;;
    repair-migrations)
        repair_migrations
        ;;
    start-app)
        start_app
        ;;
    logs-backend)
        logs_backend
        ;;
    set-hosts)
	set-hosts
	;;
    unset-hosts)
	unset-hosts
	;;
    help|-h|--help)
        usage
        ;;
    *)
        echo "Comando invalido: $1"
        echo
        usage
        exit 1
        ;;
esac
