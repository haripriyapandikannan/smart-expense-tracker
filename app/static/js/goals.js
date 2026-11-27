/**
 * Savings Goals JavaScript
 */

document.addEventListener('DOMContentLoaded', () => {
    // Add Goal Form Submit
    const addGoalForm = document.getElementById('addGoalForm');
    if (addGoalForm) {
        addGoalForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const submitBtn = addGoalForm.querySelector('button[type="submit"]');
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Saving...';

            const payload = {
                goal_name: document.getElementById('addGoalName').value,
                target_amount: document.getElementById('addGoalTarget').value,
                current_amount: document.getElementById('addGoalCurrent').value,
                target_date: document.getElementById('addGoalDate').value,
                description: document.getElementById('addGoalDesc').value
            };

            try {
                const res = await apiRequest('/goals/api', {
                    method: 'POST',
                    body: JSON.stringify(payload)
                });
                showToast(res.message || 'Savings goal created!', 'success');
                const modal = bootstrap.Modal.getInstance(document.getElementById('addGoalModal'));
                if (modal) modal.hide();
                setTimeout(() => window.location.reload(), 600);
            } catch (err) {
                showToast(err.message, 'danger');
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="bi bi-check-lg me-1"></i> Save Goal';
            }
        });
    }

    // Edit Goal Form Submit
    const editGoalForm = document.getElementById('editGoalForm');
    if (editGoalForm) {
        editGoalForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const goalId = document.getElementById('editGoalId').value;
            const submitBtn = editGoalForm.querySelector('button[type="submit"]');
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Updating...';

            const payload = {
                goal_name: document.getElementById('editGoalName').value,
                target_amount: document.getElementById('editGoalTarget').value,
                current_amount: document.getElementById('editGoalCurrent').value,
                target_date: document.getElementById('editGoalDate').value,
                description: document.getElementById('editGoalDesc').value,
                status: document.getElementById('editGoalStatus').value
            };

            try {
                const res = await apiRequest(`/goals/api/${goalId}`, {
                    method: 'PUT',
                    body: JSON.stringify(payload)
                });
                showToast(res.message || 'Savings goal updated!', 'success');
                const modal = bootstrap.Modal.getInstance(document.getElementById('editGoalModal'));
                if (modal) modal.hide();
                setTimeout(() => window.location.reload(), 600);
            } catch (err) {
                showToast(err.message, 'danger');
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="bi bi-check-lg me-1"></i> Update Goal';
            }
        });
    }
});

async function openEditGoalModal(goalId) {
    try {
        const res = await apiRequest(`/goals/api/${goalId}`);
        if (!res.success || !res.goal) {
            showToast('Failed to load goal details.', 'danger');
            return;
        }

        const g = res.goal;
        document.getElementById('editGoalId').value = g.id;
        document.getElementById('editGoalName').value = g.goal_name;
        document.getElementById('editGoalTarget').value = g.target_amount;
        document.getElementById('editGoalCurrent').value = g.current_amount;
        document.getElementById('editGoalDate').value = g.target_date;
        document.getElementById('editGoalDesc').value = g.description;
        document.getElementById('editGoalStatus').value = g.status;

        const modal = new bootstrap.Modal(document.getElementById('editGoalModal'));
        modal.show();
    } catch (err) {
        showToast(err.message, 'danger');
    }
}

function deleteGoalPrompt(goalId, goalName) {
    confirmDelete(
        `/goals/api/${goalId}`,
        'Delete Savings Goal',
        `Are you sure you want to delete the savings goal '${goalName}'?`,
        () => window.location.reload()
    );
}
