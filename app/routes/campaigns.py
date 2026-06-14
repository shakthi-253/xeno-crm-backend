from flask import Blueprint, jsonify, request
from app.database import get_db
import uuid
import json
from datetime import datetime

campaigns_bp = Blueprint('campaigns', __name__)


@campaigns_bp.route('/campaigns', methods=['GET'])
def get_campaigns():
    db   = get_db()
    rows = db.execute("""
        SELECT
            c.*,
            s.name AS segment_name,
            COUNT(DISTINCT comm.comm_id) AS total_sent,
            SUM(CASE WHEN comm.status IN
                ('delivered','opened','clicked')
                THEN 1 ELSE 0 END)  AS delivered,
            SUM(CASE WHEN comm.status IN
                ('opened','clicked')
                THEN 1 ELSE 0 END)  AS opened,
            SUM(CASE WHEN comm.status = 'clicked'
                THEN 1 ELSE 0 END)  AS clicked,
            SUM(CASE WHEN comm.status = 'failed'
                THEN 1 ELSE 0 END)  AS failed
        FROM campaigns c
        LEFT JOIN segments s
            ON c.segment_id = s.segment_id
        LEFT JOIN communications comm
            ON c.campaign_id = comm.campaign_id
        GROUP BY c.campaign_id
        ORDER BY c.created_at DESC
    """).fetchall()

    campaigns = []
    for r in rows:
        sent = r['total_sent'] or 0
        campaigns.append({
            'campaign_id':        r['campaign_id'],
            'name':               r['name'],
            'segment_name':       r['segment_name'],
            'channel':            r['channel'],
            'status':             r['status'],
            'ai_generated':       bool(r['ai_generated']),
            'predicted_reach':    r['predicted_reach'],
            'predicted_conversion': r['predicted_conversion'],
            'created_at':         r['created_at'],
            'launched_at':        r['launched_at'],
            'stats': {
                'sent':         sent,
                'delivered':    r['delivered'] or 0,
                'opened':       r['opened'] or 0,
                'clicked':      r['clicked'] or 0,
                'failed':       r['failed'] or 0,
                'delivery_rate': (
                    round((r['delivered'] or 0) / sent * 100, 1)
                    if sent > 0 else 0
                ),
                'open_rate': (
                    round((r['opened'] or 0) / sent * 100, 1)
                    if sent > 0 else 0
                ),
                'ctr': (
                    round((r['clicked'] or 0) / sent * 100, 1)
                    if sent > 0 else 0
                )
            }
        })

    return jsonify({'campaigns': campaigns})


@campaigns_bp.route('/campaigns', methods=['POST'])
def create_campaign():
    db   = get_db()
    data = request.get_json()

    campaign_id = f"camp_{str(uuid.uuid4())[:8]}"

    db.execute("""
        INSERT INTO campaigns
        (campaign_id, name, segment_id, channel,
         message_template, status, ai_generated,
         ai_reasoning, predicted_reach, predicted_conversion)
        VALUES (?, ?, ?, ?, ?, 'draft', ?, ?, ?, ?)
    """, (
        campaign_id,
        data['name'],
        data.get('segment_id'),
        data['channel'],
        data['message_template'],
        1 if data.get('ai_generated') else 0,
        json.dumps(data.get('ai_reasoning', {})),
        data.get('predicted_reach'),
        data.get('predicted_conversion')
    ))
    db.commit()

    return jsonify({
        'campaign_id': campaign_id,
        'message':     'Campaign created'
    }), 201


@campaigns_bp.route(
    '/campaigns/<campaign_id>/launch', methods=['POST']
)
def launch_campaign(campaign_id):
    from app.services.campaign_service import CampaignService
    db  = get_db()

    campaign = db.execute(
        "SELECT * FROM campaigns WHERE campaign_id = ?",
        (campaign_id,)
    ).fetchone()

    if not campaign:
        return jsonify({'error': 'Not found'}), 404

    if campaign['status'] != 'draft':
        return jsonify({'error': 'Already launched'}), 400

    service = CampaignService(db)
    result  = service.launch_campaign(campaign_id)

    return jsonify(result)