from app.model.Entity import Entity
from enum import Enum
import numbers
from app.utils.create_anchor import create_anchor


class DataType(Enum):
    SIMPLE = 'simple'
    LIST = 'list'
    DICT = 'dict'


class MatchedKey:
    """
    Represents one matched key across sources for a single base entity.

    A MatchedKey groups:
    - the base entity (from the base source),
    - all entities from secondary sources matched to the base key,
    - inferred data types observed across matches,
    - sources where the base key was missing (remote-missing).
    """
    def __init__(self, base_entity):
        self.base_entity = base_entity
        self.base_type = MatchedKey.infer_data_type(base_entity.value)
        self.matched_entities = []
        self.matched_types = set()
        self.remote_missing_sources = []

    @staticmethod
    def infer_data_type(value) -> DataType:
        """
        Infer a coarse data type category from a Python value.

        Parameters:
        value (Any): Value to classify.

        Returns:
        DataType: SIMPLE, LIST, or DICT.
        """
        if isinstance(value, numbers.Number):
            return DataType.SIMPLE
        elif isinstance(value, str):
            return DataType.SIMPLE
        elif isinstance(value, list):
            # For the base entity, we assume list content doesn't change its type.
            return DataType.LIST
        elif isinstance(value, dict):
            return DataType.DICT
        else:
            return DataType.SIMPLE

    def add_match(self, entity: Entity) -> None:
        """Add a matched entity from a secondary source and record its inferred type."""
        self.matched_entities.append(entity)
        self.matched_types.add(MatchedKey.infer_data_type(entity.value))

    def add_remote_missing(self, source: str):
        """Record that this key is missing in a given remote source."""
        self.remote_missing_sources.append(create_anchor(source))

    def __repr__(self):
        return (f"MatchedKeys(base_entity={self.base_entity}, "
                f"matched_entities={self.matched_entities}, "
                f"base_type={self.base_type})")
