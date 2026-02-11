from datetime import date
from typing import Optional

from allocation.domain import model
from allocation.domain.model import Batch, OrderLine
from allocation.service_layer import unit_of_work
from allocation.domain import events
from allocation.adapters import email
from allocation.adapters import redis_eventpublisher


class InvalidSku(Exception):
    pass

def is_valid_sku(sku, batches):
    '''проверка есть ли партия с таким названием товара'''
    return sku in {b.sku for b in batches}

def is_order_in_batches(line, batches):
    '''проверка есть ли заказ в списках'''
    return line in {b.available_allocations for b in batches}

def add_batch(event: events.BatchCreated,
              uow: unit_of_work.AbstractUnitOfWork):
    """
        UOW - управление репозиторием БД через контекстный менеджер
        открываем сессию,
        проверяем есть ли уже такой товар,
        если нет - добавляем новый через uow.products.add, где объект репозитория связан с БД, метод add - добавляет новый товар,
        в него добавляется список партий(одна в нашем случае),
        commit фиксит изменения
    """
    with uow:
        # получаем полностью все партии с указанным артикулом если они есть
        product = uow.products.get(sku=event.sku)
        # если такого товара нет
        if product is None:
            # создаем новый товары
            product = model.Product(sku = event.sku, batches = [])
            # product - объект репозитория
            uow.products.add(product)
        product.batches.append(model.Batch(ref=event.ref, 
                                           sku=event.sku, 
                                           qty = event.qty, 
                                           eta=event.eta))
        uow.commit()

    return event.ref

def allocate(event: events.AllocationRequired,#датакласс события содержит все необходимые поля
             uow: unit_of_work.AbstractUnitOfWork) -> str:
    """
    сервис записи заказа в БД. 
    Включает в себя:
    создание объекта заказа из примитив,
    открытие сессии,

    проверку существует ли такой товар, вызов исключения - если такого товара нет,
    закрыть сессию


    :param event: Description
    :type event: events.AllocationRequired
    :param uow: Description
    :type uow: unit_of_work.AbstractUnitOfWork
    :return: Description
    :rtype: str
    """
    line = OrderLine(orderid=event.orderid, sku = event.sku, qty = event.qty)
    with uow:
        # получаем все партии с указанным товаром
        products = uow.products.get(sku=line.sku)
        if products is None:
            raise InvalidSku(f"Invalid sku {line.sku}")
        batchref = products.allocate(line=line)
        uow.commit()
    return batchref

def deallocate(event: events.DeallocationRequired,
               uow: unit_of_work.AbstractUnitOfWork) -> str:
    '''заказ отменен'''
    line = OrderLine(orderid=event.orderid,
                     sku=event.sku,
                     qty=event.qty)
    with uow:
        products = uow.products.get(sku=line.sku)
        if products is None:
            raise InvalidSku(f"Invalid sku {line.sku}")
        batchref = products.deallocate(line=line)
        uow.commit()
    return batchref

def send_out_of_stock_notification(
        event: events.OutOfStock, uow: unit_of_work.AbstractUnitOfWork
):
    email.send("send@made.com",
               f"Артикул {event.sku} нет в наличии")

def send_out_of_stock_handler(sku: str):
    email.send_mail(
        'stock@mail.ru',
        f"Нет в наличии такого товара с артикулом {sku}"
        )

def change_batch_quantity(
        event: events.BatchQuantityChanged, 
        uow: unit_of_work.AbstractUnitOfWork
):
    with uow:
        product = uow.products.get_by_batchref(batchref = event.ref)
        product.change_batch_quantity(ref = event.ref, qty = event.qty)
        uow.commit()

def publish_allocated_event(
        event: events.Allocated, uow: unit_of_work.AbstractUnitOfWork
):
    '''публикация в Redis'''
    redis_eventpublisher.publish('line_allocated', event)

def add_allocation_to_read_model(
        event: events.Allocated, 
        uow: unit_of_work.SqlAlchemyUnitOfWork
):
    """обработчик для таблицы представления"""
    with uow:
        uow.session.execute(
            'INSERT INTO allocations_view (orderid, sku, batchref)'
            'VALUES (:orderid, :sku, :batchref)',
            dict(orderid = event.orderid, sku = event.sku, batchref = event.batchref)
        )
        uow.commit()

def remove_allocations_from_read_model(
        event: events.Deallocated,
        uow: unit_of_work.SqlAlchemyUnitOfWork
):
    with uow:
        uow.session.execute(
            'DELETE FROM allocations_view '
            'WHERE orderid = :orderid AND sku=:sku',
        )
