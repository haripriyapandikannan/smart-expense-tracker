import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class ApiService {
  static const String defaultBaseUrl = 'https://smart-expense-tracker-loxf.onrender.com/api/v1';
  static const String _tokenKey = 'smartspend_auth_token';
  static const String _userKey = 'smartspend_user_json';
  static const String _baseUrlKey = 'smartspend_base_url';

  static Future<String> getBaseUrl() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_baseUrlKey) ?? defaultBaseUrl;
  }

  static Future<void> setBaseUrl(String url) async {
    final prefs = await SharedPreferences.getInstance();
    final cleaned = url.trim().replaceAll(RegExp(r'/+$'), '');
    await prefs.setString(_baseUrlKey, cleaned.isEmpty ? defaultBaseUrl : cleaned);
  }

  static Future<String?> getToken() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_tokenKey);
  }

  static Future<Map<String, dynamic>?> getSavedUser() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_userKey);
    if (raw == null || raw.isEmpty) return null;
    return jsonDecode(raw) as Map<String, dynamic>;
  }

  static Future<void> saveSession(String token, Map<String, dynamic> user) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_tokenKey, token);
    await prefs.setString(_userKey, jsonEncode(user));
  }

  static Future<void> clearSession() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
    await prefs.remove(_userKey);
  }

  static Future<Map<String, String>> _headers({bool withAuth = true}) async {
    final headers = <String, String>{
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    };
    if (withAuth) {
      final token = await getToken();
      if (token != null && token.isNotEmpty) {
        headers['Authorization'] = 'Bearer $token';
      }
    }
    return headers;
  }

  static Future<Map<String, dynamic>> _handleResponse(http.Response res) async {
    final Map<String, dynamic> body =
        res.body.isNotEmpty ? (jsonDecode(res.body) as Map<String, dynamic>) : {};
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return body;
    }
    throw Exception(body['error'] ?? 'Request failed (HTTP ${res.statusCode})');
  }

  static Future<Map<String, dynamic>> login(String email, String password) async {
    final base = await getBaseUrl();
    final res = await http
        .post(
          Uri.parse('$base/auth/login'),
          headers: await _headers(withAuth: false),
          body: jsonEncode({'email': email.trim(), 'password': password}),
        )
        .timeout(const Duration(seconds: 30));
    final data = await _handleResponse(res);
    await saveSession(data['token'] as String, data['user'] as Map<String, dynamic>);
    return data;
  }

  static Future<Map<String, dynamic>> register(String name, String email, String password) async {
    final base = await getBaseUrl();
    final res = await http
        .post(
          Uri.parse('$base/auth/register'),
          headers: await _headers(withAuth: false),
          body: jsonEncode({
            'name': name.trim(),
            'email': email.trim(),
            'password': password,
          }),
        )
        .timeout(const Duration(seconds: 30));
    final data = await _handleResponse(res);
    await saveSession(data['token'] as String, data['user'] as Map<String, dynamic>);
    return data;
  }

  static Future<Map<String, dynamic>> getDashboard(int month, int year) async {
    final base = await getBaseUrl();
    final res = await http
        .get(Uri.parse('$base/dashboard?month=$month&year=$year'), headers: await _headers())
        .timeout(const Duration(seconds: 30));
    return _handleResponse(res);
  }

  static Future<Map<String, dynamic>> getTransactions({String? type, String? query}) async {
    final base = await getBaseUrl();
    final params = <String, String>{'per_page': '50'};
    if (type != null && type.isNotEmpty) params['type'] = type;
    if (query != null && query.isNotEmpty) params['q'] = query;
    final uri = Uri.parse('$base/transactions').replace(queryParameters: params);
    final res = await http.get(uri, headers: await _headers()).timeout(const Duration(seconds: 30));
    return _handleResponse(res);
  }

  static Future<Map<String, dynamic>> createTransaction(Map<String, dynamic> payload) async {
    final base = await getBaseUrl();
    final res = await http
        .post(
          Uri.parse('$base/transactions'),
          headers: await _headers(),
          body: jsonEncode(payload),
        )
        .timeout(const Duration(seconds: 30));
    return _handleResponse(res);
  }

  static Future<void> deleteTransaction(int id) async {
    final base = await getBaseUrl();
    final res = await http
        .delete(Uri.parse('$base/transactions/$id'), headers: await _headers())
        .timeout(const Duration(seconds: 30));
    await _handleResponse(res);
  }

  static Future<Map<String, dynamic>> predictCategory(String description, String transactionType) async {
    final base = await getBaseUrl();
    final res = await http
        .post(
          Uri.parse('$base/ml/predict-category'),
          headers: await _headers(),
          body: jsonEncode({
            'description': description,
            'transaction_type': transactionType,
          }),
        )
        .timeout(const Duration(seconds: 20));
    return _handleResponse(res);
  }

  static Future<Map<String, dynamic>> parseSms(String smsText) async {
    final base = await getBaseUrl();
    final res = await http
        .post(
          Uri.parse('$base/ml/parse-sms'),
          headers: await _headers(),
          body: jsonEncode({'sms_text': smsText}),
        )
        .timeout(const Duration(seconds: 20));
    return _handleResponse(res);
  }

  static Future<Map<String, dynamic>> parseVoice(String voiceText) async {
    final base = await getBaseUrl();
    final res = await http
        .post(
          Uri.parse('$base/ml/parse-voice'),
          headers: await _headers(),
          body: jsonEncode({'voice_text': voiceText}),
        )
        .timeout(const Duration(seconds: 20));
    return _handleResponse(res);
  }

  static Future<Map<String, dynamic>> chatWithAi(String message) async {
    final base = await getBaseUrl();
    final res = await http
        .post(
          Uri.parse('$base/chat'),
          headers: await _headers(),
          body: jsonEncode({'message': message}),
        )
        .timeout(const Duration(seconds: 25));
    return _handleResponse(res);
  }

  static Future<Map<String, dynamic>> getBudgets(int month, int year) async {
    final base = await getBaseUrl();
    final res = await http
        .get(Uri.parse('$base/budgets?month=$month&year=$year'), headers: await _headers())
        .timeout(const Duration(seconds: 30));
    return _handleResponse(res);
  }

  static Future<Map<String, dynamic>> setBudget(
      String category, double limit, int month, int year) async {
    final base = await getBaseUrl();
    final res = await http
        .post(
          Uri.parse('$base/budgets'),
          headers: await _headers(),
          body: jsonEncode({
            'category': category,
            'amount_limit': limit,
            'month': month,
            'year': year,
          }),
        )
        .timeout(const Duration(seconds: 30));
    return _handleResponse(res);
  }

  static Future<Map<String, dynamic>> getAlerts() async {
    final base = await getBaseUrl();
    final res = await http
        .get(Uri.parse('$base/alerts'), headers: await _headers())
        .timeout(const Duration(seconds: 30));
    return _handleResponse(res);
  }

  static Future<void> markAlertRead(int alertId) async {
    final base = await getBaseUrl();
    final res = await http
        .post(Uri.parse('$base/alerts/$alertId/read'), headers: await _headers())
        .timeout(const Duration(seconds: 20));
    await _handleResponse(res);
  }

  static Future<void> markAllAlertsRead() async {
    final base = await getBaseUrl();
    final res = await http
        .post(Uri.parse('$base/alerts/mark-all-read'), headers: await _headers())
        .timeout(const Duration(seconds: 20));
    await _handleResponse(res);
  }

  static Future<Map<String, dynamic>> getAnalytics(int month, int year) async {
    final base = await getBaseUrl();
    final res = await http
        .get(Uri.parse('$base/analytics?month=$month&year=$year'), headers: await _headers())
        .timeout(const Duration(seconds: 30));
    return _handleResponse(res);
  }

  static Future<Map<String, dynamic>> getRecurring() async {
    final base = await getBaseUrl();
    final res = await http
        .get(Uri.parse('$base/recurring'), headers: await _headers())
        .timeout(const Duration(seconds: 30));
    return _handleResponse(res);
  }

  static Future<Map<String, dynamic>> createRecurring(Map<String, dynamic> payload) async {
    final base = await getBaseUrl();
    final res = await http
        .post(
          Uri.parse('$base/recurring'),
          headers: await _headers(),
          body: jsonEncode(payload),
        )
        .timeout(const Duration(seconds: 30));
    return _handleResponse(res);
  }

  static Future<Map<String, dynamic>> logRecurringNow(int recId) async {
    final base = await getBaseUrl();
    final res = await http
        .post(Uri.parse('$base/recurring/$recId/log'), headers: await _headers())
        .timeout(const Duration(seconds: 30));
    return _handleResponse(res);
  }

  static Future<void> deleteRecurring(int recId) async {
    final base = await getBaseUrl();
    final res = await http
        .delete(Uri.parse('$base/recurring/$recId'), headers: await _headers())
        .timeout(const Duration(seconds: 30));
    await _handleResponse(res);
  }
}
