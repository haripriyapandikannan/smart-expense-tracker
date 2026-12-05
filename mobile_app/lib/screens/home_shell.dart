import 'package:flutter/material.dart';
import '../services/api_service.dart';
import 'dashboard_screen.dart';
import 'transactions_screen.dart';
import 'budgets_alerts_screen.dart';
import 'analytics_recurring_screen.dart';
import 'login_screen.dart';
import 'ai_chat_sheet.dart';

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _index = 0;
  int _refreshTick = 0;

  void _triggerRefresh() {
    setState(() => _refreshTick++);
  }

  Future<void> _logout() async {
    await ApiService.clearSession();
    if (!mounted) return;
    Navigator.of(context).pushReplacement(
      MaterialPageRoute(builder: (_) => const LoginScreen()),
    );
  }

  @override
  Widget build(BuildContext context) {
    final pages = [
      DashboardScreen(key: ValueKey('dash-$_refreshTick'), onNavigateTab: (i) => setState(() => _index = i)),
      TransactionsScreen(key: ValueKey('tx-$_refreshTick'), onDataChanged: _triggerRefresh),
      BudgetsAlertsScreen(key: ValueKey('ba-$_refreshTick'), onDataChanged: _triggerRefresh),
      AnalyticsRecurringScreen(key: ValueKey('ar-$_refreshTick'), onDataChanged: _triggerRefresh),
    ];

    const titles = [
      'SmartSpend Dashboard',
      'Transactions & AI Import',
      'Budgets & Alerts',
      'AI Insights & Bills',
    ];

    return Scaffold(
      appBar: AppBar(
        title: Text(titles[_index], style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 18)),
        actions: [
          IconButton(
            onPressed: () {
              showModalBottomSheet(
                context: context,
                isScrollControlled: true,
                shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(20))),
                builder: (_) => const AiChatSheet(),
              );
            },
            icon: const Icon(Icons.smart_toy_outlined),
            tooltip: 'Ask SmartSpend AI',
          ),
          IconButton(
            onPressed: _triggerRefresh,
            icon: const Icon(Icons.refresh),
            tooltip: 'Sync with Cloud',
          ),
          IconButton(
            onPressed: _logout,
            icon: const Icon(Icons.logout),
            tooltip: 'Sign Out',
          ),
        ],
      ),
      body: IndexedStack(
        index: _index,
        children: pages,
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.dashboard_outlined), selectedIcon: Icon(Icons.dashboard), label: 'Home'),
          NavigationDestination(icon: Icon(Icons.swap_horiz), selectedIcon: Icon(Icons.swap_horizontal_circle), label: 'Ledger'),
          NavigationDestination(icon: Icon(Icons.pie_chart_outline), selectedIcon: Icon(Icons.pie_chart), label: 'Budgets'),
          NavigationDestination(icon: Icon(Icons.auto_graph), selectedIcon: Icon(Icons.insights), label: 'AI & Bills'),
        ],
      ),
    );
  }
}
