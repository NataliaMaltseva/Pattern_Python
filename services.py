from model.orderLine import OrderLine
from repository.repository import AbstractRepository
from model import model

class InvalidSku(Exception):
    pass

    def is_valid_sku(sku, batches):
        return sku in {b.sku for b in batches}
        
    def allocate(line: OrderLine, repo: AbstractRepository, session) -> str:
        batches = repo.list()
        if not is_valid_sku(line.sku, batches):
            raises InvalidSku(f'Недопустимый артикул {line.sku}')

    batchref = model.allocate(line, batches)
    session.commit()

    return batchref
