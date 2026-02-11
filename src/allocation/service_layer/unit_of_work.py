import abc
from abc import abstractmethod
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm.session import Session

from allocation import config
from allocation.adapters import repository
# отвечает за передачу для записи и чтения объектов в репозиторий

# интерфейс для класса контекстного менеджера UoW
class AbstractUnitOfWork(abc.ABC):
    # параметр класса - объект репозитория
    products: repository.AbstractRepository
     
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.rollback()

    def collect_new_events(self):
        '''формируем генератор событий'''
        for product in self.products.seen:
            while product.events:
                yield product.events.pop(0)

    def commit(self):        
        self._commit()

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
        #
        self.products = repository.TrackingRepository(
                                                    repo=repository.SqlAlchemyRepository(session=self.session))
        return super().__enter__()
    
    def commit(self):
        '''
        Фиксирует текущую транзакцию, отправляя все накопленные изменения (INSERT, UPDATE, DELETE) в базу данных
        
        :param self: Description
        '''

        self.session.commit()
    
    def rollback(self):
        self.session.rollback()
