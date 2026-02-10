import pytest
import requests

from allocation import config
from . import api_client, redis_client
from random_refs import random_batchref, random_orderid, random_sku, random_suffix

@pytest.mark.usefixtures('restart_api')
def test_happy_path_returns_201_and_allocated_batch(add_stock):
    '''сквозной тест счастливого пути.'''
    sku, othersku = random_sku(), random_sku('other')
    earlybatch = random_batchref(1)
    laterbatch = random_batchref(2)
    otherbatch = random_batchref(3)
    add_stock([
        (laterbatch, sku, 100, '2011-01-02'),
        (earlybatch, sku, 100, '2011-01-01'),
        (otherbatch, othersku, 100, None),
    ])

    data = {'orderid': random_orderid(), 'sku':sku, 'qty':3}
    url = config.get_api_url()
    r = requests.post(f'{url}/allocate', json=data)

    assert r.status_code == 201
    assert r.json()['batchref'] == earlybatch

@pytest.mark.usefixtures('restart_api')
def test_unhappy_path_returns_400_and_error_message():
    unknown_sku, orderid = random_sku(), random_orderid()
    data = {'orderid': orderid, 'sku':unknown_sku, 'qty':20}
    url = config.get_api_url()
    r = requests.post(f'{url}/allocate', json=data)
    assert r.status_code == 400
    assert r.json()['message'] == f'Недоступный артикул {unknown_sku}'


@pytest.mark.usefixtures('restart_api')
def test_400_message_for_out_of_stock(add_stock):
    sku, small_batch, large_order  =random_sku(), random_batchref(), random_orderid()
    add_stock([
        (small_batch, sku, 10, '2011-01-01')
    ])

    data = {'orderid': large_order, 'sku':sku, 'qty':20}
    url = config.get_api_url()
    r = requests.post(f'{url}/allocate', json=data)
    assert r.status_code == 400
    assert r.json()['message'] == f'Артикул {sku} нет в наличии'

@pytest.mark.usefixtures('restart_api')
def test_400_message_for_invalid_sku():
    '''размещаем больше товара чем в наличии'''
    unknown_sku, orderid = random_sku(), random_orderid()
    data = {'orderid': orderid, 'sku':unknown_sku, 'qty':20}
    url = config.get_api_url()
    r = requests.post(f'{url}/allocate', json=data)
    assert r.status_code == 400
    assert r.json()['message'] == f'Недопустимый артикул {unknown_sku}'

@pytest.mark.usefixtures('restart_api')
def test_allocations_are_persisted(add_stock):
    '''не существующий артикул'''
    sku = random_sku()
    batch1, batch2 = random_batchref(1), random_batchref(2)
    order1, order2 = random_orderid(1), random_orderid(2)
    add_stock([
        (batch1, sku, 10, '2011-01-01'),
        (batch2, sku, 10, '2011-01-02'),
    ])
    line1 = {'orderid':order1, 'sku':sku, 'qty':10}
    line2 = {'orderid':order2, 'sku':sku, 'qty':10}
    url = config.get_api_url()

    # первый заказ исчерпывает все товары в партии 1
    r = requests.post(f'{url}/allocate',json=line1)
    assert r.status_code == 201
    assert r.json()['batchref'] == batch1

    # второй заказ должен пойти в партию 2
    r = requests.post(f'{url}/allocate',json=line2)
    assert r.status_code == 201
    assert r.json()['batchref'] == batch2

@pytest.mark.usefixtures('restart_api')
def test_api_returns_allocation(add_stock):
    sku, othersku = random_sku(), random_sku('other')
    earlybatch = random_batchref(1)
    laterbatch = random_batchref(2)
    otherbatch = random_batchref(3)
    add_stock([
        (laterbatch, sku, 100, '2011-01-02'),
        (earlybatch, sku, 100, '2011-01-01'),
        (otherbatch, othersku, 100, None),
    ])
    data = {'orderid': random_orderid(), 'sku':sku, 'qty':3}
    url = config.get_api_url()
    r = requests.post(f'{url}/allocate', json=data)

    assert r.status_code == 201
    assert r.json()['batchref'] == earlybatch

@pytest.mark.usefixtures("postgres_db")
@pytest.mark.usefixtures("restart_api")
def test_deallocate():
    sku, order1, order2 = random_sku(), random_orderid(), random_orderid()
    batch = random_batchref()
    api_client.post_to_add_batch(batch, sku, 100, '2011-01-02')
    url = config.get_api_url()
    r = requests.post(
        f"{url}/allocate", json = {"orderid":order1, "sku":sku, "qty":100}
    )
    assert r.json()["batchid"] == batch

# выполняет функции postgres_db и restart_api перед тестом и результат добавляем как параметр теста 
@pytest.mark.usefixtures('postgres_db')
@pytest.mark.usefixtures('restart_api')
def test_happy_path_returns_202_and_batch_is_allocated():
    # Создаем заказ и партии
    orderid = random_orderid()
    sku, othersku = random_sku(), random_sku('other')
    earlybatch = random_batchref(1)
    laterbatch = random_batchref(2)
    otherbatch = random_batchref(3)

    # отправляем post запросы на /add_batch
    api_client.post_to_add_batch(laterbatch, sku, 100, '2011-01-02')
    api_client.post_to_add_batch(laterbatch, sku, 100, '2011-01-01')
    api_client.post_to_add_batch(laterbatch, sku, 100, None)

    # отправляем post запросы на /allocate
    r = api_client.post_to_allocate(orderid=orderid, sku = sku, qty = 3)
    # проверяем что статус запроса - 202
    assert r.status_code == 202

    # находим заказ
    r = api_client.get_allocation(orderid)
    # проверяем что статус ok и заказ попал в раннюю партию
    assert r.ok
    assert r.json() == [{'sku':sku, 'batchref': earlybatch},]

@pytest.mark.usefixtures('postgres_db')
@pytest.mark.usefixtures('restart_api')
def test_unhappy_path_returns_400_and_error_message():
    unknown_sku, orderid = random_sku(), random_orderid()
    r = api_client.post_to_allocate(
        orderid=orderid, sku = unknown_sku, qty = 20, expect_success= False 
    )
    assert r.status_code == 400
    assert r.json()['message'] == f'Недопустимый артикул {unknown_sku}'
    # редирект на страницу 
    r = api_client.get_allocation(orderid)
    assert r.status_code == 404
