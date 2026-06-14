from flask import Blueprint, jsonify, request
from app.database import get_db

analytics_bp = Blueprint('analytics', __name__)


@analytics_bp.route('/analytics/overview', methods=['GET'])
def get_overview():
    db = get_db()

    total_revenue = db.execute(
        "SELECT COALESCE(SUM(amount),0) FROM orders"
    ).fetchone()[0]

    revenue_month = db.execute("""
        SELECT COALESCE(SUM(amount),0) FROM orders
        WHERE order_date >= date('now','start of month')
    """).fetchone()[0]

    total_campaigns = db.execute(
        "SELECT COUNT(*) FROM campaigns"
    ).fetchone()[0]

    active_campaigns = db.execute(
        "SELECT COUNT(*) FROM campaigns WHERE status='running'"
    ).fetchone()[0]

    revenue_trend = db.execute("""
        SELECT
            strftime('%Y-%m', order_date) AS month,
            ROUND(SUM(amount),2)          AS revenue,
            COUNT(*)                       AS orders
        FROM orders
        WHERE order_date >= date('now','-6 months')
        GROUP BY month
        ORDER BY month
    """).fetchall()

    category_breakdown = db.execute("""
        SELECT
            category,
            ROUND(SUM(amount),2) AS revenue,
            COUNT(*)              AS orders
        FROM orders
        GROUP BY category
        ORDER BY revenue DESC
    """).fetchall()

    campaign_perf = db.execute("""
        SELECT
            c.name,
            c.channel,
            c.status,
            COUNT(comm.comm_id) AS sent,
            SUM(CASE WHEN comm.status IN
                ('delivered','opened','clicked')
                THEN 1 ELSE 0 END) AS delivered,
            SUM(CASE WHEN comm.status IN
                ('opened','clicked')
                THEN 1 ELSE 0 END) AS opened,
            SUM(CASE WHEN comm.status='clicked'
                THEN 1 ELSE 0 END) AS clicked,
            SUM(CASE WHEN comm.status='failed'
                THEN 1 ELSE 0 END) AS failed
        FROM campaigns c
        LEFT JOIN communications comm
            ON c.campaign_id = comm.campaign_id
        GROUP BY c.campaign_id
        ORDER BY c.created_at DESC
        LIMIT 10
    """).fetchall()

    return jsonify({
        'total_revenue':      round(total_revenue, 2),
        'revenue_this_month': round(revenue_month, 2),
        'total_campaigns':    total_campaigns,
        'active_campaigns':   active_campaigns,
        'revenue_trend': [
            {
                'month':   r['month'],
                'revenue': r['revenue'],
                'orders':  r['orders']
            }
            for r in revenue_trend
        ],
        'category_breakdown': [
            {
                'category': r['category'],
                'revenue':  r['revenue'],
                'orders':   r['orders']
            }
            for r in category_breakdown
        ],
        'campaign_performance': [
            {
                'name':      r['name'],
                'channel':   r['channel'],
                'status':    r['status'],
                'sent':      r['sent'] or 0,
                'delivered': r['delivered'] or 0,
                'opened':    r['opened'] or 0,
                'clicked':   r['clicked'] or 0,
                'failed':    r['failed'] or 0
            }
            for r in campaign_perf
        ]
    })


@analytics_bp.route(
    '/analytics/campaigns/<campaign_id>', methods=['GET']
)
def get_campaign_analytics(campaign_id):
    db = get_db()

    campaign = db.execute(
        "SELECT * FROM campaigns WHERE campaign_id = ?",
        (campaign_id,)
    ).fetchone()

    if not campaign:
        return jsonify({'error': 'Not found'}), 404

    f = db.execute("""
        SELECT
            COUNT(*)  AS total,
            SUM(CASE WHEN status != 'failed'
                THEN 1 ELSE 0 END)  AS sent,
            SUM(CASE WHEN status IN
                ('delivered','opened','clicked')
                THEN 1 ELSE 0 END)  AS delivered,
            SUM(CASE WHEN status IN
                ('opened','clicked')
                THEN 1 ELSE 0 END)  AS opened,
            SUM(CASE WHEN status='clicked'
                THEN 1 ELSE 0 END)  AS clicked,
            SUM(CASE WHEN status='failed'
                THEN 1 ELSE 0 END)  AS failed
        FROM communications
        WHERE campaign_id = ?
    """, (campaign_id,)).fetchone()

    total = f['total'] or 1

    return jsonify({
        'campaign': {
            'campaign_id': campaign['campaign_id'],
            'name':        campaign['name'],
            'channel':     campaign['channel'],
            'status':      campaign['status'],
            'launched_at': campaign['launched_at']
        },
        'funnel': {
            'total':         f['total'] or 0,
            'sent':          f['sent'] or 0,
            'delivered':     f['delivered'] or 0,
            'opened':        f['opened'] or 0,
            'clicked':       f['clicked'] or 0,
            'failed':        f['failed'] or 0,
            'delivery_rate': round(
                (f['delivered'] or 0) / total * 100, 1
            ),
            'open_rate': round(
                (f['opened'] or 0) / total * 100, 1
            ),
            'ctr': round(
                (f['clicked'] or 0) / total * 100, 1
            ),
            'failure_rate': round(
                (f['failed'] or 0) / total * 100, 1
            )
        }
    })