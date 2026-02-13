import inspect
from typing import Callable

from allocation.adapters import email
from allocation.adapters import orm, redis_eventpublisher
from allocation.service_layer import unit_of_work
from allocation.adapters.notifications import AbstractNotifications, EmailNotifications
from allocation.service_layer import messagebus, handlers

# внедрение зависимостей и начальная инициализация
def bootstrap(
        start_orm: bool = True,
        uow: unit_of_work.AbstractUnitOfWork = unit_of_work.SqlAlchemyUnitOfWork(),
        notifications: AbstractNotifications = EmailNotifications(),
        publish: callable = redis_eventpublisher.publish
) -> messagebus.MessageBus:
    
    # инициализация которую нужно выполнить один раз, при запуске приложения
    if start_orm:
        orm.start_mappers()
    
    # параметры/зависимости, которые подставляются на этапе инициализации
    dependencies = {'uow': uow, 'send_email': notifications.send_email, 'publisher': publish}
    # создадим внедренные попарные сопоставления обработчиков с помощью функции injected_dependencies с частично подставленными зависимостями
    injected_event_handlers = {
        event_type: [
            inject_dependencies(handler, dependencies) for handler in event_handlers
        ]
        for event_type, event_handlers in handlers.EVENT_HANDLERS.items()
    }

    injected_command_handlers = {
        command_type: inject_dependencies(handler, dependencies)
        for command_type, handler in handlers.COMMAND_HANDLERS.items()
    }

    # возвращается настроенная и дополненная шина сообщений
    return messagebus.MessageBus(
        uow = uow,
        event_handlers = injected_event_handlers,
        command_handlers = injected_command_handlers,
    )

def inject_dependencies(handler, dependencies):
    """
        handler - функция обработки/методы класса
        dependencies - 
    """
    # проверяем аргументы обработчика событий/команд
    params = inspect.signature(handler).parameters
    deps = {
        name: dependency
        #Сопоставляем их по имени с нашими зависимостями
        for name, dependency in dependencies.items() 
        if name in params
    }
    # внедряем их как именновые аргументы, чтобы произвести частично примененную функцию
    # message - event.Event
    # **deps - dict of keyword arguments

    return lambda message: handler(message, **deps)

