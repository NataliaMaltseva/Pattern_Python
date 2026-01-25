from src.allocation.domain.orderLine import OrderLine
from src.allocation.domain.Batch import Batch

class OutOfStock(Exception):
    pass

    def allocate(line: OrderLine, batches: list[Batch]) -> str:
        try:
            batch = next()
        except StopIteration:
            raise OutOfStock(f"Артикула {line.orderId} нет в наличии")
