from allocation.domain import events
from allocation.adapters import email
from allocation.service_layer import unit_of_work
from allocation.service_layer import handlers


def send_out_of_stock_handler(sku: str):
    email.send_mail(
        'stock@mail.ru',
        f"Нет в наличии такого товара с артикулом {sku}"
        )

def handle(
        event: events.Event,
        uow: unit_of_work.AbstractUnitOfWork
        ):
    '''теперь uow проходит через шину сообщений каждый раз, когда запускается'''
    results = []
    queue = [event]
    while queue:
        event = queue.pop(0)
        for handler in HANDLERS[type(event)]:
            results.append(handler(event, uow))
            # после завершения каждого обработчика, собираем новые события
            # и добавляем их в очередь
            queue.extend(uow.collect_new_events())
    return results

HANDLERS = {
    events.OutOfStock: [send_out_of_stock_handler],
    events.AllocationRequired: [handlers.allocate],
    events.DeallocationRequired: [handlers.deallocate],
    events.BatchCreated: [handlers.add_batch],
    events.OutOfStock: [handlers.send_out_of_stock_notification],
    events.BatchQuantityChanged: [handlers.change_batch_quantity]    
}
