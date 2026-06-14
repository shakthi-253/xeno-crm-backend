from datetime import datetime, timedelta
from typing import List, Dict, Any


class SegmentationService:

    def __init__(self, db):
        self.db = db

    def get_customers_for_segment(
        self,
        filter_rules: Dict[str, Any]
    ) -> List[Dict]:

        conditions = []
        params = []
        having_conditions = []
        having_params = []

        # City
        if filter_rules.get('city'):
            conditions.append("c.city = ?")
            params.append(filter_rules['city'])

        # Gender
        if filter_rules.get('gender'):
            conditions.append("c.gender = ?")
            params.append(filter_rules['gender'])

        # Age
        if filter_rules.get('min_age'):
            conditions.append("c.age >= ?")
            params.append(filter_rules['min_age'])

        if filter_rules.get('max_age'):
            conditions.append("c.age <= ?")
            params.append(filter_rules['max_age'])

        # Category preference
        if filter_rules.get('category'):
            conditions.append("""
                c.customer_id IN (
                    SELECT DISTINCT customer_id
                    FROM orders WHERE category = ?
                )
            """)
            params.append(filter_rules['category'])

        # Inactive customers
        if filter_rules.get('inactive_days'):
            days = filter_rules['inactive_days']
            cutoff = (
                datetime.now() - timedelta(days=days)
            ).strftime('%Y-%m-%d')
            conditions.append("""
                c.customer_id NOT IN (
                    SELECT DISTINCT customer_id
                    FROM orders WHERE order_date >= ?
                )
            """)
            params.append(cutoff)

        # Active customers
        if filter_rules.get('active_days'):
            days = filter_rules['active_days']
            cutoff = (
                datetime.now() - timedelta(days=days)
            ).strftime('%Y-%m-%d')
            conditions.append("""
                c.customer_id IN (
                    SELECT DISTINCT customer_id
                    FROM orders WHERE order_date >= ?
                )
            """)
            params.append(cutoff)

        # Churn risk
        if filter_rules.get('churn_risk'):
            date_30 = (
                datetime.now() - timedelta(days=30)
            ).strftime('%Y-%m-%d')
            date_60 = (
                datetime.now() - timedelta(days=60)
            ).strftime('%Y-%m-%d')
            conditions.append("""
                c.customer_id IN (
                    SELECT DISTINCT customer_id FROM orders
                    WHERE order_date BETWEEN ? AND ?
                )
                AND c.customer_id NOT IN (
                    SELECT DISTINCT customer_id FROM orders
                    WHERE order_date > ?
                )
            """)
            params.extend([date_60, date_30, date_30])

        # Build WHERE clause
        where_clause = ""
        if conditions:
            where_clause = "AND " + " AND ".join(conditions)

        # HAVING conditions
        if filter_rules.get('min_spend'):
            having_conditions.append("total_spent >= ?")
            having_params.append(filter_rules['min_spend'])

        if filter_rules.get('max_spend'):
            having_conditions.append("total_spent <= ?")
            having_params.append(filter_rules['max_spend'])

        if filter_rules.get('min_orders'):
            having_conditions.append("total_orders >= ?")
            having_params.append(filter_rules['min_orders'])

        having_clause = ""
        if having_conditions:
            having_clause = (
                "HAVING " + " AND ".join(having_conditions)
            )

        # High value — top 20% by spend
        # We get all customers sorted by spend and take top 20%
        if filter_rules.get('high_value'):
            query = f"""
                SELECT
                    c.customer_id,
                    c.name,
                    c.email,
                    c.phone,
                    c.city,
                    c.gender,
                    c.age,
                    COUNT(o.order_id) AS total_orders,
                    COALESCE(SUM(o.amount), 0) AS total_spent,
                    MAX(o.order_date) AS last_purchase_date
                FROM customers c
                LEFT JOIN orders o
                    ON c.customer_id = o.customer_id
                WHERE 1=1 {where_clause}
                GROUP BY c.customer_id
                {having_clause}
                ORDER BY total_spent DESC
            """
            all_params = params + having_params
            rows = self.db.execute(query, all_params).fetchall()

            # Take top 20%
            top_20_count = max(1, len(rows) // 5)
            rows = rows[:top_20_count]

        else:
            query = f"""
                SELECT
                    c.customer_id,
                    c.name,
                    c.email,
                    c.phone,
                    c.city,
                    c.gender,
                    c.age,
                    COUNT(o.order_id) AS total_orders,
                    COALESCE(SUM(o.amount), 0) AS total_spent,
                    MAX(o.order_date) AS last_purchase_date
                FROM customers c
                LEFT JOIN orders o
                    ON c.customer_id = o.customer_id
                WHERE 1=1 {where_clause}
                GROUP BY c.customer_id
                {having_clause}
                ORDER BY total_spent DESC
            """
            all_params = params + having_params
            rows = self.db.execute(query, all_params).fetchall()

        return [
            {
                'customer_id':        row['customer_id'],
                'name':               row['name'],
                'email':              row['email'],
                'phone':              row['phone'],
                'city':               row['city'],
                'gender':             row['gender'],
                'age':                row['age'],
                'total_orders':       row['total_orders'],
                'total_spent':        round(row['total_spent'], 2),
                'last_purchase_date': row['last_purchase_date']
            }
            for row in rows
        ]

    def parse_ai_query_to_rules(self, query: str) -> Dict:
        query_lower = query.lower()
        rules = {}
        import re

        if any(w in query_lower for w in [
            'inactive', 'not purchased', "haven't",
            'lapsed', 'missing', 'gone quiet', 'back'
        ]):
            days = 45
            match = re.search(r'(\d+)\s*days?', query_lower)
            if match:
                days = int(match.group(1))
            rules['inactive_days'] = days

        if any(w in query_lower for w in [
            'high value', 'vip', 'top', 'premium', 'loyal'
        ]):
            rules['high_value'] = True

        if any(w in query_lower for w in [
            'churn', 'at risk', 'losing', 'about to leave'
        ]):
            rules['churn_risk'] = True

        cities = [
            'Mumbai', 'Delhi', 'Bangalore', 'Chennai',
            'Hyderabad', 'Pune', 'Kolkata', 'Ahmedabad',
            'Jaipur', 'Surat', 'Lucknow', 'Kochi'
        ]
        for city in cities:
            if city.lower() in query_lower:
                rules['city'] = city
                break

        categories = [
            'Sneakers', 'Casual Wear', 'Formal Wear',
            'Accessories', 'Sports Wear', 'Ethnic Wear',
            'Kids Wear', 'Footwear', 'Bags & Wallets', 'Watches'
        ]
        for cat in categories:
            if cat.lower() in query_lower:
                rules['category'] = cat
                break

        spend_match = re.search(r'spend[^\d]*(\d+)', query_lower)
        if spend_match:
            rules['min_spend'] = int(spend_match.group(1))

        return rules