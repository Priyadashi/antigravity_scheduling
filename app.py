"""
Campus Activewear Dashboard V2 - Flask Application
Enhanced multi-page dashboard with BOM analysis and Gantt scheduling
"""

from flask import Flask, render_template, jsonify, request
from models.orders import (generate_production_orders, get_order_by_id, 
                           filter_orders, calculate_kpis)
from models.bom import generate_bom_for_order, check_material_availability
from models.routing import generate_routing_for_order, generate_gantt_data, WORK_CENTERS
from optimizer.scheduler import optimize_multi_order_schedule
import random

app = Flask(__name__)

# Global state (in production, use database)
ALL_ORDERS = generate_production_orders(count=24)

# Routes

@app.route('/')
def index():
    """Page 1: Orders Overview"""
    return render_template('page1_orders.html')

@app.route('/order/<order_id>')
def order_details(order_id):
    """Page 2: Order Details"""
    order = get_order_by_id(order_id, ALL_ORDERS)
    if not order:
        return "Order not found", 404
    return render_template('page2_details.html', order=order)

# API Endpoints

@app.route('/api/orders')
def api_get_orders():
    """Get list of production orders with filters"""
    month = request.args.get('month')
    status = request.args.get('status')
    search = request.args.get('search')
    
    filtered = filter_orders(ALL_ORDERS, month=month, status=status, search=search)
    kpis = calculate_kpis(filtered)
    
    return jsonify({
        **kpis,
        'orders': filtered
    })

@app.route('/api/orders/<order_id>')
def api_get_order(order_id):
    """Get specific order details"""
    order = get_order_by_id(order_id, ALL_ORDERS)
    if not order:
        return jsonify({"error": "Order not found"}), 404
    
    # Generate BOM
    bom = generate_bom_for_order(order)
    
    return jsonify({
        'order': order,
        'bom_summary': bom['summary']
    })

@app.route('/api/bom/<order_id>')
def api_get_bom(order_id):
    """Get BOM analysis for order"""
    order = get_order_by_id(order_id, ALL_ORDERS)
    if not order:
        return jsonify({"error": "Order not found"}), 404
    
    bom = generate_bom_for_order(order)
    availability_ok, message = check_material_availability(bom)
    
    return jsonify({
        **bom,
        'availability_ok': availability_ok,
        'availability_message': message
    })

@app.route('/api/routing/<order_id>')
def api_get_routing(order_id):
    """Get routing/operations for order"""
    order = get_order_by_id(order_id, ALL_ORDERS)
    if not order:
        return jsonify({"error": "Order not found"}), 404
    
    routing = generate_routing_for_order(order)
    return jsonify(routing)

@app.route('/api/gantt/<order_id>')
def api_get_gantt(order_id):
    """Get Gantt chart data for order and context"""
    order = get_order_by_id(order_id, ALL_ORDERS)
    if not order:
        return jsonify({"error": "Order not found"}), 404
    
    # Generate routing for current order
    current_routing = generate_routing_for_order(order)
    
    # Generate routing for OTHER SCHEDULED orders only (for capacity visualization)
    other_scheduled_orders = [
        o for o in ALL_ORDERS 
        if o['order_id'] != order_id and o.get('scheduled', False)
    ][:8]  # Limit to 8 for performance
    other_routings = [generate_routing_for_order(o) for o in other_scheduled_orders]
    
    # Combine all routings
    all_routings = [current_routing] + other_routings
    
    # Generate Gantt data
    gantt_data = generate_gantt_data(all_routings, current_order_id=order_id)
    
    return jsonify(gantt_data)
@app.route('/api/optimize', methods=['POST'])
def api_optimize():
    """Run optimization for selected orders"""
    global ALL_ORDERS
    
    # CRITICAL: Clear ALL previous schedules before running new optimization
    # This prevents mixing old fake schedules with new optimized ones
    for order in ALL_ORDERS:
        order['scheduled'] = False
        order['scheduled_start'] = None
        order.pop('operations', None)  # Remove old operations
        if order.get('status') == 'Scheduled':
            order['status'] = 'Released'
            
    data = request.json
    order_ids = data.get('order_ids', [])
    objective = data.get('objective', 'cost')
    constraints = data.get('constraints', {})
    
    # Get orders
    orders_to_optimize = [get_order_by_id(oid, ALL_ORDERS) for oid in order_ids]
    orders_to_optimize = [o for o in orders_to_optimize if o is not None]
    
    if not orders_to_optimize:
        return jsonify({"error": "No valid orders selected"}), 400
    
    orders_with_routing = []
    bom_data = {}
    
    for o in orders_to_optimize:
        routing = generate_routing_for_order(o)
        routing['quantity'] = o['quantity']  # Add quantity for BOM calculation
        orders_with_routing.append({
            "order_id": o["order_id"],
            "operations": routing["operations"],
            "quantity": o["quantity"],
            "delivery_date": o["delivery_date"]
        })
        
        # Generate BOM data
        bom = generate_bom_for_order(o)
        bom_data[o['order_id']] = bom
    
    # Run optimization with material constraints
    result = optimize_multi_order_schedule(
        orders_with_routing, 
        bom_data,
        objective=objective,
        constraints=constraints
    )
    
    if result['status'] == 'success':
        # Update ALL_ORDERS with scheduled dates AND optimized operations
        for optimized_order in result['orders']:
            order_id = optimized_order['order_id']
            for order in ALL_ORDERS:
                if order['order_id'] == order_id:
                    order['scheduled'] = optimized_order.get('scheduled', False)
                    order['scheduled_start'] = optimized_order.get('scheduled_start')
                    # CRITICAL: Save the optimized operations with their actual scheduled times
                    if optimized_order.get('scheduled'):
                        order['operations'] = optimized_order.get('operations', [])
                    else:
                        # Clear operations for unscheduled orders to prevent stale routing
                        order.pop('operations', None)
                    if order['scheduled']:
                        order['status'] = 'Scheduled'
                    break
        
        # Calculate optimized OTIF
        # Now deterministic based on updated order statuses
        optimized_otif = calculate_kpis(ALL_ORDERS)['current_otif']
        result['optimized_otif'] = optimized_otif
        result['message'] = f"Successfully scheduled {result['scheduled_count']} orders. {result['unscheduled_count']} orders have material shortages."
    
    return jsonify(result)

@app.route('/api/confirm', methods=['POST'])
def api_confirm():
    """Confirm and update schedule to SAP"""
    data = request.json
    order_id = data.get('order_id')
    schedule = data.get('schedule')
    
    # Simulate SAP API call
    success = random.choice([True, True, True, False])
    
    if success:
        return jsonify({
            'status': 'success',
            'message': f'Schedule for {order_id} successfully updated in SAP S/4HANA',
            'sap_response': {
                'transaction_id': f'SAP-{random.randint(10000, 99999)}',
                'timestamp': '2024-11-28T10:00:00Z'
            }
        })
    else:
        return jsonify({
            'status': 'error',
            'message': 'Connection to SAP S/4HANA timed out. Please retry.'
        }), 500

@app.route('/api/reset', methods=['POST'])
def api_reset():
    """Reset all orders to fresh state for testing"""
    global ALL_ORDERS
    ALL_ORDERS = generate_production_orders(count=24)
    return jsonify({
        'status': 'success',
        'message': f'Reset complete. Generated {len(ALL_ORDERS)} fresh orders.',
        'total_orders': len(ALL_ORDERS)
    })

@app.route('/api/debug/order/<order_id>')
def api_debug_order(order_id):
    """Debug endpoint to see order state"""
    order = get_order_by_id(order_id, ALL_ORDERS)
    if not order:
        return jsonify({"error": "Not found"}), 404
    
    ops = order.get('operations', [])
    return jsonify({
        "order_id": order_id,
        "scheduled": order.get('scheduled'),
        "has_operations": len(ops) > 0,
        "operations_count": len(ops),
        "first_op_optimized": ops[0].get('optimized', False) if ops else None,
        "first_op_start": ops[0].get('scheduled_start') if ops else None,
        "operations": ops
    })

@app.route('/api/work_centers')
def api_get_work_centers():
    """Get list of work centers"""
    return jsonify({'work_centers': WORK_CENTERS})

if __name__ == '__main__':
    print("="*60)
    print(" Campus Activewear Dashboard V2 - Dehradun Plant")
    print("="*60)
    print(f" Running on: http://127.0.0.1:5001")
    print(f" Total Orders: {len(ALL_ORDERS)}")
    print("="*60)
    app.run(debug=True, port=5001)
