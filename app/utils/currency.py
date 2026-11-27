from decimal import Decimal, InvalidOperation


def format_inr(value, symbol: str = '₹', include_symbol: bool = True) -> str:
    """
    Format monetary amounts using the Indian Numbering System:
    e.g. 1500 -> ₹1,500.00
         150000 -> ₹1,50,000.00
         10000000 -> ₹1,00,00,000.00
    """
    if value is None:
        value = Decimal('0.00')
    elif not isinstance(value, Decimal):
        try:
            value = Decimal(str(value))
        except (ValueError, TypeError, InvalidOperation):
            value = Decimal('0.00')

    # Handle negative amounts
    is_negative = value < 0
    abs_val = abs(value)
    
    # Quantize to 2 decimal places
    abs_val_str = f"{abs_val:.2f}"
    parts = abs_val_str.split('.')
    integer_part = parts[0]
    decimal_part = parts[1]

    # Indian formatting algorithm
    if len(integer_part) <= 3:
        formatted_int = integer_part
    else:
        # Last 3 digits
        last_three = integer_part[-3:]
        remaining = integer_part[:-3]
        # Split remaining into groups of 2 from right to left
        groups = []
        while len(remaining) > 2:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        if remaining:
            groups.insert(0, remaining)
        formatted_int = ','.join(groups) + ',' + last_three

    result = f"{formatted_int}.{decimal_part}"
    if is_negative:
        result = f"-{result}"

    if include_symbol:
        return f"{symbol}{result}"
    return result
