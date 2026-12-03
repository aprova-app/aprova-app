# Pipeline de Tratamento das Provas

| Diretório    | Responsabilidade                                             |
|:-------------|:-------------------------------------------------------------|
| `config/`    | Configurações da aplicação.                                  |
| `pipeline/`  | Fluxo principal de execução (ETL/ELT).                       |
| `providers/` | Integrações com fontes de dados (ENEM, FUVEST, etc.).        |
| `database/`  | Persistência no PostgreSQL.                                  |
| `storage/`   | Integração com MinIO e armazenamento de arquivos.            |
| `parser/`    | Leitura de PDF, HTML, imagens e outros formatos.             |
| `ocr/`       | Reconhecimento óptico de caracteres e tratamento de imagens. |
| `tests/`     | Testes unitários e de integração.                            |
| `data/`      | Diretórios de trabalho (entrada, saída, temporários e logs). |
| `docs/`      | Documentação específica do pipeline.                         |