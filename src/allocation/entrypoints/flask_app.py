from flask import Flask, jsonify, request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import config
from src.allocation.domain import model
from src.allocation.adapters import orm
from src.allocation.adapters import repository
import src.allocation.service_layer.services as services

orm.start_mappers()
get_session = sessionmaker(bind = create_engine(config.get_postgres_uri()))
app = Flask(__name__)

@app.route("/allocate", method = ["POST"])
def allocate_endpoint():
    session = get_session()
    repo = repository.SqlAlchemyRepository(session)
    line = model.OrderLine(
        request.json['orderid'],
        request.json['sku'],
        request.json['qty']
    )
    try:
        batchref = services.allocate(line, repo, session)
    except (model.OutOfStock, services.InvalidSku) as e:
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
        batchref = services.deallocate(line, repo, session)
    except (model.OutOfStock, services.InvalidSku) as e:
        return jsonify({'message': str(e)}), 400
    
    return jsonify({'batchref': batchref}), 201
