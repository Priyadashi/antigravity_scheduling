/**
 * Page 2: Order Details & Schedule Board - JavaScript
 */

// DOM Elements
const bomTableBody = document.getElementById('bom-table-body');
const bomSummary = document.getElementById('bom-summary');
const operationsTableBody = document.getElementById('operations-table-body');
const scheduleBoard = document.getElementById('schedule-board');
const toast = document.getElementById('toast');
const confirmBtn = document.getElementById('confirm-btn');

// State
let orderData = null;
let bomData = null;
let routingData = null;
let workCenters = [];
let ganttData = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadData();
    attachEventListeners();
});

function attachEventListeners() {
    document.getElementById('expand-bom').addEventListener('click', () => {
        const content = document.getElementById('bom-content');
        content.style.display = content.style.display === 'none' ? 'block' : 'none';
    });

    confirmBtn.addEventListener('click', confirmSchedule);
}

async function loadData() {
    try {
        console.log('Fetching data for order:', ORDER_ID);

        // Fetch all data in parallel
        const [orderRes, bomRes, routingRes, wcRes, ganttRes] = await Promise.all([
            fetch(`/api/orders/${ORDER_ID}`),
            fetch(`/api/bom/${ORDER_ID}`),
            fetch(`/api/routing/${ORDER_ID}`),
            fetch(`/api/work_centers`),
            fetch(`/api/gantt/${ORDER_ID}`)
        ]);

        if (!orderRes.ok) throw new Error('Failed to load order details');
        if (!bomRes.ok) throw new Error('Failed to load BOM');
        if (!routingRes.ok) throw new Error('Failed to load routing');
        if (!wcRes.ok) throw new Error('Failed to load work centers');
        if (!ganttRes.ok) throw new Error('Failed to load gantt data');

        orderData = await orderRes.json();
        bomData = await bomRes.json();
        routingData = await routingRes.json();
        const wcData = await wcRes.json();
        workCenters = wcData.work_centers;
        ganttData = await ganttRes.json();

        console.log('Data loaded:', { orderData, bomData, routingData, workCenters, ganttData });

        renderBOM();
        renderOperations();
        renderScheduleBoard();

    } catch (error) {
        console.error('Error loading data:', error);
        showToast('Failed to load order data: ' + error.message, 'error');

        // Render error state in board
        scheduleBoard.innerHTML = `<div style="padding:20px; text-align:center; color:var(--danger);">Error loading schedule: ${error.message}</div>`;
    }
}

function renderBOM() {
    bomTableBody.innerHTML = '';

    // Summary
    if (orderData.bom_summary) {
        bomSummary.innerHTML = `
            <strong>BOM Status:</strong> 
            <span class="${bomData.availability_ok ? 'status-good' : 'status-critical'}">
                ${bomData.availability_message}
            </span>
        `;
    }

    // Table
    bomData.materials.forEach(mat => {
        const row = document.createElement('tr');

        // Determine status class
        let statusClass = '';
        if (mat.status === 'sufficient') statusClass = 'material-sufficient';
        else if (mat.status === 'short') statusClass = 'material-short';
        else statusClass = 'material-critical';

        const isGanaur = mat.source === 'Ganaur Plant';

        row.className = statusClass;
        row.innerHTML = `
            <td>
                ${mat.description}
                ${isGanaur ? '<span style="color:#64748b; font-size:0.9em;">(from Ganaur)</span>' : ''}
            </td>
            <td>${mat.required_qty.toLocaleString()} ${mat.unit}</td>
            <td>${mat.available_stock.toLocaleString()} ${mat.unit}</td>
            <td>${mat.on_order_qty > 0 ? mat.on_order_qty.toLocaleString() + ' (' + mat.on_order_eta + ')' : '-'}</td>
            <td style="font-weight:bold; ${mat.closing_inventory >= 0 ? 'background:#dcfce7; color:#166534;' : 'background:#fee2e2; color:#991b1b;'}">
                ${mat.closing_inventory.toLocaleString()} ${mat.unit}
            </td>
        `;
        bomTableBody.appendChild(row);
    });
}

function renderOperations() {
    operationsTableBody.innerHTML = '';

    routingData.operations.forEach(op => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${op.operation_id}</td>
            <td>${op.description}</td>
            <td>${op.work_center}</td>
            <td>${op.standard_time_hours} hrs</td>
            <td>${formatDateTime(op.scheduled_start)}</td>
            <td>${formatDateTime(op.scheduled_end)}</td>
        `;
        operationsTableBody.appendChild(row);
    });
}

function renderScheduleBoard() {
    scheduleBoard.innerHTML = '';

    if (!ganttData || !ganttData.tasks || ganttData.tasks.length === 0) {
        scheduleBoard.innerHTML = '<div style="padding:20px; text-align:center;">No schedule data available</div>';
        return;
    }

    // 1. Determine Date Range
    const dates = ganttData.tasks.map(t => [new Date(t.start), new Date(t.end)]).flat();
    if (dates.length === 0) return;

    const minDate = new Date(Math.min(...dates));
    const maxDate = new Date(Math.max(...dates));

    // Buffer: 1 day before, 2 days after
    minDate.setDate(minDate.getDate() - 1);
    maxDate.setDate(maxDate.getDate() + 2);

    const dayWidth = 100; // px per day
    const totalDays = Math.ceil((maxDate - minDate) / (1000 * 60 * 60 * 24));
    const timelineWidth = totalDays * dayWidth;

    // 2. Render Header
    const header = document.createElement('div');
    header.className = 'schedule-header';

    // Work Center Header Cell
    const wcHeader = document.createElement('div');
    wcHeader.className = 'schedule-header-cell';
    wcHeader.style.width = '200px';
    wcHeader.textContent = 'Work Center';
    header.appendChild(wcHeader);

    // Timeline Header Cells
    const timelineHeaderContainer = document.createElement('div');
    timelineHeaderContainer.className = 'schedule-timeline-container';
    timelineHeaderContainer.style.width = `${timelineWidth}px`;

    for (let i = 0; i < totalDays; i++) {
        const d = new Date(minDate);
        d.setDate(d.getDate() + i);

        const cell = document.createElement('div');
        cell.className = 'schedule-header-cell';
        cell.style.width = `${dayWidth}px`;
        cell.textContent = formatDateShort(d);
        timelineHeaderContainer.appendChild(cell);
    }
    header.appendChild(timelineHeaderContainer);
    scheduleBoard.appendChild(header);

    // 3. Render Rows for each Work Center
    workCenters.forEach(wc => {
        const row = document.createElement('div');
        row.className = 'schedule-row';

        // Work Center Info
        const wcInfo = document.createElement('div');
        wcInfo.className = 'schedule-work-center';
        wcInfo.style.width = '200px';
        wcInfo.innerHTML = `
            <div>${wc.name}</div>
            <div style="font-size:0.75rem; color:#64748b; font-weight:normal;">${wc.description}</div>
        `;
        row.appendChild(wcInfo);

        // Timeline Container for this row
        const timelineContainer = document.createElement('div');
        timelineContainer.className = 'schedule-timeline-container';
        timelineContainer.style.width = `${timelineWidth}px`;

        // Grid Background
        for (let i = 0; i < totalDays; i++) {
            const cell = document.createElement('div');
            cell.className = 'schedule-cell';
            cell.style.width = `${dayWidth}px`;
            timelineContainer.appendChild(cell);
        }

        // Tasks
        const wcTasks = ganttData.tasks.filter(t => t.work_center_id === wc.id);

        wcTasks.forEach(task => {
            const taskStart = new Date(task.start);
            const taskEnd = new Date(task.end);

            // Calculate position
            const startDiff = (taskStart - minDate) / (1000 * 60 * 60 * 24);
            const duration = (taskEnd - taskStart) / (1000 * 60 * 60 * 24); // Exclusive end date

            const left = startDiff * dayWidth;
            const width = duration * dayWidth;

            // Extract Order ID from task name (e.g., "PO-2024-1000: Operation 10")
            const orderIdMatch = task.name.match(/^([^:]+)/);
            const displayText = orderIdMatch ? orderIdMatch[1] : task.name;

            const block = document.createElement('div');
            // Apply 'other-order' class for non-current orders
            const blockClass = task.is_current ? 'schedule-block current' : 'schedule-block other-order';
            block.className = blockClass;
            block.style.left = `${left + 2}px`; // +2 for padding
            block.style.width = `${width - 4}px`; // -4 for padding
            block.textContent = displayText;
            block.title = `${task.name} (${task.start} to ${task.end})`;

            timelineContainer.appendChild(block);
        });

        row.appendChild(timelineContainer);
        scheduleBoard.appendChild(row);
    });
}

async function confirmSchedule() {
    const btn = document.getElementById('confirm-btn');
    const originalText = btn.textContent;
    btn.textContent = 'Updating SAP...';
    btn.disabled = true;

    try {
        const response = await fetch('/api/confirm', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                order_id: ORDER_ID,
                schedule: ganttData
            })
        });

        const result = await response.json();

        if (result.status === 'success') {
            showToast(result.message, 'success');
            document.getElementById('status-indicator').innerHTML = `
                <span class="status-dot status-ready" style="background:#166534"></span>
                Confirmed in SAP
            `;
        } else {
            showToast(result.message, 'error');
        }
    } catch (error) {
        console.error('Error confirming:', error);
        showToast('Failed to connect to SAP', 'error');
    } finally {
        btn.textContent = originalText;
        btn.disabled = false;
    }
}

// Utilities
function formatDateTime(dateStr) {
    if (!dateStr) return '-';
    const date = new Date(dateStr);
    return date.toLocaleString('en-US', {
        month: 'short', day: 'numeric',
        hour: 'numeric', minute: '2-digit'
    });
}

function formatDateShort(date) {
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

function showToast(message, type = 'info') {
    toast.textContent = message;
    toast.className = 'toast';
    if (type) toast.classList.add(type);
    toast.classList.remove('hidden');

    setTimeout(() => {
        toast.classList.add('hidden');
    }, 3000);
}
