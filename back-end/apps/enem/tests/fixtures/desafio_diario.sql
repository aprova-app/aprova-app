-- Somente para um banco temporario vazio, depois de aplicar as migrations.
DO $$ BEGIN
    IF current_database() <> 'desafio_testes' THEN
        RAISE EXCEPTION 'Esta fixture so pode ser aplicada no banco temporario desafio_testes';
    END IF;
END $$;
CREATE TABLE t_disciplina (ds_diciplina TEXT);
INSERT INTO t_disciplina VALUES ('Humanas'), ('Matematica'), ('Natureza');
CREATE TABLE t_questao (
    cd_questao BIGINT PRIMARY KEY, cd_disciplina BIGINT,
    cd_nivel_dificuldade BIGINT, nr_questao BIGINT,
    tx_enunciado TEXT, tx_introducao TEXT, url_imagem TEXT
);
CREATE TABLE t_alternativa (
    cd_alternativa BIGINT PRIMARY KEY, cd_questao BIGINT,
    ds_letra TEXT, tx_texto TEXT, url_imagem TEXT,
    in_correto BOOLEAN, nr_ordem INTEGER
);
INSERT INTO t_questao
SELECT i, ((i - 1) / 5) + 1, 2, i, 'Questao de teste ' || i, NULL, NULL
FROM generate_series(1, 15) i;
INSERT INTO t_alternativa
SELECT i * 2, i, 'A', 'Alternativa correta', NULL, TRUE, 1
FROM generate_series(1, 15) i;
INSERT INTO t_alternativa
SELECT i * 2 + 1, i, 'B', 'Alternativa incorreta', NULL, FALSE, 2
FROM generate_series(1, 15) i;
