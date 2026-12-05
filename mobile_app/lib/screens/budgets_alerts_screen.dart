import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../utils/formatters.dart';

class BudgetsAlertsScreen extends StatefulWidget {
  final VoidCallback onDataChanged;
  const BudgetsAlertsScreen({super.key, required this.onDataChanged});

  @override
  State<BudgetsAlertsScreen> createState() => _BudgetsAlertsScreenState();
}

class _BudgetsAlertsScreenState extends State<BudgetsAlertsScreen> {
  bool _loading = true;
  String? _error;
  List<dynamic> _budgets = [];
  List<String> _categories = ['Food', 'Transportation', 'Shopping', 'Education', 'Bills and Utilities', 'Healthcare', 'Entertainment', 'Housing', 'Personal Care', 'Other'];
  List<dynamic> _alerts = [];
  int _unreadCount = 0;

  late int _month;
  late int _year;

  @override
  void initState() {
    super.initState();
    final now = DateTime.now();
    _month = now.month;
    _year = now.year;
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final bRes = await ApiService.getBudgets(_month, _year);
      final aRes = await ApiService.getAlerts();
      if (mounted) {
        setState(() {
          final bData = (bRes['budget_data'] ?? {}) as Map<String, dynamic>;
          _budgets = (bData['budgets'] ?? []) as List<dynamic>;
          if (bRes['categories'] != null) {
            _categories = List<String>.from(bRes['categories'] as List);
          }
          _alerts = (aRes['alerts'] ?? []) as List<dynamic>;
          _unreadCount = (aRes['unread_count'] ?? 0) as int;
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

  Future<void> _openSetBudgetDialog() async {
    String selectedCat = _categories.first;
    final limitCtrl = TextEditingController();
    bool saving = false;

    await showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDlgState) => AlertDialog(
          title: const Text('Set Category Budget'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              DropdownButtonFormField<String>(
                value: selectedCat,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Category', border: OutlineInputBorder()),
                items: _categories.map((c) => DropdownMenuItem(value: c, child: Text(c))).toList(),
                onChanged: (v) {
                  if (v != null) setDlgState(() => selectedCat = v);
                },
              ),
              const SizedBox(height: 12),
              TextField(
                controller: limitCtrl,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: const InputDecoration(labelText: 'Monthly Limit (₹)', border: OutlineInputBorder()),
              ),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
            FilledButton(
              onPressed: saving
                  ? null
                  : () async {
                      final limit = double.tryParse(limitCtrl.text.trim()) ?? 0;
                      if (limit <= 0) return;
                      setDlgState(() => saving = true);
                      try {
                        await ApiService.setBudget(selectedCat, limit, _month, _year);
                        if (ctx.mounted) Navigator.pop(ctx);
                        widget.onDataChanged();
                        await _load();
                      } catch (e) {
                        setDlgState(() => saving = false);
                        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString()), backgroundColor: Colors.red));
                      }
                    },
              child: const Text('Save'),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator());
    if (_error != null) return Center(child: Text(_error!));

    return Scaffold(
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text('Monthly Budgets (${monthNames[_month - 1]})', style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
                TextButton.icon(onPressed: _openSetBudgetDialog, icon: const Icon(Icons.add), label: const Text('Set Limit')),
              ],
            ),
            if (_budgets.isEmpty)
              const Card(child: Padding(padding: EdgeInsets.all(20), child: Text('No budgets set for this month.')))
            else
              ..._budgets.map((b) {
                final pct = ((b['percentage'] ?? 0) as num).toDouble();
                final barColor = pct >= 100
                    ? Colors.red
                    : pct >= 80
                        ? Colors.orange
                        : const Color(0xFF10B981);
                return Card(
                  margin: const EdgeInsets.only(bottom: 10),
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(b['category'].toString(), style: const TextStyle(fontWeight: FontWeight.bold)),
                            Text('${pct.toStringAsFixed(1)}%', style: TextStyle(fontWeight: FontWeight.bold, color: barColor)),
                          ],
                        ),
                        const SizedBox(height: 6),
                        LinearProgressIndicator(
                          value: (pct / 100.0).clamp(0.0, 1.0),
                          minHeight: 8,
                          borderRadius: BorderRadius.circular(4),
                          color: barColor,
                          backgroundColor: const Color(0xFFE2E8F0),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'Spent ${formatINR(b['spent'] as num?)} of ${formatINR(b['limit'] as num?)}',
                          style: const TextStyle(fontSize: 12, color: Color(0xFF64748B)),
                        ),
                      ],
                    ),
                  ),
                );
              }),
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text('Budget Alerts ($_unreadCount unread)', style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
                if (_unreadCount > 0)
                  TextButton(
                    onPressed: () async {
                      await ApiService.markAllAlertsRead();
                      await _load();
                    },
                    child: const Text('Mark All Read'),
                  ),
              ],
            ),
            if (_alerts.isEmpty)
              const Card(child: Padding(padding: EdgeInsets.all(20), child: Text('No budget alerts triggered yet.')))
            else
              ..._alerts.map((a) {
                final unread = a['status'] == 'unread';
                return Card(
                  color: unread ? const Color(0xFFFEF2F2) : Colors.white,
                  margin: const EdgeInsets.only(bottom: 8),
                  child: ListTile(
                    leading: Icon(
                      Icons.warning_amber_rounded,
                      color: a['alert_type'] == 'CRITICAL_120' ? Colors.red : Colors.orange,
                    ),
                    title: Text('${a['category']} (${a['threshold_percentage']}%)', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
                    subtitle: Text(a['message'].toString(), style: const TextStyle(fontSize: 12)),
                    trailing: unread
                        ? IconButton(
                            icon: const Icon(Icons.check_circle_outline, color: Colors.green),
                            onPressed: () async {
                              await ApiService.markAlertRead(a['id'] as int);
                              await _load();
                            },
                          )
                        : const Icon(Icons.done_all, size: 16, color: Colors.grey),
                  ),
                );
              }),
          ],
        ),
      ),
    );
  }
}
