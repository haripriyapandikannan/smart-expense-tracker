/**
 * Budget management JavaScript
 */

document.addEventListener('DOMContentLoaded', () => {
    // Add Budget Form Submit
    const addBudgetForm = document.getElementById('addBudgetForm');
    if (addBudgetForm) {
        addBudgetForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const submitBtn = addBudgetForm.querySelector('button[type="submit"]');
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Saving...';

            const payload = {
                category: document.getElementById('addBudgetCategory').value,
                amount_limit: document.getElementById('addBudgetLimit').value,
                month: document.getElementById('addBudgetMonth').value,
                year: document.getElementById('addBudgetYear').value
            };

            try {
                const res = await apiRequest('/budgets/api', {
                    method: 'POST',
                    body: JSON.stringify(payload)
                });
                showToast(res.message || 'Budget saved successfully!', 'success');
                const modal = bootstrap.Modal.getInstance(document.getElementById('addBudgetModal'));
                if (modal) modal.hide();
                setTimeout(() => window.location.reload(), 600);
            } catch (err) {
                showToast(err.message, 'danger');
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="bi bi-check-lg me-1"></i> Save Budget';
            }
        });
    }

    // Edit Budget Form Submit
    const editBudgetForm = document.getElementById('editBudgetForm');
    if (editBudgetForm) {
        editBudgetForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const budgetId = document.getElementById('editBudgetId').value;
            const submitBtn = editBudgetForm.querySelector('button[type="submit"]');
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Updating...';

            const payload = {
                amount_limit: document.getElementById('editBudgetLimit').value
            };

            try {
                const res = await apiRequest(`/budgets/api/${budgetId}`, {
                    method: 'PUT',
                    body: JSON.stringify(payload)
                });
                showToast(res.message || 'Budget updated successfully!', 'success');
                const modal = bootstrap.Modal.getInstance(document.getElementById('editBudgetModal'));
                if (modal) modal.hide();
                setTimeout(() => window.location.reload(), 600);
            } catch (err) {
                showToast(err.message, 'danger');
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="bi bi-check-lg me-1"></i> Update Budget';
            }
        });
    }
});

function openEditBudgetModal(budgetId, category, currentLimit) {
    document.getElementById('editBudgetId').value = budgetId;
    document.getElementById('editBudgetCategoryName').textContent = category;
    document.getElementById('editBudgetLimit').value = currentLimit;

    const modal = new bootstrap.Modal(document.getElementById('editBudgetModal'));
    modal.show();
}

function deleteBudgetPrompt(budgetId, category) {
    confirmDelete(
        `/budgets/api/${budgetId}`,
        'Delete Budget',
        `Are you sure you want to remove the monthly budget for '${category}'? Existing transactions will remain intact.`,
        () => window.location.reload()
    );
}
