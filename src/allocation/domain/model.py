from allocation.domain.orderLine import OrderLine
from allocation.domain.Batch import Batch

class OutOfStock(Exception):
    pass

# служба предметной области
def allocate(line: OrderLine, batches: list[Batch]) -> str:
    '''размещение заказа'''
    try:
        batch = next(b for b in sorted(batches) if b.can_allocate(line))
        batch.allocate(line)
        return batch.reference
    except StopIteration:
        raise OutOfStock(f"Out of stock for sku {line.sku}")

def deallocate(line: OrderLine, batches: list[Batch]) -> str:
    '''удаляем заказ из партии'''
    try:
        batch = next(b for b in sorted(batches) if line in b.available_allocations)
        batch.deallocate(line)
        return batch.reference
    except StopIteration:
        raise OutOfStock(f"Out of stock in orders {line.sku}")