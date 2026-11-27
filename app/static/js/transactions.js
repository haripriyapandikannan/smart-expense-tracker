/**
 * Transactions CRUD and filtering functionality
 */

document.addEventListener('DOMContentLoaded', () => {
    // Add Transaction Modal type switch
    const transTypeSelect = document.getElementById('addTransType');
    if (transTypeSelect) {
        transTypeSelect.addEventListener('change', () => {
            updateCategorySelect('addTransCategory', transTypeSelect.value);
        });
        updateCategorySelect('addTransCategory', transTypeSelect.value);
    }

    // Edit Transaction Modal type switch
    const editTransType = document.getElementById('editTransType');
    if (editTransType) {
        editTransType.addEventListener('change', () => {
            updateCategorySelect('editTransCategory', editTransType.value);
        });
    }

    // Handle Add Transaction Form Submit
    const addForm = document.getElementById('addTransactionForm');
    if (addForm) {
        addForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const submitBtn = addForm.querySelector('button[type="submit"]');
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Saving...';

            const payload = {
                transaction_type: document.getElementById('addTransType').value,
                amount: document.getElementById('addTransAmount').value,
                category: document.getElementById('addTransCategory').value,
                transaction_date: document.getElementById('addTransDate').value,
                payment_method: document.getElementById('addTransPayment').value,
                description: document.getElementById('addTransDesc').value
            };

            try {
                const res = await apiRequest('/transactions/api', {
                    method: 'POST',
                    body: JSON.stringify(payload)
                });
                showToast(res.message || 'Transaction added successfully!', 'success');
                const modal = bootstrap.Modal.getInstance(document.getElementById('addTransactionModal'));
                if (modal) modal.hide();
                setTimeout(() => window.location.reload(), 600);
            } catch (err) {
                showToast(err.message, 'danger');
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="bi bi-check-lg me-1"></i> Save Transaction';
            }
        });
    }

    // Handle Edit Transaction Form Submit
    const editForm = document.getElementById('editTransactionForm');
    if (editForm) {
        editForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const transId = document.getElementById('editTransId').value;
            const submitBtn = editForm.querySelector('button[type="submit"]');
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Updating...';

            const payload = {
                transaction_type: document.getElementById('editTransType').value,
                amount: document.getElementById('editTransAmount').value,
                category: document.getElementById('editTransCategory').value,
                transaction_date: document.getElementById('editTransDate').value,
                payment_method: document.getElementById('editTransPayment').value,
                description: document.getElementById('editTransDesc').value
            };

            try {
                const res = await apiRequest(`/transactions/api/${transId}`, {
                    method: 'PUT',
                    body: JSON.stringify(payload)
                });
                showToast(res.message || 'Transaction updated successfully!', 'success');
                const modal = bootstrap.Modal.getInstance(document.getElementById('editTransactionModal'));
                if (modal) modal.hide();
                setTimeout(() => window.location.reload(), 600);
            } catch (err) {
                showToast(err.message, 'danger');
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="bi bi-check-lg me-1"></i> Update Transaction';
            }
        });
    }
});

// Open edit modal and populate data
async function openEditTransactionModal(transactionId) {
    try {
        const res = await apiRequest(`/transactions/api/${transactionId}`);
        if (!res.success || !res.transaction) {
            showToast('Failed to load transaction details.', 'danger');
            return;
        }

        const t = res.transaction;
        document.getElementById('editTransId').value = t.id;
        document.getElementById('editTransType').value = t.transaction_type;
        document.getElementById('editTransAmount').value = t.amount;
        updateCategorySelect('editTransCategory', t.transaction_type, t.category);
        document.getElementById('editTransCategory').value = t.category;
        document.getElementById('editTransDate').value = t.transaction_date;
        document.getElementById('editTransPayment').value = t.payment_method;
        document.getElementById('editTransDesc').value = t.description;

        const modal = new bootstrap.Modal(document.getElementById('editTransactionModal'));
        modal.show();
    } catch (err) {
        showToast(err.message, 'danger');
    }
}

// Trigger Delete Transaction
function deleteTransactionPrompt(transactionId, category, amount) {
    confirmDelete(
        `/transactions/api/${transactionId}`,
        'Delete Transaction',
        `Are you sure you want to delete the ${category} transaction of ${formatINR(amount)}? Your monthly budget and analytics will be updated accordingly.`,
        () => window.location.reload()
    );
}
