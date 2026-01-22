from model.orderLine import OrderLine
from model.Batch import Batch

# служба предметной области
def allocate(line: OrderLine, batches: list[Batch]) -> str:
    batch = next(b for b in sorted(batches) if b.can_allocate(line))

    batch.allocate(line)

    return batch.reference