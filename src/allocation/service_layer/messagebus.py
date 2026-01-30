from allocation.domain import events


def out_of_stock_handler(sku: str):
    email.send_email(
        'stock@mail.ru',
        f"Нет в наличии такого товара с артикулом {sku}"
        )

def handlers(event: events.OutOfStock):
    for handler in HANDLERS[type]:
        handler(event.sku) 

HANDLERS = {
    events.OutOfStock: [out_of_stock_handler]
}
