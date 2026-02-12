from flask import Flask, jsonify, request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import config
from src.allocation.domain import model
from src.allocation.adapters import orm
from src.allocation.adapters import repository
from allocation.domain import events, commands
from allocation.service_layer import messagebus, unit_of_work
from allocation import bootstrap, views

import allocation.service_layer.handlers as handlers

app = Flask(__name__)
# начальная инициализации: orm, uow
bus = bootstrap.bootstrap()
get_session = sessionmaker(bind = create_engine(config.get_postgres_uri()))

@app.route("/add_batch", method = ["POST"])
def add_batch():
    cmd = commands.CreateBatch(
        request.json['ref'], request.json['sku'],
        request.json['qty'], eta
    )
    bus.handle(cmd)

    return 'OK', 201

@app_route("/allocate", method=["POST"])
def allocate_endpoint():
    try:
        cmd = commands.Allocate(
            request.json["orderid"], request.json["sku"], request.json["qty"]
        )
        bus.handle(cmd)
    except InvalidSku as e:
        return jsonify({'message': str(e)}), 400
    
    return "OK", 202

@app.route("/deallocate", method = ["POST"])
def deallocate_endpoint():
    try:
        cmd = commands.Deallocate(
            request.json["orderid"], request.json["sku"], request.json["qty"]
        )
        bus.handle(cmd)
    except InvalidSku as e:
        return jsonify({'message': str(e)}), 400
    
    return "OK", 202

# чтение модели
@app.route("/allocations/<orderid>", method = ['GET'])
def allocations_view_endpoint(orderid):
    result = views.allocations(orderid, bus.now)
    if not result:
        return "not found", 404
    return jsonify(result), 200

