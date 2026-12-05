import 'package:flutter_test/flutter_test.dart';
import 'package:smart_spend_app/utils/formatters.dart';

void main() {
  test('Indian Rupee formatting works for thousands and lakhs', () {
    expect(formatINR(500), '₹500.00');
    expect(formatINR(150000), '₹1,50,000.00');
  });
}
