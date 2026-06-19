import os
import pandas as pd
import re
from IPython.display import HTML, display
from collections import defaultdict
from itables import init_notebook_mode


def get_filtered_csv_list(test_set="300", comparison_detail="short", run_mode="func", model="gpt-4o",
                          table_type="keywise", key_filter=None, sort_order="drm", summary="no_summary",
                          use_itables=False):
    script_dir = os.getcwd()
    eval_set_root = os.path.abspath(os.path.join(script_dir, "..", "evaluation_set"))

    def match_parts(filename, part_list):
        return all(part in filename for part in part_list)

    details = ["short", "moderate", "detailed", "in_depth"]
    modes = ["func", "prompt_par", "prompt_single"]
    models = ["gpt-4o", "gpt-4.1", "gpt-5"]

    def extract_info(fname, allowed):
        for d in allowed:
            if d in fname:
                return d
        return "undefined"

    eval_roots_map = {}
    if test_set == "all":
        for name in os.listdir(eval_set_root):
            candidate = os.path.join(eval_set_root, name, "evaluation_results")
            if os.path.isdir(candidate):
                eval_roots_map[name] = candidate
    else:
        if isinstance(test_set, list):
            for name in test_set:
                candidate = os.path.join(eval_set_root, name, "evaluation_results")
                if os.path.isdir(candidate):
                    eval_roots_map[name] = candidate
                else:
                    # nothing to scan; still return consistent structure
                    eval_roots_map[test_set] = candidate
        else:
            single_root = os.path.join(eval_set_root, test_set, "evaluation_results")
            if os.path.isdir(single_root):
                eval_roots_map[test_set] = single_root
            else:
                # nothing to scan; still return consistent structure
                eval_roots_map[test_set] = single_root

    required_parts = []
    if comparison_detail != "all":
        required_parts.append(comparison_detail)
    if run_mode != "all":
        required_parts.append(run_mode)
    if model != "all":
        required_parts.append(model)
    if table_type != "all":
        required_parts.append(table_type)

    categories = defaultdict(list)

    for ts_name, root in eval_roots_map.items():
        if not os.path.isdir(root):
            continue
        csv_files = [f for f in os.listdir(root) if f.endswith(".csv")]

        for f in csv_files:
            if match_parts(f, required_parts):
                detail = extract_info(f, details)
                mode = extract_info(f, modes)
                model = extract_info(f, models)
                cat_key = f"{detail}_{mode}_{model}_{table_type}"
                categories[cat_key].append((ts_name, f))

    return categories, eval_roots_map, key_filter, sort_order


def csv_to_df(categories, eval_roots_map, table_type, key_filter, sort_order, summary):
    overall_rows = []

    for cat_key, files in categories.items():
        cat_dfs = []
        for ts_name, file in files:
            path = os.path.join(eval_roots_map[ts_name], file)
            df = pd.read_csv(path)
            if key_filter and table_type == "keywise":
                df = df[
                    df['key'].astype(str).str.contains(key_filter, case=False, regex=True, na=False)].copy()

            prefix = file.split("_", 1)[0]
            df["file"] = f"{prefix}_" + cat_key
            cat_dfs.append(df)

        if summary == "summary_same_category":
            # Concatenate all DataFrames in this category
            cat_df = pd.concat(cat_dfs, ignore_index=True)

            # Pick numeric columns for aggregation
            numeric_cols = cat_df.select_dtypes(include=["number", "bool"]).columns

            # Summary row (averages)
            cat_stats = cat_df[numeric_cols].agg("mean").round(3)
            total_rows = sum(len(df) for df in cat_dfs)
            cat_stats["average"] = f"{total_rows} rows"
            # cat_stats["average"] = f"{len(cat_dfs)} files"
            cat_stats["file"] = cat_key
            ordered = {k: cat_stats[k] for k in ["file"]}
            for k in cat_stats.index:
                if k not in ordered:
                    ordered[k] = cat_stats[k]

            # Put back non-numeric placeholders
            for col in cat_df.columns:
                if col not in cat_stats.index:
                    if col not in ["average", "file"]:
                        cat_stats[col] = "Average"
            overall_rows.append(pd.DataFrame([ordered]))
        else:
            cat_df = pd.concat(cat_dfs, ignore_index=True)
            cat_df["average"] = "1 row"
            overall_rows.append(cat_df)
            # overall_rows.extend(cat_dfs)
    summary_df = pd.concat(overall_rows, ignore_index=True)
    if summary == "testing":
        summary_df = summary_df.drop(columns=["file", "total_labels"])
        return summary_df
    else:
        detail_order = ["short", "moderate", "detailed", "in_depth"]
        mode_order = ["func", "prompt_par", "prompt_single"]
        model_order = ["gpt-4o", "gpt-4.1", "gpt-5"]

        # Extract categories
        summary_df["detail"] = summary_df["file"].str.extract("(" + "|".join(detail_order) + ")")
        summary_df["detail"] = pd.Categorical(summary_df["detail"], categories=detail_order, ordered=True)

        summary_df["mode"] = summary_df["file"].apply(lambda x: next((t for t in mode_order if t in x), ""))
        summary_df["mode"] = pd.Categorical(summary_df["mode"], categories=mode_order, ordered=True)

        summary_df["model"] = summary_df["file"].apply(lambda x: next((m for m in model_order if m in x), ""))
        summary_df["model"] = pd.Categorical(summary_df["model"], categories=model_order, ordered=True)


        sort_map = {
            "d": "detail",
            "r": "mode",
            "m": "model"
        }

        sort_cols = [sort_map[letter] for letter in sort_order if letter in sort_map]
        sort_cols.append("file")
        if "key" in summary_df.columns:
            sort_cols.append("key")
        summary_df = summary_df.sort_values(by=sort_cols)

        # pick only numeric columns for sum/avg
        summary_df = summary_df.drop(columns=["file", "total_labels"])
        numeric_cols = summary_df.select_dtypes(include="number").columns

        # calculate sum and average rows
        summary_stats = summary_df[numeric_cols].agg(["mean"]).round(3)
        for col in summary_df.columns:
            if col not in summary_stats.columns:
                if col == "average":
                    total_files = (
                        summary_df["average"]
                            .dropna()
                            .apply(lambda x: int(re.search(r"\d+", str(x)).group()) if re.search(r"\d+", str(x)) else 0)
                            .sum()
                    )
                    summary_stats[col] = f"{total_files} rows"
                elif col == "rating":
                    true_count = (summary_df["rating"] == True).sum()
                    false_count = (summary_df["rating"] == False).sum()
                    percentage = true_count / (true_count + false_count)
                    summary_stats[col] = percentage.round(3)
                elif col == "count_consistent":
                    true_count = (summary_df["count_consistent"] == True).sum()
                    false_count = (summary_df["count_consistent"] == False).sum()
                    percentage = true_count / (true_count + false_count)
                    summary_stats[col] = percentage.round(3)
                    # summary_stats[col] = f"{true_count} of {true_count + false_count}"
                elif col == "key":
                    if key_filter:
                        keys = summary_df["key"].dropna().unique()
                        summary_stats[col] = ", ".join(map(str, keys))
                    else:
                        summary_stats[col] = "All keys"
                elif col == "model":
                    summary_stats[col] = ", ".join(summary_df["model"].dropna().unique())
                elif col == "mode":
                    summary_stats[col] = ", ".join(summary_df["mode"].dropna().unique())
                elif col == "detail":
                    summary_stats[col] = ", ".join(summary_df["detail"].dropna().unique())
                else:
                    summary_stats[col] = f"Average"

        # reorder columns to match original df
        summary_stats = summary_stats[summary_df.columns]

        # rename index labels
        summary_stats.index = ["Average"]

        summary_df["summary"] = False
        summary_stats["summary"] = True
        # combine original df + summary rows
        if summary == "only_summary":
            summary_df = summary_stats
        elif summary == "no_summary":
            return summary_df
        else:
            summary_df = pd.concat([summary_df, summary_stats], ignore_index=False)
        #
        return summary_df


def show_df(df, summary, table_type, color_schema, use_itables):
    BASE_COLORS = {
        "m": {  # models
            "gpt-5": "#e6f7ff",
            "gpt-4.1": "#f9f0ff",
            "gpt-4o": "#fff7e6",
        },
        "r": {  # run modes
            "func": "#e6ffed",
            "prompt_par": "#f9f0ff",
            "prompt_single": "#fffbe6",
        },
        "d": {  # detail
            "short": "#e6fffb",
            "moderate": "#f9f0ff",
            "detailed": "#fff1f0",
            "in_depth": "#f0f5ff",
        },
    }

    # darkening sequences for each dimension
    DARKEN_FACTORS = {
        "m": {  # 3 models
            "gpt-4o": 1.0,
            "gpt-4.1": 0.95,
            "gpt-5": 0.9,
        },
        "r": {  # 3 run_modes
            "func": 1.0,
            "prompt_par": 0.95,
            "prompt_single": 0.9,
        },
        "d": {  # 4 details
            "short": 1.0,
            "moderate": 0.966,
            "detailed": 0.933,
            "in_depth": 0.9,
        },
    }

    if use_itables:
        try:
            from itables import show, options as itbl_options
            HAS_ITABLES = True
            init_notebook_mode(all_interactive=True)
            # Optional global options
            itbl_options.lengthMenu = [10, 25, 50, 100, -1]
            itbl_options.pageLength = 25
            itbl_options.searching = True
            itbl_options.order = []
            itbl_options.warn_on_undocumented_option = False
        except Exception:
            HAS_ITABLES = False
    else:
        init_notebook_mode(all_interactive=False)
        HAS_ITABLES = False

    def highlight_scores(val):
        if isinstance(val, (float, int)):
            if val == 1:
                return "color: green"
            elif val >= 0.5:
                return "color: orange"
            else:
                return "color: red"
        return ""

    def highlight_scores_overall(val):
        if val >= 0.85:
            return "color: green"
        elif val >= 0.75:
            return "color: orange"
        else:
            return "color: red"

    def highlight_count_issues(val):
        if val == 0:
            return "color: green"
        elif 1 <= val <= 2:
            return "color: orange"
        else:
            return "color: red"

    def highlight_booleans(val):
        if val is True:
            return "color: green"
        elif val is False:
            return "color: red"
        return ""

    def style_summary_rows(df: pd.DataFrame):
        styles = pd.DataFrame("", index=df.index, columns=df.columns)
        if "summary" in df.columns:
            score_cols = ["precision", "recall", "f1_score", "accuracy", "rating_accuracy", "rating",
                          "count_consistent"]
            for idx in df.index:
                if not summary == "no_summary" and not summary == "only_summary":
                    if df.loc[idx, "summary"]:
                        # base summary styling
                        styles.loc[idx, :] = "background-color: #fff8dc; font-weight: bold; border-top: 2px solid #999;"

                for col in score_cols:
                    if col in df.columns:
                        val = df.loc[idx, col]
                        if isinstance(val, str):
                            val = float(val.strip().replace("%", "")) / 100
                        styles.loc[idx, col] += ";" + highlight_scores_overall(val)
        return styles

    def darken(hex_color, factor):
        """
        Darken a hex color by multiplying RGB with factor (0–1).
        """
        hex_color = hex_color.lstrip("#")
        r, g, b = tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
        r = int(r * factor)
        g = int(g * factor)
        b = int(b * factor)
        return f"#{r:02x}{g:02x}{b:02x}"

    def make_row_style(schema="mr"):
        """
        schema = two letters:
          - first = base color category
          - second = darkening category
        example: "mr" = model color, darken by run_mode
        """
        color_key = schema[0]
        shade_key = schema[1]

        col_map = {"m": "model", "r": "mode", "d": "detail"}

        def row_style(row):
            base_color = "#ffffff"
            if col_map[color_key] in row:
                val = row[col_map[color_key]]
                base_color = BASE_COLORS[color_key].get(val, base_color)

            factor = 1.0
            if col_map[shade_key] in row:
                val = row[col_map[shade_key]]
                factor = DARKEN_FACTORS[shade_key].get(val, 1.0)

            final_color = darken(base_color, factor)
            return [f"background-color: {final_color}; color: black"] * len(row)

        return row_style

    def highlight_top_n(s, n=3):
        top_indices = s.nlargest(n).index
        styles = ['' for _ in s.index]
        for rank, idx in enumerate(top_indices, start=1):
            if rank == 1:
                styles[s.index.get_loc(idx)] = 'border: 2px solid red; font-weight: bold;'
            elif rank == 2:
                styles[s.index.get_loc(idx)] = 'border: 2px dashed red; font-weight: bold;'
            elif rank == 3:
                styles[s.index.get_loc(idx)] = 'border: 2px dotted red; font-weight: bold;'
        return styles

    def style_df(df, table_type):
        styler = df.style.hide(axis='index', level=0)

        # Common formatting and styling
        styler = (
            styler
                .format("{:.2f}", subset=df.select_dtypes(include=["float"]).columns)
                .set_table_styles([{"selector": "th", "props": [("background-color", "#f0f0f0")]}])
        )

        # --- widen only the "detail" column ---
        if "detail" in df.columns:
            i = df.columns.get_loc("detail")
            min_w = "100px"

            styler = styler.set_table_styles(
                [
                    {"selector": f"th.col_heading.level0.col{i}",
                     "props": [("min-width", min_w)]},
                    {"selector": f"td.col{i}",
                     "props": [("min-width", min_w)]},
                ],
                overwrite=False
            )


        # --- NEW: colour rows by model/mode ---
        if "model" in df.columns and "detail" in df.columns:
            styler = styler.apply(make_row_style(schema=color_schema), axis=1)

        styler = styler.apply(
            highlight_top_n,
            subset=["accuracy"],
            n=3
        )

        # Apply table-type-specific styles
        if table_type == "keywise":
            styler = (
                styler
                    .map(highlight_scores, subset=[col for col in ["precision", "recall", "f1_score", "accuracy"] if
                                                   col in df.columns])
                    .map(highlight_booleans,
                         subset=[col for col in ["rating", "count_consistent"] if col in df.columns])
            )
        if table_type in ["overall", "invariants"]:
            styler = (
                styler
                    .map(highlight_scores_overall,
                         subset=[col for col in ["precision", "recall", "f1_score", "accuracy", "rating_accuracy"]
                                 if col in df.columns])
                    .map(highlight_count_issues, subset=["count_issues"] if "count_issues" in df.columns else [])
            )
        styler = styler.apply(style_summary_rows, axis=None)
        styler = styler.hide(axis="columns", subset=["summary"])

        percent_cols = ["precision", "recall", "f1_score", "accuracy", "rating_accuracy", "rating", "count_consistent", "count_issues"]
        cols_to_format = [col for col in percent_cols if col in df.columns]

        styler = styler.format("{:.1%}", subset=cols_to_format)

        styler = styler.set_properties(
            subset=["model"],
            **{"min-width": "40px"}
        )
        return styler

    if use_itables and HAS_ITABLES:
        from itables import options as itbl_options
        itbl_options.allow_html = True
        show(style_df(df, table_type))
    else:
        display(style_df(df, table_type))


def show_multiple_models(test_set="300", comparison_detail="short", run_mode="func", models="gpt-4o",
                         table_type="keywise", key_filter=None, sort_order="drm", color_schema="mrd",
                         summary="no_summary", use_itables=False):
    list_params = {
        "comparison_detail": isinstance(comparison_detail, list),
        "run_mode": isinstance(run_mode, list),
        "model": isinstance(models, list),
    }

    # only one list allowed
    if sum(list_params.values()) > 1:
        raise ValueError(
            f"Only one of comparison_detail, run_mode, or models can be a list. Got: {list_params}"
        )

    # normalize everything to lists
    if isinstance(comparison_detail, list):
        loop_param, loop_values = "detail", comparison_detail
    elif isinstance(run_mode, list):
        loop_param, loop_values = "mode", run_mode
    elif isinstance(models, list):
        loop_param, loop_values = "model", models
    else:
        loop_param, loop_values = "model", [models]  # default: loop over models

    all_dfs = []

    for value in loop_values:
        # pick correct values depending on loop dimension
        detail_val = value if loop_param == "detail" else comparison_detail
        run_val = value if loop_param == "mode" else run_mode
        model_val = value if loop_param == "model" else models

        # get CSVs and convert
        cats, roots, key_filter, sort_order = get_filtered_csv_list(
            test_set, detail_val, run_val, model_val,
            table_type, key_filter, sort_order, summary, use_itables
        )
        df = csv_to_df(cats, roots, table_type, key_filter, sort_order, summary)

        # tag which param we varied
        cols = [loop_param] + [c for c in df.columns if c != loop_param]
        df = df[cols]
        all_dfs.append(df)

    all_dfs = pd.concat(all_dfs, ignore_index=True)
    show_df(all_dfs, summary, table_type, color_schema, use_itables)

