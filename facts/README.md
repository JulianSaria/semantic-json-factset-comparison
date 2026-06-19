# FactSets (`facts/`)

This directory contains the raw and curated **FactSet JSON/JSON-LD files** that were collected during the thesis.
It serves as the **data lake** for candidate selection, early experiments, and archived examples.

It includes:
- FactSets that are already stored in the **FactCheck System** (**MID assigned**),
- craped/exported FactSets that are currently **not** stored in the **FactCheck System** (**no MID**),
- promising candidates that were considered for evaluation,
- early **RoboCop** example datasets used during development.

---

## Directory structure

```text
facts/
├── evaluation_set/
│   ├── MID/               # FactSets that exist in the FactCheck System (have a MID)
│   └── No MIDs/           # Scraped FactSets not loaded into the FactCheck System (no MID assigned)
├── movie/                 # Promising movie candidates extracted from "No MIDs" (high source coverage / same entity)
├── book/                  # Promising book candidates extracted from "No MIDs" (high source coverage / same entity)
├── example_data/          # RoboCop example dataset used heavily during early development/testing
├── example_data_cheap/    # Reduced RoboCop dataset (smaller/cheaper variant for early LLM tests)
└── README.md              # This documentation
```

---

## Terminology

- **FactSet**: A structured representation of facts about a specific entity (e.g., the movie RoboCop) aggregated from multiple sources, stored as JSON or JSON-LD.

- **MID**: The identifier used by the FactCheck System to reference an entity stored in its database.

--- 

## Relationship to `evaluation/`

- The final curated evaluation entities and experiment configuration live in `evaluation/evaluation_set`.

- Those evaluation entities were selected from the candidate pools in `movie/` and `book/`.

- In other words: `facts/` contains the source pool and history; `evaluation/` contains the final evaluated inputs.

---

## Notes

- `evaluation_set/MID/` does **not** contain complete or comparable candidates, as 
these were quickly screened out during candidate selection because they often:
	- described **different entities** despite similar names, or
	- came from the **same source** but different subpages, resulting in low diversity.

---

## Typical use cases

- **Selecting new evaluation candidates**   
Start with `facts/movie/` and `facts/book/` (curated subsets with better coverage and consistency).

- **Smoke tests / debugging / prompt iteration**  
Use `facts/example_data/` (full RoboCop dataset) or `facts/example_data_cheap/` (reduced, faster/cheaper).

- **Tracing provenance / revisiting discarded candidates**   
Use `facts/evaluation_set/` to inspect what was scraped.
