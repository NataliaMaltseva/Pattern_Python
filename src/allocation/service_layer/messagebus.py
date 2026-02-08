import abc
from allocation.domain import events
from allocation.adapters import email
from allocation.service_layer import unit_of_work
from allocation.service_layer import handlers


def send_out_of_stock_handler(sku: str):
    email.send_mail(
        'stock@mail.ru',
        f"Нет в наличии такого товара с артикулом {sku}"
        )

class AbstractMessageBus(abc.ABC):
    def __init__(self):
        HANDLERS: dict[type[events.Event], list[callable]]

    def handle(self, event: events.Event, uow: unit_of_work.AbstractUnitOfWork):
        for handler in self.HANDLERS[type(event)]:
            handler(event, uow)
        uow.publish_events()

class MessageBus(AbstractMessageBus):
    def __init__(self):
        self.HANDLERS = {
            events.OutOfStock: [send_out_of_stock_handler],
            events.AllocationRequired: [handlers.allocate],
            events.DeallocationRequired: [handlers.deallocate],
            events.BatchCreated: [handlers.add_batch],
            events.OutOfStock: [handlers.send_out_of_stock_notification],
            events.BatchQuantityChanged: [handlers.change_batch_quantity]    
        }
