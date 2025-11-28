"""
Enhanced Multi-Order Scheduler with Material Constraints
Supports multi-work-center scheduling with BOM availability checking
"""

from ortools.sat.python import cp_model
from datetime import datetime, timedelta

def optimize_multi_order_schedule(orders_with_routing, bom_data, objective="cost", constraints=None):
    """
    Optimize schedule for multiple production orders with material constraints
    
    Args:
        orders_with_routing: List of dicts with order_id, operations, quantity, and optional delivery_date
        bom_data: Dict of order_id -> BOM materials list
        objective: "cost" | "capacity" | "otif"
        constraints: Dict with machine/labor capacity
        
    Returns:
        Dict with optimized schedules and material feasibility
    """
    model = cp_model.CpModel()
    base_date = datetime(2024, 12, 1)
    
    # Step 1: Filter orders by material availability
    feasible_orders = []
    infeasible_orders = []
    
    for order in orders_with_routing:
        order_id = order["order_id"]
        bom = bom_data.get(order_id, {})
        materials = bom.get("materials", [])
        
        # Check if ALL materials are sufficient (strict constraint)
        all_materials_ok = all(
            mat["status"] == "sufficient" 
            for mat in materials
        )
        
        if all_materials_ok:
            feasible_orders.append(order)
        else:
            infeasible_orders.append({
                **order,
                "scheduled": False,
                "reason": "Material shortage",
                "scheduled_start": None
            })
    
    if not feasible_orders:
        return {
            "status": "failed",
            "message": "No orders have sufficient materials",
            "orders": infeasible_orders
        }
    
    # Step 2: Setup Horizon and Variables
    if objective == "capacity":
        horizon = 30
    else:
        horizon = sum(
            sum(op["duration_days"] for op in order["operations"]) 
            for order in feasible_orders
        ) * 2
    
    starts = {}
    ends = {}
    intervals = {}
    order_vars = {}  # order_id -> is_scheduled (BoolVar)
    
    # Create variables for each operation
    for order in feasible_orders:
        order_id = order["order_id"]
        
        # Order-level presence variable
        is_scheduled = model.NewBoolVar(f'scheduled_{order_id}')
        order_vars[order_id] = is_scheduled
        
        # CRITICAL FIX: Do NOT force all orders to be scheduled
        # This was causing overlaps because solver had no choice but to violate NoOverlap
        # if objective != "capacity":
        #     model.Add(is_scheduled == 1)
            
        for op in order["operations"]:
            op_key = f"{order_id}-{op['operation_id']}"
            
            start_var = model.NewIntVar(0, horizon, f'start_{op_key}')
            end_var = model.NewIntVar(0, horizon, f'end_{op_key}')
            duration = op["duration_days"]
            
            # Use Optional Interval linked to is_scheduled
            interval_var = model.NewOptionalIntervalVar(
                start_var, duration, end_var, is_scheduled, f'interval_{op_key}'
            )
            
            starts[op_key] = start_var
            ends[op_key] = end_var
            intervals[op_key] = interval_var
    
    # Constraint 1: Sequential operations within same order
    for order in feasible_orders:
        order_id = order["order_id"]
        ops = sorted(order["operations"], key=lambda x: x["sequence"])
        
        for i in range(len(ops) - 1):
            current_op_key = f"{order_id}-{ops[i]['operation_id']}"
            next_op_key = f"{order_id}-{ops[i+1]['operation_id']}"
            model.Add(starts[next_op_key] >= ends[current_op_key])
    
    # Constraint 2: No overlap on same work center
    wc_operations = {}
    for order in feasible_orders:
        order_id = order["order_id"]
        for op in order["operations"]:
            wc_id = op["work_center_id"]
            op_key = f"{order_id}-{op['operation_id']}"
            
            if wc_id not in wc_operations:
                wc_operations[wc_id] = []
            wc_operations[wc_id].append(intervals[op_key])
    
    for wc_id, wc_intervals in wc_operations.items():
        model.AddNoOverlap(wc_intervals)
    
    # Objective functions
    if objective == "cost":
        # Minimize Makespan + Maximize scheduled orders
        makespan = model.NewIntVar(0, horizon, 'makespan')
        model.AddMaxEquality(makespan, list(ends.values()))
        
        # Count scheduled orders
        num_scheduled = sum(order_vars.values())
        
        # Minimize makespan, maximize scheduled orders
        model.Minimize(makespan - num_scheduled * 1000)
        
    elif objective == "otif":
        # Maximize scheduled orders, minimize end times
        num_scheduled = sum(order_vars.values())
        total_end_time = sum(ends.values())
        
        model.Maximize(num_scheduled * 10000 - total_end_time)
        
    elif objective == "capacity":
        # Maximize Duration of Scheduled Orders
        total_duration_score = 0
        lateness_penalty = 0
        
        for order in feasible_orders:
            order_id = order["order_id"]
            is_sched = order_vars[order_id]
            
            duration = sum(op["duration_days"] for op in order["operations"])
            total_duration_score += is_sched * duration
            
            # Lateness Penalty
            due_date_str = order.get("delivery_date")
            if due_date_str:
                try:
                    due_date = datetime.strptime(due_date_str, "%Y-%m-%d")
                    due_day = (due_date - base_date).days
                except:
                    due_day = 30
            else:
                due_day = 30
                
            last_op = sorted(order["operations"], key=lambda x: x["sequence"])[-1]
            last_op_key = f"{order_id}-{last_op['operation_id']}"
            end_var = ends[last_op_key]
            
            lateness_penalty += end_var
            
        model.Maximize(total_duration_score * 100 - lateness_penalty)
    
    # Solve
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    status = solver.Solve(model)
    
    # Build result
    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
        
        scheduled_orders_count = 0
        
        for order in feasible_orders:
            order_id = order["order_id"]
            is_scheduled = solver.Value(order_vars[order_id])
            
            if is_scheduled:
                scheduled_orders_count += 1
                
                first_op = sorted(order["operations"], key=lambda x: x["sequence"])[0]
                first_op_key = f"{order_id}-{first_op['operation_id']}"
                order_start_day = solver.Value(starts[first_op_key])
                
                order["scheduled_start"] = (base_date + timedelta(days=order_start_day)).strftime("%Y-%m-%d")
                order["scheduled"] = True
                
                # Update each operation
                for op in order["operations"]:
                    op_key = f"{order_id}-{op['operation_id']}"
                    
                    start_day = solver.Value(starts[op_key])
                    end_day = solver.Value(ends[op_key])
                    
                    scheduled_start = base_date + timedelta(days=start_day)
                    scheduled_end = base_date + timedelta(days=end_day)
                    
                    op["scheduled_start"] = scheduled_start.strftime("%Y-%m-%dT08:00:00")
                    op["scheduled_end"] = scheduled_end.strftime("%Y-%m-%dT16:00:00")
                    op["optimized"] = True  # Mark as optimized
            else:
                order["scheduled"] = False
                order["reason"] = "Capacity constraints"
                order["scheduled_start"] = None
        
        all_orders = feasible_orders + infeasible_orders
        
        result = {
            "status": "success",
            "solver_status": "OPTIMAL" if status == cp_model.OPTIMAL else "FEASIBLE",
            "scheduled_count": scheduled_orders_count,
            "unscheduled_count": len(infeasible_orders) + (len(feasible_orders) - scheduled_orders_count),
            "orders": all_orders
        }
    else:
        result = {
            "status": "failed",
            "solver_status": "NO_SOLUTION",
            "orders": feasible_orders + infeasible_orders
        }
    
    return result

if __name__ == "__main__":
    # Test
    test_orders = [
        {
            "order_id": "PO-TEST-001",
            "quantity": 1000,
            "operations": [
                {"operation_id": "OP-010", "sequence": 10, "work_center_id": "WC-A", "duration_days": 2},
                {"operation_id": "OP-020", "sequence": 20, "work_center_id": "WC-B", "duration_days": 3},
            ]
        }
    ]
    
    test_bom = {
        "PO-TEST-001": {
            "materials": [
                {"status": "sufficient"},
                {"status": "sufficient"}
            ]
        }
    }
    
    result = optimize_multi_order_schedule(test_orders, test_bom, objective="cost")
    print("Result:", result["status"])
    if result["status"] == "success":
        for order in result["orders"]:
            if order.get("scheduled"):
                print(f"{order['order_id']}: Scheduled on {order['scheduled_start']}")
