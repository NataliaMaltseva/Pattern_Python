import abc
import logging
import json
import redis
from typing import asdict

import config
from allocation.domain import events


class AbstractPublisher(abc.ABC):
    @abc.abstractmethod
    def publish(self, channel, event):
        raise NotImplemented

class RedisPublisher(AbstractPublisher):
    def __init__(self):
        self.r = redis.Redis(**config.get_redis_host_and_port())
    
    def publish(self, channel, event):
        self.r.publish(channel, json.dumps(asdict(event)))
