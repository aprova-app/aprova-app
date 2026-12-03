# Database

| Diretório                   | Finalidade                                                                   |
|:----------------------------|:-----------------------------------------------------------------------------|
| [`model/`][model]           | Diagramas conceitual, lógico e físico do banco de dados.                     |
| [`ddl/`][ddl]               | Scripts responsáveis pela criação da estrutura do banco (DDL).               |
| [`seed/`][seed]             | Dados estáticos necessários para inicializar a aplicação.                    |
| [`dictionary/`][dictionary] | Dicionário de dados, descrição das entidades, atributos e regras de negócio. |
| [`scripts/`][scripts]       | Scripts auxiliares para criação, backup, restauração e manutenção do banco.  |
| [`examples/`][examples]     | Consultas SQL de exemplo, testes e validações.                               |

## Django com banco legado

O fluxo para utilizar o Django sobre um banco ja existente, preservar as tabelas
de negocio e corrigir problemas de historico de migrations esta documentado em:

[`README_DJANGO_LEGADO.md`](./README_DJANGO_LEGADO.md)

## Exemplo de Cabelho

```
/*==============================================================================
 Projeto      : TCC - Aprova-app
 Banco         : aprova-app
 Schema        : public

 Arquivo       : <nome_do_arquivo.sql>
 Tipo          : DDL

 Objeto        : <Tabela | View | Sequence | Index | Function | Trigger>
 Nome          : <nome_do_objeto>

 Descrição     : <Descrição resumida do objetivo do script.>

 Autor         : <Nome>
 Data Criação  : DD/MM/AAAA
 Versão        : 1.0.0

 Dependências  :
    - <Objeto 1>
    - <Objeto 2>

 Observações   :
    - <Informações importantes>

------------------------------------------------------------------------------
 Histórico de Alterações
------------------------------------------------------------------------------
 Versão   Data         Autor              Descrição
 -------  ----------   -----------------  -------------------------------
 1.0.0    DD/MM/AAAA   <Nome>             Criação inicial.
==============================================================================*/
```


[model]: ./model
[ddl]: ./ddl
[seed]: ./seed
[dictionary]: ./dictionary
[scripts]: ./scripts
[examples]: ./examples
