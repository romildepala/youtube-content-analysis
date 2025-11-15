import requests
import json
import argparse
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

class ViewStatsAPI:
    """
    Python wrapper for the ViewStats API
    ViewStats is a platform for tracking and analyzing YouTube channel statistics
    """
    
    def __init__(self, api_token):
        """Initialize the API wrapper with an API token"""
        self.api_token = api_token
        # Update to match the URL in the PHP implementation
        self.base_url = "https://api.viewstats.com"
        
    def get(self, endpoint, params=None):
        """Make a GET request to the API"""
        url = f"{self.base_url}{endpoint}"
        headers = {
            'Authorization': f"Bearer {self.api_token}",
            'Accept': "application/json",
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36',
            'sec-ch-ua': '"Chromium";v="128", "Not;A=Brand";v="24", "Google Chrome";v="128"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"macOS"',
            'Referer': 'https://www.viewstats.com/'
        }
        
        print(f"Making GET request to: {url}")
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code != 200:
            raise Exception(f"API Error: {response.status_code} - {response.text}")
            
        # Handle potential encrypted response
        try:
            data = response.json()
            # Check if response is encrypted
            if isinstance(data, dict) and 'encrypted' in data and data['encrypted']:
                return self._decrypt_response(data)
            return data
        except json.JSONDecodeError:
            # May be encrypted binary data
            return self._decrypt_response(response.content)
    
    def post(self, endpoint, data=None):
        """Make a POST request to the API"""
        url = f"{self.base_url}{endpoint}"
        headers = {
            'Authorization': f"Bearer {self.api_token}",
            'Accept': "application/json",
            'Content-Type': "application/json",
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36',
            'sec-ch-ua': '"Chromium";v="128", "Not;A=Brand";v="24", "Google Chrome";v="128"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"macOS"',
            'Referer': 'https://www.viewstats.com/'
        }
        
        print(f"Making POST request to: {url}")
        response = requests.post(url, headers=headers, json=data)
        
        if response.status_code != 200:
            raise Exception(f"API Error: {response.status_code} - {response.text}")
            
        # Handle potential encrypted response
        try:
            resp_data = response.json()
            # Check if response is encrypted
            if isinstance(resp_data, dict) and 'encrypted' in resp_data and resp_data['encrypted']:
                return self._decrypt_response(resp_data)
            return resp_data
        except json.JSONDecodeError:
            # May be encrypted binary data
            return self._decrypt_response(response.content)
    
    def _decrypt_response(self, response_data):
        """Decrypt an encrypted API response"""
        try:
            # Implementation based on the PHP code
            n = "Wzk3LCAxMDksIC0xMDAsIC05MCwgMTIyLCAtMTI0LCAxMSwgLTY5LCAtNDIsIDExNSwgLTU4LCAtNjcsIDQzLCAtNzUsIDMxLCA3NF0="
            r = "Wy0zLCAtMTEyLCAxNSwgLTEyNCwgLTcxLCAzMywgLTg0LCAxMDksIDU3LCAtMTI3LCAxMDcsIC00NiwgMTIyLCA0OCwgODIsIC0xMjYsIDQ3LCA3NiwgLTEyNywgNjUsIDc1LCAxMTMsIC0xMjEsIDg5LCAtNzEsIDUwLCAtODMsIDg2LCA5MiwgLTQ2LCA0OSwgNTZd"

            key_array = json.loads(base64.b64decode(r))
            iv_array = json.loads(base64.b64decode(n))
            
            # Convert arrays to bytes
            key = bytes(key_array)
            iv = bytes(iv_array)
            
            if isinstance(response_data, dict):
                # Handle JSON-encoded encrypted data
                # This would need specific implementation based on the format
                return {"error": "JSON encrypted data decryption not implemented"}
            else:
                # Handle binary encrypted data
                ciphertext = response_data[:-16]
                tag = response_data[-16:]
                
                # Create an AES-GCM cipher
                aesgcm = AESGCM(key)
                
                # Decrypt the data
                decrypted = aesgcm.decrypt(iv, ciphertext + tag, None)
                
                # Parse JSON from decrypted data
                return json.loads(decrypted)
        except Exception as e:
            return {"decryption_error": str(e), "note": "Implement actual decryption based on ViewStats documentation"}

def main():
    parser = argparse.ArgumentParser(description='Access the ViewStats API')
    parser.add_argument('--token', required=True, help='Your ViewStats API token')
    parser.add_argument('--endpoint', required=True, help='API endpoint to access')
    parser.add_argument('--method', choices=['get', 'post'], default='get', help='HTTP method')
    parser.add_argument('--params', help='JSON string of parameters (for GET) or data (for POST)')
    parser.add_argument('--output', help='Output file path (optional)')
    parser.add_argument('--base-url', default=None, help='Override base URL (optional)')
    
    args = parser.parse_args()
    
    api = ViewStatsAPI(args.token)
    
    if args.base_url:
        api.base_url = args.base_url
    
    params = {}
    if args.params:
        try:
            params = json.loads(args.params)
        except json.JSONDecodeError:
            print("Error: Invalid JSON in params")
            return
    
    try:
        if args.method == 'get':
            result = api.get(args.endpoint, params)
        else:
            result = api.post(args.endpoint, params)
        
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2)
            print(f"Results saved to {args.output}")
        else:
            print(json.dumps(result, indent=2))
    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == "__main__":
    main() 