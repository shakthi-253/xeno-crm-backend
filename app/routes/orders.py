from flask import Blueprint, jsonify, request
from app.database import get_db

orders_bp = Blueprint('orders', __name__)


@orders_bp.route('/orders', methods=['GET'])
def get_orders():
    db = get_db()
    limit       = int(request.args.get('limit', 100))
    customer_id = request.args.get('customer_id')

    query  = "SELECT * FROM orders WHERE 1=1"
    params = []

    if customer_id:
        query += " AND customer_id = ?"
        params.append(customer_id)

    query += " ORDER BY order_date DESC LIMIT ?"
    params.append(limit)

    rows = db.execute(query, params).fetchall()

    return jsonify({
        'orders': [dict(r) for r in rows],
        'total':  len(rows)
    })


@orders_bp.route('/orders/stats', methods=['GET'])
def order_stats():
    db = get_db()

    total_orders = db.execute(
        "SELECT COUNT(*) FROM orders"
    ).fetchone()[0]

    total_revenue = db.execute(
        "SELECT COALESCE(SUM(amount),0) FROM orders"
    ).fetchone()[0]

    return jsonify({
        'total_orders':  total_orders,
        'total_revenue': round(total_revenue, 2)
    })