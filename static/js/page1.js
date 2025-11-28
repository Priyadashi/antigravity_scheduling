/**
 * Page 1: Production Orders Overview - JavaScript
 */

let allOrders = [];
let selectedOrders = [];

// DOM Elements
const ordersTableBody = document.getElementById('orders-table-body');
const monthFilter = document.getElementById('month-filter');
const searchInput = document.getElementById('search-input');
const statusPills = document.querySelectorAll('.status-pill');
const optimizeBtn = document.getElementById('optimize-btn');
const objectiveCards = document.querySelectorAll('.objective-card');
const headerCheckbox = document.getElementById('header-checkbox');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadOrders();
    attachEventListeners();
});

function attachEventListeners() {
    // Filters
    monthFilter.addEventListener('change', () => loadOrders());
    searchInput.addEventListener('input', debounce(() => loadOrders(), 300));

    statusPills.forEach(pill => {
        pill.addEventListener('click', () => {
            statusPills.forEach(p => p.classList.remove('active'));
            pill.classList.add('active');
            loadOrders();
        });
    });

    // Objective selection
    objectiveCards.forEach(card => {
        card.addEventListener('click', () => {
            objectiveCards.forEach(c => c.classList.remove('selected'));
            card.classList.add('selected');
        });
    });

    // Optimize button
    optimizeBtn.addEventListener('click', runOptimization);

    // Header checkbox
    headerCheckbox.addEventListener('change', toggleSelectAll);
}

// MANUAL RESET FUNCTION (call from browser console)
window.resetProductionData = async function () {
    if (confirm('Reset all orders to fresh state? This will clear all optimizations.')) {
        try {
            const response = await fetch('/api/reset', { method: 'POST' });
            const result = await response.json();
            showToast(result.message, 'success');
            setTimeout(() => location.reload(), 1000);
        } catch (error) {
            showToast('Reset failed: ' + error.message, 'error');
        }
    }
}

async function loadOrders() {
    const month = monthFilter.value;
    const status = document.querySelector('.status-pill.active')?.dataset.status || '';
    const search = searchInput.value;

    try {
        const params = new URLSearchParams();
        if (month) params.append('month', month);
        if (status) params.append('status', status);
        if (search) params.append('search', search);

        const response = await fetch(`/api/orders?${params}`);
        const data = await response.json();

        allOrders = data.orders;
        updateKPIs(data);
        renderOrdersTable(data.orders);
    } catch (error) {
        console.error('Error loading orders:', error);
        showToast('Failed to load orders', 'error');
    }
}

function updateKPIs(data) {
    document.getElementById('kpi-total-orders').textContent = data.total_orders;
    document.getElementById('kpi-total-quantity').textContent = data.total_quantity.toLocaleString();
    document.getElementById('kpi-current-otif').textContent = data.current_otif + '%';
    document.getElementById('kpi-capacity-util').textContent = data.capacity_util + '%';
}

function renderOrdersTable(orders) {
    ordersTableBody.innerHTML = '';

    if (orders.length === 0) {
        ordersTableBody.innerHTML = '<tr><td colspan="8" style="text-align:center; padding:40px;">No orders found</td></tr>';
        return;
    }

    // Sort: scheduled orders first (by scheduled_start), then unscheduled
    const sortedOrders = [...orders].sort((a, b) => {
        if (a.scheduled && !b.scheduled) return -1;
        if (!a.scheduled && b.scheduled) return 1;
        if (a.scheduled && b.scheduled) {
            return new Date(a.scheduled_start) - new Date(b.scheduled_start);
        }
        return 0;
    });

    sortedOrders.forEach(order => {
        const row = document.createElement('tr');
        if (order.scheduled) {
            row.classList.add('scheduled');
        }

        const scheduledStartDisplay = order.scheduled_start
            ? formatDate(order.scheduled_start)
            : '--';

        row.innerHTML = `
            <td><input type="checkbox" class="order-checkbox" data-order-id="${order.order_id}"></td>
            <td><a href="/order/${order.order_id}" class="order-link">${order.order_id}</a></td>
            <td>${order.product_name}</td>
            <td>${order.size_range} / ${order.color}</td>
            <td>${formatDate(order.delivery_date)}</td>
            <td>${order.quantity.toLocaleString()}</td>
            <td><span class="status-badge status-${order.status.toLowerCase()}">${order.status}</span></td>
            <td><strong>${scheduledStartDisplay}</strong></td>
        `;

        // Make row clickable (except checkbox)
        row.addEventListener('click', (e) => {
            if (e.target.type !== 'checkbox') {
                window.location.href = `/order/${order.order_id}`;
            }
        });

        // Checkbox selection
        const checkbox = row.querySelector('.order-checkbox');
        checkbox.addEventListener('change', (e) => {
            e.stopPropagation();
            updateSelectedOrders();
        });

        ordersTableBody.appendChild(row);
    });
}

function updateSelectedOrders() {
    const checkboxes = document.querySelectorAll('.order-checkbox:checked');
    selectedOrders = Array.from(checkboxes).map(cb => cb.dataset.orderId);

    // Update optimize button
    if (selectedOrders.length > 0) {
        optimizeBtn.textContent = `Generate Optimized Schedule (${selectedOrders.length} orders)`;
        optimizeBtn.disabled = false;
    } else {
        optimizeBtn.textContent = 'Generate Optimized Schedule';
        optimizeBtn.disabled = false;
    }
}

function toggleSelectAll() {
    const checkboxes = document.querySelectorAll('.order-checkbox');
    checkboxes.forEach(cb => {
        cb.checked = headerCheckbox.checked;
    });
    updateSelectedOrders();
}

async function runOptimization() {
    // Get selected orders (or all if none selected)
    const ordersToOptimize = selectedOrders.length > 0 ? selectedOrders : allOrders.map(o => o.order_id);

    if (ordersToOptimize.length === 0) {
        showToast('No orders to optimize', 'error');
        return;
    }

    // Get selected objective
    const selectedObjective = document.querySelector('.objective-card.selected input').value;

    // Show loading state
    const originalText = optimizeBtn.textContent;
    optimizeBtn.textContent = 'Optimizing...';
    optimizeBtn.disabled = true;

    try {
        const response = await fetch('/api/optimize', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                order_ids: ordersToOptimize,
                objective: selectedObjective,
                constraints: {
                    machines: 5,
                    labor: 120
                }
            })
        });

        const result = await response.json();

        if (result.status === 'success') {
            showToast(result.message || `Optimization complete! Optimized OTIF: ${result.optimized_otif}%`, 'success');

            // Update OTIF display
            const otifElement = document.getElementById('kpi-current-otif');
            otifElement.textContent = result.optimized_otif + '%';
            otifElement.parentElement.querySelector('.kpi-sublabel').textContent = 'Post-Optimization';
            otifElement.parentElement.querySelector('.kpi-sublabel').style.color = 'var(--success)';

            // Reload orders to show updated/sorted list
            await loadOrders();
        } else {
            showToast('Optimization failed: ' + (result.message || 'Unknown error'), 'error');
        }
    } catch (error) {
        console.error('Optimization error:', error);
        showToast('Optimization failed', 'error');
    } finally {
        optimizeBtn.textContent = originalText;
        optimizeBtn.disabled = false;
    }
}

// Utilities
function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function debounce(func, wait) {
    let timeout;
    return function (...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), wait);
    };
}

function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = 'toast';
    if (type) toast.classList.add(type);
    toast.classList.remove('hidden');

    setTimeout(() => {
        toast.classList.add('hidden');
    }, 3000);
}
