from flask import Flask, jsonify, request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import config
from model import model
from repository import orm
from repository import repository

orm.start_mappers()
get_session = sessionmaker(bind = create_engine(config.get_postgres_uri()))
app = Flask(__name__)

@app.route("/allocate", method = ["POST"])
def allocate_endpoint():
    session = get_session()
    batches = repository.SqlAlchemyRepository(session).list()
    line = model.OrderLine(
        request.json['orderid'],
        request.json['sku'],
        request.json['qty']
    )

    batchref = model.allocate(line, batches)

    return jsonify({'batchref': batches}), 201
