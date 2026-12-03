/*==============================================================================
 Projeto       : TCC - Aprova-app
 Banco         : aprova-app
 Schema         : public

 Arquivo       : 00_tabelas.sql
 Tipo          : DDL

 Objeto        : Tabelas
 Nome          : Estrutura Base do Banco de Dados

 Descrição     : Script responsável pela criação das tabelas da estrutura
                 principal do banco de dados da aplicação Aprova-app,
                 incluindo entidades, relacionamentos, restrições de
                 integridade e regras de negócio implementadas por meio
                 de chaves primárias, estrangeiras e constraints.

 Autor         : Luiz Cruz
 Data Criação  : 25/07/2026
 Versão        : 1.0.0

 Dependências  :
    - Banco de dados PostgreSQL 18 ou superior.
    - Schema public previamente criado.

 Observações   :
    - Script idempotente utilizando CREATE TABLE IF NOT EXISTS.
    - As tabelas utilizam GENERATED ALWAYS AS IDENTITY para geração
      automática de chaves primárias.
    - O script deve ser executado antes dos scripts de carga inicial
      (DML) e dos objetos complementares (índices, views, procedures,
      functions e triggers, quando existirem).

------------------------------------------------------------------------------
 Histórico de Alterações
------------------------------------------------------------------------------
 Versão   Data         Autor        Descrição
 -------  ----------   -----------  -------------------------------------------
 1.0.0    25/07/2026   Luiz Cruz    Criação inicial da estrutura do banco.
==============================================================================*/

-- # T_EXAME
CREATE TABLE IF NOT EXISTS t_exame
(
    cd_exame       INTEGER GENERATED ALWAYS AS IDENTITY,
    ds_exame       TEXT        NOT NULL,
    dt_cadastro    TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dt_atualizacao TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    st_ativo       BOOLEAN     NOT NULL DEFAULT TRUE,

    CONSTRAINT pk_t_exame
        PRIMARY KEY (cd_exame)
);

-- # T_EDICAO
CREATE TABLE IF NOT EXISTS t_edicao
(
    cd_edicao        INTEGER GENERATED ALWAYS AS IDENTITY,
    cd_prova         INTEGER     NOT NULL,
    nr_ano_aplicacao INTEGER     NOT NULL,
    nr_edicao        INTEGER     NOT NULL,
    dt_cadastro      TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dt_atualizacao   TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    st_ativo         BOOLEAN     NOT NULL DEFAULT TRUE,

    CONSTRAINT pk_t_edicao
        PRIMARY KEY (cd_edicao),

    CONSTRAINT fk_t_exame_t_edicao
        FOREIGN KEY (cd_prova)
            REFERENCES t_exame (cd_exame),

    CONSTRAINT uk_t_edicao
        UNIQUE (cd_prova, nr_ano_aplicacao, nr_edicao),

    CONSTRAINT ck_t_edicao_nr_edicao
        CHECK (nr_edicao >= 1),

    CONSTRAINT ck_t_edicao_nr_ano_aplicacao
        CHECK (nr_ano_aplicacao BETWEEN 1910 AND 2100)
);


-- # T_DISCIPLINA
CREATE TABLE IF NOT EXISTS t_disciplina
(
    cd_disciplina  INTEGER GENERATED ALWAYS AS IDENTITY,
    ds_diciplina   TEXT        NOT NULL,
    dt_cadastro    TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dt_atualizacao TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    st_ativo       BOOLEAN     NOT NULL DEFAULT TRUE,

    CONSTRAINT pk_t_diciplina
        PRIMARY KEY (cd_disciplina)
);

-- # T_IDIOMA
CREATE TABLE IF NOT EXISTS t_idioma
(
    cd_idioma      INTEGER GENERATED ALWAYS AS IDENTITY,
    ds_idioma      TEXT        NOT NULL,
    dt_cadastro    TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dt_atualizacao TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    st_ativo       BOOLEAN     NOT NULL DEFAULT TRUE,

    CONSTRAINT pk_t_idioma
        PRIMARY KEY (cd_idioma)
);

-- # T_NIVEL_DICULDADE
CREATE TABLE IF NOT EXISTS t_nivel_dificuldade
(
    cd_nivel       INTEGER GENERATED ALWAYS AS IDENTITY,
    ds_nivel       TEXT          NOT NULL,
    vl_score_base  NUMERIC(6, 2) NOT NULL DEFAULT 0.00,
    dt_cadastro    TIMESTAMPTZ   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dt_atualizacao TIMESTAMPTZ   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    st_ativo       BOOLEAN       NOT NULL DEFAULT TRUE,

    CONSTRAINT pk_t_nivel_dificuldade
        PRIMARY KEY (cd_nivel),

    CONSTRAINT ck_t_nivel_dificuldade_score
        CHECK (vl_score_base BETWEEN 0.00 AND 1000.00)

);

-- # T_QUESTAO
CREATE TABLE IF NOT EXISTS T_QUESTAO
(
    cd_questao           INTEGER GENERATED ALWAYS AS IDENTITY,
    cd_edicao            INTEGER       NOT NULL,
    cd_disciplina        INTEGER       NOT NULL,
    cd_nivel_dificuldade INTEGER       NOT NULL,
    cd_idioma            INTEGER,
    nr_questao           INTEGER       NOT NULL,
    tx_enunciado         TEXT          NOT NULL,
    tx_introducao        TEXT,
    url_imagem           TEXT,
    vl_score_dificuldade NUMERIC(6, 2) NOT NULL DEFAULT 0.00,
    dt_cadastro          TIMESTAMPTZ   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dt_atualizacao       TIMESTAMPTZ   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    st_ativo             BOOLEAN       NOT NULL DEFAULT TRUE,

    CONSTRAINT pk_t_questao
        PRIMARY KEY (cd_questao),

    CONSTRAINT fk_t_edicao_t_questao
        FOREIGN KEY (cd_edicao)
            REFERENCES t_edicao (cd_edicao),

    CONSTRAINT fk_t_disciplina_t_questao
        FOREIGN KEY (cd_disciplina)
            REFERENCES t_disciplina (cd_disciplina),

    CONSTRAINT fk_t_nivel_dificuldade_t_questao
        FOREIGN KEY (cd_nivel_dificuldade)
            REFERENCES t_nivel_dificuldade (cd_nivel),

    CONSTRAINT fk_t_idioma_t_questao
        FOREIGN KEY (cd_idioma)
            REFERENCES t_idioma (cd_idioma),

    CONSTRAINT ck_t_questao_nr_questao
        CHECK (nr_questao >= 1),

    CONSTRAINT ck_t_questao_score
        CHECK (vl_score_dificuldade BETWEEN 0.00 AND 1000.00)

--     CONSTRAINT uk_t_questao
--         UNIQUE (cd_edicao, nr_questao )
);
-- # T_ALTERNATIVA
CREATE TABLE IF NOT EXISTS t_alternativa
(
    cd_alternativa INTEGER     NOT NULL,
    cd_questao     INTEGER     NOT NULL,
    nr_ordem       SMALLINT    NOT NULL,
    ds_letra       CHAR(1)     NOT NULL,
    tx_texto       TEXT        NOT NULL,
    url_imagem     TEXT,
    in_correto     BOOLEAN     NOT NULL,
    dt_cadastro    TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dt_atualizacao TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    st_ativo       BOOLEAN     NOT NULL DEFAULT TRUE,

    CONSTRAINT pk_t_alternativa
        PRIMARY KEY (cd_alternativa, cd_questao),

    CONSTRAINT fk_t_questao_t_alternativa
        FOREIGN KEY (cd_questao) REFERENCES t_questao (cd_questao),

    CONSTRAINT uk_t_alternativa_questao_letra
        UNIQUE (cd_questao, ds_letra)

);

-- # T_SIMULADO
CREATE TABLE IF NOT EXISTS t_simulado
(
    cd_simulado    INTEGER GENERATED ALWAYS AS IDENTITY,
    id_usuario     INTEGER     NOT NULL,
    tx_comentario  TEXT,
    in_privado     BOOLEAN     NOT NULL DEFAULT TRUE,
    js_parametros  JSONB       NOT NULL,
    dt_cadastro    TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dt_atualizacao TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    st_ativo       BOOLEAN     NOT NULL DEFAULT TRUE,

    CONSTRAINT pk_t_simulado
        PRIMARY KEY (cd_simulado),

    CONSTRAINT fk_auth_user_t_simulado
        FOREIGN KEY (id_usuario) REFERENCES auth_user (id)
);

-- # T_SIMULADO_QUESTAO
CREATE TABLE IF NOT EXISTS t_simulado_questao
(
    cd_simulado INTEGER NOT NULL,
    cd_questao  INTEGER NOT NULL,
    st_ativo    BOOLEAN NOT NULL DEFAULT TRUE,
    nr_ordem    INTEGER NOT NULL,

    CONSTRAINT pk_t_simulado_questao
        PRIMARY KEY (cd_simulado, cd_questao),

    CONSTRAINT uk_t_simulado_questao
        UNIQUE (cd_simulado, nr_ordem),

    CONSTRAINT ck_t_simulado_questao_nr_ordem
        CHECK (nr_ordem >= 1),

    CONSTRAINT fk_t_simulado_t_simulado_questao
        FOREIGN KEY (cd_simulado) REFERENCES t_simulado (cd_simulado),

    CONSTRAINT fk_t_questao_t_simulado_questao
        FOREIGN KEY (cd_questao) REFERENCES t_questao (cd_questao)
);

-- # T_RESPOSTA
CREATE TABLE t_resposta
(
    cd_resposta    INTEGER GENERATED ALWAYS AS IDENTITY,
    cd_usuario     INTEGER     NOT NULL,
    cd_questao     INTEGER     NOT NULL,
    cd_alternativa INTEGER     NOT NULL,
    cd_simulado    INTEGER,
    dt_resposta    TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    in_acertou     BOOLEAN     NOT NULL,

    CONSTRAINT pk_t_resposta
        PRIMARY KEY (cd_resposta),

    CONSTRAINT fk_t_questao_t_resposta
        FOREIGN KEY (cd_questao)
            REFERENCES t_questao (cd_questao),

    CONSTRAINT fk_t_alternativa_t_resposta
        FOREIGN KEY (cd_alternativa, cd_questao)
            REFERENCES t_alternativa (cd_alternativa, cd_questao),

    CONSTRAINT fk_auth_user_t_resposta
        FOREIGN KEY (cd_usuario)
            REFERENCES auth_user (id),

    CONSTRAINT fk_t_simulado_t_resposta
        FOREIGN KEY (cd_simulado)
            REFERENCES t_simulado (cd_simulado)
);

-- # T_CLASSE
CREATE TABLE IF NOT EXISTS t_classe
(
    cd_classe         INTEGER GENERATED ALWAYS AS IDENTITY,
    ds_classe         TEXT           NOT NULL,
    vl_pontuacao_base NUMERIC(12, 3) NOT NULL DEFAULT 0.000,
    dt_cadastro       TIMESTAMPTZ    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dt_atualizacao    TIMESTAMPTZ    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    st_ativo          BOOLEAN        NOT NULL DEFAULT TRUE,

    CONSTRAINT pk_t_classe PRIMARY KEY (cd_classe),

    CONSTRAINT ck_t_classe_vl_pontuacao_base CHECK ( vl_pontuacao_base >= 0)
);

-- # T_USUARIO_PONTUACAO_CLASSE
CREATE TABLE IF NOT EXISTS t_usuario_pontuacao_classe
(
    cd_usuario   INTEGER        NOT NULL,
    cd_classe    INTEGER        NOT NULL,
    vl_pontuacao NUMERIC(12, 3) NOT NULL DEFAULT 0.000,

    CONSTRAINT pk_t_usuario_pontuacao_classe
        PRIMARY KEY (cd_usuario),

    CONSTRAINT fk_t_classe_t_usuario_pontuacao_classe
        FOREIGN KEY (cd_classe) REFERENCES t_classe (cd_classe),

    CONSTRAINT fk_auth_user_t_usuario_pontuacao_classe
        FOREIGN KEY (cd_usuario) REFERENCES auth_user (id)

);

-- # T_USUARIO_EVOLUCAO
CREATE TABLE IF NOT EXISTS t_usuario_evolucao
(
    cd_registro  INTEGER GENERATED ALWAYS AS IDENTITY,
    cd_usuario   INTEGER        NOT NULL,
    cd_classe    INTEGER        NOT NULL,
    vl_pontuacao NUMERIC(12, 3) NOT NULL,
    dt_alteracao TIMESTAMPTZ    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_t_usuario_evolucao
        PRIMARY KEY (cd_registro),

    CONSTRAINT fk_auth_user_t_usuario_evolucao
        FOREIGN KEY (cd_usuario)
            REFERENCES auth_user (id),

    CONSTRAINT fk_t_classe_t_usuario_evolucao
        FOREIGN KEY (cd_classe)
            REFERENCES t_classe (cd_classe),

    CONSTRAINT ck_t_usuario_evolucao_vl_pontuacao
        CHECK (vl_pontuacao >= 0)
);


