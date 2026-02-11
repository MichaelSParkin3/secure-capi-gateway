import hashlib
import re

class DataNormalizer:
    @staticmethod
    def _clean_string(value):
        """Lowercase and strip whitespace."""
        if not value:
            return None
        return str(value).strip().lower()

    @staticmethod
    def _clean_phone(phone):
        """
        Meta requires phone numbers to include country codes but NO symbols.
        Example: +1 (555) 010-9999 -> 15550109999
        """
        if not phone:
            return None
        # Remove everything that is not a number
        clean_number = re.sub(r'[^0-9]', '', str(phone))
        # Remove leading zeros if present (common in some international formats)
        return clean_number.lstrip('0')

    @staticmethod
    def hash_value(value):
        """SHA-256 Hash for Meta CAPI."""
        if not value:
            return None
        return hashlib.sha256(value.encode('utf-8')).hexdigest()

    @classmethod
    def process_user_data(cls, raw_data):
        """
        Orchestrates the cleaning and hashing.
        raw_data: dict containing 'email', 'phone', 'city', etc.
        """
        normalized = {}

        # 1. Email (Critical)
        clean_email = cls._clean_string(raw_data.get('email'))
        normalized['em'] = cls.hash_value(clean_email)

        # 2. Phone (Critical)
        clean_phone = cls._clean_phone(raw_data.get('phone'))
        normalized['ph'] = cls.hash_value(clean_phone)

        # 3. City/State (Secondary - helps with match score)
        # Meta expects lowercase, hashed city/state
        normalized['ct'] = cls.hash_value(cls._clean_string(raw_data.get('city')))
        normalized['st'] = cls.hash_value(cls._clean_string(raw_data.get('state')))

        # Remove None values to keep payload clean
        return {k: v for k, v in normalized.items() if v is not None}
