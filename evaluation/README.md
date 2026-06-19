# Evaluation (Quantitative Framework)

This directory contains all artifacts required to reproduce the quantitative evaluation reported in the thesis (Chapter: Evaluation). It includes the evaluation dataset, automation scripts, and result notebooks/tables.

---

## Directory Structure

- `scripts/`  
  Driver scripts for (i) generating comparison outputs, (ii) generating ground-truth templates, and (iii) computing evaluation metrics.  
  In addition, this directory contains helper utilities used by the drivers and by the result visualization notebooks (e.g., CSV aggregation/formatting).
- `evaluation_set/`  
  Curated evaluation dataset. Each entity contains inputs (`facts/`), run configurations (`config.json`), and ground truth (`ground_truth.json`).
- `results/`  
  Jupyter notebooks for aggregating, visualizing, and reporting metrics (see [results/README.md](results/README.md)).

---

## Driver scripts overview (`scripts/`)

All driver scripts are intended to be **executed from the command line** and provide a simple command-line interface (CLI) for selecting input directories/entities and controlling execution.

- `driver_compare.py`  
  Executes evaluation runs defined in each entity’s `config.json` and writes outputs to `evaluation_set/<entity>/semantic_comparisons/`.

- `driver_ground_truth.py`  
  Generates a `ground_truth.json` template for an entity (must be filled manually).

- `driver_eval.py`  
  Computes metrics by comparing `evaluation_set/<entity>/semantic_comparisons/` outputs to `evaluation_set/<entity>/ground_truth.json`, and writes CSVs to `evaluation_set/<entity>/evaluation_results/`.


### Quickstart

This section shows how to run the driver scripts in `scripts/` from **Windows Command Prompt (cmd.exe)**.

#### 1) Open the scripts directory

Change into the directory that contains the driver entry points and the `requirements.txt`.

```bat
cd scripts
```

#### 2) Create a virtual environment & install dependencies

Create an isolated Python environment and install the required Python packages using the provided `requirements.txt`:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

#### 3) Run a driver script

Run the driver you need:

```bash
python driver_compare.py
python driver_ground_truth.py
python driver_metrics.py
```

---

## Evaluation set layout (`evaluation_set/`)

Each entity (movie/book) is stored in its own folder and follows the same structure:

```text
<entity>/
├── facts/
│   ├── data_1.json
│   ├── data_2.json
│   └── ...
├── config.json
└── ground_truth.json
```

### Required files
- `facts/`  
  Input FactSets as `data_{index}.json` starting at `1`:
  - `data_1.json` is treated as the **base JSON**
  - `data_i.json` (i > 1) are treated as **secondary JSONs**
- `config.json`  
  One configuration object or a list of configuration objects. Each object defines one evaluation run. Missing fields are filled with backend defaults.
- `ground_truth.json`  
  Manual annotation used for scoring predicted outputs.

### Example `config.json`

`config.json` can be either a single object or a list of objects. Example with two runs:

```json
[
  {
    "domain": "movie",
    "detail": "short",
    "method": "chatgpt",
    "run_mode": "prompt_single",
    "model": "gpt-4.1"
  },
  {
    "domain": "movie",
    "detail": "moderate",
    "method": "chatgpt",
    "run_mode": "prompt_single",
    "model": "gpt-4.1"
  }
]
```

### Ground truth (`ground_truth.json`)

Ground truth is created per entity and stored as `ground_truth.json`. A template can be generated automatically, but it must be filled manually.

#### Template generation

Use `scripts/driver_ground_truth.py` to generate a ground-truth template for an entity. The generated file defines the expected structure and placeholders.

#### Manual filling

The template must be filled manually by assigning, for each analysis block (key), the expected classification per source (e.g., matched, semiMatched, mismatched).

Important: Ground truth is structurally aligned with the comparison outputs stored under `semantic_comparisons/`, but it can define multiple acceptable outputs for a key (e.g., alternative acceptable matches). During evaluation, the scoring logic selects the best matching option among the allowed alternatives.

To see the intended structure, refer to the existing `ground_truth.json` files inside `evaluation_set/`.

--- 

## Reproducibility workflow

### 1) Prepare the evaluation set (required)

Before running any drivers, ensure that `evaluation_set/` contains exactly the entities and inputs you want to evaluate:

- Create one folder per entity (movie/book).

- Place the input FactSets into `facts/` using the `data_{index}.json` naming scheme.

- Define the desired evaluation runs in `config.json` (single object or list of objects).

- Ensure a `ground_truth.json` exists (either create it manually or generate a template using `driver_ground_truth.py` and fill it manually).

The drivers assume this structure and will not construct the dataset for you.

### 2) Run comparisons (generate outputs)

Use `scripts/driver_compare.py` to execute all configurations defined in each entity’s `config.json`.

- **Prerequisite:** the backend server must be running on `http://localhost:5000`.

- For each entity, the script creates (if missing) an output directory:

`evaluation_set/<entity>/semantic_comparisons/`

- For each configuration run, it stores the pipeline output as a JSON file.

- **Cost note:** runs that use LLM-based methods may incur API costs (depending on provider/model and configuration).

- Output filenames include configuration dimensions (e.g., `detail`, `run_mode`, `model`) and an index to avoid overwriting.

### 3) Compute metrics (evaluate outputs)

Use `scripts/driver_eval.py` to compare predicted outputs against `ground_truth.json`.

- For each entity, the script creates (if missing) a results directory:

`evaluation_set/<entity>/evaluation_results/`

- It exports metrics as CSV tables at multiple aggregation levels (e.g., keywise and overall).

Metrics are computed using scikit-learn (macro-averaged precision/recall/F1 and accuracy).

### 4) Visualize and summarize

Use notebooks in `results/` to aggregate and visualize the exported CSVs.

See: [results/README.md](results/README.md) for notebook descriptions and helper utilities.