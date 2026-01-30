import abc
from abc import abstractmethod
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm.session import Session

from allocation import config
from allocation.adapters import repository
from allocation.service_layer import messagebus

# интерфейс для класса контекстного менеджера UoW
class AbstractUnitOfWork(abc.ABC):
    # параметр класса - объект репозитория
    products: repository.AbstractRepository
     
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.rollback()

    def publish_method(self):
        for product in self.products.seen:
            while product.events:
                event = product.events.pop(0)
                messagebus.handle(event=event)

    def commit(self):        
        self._commit()
        self.publish_events()

    @classmethod
    @abstractmethod
    def _commit(self):
        raise NotImplementedError
    
    @classmethod
    @abstractmethod
    def rollback(self):
        raise NotImplementedError
    
# сессия по-умолчанию
DEFAULT_SESSION_FACTORY = sessionmaker(
    bind = create_engine(
        config.get_postgres_uri(),
        isolation_level = "REPEATABLE_READ" #установка уровня изоляции
        )        
)


class SqlAlchemyUnitOfWork(AbstractUnitOfWork):
    def __init__(self, session_factory = DEFAULT_SESSION_FACTORY):
        self.session_factory = session_factory 

    def __exit__(self, *args):
        # закрываем сессию при выходе
        super().__exit__(*args)
        self.session.close()
    
    def __enter__(self):
        self.session = self.session_factory()
        self.products = repository.TrackingRepository(
            repo=repository.SqlAlchemyRepository(session=self.session))
        return super().__enter__()
    
    def commit(self):
        self.session.commit()
    
    def rollback(self):
        self.session.rollback()
