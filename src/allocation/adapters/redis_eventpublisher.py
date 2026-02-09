import logging
import json
import redis


import config
from allocation.domain import events


r = redis.Redis(**config.get_redis_host_and_port())

def publish(channel, event: events.Event):
    '''конвертировать события предметной области в публичные события'''
    logging.debug('publish: channel=%s, event=%s',channel, event)
    r.publish(channel, json.dumps(asdict(event)))
