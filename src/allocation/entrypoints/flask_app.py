from flask import Flask, jsonify, request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import config
from src.allocation.domain import model
from src.allocation.adapters import orm
from src.allocation.adapters import repository
from allocation.domain import events
from allocation.service_layer import messagebus, unit_of_work
from allocation import views

import allocation.service_layer.handlers as handlers

orm.start_mappers()
get_session = sessionmaker(bind = create_engine(config.get_postgres_uri()))
app = Flask(__name__)

@app.route("/allocate", method = ["POST"])
def allocate_endpoint():
    try:
        # создаем экземпляр объекта события
        event = events.AllocationRequired(
            request.json["orderid"], request.json["sku"],
            request.json["qty"]
        )
        # передаем его в шину сообщений, которая запускает привязанный метод из handlers.
        results = messagebus.handle(event,
                                    unit_of_work.SqlAlchemyUnitOfWork())
        batchref = results.pop(0)
    except handlers.InvalidSku as e:
        return jsonify({'message': str(e)}), 400
    
    return jsonify({'batchref': batchref}), 201

@app.route("/deallocate", method = ["POST"])
def deallocate_endpoint():
    session = get_session()
    repo = repository.SqlAlchemyRepository(session)
    line = model.OrderLine(
        request.json['orderid'],
        request.json['sku'],
        request.json['qty']
    )
    try:
        batchref = handlers.deallocate(line, repo, session)
    except (model.OutOfStock, handlers.InvalidSku) as e:
        return jsonify({'message': str(e)}), 400
    
    return jsonify({'batchref': batchref}), 201

@app.route("/allocations/<orderid>", method = ['GET'])
def allocations_view_endpoint(orderid):
    # работает с БД SqlAlchemy  через репозиторий 
    # (открываем сессию, создаем объект репозитория, добавляем, обновляет данные в репозитории)
    uow = unit_of_work.SqlAlchemyUnitOfWork()
    # 
    result = views.allocations(orderid, uow)
    if not result:
        return 'not found', 404
    return jsonify(result), 200

