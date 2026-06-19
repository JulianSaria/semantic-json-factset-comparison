# Semantic Similarity Backend

Flask-based backend implementing the semantic similarity comparison pipeline for structured JSON/JSON-LD FactSets.

The backend exposes a REST API for comparing a **base JSON** against one or more **secondary JSONs** and produces structured analysis results, including semantic agreement classification and trustworthiness indicators.

The backend can be used:
- as a standalone comparison API
- as middleware integrated into other systems
- as a backend for the provided React frontend

---

## Requirements

- Python 3.12 

---

## Directory structure
```text
semantic-similarity-backend/
│
├── app/                           # Core backend application
│   ├── comparison_pipeline/       # Semantic comparison pipeline implementation
│   ├── infrastructure/            # Infrastructure components (session store)
│   ├── model/                     # Internal data models (Entity, MatchedKey)
│   ├── routes/                    # Flask API route definitions (HTTP endpoints)
│   ├── services/                  # Service layer coordinating pipeline execution
│   ├── swagger/                   # Swagger response transformation and adapter logic
│   ├── utils/                     # Utility and helper functions
│   ├── __init__.py                # Flask application initialization
│   └── config.py                  # Central configuration and environment variable access
│
├── config/                        # External configuration files for dockerizing
├── flask_session/                 # Session persistence layer (uploaded JSON storage)
├── logs/                          # Prompt logs
├── output/                  	   # Generated outputs and test artifacts
│
├── deployment.yaml                # Kubernetes deployment configuration│ 
├── docker-compose.yaml            # Local multi-container setup
├── docker-entrypoint.sh           # Container entrypoint script
├── Dockerfile                     # Docker image definition
│ 
├── pyproject.toml                 # Python project configuration
├── README.md                      # Backend documentation
│
├── requirements.txt               # Python dependencies
└── run.py                         # Application entry point (starts Flask server)
```

---

## Environment variables

The backend requires several environment variables for authentication and configuration. These must be defined before starting the server.

### Required variables

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | – | API key for accessing OpenAI models hosted on the OpenAI platform. Required when using OpenAI-hosted models. |
| `AZURE_ENDPOINT_URL` | – | Endpoint URL of the Azure OpenAI resource. |
| `AZURE_OPENAI_API_KEY` | – | API key for authenticating requests to Azure OpenAI deployments. |
| `GOOGLE_API_KEY` | – | API key for the Google Knowledge Graph Search API, used for resolving Machine Identifiers (MIDs) and enriching entity metadata. |

### Optional variables

| Variable | Default | Description |
|---|---|---|
| `SECRET_KEY` | `change-me-in-prod` | Flask secret key used for session management and security. Must be set to a secure random value in production environments. |
| `CORS_ORIGINS` | `http://localhost:5173` | Allowed origin(s) for Cross-Origin Resource Sharing (CORS). Controls which frontend clients may access the backend API. |
| `SPACY_MODEL` | `en_core_web_sm` | Name of the spaCy language model used during entity normalization (Stage I – Entity Conversion). |
| `SBERT_MODEL` | `all-MiniLM-L6-v2` | Name of the Sentence-BERT model used for semantic similarity computation during key matching (Stage II – Key Matching). |
| `OPENAI_API_FAMILY` | `responses` | Selects the OpenAI API interface. Supported values are `responses` (recommended) and `completions` (legacy compatibility). |

### Debugging variables

| Variable | Default | Description |
|---|---|---|
| `EXPORT_COMPARE_OUTPUT` | `0` | Debug flag. If set to `1`, exports comparison pipeline responses to the output directory for inspection. |
| `LOG_PROMPTS` | `0` | Debug flag. If set to `1`, logs all prompts per key to the logs directory for debugging and evaluation purposes. |

---

## API routes

All routes are implemented in `semantic-similarity-backend/app/routes`.

### Frontend-oriented endpoints (session-based)

Used by the React frontend. These endpoints rely on the Flask session to persist uploaded JSON files across requests.

| Method | Route | Description |
|---|---|---|
| `POST` | `/api/upload` | Uploads base and secondary JSON files and stores them in the session. |
| `GET` | `/api/inspect` | Returns the base and secondary JSON files currently stored in the session. |
| `GET` | `/api/compare` | Executes the comparison pipeline using session-stored JSON files and returns the Standard Comparison Response. |

### Middleware endpoints (stateless)

Intended for programmatic integration. These endpoints accept JSON inputs directly in the request body and do not use sessions.

| Method | Route | Description |
|---|---|---|
| `POST` | `/api/compare/full` | Executes the comparison pipeline and returns the Standard Comparison Response. |
| `POST` | `/api/compare/swagger` | Executes the comparison pipeline and returns a Swagger-compatible response used by the FactCheck System. |

### Response formats

| Response | Description |
|---|---|
| Standard Comparison Response | Pipeline output containing `transformed`, `localMissing`, and optional `metrics`. |
| Swagger Response | Adapted output format for FactCheck System integration, including provenance and structured conflict information. |


For detailed request/response schemas, parameters, and examples, see the thesis:  
**Section "Backend Flask API Implementation"**.

---

## Quickstart

This section describes how to install dependencies and start the backend server locally using **Windows Command Prompt (cmd.exe)**.

### 1) Create a virtual environment & install dependencies

Create an isolated Python environment and install the required Python packages using the provided `requirements.txt`:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Set the required environment variables before starting the server:

```bash
set OPENAI_API_KEY=your_api_key
set AZURE_ENDPOINT_URL=your_azure_endpoint_url
set AZURE_OPENAI_API_KEY=your_azure_api_key
set GOOGLE_API_KEY=your_google_api_key

# set other optional environment variables
```

### 3. Start the backend server

Run the Flask application:

```bash
python run.py
```

After startup, the backend server is available at:

http://localhost:5000

All API routes described above are now accessible.

### 4. Example request (middleware mode)

Example comparison request using the stateless endpoint:

> **Note:** The following `curl` command uses **Unix-style** quoting and line continuation (`\`).  
> Run it in **bash/zsh** (Linux/macOS), or on Windows via **WSL** or **Git Bash**.  

```bash
curl -X POST "http://localhost:5000/api/compare/full?domain=movie&method=both" \
  -H "Content-Type: application/json" \
  -d '{ 
    "@graph": [ 
      { "data": { "name": "RoboCop" }, "source": "https://example.com/base" }, 
      { "data": { "name": "RoboCop" }, "source": "https://example.com/secondary" } 
    ] 
  }'
```

