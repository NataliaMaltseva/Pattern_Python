import abc
from allocation.domain import model


class AbstractRepository(abc.ABC):
    def __init__(self):
        self.seen = set()# список объектов Product

    def add(self, product: model.Product):
        self.seen.append(product)
        self._add()

    @abc.abstractmethod
    def _add(self):
        raise NotImplementedError
    
    def get(self, sku) -> model.Product:
        product = self._get(sku)
        if product:
            self.seen.add(product)

    @abc.abstractmethod
    def _get(self, sku) -> model.Product:
        '''делаем выборку партий по артикулу товара'''
        raise NotImplementedError


class SqlAlchemyRepository(AbstractRepository):
    def __init__(self, session):
        self.session = session

    def _add(self, batch):
        self.session.add(batch)
    
    def _get(self, sku: str):
        return self.session.query(model.Product).filter_by(sku=sku).first()

class TrackingRepository:
    seen: set[model.Product]

    def __init__(self, repo: AbstractRepository):
        self.seen = set() #type:Set(model.Product)
        self.repo = repo
    
    def add(self, product: model.Product):
        self._repo.add(product)
        self.seen.add(product)

    def get(self, sku) -> model.Product:
        product = self._repo.get(sku)
        if product:
            self.seen.add(product)
        return product

