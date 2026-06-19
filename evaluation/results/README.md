# Results (Notebooks and Tables)

This directory contains Jupyter notebooks and exported tables/plots used to analyze evaluation outputs produced by the scripts.

## Input data

The notebooks expect CSV outputs created by the evaluation scripts (see `../scripts/driver_eval.py`).  
Typical exported CSV aggregation levels include:

- `keywise`   – per analysis block / per base key
- `overall`   – aggregated over all analysis blocks of an entity
- `invariants` – aggregated over a predefined subset of invariant keys

## Notebooks

The following notebooks correspond to the analyses described in the thesis evaluation chapter:

- `chatgpt_models_eval.ipynb`  
  Compares model variants (gpt-4o/gpt-4.1/gpt-5) across the same evaluation setup.
- `comparison_detail_eval.ipynb`  
  Compares output detail levels (short/moderate/detailed/in_depth) across the same evaluation setup.
- `index_vs_ahref_eval.ipynb`  
  Studies ID/index-based references vs URL-based references.
- `json_keys_eval.ipynb`  
  Keywise analysis across the full set of keys observed in the evaluation JSONs. This notebook aggregates and compares per-key metrics (e.g., precision/recall/F1/accuracy) to highlight which JSON keys are consistently easy vs. difficult across models/configurations.
- `run_mode_eval.ipynb`  
  Compares run modes (func/prompt_par/prompt_single) across the same evaluation setup.
- `same_execution.ipynb`  
  Measures variance across repeated runs with identical configurations.
- `test_notebook.ipynb`  
  Scratchpad / sandbox notebook for interactive experimentation. Intended for running `show_multiple_models(...)` (and related helpers) with custom parameters, filters, and ad-hoc comparisons without modifying the main analysis notebooks.

---

## Working with result tables (`show_multiple_models(...)`)

### Main helper: `show_multiple_models(...)`

The function `show_multiple_models(...)` (implemented in `../scripts/csv_utils.py`) is the central utility used throughout the notebooks in this directory.  
It scans the exported CSV metrics, selects files matching the requested configuration filters (e.g., `detail`, `run_mode`, `model`, `table_type`), concatenates them into a single DataFrame, and renders a styled comparison table directly in the notebook.

Its main purpose is to support quick side-by-side comparisons across **one varying dimension** (either multiple models, multiple run modes, or multiple detail levels) while keeping all other settings fixed.

### Parameters (overview)

| Parameter           | Type               | Typical values                                         | Meaning |
|--------------------|--------------------|--------------------------------------------------------|--------|
| `test_set`          | `str \| list[str]` | `"300"`, `"RoboCop"`, `"all"`                          | Which entity folder(s) to scan under `evaluation_set/`. Use `"all"` to scan all entities that contain an `evaluation_results/` directory. |
| `comparison_detail` | `str \| list[str]` | `short/moderate/detailed/in_depth/all`                 | Comparison detail level(s) to include. Use `"all"` to include all available detail levels. |
| `run_mode`          | `str \| list[str]` | `func/prompt_par/prompt_single/all`                    | Run mode(s) to include. Use `"all"` to include all available run modes. |
| `models`            | `str \| list[str]` | `gpt-4o/gpt-4.1/gpt-5/all`                             | Model(s) to include. Use `"all"` to include all available models. |
| `table_type`        | `str`              | `keywise/overall/invariants`                           | Which CSV aggregation level to display. |
| `key_filter`        | `str \| None`      | e.g. `"genre"`                                         | Regex/substring filter for `keywise` tables only (matches the `key` column). |
| `sort_order`        | `str`              | e.g. `"drm"`, `"mdr"`                                  | Sort priority (`d`=detail, `r`=run_mode, `m`=model). |
| `color_schema`      | `str`              | e.g. `"mr"`, `"md"`, `"dr"`, `"rm"`                    | Row coloring scheme: **two letters** = base color dimension + shading dimension (`d`=detail, `r`=run_mode, `m`=model). |
| `summary`           | `str`              | `summary/no_summary/only_summary/summary_same_category`        | Controls aggregation: show all rows and a summary (`summary`), show all rows (`no_summary`), one summary row per loop value (`only_summary`), or aggregate rows per configuration group (`summary_same_category`). |
| `use_itables`       | `bool`             | `True/False`                                           | Render as interactive table using `itables` (if installed). |

> **Note on `"all"`:** this disables filtering for the corresponding dimension and includes all matching CSV outputs that exist on disk.

### Important constraint

Exactly **one** of these parameters may be a list at the same time:

- `comparison_detail`
- `run_mode`
- `models`

The parameter provided as a list becomes the **varying dimension**. It will appear as the **left-most column** in the rendered table, while the remaining dimensions are kept fixed (or set to `"all"`).

---

### Examples

#### Example 1 — Compare run modes (summary only)

```python
show_multiple_models(
    test_set="300",
    comparison_detail="all",
    run_mode=["func", "prompt_par", "prompt_single"],
    models="all",
    table_type="overall",
    key_filter=None,
    sort_order="rdm",
    color_schema="rm",
    summary="only_summary",
    use_itables=False,
)
```

![Example: only_summary](images/example_only_summary.PNG)

In this example, `run_mode` is the varying dimension (provided as a list) and therefore appears as the **left-most column**.  
`table_type="overall"` selects the CSV aggregation that reports metrics **aggregated over all keys** of the entity.

The table is sorted according to `sort_order="rdm"`, i.e., primarily by **run mode**, then by **detail level**, and finally by **model**.

The row coloring is controlled by `color_schema="rm"`:
- the base row color encodes the **run mode** (`r`)
- the shade encodes the **model** (`m`)
- the detail level is not encoded by color in this schema

Finally, `summary="only_summary"` collapses all matching rows per run mode into a single summary row by averaging numeric metrics (i.e., it provides a compact overview instead of listing every individual CSV row).
In this example, `run_mode` is the varying dimension (list), so it becomes the left-most column. For table_type overall is chosen showing the metrics calculated over all keys of each entity.
Then the sort order just means that the results in the table are sorted by run_mode, then detail level, then model. The color schema does mean that different run modes are colored by different colors, while different models are colored by shading these colors, detail levels are not encoded as all by colours.
Using `summary="only_summary"` aggregates all matched rows per run mode (mean over numeric metrics) and shows only the aggregated result.

#### Example 2 — Compare comparison detail levels across multiple entities (aggregate per configuration)
```python
show_multiple_models(
    test_set=["Deadpool 2", "300"],
    comparison_detail=["short", "moderate", "detailed", "in_depth"],
    run_mode="all",
    models="all",
    table_type="overall",
    key_filter=None,
    sort_order="dmr",
    color_schema="dm",
    summary="summary_same_category",
    use_itables=False,
)
```
![Example: summary_same_category](images/summary_same_category.PNG)

In this example, `comparison_detail` is the varying dimension (provided as a list) and therefore appears as the **left-most column**.

`test_set` is a list, meaning the table aggregates results across multiple entities (here: *Deadpool 2* and *300*).  
`run_mode="all"` and `models="all"` disable filtering for these dimensions and include all available run modes and models found in the exported CSVs.

`table_type="overall"` selects the CSV aggregation that reports metrics **aggregated over all keys** of each entity (as opposed to per-key metrics).

The table is sorted according to `sort_order="dmr"`, i.e., primarily by **detail level**, then by **model**, and finally by **run mode**.

The row coloring is controlled by `color_schema="dm"`:
- the base row color encodes the **detail level** (`d`)
- the shade encodes the **model** (`m`)
- the run mode is not encoded by color in this schema

Finally, `summary="summary_same_category"` aggregates rows that share the same configuration group (same `detail` + `model` + `run_mode`) across the selected entities and computes mean metrics within each group. This is particularly useful for comparing configuration trends across multiple movies/books instead of inspecting each entity separately.

#### Example 3 — Compare models (default output)
```python
show_multiple_models(
    test_set="300",
    comparison_detail="all",
    run_mode="all",
    models=["gpt-4o", "gpt-4.1", "gpt-5"],
    table_type="overall",
    key_filter=None,
    sort_order="mdr",
    color_schema="md",
    summary="summary",
    use_itables=False,
)
```


![Example: summary](images/summary.PNG)

In this example, `models` is the varying dimension (provided as a list) and therefore appears as the **left-most column**. This produces a side-by-side comparison of the selected models (`gpt-4o`, `gpt-4.1`, `gpt-5`).

`comparison_detail="all"` and `run_mode="all"` disable filtering for these dimensions and include all available detail levels and run modes found in the exported CSVs.

`table_type="overall"` selects the CSV aggregation that reports metrics **aggregated over all keys** of the entity.

The table is sorted according to `sort_order="mdr"`, i.e., primarily by **model**, then by **detail level**, and finally by **run mode**.

The row coloring is controlled by `color_schema="md"`:
- the base row color encodes the **model** (`m`)
- the shade encodes the **detail level** (`d`)
- the run mode is not encoded by color in this schema

`summary="summary"` appends an additional **summary row** (mean over numeric metrics) for each configuration group shown in the table. Since `comparison_detail="all"` and `run_mode="all"` can yield many configurations, this output can become long.

If you set `summary="no_summary"`, the same rows are shown but **without** the additional summary rows.


#### Example 4 — Compare models keywise (default output)

```python
show_multiple_models(
    test_set="300",
    comparison_detail="all",
    run_mode="all",
    models=["gpt-4o", "gpt-4.1", "gpt-5"],
    table_type="keywise",
    key_filter="@context",
    sort_order="mrd",
    color_schema="rm",
    summary="summary",
    use_itables=False,
)
```

![Example: keywise](images/keywise.PNG)

In this example, `models` is the varying dimension (provided as a list) and therefore appears as the **left-most column**, enabling a side-by-side comparison of `gpt-4o`, `gpt-4.1`, and `gpt-5`.

`comparison_detail="all"` and `run_mode="all"` disable filtering for these dimensions and include all available detail levels and run modes found in the exported CSVs.

`table_type="keywise"` selects the per-key CSV aggregation. This means each row corresponds to a specific **base key** (analysis block), and metrics such as precision/recall/F1/accuracy are reported **per key**, rather than aggregated over the whole entity. This view is useful to identify which keys are consistently easy vs. difficult across configurations.

`key_filter="@context"` filters the table rows to only those whose key matches the given substring, making it easy to inspect how that specific key behaves across different settings.

The table is sorted according to `sort_order="mrd"`, i.e., primarily by **model**, then by **run mode**, and finally by **detail level**.

The row coloring is controlled by `color_schema="rm"`:
- the base row color encodes the **run mode** (`r`)
- the shade encodes the **model** (`m`)
- the detail level is not encoded by color in this schema

`summary="summary"` appends summary rows (mean over numeric metrics) for the displayed groups. For `keywise` tables, this can be helpful for a compact overview, but the table may become long because it contains both multiple keys (reduced here via `key_filter`) and multiple configuration combinations.