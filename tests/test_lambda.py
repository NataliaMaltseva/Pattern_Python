import inspect

def handler(message: int, uow: int):
    return message*uow

deps = {'uow': 5}

# функция с частично подставленными параметрами
event = lambda message: handler(message, **deps)

print(event(4))