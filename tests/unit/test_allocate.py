import pytest
from datetime import date, timedelta

from allocation.domain.orderLine import OrderLine
from allocation.domain.Batch import Batch
from allocation.domain.model import allocate, OutOfStock


today = date.today()
tomorrow = today + timedelta(days=1)
later = tomorrow + timedelta(days=10)

# тесты предметной области
def test_prefers_current_stock_batches_to_shipments():
    '''тестируем службу предметной области'''
    in_stock_batch = Batch(ref="in-stock-batch", sku="Retro-clock", qnt=100, eta=None)
    shipment_batch = Batch(ref="shipment-batch", sku="Retro-clock", qnt=100, eta=tomorrow)

    line = OrderLine(orderId="oref", sku="Retro-clock", qnt = 10)

    allocate(line, [in_stock_batch, shipment_batch])
    assert in_stock_batch.available_quantity == 90
    assert shipment_batch.available_quantity == 100

def test_prefers_earlier_batches():
    '''тестирование размещения заказов из партий с разными сроками поставки'''
    earliest = Batch(ref="speedy-batch", sku = "MINIMALIST-SPOON", qnt = 100, eta=today)
    medium = Batch(ref="normal-batch", sku = "MINIMALIST-SPOON", qnt = 100, eta=tomorrow)
    latest = Batch(ref="slow-batch", sku = "MINIMALIST-SPOON", qnt = 100, eta=later)

    line = OrderLine(orderId="order1", sku="MINIMALIST-SPOON",qnt = 10)

    allocate(line,[medium, earliest, latest])

    assert earliest.available_quantity == 90
    assert medium.available_quantity == 100
    assert latest.available_quantity == 100

def test_returns_allocated_batch_ref():
    in_stock_batch = Batch(ref="in-stock-batch_ref", sku="HIGHBROW-POSTER", qnt=100, eta=None)
    shipment_batch = Batch(ref="shipment-batch", sku="HIGHBROW-POSTER", qnt=100, eta=tomorrow)

    line = OrderLine(orderId="oref", sku="HIGHBROW-POSTER",qnt=10)
    allocation = allocate(line, [in_stock_batch,shipment_batch])

    assert allocation == in_stock_batch.reference

def test_raises_out_of_stock_exception_if_cannot_allocate():
    '''товар отсутствует на складе'''
    batch = Batch(ref="batch1", sku="SMALL-FORK", qnt=10, eta=today)
    allocate(OrderLine(orderId='order1', sku="SMALL-FORK", qnt = 10), batches=[batch])

    with pytest.raises(OutOfStock, match = "SMALL-FORK"):
        allocate(OrderLine(orderId = "order_2", sku="SMALL-FORK", qnt=1), batches=[batch])

def test_allocating_to_a_batch_reduces_available_quantity():
    batch = Batch(ref="batch1", sku="SMALL-TABLE", qty=20, eta = date.today())
    line = OrderLine(orderid = "order-ref", sku="SMALL-TABLE", qty =2)

    batch.allocate(line)
    assert batch.available_quantity == 18

