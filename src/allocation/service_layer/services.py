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
              uow):
    '''добавление партии в БД'''
    with uow:
        uow.batches.add(Batch(batchref, sku, quantity, eta))
        uow.commit()

    return batchref

def allocate(orderid:str, 
             sku: str,
             qty: int,
             uow: unit_of_work.AbstractUnitOfWork) -> str:
    '''заказ размещен'''
    line = OrderLine(orderid=orderid, sku = sku, qty = qty)
    with uow:
        batches = uow.batches.list()
        if not is_valid_sku(sku=sku, batches=batches):
            raise InvalidSku(f"Invalid sku {line.sku}")
        batchref = model.allocate(line=line, batches=batches)
        uow.commit()            

def deallocate(orderid:str,
               sku: str,
               qty: int,
               uow: unit_of_work.AbstractUnitOfWork) -> str:
    '''заказ отменен'''
    line = OrderLine(orderid=orderid,
                     sku=sku,
                     qty=qty)
    with uow:
        batches = uow.batches.list()#список партий
        batchref = model.deallocate(line, batches)
        uow.commit()

    return batchref
    

