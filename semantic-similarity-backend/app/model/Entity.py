import numbers
from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass(frozen=True)
class Entity:
    """
    Normalized key/value item originating from a specific source.
    """
    source: str
    key: str
    normalized_key: str = field(compare=False, hash=False)
    value: Any = field(compare=False, hash=False)

    def to_block(self, id_: int) -> Dict[str, Any]:
        """Return a structured block ready to be dumped as JSON."""
        return {
            "source_id": id_,
            "source": self.source,
            "value": self.value,
        }

    def to_string(self) -> str:
        """Human-readable representation used for prompting."""
        if isinstance(self.value, str):
            body = f"String: '{self.value}'"
        elif isinstance(self.value, list):
            list_content = ", ".join(map(str, self.value))
            body = f"List: [{list_content}]"
        elif isinstance(self.value, dict):
            dict_items = ", ".join(f"{k}: {v}" for k, v in self.value.items())
            body = f"Dict: {{{dict_items}}}"
        elif isinstance(self.value, numbers.Number):
            body = f"Number: {self.value}"
        else:
            body = f"Value: '{self.value}'"
        #return f"{body}"
        return f"{body} (Source: {self.source})"#