String formatINR(num? value, {bool includeSymbol = true}) {
  if (value == null) return includeSymbol ? '₹0.00' : '0.00';
  final double d = value.toDouble();
  final bool isNegative = d < 0;
  final String fixed = d.abs().toStringAsFixed(2);
  final parts = fixed.split('.');
  String intPart = parts[0];
  final String decPart = parts[1];

  if (intPart.length > 3) {
    final String lastThree = intPart.substring(intPart.length - 3);
    String rest = intPart.substring(0, intPart.length - 3);
    final List<String> groups = [];
    while (rest.length > 2) {
      groups.insert(0, rest.substring(rest.length - 2));
      rest = rest.substring(0, rest.length - 2);
    }
    if (rest.isNotEmpty) {
      groups.insert(0, rest);
    }
    intPart = '${groups.join(',')},$lastThree';
  }

  final String formatted = '${isNegative ? '-' : ''}$intPart.$decPart';
  return includeSymbol ? '₹$formatted' : formatted;
}

const List<String> monthNames = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December'
];
