from flask import Blueprint, jsonify, request
from app.database import get_db

customers_bp = Blueprint('customers', __name__)


@customers_bp.route('/customers', methods=['GET'])
def get_customers():
    db = get_db()
    page   = int(request.args.get('page', 1))
    limit  = int(request.args.get('limit', 50))
    city   = request.args.get('city')
    search = request.args.get('search')
    offset = (page - 1) * limit

    query = """
        SELECT
            c.*,
            COUNT(o.order_id)           AS total_orders,
            COALESCE(SUM(o.amount), 0)  AS total_spent,
            MAX(o.order_date)            AS last_purchase_date
        FROM customers c
        LEFT JOIN orders o ON c.customer_id = o.customer_id
        WHERE 1=1
    """
    params = []

    if city:
        query += " AND c.city = ?"
        params.append(city)
    if search:
        query += " AND (c.name LIKE ? OR c.email LIKE ?)"
        params.extend([f'%{search}%', f'%{search}%'])

    query += " GROUP BY c.customer_id"

    total = db.execute(
        f"SELECT COUNT(*) FROM ({query})", params
    ).fetchone()[0]

    query += " ORDER BY total_spent DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    rows = db.execute(query, params).fetchall()

    return jsonify({
        'customers': [
            {
                'customer_id':        r['customer_id'],
                'name':               r['name'],
                'email':              r['email'],
                'phone':              r['phone'],
                'age':                r['age'],
                'gender':             r['gender'],
                'city':               r['city'],
                'signup_date':        r['signup_date'],
                'total_orders':       r['total_orders'],
                'total_spent':        round(r['total_spent'], 2),
                'last_purchase_date': r['last_purchase_date']
            }
            for r in rows
        ],
        'total': total,
        'page':  page,
        'limit': limit
    })


@customers_bp.route('/customers/stats', methods=['GET'])
def get_customer_stats():
    db = get_db()

    total = db.execute(
        "SELECT COUNT(*) FROM customers"
    ).fetchone()[0]

    new_month = db.execute("""
        SELECT COUNT(*) FROM customers
        WHERE signup_date >= date('now','start of month')
    """).fetchone()[0]

    active = db.execute("""
        SELECT COUNT(DISTINCT customer_id) FROM orders
        WHERE order_date >= date('now','-30 days')
    """).fetchone()[0]

    inactive = db.execute("""
        SELECT COUNT(*) FROM customers c
        WHERE c.customer_id NOT IN (
            SELECT DISTINCT customer_id FROM orders
            WHERE order_date >= date('now','-45 days')
        )
    """).fetchone()[0]

    growth = db.execute("""
        SELECT
            strftime('%Y-%m', signup_date) AS month,
            COUNT(*) AS new_customers
        FROM customers
        WHERE signup_date >= date('now','-6 months')
        GROUP BY month
        ORDER BY month
    """).fetchall()

    city_data = db.execute("""
        SELECT city, COUNT(*) AS count
        FROM customers
        GROUP BY city
        ORDER BY count DESC
        LIMIT 10
    """).fetchall()

    return jsonify({
        'total_customers':   total,
        'new_this_month':    new_month,
        'active_customers':  active,
        'inactive_customers': inactive,
        'growth_trend': [
            {'month': r['month'], 'count': r['new_customers']}
            for r in growth
        ],
        'city_distribution': [
            {'city': r['city'], 'count': r['count']}
            for r in city_data
        ]
    })