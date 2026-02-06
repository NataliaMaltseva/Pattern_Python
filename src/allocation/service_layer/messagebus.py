from allocation.domain import events
from allocation.adapters import email
from allocation.service_layer import unit_of_work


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
    queue = [event]
    while queue:
        event = queue.pop(0)
        for handler in HANDLERS[type(event)]:
            handler(event, uow=uow)
            # после завершения каждого обработчика, собираем новые события
            # и добавляем их в очередь
            queue.extend(uow.collect_new_events())

HANDLERS = {
    events.OutOfStock: [send_out_of_stock_handler]
}
