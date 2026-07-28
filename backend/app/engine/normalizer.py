import re
import math
import unicodedata
from datetime import datetime
from typing import Optional, List, Dict, Any

class DataNormalizer:
    @staticmethod
    def _is_na(val: Any) -> bool:
        if val is None:
            return True
        if isinstance(val, float) and math.isnan(val):
            return True
        if str(val).strip().lower() in ("", "nan", "none", "null"):
            return True
        return False

    @staticmethod
    def clean_amount(val: Any) -> float:
        """
        Clean amount strings or numbers to float.
        Example: "500,000 đ" -> 500000.0, "1.250.000" -> 1250000.0
        """
        if DataNormalizer._is_na(val):
            return 0.0
        if isinstance(val, (int, float)):
            return float(val)
        
        val_str = str(val).strip()
        # Remove currency symbols and letters
        val_str = re.sub(r'[^\d.,-]', '', val_str)
        
        # Handle Vietnamese formatting where '.' or ',' might be thousand separators
        if '.' in val_str and ',' in val_str:
            # e.g., "1.500,00"
            val_str = val_str.replace('.', '').replace(',', '.')
        elif '.' in val_str:
            # Check if dot is thousand separator (e.g. 500.000) vs decimal (500.5)
            parts = val_str.split('.')
            if len(parts[-1]) == 3 and len(parts) > 1:
                val_str = val_str.replace('.', '')
        elif ',' in val_str:
            parts = val_str.split(',')
            if len(parts[-1]) == 3 and len(parts) > 1:
                val_str = val_str.replace(',', '')
            else:
                val_str = val_str.replace(',', '.')

        try:
            return float(val_str)
        except ValueError:
            return 0.0

    @staticmethod
    def normalize_phone(phone_str: Any) -> Optional[str]:
        """
        Normalize Vietnamese phone numbers to 10 digits starting with '0'.
        Example: "+84 912 345 678" -> "0912345678"
        """
        if DataNormalizer._is_na(phone_str):
            return None
        digits = re.sub(r'\D', '', str(phone_str))
        if digits.startswith('84') and len(digits) == 11:
            digits = '0' + digits[2:]
        if len(digits) == 10 and digits.startswith('0'):
            return digits
        return digits if len(digits) >= 9 else None

    @staticmethod
    def extract_phone(text: Any) -> Optional[str]:
        """Find a Vietnamese phone number inside free-form text."""
        if DataNormalizer._is_na(text):
            return None
        candidates = re.findall(r'(?:\+?84|0)(?:[\s.\-]?\d){9}', str(text))
        for candidate in candidates:
            normalized = DataNormalizer.normalize_phone(candidate)
            if normalized and len(normalized) == 10:
                return normalized
        return None

    @staticmethod
    def normalize_text(text: Any) -> str:
        """Normalize Vietnamese text for accent-insensitive matching."""
        if DataNormalizer._is_na(text):
            return ""
        source = str(text).replace("Đ", "D").replace("đ", "d")
        normalized = unicodedata.normalize("NFD", source)
        without_marks = "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
        return re.sub(r"[^A-Z0-9]+", " ", without_marks.upper()).strip()

    @staticmethod
    def extract_order_codes(text: Any) -> List[str]:
        """
        Extract potential order codes from bank transaction descriptions.
        Matches patterns like: DH1002, HD8839, ORD-1234, #5092, or 5-6 digit numbers.
        """
        if DataNormalizer._is_na(text):
            return []
        text_upper = str(text).upper()
        
        # Regex patterns for order codes in Vietnam context
        patterns = [
            r'\b(?:DH|HD|ORD|DON|ORDER)[\s\-_:]*([A-Z0-9]{3,12})\b',
            r'#([A-Z0-9]{4,10})\b',
            r'\b([A-Z]{2,4}\d{3,8})\b',
            r'\b(\d{5,8})\b'
        ]
        
        found_codes = set()
        for pat in patterns:
            matches = re.findall(pat, text_upper)
            for m in matches:
                code = m if isinstance(m, str) else m[0]
                if len(code) >= 3:
                    found_codes.add(code)
        
        return list(found_codes)

    @staticmethod
    def parse_datetime(date_val: Any) -> Optional[datetime]:
        """
        Flexible datetime parser for varied Vietnamese bank statement & Excel formats.
        """
        if DataNormalizer._is_na(date_val):
            return None
        if isinstance(date_val, datetime):
            return date_val
            
        date_str = str(date_val).strip()
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%d/%m/%Y %H:%M:%S",
            "%d/%m/%Y %H:%M",
            "%d/%m/%Y",
            "%Y-%m-%d",
            "%d-%m-%Y %H:%M:%S",
            "%d-%m-%Y"
        ]
        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        return None
