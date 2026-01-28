import pytest

from datetime import date
from typing import Optional

from allocation.service_layer import unit_of_work
from allocation.domain import model

def insert_batch(session, ref: str, sku: str, qty: int, eta: Optional[date]):
    '''вставить в session - batch'''
    session.execute(
        "INSERT INTO batches(reference, sku, _purchased_quantity, eta)" \
        "VALUES (:ref, :sku, :qty, :eta)",
        dict(ref=ref, sku=sku, qty=qty, eta=eta))

def get_allocated_batch_ref(session, orderid, sku):
    '''ссылк на партию где размещен указанный товар'''
    [[orderlineid]] = session.execute(
        "SELECT id FROM order_lines WHERE orderid=:orderid AND sku=:sku",
        dict(orderid=orderid, sku=sku)
        )
    [[batchref]] = session.execute(
        "SELECT b.reference FROM allocations JOIN batches AS b ON batch_id = b.id " \
        "WHERE orderline_id = :orderlineid",
        dict(orderlineid = orderlineid)
        )
    return batchref

def test_uow_can_retrieve_a_batch_and_allocate_to_it(session_factory):
    session = session_factory()
    insert_batch(session=session, ref = "batch1", sku = "HIPSTER-WORKBENCH", qty = 100, eta = None)
    session.commit()

    uow = unit_of_work.SqlAlchemyUnitOfWork(session_factory=session_factory)
    with uow:
        batch = uow.batches.get(reference="batch1")
        line = model.OrderLine(orderid="o1", sku="HIPSTER-WORKBENCH", qty = 10)
        batch.allocate(line=line)
        uow.commit()
    
    batchref = get_allocated_batch_ref(session=session, orderid = "o1", sku = "HIPSTER-WORKBENCH")
    assert batchref == "batch1"


def test_rolls_back_uncommited_work_default(session_factory):
    uow = unit_of_work.SqlAlchemyUnitOfWork(session_factory=session_factory)
    with uow:
        insert_batch(session=uow.session, ref = "batch1", sku = "MEDIUM-PLINTH", qty = 100, eta = None)
    
    new_session = session_factory()
    rows = list(new_session.execute("SELECT * FROM 'batches'"))
    assert rows == []

def test_rolls_back_on_error(session_factory):
    class MyException(Exception):
        pass

    uow = unit_of_work.SqlAlchemyUnitOfWork(session_factory=session_factory)
    with pytest.raises(MyException):
        with uow:
            insert_batch(session=uow.session, ref = "batch1", sku = "LARGE-FORK", qty = 100, eta = None)
            raise MyException()
    
    new_session = session_factory()
    rows = list(new_session.execute("SELECT * FROM 'batches'"))
    assert rows == []
