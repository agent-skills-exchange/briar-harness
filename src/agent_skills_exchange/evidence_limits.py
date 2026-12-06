"""Explicit acquisition/selection bounds, not a universal host or spending policy."""
from dataclasses import dataclass


@dataclass(frozen=True)
class EvidenceLimits:
    metadata_bytes: int
    source_bytes: int
    batch_bytes: int
    max_sources: int
    max_fields: int
    output_bytes: int

    def validate(self):
        if any(type(value) is not int or value <= 0 for value in self.__dict__.values()):
            raise ValueError('all evidence limits must be explicit positive integers')
