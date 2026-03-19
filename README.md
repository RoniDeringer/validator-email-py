# validator-email-py

## Visão técnica (backend)

O backend é uma API em **FastAPI** que:

- Serve o front estático (`index.html`, `results.html`, `assets/`) na **mesma origem** (sem precisar de CORS).
- Expõe um endpoint `POST /api/process-email` que recebe um email (texto ou arquivo) e retorna:
  - `category`: `Produtivo` | `Improdutivo`
  - `reply`: sugestão de resposta automática
  - `confidence`: confiança (quando disponível)
  - `provider`: `local` (baseline) ou `openai` (quando configurado)
  - `demo`: `true` quando o backend não usou LLM

### Fluxo do processamento

1) **Entrada (multipart/form-data)**
   - `source=text`: usa o campo `text`
   - `source=file`: usa o upload `file` (espera `.txt` ou `.pdf`)

2) **Extração de texto**
   - `.txt`: decode (tenta `utf-8`, `utf-8-sig`, cai para `latin-1`)
   - `.pdf`: extração via `pypdf` (page-by-page)
   - Normalização de espaços/quebras de linha para reduzir ruído de OCR/formatos

3) **Pré-processamento (NLP)**
   - lowercasing + tokenização simples
   - remoção de stopwords PT (lista curta embutida)
   - stemming PT (opcional, se `snowballstemmer` estiver instalado)

4) **Classificação (baseline local)**
   - Um **Naive Bayes** treinado em um conjunto pequeno de exemplos (`backend/classification/training_data.py`) decide entre:
     - `Produtivo`: requer ação/resposta objetiva
     - `Improdutivo`: felicitações/agradecimentos/sem ação imediata
   - Retorna uma probabilidade (usada como `confidence`).

5) **Geração de resposta**
   - Sem LLM: usa um template simples baseado na categoria (`backend/replies.py`).
   - Com LLM (opcional): chama o provedor e pede um JSON `{category, reply, confidence}`.

### Integração com IA (OpenAI) — opcional

O projeto suporta LLM via variáveis de ambiente:

- `OPENAI_API_KEY`: habilita chamadas ao provedor (se vazio, o backend roda em modo local).
- `LLM_MODE` controla o que vem do LLM:
  - `off`: usa somente baseline local + template
  - `reply`: usa classificação local, mas resposta do LLM
  - `classify`: usa classificação do LLM, mas resposta template
  - `both`: usa classificação + resposta do LLM (padrão quando há chave)

Observação: se o LLM falhar (rede, credenciais, timeout), o backend **faz fallback** automaticamente para o resultado local.

## Rodar o projeto (front + backend)

1) Instale dependências:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2) (Opcional) Configure IA via OpenAI:

- Copie `.env.example` para `.env` e preencha `OPENAI_API_KEY`.
- Se não houver chave, o sistema funciona com classificador local + resposta template.

3) Rode o servidor:

```powershell
.\run_backend.ps1
```

Abra `http://localhost:8000`.

## Endpoint

- `POST /api/process-email` (multipart/form-data)
  - `source`: `file` | `text`
  - `file`: Upload (.txt/.pdf) quando `source=file`
  - `text`: string quando `source=text`
  - `subject` (opcional)
  - `from` (opcional)

Resposta:

```json
{ "category": "Produtivo", "reply": "...", "confidence": 0.87, "provider": "openai|local", "demo": false }
```



## Rodar com XAMPP (sem porta no browser)

Se você quer acessar só por `http://localhost/...` (porta 80), este projeto inclui um **proxy PHP** no Apache:

- O front chama `POST /api/process-email` (mesma origem)
- O Apache redireciona para `api/process-email.php`
- O PHP encaminha a requisição para o FastAPI em `BACKEND_UPSTREAM` (por padrão `http://127.0.0.1:8000/api/process-email`)

Requisitos:
- Habilitar `mod_rewrite` e permitir `.htaccess` (AllowOverride) no Apache
- Ter a extensão cURL habilitada no PHP
- Rodar o backend FastAPI em `127.0.0.1:8000`
