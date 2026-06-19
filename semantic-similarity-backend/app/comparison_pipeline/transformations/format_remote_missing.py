def format_remoteMissing(missing_srcs, detail, key):
    """Format the remote-missing summary depending on `detail` (return shape varies by level)."""
    if detail == "short":
        return len(missing_srcs)
    elif detail == "moderate" or detail == "swagger":
        return {
            "count": len(missing_srcs),
            "sources": missing_srcs
        }

    elif detail == "detailed":
        return {
            "count": len(missing_srcs),
            "sources": missing_srcs,
            "summary": f"All these sources do not contain the key {key}."
        }

    elif detail == "in_depth":
        return {
                "count": len(missing_srcs),
                "sources": [
                    {
                        "source": src,
                        "explanation": f"The source {src} does not contain the key {key}."
                    }
                    for src in missing_srcs
                ],
                "summary": f"All these sources do not contain the key {key}."
        }

    else:
        return {
            "count": len(missing_srcs),
            "sources": missing_srcs
        }