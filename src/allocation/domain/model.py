from dataclasses import dataclass
from datetime import date
from typing import Optional

from allocation.domain import events

@dataclass(unsafe_hash=True)
class OrderLine:
    orderid: str
    sku: str
    qty: int

# Batches - Партии. Отдел закупок заказывает малые партии товаров. 
# У каждой партии есть артикул, описание, шт.
class Batch():
    def __init__(self, ref: str, sku: str, qty: int, eta: Optional[date]):
        self.reference: str = ref
        self.sku: str = sku
        self._purchased_quantity: int = qty
        self.eta: date = eta
        self._allocations = set()
    
    def allocate(self, line: OrderLine):
        """метод только складывает данные 
        о заказе (в виде объекта OrderLine)
        во внутреннее свойство _allocation, остальное делает service_layer.
        """
        if self.can_allocate(line):
            self._allocations.add(line)

    def can_allocate(self, line: OrderLine) -> bool:
        return self.available_quantity>=line.qty and self.sku==line.sku
    
    def deallocate(self, line: OrderLine):
        if line in self._allocations:
            # удаляем заказ из списка
            self._allocations.remove(line)            
    
    def deallocate_one(self) -> OrderLine:
        return self._allocations.pop()

    @property
    def allocated_quantity(self) -> int:
        return sum(line.qty for line in self._allocations)
    
    @property
    def available_quantity(self) -> int:
        return self._purchased_quantity - self.allocated_quantity
    
    @property
    def available_allocations(self) -> set:
        return self._allocations

    def __eq__(self, other):
        if not isinstance(other, Batch):
            return False        
        return other.reference == self.reference
    
    def __hash__(self):
        return hash(self.reference)
    
    def __gt__(self, other):
        ''' для оператора больше >'''
        if self.eta is None:
            return False
    
        if other.eta is None:
            return True
        
        return self.eta > other.eta

class Product():
    def __init__(self, sku: str, batches: list[Batch], version_number: int = 0):
        self.sku: str = sku
        self.batches: list = batches
        self.version_number: int = version_number
        self.events = []

    def allocate(self, line: OrderLine) -> str:
        """
        Поиск партии для размещения заказа,
        добавлении заказа в объект партии,
        создание объекта события заказ размещен,
        возврат ссылки на партию, где заказ размещен, либо события "нет такой партии" 
        
        :param self: Description
        :param line: Description
        :type line: OrderLine
        :return: Description
        :rtype: str
        """

        try:
            batch = next(b for b in sorted(self.batches) if b.can_allocate(line))
            batch.allocate(line)
            self.version_number+=1
            self.events.append(events.Allocated(
                orderid = line.orderid,
                sku = line.sku,
                qty = line.qty,
                batchref = batch.reference
            ))
            return batch.reference
        except StopIteration:
            self.events.append(events.OutOfStock(sku=line.sku))
            return None

    def deallocate(self, line: OrderLine) -> str:
        '''удаляем заказ из объекта партии, в БД фиксируем изменения '''
        try:
            batch = next(b for b in sorted(self.batches) if line in b.available_allocations)
            batch.deallocate(line)
            return batch.reference
        except StopIteration:
            self.events.append(events.OutOfStock(sku=line.sku))
            return None

    def change_batch_quantity(self, ref: str, qty: int):
        batch = next(b for b in self.batches if b.reference == ref)
        batch._purchased_quantity = qty
        while batch.available_quantity < 0:
            line = batch.deallocate_one()
            self.events.append(
                events.AllocationRequired(line.orderid, line.sku, line.qty)
            )