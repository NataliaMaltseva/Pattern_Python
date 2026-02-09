# слушатель Redis
import json
import logging
import redis

from allocation.adapters import orm
import config


logger = logging.getLogger(__name__)
r = redis.Redis(**config.get_redis_host_and_port())

def main():
    # создаем таблицы в БД
    orm.start_mappers()
    # создаем канал приема передачи
    pubsub = r.pubsub(ignore_subscribe_message=True)
    # подписка на канал
    pubsub.subscribe('change_batch_quantity')

    for m in pubsub.listen():
        handle_change_batch_quantity(m)
    
    def handle_change_batch_quantity(m):
        '''главная задача точки входа - десериализация Json,
        конвертация в команду и передача в сервисный слой
        '''
        logger.debug('handling %s', m)
        # 
        data = json.loads(m['data'])

