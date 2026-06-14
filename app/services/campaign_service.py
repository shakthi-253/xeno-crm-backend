import uuid
import json
import requests
import threading
from datetime import datetime
from typing import Dict
from app.services.segmentation_service import SegmentationService
import os

CHANNEL_SERVICE_URL = os.getenv(
    'CHANNEL_SERVICE_URL', 'http://localhost:5001'
)
CRM_BASE_URL = os.getenv(
    'CRM_BASE_URL', 'http://localhost:5000'
)


class CampaignService:

    def __init__(self, db):
        self.db = db

    def personalize_message(
        self, template: str, customer: Dict
    ) -> str:
        msg = template
        msg = msg.replace(
            '{name}', customer.get('name', 'Valued Customer')
        )
        msg = msg.replace(
            '{city}', customer.get('city', '')
        )
        return msg

    def launch_campaign(self, campaign_id: str) -> Dict:
        campaign = self.db.execute(
            "SELECT * FROM campaigns WHERE campaign_id = ?",
            (campaign_id,)
        ).fetchone()

        if not campaign:
            return {'error': 'Campaign not found'}

        if campaign['segment_id']:
            segment = self.db.execute(
                "SELECT * FROM segments WHERE segment_id = ?",
                (campaign['segment_id'],)
            ).fetchone()

            filter_rules = json.loads(segment['filter_rules'])
            seg_service  = SegmentationService(self.db)
            customers    = seg_service.get_customers_for_segment(
                filter_rules
            )
        else:
            return {'error': 'No segment attached'}

        if not customers:
            return {'error': 'No customers in segment'}

        comm_records = []
        for customer in customers:
            comm_id = f"comm_{str(uuid.uuid4())[:8]}"
            msg = self.personalize_message(
                campaign['message_template'], customer
            )

            self.db.execute("""
                INSERT INTO communications
                (comm_id, campaign_id, customer_id,
                 channel, message, status, sent_at)
                VALUES (?, ?, ?, ?, ?, 'sent', ?)
            """, (
                comm_id,
                campaign_id,
                customer['customer_id'],
                campaign['channel'],
                msg,
                datetime.now().isoformat()
            ))

            comm_records.append({
                'comm_id':     comm_id,
                'customer_id': customer['customer_id'],
                'name':        customer['name'],
                'email':       customer['email'],
                'phone':       customer.get('phone', ''),
                'channel':     campaign['channel'],
                'message':     msg
            })

        self.db.execute("""
            UPDATE campaigns
            SET status = 'running', launched_at = ?
            WHERE campaign_id = ?
        """, (datetime.now().isoformat(), campaign_id))

        self.db.commit()

        # Get DB path from environment for thread safety
        db_path = os.path.abspath('xeno_crm.db')

        def send_to_channel():
            try:
                payload = {
                    'campaign_id':    campaign_id,
                    'channel':        campaign['channel'],
                    'communications': comm_records,
                    'callback_url': (
                        f"{CRM_BASE_URL}/api/receipts"
                    )
                }
                requests.post(
                    f"{CHANNEL_SERVICE_URL}/send",
                    json=payload,
                    timeout=30
                )
            except Exception as e:
                print(f"Channel service error: {e}")
                try:
                    import sqlite3
                    conn = sqlite3.connect(db_path)
                    conn.execute("""
                        UPDATE communications
                        SET status = 'failed'
                        WHERE campaign_id = ?
                        AND status = 'sent'
                    """, (campaign_id,))
                    conn.commit()
                    conn.close()
                except Exception as db_err:
                    print(f"DB fallback error: {db_err}")

        t = threading.Thread(
            target=send_to_channel, daemon=True
        )
        t.start()

        return {
            'campaign_id':        campaign_id,
            'status':             'running',
            'customers_targeted': len(customers),
            'message': (
                f'Campaign launched for {len(customers)} customers'
            )
        }