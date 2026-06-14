from flask import Blueprint, jsonify, request
from app.database import get_db
from app.services.ai_service import AICopilotService
from app.services.segmentation_service import SegmentationService

ai_bp = Blueprint('ai', __name__)


@ai_bp.route('/ai/copilot', methods=['POST'])
def ai_copilot():
    db   = get_db()
    data = request.get_json()
    goal = data.get('goal', '').strip()

    if not goal:
        return jsonify({'error': 'Goal is required'}), 400

    service = AICopilotService(db)
    result  = service.process_goal(goal)
    return jsonify(result)


@ai_bp.route('/ai/segment', methods=['POST'])
def ai_segment():
    db    = get_db()
    data  = request.get_json()
    query = data.get('query', '').strip()

    seg_service  = SegmentationService(db)

    # Start with rule-based parsing
    filter_rules = seg_service.parse_ai_query_to_rules(query)

    # Try Gemini for better results
    # Only use Gemini result if it returns something valid
    ai_service = AICopilotService(db)
    enhanced   = ai_service.parse_segment_query(query)

    if enhanced and isinstance(enhanced, dict) and len(enhanced) > 0:
        filter_rules = enhanced

    customers = seg_service.get_customers_for_segment(filter_rules)

    return jsonify({
        'query':             query,
        'filter_rules':      filter_rules,
        'customer_count':    len(customers),
        'customers':         customers,
        'customers_preview': customers[:5]
    })