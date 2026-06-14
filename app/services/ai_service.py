import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional

class AICopilotService:

    def __init__(self, db):
        self.db = db
        self.gemini_key = os.getenv('GEMINI_API_KEY', 'AIzaSyCV3wJMeB19pHF9n9y85FfKAPWIKAHHnRw')
        self.has_gemini = bool(self.gemini_key)

        if self.has_gemini:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.gemini_key)
                self.model = genai.GenerativeModel('gemini-1.5-flash')
                print("Gemini AI connected successfully")
            except Exception as e:
                print(f"Gemini setup failed: {e}")
                self.has_gemini = False

    def process_goal(self, goal: str) -> Dict:
        if self.has_gemini:
            try:
                return self._process_with_gemini(goal)
            except Exception as e:
                print(f"Gemini failed: {e}. Using simulation.")
                return self._process_with_simulation(goal)
        return self._process_with_simulation(goal)

    def _get_data_stats(self) -> Dict:
        now = datetime.now()

        total_customers = self.db.execute(
            "SELECT COUNT(*) FROM customers"
        ).fetchone()[0]

        cutoff_45 = (
            now - timedelta(days=45)
        ).strftime('%Y-%m-%d')

        inactive_count = self.db.execute("""
            SELECT COUNT(*) FROM customers
            WHERE customer_id NOT IN (
                SELECT DISTINCT customer_id FROM orders
                WHERE order_date >= ?
            )
        """, (cutoff_45,)).fetchone()[0]

        cutoff_30 = (
            now - timedelta(days=30)
        ).strftime('%Y-%m-%d')
        cutoff_60 = (
            now - timedelta(days=60)
        ).strftime('%Y-%m-%d')

        churn_risk_count = self.db.execute("""
            SELECT COUNT(DISTINCT customer_id) FROM orders
            WHERE order_date BETWEEN ? AND ?
            AND customer_id NOT IN (
                SELECT DISTINCT customer_id FROM orders
                WHERE order_date > ?
            )
        """, (cutoff_60, cutoff_30, cutoff_30)).fetchone()[0]

        active_count = self.db.execute("""
            SELECT COUNT(DISTINCT customer_id) FROM orders
            WHERE order_date >= ?
        """, (cutoff_30,)).fetchone()[0]

        high_value_count = max(1, int(total_customers * 0.2))

        top_cats = self.db.execute("""
            SELECT category FROM orders
            GROUP BY category
            ORDER BY SUM(amount) DESC
            LIMIT 3
        """).fetchall()

        top_cities = self.db.execute("""
            SELECT city FROM customers
            GROUP BY city
            ORDER BY COUNT(*) DESC
            LIMIT 3
        """).fetchall()

        return {
            'total_customers':  total_customers,
            'inactive_count':   inactive_count,
            'churn_risk_count': churn_risk_count,
            'active_count':     active_count,
            'high_value_count': high_value_count,
            'top_categories':   [r[0] for r in top_cats],
            'top_cities':       [r[0] for r in top_cities],
        }

    def _process_with_gemini(self, goal: str) -> Dict:
        stats = self._get_data_stats()

        prompt = f"""
You are an AI marketing strategist for a D2C fashion brand in India.

Real customer data:
- Total customers: {stats['total_customers']}
- Inactive (45+ days no purchase): {stats['inactive_count']}
- High-value customers (top 20%): {stats['high_value_count']}
- Churn risk (30-60 days silent): {stats['churn_risk_count']}
- Active last 30 days: {stats['active_count']}
- Top categories: {stats['top_categories']}
- Top cities: {stats['top_cities']}

Marketing Goal: "{goal}"

Respond with ONLY a valid JSON object. No markdown, no explanation.
Use exactly this structure:

{{
  "agents": {{
    "strategist": {{
      "strategy": "describe the campaign strategy",
      "campaign_type": "reengagement or loyalty or churn_prevention or welcome or repeat_purchase",
      "reasoning": "why this strategy for this goal",
      "status": "completed"
    }},
    "audience": {{
      "segment_name": "name of the target segment",
      "estimated_reach": 150,
      "filter_rules": {{"inactive_days": 45}},
      "reasoning": "why this audience",
      "characteristics": ["characteristic 1", "characteristic 2"],
      "status": "completed"
    }},
    "copywriter": {{
      "subject_line": "email subject or opening line",
      "message": "Hi {{name}}! Full message here with emoji",
      "cta": "Call to action text",
      "reasoning": "why this message works",
      "status": "completed"
    }},
    "channel": {{
      "recommended_channel": "whatsapp",
      "reasoning": "why this channel",
      "open_rate_estimate": 95,
      "status": "completed"
    }},
    "insights": {{
      "expected_conversion_rate": 6.2,
      "expected_revenue": 45000,
      "confidence": "high",
      "risk_factors": ["risk 1", "risk 2"],
      "status": "completed"
    }}
  }},
  "campaign": {{
    "name": "Campaign name",
    "goal": "{goal}",
    "channel": "whatsapp",
    "message_template": "Hi {{name}}! Full message here",
    "filter_rules": {{"inactive_days": 45}},
    "predicted_reach": 150,
    "predicted_conversion": 6.2,
    "ai_reasoning": {{
      "intent": "reengagement",
      "strategy": "brief strategy",
      "channel_choice": "why this channel"
    }}
  }}
}}
"""

        response = self.model.generate_content(prompt)
        text = response.text.strip()

        # Clean up response if it has markdown
        if text.startswith('```'):
            text = text.split('```')[1]
            if text.startswith('json'):
                text = text[4:]
        if text.endswith('```'):
            text = text[:-3]

        result = json.loads(text.strip())
        result['goal'] = goal
        result['powered_by'] = 'gemini'
        return result

    def _process_with_simulation(self, goal: str) -> Dict:
        goal_lower = goal.lower()
        stats = self._get_data_stats()

        # Detect intent from keywords
        if any(w in goal_lower for w in [
            'inactive', 'lapsed', 'bring back',
            'not purchased', "haven't", 'miss', 'back'
        ]):
            intent = 'reengagement'
        elif any(w in goal_lower for w in [
            'high value', 'vip', 'premium', 'loyal', 'top'
        ]):
            intent = 'loyalty'
        elif any(w in goal_lower for w in [
            'churn', 'at risk', 'losing', 'leaving'
        ]):
            intent = 'churn_prevention'
        elif any(w in goal_lower for w in [
            'new', 'welcome', 'onboard', 'first time'
        ]):
            intent = 'welcome'
        elif any(w in goal_lower for w in [
            'repeat', 'purchase again', 'buy again', 'upsell'
        ]):
            intent = 'repeat_purchase'
        else:
            intent = 'general'

        configs = {
            'reengagement': {
                'filter_rules':   {'inactive_days': 45},
                'channel':        'whatsapp',
                'reach':          stats['inactive_count'],
                'conversion':     6.2,
                'segment_name':   'Inactive Customers (45+ days)',
                'strategy':       'Win-back campaign targeting silent customers',
                'message': (
                    "Hi {name}! We miss you 💙\n\n"
                    "It's been a while. Come back and explore "
                    "our latest collection!\n\n"
                    "🎁 Use code COMEBACK20 for 20% OFF.\n\n"
                    "Shop now → xeno.shop/comeback"
                ),
                'subject':        "We miss you — here's 20% OFF to come back",
                'cta':            "Shop Now & Save 20%",
                'reasoning':      "Inactive customers respond well to win-back offers with discounts.",
                'channel_reason': "WhatsApp delivers 95%+ open rates for re-engagement.",
                'risk_factors': [
                    'Discount may attract low-intent shoppers',
                    'Send on weekday mornings for best results'
                ],
                'revenue_mult':   850
            },
            'loyalty': {
                'filter_rules':   {'high_value': True},
                'channel':        'whatsapp',
                'reach':          stats['high_value_count'],
                'conversion':     12.5,
                'segment_name':   'High-Value VIP Customers',
                'strategy':       'VIP loyalty reward campaign',
                'message': (
                    "Hi {name}, you're one of our most valued "
                    "customers! 🌟\n\n"
                    "Enjoy exclusive early access + FREE express shipping.\n\n"
                    "Your VIP link → xeno.shop/vip"
                ),
                'subject':        "Your VIP early access is here 🌟",
                'cta':            "Access VIP Collection",
                'reasoning':      "Top 20% customers generate 60%+ of revenue. Reward them.",
                'channel_reason': "VIP customers prefer personal WhatsApp messages.",
                'risk_factors': [
                    'Exclusivity must feel genuine not automated'
                ],
                'revenue_mult':   4200
            },
            'churn_prevention': {
                'filter_rules':   {'churn_risk': True},
                'channel':        'email',
                'reach':          stats['churn_risk_count'],
                'conversion':     8.1,
                'segment_name':   'At-Risk Customers (30-60 days)',
                'strategy':       'Early intervention before permanent churn',
                'message': (
                    "Hi {name},\n\n"
                    "We noticed you haven't visited recently.\n\n"
                    "Here's 15% OFF + free returns to bring you back.\n\n"
                    "Code: STAYWITHUS15"
                ),
                'subject':        "Don't go — here's something special for you",
                'cta':            "Claim 15% OFF",
                'reasoning':      "30-60 day window customers are 3x more likely to respond.",
                'channel_reason': "Email allows richer messaging for churn prevention.",
                'risk_factors': [
                    'Narrow opportunity window',
                    'Message must feel personal not automated'
                ],
                'revenue_mult':   1200
            },
            'repeat_purchase': {
                'filter_rules':   {'active_days': 60},
                'channel':        'whatsapp',
                'reach':          stats['active_count'],
                'conversion':     9.8,
                'segment_name':   'Recent Buyers (Last 60 Days)',
                'strategy':       'Cross-sell to recent buyers',
                'message': (
                    "Hi {name}! Based on your recent purchase "
                    "we think you'll love what's new 🛍️\n\n"
                    "✨ Free shipping on orders above ₹999 this week!"
                ),
                'subject':        "Your favorites are waiting for you",
                'cta':            "Explore New Arrivals",
                'reasoning':      "Recent buyers have highest purchase intent.",
                'channel_reason': "WhatsApp works best for product recommendations.",
                'risk_factors': [
                    'Recommendations must match purchase history'
                ],
                'revenue_mult':   1800
            },
            'welcome': {
                'filter_rules':   {'active_days': 30},
                'channel':        'email',
                'reach':          max(stats['active_count'] // 4, 20),
                'conversion':     15.2,
                'segment_name':   'New Customers (Last 30 Days)',
                'strategy':       'Onboarding campaign for new buyers',
                'message': (
                    "Welcome to the Xeno family, {name}! 🎉\n\n"
                    "As a new member enjoy 10% OFF your next purchase.\n\n"
                    "Code: WELCOME10\n\n"
                    "Discover your style → xeno.shop/new-arrivals"
                ),
                'subject':        "Welcome! Your exclusive offer is inside 🎉",
                'cta':            "Start Shopping",
                'reasoning':      "First-to-second purchase is critical for LTV growth.",
                'channel_reason': "Email allows richer brand storytelling for new customers.",
                'risk_factors': [
                    'First impression is critical — quality matters most'
                ],
                'revenue_mult':   650
            },
            'general': {
                'filter_rules':   {'min_orders': 1},
                'channel':        'whatsapp',
                'reach':          stats['active_count'],
                'conversion':     5.5,
                'segment_name':   'All Active Customers',
                'strategy':       'Broad engagement campaign',
                'message': (
                    "Hi {name}! Your favorites are back in stock 🛍️\n\n"
                    "Plus FREE shipping this weekend only!\n\n"
                    "Shop now → xeno.shop/sale"
                ),
                'subject':        "This weekend only — FREE shipping for you",
                'cta':            "Shop Free Shipping",
                'reasoning':      "Broad campaigns work well for seasonal events.",
                'channel_reason': "WhatsApp provides highest visibility across segments.",
                'risk_factors': [
                    'Lower personalization may reduce conversion'
                ],
                'revenue_mult':   1100
            }
        }

        cfg = configs[intent]
        reach = max(cfg['reach'], 1)
        conv = cfg['conversion']
        exp_revenue = int(
            reach * (conv / 100) * cfg['revenue_mult']
        )

        return {
            'goal':       goal,
            'powered_by': 'simulation',
            'agents': {
                'strategist': {
                    'strategy':      cfg['strategy'],
                    'campaign_type': intent.replace('_', ' ').title(),
                    'reasoning':     cfg['reasoning'],
                    'status':        'completed'
                },
                'audience': {
                    'segment_name':    cfg['segment_name'],
                    'estimated_reach': reach,
                    'filter_rules':    cfg['filter_rules'],
                    'reasoning': (
                        f"Identified {reach:,} customers matching "
                        f"your goal from {stats['total_customers']:,} total."
                    ),
                    'characteristics': self._characteristics(
                        cfg['filter_rules']
                    ),
                    'status': 'completed'
                },
                'copywriter': {
                    'subject_line': cfg['subject'],
                    'message':      cfg['message'],
                    'cta':          cfg['cta'],
                    'reasoning': (
                        "Message crafted with urgency and "
                        "personalization for this segment."
                    ),
                    'status': 'completed'
                },
                'channel': {
                    'recommended_channel': cfg['channel'],
                    'reasoning':           cfg['channel_reason'],
                    'open_rate_estimate':  self._open_rate(cfg['channel']),
                    'status':              'completed'
                },
                'insights': {
                    'expected_conversion_rate': conv,
                    'expected_revenue':         exp_revenue,
                    'confidence': (
                        'high' if reach > 100 else 'medium'
                    ),
                    'risk_factors': cfg['risk_factors'],
                    'status':       'completed'
                }
            },
            'campaign': {
                'name': (
                    f"{intent.replace('_',' ').title()} Campaign"
                    f" — {datetime.now().strftime('%b %Y')}"
                ),
                'goal':                goal,
                'channel':             cfg['channel'],
                'message_template':    cfg['message'],
                'filter_rules':        cfg['filter_rules'],
                'predicted_reach':     reach,
                'predicted_conversion': conv,
                'ai_reasoning': {
                    'intent':         intent,
                    'strategy':       cfg['strategy'],
                    'channel_choice': cfg['channel_reason']
                }
            }
        }

    def _characteristics(self, rules: Dict) -> List[str]:
        out = []
        if rules.get('inactive_days'):
            out.append(f"No purchase in {rules['inactive_days']}+ days")
        if rules.get('high_value'):
            out.append("Top 20% by lifetime spend")
        if rules.get('churn_risk'):
            out.append("At risk of churning (30-60 day window)")
        if rules.get('city'):
            out.append(f"Located in {rules['city']}")
        if rules.get('category'):
            out.append(f"Buys {rules['category']}")
        if rules.get('min_spend'):
            out.append(f"Spent ₹{rules['min_spend']:,}+")
        if not out:
            out = ["Engaged customers", "Recent purchasers"]
        return out

    def _open_rate(self, channel: str) -> float:
        return {
            'whatsapp': 95.0,
            'sms':      85.0,
            'email':    28.0
        }.get(channel, 75.0)

    def parse_segment_query(self, query: str) -> Optional[Dict]:
        if not self.has_gemini:
            return None
        try:
            prompt = f"""
Convert this customer segment query to JSON filter rules.
Query: "{query}"

Available filters:
- inactive_days (int): no purchase in N days
- active_days (int): purchased within N days
- min_spend (float): minimum total spend in rupees
- city (string): Mumbai Delhi Bangalore Chennai Hyderabad Pune
- category (string): Sneakers Casual Wear Formal Wear Accessories Sports Wear
- min_orders (int): minimum number of orders
- high_value (bool): top 20 percent by spend
- churn_risk (bool): inactive 30-60 days
- gender (string): Male Female Other

Return ONLY a valid JSON object with applicable filters.
No markdown no explanation just JSON.
"""
            response = self.model.generate_content(prompt)
            text = response.text.strip()

            if text.startswith('```'):
                text = text.split('```')[1]
                if text.startswith('json'):
                    text = text[4:]
            if text.endswith('```'):
                text = text[:-3]

            return json.loads(text.strip())
        except Exception:
            return None