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

    @classmethod
    @abstractmethod
    def publish_method(self):
        for product in self.products.seen:
            [messagebus.handlers(event) for event in product.events.pop()]

    @classmethod
    @abstractmethod
    def commit(self):
        self.publish_events()
        self._commit()

    @classmethod
    @abstractmethod
    def _commit(self):
        pass
    
    @classmethod
    @abstractmethod
    def rollback(self):
        raise NotImplemented
    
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
        self.products = repository.SqlAlchemyRepository(session=self.session)
        return super().__enter__()
    
    def commit(self):
        self.session.commit()
    
    def rollback(self):
        self.session.rollback()
