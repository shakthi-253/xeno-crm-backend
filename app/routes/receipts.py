from flask import Blueprint, jsonify, request
from app.database import get_db
import uuid
import json
from datetime import datetime

receipts_bp = Blueprint('receipts', __name__)

STATUS_ORDER = {
    'pending':   0,
    'sent':      1,
    'failed':    2,
    'delivered': 2,
    'opened':    3,
    'clicked':   4,
    'converted': 5
}


@receipts_bp.route('/receipts', methods=['POST'])
def receive_receipt():
    db      = get_db()
    data    = request.get_json()
    items   = data if isinstance(data, list) else [data]

    processed = 0
    errors    = 0

    for item in items:
        try:
            comm_id    = item.get('comm_id')
            event_type = item.get('event_type')

            if not comm_id or not event_type:
                errors += 1
                continue

            comm = db.execute(
                "SELECT * FROM communications WHERE comm_id = ?",
                (comm_id,)
            ).fetchone()

            if not comm:
                errors += 1
                continue

            # Log event
            db.execute("""
                INSERT INTO communication_events
                (event_id, comm_id, event_type, 
                 event_data, received_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                f"evt_{str(uuid.uuid4())[:8]}",
                comm_id,
                event_type,
                json.dumps(item.get('event_data', {})),
                datetime.now().isoformat()
            ))

            # Update status only if progressing forward
            curr = STATUS_ORDER.get(comm['status'], 0)
            new  = STATUS_ORDER.get(event_type, 0)

            if new > curr:
                db.execute("""
                    UPDATE communications
                    SET status = ?, updated_at = ?
                    WHERE comm_id = ?
                """, (
                    event_type,
                    datetime.now().isoformat(),
                    comm_id
                ))

            processed += 1

        except Exception as e:
            print(f"Receipt error: {e}")
            errors += 1

    db.commit()

    return jsonify({
        'processed': processed,
        'errors':    errors
    })