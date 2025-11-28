"""
Production Orders Mock Data Generator
Generates DIVERSE production orders for testing different optimization scenarios
"""

from datetime import datetime, timedelta
import random

# Dehradun Plant Product Catalog
PRODUCTS = [
    {"name": "Running Shoe Model X", "category": "Running", "complexity": "high"},
    {"name": "Casual Sneaker Y", "category": "Casual", "complexity": "low"},
    {"name": "Sport Sandal Z", "category": "Sports", "complexity": "medium"},
    {"name": "Trek Boot A", "category": "Outdoor", "complexity": "high"},
    {"name": "Training Shoe B", "category": "Fitness", "complexity": "medium"},
    {"name": "Basketball Shoe C", "category": "Sports", "complexity": "high"},
]

SIZES = ["6-8", "7-9", "8-10", "9-11", "10-12"]
COLORS = ["Red", "Blue", "Black", "White", "Grey", "Navy", "Orange"]
STATUSES = ["Planned", "Released", "Confirmed"]

def generate_production_orders(count=24, start_date=None):
    """Generate DIVERSE mock production orders for testing optimization scenarios"""
    if start_date is None:
        start_date = datetime(2024, 12, 1)
    
    orders = []
    
    # Create diverse order types for testing
    for i in range(count):
        product = PRODUCTS[i % len(PRODUCTS)]
        
        # DIVERSE DELIVERY DATES:
        # - Early orders (5-15 days): Test OTIF prioritization
        # - Mid orders (16-30 days): Test cost optimization  
        # - Late orders (31-50 days): Test capacity filling
        if i < 8:  # Urgent orders
            delivery_offset = random.randint(5, 15)
            priority = 1  # High priority
        elif i < 16:  # Medium timeline
            delivery_offset = random.randint(16, 30)
            priority = 2  # Medium priority
        else:  # Flexible timeline
            delivery_offset = random.randint(31, 50)
            priority = 3  # Low priority
        
        # DIVERSE QUANTITIES:
        # - Small (500-1000): Quick to produce, low capacity use
        # - Medium (1000-3000): Balanced
        # - Large (3000-5000): High capacity use, longer production
        if product["complexity"] == "high":
            quantity = random.randint(500, 1500)  # High complexity = smaller batches
        elif product["complexity"] == "medium":
            quantity = random.randint(1000, 3000)
        else:  # low complexity
            quantity = random.randint(2000, 5000)  # Low complexity = larger batches
        
        created_offset = random.randint(-30, -5)
        
        order = {
            "order_id": f"PO-2024-{1000 + i:04d}",
            "plant": "Dehradun",
            "product_name": product["name"],
            "product_category": product["category"],
            "size_range": random.choice(SIZES),
            "color": random.choice(COLORS),
            "quantity": quantity,
            "delivery_date": (start_date + timedelta(days=delivery_offset)).strftime("%Y-%m-%d"),
            "status": random.choice(STATUSES),
            "priority": priority,
            "created_date": (start_date + timedelta(days=created_offset)).strftime("%Y-%m-%d"),
            "customer": f"Customer-{random.randint(1, 10):02d}",
            "scheduled": False,  # Will be set by optimizer
            "scheduled_start": None
        }
        orders.append(order)
    
    return orders

def get_order_by_id(order_id, orders):
    """Find order by ID"""
    for order in orders:
        if order["order_id"] == order_id:
            return order
    return None

def filter_orders(orders, month=None, status=None, search=None):
    """Filter orders based on criteria"""
    filtered = orders
    
    if month:
        filtered = [o for o in filtered if o["delivery_date"].startswith(month)]
    
    if status:
        filtered = [o for o in filtered if o["status"] == status]
    
    if search:
        search_lower = search.lower()
        filtered = [
            o for o in filtered
            if search_lower in o["order_id"].lower() 
            or search_lower in o["product_name"].lower()
            or search_lower in o["customer"].lower()
        ]
    
    return filtered

def calculate_kpis(orders):
    """Calculate dashboard KPIs"""
    total_orders = len(orders)
    total_quantity = sum(o["quantity"] for o in orders)
    
    # Simulate OTIF (On-Time In-Full) - varies by scheduled status
    scheduled_count = sum(1 for o in orders if o.get("scheduled", False))
    if scheduled_count > 0:
        current_otif = min(95, 70 + (scheduled_count * 3))  # Improves with scheduling
    else:
        current_otif = 72
    
    # Capacity Utilization
    capacity_util = min(95, 60 + (scheduled_count * 2))
    
    return {
        "total_orders": total_orders,
        "total_quantity": total_quantity,
        "current_otif": current_otif,
        "capacity_util": capacity_util
    }

if __name__ == "__main__":
    # Test
    orders = generate_production_orders(24)
    print(f"Generated {len(orders)} diverse orders")
    print("\nSample orders:")
    for i, order in enumerate(orders[:5]):
        print(f"{i+1}. {order['order_id']}: {order['product_name']}, "
              f"Qty: {order['quantity']}, Delivery: {order['delivery_date']}, "
              f"Priority: {order['priority']}")
