from datetime import date
from typing import Optional

from allocation.domain import model
from allocation.domain.model import Batch, OrderLine
from allocation.service_layer import unit_of_work


class InvalidSku(Exception):
    pass

def is_valid_sku(sku, batches):
    '''проверка есть ли партия с таким названием товара'''
    return sku in {b.sku for b in batches}

def is_order_in_batches(line, batches):
    '''проверка есть ли заказ в списках'''
    return line in {b.available_allocations for b in batches}

def add_batch(batchref: str, 
              sku: str, 
              quantity: int, 
              eta: Optional[date], 
              uow: unit_of_work.AbstractUnitOfWork):
    '''добавление партии в БД'''
    with uow:
        # получаем полностью все партии с указанным артикулом если они есть
        product = uow.products.get(sku=sku)
        # если такого товара нет
        if product is None:
            product = model.Product(sku = sku, batches = [])
            # product - объект репозитория
            uow.products.add(product)
        product.batches.append(model.Batch(ref=batchref, sku=sku, qty = quantity, eta=eta))
        uow.commit()

    return batchref

def allocate(orderid:str, 
             sku: str,
             qty: int,
             uow: unit_of_work.AbstractUnitOfWork) -> str:
    '''заказ размещен'''
    line = OrderLine(orderid=orderid, sku = sku, qty = qty)
    with uow:
        # получаем все партии с указанным товаром
        products = uow.products.get(sku=line.sku)
        if products is None:
            raise InvalidSku(f"Invalid sku {line.sku}")
        batchref = products.allocate(line=line)
        uow.commit()
    return batchref            

def deallocate(orderid:str,
               sku: str,
               qty: int,
               uow: unit_of_work.AbstractUnitOfWork) -> str:
    '''заказ отменен'''
    line = OrderLine(orderid=orderid,
                     sku=sku,
                     qty=qty)
    with uow:
        products = uow.products.get(sku=line.sku)
        if products is None:
            raise InvalidSku(f"Invalid sku {line.sku}")
        batchref = products.deallocate(line=line)
        uow.commit()
    return batchref
