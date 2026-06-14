from flask import Flask
from flask_cors import CORS
from app.database import init_db
from app.routes.customers import customers_bp
from app.routes.orders import orders_bp
from app.routes.segments import segments_bp
from app.routes.campaigns import campaigns_bp
from app.routes.send import send_bp
from app.routes.receipts import receipts_bp
from app.routes.analytics import analytics_bp
from app.routes.ai_copilot import ai_bp


def create_app():
    app = Flask(__name__)
    CORS(app, origins="*")

    app.config.from_object('app.config.Config')

    init_db(app)

    app.register_blueprint(customers_bp, url_prefix='/api')
    app.register_blueprint(orders_bp,    url_prefix='/api')
    app.register_blueprint(segments_bp,  url_prefix='/api')
    app.register_blueprint(campaigns_bp, url_prefix='/api')
    app.register_blueprint(send_bp,      url_prefix='/api')
    app.register_blueprint(receipts_bp,  url_prefix='/api')
    app.register_blueprint(analytics_bp, url_prefix='/api')
    app.register_blueprint(ai_bp,        url_prefix='/api')

    @app.route('/health')
    def health():
        return {'status': 'ok', 'service': 'xeno-crm'}

    return app