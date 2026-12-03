# Proxy reverso do Aprova App

## Fluxo esperado

O navegador deve acessar apenas o endereco publico da aplicacao. O frontend
deve chamar a API usando caminhos relativos, como `/api/v1/exams/`, sem usar
`localhost:8000`.

```text
Navegador -> Nginx -> /api/* -> backend:8000
                  -> /*     -> frontend:5173
```

Dentro da rede Docker, o Nginx deve usar o nome do servico `backend`. O endereco
`localhost` dentro do container Nginx aponta para o proprio Nginx, e nao para o
Django.

## Rotas que devem ser encaminhadas

Uma unica regra para `/api/` atende todas as APIs atuais:

| Prefixo | Uso |
|---|---|
| `/api/usuarios/` | CSRF, cadastro, login, logout, usuario atual e recuperacao de senha. |
| `/api/v1/` | Catalogos, criacao e consulta de simulados. |
| `/api/enem/` | Endpoints antigos de questoes e simulados. |

Nao e necessario criar uma regra do Nginx para cada endpoint. O proxy deve
preservar todo o caminho recebido depois de `/api/`.

## Exemplo de configuracao do Nginx

```nginx
upstream aprova_backend {
    server backend:8000;
}

upstream aprova_frontend {
    server frontend:5173;
}

server {
    listen 80;
    server_name aprova.exemplo.com.br;

    # Em producao, redirecionar para o bloco HTTPS.
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name aprova.exemplo.com.br;

    ssl_certificate /etc/nginx/certs/fullchain.pem;
    ssl_certificate_key /etc/nginx/certs/privkey.pem;

    location /api/ {
        proxy_pass http://aprova_backend;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Port $server_port;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 10s;
        proxy_read_timeout 60s;
    }

    location / {
        proxy_pass http://aprova_frontend;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

O `proxy_pass` foi informado sem uma barra no final para que o caminho completo,
por exemplo `/api/usuarios/login/`, chegue ao Django sem alteracao.

## Variaveis do backend

Exemplo para um ambiente HTTPS com frontend e backend no mesmo dominio:

```env
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=<chave-forte-e-exclusiva-do-ambiente>
DJANGO_ALLOWED_HOSTS=aprova.exemplo.com.br
DJANGO_SECURE_SSL_REDIRECT=True

FRONTEND_URLS=https://aprova.exemplo.com.br
CSRF_TRUSTED_ORIGINS=https://aprova.exemplo.com.br

AUTH_COOKIE_SECURE=True
AUTH_COOKIE_SAMESITE=Lax
CSRF_COOKIE_SECURE=True
CSRF_COOKIE_SAMESITE=Lax
SESSION_COOKIE_SECURE=True
SESSION_COOKIE_SAMESITE=Lax
```

Regras importantes:

- `DJANGO_ALLOWED_HOSTS` recebe apenas dominio ou IP, sem `http://`, `https://`
  ou caminho.
- `FRONTEND_URLS` e `CSRF_TRUSTED_ORIGINS` recebem a origem completa, incluindo
  `https://` e a porta quando ela nao for a padrao.
- Mais de um valor deve ser separado por virgula.
- Cookies seguros exigem HTTPS. Para um teste temporario somente em HTTP, use
  `False` nas tres variaveis `*_COOKIE_SECURE` e em
  `DJANGO_SECURE_SSL_REDIRECT`.
- Nao configure `AUTH_COOKIE_DOMAIN`, `CSRF_COOKIE_DOMAIN` ou
  `SESSION_COOKIE_DOMAIN` quando frontend e API usam o mesmo host. O navegador
  usara cookies vinculados ao host atual.

O backend confia em `X-Forwarded-Proto` para identificar que a requisicao
original chegou por HTTPS. Por isso esse cabecalho deve ser definido pelo Nginx,
e a porta `8000` nao deve ficar exposta diretamente para a internet.

## Configuracao do frontend

O frontend deve usar o mesmo host do navegador e caminhos relativos:

```env
VITE_API_URL=/api/usuarios
VITE_MOCK_EXAM_API_URL=/api/v1
```

Qualquer endereco fixo como `http://localhost:8000` ou
`http://127.0.0.1:8000` precisa ser retirado da compilacao usada no servidor.
Nesse caso, cadastro, login e simulados passam pelo mesmo dominio e o navegador
envia os cookies normalmente.

## Testes depois da publicacao

1. Confirmar que o catalogo responde pelo proxy:

```bash
curl -i https://aprova.exemplo.com.br/api/v1/exams/
```

2. Confirmar a entrega do cookie CSRF:

```bash
curl -i -c cookies.txt https://aprova.exemplo.com.br/api/usuarios/csrf/
```

3. Pelo navegador, testar nesta ordem: cadastro, login, consulta de usuario,
   criacao do simulado e logout.
4. Conferir no DevTools se as requisicoes usam o dominio publico, recebem
   `200`, `201` ou o erro esperado da API, e nao apontam para `localhost`.
5. Conferir os logs durante o teste:

```bash
docker compose logs -f backend
docker compose logs -f nginx
```

Erros comuns:

| Erro | Verificacao |
|---|---|
| `DisallowedHost` | Incluir o dominio em `DJANGO_ALLOWED_HOSTS`. |
| `403 CSRF verification failed` | Conferir `CSRF_TRUSTED_ORIGINS`, cookie e `X-CSRFToken`. |
| Redirecionamento infinito | Confirmar `X-Forwarded-Proto $scheme`. |
| Cookie nao enviado | Conferir HTTPS, `Secure`, `SameSite` e uso de `credentials: include`. |
| `502 Bad Gateway` | Confirmar que Nginx e backend compartilham a rede e usar `backend:8000`. |
| Requisicao busca localhost | Remover a URL fixa da configuracao ou compilacao do frontend. |

## Checklist

- Nginx e backend estao na mesma rede Docker.
- `/api/` aponta para `backend:8000` e preserva o caminho completo.
- Os cabecalhos `Host` e `X-Forwarded-*` estao configurados.
- O dominio esta em `DJANGO_ALLOWED_HOSTS` e a origem HTTPS esta em
  `CSRF_TRUSTED_ORIGINS`.
- As portas publicas `80` e `443` estao liberadas.
- A porta `8000` esta restrita a rede interna.
- O certificado HTTPS esta valido.
- O frontend publicado usa `/api/...` e nao `localhost`.
