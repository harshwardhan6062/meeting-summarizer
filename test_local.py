#!/usr/bin/env python3
"""
Test script for local Granola token functionality.
Tests token reading from local Granola installation and displays token information.
"""

import json
import base64
from datetime import datetime
from src.sources.granola_token import GranolaTokenReader, get_granola_access_token


def decode_jwt_payload(token: str) -> dict:
    """Decode JWT payload to extract expiry time."""
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return {}
        
        payload = parts[1]
        payload += '=' * (4 - len(payload) % 4)
        
        decoded_bytes = base64.urlsafe_b64decode(payload)
        payload_data = json.loads(decoded_bytes.decode('utf-8'))
        return payload_data
    except Exception:
        return {}


def format_timestamp(timestamp: int) -> str:
    """Format Unix timestamp to readable datetime."""
    try:
        dt = datetime.fromtimestamp(timestamp)
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    except Exception:
        return "Unknown"


def test_token_reading():
    """Test reading tokens from local Granola installation."""
    print("🧪 Testing Granola Token Reader")
    print("=" * 50)
    
    try:
        reader = GranolaTokenReader()
        token_path = reader.get_token_file_path()
        
        if not token_path:
            print("❌ Granola token file not found!")
            print("   Make sure Granola is installed and you're logged in.")
            return
        
        print(f"📁 Token file path: {token_path}")
        
        tokens = reader.read_tokens()
        print("✅ Successfully read tokens from local file")
        
        access_token = tokens.access_token
        refresh_token = tokens.refresh_token
        
        print(f"🔑 Access token length: {len(access_token)} characters")
        print(f"🔄 Refresh token length: {len(refresh_token)} characters")
        
        print(f"🔑 Access token preview: {access_token[:20]}...{access_token[-10:]}")
        
        payload = decode_jwt_payload(access_token)
        if payload:
            print("\n📊 Token Information:")
            if 'exp' in payload:
                exp_time = format_timestamp(payload['exp'])
                print(f"   Expires: {exp_time}")
                
                exp_timestamp = payload['exp']
                current_timestamp = datetime.now().timestamp()
                if exp_timestamp > current_timestamp:
                    time_left = exp_timestamp - current_timestamp
                    hours_left = int(time_left // 3600)
                    minutes_left = int((time_left % 3600) // 60)
                    print(f"   Time remaining: {hours_left}h {minutes_left}m")
                    print("   ✅ Token is still valid")
                else:
                    print("   ⚠️  Token has expired")
            
            if 'iat' in payload:
                iat_time = format_timestamp(payload['iat'])
                print(f"   Issued at: {iat_time}")
            
            if 'sub' in payload:
                print(f"   Subject: {payload['sub']}")
        
        print("\n🧪 Testing convenience function...")
        convenience_token = get_granola_access_token()
        if convenience_token == access_token:
            print("✅ Convenience function works correctly")
        else:
            print("❌ Convenience function returned different token")
        
    except FileNotFoundError as e:
        print(f"❌ File not found: {e}")
        print("   Install Granola app and log in to generate tokens.")
    except ValueError as e:
        print(f"❌ Token error: {e}")
        print("   Try logging out and back into Granola app.")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")


if __name__ == "__main__":
    test_token_reading()