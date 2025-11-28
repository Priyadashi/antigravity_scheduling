"""
Bill of Materials (BOM) Data Generator
Includes inter-plant materials (Ganaur → Dehradun)
"""

from datetime import datetime, timedelta
import random

# Material catalog for shoe manufacturing
MATERIALS_CATALOG = [
    {
        "id": "MAT-001",
        "description": "Rubber Sole (from Ganaur)",
        "from_plant": "Ganaur",
        "unit": "pieces",
        "lead_time_days": 5
    },
    {
        "id": "MAT-002",
        "description": "Upper Leather",
        "from_plant": "Dehradun",
        "unit": "sq.m",
        "lead_time_days": 0
    },
    {
        "id": "MAT-003",
        "description": "Inner Lining",
        "from_plant": "Dehradun",
        "unit": "meters",
        "lead_time_days": 0
    },
    {
        "id": "MAT-004",
        "description": "Laces",
        "from_plant": "Dehradun",
        "unit": "pieces",
        "lead_time_days": 0
    },
    {
        "id": "MAT-005",
        "description": "Eyelets",
        "from_plant": "Dehradun",
        "unit": "pieces",
        "lead_time_days": 0
    },
]

def generate_bom_for_order(order):
    """Generate BOM for a production order - DETERMINISTIC"""
    quantity = order["quantity"]
    
    materials = []
    
    for mat_template in MATERIALS_CATALOG:
        # Calculate required quantity based on order
        if mat_template["id"] == "MAT-001":  # Rubber soles
            required_qty = quantity * 2  # 2 soles per pair
        elif mat_template["id"] == "MAT-002":  # Upper leather
            required_qty = quantity  # 1 sq.m per pair (simplified)
        elif mat_template["id"] == "MAT-003":  # Inner lining
            required_qty = int(quantity * 0.5)  # 0.5m per pair
        elif mat_template["id"] == "MAT-004":  # Laces
            required_qty = quantity * 2  # 2 laces per pair
        elif mat_template["id"] == "MAT-005":  # Eyelets
            required_qty = quantity * 8  # 8 eyelets per pair
        else:
            required_qty = quantity
        
        # DETERMINISTIC material availability based on order ID + material ID
        # This ensures the same order always gets the same material status
        seed_value = hash(order["order_id"] + mat_template["id"]) % 10000
        random.seed(seed_value)
        
        # Random scenarios: sufficient (60%), short (25%), critical (15%)
        rand_val = random.random()
        if rand_val < 0.6:
            stock_scenario = "sufficient"
        elif rand_val < 0.85:
            stock_scenario = "short"
        else:
            stock_scenario = "critical"
        
        if stock_scenario == "sufficient":
            available_stock = int(required_qty * random.uniform(1.2, 2.0))
            on_order_qty = 0
            on_order_eta = None
        elif stock_scenario == "short":
            available_stock = int(required_qty * random.uniform(0.4, 0.8))
            on_order_qty = int(required_qty * random.uniform(0.3, 0.6))
            eta_days = random.randint(3, 10)
            on_order_eta = (datetime.now() + timedelta(days=eta_days)).strftime("%Y-%m-%d")
        else:  # critical
            available_stock = int(required_qty * random.uniform(0.1, 0.4))
            on_order_qty = 0  # Not yet ordered!
            on_order_eta = None
        
        # Reset random seed to avoid affecting other parts of the app
        random.seed()
        
        prior_consumption = 0  # Simplified
        closing_inventory = available_stock + on_order_qty - required_qty
        
        # Determine status based on closing inventory
        if closing_inventory >= 0:
            status = "sufficient"
        elif closing_inventory > -required_qty * 0.3:
            status = "short"
        else:
            status = "critical"
        
        material = {
            "material_id": mat_template["id"],
            "description": mat_template["description"],
            "from_plant": mat_template["from_plant"],
            "required_qty": required_qty,
            "unit": mat_template["unit"],
            "available_stock": available_stock,
            "on_order_qty": on_order_qty,
            "on_order_eta": on_order_eta,
            "prior_consumption": prior_consumption,
            "closing_inventory": closing_inventory,
            "status": status
        }
        materials.append(material)
    
    # Calculate summary
    summary = {
        "total_materials": len(materials),
        "sufficient": sum(1 for m in materials if m["status"] == "sufficient"),
        "short": sum(1 for m in materials if m["status"] == "short"),
        "critical": sum(1 for m in materials if m["status"] == "critical")
    }
    
    return {
        "order_id": order["order_id"],
        "materials": materials,
        "summary": summary
    }

def check_material_availability(bom):
    """Check if all materials are available for production"""
    for material in bom["materials"]:
        if material["status"] == "critical":
            return False, f"Critical shortage: {material['description']}"
    return True, "All materials available or can be procured"

if __name__ == "__main__":
    # Test
    test_order = {
        "order_id": "PO-2024-TEST",
        "quantity": 2500
    }
    bom = generate_bom_for_order(test_order)
    print("BOM for", test_order["order_id"])
    print("Summary:", bom["summary"])
    for mat in bom["materials"]:
        print(f"  {mat['description']}: {mat['status']}")
