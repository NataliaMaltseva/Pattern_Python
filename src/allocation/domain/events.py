import abc
from dataclasses import dataclass

class AbstractEvent(abc.ABC):
    pass

@dataclass
class OutOfStock:
    sku: str
