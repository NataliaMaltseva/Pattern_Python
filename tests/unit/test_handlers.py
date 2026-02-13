import pytest
from datetime import date

from typing import DefaultDict

from allocation.adapters import repository
from allocation.domain import model
from allocation.service_layer import handlers, unit_of_work
from allocation.service_layer import messagebus
from allocation.domain import events, commands
from allocation import views, bootstrap
from allocation.adapters import notifications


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

class FakeNotifications(notifications.AbstractNotifications):
    def __init__(self):
        self.sent = DefaultDict(list)
    
    def send(self, destination, message):
        self.sent[destination].append(message)

class TestAddBatch:
    def test_for_new_product(self):
        uow = FakeUnitOfWork()
        messagebus.handle(events.BatchCreated("b1", 
                                              "CRUNCHY-ARMCHAIR", 
                                              100,
                                              None),
                                              uow)
        assert uow.products.get("CRUNCHY-ARMCHAIR") is not None
        assert uow.committed

class TestAllocate:
    def test_returns_allocation(self):
        uow = FakeUnitOfWork()
        messagebus.handle(
            events.BatchCreated("batch1", "COMPLICATED-LAMP", 100, None),
            uow
        )

        result = messagebus.handle(
            events.AllocationRequired("o1", "COMPLICATED-LAMP", 10),
            uow
        )
        assert result==["batch1"]


class TestChangeBatchQuantity:
    '''тест для обработчика события change_batch_quantity'''
    def test_changes_available_quantity(self):
        uow = FakeUnitOfWork()
        messagebus.handle(events.BatchCreated("batch1",
                                              "ADORABLE-SETTEE",
                                              100), uow)
        [batch] = uow.products.get(sku="ADORABLE-SETTEE").batches
        assert batch.available_quantity == 100

        messagebus.handle(events.BatchQuantityChanged("batch1",
                                                      50),uow)
        
        assert batch.available_quantity == 50

    def test_reallocate_if_necessary(self):
        uow = FakeUnitOfWork()
        event_history = [
            events.BatchCreated("batch1", "INDIFFERENT-TABLE", 50, None),
            events.BatchCreated("batch2", "INDIFFERENT-TABLE", 50, date.today()),
            events.AllocationRequired("order1", "INDIFFERENT-TABLE", 20),
            events.AllocationRequired("order2", "INDIFFERENT-TABLE", 20)
        ]
        for e in event_history:
            messagebus.handle(e, uow)
        [batch1, batch2] = uow.products.get(
            sku = "INDIFFERENT-TABLE").batches
        assert batch1.reference == "batch1"
        assert batch2.reference == "batch2"


class TestChangeBatchQuantity:
    '''тест для обработчика события change_batch_quantity'''
    def test_changes_available_quantity(self):
        uow = FakeUnitOfWork()
        messagebus.handle(events.BatchCreated("batch1",
                                              "ADORABLE-SETTEE",
                                              100), uow)
        [batch] = uow.products.get(sku="ADORABLE-SETTEE").batches
        assert batch.available_quantity == 100

        messagebus.handle(events.BatchQuantityChanged("batch1",
                                                      50),uow)
        
        assert batch.available_quantity == 50

    def test_reallocate_if_necessary(self):
        uow = FakeUnitOfWork()
        event_history = [
            events.BatchCreated("batch1", "INDIFFERENT-TABLE", 50, None),
            events.BatchCreated("batch2", "INDIFFERENT-TABLE", 50, date.today()),
            events.AllocationRequired("order1", "INDIFFERENT-TABLE", 20),
            events.AllocationRequired("order2", "INDIFFERENT-TABLE", 20)
        ]
        for e in event_history:
            messagebus.handle(e, uow)

        [batch1, batch2] = uow.products.get(
            sku = "INDIFFERENT-TABLE").batches
            
        assert batch1.available_quantity == 10
        assert batch2.available_quantity == 50

        messagebus.handle(events.BatchQuantityChanged("batch1", 25), uow)
        # размещение заказа  order1 и order2 будет отменено, и у нас будет 25 - 20
        assert batch1.available_quantity == 5
        # и 20 будет повторно размещено в следующей партии
        assert batch2.available_quantity == 30

def bootstrap_test_app():
    return bootstrap.bootstrap(
        start_orm=False,#orm для теста не запускаем
        uow = FakeUnitOfWork(),#создаем поддельный UoW
        send_email=lambda *args: None,
        publish=lambda *args: None,
    )

def test_sends_email_on_out_of_stock_error(self):
    fake_notifs = FakeNotifications()
    bus = bootstrap.bootstrap(
        start_orm=False,
        uow=FakeUnitOfWork(),
        notifications=fake_notifs,
        publish=lambda *args: None,
    )

    bus.handle(commands.CreateBatch("b1", "POPULAR-CURTAINS ", 9, None))
    bus.handle(commands.Allocate("o1", "POPULAR-CURTAINS ", 10))

    assert fake_notifs.sent["stock@made.com"] == [
        f"POPULAR-CURTAINS нет в наличии"
    ]
