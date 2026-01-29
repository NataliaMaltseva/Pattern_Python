import abc
from allocation.domain import model


class AbstractRepository(abc.ABC):
    @abc.abstractmethod
    def add(self, product: model.Product):
        raise NotImplementedError
    
    @abc.abstractmethod
    def get(self, sku) -> model.Product:
        '''делаем выборку партий по артикулу товара'''
        raise NotImplementedError


class SqlAlchemyRepository(AbstractRepository):
    def __init__(self, session):
        self.session = session

    def add(self, batch):
        self.session.add(batch)
    
    def get(self, sku: str):
        return self.session.query(model.Product).filter_by(sku=sku).first()
