from flask import Blueprint, jsonify, request
from app.database import get_db

send_bp = Blueprint('send_route', __name__)


@send_bp.route('/seed', methods=['POST'])
def seed_database():
    """Endpoint to trigger database seeding"""
    try:
        from app.seed.seed_data import generate_seed_data
        generate_seed_data()
        return jsonify({
            'message': 'Database seeded successfully'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500