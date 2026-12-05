/**
 * Smart Expense Tracker Core JavaScript
 * Handles CSRF tokens, dynamic modals, AJAX operations, and Indian number formatting.
 */

// Retrieve CSRF token from meta tag
function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
}

// Indian Rupee currency formatting for client-side display
function formatINR(amount, includeSymbol = true) {
    if (amount === null || amount === undefined || isNaN(amount)) {
        return includeSymbol ? '₹0.00' : '0.00';
    }
    const num = parseFloat(amount);
    const isNegative = num < 0;
    const absNum = Math.abs(num);
    const fixed = absNum.toFixed(2);
    const [intPart, decPart] = fixed.split('.');

    let formattedInt = intPart;
    if (intPart.length > 3) {
        const lastThree = intPart.substring(intPart.length - 3);
        const rest = intPart.substring(0, intPart.length - 3);
        const groups = [];
        let remaining = rest;
        while (remaining.length > 2) {
            groups.unshift(remaining.substring(remaining.length - 2));
            remaining = remaining.substring(0, remaining.length - 2);
        }
        if (remaining.length > 0) {
            groups.unshift(remaining);
        }
        formattedInt = groups.join(',') + ',' + lastThree;
    }

    const formatted = `${isNegative ? '-' : ''}${formattedInt}.${decPart}`;
    return includeSymbol ? `₹${formatted}` : formatted;
}

// Wrapper for fetch requests with automatic CSRF header and JSON parsing
async function apiRequest(url, options = {}) {
    const defaultHeaders = {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCsrfToken(),
        'X-Requested-With': 'XMLHttpRequest'
    };

    options.headers = { ...defaultHeaders, ...(options.headers || {}) };

    try {
        const response = await fetch(url, options);
        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
            throw new Error(data.error || (data.errors ? data.errors.join(', ') : `HTTP error ${response.status}`));
        }
        return data;
    } catch (err) {
        console.error('API Error:', err);
        throw err;
    }
}

// Category lists for dynamic dropdowns
const CATEGORIES_DATA = {
    EXPENSE: [
        'Food',
        'Transportation',
        'Shopping',
        'Education',
        'Bills and Utilities',
        'Healthcare',
        'Entertainment',
        'Housing',
        'Personal Care',
        'Other'
    ],
    INCOME: [
        'Salary',
        'Allowance',
        'Freelance',
        'Scholarship',
        'Other Income'
    ]
};

// Update Category dropdown options based on selected Transaction Type
function updateCategorySelect(selectElementId, typeValue, selectedCategory = '') {
    const selectElem = document.getElementById(selectElementId);
    if (!selectElem) return;

    const type = (typeValue || 'EXPENSE').toUpperCase();
    const categories = CATEGORIES_DATA[type] || CATEGORIES_DATA.EXPENSE;

    selectElem.innerHTML = '';
    categories.forEach(cat => {
        const opt = document.createElement('option');
        opt.value = cat;
        opt.textContent = cat;
        if (cat === selectedCategory) {
            opt.selected = true;
        }
        selectElem.appendChild(opt);
    });
}

// Global Toast / Alert Banner
function showToast(message, type = 'success') {
    const container = document.getElementById('toastContainer');
    if (!container) {
        alert(message);
        return;
    }

    const toast = document.createElement('div');
    toast.className = `alert alert-${type} alert-dismissible fade show shadow-sm mb-2`;
    toast.role = 'alert';
    toast.innerHTML = `
        <div class="d-flex align-items-center">
            <i class="bi ${type === 'success' ? 'bi-check-circle-fill' : 'bi-exclamation-triangle-fill'} me-2"></i>
            <div>${message}</div>
        </div>
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    container.appendChild(toast);

    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 200);
    }, 4000);
}

// Common Delete Confirmation Dialog
let deleteTargetUrl = null;
let onDeleteSuccessCallback = null;

function confirmDelete(url, title = 'Delete Item', message = 'Are you sure you want to delete this item? This action cannot be undone.', onSuccess = null) {
    deleteTargetUrl = url;
    onDeleteSuccessCallback = onSuccess;

    const titleElem = document.getElementById('confirmDeleteModalTitle');
    const msgElem = document.getElementById('confirmDeleteModalBody');
    if (titleElem) titleElem.textContent = title;
    if (msgElem) msgElem.textContent = message;

    const modalElem = document.getElementById('confirmDeleteModal');
    if (modalElem) {
        const modal = new bootstrap.Modal(modalElem);
        modal.show();
    }
}

document.addEventListener('DOMContentLoaded', () => {
    // Setup Sidebar Mobile Toggle
    const sidebarToggleBtn = document.getElementById('sidebarToggle');
    const sidebar = document.querySelector('.app-sidebar');
    const backdrop = document.getElementById('sidebarBackdrop');

    if (sidebarToggleBtn && sidebar && backdrop) {
        sidebarToggleBtn.addEventListener('click', () => {
            sidebar.classList.toggle('show');
            backdrop.classList.toggle('show');
        });

        backdrop.addEventListener('click', () => {
            sidebar.classList.remove('show');
            backdrop.classList.remove('show');
        });
    }

    // Hook delete confirmation confirm button
    const confirmDeleteBtn = document.getElementById('confirmDeleteBtn');
    if (confirmDeleteBtn) {
        confirmDeleteBtn.addEventListener('click', async () => {
            if (!deleteTargetUrl) return;

            confirmDeleteBtn.disabled = true;
            confirmDeleteBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Deleting...';

            try {
                const res = await apiRequest(deleteTargetUrl, { method: 'DELETE' });
                showToast(res.message || 'Deleted successfully.', 'success');

                const modalElem = document.getElementById('confirmDeleteModal');
                const modal = bootstrap.Modal.getInstance(modalElem);
                if (modal) modal.hide();

                if (typeof onDeleteSuccessCallback === 'function') {
                    onDeleteSuccessCallback();
                } else {
                    setTimeout(() => window.location.reload(), 600);
                }
            } catch (err) {
                showToast(err.message, 'danger');
            } finally {
                confirmDeleteBtn.disabled = false;
                confirmDeleteBtn.innerHTML = '<i class="bi bi-trash3 me-1"></i> Confirm Delete';
            }
        });
    }

    // Global Quick Add Transaction modal logic
    const quickTypeSelect = document.getElementById('quickTransType');
    if (quickTypeSelect) {
        quickTypeSelect.addEventListener('change', () => {
            updateCategorySelect('quickTransCategory', quickTypeSelect.value);
        });
        updateCategorySelect('quickTransCategory', quickTypeSelect.value);
    }

    attachMLCategoryPredictor('quickTransDesc', 'quickTransType', 'quickTransCategory', 'quickTransMlHint');

    const quickAddForm = document.getElementById('quickAddTransactionForm');
    if (quickAddForm) {
        quickAddForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const submitBtn = quickAddForm.querySelector('button[type="submit"]');
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Saving...';

            const payload = {
                transaction_type: quickAddForm.querySelector('#quickTransType').value,
                amount: quickAddForm.querySelector('#quickTransAmount').value,
                category: quickAddForm.querySelector('#quickTransCategory').value,
                transaction_date: quickAddForm.querySelector('#quickTransDate').value,
                payment_method: quickAddForm.querySelector('#quickTransPayment').value,
                description: quickAddForm.querySelector('#quickTransDesc').value
            };

            try {
                const res = await apiRequest('/transactions/api', {
                    method: 'POST',
                    body: JSON.stringify(payload)
                });
                showToast(res.message || 'Transaction saved successfully!', 'success');
                quickAddForm.reset();

                const modalElem = document.getElementById('quickAddModal');
                const modal = bootstrap.Modal.getInstance(modalElem);
                if (modal) modal.hide();

                // If on dashboard, transactions, or analytics, reload to refresh totals
                setTimeout(() => window.location.reload(), 600);
            } catch (err) {
                showToast(err.message, 'danger');
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="bi bi-check-lg me-1"></i> Save Transaction';
            }
        });
    }
});

/**
 * Attach live ML Auto-Categorizer to a description input & category dropdown.
 */
function attachMLCategoryPredictor(descInputId, typeSelectId, categorySelectId, hintElemId) {
    const descInput = document.getElementById(descInputId);
    const typeSelect = document.getElementById(typeSelectId);
    const catSelect = document.getElementById(categorySelectId);
    const hintElem = document.getElementById(hintElemId);

    if (!descInput || !typeSelect || !catSelect) return;

    let timer = null;
    let userManuallyChanged = false;

    catSelect.addEventListener('change', () => {
        userManuallyChanged = true;
    });

    typeSelect.addEventListener('change', () => {
        userManuallyChanged = false;
        if (hintElem) hintElem.classList.add('d-none');
    });

    descInput.addEventListener('input', () => {
        clearTimeout(timer);
        const text = descInput.value.trim();
        if (text.length < 3) {
            if (hintElem) hintElem.classList.add('d-none');
            return;
        }

        timer = setTimeout(async () => {
            try {
                const res = await apiRequest('/transactions/api/predict-category', {
                    method: 'POST',
                    body: JSON.stringify({
                        description: text,
                        transaction_type: typeSelect.value
                    })
                });

                if (res.success && res.predicted_category) {
                    if (!userManuallyChanged) {
                        catSelect.value = res.predicted_category;
                    }
                    if (hintElem) {
                        hintElem.classList.remove('d-none');
                        hintElem.innerHTML = `
                            <span class="badge bg-primary-subtle text-primary border border-primary-subtle">
                                <i class="bi bi-stars me-1"></i>AI Predicted: <strong>${res.predicted_category}</strong> (${res.confidence}%)
                            </span>
                            ${userManuallyChanged && catSelect.value !== res.predicted_category
                                ? `<button type="button" class="btn btn-link btn-sm p-0 ms-1 text-decoration-none" onclick="document.getElementById('${categorySelectId}').value='${res.predicted_category}'">Apply</button>`
                                : ''}
                        `;
                    }
                }
            } catch (_) {
                // Silent ignore for UX smoothness
            }
        }, 320);
    });
}

// Floating AI Chatbot Drawer
function toggleAiChatBox() {
    const box = document.getElementById('aiChatBox');
    if (box) box.classList.toggle('d-none');
}

function appendAiChatBubble(text, isUser) {
    const container = document.getElementById('aiChatMessages');
    if (!container) return;
    const div = document.createElement('div');
    div.className = isUser
        ? 'p-2 rounded-3 bg-primary text-white small mb-2 ms-4 text-end'
        : 'p-2 rounded-3 bg-white border small mb-2 me-3 shadow-sm';
    div.textContent = text;
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
}

function sendAiChatFromInput() {
    const input = document.getElementById('aiChatInput');
    if (!input) return;
    const msg = input.value.trim();
    if (!msg) return;
    input.value = '';
    sendAiChat(msg);
}

async function sendAiChat(message) {
    appendAiChatBubble(message, true);
    try {
        const res = await apiRequest('/analytics/api/chat', {
            method: 'POST',
            body: JSON.stringify({ message })
        });
        appendAiChatBubble(res.reply || 'No response available.', false);
    } catch (err) {
        appendAiChatBubble('Sorry, could not reach AI assistant right now.', false);
    }
}

// Web Speech API Voice-to-Expense Entry
function startVoiceExpenseEntry(prefix) {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    const statusElem = document.getElementById(prefix === 'quick' ? 'quickVoiceStatus' : 'voiceTranscriptStatus');

    if (!SpeechRec) {
        const manual = prompt('Your browser does not support live mic capture. Type what you would say (e.g., "Spent 250 on Swiggy dinner"):');
        if (manual && manual.trim()) parseAndFillVoice(manual.trim(), prefix);
        return;
    }

    const rec = new SpeechRec();
    rec.lang = 'en-IN';
    rec.interimResults = false;
    rec.maxAlternatives = 1;

    if (statusElem) statusElem.textContent = 'Listening... Speak now (e.g. "Spent 250 on Swiggy")';

    rec.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        if (statusElem) statusElem.textContent = `Heard: "${transcript}"`;
        parseAndFillVoice(transcript, prefix);
    };

    rec.onerror = (event) => {
        if (statusElem) statusElem.textContent = `Mic error (${event.error}). Try typing or check mic permission.`;
    };

    rec.start();
}

async function parseAndFillVoice(transcript, prefix) {
    try {
        const res = await apiRequest('/transactions/api/parse-voice', {
            method: 'POST',
            body: JSON.stringify({ voice_text: transcript })
        });
        if (!res.success || !res.parsed) return;
        const p = res.parsed;

        if (prefix === 'quick') {
            document.getElementById('quickTransType').value = p.transaction_type;
            updateCategorySelect('quickTransCategory', p.transaction_type, p.category);
            document.getElementById('quickTransAmount').value = p.amount;
            document.getElementById('quickTransCategory').value = p.category;
            document.getElementById('quickTransPayment').value = p.payment_method;
            document.getElementById('quickTransDate').value = p.transaction_date;
            document.getElementById('quickTransDesc').value = p.description;
            const hint = document.getElementById('quickTransMlHint');
            if (hint) {
                hint.classList.remove('d-none');
                hint.innerHTML = `<span class="badge bg-success-subtle text-success">Voice + AI: ${p.category} (${p.confidence}%)</span>`;
            }
        } else if (typeof applyParsedToAddModal === 'function') {
            applyParsedToAddModal(p);
        }
        showToast(`Voice parsed: ${formatINR(p.amount)} (${p.category})`, 'success');
    } catch (err) {
        showToast(err.message, 'danger');
    }
}
