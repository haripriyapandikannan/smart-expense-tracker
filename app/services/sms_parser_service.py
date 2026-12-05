import re
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from typing import Optional

from app.models.transaction import Transaction
from app.services.ml_service import MLService
from app.utils.dates import get_kolkata_today


class SmartParserService:
    """
    Intelligent Indian Bank/UPI SMS & Receipt OCR Text Parser.
    Extracts structured transaction fields (type, amount, date, payment method,
    merchant/description) and delegates category prediction to MLService.
    """

    AMOUNT_PATTERNS = [
        r"(?:rs\.?|inr|₹)\s*([0-9]{1,3}(?:,[0-9]{2,3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)",
        r"([0-9]{1,3}(?:,[0-9]{2,3})*(?:\.[0-9]{1,2})?)\s*(?:rs\.?|inr|rupees)",
    ]

    DATE_PATTERNS = [
        (r"\b(\d{4}-\d{2}-\d{2})\b", "%Y-%m-%d"),
        (r"\b(\d{2}/\d{2}/\d{4})\b", "%d/%m/%Y"),
        (r"\b(\d{2}-\d{2}-\d{4})\b", "%d-%m-%Y"),
        (r"\b(\d{2}/\d{2}/\d{2})\b", "%d/%m/%y"),
        (r"\b(\d{2}-\d{2}-\d{2})\b", "%d-%m-%y"),
        (r"\b(\d{1,2}[-\s](?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[-\s]\d{2,4})\b", None),
    ]

    CREDIT_KEYWORDS = ("credited", "received", "deposited", "refund", "cashback", "salary")
    DEBIT_KEYWORDS = ("debited", "paid", "spent", "sent", "withdrawn", "purchase", "charged", "deducted", "txn")

    @staticmethod
    def _parse_amount_str(raw: str) -> Optional[Decimal]:
        try:
            cleaned = raw.replace(",", "").strip()
            val = Decimal(cleaned)
            if val > Decimal("0.00") and val <= Decimal("10000000.00"):
                return val.quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError):
            return None
        return None

    @classmethod
    def _extract_amount(cls, text: str) -> Optional[Decimal]:
        for pattern in cls.AMOUNT_PATTERNS:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                val = cls._parse_amount_str(match.group(1))
                if val:
                    return val
        return None

    @classmethod
    def _extract_date(cls, text: str) -> date:
        for pattern, fmt in cls.DATE_PATTERNS:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if not match:
                continue
            raw_date = match.group(1).strip()
            if fmt:
                try:
                    return datetime.strptime(raw_date, fmt).date()
                except ValueError:
                    continue
            else:
                norm = re.sub(r"\s+", "-", raw_date)
                for m_fmt in ("%d-%b-%Y", "%d-%b-%y", "%d-%B-%Y", "%d-%B-%y"):
                    try:
                        return datetime.strptime(norm, m_fmt).date()
                    except ValueError:
                        continue
        return get_kolkata_today()

    @staticmethod
    def _extract_payment_method(text: str) -> str:
        lower = text.lower()
        if any(k in lower for k in ("upi", "gpay", "google pay", "phonepe", "paytm", "bhim", "vpa", "@ok", "@ybl")):
            return "UPI"
        if "credit card" in lower or "cc " in lower or "credit a/c" in lower:
            return "Credit Card"
        if "debit card" in lower or "atm" in lower or "pos" in lower:
            return "Debit Card"
        if any(k in lower for k in ("neft", "imps", "rtgs", "netbanking", "bank transfer")):
            return "Bank Transfer"
        if "cash" in lower:
            return "Cash"
        return "UPI"

    @classmethod
    def _extract_transaction_type(cls, text: str) -> str:
        lower = text.lower()
        debit_hits = sum(1 for kw in cls.DEBIT_KEYWORDS if kw in lower)
        credit_hits = sum(1 for kw in cls.CREDIT_KEYWORDS if kw in lower)
        if credit_hits > debit_hits:
            return Transaction.TYPE_INCOME
        return Transaction.TYPE_EXPENSE

    @staticmethod
    def _extract_merchant(text: str) -> str:
        # Try explicit merchant cues in Indian bank/UPI SMS alerts
        patterns = [
            r"(?:to|at|towards|for|merchant|vpa)\s+([A-Za-z0-9&\.\-\s]{2,40}?)(?:\s+(?:on|via|ref|upi|avl|bal|dt)\b|[.,;\n]|$)",
            r"info[:\-]\s*([A-Za-z0-9&\.\-\s]{2,40}?)(?:[.,;\n]|$)",
        ]
        for pat in patterns:
            match = re.search(pat, text, flags=re.IGNORECASE)
            if match:
                candidate = re.sub(r"\s+", " ", match.group(1)).strip(" .-:")
                # Reject pure digits or masked card strings
                if candidate and not re.fullmatch(r"[0-9xX*]+", candidate):
                    return candidate[:120]

        # Fallback to cleaned snippet of original text
        snippet = re.sub(r"\s+", " ", text).strip()
        return snippet[:120]

    @classmethod
    def parse_sms_text(cls, sms_text: str, user_id: Optional[int] = None) -> dict:
        """
        Parse bank/UPI SMS alert text into structured transaction fields
        plus ML-predicted category.
        """
        raw = (sms_text or "").strip()
        if not raw or len(raw) < 4:
            raise ValueError("Please paste an SMS or transaction message to parse.")

        amount = cls._extract_amount(raw)
        if amount is None:
            raise ValueError("Could not detect a valid ₹/Rs./INR amount in the text. Please check or enter manually.")

        t_type = cls._extract_transaction_type(raw)
        t_date = cls._extract_date(raw)
        payment_method = cls._extract_payment_method(raw)
        merchant = cls._extract_merchant(raw)

        # Combine merchant & cleaned SMS text for richer ML classification signal
        ml_input = f"{merchant} {raw}"
        ml_result = MLService.predict_category(ml_input, transaction_type=t_type, user_id=user_id)

        return {
            "source": "SMS_PARSER",
            "transaction_type": t_type,
            "amount": float(amount),
            "transaction_date": t_date.isoformat(),
            "payment_method": payment_method,
            "description": merchant,
            "category": ml_result["predicted_category"],
            "confidence": ml_result["confidence"],
            "top_predictions": ml_result["top_predictions"]
        }

    @classmethod
    def parse_receipt_text(cls, ocr_text: str, user_id: Optional[int] = None) -> dict:
        """
        Parse raw OCR text extracted from a bill/receipt image into structured
        transaction fields with ML category prediction.
        """
        raw = (ocr_text or "").strip()
        if not raw or len(raw) < 3:
            raise ValueError("No readable text was found on the receipt.")

        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]

        # 1. Extract Total Amount — prioritize lines explicitly labeled as Total/Grand Total/Net Payable
        amount = None
        total_line_regex = re.compile(
            r"(grand\s*total|net\s*(?:amount|payable)|total\s*(?:amount|due|payable)?|amount\s*paid|bill\s*amount)\s*[:\-]?\s*(?:rs\.?|inr|₹)?\s*([0-9]{1,3}(?:,[0-9]{2,3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)",
            flags=re.IGNORECASE
        )
        for ln in reversed(lines):
            match = total_line_regex.search(ln)
            if match:
                val = cls._parse_amount_str(match.group(2))
                if val:
                    amount = val
                    break

        # Secondary check: currency symbol amounts anywhere, take the highest plausible amount
        if amount is None:
            candidates = []
            for pat in cls.AMOUNT_PATTERNS:
                for m in re.finditer(pat, raw, flags=re.IGNORECASE):
                    val = cls._parse_amount_str(m.group(1))
                    if val and val <= Decimal("500000.00"):
                        candidates.append(val)
            if candidates:
                amount = max(candidates)

        # Last fallback: decimal numbers like 450.00 on receipt lines (avoid long invoice/phone ints)
        if amount is None:
            dec_candidates = []
            for m in re.finditer(r"\b([0-9]{1,5}\.[0-9]{2})\b", raw):
                val = cls._parse_amount_str(m.group(1))
                if val:
                    dec_candidates.append(val)
            if dec_candidates:
                amount = max(dec_candidates)

        if amount is None:
            raise ValueError("Could not detect total bill amount from receipt text. Please enter the amount manually.")

        # 2. Extract Date
        t_date = cls._extract_date(raw)

        # 3. Extract Merchant (usually first meaningful non-numeric header line)
        merchant = "Scanned Receipt Expense"
        skip_words = ("tax invoice", "receipt", "bill", "gstin", "invoice", "cash memo", "welcome", "date", "tel", "phone")
        for ln in lines[:6]:
            clean_ln = re.sub(r"[^A-Za-z0-9\s&'\-]", " ", ln).strip()
            if len(clean_ln) >= 3 and re.search(r"[A-Za-z]{3,}", clean_ln):
                if not any(sw in clean_ln.lower() for sw in skip_words):
                    merchant = clean_ln[:100]
                    break

        # 4. Predict Category via ML
        ml_input = f"{merchant} {' '.join(lines[:12])}"
        ml_result = MLService.predict_category(ml_input, transaction_type=Transaction.TYPE_EXPENSE, user_id=user_id)

        payment_method = cls._extract_payment_method(raw)

        return {
            "source": "RECEIPT_OCR",
            "transaction_type": Transaction.TYPE_EXPENSE,
            "amount": float(amount),
            "transaction_date": t_date.isoformat(),
            "payment_method": payment_method,
            "description": f"{merchant} (Receipt Scan)" if "receipt" not in merchant.lower() else merchant,
            "category": ml_result["predicted_category"],
            "confidence": ml_result["confidence"],
            "top_predictions": ml_result["top_predictions"]
        }

    @classmethod
    def parse_voice_text(cls, voice_text: str, user_id: Optional[int] = None) -> dict:
        """
        Parse natural spoken transcript (e.g. 'Spent 250 rupees on Swiggy for dinner'
        or 'Received 15000 freelance payment') into structured transaction fields.
        """
        raw = (voice_text or "").strip()
        if not raw or len(raw) < 3:
            raise ValueError("No spoken text received. Please speak or type a phrase like 'Spent 250 on Swiggy'.")

        # Support bare spoken numbers without 'Rs.' (e.g., 'Paid 180 for Uber auto')
        amount = cls._extract_amount(raw)
        if amount is None:
            num_match = re.search(r"\b([0-9]{1,6}(?:\.[0-9]{1,2})?)\b", raw)
            if num_match:
                amount = cls._parse_amount_str(num_match.group(1))

        if amount is None:
            raise ValueError("Could not hear a valid amount. Try saying 'Spent 250 rupees on Swiggy'.")

        t_type = cls._extract_transaction_type(raw)
        t_date = cls._extract_date(raw)
        payment_method = cls._extract_payment_method(raw)
        if "upi" not in raw.lower() and "card" not in raw.lower() and "cash" not in raw.lower() and "bank" not in raw.lower():
            payment_method = "UPI"

        # Clean spoken filler words for crisp transaction description
        cleaned_desc = re.sub(
            r"\b(i|spent|paid|bought|for|rupees|rs|inr|on|via|the|a|an|received|got)\b",
            " ",
            raw,
            flags=re.IGNORECASE
        )
        cleaned_desc = re.sub(r"\b[0-9]+(?:\.[0-9]{1,2})?\b", " ", cleaned_desc)
        cleaned_desc = re.sub(r"\s+", " ", cleaned_desc).strip(" .,-")
        description = cleaned_desc.title()[:120] if cleaned_desc else raw[:120]

        ml_result = MLService.predict_category(raw, transaction_type=t_type, user_id=user_id)

        return {
            "source": "VOICE_INPUT",
            "transaction_type": t_type,
            "amount": float(amount),
            "transaction_date": t_date.isoformat(),
            "payment_method": payment_method,
            "description": description,
            "category": ml_result["predicted_category"],
            "confidence": ml_result["confidence"],
            "top_predictions": ml_result["top_predictions"]
        }
