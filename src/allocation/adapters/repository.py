import abc
from allocation.adapters import orm
from allocation.domain import model


class AbstractRepository(abc.ABC):
    def __init__(self):
        self.seen = set()# список объектов Product

    def add(self, product: model.Product):
        self._add(product)
        self.seen.add(product)

    @abc.abstractmethod
    def _add(self, product: model.Product):
        raise NotImplementedError
    
    def get(self, sku) -> model.Product:
        product = self._get(sku)        
        if product:
            self.seen.add(product)
        return product
    
    def get_by_batchref(self, batchref) -> model.Product:
        product = self._get_by_batchref(batchref)
        if product:
            # список продуктов
            self.seen.add(product)
        return product

    @abc.abstractmethod
    def _get(self, sku) -> model.Product:
        '''делаем выборку партий по артикулу товара'''
        raise NotImplementedError

    @abc.abstractmethod
    def _get_by_batchref(self, batchref) -> model.Product:
        raise NotImplementedError

class SqlAlchemyRepository(AbstractRepository):
    def __init__(self, session):
        self.session = session

    def _add(self, batch):
        self.session.add(batch)
    
    def _get(self, sku: str):
        return self.session.query(model.Product).filter_by(sku=sku).first()

    def _get_by_batchref(self, batchref):
        return self.session.query(model.Product).join(model.Batch).filter(orm.batches.c.reference == batchref).first

class TrackingRepository:
    seen: set[model.Product]

    def __init__(self, repo: AbstractRepository):
        self.seen = set() #type:Set(model.Product)
        self._repo = repo
    
    def add(self, product: model.Product):
        self._repo.add(product)
        self.seen.add(product)

    def get(self, sku) -> model.Product:
        product = self._repo.get(sku)
        if product:
            self.seen.add(product)
        return product

