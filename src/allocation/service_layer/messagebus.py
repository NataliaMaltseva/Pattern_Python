import logging
from tenacity import Retrying, RetryError, stop_after_attempt, wait_exponential
from typing import Union, List, Dict, Type, Callable

from allocation.domain import events
from allocation.adapters import email
from allocation.service_layer import unit_of_work
from allocation.service_layer import handlers
from allocation.domain import commands

logger = logging.getLogger(name=__name__)
Message = Union[commands.Command, events.Event]#или для типа 

class MessageBus:
    def __init__(self,
                 uow: unit_of_work.AbstractUnitOfWork,
                 event_handlers: Dict[Type[events.Event], List[Callable]],
                 command_handlers: Dict[Type[commands.Command], Callable]):
        """
            Добавляем внедренные обработчики событий
        """
        self.uow = uow
        self.event_handlers = event_handlers
        self.command_handlers = command_handlers

    def handle(self, message: Message):
        self.queue = [message]
        while self.queue:
            message = self.queue.pop(0)
            if isinstance(message, events.Event):
                self.handle_event(message)
            elif isinstance(message, commands.Command):
                self.handle_command(message)
            else:
                raise Exception(f'Сообщение {message} не было Событием или Командой')
    
    def handle_event(self, event: events.Event):
        for handler in self.event_handlers[type[event]]:
            try:
                logger.debug('обрабатывается событие %s обработчиком %s',
                             event, handler)
                # предполагает что в handler уже внедрен параметр uow
                handler(event) 
                self.queue.extend(self.uow.collect_new_events())
            except Exception:
                logger.exception('Событие обработки исключения %s', event)
                continue
            
    def handle_command(self, command: commands.Command):
        logger.debug('handling command %s', command)
        try:
            handler = self.command_handlers[type(command)]
            # предполагаем что обработчики уже имеют зависимость uow, нужно подставить event
            handler(command)
            self.queue.extend(self.uow.collect_new_events())
        except Exception:
            logger.exception('Команда обработки исключения %s', command)
            raise
