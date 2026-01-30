from allocation.domain import events
from allocation.adapters import email

def send_out_of_stock_handler(sku: str):
    email.send_mail(
        'stock@mail.ru',
        f"Нет в наличии такого товара с артикулом {sku}"
        )

def handle(event: events.AbstractEvent):
    for handler in HANDLERS[type]:
        handler(event.sku) 

HANDLERS = {
    events.OutOfStock: [send_out_of_stock_handler]
}
