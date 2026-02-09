# сквозной тест для модели "издатель/подписчик"
import json
import pytest
from tenacity import Retrying, RetryError, stop_after_delay
from . import api_client, redis_client
from random_refs import random_batchref, random_orderid, random_sku, random_suffix


def test_change_batch_quantity_leading_to_reallocation():
    # начнем с 2 партий и заказа, размещенного в одной из них
    orderid, sku = random_orderid(), random_sku()
    earlier_batch, later_batch = random_batchref('old'), random_batchref('newer')
    # Обертка для вызова request.post. Отправка запроса для добавления партии товара
    api_client.post_to_add_batch(earlier_batch, sku, qty=10, eta='2011-01-02')
    # отправка запроса для размещения заказа
    response = api_client.post_to_allocate(orderid, sku, 10)

    assert response.json()['batchref'] == earlier_batch
    # прослушиваем канал line_allocated для повторного размещения заказа
    subscription = redis_client.subscribe_to('line_allocated')

    # изменить количество товара в размещенной партии, чтобы оно было меньше, чем в заказе
    redis_client.publish_message('change_batch_quantity', {'batchref':earlier_batch,'qty':5})

    # подождем до тех пор пока мы не увидим сообщение о повторном размещении заказа
    message = []
    for attempt in Retrying(stop = stop_after_delay(3), reraise=True):
        with attempt:
            message = subscription.get_message(timeout=1)

            if message:
                message.append(message)
                print(message)
            data = json.loads(message[-1]['data'])

            assert data['orderid'] == orderid
            assert data['batchref'] == later_batch

