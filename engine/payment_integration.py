"""
Payment Integration Module

Integrates payment processing (Stripe, Crypto, PayPal) into deployed products.
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Optional, Union
from enum import Enum


class PaymentProvider(Enum):
    """Supported payment providers."""
    STRIPE = "stripe"
    CRYPTO = "crypto"
    PAYPAL = "paypal"
    COINBASE = "coinbase"
    MANUAL = "manual"


class PaymentIntegrator:
    """
    Integrates payment processing into products.
    
    Supports:
    - Stripe integration (credit cards, subscriptions)
    - Crypto payments (Bitcoin, Ethereum, etc.)
    - PayPal integration
    - Manual payment tracking
    """
    
    # Provider configurations
    PROVIDER_CONFIGS = {
        'stripe': {
            'api_key_env': 'STRIPE_API_KEY',
            'webhook_secret_env': 'STRIPE_WEBHOOK_SECRET',
            'currency': 'usd',
            'fees': 0.029,  # 2.9% + $0.30 per transaction
            'features': ['credit_cards', 'subscriptions', 'invoicing', 'webhooks'],
        },
        'crypto': {
            'api_key_env': None,
            'currency': 'usd',
            'fees': 0.01,  # ~1% for crypto processing
            'features': ['bitcoin', 'ethereum', 'usdc', 'lightning'],
        },
        'paypal': {
            'api_key_env': 'PAYPAL_API_KEY',
            'client_secret_env': 'PAYPAL_CLIENT_SECRET',
            'currency': 'usd',
            'fees': 0.0349,  # 3.49% + $0.49 per transaction
            'features': ['credit_cards', 'paypal_balance', 'subscriptions'],
        },
        'coinbase': {
            'api_key_env': 'COINBASE_API_KEY',
            'api_secret_env': 'COINBASE_API_SECRET',
            'currency': 'usd',
            'fees': 0.01,  # 1% fee
            'features': ['crypto', 'fiat_onramp'],
        },
    }
    
    def __init__(self):
        pass
    
    def setup(self, config: Dict, product_name: str) -> Dict:
        """
        Set up payment integration for a product.
        
        Args:
            config: Deployment configuration
            product_name: Name of the product
            
        Returns:
            dict: Payment integration details
        """
        provider = config.get('payment_provider', PaymentProvider.STRIPE.value)
        pricing = config.get('pricing', {})
        model = pricing.get('model', 'subscription_monthly')
        
        result = {
            'success': False,
            'provider': provider,
            'product_name': product_name,
            'configuration': {},
            'webhook_url': None,
            'api_keys_needed': [],
            'error': None
        }
        
        try:
            if provider == PaymentProvider.STRIPE.value:
                result.update(self._setup_stripe(config, product_name))
            elif provider == PaymentProvider.CRYPTO.value:
                result.update(self._setup_crypto(config, product_name))
            elif provider == PaymentProvider.PAYPAL.value:
                result.update(self._setup_paypal(config, product_name))
            elif provider == PaymentProvider.COINBASE.value:
                result.update(self._setup_coinbase(config, product_name))
            else:
                result.update(self._setup_manual(config, product_name))
            
            result['success'] = True
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _setup_stripe(self, config: Dict, product_name: str) -> Dict:
        """Set up Stripe payment integration."""
        result = {
            'configuration': {
                'provider': 'stripe',
                'currency': 'usd',
                'test_mode': True,  # Always start in test mode
            },
            'api_keys_needed': ['STRIPE_API_KEY', 'STRIPE_WEBHOOK_SECRET'],
            'webhook_url': f"https://{product_name}.fly.dev/api/webhooks/stripe",
        }
        
        # Add pricing configuration
        pricing = config.get('pricing', {})
        tiers = pricing.get('tiers', {})
        
        # Map tiers to Stripe price IDs (these would be created in Stripe dashboard)
        stripe_config = result['configuration']
        stripe_config['prices'] = {}
        
        for tier_name, tier_data in tiers.items():
            price_id = f"price_{product_name}_{tier_name}"
            stripe_config['prices'][tier_name] = {
                'price_id': price_id,
                'amount': int(tier_data.get('price', 0) * 100),  # Stripe uses cents
                'interval': 'month' if pricing.get('billing_cycle') != 'yearly' else 'year',
                'currency': 'usd',
                'description': tier_data.get('description', tier_name),
            }
        
        # Generate Stripe integration code snippet
        stripe_config['integration_code'] = self._generate_stripe_code(config)
        
        return result
    
    def _setup_crypto(self, config: Dict, product_name: str) -> Dict:
        """Set up Crypto payment integration."""
        result = {
            'configuration': {
                'provider': 'crypto',
                'currencies': ['BTC', 'ETH', 'USDC', 'LTC'],
                'networks': {
                    'BTC': 'bitcoin',
                    'ETH': 'ethereum',
                    'USDC': 'ethereum',
                    'LTC': 'litecoin',
                },
                'payment_timeout': 15,  # minutes
                'confirmation_required': 3,  # blockchain confirmations
            },
            'api_keys_needed': [],  # Most crypto doesn't need API keys
            'webhook_url': None,  # Crypto payments typically don't use webhooks
        }
        
        pricing = config.get('pricing', {})
        base_price = pricing.get('base_price', 0)
        
        # Calculate crypto prices
        # Note: These are approximate conversion rates
        # In production, you'd fetch real-time rates
        result['configuration']['crypto_prices'] = {
            'BTC': base_price / 50000,  # Approximate BTC price
            'ETH': base_price / 2000,   # Approximate ETH price
            'USDC': base_price,        # USDC is 1:1 with USD
        }
        
        # Generate crypto payment code
        result['configuration']['integration_code'] = self._generate_crypto_code(config)
        
        return result
    
    def _setup_paypal(self, config: Dict, product_name: str) -> Dict:
        """Set up PayPal payment integration."""
        result = {
            'configuration': {
                'provider': 'paypal',
                'currency': 'USD',
                'environment': 'sandbox',  # Start with sandbox
            },
            'api_keys_needed': ['PAYPAL_API_KEY', 'PAYPAL_CLIENT_SECRET'],
            'webhook_url': f"https://{product_name}.fly.dev/api/webhooks/paypal",
        }
        
        pricing = config.get('pricing', {})
        tiers = pricing.get('tiers', {})
        
        # Map PayPal plans
        paypal_config = result['configuration']
        paypal_config['plans'] = {}
        
        for tier_name, tier_data in tiers.items():
            plan_id = f"P-{product_name}-{tier_name}"
            paypal_config['plans'][tier_name] = {
                'plan_id': plan_id,
                'name': tier_name.replace('_', ' ').title(),
                'description': tier_data.get('description', tier_name),
                'amount': tier_data.get('price', 0),
                'currency': 'USD',
                'frequency': 'MONTH' if pricing.get('billing_cycle') != 'yearly' else 'YEAR',
            }
        
        result['configuration']['integration_code'] = self._generate_paypal_code(config)
        
        return result
    
    def _setup_coinbase(self, config: Dict, product_name: str) -> Dict:
        """Set up Coinbase Commerce payment integration."""
        result = {
            'configuration': {
                'provider': 'coinbase',
                'currency': 'USD',
            },
            'api_keys_needed': ['COINBASE_API_KEY', 'COINBASE_API_SECRET'],
            'webhook_url': f"https://{product_name}.fly.dev/api/webhooks/coinbase",
        }
        
        result['configuration']['integration_code'] = self._generate_coinbase_code(config)
        
        return result
    
    def _setup_manual(self, config: Dict, product_name: str) -> Dict:
        """Set up manual payment tracking."""
        result = {
            'configuration': {
                'provider': 'manual',
                'currency': 'USD',
                'instructions': 'Send payment to: your-email@payment.com',
                'payment_methods': ['Bank Transfer', 'Venmo', 'Cash App'],
            },
            'api_keys_needed': [],
            'webhook_url': None,
        }
        
        pricing = config.get('pricing', {})
        tiers = pricing.get('tiers', {})
        
        # Generate payment instructions for each tier
        instructions = {}
        for tier_name, tier_data in tiers.items():
            price = tier_data.get('price', 0)
            instructions[tier_name] = f"Send ${price:.2f} to the address above with reference: {product_name}-{tier_name}"
        
        result['configuration']['instructions_by_tier'] = instructions
        
        return result
    
    def _generate_stripe_code(self, config: Dict) -> str:
        """Generate Stripe integration code snippet."""
        product_name = config.get('product_name', 'product')
        pricing = config.get('pricing', {})
        tiers = pricing.get('tiers', {})
        
        code = f"""# Stripe Integration for {product_name}
import stripe
import os

# Initialize Stripe
stripe.api_key = os.getenv('STRIPE_API_KEY')
endpoint_secret = os.getenv('STRIPE_WEBHOOK_SECRET')

# Price IDs (create these in Stripe dashboard)
PRICE_IDS = {{
"""
        
        for tier_name, tier_data in tiers.items():
            price_id = f"'price_{product_name}_{tier_name}': '{tier_name}',"
            code += f"    {price_id}\n"
        
        code += """}}

# Create a checkout session
def create_checkout_session(price_id, success_url, cancel_url):
    try:
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price': price_id,
                'quantity': 1,
            }],
            mode='subscription' if 'subscription' in stripe.api_key else 'payment',
            success_url=success_url,
            cancel_url=cancel_url,
        )
        return session.url
    except Exception as e:
        return None

# Webhook handler
def handle_stripe_webhook(payload, sig_header):
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, endpoint_secret
        )
        # Handle the event
        if event['type'] == 'checkout.session.completed':
            session = event['data']['object']
            # Activate user subscription
            print(f"Payment succeeded for: {session['customer_email']}")
        return {'status': 'success'}
    except stripe.error.SignatureVerificationError:
        return {'status': 'error', 'message': 'Invalid signature'}
    except Exception as e:
        return {'status': 'error', 'message': str(e)}
"""
        return code
    
    def _generate_crypto_code(self, config: Dict) -> str:
        """Generate crypto payment code snippet."""
        product_name = config.get('product_name', 'product')
        pricing = config.get('pricing', {})
        base_price = pricing.get('base_price', 0)
        
        code = f"""# Crypto Payment Integration for {product_name}

# Simple crypto address generator
CRYPTO_ADDRESSES = {{
    'BTC': 'your-btc-address-here',
    'ETH': 'your-eth-address-here',
    'USDC': 'your-usdc-address-here',
}}

# Current prices (update these periodically)
CRYPTO_PRICES = {{
    'BTC': {base_price / 50000:.8f},
    'ETH': {base_price / 2000:.8f},
    'USDC': {base_price:.2f},
}}

def generate_payment_request(currency='BTC'):
    '''Generate a crypto payment request'''
    amount_crypto = CRYPTO_PRICES.get(currency, 0)
    address = CRYPTO_ADDRESSES.get(currency, '')
    
    return {{
        'currency': currency,
        'amount_crypto': amount_crypto,
        'amount_usd': {base_price:.2f},
        'address': address,
        'network': 'bitcoin' if currency == 'BTC' else 'ethereum',
        'timeout_minutes': 15,
        'confirmations_required': 3,
        'payment_id': f"{product_name}-{int(time.time())}"
    }}

def verify_payment(payment_id, tx_hash, confirmations=3):
    '''Verify crypto payment (simplified)'''
    # In production, you would:
    # 1. Check the blockchain for the transaction
    # 2. Verify it has enough confirmations
    # 3. Check the amount matches
    # 4. Update user status
    return {{
        'verified': True,
        'confirmations': confirmations,
        'amount': CRYPTO_PRICES.get('BTC', 0)
    }}
"""
        return code
    
    def _generate_paypal_code(self, config: Dict) -> str:
        """Generate PayPal integration code snippet."""
        product_name = config.get('product_name', 'product')
        
        code = f"""# PayPal Integration for {product_name}
from paypalcheckouts import Orders
from paypalhttp import HttpError
import os

# Initialize PayPal
client_id = os.getenv('PAYPAL_API_KEY')
client_secret = os.getenv('PAYPAL_CLIENT_SECRET')
environment = os.getenv('PAYPAL_ENVIRONMENT', 'Sandbox')

# Set up client
from paypalcheckouts import Client
client = Client(client_id, client_secret, environment)

# Create order
def create_paypal_order(amount, currency='USD', description=''):
    request = Orders.OrderRequest()
    request.prefer('return=representation')
    
    money = Orders.Money()
    money.currency_code = currency
    money.value = str(amount)
    
    purchase_unit = Orders.PurchaseUnit()
    purchase_unit.amount = money
    purchase_unit.description = description
    
    request.purchase_units = [purchase_unit]
    
    try:
        response = client.execute(request)
        return response.result.links[1].href  # Approval URL
    except HttpError as e:
        return None

# Verify payment
def verify_paypal_payment(order_id):
    request = Orders.OrdersGetRequest(order_id)
    try:
        response = client.execute(request)
        order = response.result
        if order.status == 'APPROVED':
            return True
        return False
    except HttpError:
        return False
"""
        return code
    
    def _generate_coinbase_code(self, config: Dict) -> str:
        """Generate Coinbase Commerce integration code snippet."""
        product_name = config.get('product_name', 'product')
        
        code = f"""# Coinbase Commerce Integration for {product_name}
import requests
import os

# Initialize Coinbase
api_key = os.getenv('COINBASE_API_KEY')
api_secret = os.getenv('COINBASE_API_SECRET')

BASE_URL = 'https://api.commerce.coinbase.com'

def create_coinbase_charge(amount, currency='USD', name='', description=''):
    '''Create a charge/request'''
    headers = {{
        'X-CC-Api-Key': api_key,
        'X-CC-Version': '2018-03-22',
        'Content-Type': 'application/json'
    }}
    
    data = {{
        'name': name,
        'description': description,
        'local_price': {{
            'amount': str(amount),
            'currency': currency
        }},
        'pricing_type': 'fixed_price',
        'metadata': {{
            'product': '{product_name}'
        }}
    }}
    
    response = requests.post(
        f'{{BASE_URL}}/charges',
        headers=headers,
        json=data
    )
    
    if response.status_code == 201:
        return response.json()
    return None

def get_coinbase_charge(charge_id):
    '''Get charge details'''
    headers = {{
        'X-CC-Api-Key': api_key,
        'X-CC-Version': '2018-03-22'
    }}
    
    response = requests.get(
        f'{{BASE_URL}}/charges/{charge_id}',
        headers=headers
    )
    
    if response.status_code == 200:
        return response.json()
    return None
"""
        return code
    
    def generate_webhook_handler(self, provider: str, product_name: str) -> str:
        """
        Generate webhook handler code for a specific provider.
        
        Args:
            provider: Payment provider
            product_name: Product name
            
        Returns:
            str: Webhook handler code
        """
        if provider == PaymentProvider.STRIPE.value:
            return self._generate_stripe_webhook()
        elif provider == PaymentProvider.PAYPAL.value:
            return self._generate_paypal_webhook()
        elif provider == PaymentProvider.COINBASE.value:
            return self._generate_coinbase_webhook()
        else:
            return "# Webhook handler not available for this provider"
    
    def _generate_stripe_webhook(self) -> str:
        """Generate Stripe webhook handler."""
        return """from flask import Flask, request, jsonify
import stripe
import os

app = Flask(__name__)
stripe.api_key = os.getenv('STRIPE_API_KEY')
endpoint_secret = os.getenv('STRIPE_WEBHOOK_SECRET')

@app.route('/api/webhooks/stripe', methods=['POST'])
def stripe_webhook():
    payload = request.data
    sig_header = request.headers.get('Stripe-Signature')
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, endpoint_secret
        )
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except stripe.error.SignatureVerificationError as e:
        return jsonify({'error': str(e)}), 400
    
    # Handle the event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        # Fulfill the purchase
        customer_email = session.get('customer_email')
        customer_id = session.get('customer')
        subscription_id = session.get('subscription')
        
        # Activate user access
        # ... your business logic here ...
        
        return jsonify({'status': 'success'}), 200
    
    # Handle other event types
    return jsonify({'status': 'ignored'}), 200
"""
    
    def _generate_paypal_webhook(self) -> str:
        """Generate PayPal webhook handler."""
        return """from flask import Flask, request, jsonify
import os

app = Flask(__name__)

@app.route('/api/webhooks/paypal', methods=['POST'])
def paypal_webhook():
    # Verify webhook signature
    auth_algo = request.headers.get('PAYPAL-AUTH-ALGO')
    cert_url = request.headers.get('PAYPAL-CERT-URL')
    auth = request.headers.get('PAYPAL-AUTH')
    transmission_id = request.headers.get('PAYPAL-TRANSMISSION-ID')
    transmission_sig = request.headers.get('PAYPAL-TRANSMISSION-SIG')
    transmission_time = request.headers.get('PAYPAL-TRANSMISSION-TIME')
    
    # In production, verify the signature
    # For now, just process the event
    
    event_data = request.json
    event_type = request.headers.get('PAYPAL-EVENT-TYPE')
    
    if event_type == 'PAYMENT.CAPTURE.COMPLETED':
        payment_id = event_data.get('id')
        amount = event_data.get('amount')
        currency = event_data.get('currency_code')
        payer_id = event_data.get('payer_id')
        
        # Activate user access
        # ... your business logic here ...
        
        return jsonify({'status': 'success'}), 200
    
    return jsonify({'status': 'ignored'}), 200
"""
    
    def _generate_coinbase_webhook(self) -> str:
        """Generate Coinbase webhook handler."""
        return """from flask import Flask, request, jsonify
import os
import hmac
import hashlib
import json

app = Flask(__name__)
webhook_secret = os.getenv('COINBASE_WEBHOOK_SECRET')

@app.route('/api/webhooks/coinbase', methods=['POST'])
def coinbase_webhook():
    signature = request.headers.get('X-CC-Webhook-Signature')
    payload = request.data
    
    # Verify signature
    if signature:
        computed_signature = hmac.new(
            webhook_secret.encode('utf-8'),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        if not hmac.compare_digest(signature, computed_signature):
            return jsonify({{'error': 'Invalid signature'}}), 400
    
    # Parse event
    try:
        event = request.json
    except:
        return jsonify({{'error': 'Invalid JSON'}}), 400
    
    event_type = event.get('type')
    event_data = event.get('data', {{}})
    
    if event_type == 'charge:confirmed':
        charge_code = event_data.get('code')
        charge_id = event_data.get('id')
        amount = event_data.get('local_price', {{}}).get('amount')
        
        # Activate user access
        # ... your business logic here ...
        
        return jsonify({'status': 'success'}), 200
    
    return jsonify({'status': 'ignored'}), 200
"""


# Convenience functions
def setup_payment(config: Dict, product_name: str) -> Dict:
    """Quick access to payment setup."""
    return PaymentIntegrator().setup(config, product_name)


def get_payment_code(provider: str, config: Dict) -> str:
    """Quick access to payment integration code."""
    return PaymentIntegrator()._generate_stripe_code(config)
