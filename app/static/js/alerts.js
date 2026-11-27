/**
 * Notifications & Budget Alerts JavaScript
 */

async function markAlertAsRead(alertId, btnElem) {
    if (btnElem) {
        btnElem.disabled = true;
        btnElem.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
    }

    try {
        const res = await apiRequest(`/alerts/api/${alertId}/read`, { method: 'POST' });
        showToast(res.message || 'Notification marked as read.', 'success');
        
        // Remove or update row styling
        const alertItem = document.getElementById(`alert-card-${alertId}`);
        if (alertItem) {
            alertItem.classList.remove('border-warning', 'border-danger', 'bg-warning-subtle', 'bg-danger-subtle');
            alertItem.classList.add('bg-white', 'border-secondary-subtle');
            const unreadBadge = alertItem.querySelector('.unread-indicator');
            if (unreadBadge) unreadBadge.remove();
            if (btnElem) btnElem.remove();
        }

        // Update topbar badge
        const topbarBadge = document.getElementById('topbarAlertBadge');
        if (topbarBadge) {
            if (res.unread_count > 0) {
                topbarBadge.textContent = res.unread_count;
                topbarBadge.classList.remove('d-none');
            } else {
                topbarBadge.classList.add('d-none');
            }
        }
    } catch (err) {
        showToast(err.message, 'danger');
        if (btnElem) {
            btnElem.disabled = false;
            btnElem.innerHTML = '<i class="bi bi-check2"></i> Mark Read';
        }
    }
}

async function markAllAlertsAsRead() {
    const btn = document.getElementById('markAllReadBtn');
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Updating...';
    }

    try {
        const res = await apiRequest('/alerts/api/mark-all-read', { method: 'POST' });
        showToast(res.message || 'All notifications marked as read.', 'success');
        setTimeout(() => window.location.reload(), 600);
    } catch (err) {
        showToast(err.message, 'danger');
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="bi bi-check2-all me-1"></i> Mark All as Read';
        }
    }
}
