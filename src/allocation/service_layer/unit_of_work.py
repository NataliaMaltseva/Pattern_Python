import abc
from abc import abstractmethod
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm.session import Session

from allocation import config
from allocation.adapters.repository import AbstractRepository, SqlAlchemyRepository

# интерфейс для класса контекстного менеджера UoW
class AbstractUnitOfWork(abc.ABC):
    # параметр класса - список объектов партий товара
    batches: AbstractRepository
     
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.rollback()

    @classmethod
    @abstractmethod
    def commit(self):
        raise NotImplemented
    
    @classmethod
    @abstractmethod
    def rollback(self):
        raise NotImplemented
    
# сессия по-умолчанию
DEFAULT_SESSION_FACTORY = sessionmaker(
    bind = create_engine(config.get_postgres_uri())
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
        self.batches = SqlAlchemyRepository(session=self.session)
        return super().__enter__()
    
    def commit(self):
        self.session.commit()
    
    def rollback(self):
        self.session.rollback()
