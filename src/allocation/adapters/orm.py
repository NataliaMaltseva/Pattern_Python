from sqlalchemy import Column, ForeignKey, Integer, String, MetaData, Table, Date
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, mapper

from allocation.domain import model

# контейнер который содержит все таблицы, схемы и тд БД
metadata = MetaData()

order_lines = Table(
    "order_lines",
    metadata,
    Column("id", Integer, primary_key = True, autoincrement = True), 
    Column("sku", String(255)),
    Column("qty",Integer, nullable=False),
    Column("orderid",String(255))
)

batches = Table(
    "batches",
    metadata,
    Column("id", Integer, primary_key = True, autoincrement = True),
    Column("reference", String(255)),
    Column("sku", ForeignKey("products.sku")),
    Column("_purchased_quantity", Integer, nullable = False),
    Column("eta", Date, nullable = True)
)

products = Table(
    "products",
    metadata,
    Column("sku",String(255),primary_key = True),
    Column("version_number",Integer,nullable=False,server_default="0")
)

allocations = Table(
    "allocations",
    metadata,
    Column("id", Integer, primary_key = True, autoincrement = True),
    Column("orderline_id", ForeignKey("order_lines.id")),
    Column("batch_id", ForeignKey("batches.id"))
)

allocations_view = Table(
    'allocations_view',
    metadata,
    Column('orderid', String(255)),
    Column('sku', String(255)),
    Column('batchref', String(255))
)

def start_mappers():
    '''запускаем контейнеры'''
    lines_mapper = mapper(model.OrderLine,order_lines)
    batches_mapper = mapper(
        model.Batch,
        batches,    
        properties = {
            "_allocations":
            relationship(
                lines_mapper,
                secondary = allocations,
                collection_class = set
            )
        }
    )
    mapper(
    model.Product,
    products,
    properties = {
        "batches": relationship(batches_mapper)
    },
    )

