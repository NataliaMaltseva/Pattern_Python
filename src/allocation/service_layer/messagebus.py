from tenacity import Retrying, RetryError, stop_after_attempt, wait_exponential
from typing import Union, List

from allocation.domain import events
from allocation.adapters import email
from allocation.service_layer import unit_of_work
from allocation.service_layer import handlers
from allocation.domain import commands

Message = Union[commands.Command, events.Event]#или для типа 

def send_out_of_stock_handler(sku: str):
    email.send_mail(
        'stock@mail.ru',
        f"Нет в наличии такого товара с артикулом {sku}"
        )

def handle(
        message: Message,
        uow: unit_of_work.AbstractUnitOfWork
        ):
    '''
        Точка входа принимающая команду либо событие
        message может быть командой или сообытием
        uow - контекстный менеджер, с объектом репозитория
    '''

    results = [] #список с командами
    queue = [message] #очередь команд или событий

    while queue:#пока очередь команд или событий не закончилась
        message = queue.pop(0)
        if isinstance(message, events.Event):#если сообщение имеет тип событие
            handle_event(message, queue, uow)
        elif isinstance(message, commands.Command):
            cmd_results = handle_command(message, queue, uow)
            results.append(cmd_results)
        else:
            raise Exception(f'{message} не команда и не событие')        
    return results

def handle_event(
        event: events.Event,
        queue: List[Message],
        uow: unit_of_work.AbstractUnitOfWork
):
    for handler in EVENT_HANDLERS[type(event)]:
        try:
            # Добавляем 3 попытки выполнить команду
            for attempt in Retrying(
                stop = stop_after_attempt(3),
                wait = wait_exponential()
            ):
                with attempt:
                    logger.debug('Обработка события %s обработчиком %s', event, handler)
                    handler(event,uow=uow)
                    queue.extend(uow.collect_new_events)
        except RetryError as retry_failure:
            logger.error('Не получилось обработать событие %s раз, отказ!', 
                         retry_failure.last_attempt.attempt_number)
            continue

def handle_command(
        command: commands.Command,
        queue: List[Message],
        uow: unit_of_work.AbstractUnitOfWork #объект управления товарами в БД
):
    '''
    handle_command - обработка команд
    
    :param command: Description
    :type command: commands.Command
    :param queue: Description
    :type queue: List[Message]
    :param uow: Description - объект управления товарами в БД
    '''
    logger.debug('обработка команды %s', command)
    try:
        #определяем какой обработчик привязан к этой команде
        handler = COMMAND_HANDLERS[type(command)]
        # выполняем команду, возвращаем ссылку на партию товара
        result = handler(command, uow=uow)
        # handler сгенерировал новые события и сохранил в uow 
        queue.extend(uow.collect_new_events)
        return result
    except Exception:
        logger.exception('Исключение при выполнении команды %s', command)
        raise

EVENT_HANDLERS = {
    events.OutOfStock: [send_out_of_stock_handler],
    # events.AllocationRequired: [handlers.allocate],
    # events.DeallocationRequired: [handlers.deallocate],
    # events.BatchCreated: [handlers.add_batch],
    # events.OutOfStock: [handlers.send_out_of_stock_notification],
    # events.BatchQuantityChanged: [handlers.change_batch_quantity]    
}

COMMAND_HANDLERS = {
    commands.Allocate: handlers.allocate,
    commands.CreateBatch: handlers.add_batch,
    commands.ChangeBatchQuantity: handlers.change_batch_quantity
}
