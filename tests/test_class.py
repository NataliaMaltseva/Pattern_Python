class BatchAdded:
    alpha = 8

    def get_sum(self, s1: int, s2: int):
        return s1+s2+self.alpha

class BatchAllocated:
    def __init__(self):
        self.delta = 7
        
    def get_sum(self, s1: int, s2: int):
        return s1+s2+self.delta

commands = {
    'add_batch': BatchAdded().get_sum
}

handler = commands['add_batch']
print(handler(5,6))

injected_handler = lambda s1: handler(s1, 3)

print(injected_handler(3))
