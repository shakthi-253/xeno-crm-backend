from flask import Blueprint, jsonify, request
from app.database import get_db
from app.services.segmentation_service import SegmentationService
import uuid
import json

segments_bp = Blueprint('segments', __name__)


@segments_bp.route('/segments', methods=['GET'])
def get_segments():
    db   = get_db()
    rows = db.execute(
        "SELECT * FROM segments ORDER BY created_at DESC"
    ).fetchall()

    return jsonify({
        'segments': [
            {
                'segment_id':    r['segment_id'],
                'name':          r['name'],
                'description':   r['description'],
                'filter_type':   r['filter_type'],
                'filter_rules':  json.loads(r['filter_rules']),
                'customer_count': r['customer_count'],
                'ai_query':      r['ai_query'],
                'created_at':    r['created_at']
            }
            for r in rows
        ]
    })


@segments_bp.route('/segments', methods=['POST'])
def create_segment():
    db   = get_db()
    data = request.get_json()

    segment_id   = f"seg_{str(uuid.uuid4())[:8]}"
    name         = data.get('name', 'Untitled Segment')
    filter_type  = data.get('filter_type', 'manual')
    filter_rules = data.get('filter_rules', {})
    ai_query     = data.get('ai_query')
    description  = data.get('description', '')

    service   = SegmentationService(db)
    customers = service.get_customers_for_segment(filter_rules)
    count     = len(customers)

    db.execute("""
        INSERT INTO segments
        (segment_id, name, description, filter_type,
         filter_rules, customer_count, ai_query)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        segment_id, name, description,
        filter_type, json.dumps(filter_rules),
        count, ai_query
    ))
    db.commit()

    return jsonify({
        'segment_id':    segment_id,
        'name':          name,
        'customer_count': count,
        'message': f'Segment created with {count} customers'
    }), 201


@segments_bp.route('/segments/preview', methods=['POST'])
def preview_segment():
    db   = get_db()
    data = request.get_json()
    filter_rules = data.get('filter_rules', {})

    service   = SegmentationService(db)
    customers = service.get_customers_for_segment(filter_rules)

    return jsonify({
        'customer_count':   len(customers),
        'customers':        customers,
        'customers_preview': customers[:5]
    })


@segments_bp.route(
    '/segments/<segment_id>/customers', methods=['GET']
)
def get_segment_customers(segment_id):
    db  = get_db()
    seg = db.execute(
        "SELECT * FROM segments WHERE segment_id = ?",
        (segment_id,)
    ).fetchone()

    if not seg:
        return jsonify({'error': 'Not found'}), 404

    service   = SegmentationService(db)
    customers = service.get_customers_for_segment(
        json.loads(seg['filter_rules'])
    )

    return jsonify({
        'segment_id':    segment_id,
        'customer_count': len(customers),
        'customers':      customers
    })