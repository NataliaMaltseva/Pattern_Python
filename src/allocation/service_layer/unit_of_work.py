import abc
from abc import abstractmethod
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm.Session import sessionmaker

import config
from allocation.adapters.repository import AbstractRepository, SqlAlchemyRepository

# интерфейс для класса контекстного менеджера UoW
class AbstractUnitOfWork(abc.ABC):
    # параметр класса - список объектов партий товара
    batches: AbstractRepository
     
    def __enter__(self):
        pass

    def __exit__(self):
        pass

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
        
        super().__init__()

    def __exit__(self):
        # закрываем сессию при выходе
        self.session.close()
        super().__exit__()
    
    def __enter__(self):
        super().__enter__()
        self.session_factory = self.session_factory()
        self.batches = SqlAlchemyRepository(session=self.session_factory)
    
    def commit(self):
        self.session.commit()
    
    def rollback(self):
        self.session_factory.rollbalck()
