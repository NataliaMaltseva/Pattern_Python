# представление данных - чтение данных
from allocation.service_layer import unit_of_work

def allocations(orderid: str, uow: unit_of_work.SqlAlchemyUnitOfWork):
    """создаем представление для списка партий"""
    # высоконагруженные вариант представления данных
    # открываем ссесию - session_factory, параметр products - TrackingRepository (product, seen, _repo)
    # with uow:
    #     results = list(uow.session.execute(
    #         'SELECT ol.sku, b.reference' \
    #         'FROM allocations AS a' \
    #         'JOIN batches AS b ON a.batch_id = b.id' \
    #         'JOIN order_lines AS ol ON a.orderline_id = ol.id' \
    #         'WHERE ol.orderid = :orderid', dict(orderid = orderid)
    #         ))

    #     return [{'sku': sku, 'batchref': batchref} for sku, batchref in results]
    
    # создание более простого запроса, но через вспомогательную таблицу
    with uow:
        results = list(uow.session.execute(
            'SELECT sku, batchref FROM  allocations_view WHERE orderid = :orderid',
            dict(orderid=orderid)
        ))
    return results
