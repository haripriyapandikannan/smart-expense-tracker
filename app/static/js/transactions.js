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

    attachMLCategoryPredictor('addTransDesc', 'addTransType', 'addTransCategory', 'addTransMlHint');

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

// Fill sample SMS text
function fillSampleSms(text) {
    const input = document.getElementById('smsAlertInput');
    if (input) input.value = text;
}

// Populate Add Transaction modal from parsed AI response
function applyParsedToAddModal(parsed) {
    const smartModalEl = document.getElementById('smartImportModal');
    const smartModal = bootstrap.Modal.getInstance(smartModalEl);
    if (smartModal) smartModal.hide();

    document.getElementById('addTransType').value = parsed.transaction_type;
    updateCategorySelect('addTransCategory', parsed.transaction_type, parsed.category);
    document.getElementById('addTransAmount').value = parsed.amount;
    document.getElementById('addTransCategory').value = parsed.category;
    document.getElementById('addTransDate').value = parsed.transaction_date;
    document.getElementById('addTransPayment').value = parsed.payment_method;
    document.getElementById('addTransDesc').value = parsed.description;

    const hintElem = document.getElementById('addTransMlHint');
    if (hintElem && parsed.category) {
        hintElem.classList.remove('d-none');
        hintElem.innerHTML = `
            <span class="badge bg-success-subtle text-success border border-success-subtle">
                <i class="bi bi-stars me-1"></i>AI Imported (${parsed.source}): <strong>${parsed.category}</strong> (${parsed.confidence}% confidence)
            </span>
        `;
    }

    const addModal = new bootstrap.Modal(document.getElementById('addTransactionModal'));
    addModal.show();
}

async function analyzeSmsAndPopulate() {
    const smsText = (document.getElementById('smsAlertInput')?.value || '').trim();
    const btn = document.getElementById('parseSmsBtn');
    if (!smsText) {
        showToast('Please paste an SMS or select a sample first.', 'warning');
        return;
    }

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Parsing...';
    try {
        const res = await apiRequest('/transactions/api/parse-sms', {
            method: 'POST',
            body: JSON.stringify({ sms_text: smsText })
        });
        if (res.success && res.parsed) {
            showToast(`Extracted ${formatINR(res.parsed.amount)} (${res.parsed.category})! Review & save.`, 'success');
            applyParsedToAddModal(res.parsed);
        }
    } catch (err) {
        showToast(err.message, 'danger');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="bi bi-cpu me-1"></i> Extract & Auto-Categorize';
    }
}

async function analyzeReceiptTextAndPopulate() {
    const ocrText = (document.getElementById('ocrExtractedText')?.value || '').trim();
    const btn = document.getElementById('parseReceiptBtn');
    if (!ocrText) {
        showToast('Upload a receipt image or load sample receipt text first.', 'warning');
        return;
    }

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Extracting...';
    try {
        const res = await apiRequest('/transactions/api/parse-receipt', {
            method: 'POST',
            body: JSON.stringify({ ocr_text: ocrText })
        });
        if (res.success && res.parsed) {
            showToast(`Scanned ${formatINR(res.parsed.amount)} (${res.parsed.category})! Review & save.`, 'success');
            applyParsedToAddModal(res.parsed);
        }
    } catch (err) {
        showToast(err.message, 'danger');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="bi bi-magic me-1"></i> Extract Amount & Category';
    }
}

// Client-side Tesseract.js OCR trigger on receipt image upload
document.addEventListener('DOMContentLoaded', () => {
    const receiptInput = document.getElementById('receiptFileInput');
    if (!receiptInput) return;

    receiptInput.addEventListener('change', async (e) => {
        const file = e.target.files && e.target.files[0];
        if (!file) return;

        if (typeof Tesseract === 'undefined') {
            showToast('OCR engine is still loading or unavailable offline. You can paste bill text below.', 'warning');
            return;
        }

        const wrap = document.getElementById('ocrProgressWrap');
        const bar = document.getElementById('ocrProgressBar');
        const outputBox = document.getElementById('ocrExtractedText');

        wrap.classList.remove('d-none');
        bar.style.width = '10%';
        bar.textContent = 'Starting OCR...';

        try {
            const result = await Tesseract.recognize(file, 'eng', {
                logger: (m) => {
                    if (m.status === 'recognizing text' && typeof m.progress === 'number') {
                        const pct = Math.max(10, Math.round(m.progress * 100));
                        bar.style.width = `${pct}%`;
                        bar.textContent = `Scanning ${pct}%`;
                    }
                }
            });
            outputBox.value = (result.data && result.data.text) ? result.data.text.trim() : '';
            bar.style.width = '100%';
            bar.textContent = 'Scan Complete!';
            showToast('Receipt text extracted! Click "Extract Amount & Category" to auto-fill.', 'success');
        } catch (err) {
            console.error('OCR Error:', err);
            showToast('Could not scan image clearly. Please try a clearer image or edit text manually.', 'danger');
        }
    });
});
