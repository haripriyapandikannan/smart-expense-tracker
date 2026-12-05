import 'dart:async';
import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../utils/formatters.dart';

class TransactionsScreen extends StatefulWidget {
  final VoidCallback onDataChanged;
  const TransactionsScreen({super.key, required this.onDataChanged});

  @override
  State<TransactionsScreen> createState() => _TransactionsScreenState();
}

class _TransactionsScreenState extends State<TransactionsScreen> {
  bool _loading = true;
  String? _error;
  String _filterType = '';
  List<dynamic> _items = [];
  List<String> _expenseCategories = ['Food', 'Transportation', 'Shopping', 'Education', 'Bills and Utilities', 'Healthcare', 'Entertainment', 'Housing', 'Personal Care', 'Other'];
  List<String> _incomeCategories = ['Salary', 'Allowance', 'Freelance', 'Scholarship', 'Other Income'];
  List<String> _paymentMethods = ['UPI', 'Debit Card', 'Credit Card', 'Cash', 'Bank Transfer', 'Other'];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final res = await ApiService.getTransactions(type: _filterType.isEmpty ? null : _filterType);
      if (mounted) {
        setState(() {
          _items = (res['transactions'] ?? []) as List<dynamic>;
          if (res['expense_categories'] != null) {
            _expenseCategories = List<String>.from(res['expense_categories'] as List);
          }
          if (res['income_categories'] != null) {
            _incomeCategories = List<String>.from(res['income_categories'] as List);
          }
          if (res['payment_methods'] != null) {
            _paymentMethods = List<String>.from(res['payment_methods'] as List);
          }
          _loading = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = e.toString().replaceFirst('Exception: ', '');
          _loading = false;
        });
      }
    }
  }

  Future<void> _deleteItem(int id) async {
    try {
      await ApiService.deleteTransaction(id);
      widget.onDataChanged();
      await _load();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Transaction deleted.')));
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString()), backgroundColor: Colors.red));
      }
    }
  }

  Future<void> _openSmsImportDialog() async {
    final smsCtrl = TextEditingController();
    bool parsing = false;

    await showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDlgState) => AlertDialog(
          title: const Text('Smart UPI / Bank SMS Parser'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                TextField(
                  controller: smsCtrl,
                  maxLines: 3,
                  decoration: const InputDecoration(
                    hintText: 'Paste Bank / GPay / PhonePe SMS alert...',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    ActionChip(
                      label: const Text('Swiggy UPI', style: TextStyle(fontSize: 11)),
                      onPressed: () => smsCtrl.text = 'Rs.480.00 debited from A/c **4521 via UPI to SWIGGY on 05-12-2026.',
                    ),
                    ActionChip(
                      label: const Text('Uber GPay', style: TextStyle(fontSize: 11)),
                      onPressed: () => smsCtrl.text = 'Paid Rs.245 to Uber India via Google Pay UPI',
                    ),
                    ActionChip(
                      label: const Text('Salary Credit', style: TextStyle(fontSize: 11)),
                      onPressed: () => smsCtrl.text = 'Your A/c XX5678 is credited with Rs 45,000.00 on 01-12-2026 for Monthly Salary',
                    ),
                  ],
                ),
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
            FilledButton(
              onPressed: parsing
                  ? null
                  : () async {
                      if (smsCtrl.text.trim().isEmpty) return;
                      setDlgState(() => parsing = true);
                      try {
                        final res = await ApiService.parseSms(smsCtrl.text.trim());
                        final parsed = res['parsed'] as Map<String, dynamic>;
                        if (ctx.mounted) Navigator.pop(ctx);
                        if (mounted) {
                          _openAddSheet(prefill: parsed);
                        }
                      } catch (e) {
                        setDlgState(() => parsing = false);
                        ScaffoldMessenger.of(context).showSnackBar(
                          SnackBar(content: Text(e.toString().replaceFirst('Exception: ', '')), backgroundColor: Colors.red),
                        );
                      }
                    },
              child: parsing
                  ? const SizedBox(height: 16, width: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : const Text('Extract & Categorize'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _openVoiceImportDialog() async {
    final voiceCtrl = TextEditingController();
    bool parsing = false;

    await showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDlgState) => AlertDialog(
          title: const Text('Voice / Spoken Expense Entry'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Tap the keyboard Mic icon to dictate, or choose a spoken sample:',
                  style: TextStyle(fontSize: 12, color: Color(0xFF64748B)),
                ),
                const SizedBox(height: 8),
                TextField(
                  controller: voiceCtrl,
                  maxLines: 2,
                  decoration: const InputDecoration(
                    hintText: 'e.g. Spent 250 rupees on Swiggy dinner',
                    prefixIcon: Icon(Icons.mic, color: Colors.red),
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    ActionChip(
                      label: const Text('Swiggy 250', style: TextStyle(fontSize: 11)),
                      onPressed: () => voiceCtrl.text = 'Spent 250 rupees on Swiggy for dinner',
                    ),
                    ActionChip(
                      label: const Text('Uber 180', style: TextStyle(fontSize: 11)),
                      onPressed: () => voiceCtrl.text = 'Paid 180 for Uber auto via UPI',
                    ),
                  ],
                ),
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
            FilledButton(
              onPressed: parsing
                  ? null
                  : () async {
                      if (voiceCtrl.text.trim().isEmpty) return;
                      setDlgState(() => parsing = true);
                      try {
                        final res = await ApiService.parseVoice(voiceCtrl.text.trim());
                        final parsed = res['parsed'] as Map<String, dynamic>;
                        if (ctx.mounted) Navigator.pop(ctx);
                        if (mounted) _openAddSheet(prefill: parsed);
                      } catch (e) {
                        setDlgState(() => parsing = false);
                        ScaffoldMessenger.of(context).showSnackBar(
                          SnackBar(content: Text(e.toString().replaceFirst('Exception: ', '')), backgroundColor: Colors.red),
                        );
                      }
                    },
              child: parsing
                  ? const SizedBox(height: 16, width: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : const Text('Parse & Fill'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _openAddSheet({Map<String, dynamic>? prefill}) async {
    String tType = (prefill?['transaction_type'] ?? 'EXPENSE').toString();
    List<String> cats = tType == 'INCOME' ? _incomeCategories : _expenseCategories;
    String category = (prefill?['category'] ?? cats.first).toString();
    if (!cats.contains(category)) category = cats.first;

    String paymentMethod = (prefill?['payment_method'] ?? _paymentMethods.first).toString();
    if (!_paymentMethods.contains(paymentMethod)) paymentMethod = _paymentMethods.first;

    final amountCtrl = TextEditingController(text: prefill?['amount']?.toString() ?? '');
    final descCtrl = TextEditingController(text: prefill?['description']?.toString() ?? '');
    final dateCtrl = TextEditingController(
      text: prefill?['transaction_date']?.toString() ?? DateTime.now().toIso8601String().substring(0, 10),
    );
    String? mlHint = prefill != null ? 'AI Imported: $category (${prefill['confidence']}%)' : null;
    Timer? debounce;
    bool saving = false;

    await showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(20))),
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) {
          cats = tType == 'INCOME' ? _incomeCategories : _expenseCategories;
          if (!cats.contains(category)) category = cats.first;

          return Padding(
            padding: EdgeInsets.only(
              left: 20,
              right: 20,
              top: 20,
              bottom: MediaQuery.of(ctx).viewInsets.bottom + 20,
            ),
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Text('Add Transaction', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 12),
                  SegmentedButton<String>(
                    segments: const [
                      ButtonSegment(value: 'EXPENSE', label: Text('Expense')),
                      ButtonSegment(value: 'INCOME', label: Text('Income')),
                    ],
                    selected: {tType},
                    onSelectionChanged: (sel) {
                      setSheetState(() {
                        tType = sel.first;
                        cats = tType == 'INCOME' ? _incomeCategories : _expenseCategories;
                        category = cats.first;
                        mlHint = null;
                      });
                    },
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: descCtrl,
                    decoration: const InputDecoration(
                      labelText: 'Description (AI Auto-Categorizes)',
                      hintText: 'e.g. Swiggy biryani, Uber cab',
                      border: OutlineInputBorder(),
                    ),
                    onChanged: (val) {
                      debounce?.cancel();
                      if (val.trim().length < 3) return;
                      debounce = Timer(const Duration(milliseconds: 350), () async {
                        try {
                          final pred = await ApiService.predictCategory(val.trim(), tType);
                          final predicted = pred['predicted_category']?.toString();
                          final conf = pred['confidence'];
                          if (predicted != null && cats.contains(predicted)) {
                            setSheetState(() {
                              category = predicted;
                              mlHint = 'AI Predicted: $predicted ($conf%)';
                            });
                          }
                        } catch (_) {}
                      });
                    },
                  ),
                  if (mlHint != null) ...[
                    const SizedBox(height: 6),
                    Text(mlHint!, style: const TextStyle(fontSize: 12, color: Color(0xFF2563EB), fontWeight: FontWeight.w600)),
                  ],
                  const SizedBox(height: 12),
                  TextField(
                    controller: amountCtrl,
                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                    decoration: const InputDecoration(labelText: 'Amount (₹)', border: OutlineInputBorder()),
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Expanded(
                        child: DropdownButtonFormField<String>(
                          value: category,
                          isExpanded: true,
                          decoration: const InputDecoration(labelText: 'Category', border: OutlineInputBorder()),
                          items: cats.map((c) => DropdownMenuItem(value: c, child: Text(c, overflow: TextOverflow.ellipsis))).toList(),
                          onChanged: (v) {
                            if (v != null) setSheetState(() => category = v);
                          },
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: DropdownButtonFormField<String>(
                          value: paymentMethod,
                          isExpanded: true,
                          decoration: const InputDecoration(labelText: 'Method', border: OutlineInputBorder()),
                          items: _paymentMethods.map((m) => DropdownMenuItem(value: m, child: Text(m, overflow: TextOverflow.ellipsis))).toList(),
                          onChanged: (v) {
                            if (v != null) setSheetState(() => paymentMethod = v);
                          },
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: dateCtrl,
                    decoration: const InputDecoration(labelText: 'Date (YYYY-MM-DD)', border: OutlineInputBorder()),
                  ),
                  const SizedBox(height: 16),
                  FilledButton(
                    onPressed: saving
                        ? null
                        : () async {
                            setSheetState(() => saving = true);
                            try {
                              await ApiService.createTransaction({
                                'transaction_type': tType,
                                'amount': amountCtrl.text.trim(),
                                'category': category,
                                'payment_method': paymentMethod,
                                'transaction_date': dateCtrl.text.trim(),
                                'description': descCtrl.text.trim(),
                              });
                              if (ctx.mounted) Navigator.pop(ctx);
                              widget.onDataChanged();
                              await _load();
                              if (mounted) {
                                ScaffoldMessenger.of(context).showSnackBar(
                                  const SnackBar(content: Text('Transaction saved & synced to cloud!')),
                                );
                              }
                            } catch (e) {
                              setSheetState(() => saving = false);
                              ScaffoldMessenger.of(context).showSnackBar(
                                SnackBar(content: Text(e.toString().replaceFirst('Exception: ', '')), backgroundColor: Colors.red),
                              );
                            }
                          },
                    child: saving
                        ? const SizedBox(height: 18, width: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Text('Save Transaction'),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
    debounce?.cancel();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
            child: Row(
              children: [
                Expanded(
                  child: SegmentedButton<String>(
                    segments: const [
                      ButtonSegment(value: '', label: Text('All')),
                      ButtonSegment(value: 'EXPENSE', label: Text('Expense')),
                      ButtonSegment(value: 'INCOME', label: Text('Income')),
                    ],
                    selected: {_filterType},
                    onSelectionChanged: (sel) {
                      setState(() => _filterType = sel.first);
                      _load();
                    },
                  ),
                ),
                const SizedBox(width: 8),
                IconButton.filledTonal(
                  onPressed: _openVoiceImportDialog,
                  icon: const Icon(Icons.mic_none, color: Colors.red),
                  tooltip: 'Voice Expense Entry',
                ),
                const SizedBox(width: 4),
                IconButton.filledTonal(
                  onPressed: _openSmsImportDialog,
                  icon: const Icon(Icons.sms_outlined),
                  tooltip: 'Parse UPI SMS',
                ),
              ],
            ),
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? Center(child: Text(_error!))
                    : _items.isEmpty
                        ? const Center(child: Text('No transactions recorded yet.'))
                        : RefreshIndicator(
                            onRefresh: _load,
                            child: ListView.separated(
                              padding: const EdgeInsets.all(16),
                              itemCount: _items.length,
                              separatorBuilder: (_, __) => const SizedBox(height: 8),
                              itemBuilder: (_, idx) {
                                final t = _items[idx] as Map<String, dynamic>;
                                final isInc = t['transaction_type'] == 'INCOME';
                                return Card(
                                  child: ListTile(
                                    leading: CircleAvatar(
                                      backgroundColor: (isInc ? const Color(0xFF10B981) : const Color(0xFFEF4444)).withOpacity(0.12),
                                      child: Icon(
                                        isInc ? Icons.arrow_downward : Icons.arrow_upward,
                                        color: isInc ? const Color(0xFF10B981) : const Color(0xFFEF4444),
                                      ),
                                    ),
                                    title: Text('${t['category']} (${t['payment_method']})', style: const TextStyle(fontWeight: FontWeight.w600)),
                                    subtitle: Text('${t['transaction_date']} • ${t['description'] ?? ''}'),
                                    trailing: Row(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        Text(
                                          '${isInc ? '+' : '-'}${formatINR(t['amount'] as num?)}',
                                          style: TextStyle(fontWeight: FontWeight.bold, color: isInc ? const Color(0xFF10B981) : const Color(0xFFEF4444)),
                                        ),
                                        IconButton(
                                          icon: const Icon(Icons.delete_outline, size: 18, color: Colors.grey),
                                          onPressed: () => _deleteItem(t['id'] as int),
                                        ),
                                      ],
                                    ),
                                  ),
                                );
                              },
                            ),
                          ),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => _openAddSheet(),
        icon: const Icon(Icons.add),
        label: const Text('Add'),
      ),
    );
  }
}
