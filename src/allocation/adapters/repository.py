import abc
from src.allocation.domain import model

class AbstractRepository(abc.ABC):
    @abc.abstractmethod
    def add (self, batch: model.Batch):
        raise NotImplementedError
    
    @abc.abstractmethod
    def get(self, reference) -> model.Batch:
        raise NotImplementedError
    
class SqlAlchemyRepository(AbstractRepository):
    def __init__(self, session):
        self.session = session

    def add(self, batch):
        self.session.add(batch)
    
    def get(self, reference):
        return self.session.query(model.Batch).filter_by(reference=reference).one()

    def list(self):
        return self.session.query(model.Batch).all()
    
class SQLRepository():
    def __init__(self, session):
        self.session = session
    
    def add(self, batch):
        self.session.execute('INSERT INTO batches(reference, sku, _purchased_quantity, eta' \
                            f'VALUES ("{batch.reference}", "{batch.sku}", {batch.available_quantity}, None)')
    
    def get(self, reference) -> model.Batch:
        self.session.execute('SELECT ')

        [[reference, sku, _purchased_quantity, eta]] = self.session.execute(
        'SELECT * FROM batches WHERE reference=:batch_id',
        dict(batch_id=reference)
        )

        return model.Batch(ref=reference, sku = sku, qnt = _purchased_quantity, eta=eta)

class FakeRepository(AbstractRepository):
    def __init__(self, batches):
        self._batches = set(batches)
    
    def add(self, batch):
        self._batches.add(batch)
    
    def get(self, reference):
        return next(b for b in self._batches if b.reference == reference)
    
    def list(self):
        return list(self._batches)

