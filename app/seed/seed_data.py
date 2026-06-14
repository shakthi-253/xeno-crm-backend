import sqlite3
import uuid
import random
from datetime import datetime, timedelta
from faker import Faker

fake = Faker('en_IN')

CITIES = [
    'Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Hyderabad',
    'Pune', 'Kolkata', 'Ahmedabad', 'Jaipur', 'Surat',
    'Lucknow', 'Kochi', 'Chandigarh', 'Nagpur', 'Coimbatore'
]

CATEGORIES = [
    'Sneakers', 'Casual Wear', 'Formal Wear', 'Accessories',
    'Sports Wear', 'Ethnic Wear', 'Kids Wear', 'Footwear',
    'Bags & Wallets', 'Watches'
]

PRODUCTS = {
    'Sneakers': [
        'Air Force Sneakers', 'Urban Runner', 
        'Court Classic', 'Street Style Pro', 'Retro Runner'
    ],
    'Casual Wear': [
        'Slim Fit Jeans', 'Graphic Tee', 
        'Polo Shirt', 'Chino Pants', 'Linen Shirt'
    ],
    'Formal Wear': [
        'Business Suit', 'Dress Shirt', 
        'Formal Trousers', 'Blazer', 'Tie Collection'
    ],
    'Accessories': [
        'Leather Belt', 'Sunglasses', 
        'Cap', 'Scarf', 'Hair Accessories'
    ],
    'Sports Wear': [
        'Training Shorts', 'Sports Bra', 
        'Track Pants', 'Gym Vest', 'Running Tights'
    ],
    'Ethnic Wear': [
        'Kurta Set', 'Saree', 
        'Salwar Kameez', 'Dhoti Kurta', 'Lehenga Choli'
    ],
    'Kids Wear': [
        'Kids T-Shirt', 'Kids Jeans', 
        'School Uniform', 'Kids Dress', 'Baby Romper'
    ],
    'Footwear': [
        'Oxford Shoes', 'Loafers', 
        'Sandals', 'Boots', 'Flip Flops'
    ],
    'Bags & Wallets': [
        'Leather Wallet', 'Backpack', 
        'Handbag', 'Laptop Bag', 'Travel Duffel'
    ],
    'Watches': [
        'Analog Watch', 'Digital Watch', 
        'Smart Watch', 'Chronograph', 'Couple Watch Set'
    ]
}

PRICE_RANGES = {
    'Sneakers':      (1500, 8000),
    'Casual Wear':   (499,  3000),
    'Formal Wear':   (1500, 12000),
    'Accessories':   (199,  2500),
    'Sports Wear':   (799,  4000),
    'Ethnic Wear':   (800,  8000),
    'Kids Wear':     (299,  1500),
    'Footwear':      (599,  5000),
    'Bags & Wallets':(399,  6000),
    'Watches':       (999,  25000)
}


def generate_seed_data(db_path='xeno_crm.db'):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Skip if already seeded
    cursor.execute("SELECT COUNT(*) FROM customers")
    count = cursor.fetchone()[0]
    if count > 0:
        print(f"Already seeded with {count} customers. Skipping.")
        conn.close()
        return

    print("Seeding customers...")
    customers = []
    customer_ids = []
    now = datetime.now()

    for i in range(500):
        customer_id = f"cust_{str(uuid.uuid4())[:8]}"
        customer_ids.append(customer_id)

        signup_days_ago = random.randint(30, 730)
        signup_date = (
            now - timedelta(days=signup_days_ago)
        ).strftime('%Y-%m-%d')

        gender = random.choice(['Male', 'Female', 'Other'])

        customers.append((
            customer_id,
            fake.name(),
            fake.unique.email(),
            f"+91{random.randint(7000000000, 9999999999)}",
            random.randint(18, 65),
            gender,
            random.choice(CITIES),
            signup_date
        ))

    cursor.executemany("""
        INSERT INTO customers
        (customer_id, name, email, phone, 
         age, gender, city, signup_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, customers)

    print("Seeding orders...")
    orders = []

    for customer_id in customer_ids:
        behavior = random.choices(
            ['high_value', 'regular', 'inactive', 'new', 'churned'],
            weights=[15, 40, 20, 10, 15]
        )[0]

        if behavior == 'high_value':
            num_orders = random.randint(8, 20)
            max_days_ago = 15
        elif behavior == 'regular':
            num_orders = random.randint(3, 8)
            max_days_ago = 30
        elif behavior == 'inactive':
            num_orders = random.randint(2, 5)
            max_days_ago = 90
        elif behavior == 'new':
            num_orders = random.randint(1, 3)
            max_days_ago = 30
        else:
            num_orders = random.randint(1, 4)
            max_days_ago = 180

        preferred = random.sample(
            CATEGORIES, k=random.randint(1, 3)
        )

        for _ in range(num_orders):
            category = random.choices(
                preferred + CATEGORIES,
                weights=[3] * len(preferred) + [1] * len(CATEGORIES)
            )[0]

            if behavior == 'inactive':
                days_ago = random.randint(50, 180)
            elif behavior == 'churned':
                days_ago = random.randint(90, 365)
            else:
                days_ago = random.randint(1, max_days_ago)

            order_date = (
                now - timedelta(days=days_ago)
            ).strftime('%Y-%m-%d')

            price_min, price_max = PRICE_RANGES[category]
            amount = round(random.uniform(price_min, price_max), 2)
            product = random.choice(PRODUCTS[category])

            orders.append((
                f"ord_{str(uuid.uuid4())[:8]}",
                customer_id,
                product,
                category,
                amount,
                order_date
            ))

    # Make sure we have at least 3000 orders
    while len(orders) < 3000:
        customer_id = random.choice(customer_ids)
        category = random.choice(CATEGORIES)
        days_ago = random.randint(1, 365)
        order_date = (
            now - timedelta(days=days_ago)
        ).strftime('%Y-%m-%d')
        price_min, price_max = PRICE_RANGES[category]
        amount = round(random.uniform(price_min, price_max), 2)
        product = random.choice(PRODUCTS[category])

        orders.append((
            f"ord_{str(uuid.uuid4())[:8]}",
            customer_id,
            product,
            category,
            amount,
            order_date
        ))

    cursor.executemany("""
        INSERT INTO orders
        (order_id, customer_id, product_name, 
         category, amount, order_date)
        VALUES (?, ?, ?, ?, ?, ?)
    """, orders)

    conn.commit()
    conn.close()

    print(f"Done! {len(customers)} customers, {len(orders)} orders created.")


if __name__ == '__main__':
    generate_seed_data()