import { useMemo } from 'react';

/**
 * For every JSON object in `jsonFiles`, keep **only** the top‑level keys
 * whose names start with `query` (case‑insensitive).
 * If `query` is empty the original data are returned untouched.
 *
 * The original parent object is always preserved (it can end up empty).
 *
 * @param {object[]} jsonFiles
 * @param {string}   query
 */
export default function useJsonFilter(jsonFiles, query) {
  const prefix = query.trim().toLowerCase();

  return useMemo(() => {
    if (!prefix) return jsonFiles;

    return jsonFiles.map((file) => {
  if (file === null || typeof file !== 'object' || Array.isArray(file)) {
    return file;
  }

  const inner = file.data;
  if (inner === null || typeof inner !== 'object' || Array.isArray(inner)) {
    return file;
  }

  const filteredData = {};
  for (const [key, value] of Object.entries(inner)) {
    if (key.toLowerCase().startsWith(prefix)) {
      filteredData[key] = value;
    }
  }

  return {
    ...file,
    data: filteredData,
  };
    });
  }, [jsonFiles, prefix]);
}