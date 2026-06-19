# Re-run the evaluation with the reuploaded files
import json
from sklearn.metrics import precision_recall_fscore_support, accuracy_score
import re
import pandas as pd
from collections import defaultdict
import math


def pairs_to_dict(obj):
    if isinstance(obj, list):
        if obj and all(isinstance(x, (list, tuple)) and len(x) == 2 and isinstance(x[0], str) for x in obj):
            return {k: pairs_to_dict(v) for k, v in obj}
        return [pairs_to_dict(x) for x in obj]
    return obj


def pairs_to_dict2(obj):
    """Rekursiv Listen von (key, value)-Pairs in Dicts umwandeln.
       Normale Listen (z.B. 'sources') bleiben Listen."""
    if isinstance(obj, list):
        if obj and all(isinstance(x, (list, tuple)) and len(x) == 2 for x in obj):
            return {k: pairs_to_dict(v) for k, v in obj}
        return [pairs_to_dict(x) for x in obj]
    elif isinstance(obj, tuple) and len(obj) == 2:
        k, v = obj
        return {k: pairs_to_dict(v)}
    else:
        return obj


def find_all_analyses(obj):
    """Findet rekursiv ALLE 'analysis'-Blöcke (als Dicts) in obj."""
    out = []
    if isinstance(obj, dict):
        if "analysis" in obj and isinstance(obj["analysis"], (dict, list)):
            out.append(obj["analysis"])
        for v in obj.values():
            out.extend(find_all_analyses(v))
    elif isinstance(obj, list):
        if obj and all(isinstance(x, (list, tuple)) and len(x) == 2 for x in obj):
            out.extend(find_all_analyses({k: v for k, v in obj}))
        else:
            for el in obj:
                out.extend(find_all_analyses(el))
    elif isinstance(obj, tuple) and len(obj) == 2:
        k, v = obj
        out.extend(find_all_analyses({k: v}))
    return out


def extract_labels_flexible(gt_analysis, pred_analysis, key_name=""):
    def extract_source_mapping(analysis_block):
        label_map = {}
        source_available = False
        for label in ["matched", "semiMatched", "mismatched"]:
            block = analysis_block.get(label, {})
            if isinstance(block, dict):
                sources = block.get("sources", [])
            else:
                sources = []

            if sources:
                source_available = True
                for src in sources:
                    if isinstance(src, str):
                        href_match = re.search(r'href="([^"]+)"', src)
                    elif isinstance(src, dict) and "source" in src:
                        href_match = re.search(r'href="([^"]+)"', src["source"])
                    elif isinstance(src, dict) and "anchor" in src:
                        href_match = re.search(r'href="([^"]+)"', src["anchor"])
                    else:
                        href_match = None

                    if href_match:
                        url = href_match.group(1).strip().lower()
                        label_map[url] = label
        return label_map if source_available else None

    gt_maps = []
    for gt in gt_analysis:
        gt_maps.append(extract_source_mapping(gt))
    pred_map = extract_source_mapping(pred_analysis)
    y_true, y_pred = [], []

    if None not in gt_maps and pred_map is not None:
        missing_sources = []
        seen = set()
        for gt_map in gt_maps:
            for src in gt_map:
                y_true.append(gt_map[src])
                if src not in seen:  # only handle once
                    seen.add(src)
                    if src in pred_map:
                        y_pred.append(pred_map[src])
                    else:
                        missing_sources.append(src)

        if missing_sources:
            print(f"⚠️  Missing sources in prediction for key '{key_name}':")
            for src in missing_sources:
                print(f" - {src}")
    else:
        # Fallback to counts if no sources are available
        for gt in gt_analysis:
            for label in ["matched", "semiMatched", "mismatched"]:
                y_true += [label] * int(gt.get(label, {}).get("count", 0))
        for label in ["matched", "semiMatched", "mismatched"]:
            val = pred_analysis.get(label, 0)
            if isinstance(val, dict):
                val = val.get("count", 0)
            y_pred += [label] * int(val)

    return y_true, y_pred


def extract_labels_from_counts(analysis):
    labels = []
    for label in ["matched", "semiMatched", "mismatched"]:
        labels += [label] * int(analysis.get(label, 0))
    return labels


def evaluate_entry(gt_analysis, pred_analysis, key_name, index=None):

    gt_labels, pred_labels = extract_labels_flexible(gt_analysis, pred_analysis, key_name)

    total_gt = int(len(gt_labels) / len(gt_analysis))
    total_pred = len(pred_labels)
    consistent = (total_gt == total_pred)

    rating_equal = None
    local_rating_total = 0
    local_rating_hits = 0

    precision = recall = f1 = accuracy = 0

    if pred_analysis.get("rating"):
        local_rating_total += 1

    if consistent:
        offset = 0
        accuracies = []
        for i in range(len(gt_analysis)):
            gt_slice = gt_labels[offset:offset + total_gt]
            offset += total_gt
            acc = accuracy_score(gt_slice, pred_labels)
            accuracies.append(acc)

        accuracy = max(accuracies)
        best_indices = [i for i, acc in enumerate(accuracies) if math.isclose(acc, accuracy, rel_tol=1e-9)]

        best_index = 0
        for i in best_indices:
            rating_equal = gt_analysis[i]["rating"] == pred_analysis.get("rating", "No rating key in response")
            if rating_equal:
                local_rating_hits += 1
                best_index = i
                break
        start_index = best_index*total_gt
        gt_labels_best = gt_labels[start_index:start_index + total_gt]
        labels_in_data = sorted(set(gt_labels_best + pred_labels))
        precision, recall, f1, _ = precision_recall_fscore_support(
            gt_labels_best, pred_labels,
            labels=labels_in_data,
            average="macro", zero_division=0
        )
    else:
        rating_equal = gt_analysis[0]["rating"] == pred_analysis.get("rating", "No rating key in response")
        if rating_equal:
            local_rating_hits += 1
        gt_labels_best = gt_labels[0:total_gt]

    result = {
        "key": f"{key_name}[{index}]" if index is not None else key_name,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1_score": round(f1, 3),
        "accuracy": round(accuracy, 3),
        "total_labels": total_pred,
        "rating": rating_equal,
        "count_consistent": consistent
    }

    return result, gt_labels_best, pred_labels, local_rating_hits, local_rating_total, consistent


def evaluate_detailed(ground_truth, prediction, metrics):
    results = []
    all_y_true, all_y_pred = [], []
    hard_y_true, hard_y_pred = [], []
    rating_hits, rating_total = 0, 0
    hard_rating_hits, hard_rating_total = 0, 0
    count_issues, count_issues_special = 0, 0
    hard_count = 0

    grouped = defaultdict(list)
    for item in ground_truth:
        if isinstance(item, (tuple, list)) and len(item) == 2:
            k, v = item
            grouped[k].append(v)

    for key, values in grouped.items():
        analyses = []
        for v in values:
            norm = pairs_to_dict(v)  # erst normalisieren
            analyses.extend(find_all_analyses(norm))

        analyses = [
            a for a in analyses
            if any(
                a.get(lbl, {}).get("count", 0) > 0
                for lbl in ["matched", "semiMatched", "mismatched"]
            )
        ]
        if not analyses:
            continue

        pred_val = prediction.get(key, {})
        if len(analyses) > len(values):
            mod = int(len(analyses) / len(values))
            for i in range(mod):
                index = i % mod
                pred_item = pred_val[index] if index < len(pred_val) else {}
                gt_analysis = [analyses[j] for j in range(i, len(analyses), mod)]
                pred_analysis = pred_item.get("analysis", {})
                result, gt_labels, pred_labels, hits, total, consistent = evaluate_entry(
                    gt_analysis, pred_analysis, key, index=i
                )

                results.append(result)
                rating_hits += hits
                rating_total += total
                if not consistent:
                    count_issues += 1
                    if key in ["genre", "actor", "description", "director", "author", "duration", "creator"]:
                        count_issues_special += 1
                else:
                    if key in ["genre", "actor", "description", "director", "author", "duration", "creator"]:
                        hard_y_true += gt_labels
                        hard_y_pred += pred_labels
                        hard_rating_hits += hits
                        hard_rating_total += total
                        hard_count += 1
                    all_y_true += gt_labels
                    all_y_pred += pred_labels

        else:
            gt_analysis = analyses
            if not isinstance(pred_val, dict):
                pred_analysis = pred_val[0].get("analysis", {})
            else:
                pred_analysis = pred_val.get("analysis", {})
            result, gt_labels, pred_labels, hits, total, consistent = evaluate_entry(
                gt_analysis, pred_analysis, key
            )

            results.append(result)
            rating_hits += hits
            rating_total += total
            if not consistent:
                count_issues += 1
                if key in ["genre", "actor", "description", "director", "author", "duration", "creator"]:
                    count_issues_special += 1
            else:
                if key in ["genre", "actor", "description", "director", "author", "duration", "creator"]:
                    hard_y_true += gt_labels
                    hard_y_pred += pred_labels
                    hard_rating_hits += hits
                    hard_rating_total += total
                    hard_count += 1
                all_y_true += gt_labels
                all_y_pred += pred_labels
    labels_in_data_all = sorted(set(all_y_true + all_y_pred))
    overall_precision, overall_recall, overall_f1, _ = precision_recall_fscore_support(
        all_y_true, all_y_pred, labels=labels_in_data_all, average="macro", zero_division=0
    )
    overall_accuracy = accuracy_score(all_y_true, all_y_pred)

    overall = {
        "precision": round(overall_precision, 3),
        "recall": round(overall_recall, 3),
        "f1_score": round(overall_f1, 3),
        "accuracy": round(overall_accuracy, 3),
        "total_labels": len(all_y_true),
        "rating_accuracy": round(rating_hits / rating_total, 3) if rating_total > 0 else "N/A",
        "count_issues": round(count_issues / rating_total, 3) if rating_total > 0 else "N/A",
        "input": metrics["input_tokens"],
        "output": metrics["output_tokens"],
        "reasoning": metrics.get("reasoning_tokens", 0),
        "cost ($)": metrics["cost_dollars"],
        "time (s)": metrics["chatgpt_time"]
    }

    labels_in_data_hard = sorted(set(hard_y_true + hard_y_pred))

    hard_precision, hard_recall, hard_f1, _ = precision_recall_fscore_support(
        hard_y_true, hard_y_pred, labels=labels_in_data_hard, average="macro", zero_division=0
    )
    hard_accuracy = accuracy_score(hard_y_true, hard_y_pred)

    special = {
        "precision": round(hard_precision, 3),
        "recall": round(hard_recall, 3),
        "f1_score": round(hard_f1, 3),
        "accuracy": round(hard_accuracy, 3),
        "total_labels": len(hard_y_true),
        "rating_accuracy": round(hard_rating_hits / hard_rating_total, 3) if hard_rating_total > 0 else "N/A",
        "count_issues": round(count_issues_special / hard_rating_total, 3) if hard_rating_total > 0 else "N/A",
        "input": metrics["input_tokens"],
        "output": metrics["output_tokens"],
        "reasoning": metrics.get("reasoning_tokens", 0),
        "cost ($)": metrics["cost_dollars"],
        "time (s)": metrics["chatgpt_time"]
    }

    return results, overall, special


# Used for testing
def run_and_print(ground_truth, prediction, metrics):
    detailed_results, overall_metrics, special = evaluate_detailed(ground_truth, prediction, metrics)

    df = pd.DataFrame(detailed_results)
    df2 = pd.DataFrame([overall_metrics])
    df3 = pd.DataFrame([special])

    # Schöne tabellarische Ausgabe im Terminal
    print(df.to_string(index=False))
    print(df2.to_string(index=False))
    print(df3.to_string(index=False))

# Test Data
#with open("D:/Master_Semantic_Similarity/01608505_saria-julian_24w/evaluation/data/300/ground_truth_moderate.json", encoding="utf-8") as f:
#    ground_truth = json.load(f)

#with open("D:/Master_Semantic_Similarity/01608505_saria-julian_24w/evaluation/evaluation_set/Deadpool 2/semantic_comparisons/Deadpool_2_moderate_func_gpt-4o_2.json", encoding="utf-8") as f:
#    ground_truth = json.load(f)["transformed"]
#with open("D:/Master_Semantic_Similarity/01608505_saria-julian_24w/evaluation/data/300/300_short_func_gpt-4o_1.json", encoding="utf-8") as f:
#    prediction = json.load(f)["transformed"]

#with open("D:/Master_Semantic_Similarity/01608505_saria-julian_24w/evaluation/evaluation_set/Deadpool 2/semantic_comparisons/Deadpool_2_moderate_func_gpt-4o_10.json", encoding="utf-8") as f:
#    prediction = json.load(f)["transformed"]

#with open("D:/Master_Semantic_Similarity/01608505_saria-julian_24w/evaluation/data/300/300_moderate_func_gpt-4o_6.json", encoding="utf-8") as f:
#    prediction_2 = json.load(f)["transformed"]

#with open("D:/Master_Semantic_Similarity/01608505_saria-julian_24w/evaluation/data/300/300_moderate_func_gpt-4o_7.json", encoding="utf-8") as f:
#    prediction_3 = json.load(f)["transformed"]

#with open("D:/Master_Semantic_Similarity/01608505_saria-julian_24w/evaluation/data/300/300_in_depth_func_gpt-4o_2.json", encoding="utf-8") as f:
#    prediction_3 = json.load(f)["transformed"]

#run_and_print(ground_truth, prediction)
#run_and_print(ground_truth, prediction_2)
#run_and_print(ground_truth, prediction_3)

