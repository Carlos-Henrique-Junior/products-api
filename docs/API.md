# Products API

Documentação funcional da API de gerenciamento de produtos.

## Acesso local

- Base URL: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI: `http://localhost:8000/openapi.json`

## Autenticação

A autenticação usa OAuth2 Password Flow com token JWT. As senhas são
armazenadas com Argon2 (`pwdlib[argon2]`).

### Criar usuário

```bash
curl -X POST http://localhost:8000/auth/signup \
  -H 'Content-Type: application/json' \
  -d '{"username":"carlos","password":"senha-segura"}'
```

Respostas: `201` criado, `409` quando o username já existe e `422` para
corpo inválido.

### Obter token

O endpoint recebe formulário URL-encoded, não JSON:

```bash
curl -X POST http://localhost:8000/auth/token \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'username=carlos&password=senha-segura'
```

Resposta esperada:

```json
{"access_token":"<JWT>","token_type":"bearer"}
```

Credenciais incorretas retornam `401`. Use o token nas rotas protegidas:

```text
Authorization: Bearer ***
```

## Endpoints

### GET `/health_check`

Verifica se a API está disponível. É o endpoint usado pelo healthcheck do
container.

Resposta `200`:

```json
{"status":"ok"}
```

### GET `/api/v1/products/`

Lista os produtos cadastrados, sem autenticação. A resposta é paginada e
ordenada por `id`.

Parâmetros de query:

| Parâmetro | Padrão | Limite | Descrição |
| --- | --- | --- | --- |
| `limit` | `20` | `1` a `100` | Itens retornados na página |
| `offset` | `0` | `>= 0` | Itens ignorados no início |

Exemplo:

```bash
curl 'http://localhost:8000/api/v1/products/?limit=20&offset=0'
```

Resposta `200`:

```json
{
  "products": [
    {
      "id": 1,
      "name": "Teclado Mecânico RGB",
      "price": "350.90",
      "description": "Teclado switch blue com layout ABNT2"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

Valores fora dos limites retornam `422`.

### POST `/api/v1/products/`

Cria um produto.

Corpo:

```json
{
  "name": "Teclado Mecânico RGB",
  "price": 350.90,
  "description": "Teclado switch blue com layout ABNT2"
}
```

Respostas comuns: `201` para criação, `409` quando o nome já existe e
`422` para dados inválidos.

### HEAD `/api/v1/products/{product_id}`

Verifica a existência do produto sem corpo. Retorna `200` ou `404`.

### PUT `/api/v1/products/{product_id}`

Substitui os dados do produto. Recebe o mesmo corpo do POST. Retorna
`404` se o produto não existe e `409` em conflito de nome.

### PATCH `/api/v1/products/{product_id}`

Atualiza parcialmente um produto:

```json
{"price": 299.90}
```

Retorna `404` se o produto não existe e `409` em conflito de nome.

### DELETE `/api/v1/products/{product_id}`

Remove o produto informado. Retorna `204` ou `404`.

### GET `/api/v1/products/stats`

Retorna estatísticas agregadas dos produtos. Requer JWT válido de um
usuário existente; token inválido, expirado ou de usuário removido
retorna `401`.

Resposta esperada:

```json
{
  "total_count": 1,
  "average_price": "99.90",
  "min_price": "99.90",
  "max_price": "99.90"
}
```

## Status HTTP

- `200`: operação concluída.
- `201`: recurso criado.
- `204`: recurso removido, sem corpo.
- `401`: autenticação ausente, inválida ou usuário inexistente.
- `404`: recurso não encontrado.
- `409`: conflito de unicidade (username ou nome de produto).
- `422`: corpo ou parâmetros inválidos.
- `500`: erro interno; investigar logs do serviço.

## Execução

```bash
cp .env.example .env
# Edite SECRET_KEY e, para Docker, POSTGRES_PASSWORD.
docker compose up --build -d
```

O container executa `alembic upgrade head` antes de iniciar a API.

Alternativa local com SQLite:

```bash
poetry install
poetry run alembic upgrade head
poetry run uvicorn products_api.app:app --reload --port 8000
```

O schema é criado exclusivamente pelas migrações do Alembic; a aplicação
não executa `create_all` no startup.

Testes automatizados com cobertura de branch:

```bash
poetry run pytest --cov=products_api --cov-branch --cov-report=term-missing
```

## Segurança

Não publique `.env`, tokens ou credenciais. `SECRET_KEY` é obrigatória e
não possui valor padrão no código. Em produção, use HTTPS, limite de
requisições, headers de segurança, CORS restrito e uma chave JWT forte
fora do código-fonte.
