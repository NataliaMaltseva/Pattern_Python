from allocation.domain.orderLine import OrderLine
from allocation.adapters.repository import AbstractRepository
from allocation.domain import model
from allocation.domain.Batch import Batch

class InvalidSku(Exception):
    pass

def is_valid_sku(sku, batches):
    '''проверка есть ли партия с таким названием товара'''
    return sku in {b.sku for b in batches}

def is_order_in_batches(line, batches):
    '''проверка есть ли заказ в списках'''
    return line in {b.available_allocations for b in batches}
        
def allocate(line: OrderLine, repo: AbstractRepository, session) -> str:
    '''заказ размещен'''
    batches = repo.list()
    if not is_valid_sku(line.sku, batches):
        raise InvalidSku(f'Недопустимый артикул {line.sku}')
    
    batchref = model.allocate(line, batches)
    session.commit()

    return batchref

def add_batch(batchref, sku, quantity, eta, repo, session):
    '''добавление партии в БД'''
    batch = Batch(ref=batchref, sku=sku, qnt=quantity, eta=eta)
    
    repo.add(batch)
    session.commit()

    return batchref

def deallocate(line: OrderLine, repo: AbstractRepository, session) -> str:
    '''заказ отменен'''
    batches = repo.list()#список партий
    
    batchref = model.deallocate(line, batches)
    session.commit()

    return batchref
    

