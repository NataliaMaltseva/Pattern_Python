import abc
from allocation.domain import model


class AbstractRepository(abc.ABC):
    seen: list[model.Product] = []

    @abc.abstractmethod
    def add(self, product: model.Product):
        self.seen.append(product)
        self._add()

    @abc.abstractmethod
    def _add(self):
        pass
    
    @abc.abstractsmethod
    def get(self, sku):
        self._get(sku=sku)

    @abc.abstractmethod
    def _get(self, sku) -> model.Product:
        '''делаем выборку партий по артикулу товара'''
        pass


class SqlAlchemyRepository(AbstractRepository):
    def __init__(self, session):
        self.session = session

    def _add(self, batch):
        self.session.add(batch)
    
    def _get(self, sku: str):
        return self.session.query(model.Product).filter_by(sku=sku).first()
