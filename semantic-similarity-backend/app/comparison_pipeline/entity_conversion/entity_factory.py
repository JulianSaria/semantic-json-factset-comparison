from typing import List, Dict, Any
from app.model.Entity import Entity
from app.comparison_pipeline.entity_conversion.normalizer import Normalizer


class EntityFactory:
    """
    Factory for converting raw JSON key/value pairs into `Entity` objects.
    """

    def __init__(self, normalizer: Normalizer):
        self.normalizer = normalizer

    def from_json(self, data: Dict[str, Any], source: str, filter) -> List[Entity]:
        """
        Convert a JSON object into a list of `Entity` objects.

        Parameters:
        data (dict): Input JSON object (key/value pairs).
        source (str): Source identifier (e.g., URL or source name) to store on each Entity.
        key_filter (str): "*" to include all keys, or a single key name to include only that key.

        Returns:
        list[Entity]: Converted entities. If no key matches `key_filter`, returns a placeholder
        entity to avoid downstream stages operating on an empty list.
        """
        lemma = self.normalizer.lemma
        entities = [
            Entity(source, key, lemma(key), value)
            for key, value in data.items()
            if filter == "*" or key.lower() == filter.lower()
        ]

        if not entities:  # nothing matched → make dummy for pipeline stability
            entities = [
                Entity(
                    source,
                    "dummy_no_key_placeholder",  # key
                    "dummy_no_key_placeholder",  # lemma
                    "dummy value"
                )
            ]

        return entities
