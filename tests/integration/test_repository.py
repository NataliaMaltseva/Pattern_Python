from allocation.domain.model import Batch, OrderLine
from allocation.adapters import repository

def test_repository_can_save_a_batch(session):
    '''тестируем репозиторий на сохранение объекта'''
    batch = Batch(ref="batch1", sku = "RUSTY-SOAPDISH", qnt=100,eta=None)

    repo = repository.SqlAlchemyRepository(session)
    repo.add(batch)
    session.commit()

    rows = list(session.execute(
        'SELECT reference, sku, _purchased_quantity, eta FROM "batches"'
    ))

    assert rows == [('batch1', 'RUSTY-SOAPDISH', 100, None)]

def insert_order_line(session):
    session.execute(
        'INSERT INTO order_lines (orderid, sku, qty)'
        'VALUES ("order1", "GENERIC-SOFA", 12)'
    )

    [[orderline_id]] = session.execute(
        'SELECT id FROM order_lines WHERE orderid=:orderid AND' \
        'sku=:sku',
        dict(orderid="order1", sku="GENERIC-SOFA")
    )
    return orderline_id

def insert_batch(session, batch_id):
    session.execute(
            'INSERT INTO batches(reference, sku, _purchased_quantity, eta)' \
            'VALUES ("batch1", "GENERIC-SOFA", 12, None)'
    )

    [[batch_id]] = session.execute(
        'SELECT id FROM batches WHERE reference=:batch_id AND sku="GENERIC-SOFA"',
        dict(batch_id=batch_id)
    )
    return batch_id

def insert_allocation(session, orderline_id, batch_id):
    session.execute(
        "INSERT INTO allocations (orderline_id, batch_id)"
        " VALUES (:orderline_id, :batch_id)",
        dict(orderline_id=orderline_id, batch_id=batch_id),
    )

def test_repository_can_retrieve_a_batch_with_allocation(session):
    '''тест на извлечения сложного объекта'''
    orderline_id = insert_order_line(session)
    batch1_id = insert_batch(session, "batch1")
    insert_batch(session, "batch2")
    insert_allocation(session, orderline_id, batch1_id)
    repo = repository.SqlAlchemyRepository(session)
    retrieved = repo.get("batch1")

    expected = Batch("batch1","GENERIC-SOFA", 100, eta=None)
    assert retrieved == expected

    assert retrieved.sku == expected.sku
    assert retrieved._allocations == {
        OrderLine("order1", "GENERIC-SOFA",12)
    }
