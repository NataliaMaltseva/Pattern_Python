import pytest
from datetime import date

from allocation.adapters import repository
from allocation.domain import model
from allocation.service_layer import handlers, unit_of_work
from allocation.service_layer import messagebus
from allocation.domain import events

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

# def test_returns_allocation():
#     line = model.OrderLine("o1", "COMPLICATED-LAMP", 10)
#     batch = model.Batch("b1", "COMPLICATED-LAMP", 100, eta = None)
#     repo = FakeRepository([batch])
#     result = handlers.allocate()
#     assert result == "b1"

# def test_error_for_invalid_sku():
#     line = model.OrderLine("o1", "NONEXISTENTSKU", 10)
#     batch = model.Batch("b1", "AREALSKU", 100, eta = None)
#     repo = FakeRepository([batch])

#     with pytest.raises(handlers.InvalidSku, match = "Недопустимый артикул NONEXISTENTSKU"):
#         handlers.allocate(line, repo, FakeSession())

# def test_commits():
#     line = model.OrderLine('o1', 'OMINOUS-MIRROR', 10)
#     batch = model.Batch('b1', 'OMINOUS-MIRROR', 100, eta = None)
#     repo = FakeRepository([batch])
#     session = FakeSession()

#     handlers.allocate(line, repo, session)
#     assert session.committed is True

# def test_deallocate_decrements_available_quantity():
#     '''проверка правильности количества товара в партии при отмене заказа'''
#     repo, session = FakeRepository([]), FakeSession()
#     handlers.add_batch("b1", "BLUE-PLINT", 100, None, repo, session)
#     line = model.OrderLine("o1", "BLUE-PLINT", 10)
#     handlers.allocate(line=line, repo=repo, session=session)
#     batch = repo.get(reference="b1")
#     assert batch.available_quantity == 90
#     handlers.deallocate(line, repo, session)
#     assert batch.available_quantity == 100

# def test_deallocate_decrements_correct_line():
#     '''проверка правильного артикула который уменьшаем'''
#     repo, session = FakeRepository([]), FakeSession()
#     # партия
#     handlers.add_batch("b1", "BLUE-PLINT", 100, None, repo, session)
#     # заказ
#     line = model.OrderLine("o1", "BLUE-PLINT", 10)
#     # размещаем заказ
#     handlers.allocate(line=line, repo=repo, session=session)
#     batch = repo.get(reference="b1")
#     # проверяем что размещен
#     assert line in batch.available_allocations 
#     # удаляем заказ из партии
#     handlers.deallocate(line, repo, session)
#     assert line not in batch.available_allocations 

# def test_trying_to_deallocate_unallocated():
#     '''проверяем попытку удалить заказ которого нет в партии'''
#     repo, session = FakeRepository([]), FakeSession()
#     # партия
#     handlers.add_batch("b2", "BLUE-MIRROR", 100, None, repo, session)
#     line = model.OrderLine("o2", "BLUE-LAMP", 10)
#     handlers.deallocate(line, repo, session)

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
        assert result=="batch1"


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