import pytest
from src.allocation.adapters import repository
from src.allocation.domain import model
import src.allocation.service_layer.services as services

class FakeRepository(repository.AbstractRepository):
    def __init__(self, batches):
        self._batches = set(batches)
    
    def add(self, batch):
        self._batches.add(batch)
    
    def get(self, reference):
        return next(b for b in self._batches if b.reference == reference)
    
    def list(self):
        return list(self._batches)

def test_returns_allocation():
    line = model.Orderline("o1", "COMPLICATED-LAMP", 10)
    batch = model.Batch("b1", "COMPLICATED-LAMP", 100, eta = None)
    repo = FakeRepository([batch])
    result = services.allocate(line,repo, FakeSession())
    assert result == "b1"

def test_error_for_invalid_sku():
    line = model.OrderLine("o1", "NONEXISTENTSKU", 10)
    batch = model.Batch("b1", "AREALSKU", 100, eta = None)
    repo = FakeRepository([batch])

    with pytest.raises(services.InvalidSku, match = "Недопустимый артикул NONEXISTENTSKU"):
        services.allocate(line, repo, FakeSession())

def test_commits():
    line = model.OrderLine('o1', 'OMINOUS-MIRROR', 10)
    batch = model.Batch('b1', 'OMINOUS-MIRROR', 100, eta = None)
    repo = FakeRepository([batch])
    session = FakeSession()

    services.allocate(line, repo, session)
    assert session.committed is True

def test_deallocate_decrements_available_quantity():
    '''проверка правильности количества товара в партии при отмене заказа'''
    repo, session = FakeRepository(), FakeSession()
    services.add_batch("b1", "BLUE-PLINT", 100, None, repo, session)
    line = model.OrderLine("o1", "BLUE-PLINT", 10)
    services.allocate(line=line, repo=repo, session=session)
    batch = repo.get(reference="b1")
    assert batch.available_quantity == 90
    services.deallocate(line, repo, session)
    assert batch.available_quantity == 100

def test_deallocate_decrements_correct_line():
    '''проверка правильного артикула который уменьшаем'''
    repo, session = FakeRepository(), FakeSession()
    # партия
    services.add_batch("b1", "BLUE-PLINT", 100, None, repo, session)
    # заказ
    line = model.OrderLine("o1", "BLUE-PLINT", 10)
    # размещаем заказ
    services.allocate(line=line, repo=repo, session=session)
    batch = repo.get(reference="b1")
    # проверяем что размещен
    assert line in batch.available_allocations 
    # удаляем заказ из партии
    services.deallocate(line, repo, session)
    assert line not in batch.available_allocations 

def test_trying_to_deallocate_unallocated():
    '''проверяем попытку удалить заказ которого нет в партии'''
    repo, session = FakeRepository(), FakeSession()
    # партия
    services.add_batch("b2", "BLUE-MIRROR", 100, None, repo, session)
    line = model.OrderLine("o2", "BLUE-LAMP", 10)
    services.deallocate(line, repo, session)

class FakeSession():
    committed = False

    def commit(self):
        self.commited = True
