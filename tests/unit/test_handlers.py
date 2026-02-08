import pytest
from datetime import date

from allocation.adapters import repository
from allocation.domain import model
from allocation.service_layer import handlers, unit_of_work
from allocation.service_layer import messagebus
from allocation.domain import events


bus = messagebus.MessageBus()

class FakeRepository(repository.AbstractRepository):
    def __init__(self, products):
        super().__init__()
        self._products = set(products)
    
    def _add(self, product):
        self._products.add(product)

    def _get(self, sku):
        return next((p for p in self._products if p.sku == sku), None)
    
    def _get_by_batchref(self, batchref):
        return next((
            p for p in self._products for b in p.batches
            if b.reference == batchref
        ), None)

class FakeUnitOfWork(unit_of_work.AbstractUnitOfWork):
    def __init__(self):
        self.products = FakeRepository([])
        self.committed = False
    
    def commit(self):
        self.committed = True
    
    def _commit(self):
        self.committed = True

    def rollback(self):
        pass

class FakeSession:
    committed = False

    def commit(self):
        self.committed = True

class FakeUnitOfWorkWithFakeMessageBus(FakeUnitOfWork):
    def __init__(self):
        # создаем объект product
        super().__init__()
        self.events_published = []  # тип: List[events.Event]

    def publish_events(self):
        '''собираем события после обработчика'''
        for product in self.products.seen:
            while product.events:
                self.events_published.append(product.events.pop(0))


class TestAddBatch:
    def test_for_new_product(self):
        uow = FakeUnitOfWorkWithFakeMessageBus()
        bus.handle(events.BatchCreated("b1", "CRUNCHY-ARMCHAIR", 100, None),uow)
        assert uow.products.get("CRUNCHY-ARMCHAIR") is not None
        assert uow.committed


class TestAllocate:
    def test_returns_allocation(self):
        uow = FakeUnitOfWorkWithFakeMessageBus()
        # создаем партию
        bus.handle(
            events.BatchCreated("batch1", "COMPLICATED-LAMP", 100, None),
            uow
        )
        [batch1] = uow.products.get(sku="COMPLICATED-LAMP").batches

        assert batch1.reference == "batch1"
        
        # размещаем заказ
        bus.handle(
            events.AllocationRequired("o1", "COMPLICATED-LAMP", 10),
            uow
        )
        
        [batch1] = uow.products.get(sku="COMPLICATED-LAMP").batches
        # та самая партия
        assert batch1.reference == "batch1"
        # и тот самый товар размещен в ней
        assert batch1.available_allocations.pop().orderid=="o1"
        # события которые произошли
        [allocation_event] = uow.events_published
        assert isinstance(allocation_event, events.AllocationRequired)


class TestChangeBatchQuantity:
    '''тест для обработчика события change_batch_quantity'''
    def test_changes_available_quantity(self):
        uow = FakeUnitOfWorkWithFakeMessageBus()
        
        bus.handle(events.BatchCreated("batch1",
                                              "ADORABLE-SETTEE",
                                              100), uow)
        [batch] = uow.products.get(sku="ADORABLE-SETTEE").batches
        assert batch.available_quantity == 100

        bus.handle(events.BatchQuantityChanged("batch1", 50), uow)
        
        assert batch.available_quantity == 50

    def test_reallocate_if_necessary(self):
        uow = FakeUnitOfWorkWithFakeMessageBus()
        event_history = [
            events.BatchCreated("batch1", "INDIFFERENT-TABLE", 50, None),
            events.BatchCreated("batch2", "INDIFFERENT-TABLE", 50, date.today()),
            events.AllocationRequired("order1", "INDIFFERENT-TABLE", 20),
            events.AllocationRequired("order2", "INDIFFERENT-TABLE", 20)
        ]
        for e in event_history:
            bus.handle(e, uow)
        [batch1, batch2] = uow.products.get(
            sku = "INDIFFERENT-TABLE").batches
        
        assert batch1.reference == "batch1"
        assert batch2.reference == "batch2"
        assert batch1.available_quantity == 10
        assert batch2.available_quantity == 50


class TestChangeBatchQuantity:
    '''тест для обработчика события change_batch_quantity'''
    def test_changes_available_quantity(self):
        uow = FakeUnitOfWorkWithFakeMessageBus()
        bus.handle(events.BatchCreated("batch1", "ADORABLE-SETTEE", 100), uow)
        [batch] = uow.products.get(sku="ADORABLE-SETTEE").batches
        assert batch.available_quantity == 100

        bus.handle(events.BatchQuantityChanged("batch1",
                                                      50),uow)
        
        assert batch.available_quantity == 50

    def test_reallocate_if_necessary(self):
        uow = FakeUnitOfWorkWithFakeMessageBus()
        event_history = [
            events.BatchCreated("batch1", "INDIFFERENT-TABLE", 50, None),
            events.BatchCreated("batch2", "INDIFFERENT-TABLE", 50, date.today()),
            events.AllocationRequired("order1", "INDIFFERENT-TABLE", 20),
            events.AllocationRequired("order2", "INDIFFERENT-TABLE", 20)
        ]
        for e in event_history:
            bus.handle(e, uow)

        [batch1, batch2] = uow.products.get(
            sku = "INDIFFERENT-TABLE").batches
            
        assert batch1.available_quantity == 10
        assert batch2.available_quantity == 50

        bus.handle(events.BatchQuantityChanged("batch1", 25), uow)
        # размещение заказа  order1 и order2 будет отменено, и у нас будет 25 - 20
        assert batch1.available_quantity == 5
        # и 20 будет повторно размещено в следующей партии
        assert batch2.available_quantity == 30
