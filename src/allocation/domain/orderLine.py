from dataclasses import dataclass
from typing import NewType

OrderReference = NewType("OrderReference", str)
ProductReference = NewType("ProductReference", str)
Quantity = NewType("Quantity", int)


# OrderLine - строка заказа товара
@dataclass(frozen = True)
class OrderLine():
    orderId: OrderReference
    sku: ProductReference
    qnt: Quantity
