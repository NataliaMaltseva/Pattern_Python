from datetime import date
from allocation.domain import model
from allocation.domain.Batch import Batch
from allocation.domain.orderLine import OrderLine


def make_batch_and_line(sku: str, batch_qnt: int, line_qnt: int) -> tuple:
    return (
        Batch(ref = "batch-001", sku=sku, qnt=batch_qnt, eta = date.today()),
        OrderLine(orderId='order-ref', sku=sku, qnt = line_qnt)
    )

def test_allocation_to_a_batch_reduces_the_avalaible_quantity():
    '''тест на то что уменьшится количество товара в партии при его заказе'''
    batch, line = make_batch_and_line(sku="Small-Table", batch_qnt=20, line_qnt=2)

    batch.allocate(line)
    assert batch.available_quantity == 18

def test_can_allocate_if_available_greater_than_required():
    batch, line = make_batch_and_line(sku="Small-Table", batch_qnt=20, line_qnt=18)

    batch.allocate(line=line)
    assert batch.available_quantity == 2

def test_cannot_allocate_if_available_smaller_than_required():
    batch, line = make_batch_and_line(sku="Small-Table", batch_qnt=20, line_qnt=21)

    batch.allocate(line=line)
    assert batch.available_quantity == 20

def test_can_allocate_if_available_equal_to_required():
    batch, line = make_batch_and_line(sku="Small-Table", batch_qnt=20, line_qnt=20)

    batch.allocate(line=line)
    assert batch.available_quantity == 0

def test_cannot_allocate_if_sku_is_different():
    batch_1 = Batch(ref = "batch-001", sku = "UNCOMFORTABLE-CHAIR", qnt=100, eta = date.today())
    different_sku_line = OrderLine(orderId='order-ref', sku = "EXPENSIVE-TOASTER", qnt = 10)
    
    assert batch_1.can_allocate(different_sku_line) is False

def test_can_only_deallocate_allocated_lines():
    batch, unallocated_line = make_batch_and_line(sku="DECORATIVE-TRINKET", 
                                                  batch_qnt=20, line_qnt=2)
    batch.deallocate(unallocated_line)
    assert batch.available_quantity == 20

def test_allocation_is_indempotent():
    batch, line = make_batch_and_line(sku="ANGULAR-DESK", batch_qnt=20, line_qnt=2)
    batch.allocate(line)
    batch.allocate(line)

    assert batch.available_quantity == 18
