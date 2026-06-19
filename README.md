# Semantic Similarity Comparison Pipeline for JSON(-LD) FactSets

Reference implementation and evaluation artefacts for a Master’s thesis (University of Vienna) on an AI-assisted
semantic-similarity comparison pipeline for structured JSON/JSON-LD “FactSets” (e.g., movies/books) to support
automated fact-checking and conflict detection across heterogeneous web sources.

The system normalizes and aligns values across sources and produces an **analysis payload** per key that classifies
agreement as **matched / semiMatched / mismatched**, plus an overall **trustworthiness rating**.

Supported analysis modes:
- **LLM-based analysis** (text prompting and function/tool calling)
- **Rule-based fallback** for simple string cases

---

## Repository structure

- **Backend** (`semantic-similarity-backend/`): Flask API + comparison pipeline  
  → [`semantic-similarity-backend/README.md`](semantic-similarity-backend/README.md)

- **Frontend** (`semantic-similarity-frontend/`): React/TypeScript UI (client for the backend API)  
  → [`semantic-similarity-frontend/README.md`](semantic-similarity-frontend/README.md)

- **Evaluation** (`evaluation/`): curated test entities + scripts/notebooks to reproduce metrics and tables   
  → [`evaluation/README.md`](evaluation/README.md)

- **FactSets** (`facts/`): extracted FactSets; subset used for testing/evaluation  
  → [`facts/README.md`](facts/README.md)

- **Presentation** (`presentation/`): slides created during the thesis

- **Master's Thesis** (`thesis/`): final submitted version (PDF)

- **Images** (`images/`): all images used in this repository

---

## Running modes

The project can be used in two different ways:

1) **Backend only (API / middleware):** call the Flask API directly or integrate it into another system.
2) **Backend + frontend:** use the React UI as a client for the same API.

---

## Quickstart

### 1) Configure environment (minimal)

Create an `.env` (or configure your deployment environment) with required credentials.

Minimal variables:
- `OPENAI_API_KEY=...` *(for [`OpenAI API platform`](https://developers.openai.com/api/docs) setup*)
- `AZURE_OPENAI_ENDPOINT=...`, `AZURE_OPENAI_KEY=...` *(for [Azure OpenAI](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/create-resource)  setup*)
- `GOOGLE_API_KEY=...` *(for [`Google Knowledge Graph Search API`](https://developers.google.com/knowledge-graph?hl=de) setup*)


For the complete configuration reference (all supported variables, defaults, mappings), see the backend README: [`semantic-similarity-backend/README.md`](semantic-similarity-backend/README.md)

### 2) Run

- Backend: [`semantic-similarity-backend/README.md`](semantic-similarity-backend/README.md)
- Frontend (optional): [`semantic-similarity-frontend/README.md`](semantic-similarity-frontend/README.md)

---

## Reproducibility / Evaluation

To reproduce thesis experiments (entities, variants, batch runs, exported metrics), see:
[`evaluation/README.md`](evaluation/README.md)

---

## Thesis reference

**Julian Saria**, *AI-Based Approach for Semantic Similarity Comparison in Fact-Checking Systems Tailored to JSON Files*,  
Master’s thesis, University of Vienna, Faculty of Computer Science, 2026.  
Supervisor: Univ.-Prof. Dipl.-Ing. Dr. Wolfgang Klas.

---

## Acknowledgments

Thanks to Univ.-Prof. Dipl.-Ing. Dr. Wolfgang Klas for his supervision and feedback and thanks to MSc Adrian Hofer for his support regarding the FactCheck System.
