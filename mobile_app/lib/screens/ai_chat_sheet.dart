import 'package:flutter/material.dart';
import '../services/api_service.dart';

class AiChatSheet extends StatefulWidget {
  const AiChatSheet({super.key});

  @override
  State<AiChatSheet> createState() => _AiChatSheetState();
}

class _AiChatSheetState extends State<AiChatSheet> {
  final _ctrl = TextEditingController();
  final _scrollCtrl = ScrollController();
  bool _sending = false;
  final List<Map<String, dynamic>> _messages = [
    {
      'isUser': false,
      'text': 'Hi! Ask me about your monthly summary, Health Score, anomalies, due bills, or "Can I spend ₹3,000 on Shopping?"',
    }
  ];

  final List<String> _chips = [
    'Show my monthly summary',
    'What is my Health Score?',
    'Can I spend ₹3,000 on Shopping?',
    'Show upcoming bills',
  ];

  @override
  void dispose() {
    _ctrl.dispose();
    _scrollCtrl.dispose();
    super.dispose();
  }

  Future<void> _send(String msg) async {
    final text = msg.trim();
    if (text.isEmpty || _sending) return;
    _ctrl.clear();

    setState(() {
      _messages.add({'isUser': true, 'text': text});
      _sending = true;
    });
    _scrollBottom();

    try {
      final res = await ApiService.chatWithAi(text);
      if (mounted) {
        setState(() {
          _messages.add({'isUser': false, 'text': (res['reply'] ?? 'No response').toString()});
          _sending = false;
        });
        _scrollBottom();
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _messages.add({'isUser': false, 'text': 'Error: ${e.toString().replaceFirst('Exception: ', '')}'});
          _sending = false;
        });
        _scrollBottom();
      }
    }
  }

  void _scrollBottom() {
    Future.delayed(const Duration(milliseconds: 100), () {
      if (_scrollCtrl.hasClients) {
        _scrollCtrl.animateTo(
          _scrollCtrl.position.maxScrollExtent,
          duration: const Duration(milliseconds: 200),
          curve: Curves.easeOut,
        );
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
      child: SizedBox(
        height: MediaQuery.of(context).size.height * 0.72,
        child: Column(
          children: [
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
              decoration: const BoxDecoration(
                color: Color(0xFF0F172A),
                borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.smart_toy, color: Color(0xFF10B981)),
                  const SizedBox(width: 10),
                  const Expanded(
                    child: Text('Ask SmartSpend AI', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 16)),
                  ),
                  IconButton(
                    icon: const Icon(Icons.close, color: Colors.white),
                    onPressed: () => Navigator.pop(context),
                  ),
                ],
              ),
            ),
            SizedBox(
              height: 44,
              child: ListView.separated(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                scrollDirection: Axis.horizontal,
                itemCount: _chips.length,
                separatorBuilder: (_, __) => const SizedBox(width: 6),
                itemBuilder: (_, i) => ActionChip(
                  label: Text(_chips[i], style: const TextStyle(fontSize: 11)),
                  onPressed: () => _send(_chips[i]),
                ),
              ),
            ),
            Expanded(
              child: ListView.builder(
                controller: _scrollCtrl,
                padding: const EdgeInsets.all(12),
                itemCount: _messages.length,
                itemBuilder: (_, idx) {
                  final m = _messages[idx];
                  final isUser = m['isUser'] == true;
                  return Align(
                    alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
                    child: Container(
                      margin: const EdgeInsets.only(bottom: 8),
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
                      constraints: BoxConstraints(maxWidth: MediaQuery.of(context).size.width * 0.78),
                      decoration: BoxDecoration(
                        color: isUser ? const Color(0xFF2563EB) : Colors.white,
                        borderRadius: BorderRadius.circular(12),
                        border: isUser ? null : Border.all(color: const Color(0xFFE2E8F0)),
                      ),
                      child: Text(
                        m['text'].toString(),
                        style: TextStyle(color: isUser ? Colors.white : const Color(0xFF0F172A), fontSize: 13),
                      ),
                    ),
                  );
                },
              ),
            ),
            if (_sending) const LinearProgressIndicator(minHeight: 2),
            Padding(
              padding: const EdgeInsets.all(12),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _ctrl,
                      onSubmitted: _send,
                      decoration: const InputDecoration(
                        hintText: 'Ask about budgets, health score, spend...',
                        border: OutlineInputBorder(),
                        isDense: true,
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton.filled(
                    onPressed: () => _send(_ctrl.text),
                    icon: const Icon(Icons.send),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
