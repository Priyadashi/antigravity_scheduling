"""
Routing and Operations Data Generator
Defines work centers and operation sequences for Dehradun plant
"""

from datetime import datetime, timedelta
import random

# Dehradun Plant Work Centers
WORK_CENTERS = [
    {"id": "WC-A", "name": "Machine A", "description": "Upper Cutter", "capacity": 1},
    {"id": "WC-B", "name": "Machine B", "description": "Stitching Station", "capacity": 1},
    {"id": "WC-C", "name": "Machine C", "description": "Sole Press", "capacity": 1},
    {"id": "WC-D", "name": "Machine D", "description": "QC Station", "capacity": 1},
    {"id": "WC-E", "name": "Machine E", "description": "Packaging Line", "capacity": 1},
]

# Standard operations for shoe assembly
OPERATIONS_TEMPLATE = [
    {
        "sequence": 10,
        "description": "Cut Upper Material",
        "work_center_id": "WC-A",
        "std_time_per_1000": 8  # hours to process 1000 pairs
    },
    {
        "sequence": 20,
        "description": "Stitch Upper Components",
        "work_center_id": "WC-B",
        "std_time_per_1000": 12
    },
    {
        "sequence": 30,
        "description": "Attach Sole to Upper",
        "work_center_id": "WC-C",
        "std_time_per_1000": 6
    },
    {
        "sequence": 40,
        "description": "Quality Inspection",
        "work_center_id": "WC-D",
        "std_time_per_1000": 4
    },
    {
        "sequence": 50,
        "description": "Pack Finished Goods",
        "work_center_id": "WC-E",
        "std_time_per_1000": 3
    },
]

def generate_routing_for_order(order, start_date=None):
    """Generate routing with operations for an order"""
    
    # CRITICAL FIX: If order has optimized operations from optimizer, use those directly!
    if order.get('operations') and any(op.get('optimized', False) for op in order.get('operations', [])):
        return {
            "order_id": order["order_id"],
            "operations": order["operations"]  # Use actual optimized operations
        }
    
    # Otherwise, generate fresh routing (for non-optimized orders)
    if start_date is None:
        if order.get('scheduled_start'):
            try:
                start_date = datetime.strptime(order['scheduled_start'], "%Y-%m-%d")
            except (ValueError, TypeError):
                start_date = datetime.now()
        else:
            start_date = datetime.now()
    
    quantity = order["quantity"]
    operations = []
    
    current_start = start_date
    
    for op_template in OPERATIONS_TEMPLATE:
        # Calculate operation time based on quantity
        std_hours = (quantity / 1000) * op_template["std_time_per_1000"]
        duration_hours = int(std_hours)
        
        # Convert to days (assuming 8-hour workday)
        duration_days = max(1, duration_hours // 8)
        
        # Get work center details
        work_center = next(wc for wc in WORK_CENTERS if wc["id"] == op_template["work_center_id"])
        
        operation = {
            "operation_id": f"OP-{op_template['sequence']:03d}",
            "sequence": op_template["sequence"],
            "description": op_template["description"],
            "work_center": work_center["name"],
            "work_center_id": work_center["id"],
            "work_center_description": work_center["description"],
            "standard_time_hours": duration_hours,
            "duration_days": duration_days,
            "scheduled_start": current_start.strftime("%Y-%m-%dT08:00:00"),
            "scheduled_end": (current_start + timedelta(days=duration_days)).strftime("%Y-%m-%dT16:00:00")
        }
        operations.append(operation)
        
        # Next operation starts after current ends
        current_start = current_start + timedelta(days=duration_days + 0.5)  # Small gap
    
    return {
        "order_id": order["order_id"],
        "operations": operations
    }

def generate_gantt_data(orders_with_routing, current_order_id=None):
    """Generate Gantt chart data structure"""
    tasks = []
    
    for order_routing in orders_with_routing:
        order_id = order_routing["order_id"]
        is_current = (order_id == current_order_id)
        
        for op in order_routing["operations"]:
            task = {
                "id": f"{order_id}-{op['operation_id']}",
                "name": f"{order_id}: {op['description']}",
                "start": op["scheduled_start"].split("T")[0],
                "end": op["scheduled_end"].split("T")[0],
                "work_center": op["work_center"],
                "work_center_id": op["work_center_id"],
                "order_id": order_id,
                "is_current": is_current,
                "progress": random.randint(0, 100) if not is_current else 0,
                "dependencies": None
            }
            tasks.append(task)
    
    # Detect conflicts (overlaps on same work center)
    for i, task in enumerate(tasks):
        conflicts = []
        for j, other_task in enumerate(tasks):
            if i != j and task["work_center_id"] == other_task["work_center_id"]:
                # Check date overlap
                task_start = datetime.strptime(task["start"], "%Y-%m-%d")
                task_end = datetime.strptime(task["end"], "%Y-%m-%d")
                other_start = datetime.strptime(other_task["start"], "%Y-%m-%d")
                other_end = datetime.strptime(other_task["end"], "%Y-%m-%d")
                
                if (task_start <= other_end and task_end >= other_start):
                    conflicts.append(other_task["order_id"])
        
        task["conflicts"] = conflicts
    
    return {
        "work_centers": [wc["name"] for wc in WORK_CENTERS],
        "tasks": tasks
    }

if __name__ == "__main__":
    # Test
    test_order = {
        "order_id": "PO-2024-TEST",
        "quantity": 2500
    }
    routing = generate_routing_for_order(test_order)
    print("Routing for", test_order["order_id"])
    for op in routing["operations"]:
        print(f"  {op['sequence']}: {op['description']} @ {op['work_center']} ({op['duration_days']} days)")
