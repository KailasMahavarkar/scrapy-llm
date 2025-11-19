"""
Base62 encoding utilities for safely encoding scraped data.
Handles weird characters from websites without data corruption.
"""
import base64
import json
from typing import Any, Dict, List


class Base62Encoder:
    """Base62 encoder for scraped data."""

    # Base62 alphabet (0-9, A-Z, a-z)
    ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    BASE = len(ALPHABET)

    @classmethod
    def encode_data(cls, data: Any) -> str:
        """
        Encode data to base62 string.

        Args:
            data: Any JSON-serializable data (dict, list, str, etc.)

        Returns:
            Base62 encoded string
        """
        # First convert to JSON string
        json_str = json.dumps(data, ensure_ascii=False)

        # Then encode to bytes
        data_bytes = json_str.encode('utf-8')

        # Convert bytes to base64 first (easier to work with)
        b64_bytes = base64.b64encode(data_bytes)

        # Convert base64 bytes to integer
        num = int.from_bytes(b64_bytes, byteorder='big')

        # Convert integer to base62
        if num == 0:
            return cls.ALPHABET[0]

        result = []
        while num > 0:
            result.append(cls.ALPHABET[num % cls.BASE])
            num //= cls.BASE

        return ''.join(reversed(result))

    @classmethod
    def decode_data(cls, encoded: str) -> Any:
        """
        Decode base62 string back to original data.

        Args:
            encoded: Base62 encoded string

        Returns:
            Original data (decoded from JSON)
        """
        # Convert base62 to integer
        num = 0
        for char in encoded:
            num = num * cls.BASE + cls.ALPHABET.index(char)

        # Convert integer to bytes
        if num == 0:
            b64_bytes = b'\x00'
        else:
            # Calculate byte length needed
            byte_length = (num.bit_length() + 7) // 8
            b64_bytes = num.to_bytes(byte_length, byteorder='big')

        # Decode from base64
        data_bytes = base64.b64decode(b64_bytes)

        # Convert bytes to string
        json_str = data_bytes.decode('utf-8')

        # Parse JSON
        return json.loads(json_str)

    @classmethod
    def encode_scraped_data(cls, scraped_data: List[Dict[str, Any]]) -> str:
        """
        Encode scraped data (list of dicts) to base62.

        Args:
            scraped_data: List of scraped data dictionaries

        Returns:
            Base62 encoded string
        """
        return cls.encode_data(scraped_data)

    @classmethod
    def decode_scraped_data(cls, encoded: str) -> List[Dict[str, Any]]:
        """
        Decode base62 string back to scraped data.

        Args:
            encoded: Base62 encoded string

        Returns:
            List of scraped data dictionaries
        """
        return cls.decode_data(encoded)

    @classmethod
    def encode_each_result(cls, scraped_data: List[Dict[str, Any]]) -> List[str]:
        """
        Encode each scraped result separately to base62.

        Args:
            scraped_data: List of scraped data dictionaries

        Returns:
            List of base62 encoded strings (one per result)
        """
        return [cls.encode_data(result) for result in scraped_data]

    @classmethod
    def decode_each_result(cls, encoded_list: List[str]) -> List[Dict[str, Any]]:
        """
        Decode list of base62 strings back to scraped data.

        Args:
            encoded_list: List of base62 encoded strings

        Returns:
            List of scraped data dictionaries
        """
        return [cls.decode_data(encoded) for encoded in encoded_list]


# Convenience functions
def encode_scraped_data(scraped_data: List[Dict[str, Any]]) -> str:
    """Encode scraped data to base62 string."""
    return Base62Encoder.encode_scraped_data(scraped_data)


def decode_scraped_data(encoded: str) -> List[Dict[str, Any]]:
    """Decode base62 string to scraped data."""
    return Base62Encoder.decode_scraped_data(encoded)


def encode_each_result(scraped_data: List[Dict[str, Any]]) -> List[str]:
    """Encode each scraped result separately to base62."""
    return Base62Encoder.encode_each_result(scraped_data)


def decode_each_result(encoded_list: List[str]) -> List[Dict[str, Any]]:
    """Decode list of base62 strings to scraped data."""
    return Base62Encoder.decode_each_result(encoded_list)
