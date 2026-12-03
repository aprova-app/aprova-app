# AprovaApp - Front-end

## Testes de navegacao

Com o frontend ligado em `http://localhost:12000` e o Google Chrome instalado:

```powershell
npm.cmd ci
npm.cmd run test:navigation
```

Os testes simulam respostas da API para verificar que falhas `403` e `404`
ao trocar o simulado nao deixam dados anteriores visiveis ou interativos.
`TEST_BASE_URL` permite usar outro endereco e `PLAYWRIGHT_CHANNEL` outro canal
de navegador instalado e suportado pelo Playwright.



- React
- React Router DOM
- Tailwind CSS
- JavaScript (ES6+)
- Vite
- Lucide React
- Fetch API

---

## Funcionalidades

- Login
- Cadastro de usuários
- Dashboard
- Geração de simulados
- Seleção de disciplina
- Seleção da quantidade de questões
- Seleção do nível de dificuldade
- Resumo do simulado
- Integração com o backend em Django REST Framework
- Página de exercícios
- Ranking
- Comunidade 
- Vídeo aulas

---



---

## Integração com o Backend

O frontend realiza requisições HTTP para a API desenvolvida em Django REST Framework.

Fluxo da aplicação:

1. Seleção da disciplina.
2. Definição da quantidade de questões.
3. Envio da requisição para a API.
4. Recebimento do simulado.
5. Armazenamento temporário do simulado.
6. Navegação para a tela de resolução das questões.

---

## Como executar

### Instalar dependências

```bash
npm install
```

### Executar o projeto

```bash
npm run dev
```

A aplicação ficará disponível em:

```
http://localhost:5173
```

---

## Funcionalidades em desenvolvimento

- Correção automática das respostas
- Navegação entre questões
- Barra de progresso do simulado
- Resultado final
- Histórico de simulados
- Estatísticas de desempenho

---

