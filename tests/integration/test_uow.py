import threading
import pytest
from datetime import date
import time
import traceback
from typing import Optional
from random_refs import random_batchref, random_orderid, random_sku, random_suffix
from allocation.service_layer import unit_of_work
from allocation.domain import model

def insert_batch(session, ref: str, sku: str, qty: int, eta: Optional[date], product_version = 1):
    '''вставить в session - batch'''
    session.execute(
        "INSERT INTO Products(sku, version_number)" \
        "VALUES(:sku,:version_number)",
        dict(sku=sku, version_number = product_version)
    )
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
        batch = uow.products.get(sku="HIPSTER-WORKBENCH")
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

def try_to_allocate(orderid, sku, execptions):
    '''time.sleep воспроизводит параллельное поведение'''
    line = model.OrderLine(orderid=orderid, sku=sku, qty=10)
    try:
        with unit_of_work.SqlAlchemyUnitOfWork() as uow:
            product = uow.products.get(sku=sku)
            product.allocate(line)
            time.sleep(0.2)
            uow.commit()
    except Exception as e:
        print(traceback.format_exc())
        execptions.append(e)

def test_concurrent_updates_to_version_are_not_allowed(postgres_session_factory):
    '''тест на параллельное поведение'''
    sku, batch = random_sku(), random_batchref()
    session = postgres_session_factory()
    insert_batch(session=session, batch = batch, sku=sku, qty=100, eta=None, product_version=1)
    session.commit()

    order1, order2 = random_orderid(1), random_orderid(2)
    exceptions = []
    try_to_allocate_order1 = lambda: try_to_allocate(order1, sku=sku, execptions=exceptions)
    try_to_allocate_order2 = lambda: try_to_allocate(order2, sku=sku, execptions=exceptions)

    thread1 = threading.Thread(target=try_to_allocate_order1)
    thread2 = threading.Thread(target=try_to_allocate_order2)
    thread1.start()
    thread2.start()
    thread1.join()
    thread2.join()

    [[version]] = session.execute(
        "SELECT version_number FROM products WHERE sku=:sku",
        dict(sku=sku),
    )

    assert version==2
    [exception] = exceptions
    assert  'не получилось сериализовать доступ из-за параллельного обновления' in str(exception)

    orders = list(session.execute(
        "SELECT orderid FROM allocations" \
        "JOIN batches ON allocations.batch_id = batches.id" \
        "JOIN order_lines ON allocations.orderline_id = order_lines.id" \
        "WHERE order_lines.sku =: sku ",
        dict(sku=sku)    
    ))

    assert len(orders) == 1
    with unit_of_work.SqlAlchemyUnitOfWork() as uow:
        uow.session.execute('select 1')
