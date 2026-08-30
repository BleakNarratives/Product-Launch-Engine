"""
Pricing Calculator Module

Calculates pricing models and strategies for deployed products.
"""

from typing import Dict, List, Optional, Tuple
from enum import Enum
import math


class PricingModel(Enum):
    """Available pricing models."""
    FREE = "free"
    SUBSCRIPTION_MONTHLY = "subscription_monthly"
    SUBSCRIPTION_YEARLY = "subscription_yearly"
    PER_REQUEST = "per_request"
    PER_USER = "per_user"
    PER_FEATURE = "per_feature"
    TIERED = "tiered"
    USAGE_BASED = "usage_based"
    PAY_WHAT_YOU_WANT = "pay_what_you_want"


class PricingTiers(Enum):
    """Product pricing tiers."""
    FREE = "free"
    BASIC = "basic"
    PRO = "pro"
    ENTERPRISE = "enterprise"
    CUSTOM = "custom"


class PricingCalculator:
    """
    Calculates optimal pricing for products based on various factors.
    
    Considerations:
    - Project complexity and development cost
    - Market demand and competition
    - Target audience (B2B, B2C, developers, enterprises)
    - Value provided to customers
    - Operational costs (hosting, APIs, etc.)
    """
    
    # Market rates (USD per month)
    MARKET_RATES = {
        'api_request': {
            'simple': 0.0001,  # $0.0001 per request
            'moderate': 0.001,  # $0.001 per request
            'complex': 0.01,  # $0.01 per request (AI/LLM)
        },
        'subscription': {
            'basic': 10,
            'pro': 50,
            'enterprise': 500,
        },
        'saas': {
            'per_user': 10,
            'per_seat': 20,
        },
        'hosting_cost': {
            'shared': 5,
            'dedicated': 50,
            'container': 10,
        },
        'api_cost': {
            'openai': 0.002,  # per 1K tokens
            'anthropic': 0.002,
            'groq': 0.0005,
        }
    }
    
    # Complexity multipliers
    COMPLEXITY_MULTIPLIERS = {
        'simple': 0.5,
        'moderate': 1.0,
        'complex': 2.0,
        'ai_powered': 3.0,
    }
    
    # Target audience multipliers
    AUDIENCE_MULTIPLIERS = {
        'consumer': 0.5,
        'small_business': 1.0,
        'enterprise': 2.0,
        'developer': 1.0,
        'government': 2.5,
    }
    
    def __init__(self):
        pass
    
    def recommend_pricing_model(self, project_info: Dict) -> str:
        """
        Recommend the best pricing model for a project.
        
        Args:
            project_info: Discovered project information
            
        Returns:
            str: Recommended pricing model
        """
        project_type = project_info.get('project_type', 'library')
        frameworks = project_info.get('frameworks', {})
        integrations = project_info.get('integrations', {})
        
        # API projects -> Per request or subscription
        if project_type in ['api_service', 'web_app']:
            if integrations.get('payment') or 'stripe' in str(integrations):
                # Already has payment integration, likely subscription
                return PricingModel.SUBSCRIPTION_MONTHLY.value
            # Web apps with LLM -> Usage based
            if frameworks.get('llm'):
                return PricingModel.USAGE_BASED.value
            return PricingModel.PER_REQUEST.value
        
        # CLI tools -> One-time purchase or subscription
        if project_type == 'cli_tool':
            return PricingModel.SUBSCRIPTION_MONTHLY.value
        
        # Libraries -> Free or per-user
        if project_type == 'library':
            return PricingModel.FREE.value
        
        # Default to subscription
        return PricingModel.SUBSCRIPTION_MONTHLY.value
    
    def calculate(self, project_info: Dict, model: str = None, tier: str = "saas") -> Dict:
        """
        Calculate pricing for a project.
        
        Args:
            project_info: Discovered project information
            model: Pricing model (optional, will be recommended if not provided)
            tier: Product tier
            
        Returns:
            dict: Pricing configuration with base price, tiers, etc.
        """
        # Recommend model if not provided
        if model is None:
            model = self.recommend_pricing_model(project_info)
        
        # Get complexity
        complexity = self._assess_complexity(project_info)
        
        # Calculate base price based on complexity and model
        base_price = self._calculate_base_price(model, complexity, tier)
        
        # Generate tiers
        tiers = self._generate_tiers(base_price, model)
        
        return {
            'model': model,
            'base_price': base_price,
            'complexity': complexity,
            'tier': tier,
            'tiers': tiers,
            'recommended': tiers.get('recommended', tiers.get('pro')),
            'currency': 'USD',
            'billing_cycle': self._get_billing_cycle(model),
        }
    
    def _assess_complexity(self, project_info: Dict) -> str:
        """Assess project complexity."""
        structure = project_info.get('structure', {})
        frameworks = project_info.get('frameworks', {})
        integrations = project_info.get('integrations', {})
        
        total_lines = structure.get('total_lines', 0)
        python_files = structure.get('total_python_files', 0)
        has_llm = bool(frameworks.get('llm'))
        has_database = bool(frameworks.get('database'))
        has_web = bool(frameworks.get('web'))
        has_payment = bool('stripe' in str(integrations) or 'paypal' in str(integrations))
        
        # Score-based assessment
        score = 0
        
        # Lines of code
        if total_lines > 10000:
            score += 3
        elif total_lines > 5000:
            score += 2
        elif total_lines > 1000:
            score += 1
        
        # Number of files
        if python_files > 50:
            score += 2
        elif python_files > 20:
            score += 1
        
        # Features
        if has_llm:
            score += 3
        if has_database:
            score += 1
        if has_web:
            score += 1
        if has_payment:
            score += 2
        
        # Classify
        if score >= 8:
            return 'ai_powered'
        elif score >= 5:
            return 'complex'
        elif score >= 3:
            return 'moderate'
        else:
            return 'simple'
    
    def _calculate_base_price(self, model: str, complexity: str, tier: str) -> float:
        """Calculate base price based on model and complexity."""
        # Get complexity multiplier
        complexity_mult = self.COMPLEXITY_MULTIPLIERS.get(complexity, 1.0)
        
        # Base prices by model
        if model == PricingModel.FREE.value:
            return 0.0
        elif model == PricingModel.PER_REQUEST.value:
            return self.MARKET_RATES['api_request'].get(complexity, 0.001)
        elif model == PricingModel.SUBSCRIPTION_MONTHLY.value:
            base = self.MARKET_RATES['subscription'].get(tier, 50)
            return base * complexity_mult
        elif model == PricingModel.SUBSCRIPTION_YEARLY.value:
            base = self.MARKET_RATES['subscription'].get(tier, 50) * 12
            return base * complexity_mult * 0.8  # 20% discount for yearly
        elif model == PricingModel.PER_USER.value:
            base = self.MARKET_RATES['saas'].get('per_user', 10)
            return base * complexity_mult
        elif model == PricingModel.TIERED.value:
            # For tiered, we calculate the pro tier price
            base = self.MARKET_RATES['subscription'].get('pro', 50)
            return base * complexity_mult
        elif model == PricingModel.USAGE_BASED.value:
            # Usage based pricing for AI/LLM
            return self.MARKET_RATES['api_request'].get('complex', 0.01)
        else:
            return 10.0
    
    def _generate_tiers(self, base_price: float, model: str) -> Dict:
        """Generate pricing tiers based on base price and model."""
        tiers = {}
        
        if model == PricingModel.FREE.value:
            tiers = {
                'free': {
                    'price': 0,
                    'description': 'Basic features',
                    'features': ['Core functionality', 'Community support'],
                    'limitations': ['Rate limited', 'No SLA']
                },
                'pro': {
                    'price': round(base_price * 10, 2),
                    'description': 'Advanced features',
                    'features': ['All features', 'Priority support', 'Higher limits'],
                    'recommended': True
                }
            }
        elif model == PricingModel.PER_REQUEST.value:
            tiers = {
                'free_tier': {
                    'requests_included': 1000,
                    'price_per_request': 0,
                    'description': 'Free tier'
                },
                'paid': {
                    'requests_included': 0,
                    'price_per_request': round(base_price, 6),
                    'description': 'Pay as you go',
                    'recommended': True
                },
                'enterprise': {
                    'requests_included': 100000,
                    'price_per_request': round(base_price * 0.5, 6),
                    'monthly_price': round(base_price * 100, 2),
                    'description': 'Volume discount'
                }
            }
        elif model == PricingModel.SUBSCRIPTION_MONTHLY.value:
            tiers = {
                'basic': {
                    'price': round(max(base_price * 0.5, 10), 2),
                    'description': 'Basic features',
                    'features': ['Core functionality', 'Email support', 'Up to 10 users'],
                    'limitations': ['Rate limited']
                },
                'pro': {
                    'price': round(base_price, 2),
                    'description': 'Professional features',
                    'features': ['All features', 'Priority support', 'Up to 50 users', 'API access'],
                    'recommended': True
                },
                'enterprise': {
                    'price': round(base_price * 3, 2),
                    'description': 'Enterprise features',
                    'features': ['All features', '24/7 support', 'Unlimited users', 'SLA', 'Custom integrations'],
                    'custom_pricing': True
                }
            }
        elif model == PricingModel.SUBSCRIPTION_YEARLY.value:
            yearly_base = base_price
            tiers = {
                'basic': {
                    'price': round(max(yearly_base * 0.5, 100), 2),
                    'description': 'Basic features (yearly)',
                    'billing': 'yearly',
                    'discount': '20%'
                },
                'pro': {
                    'price': round(yearly_base, 2),
                    'description': 'Professional features (yearly)',
                    'billing': 'yearly',
                    'discount': '20%',
                    'recommended': True
                },
                'enterprise': {
                    'price': round(yearly_base * 3, 2),
                    'description': 'Enterprise features (yearly)',
                    'billing': 'yearly',
                    'discount': '20%'
                }
            }
        elif model == PricingModel.USAGE_BASED.value:
            tiers = {
                'free': {
                    'tokens_included': 100000,
                    'price_per_1k_tokens': 0,
                    'description': 'Free tier'
                },
                'standard': {
                    'tokens_included': 0,
                    'price_per_1k_tokens': round(base_price * 1000, 4),
                    'description': 'Standard usage',
                    'recommended': True
                },
                'enterprise': {
                    'tokens_included': 1000000,
                    'price_per_1k_tokens': round(base_price * 500, 4),
                    'monthly_price': round(base_price * 100, 2),
                    'description': 'Volume discount'
                }
            }
        else:
            # Generic tiers
            tiers = {
                'basic': {
                    'price': round(max(base_price * 0.5, 10), 2),
                    'description': 'Basic'
                },
                'pro': {
                    'price': round(base_price, 2),
                    'description': 'Professional',
                    'recommended': True
                },
                'enterprise': {
                    'price': round(base_price * 3, 2),
                    'description': 'Enterprise'
                }
            }
        
        return tiers
    
    def _get_billing_cycle(self, model: str) -> str:
        """Get the billing cycle for a pricing model."""
        if model == PricingModel.PER_REQUEST.value:
            return 'per_request'
        elif model == PricingModel.USAGE_BASED.value:
            return 'usage_based'
        elif model == PricingModel.SUBSCRIPTION_YEARLY.value:
            return 'yearly'
        elif model == PricingModel.PAY_WHAT_YOU_WANT.value:
            return 'custom'
        else:
            return 'monthly'
    
    def calculate_roi(self, project_info: Dict, pricing_config: Dict, 
                     estimated_users: int = 100) -> Dict:
        """
        Calculate ROI estimation for a product.
        
        Args:
            project_info: Discovered project information
            pricing_config: Pricing configuration from calculate()
            estimated_users: Estimated number of users/customers
            
        Returns:
            dict: ROI estimation with revenue, costs, and profit
        """
        model = pricing_config.get('model', 'subscription_monthly')
        base_price = pricing_config.get('base_price', 0)
        tiers = pricing_config.get('tiers', {})
        
        # Estimate revenue
        if model == PricingModel.PER_REQUEST.value:
            # Estimate 1000 requests/user/month
            requests_per_user = 1000
            price_per_request = tiers.get('paid', {}).get('price_per_request', base_price)
            monthly_revenue = estimated_users * requests_per_user * price_per_request
        elif model == PricingModel.SUBSCRIPTION_MONTHLY.value:
            # Estimate conversion: 10% free, 70% basic, 20% pro
            free_price = tiers.get('basic', {}).get('price', 0)
            basic_price = tiers.get('pro', {}).get('price', base_price)
            enterprise_price = tiers.get('enterprise', {}).get('price', base_price * 3)
            
            monthly_revenue = (
                estimated_users * 0.10 * free_price +
                estimated_users * 0.70 * basic_price +
                estimated_users * 0.20 * enterprise_price
            )
        elif model == PricingModel.USAGE_BASED.value:
            # Estimate 50k tokens/user/month
            tokens_per_user = 50000
            price_per_1k = tiers.get('standard', {}).get('price_per_1k_tokens', base_price * 1000)
            monthly_revenue = estimated_users * (tokens_per_user / 1000) * price_per_1k
        else:
            # Default: assume subscription
            monthly_revenue = estimated_users * base_price
        
        # Estimate costs (simplified)
        # Hosting: ~$10-50/month per project
        # API costs: depends on usage
        # Development: amortized over time
        hosting_cost = 20  # Average hosting cost
        api_cost = monthly_revenue * 0.1  # 10% of revenue for API calls
        total_cost = hosting_cost + api_cost
        
        # Calculate profit
        monthly_profit = monthly_revenue - total_cost
        yearly_profit = monthly_profit * 12
        
        return {
            'estimated_users': estimated_users,
            'monthly_revenue': round(monthly_revenue, 2),
            'yearly_revenue': round(monthly_revenue * 12, 2),
            'monthly_cost': round(total_cost, 2),
            'yearly_cost': round(total_cost * 12, 2),
            'monthly_profit': round(monthly_profit, 2),
            'yearly_profit': round(yearly_profit, 2),
            'profit_margin': round((monthly_profit / monthly_revenue * 100) if monthly_revenue > 0 else 0, 2),
            'break_even_users': max(1, math.ceil(total_cost / base_price)) if base_price > 0 else 0,
        }
    
    def get_pricing_page_html(self, pricing_config: Dict, product_name: str = "Product") -> str:
        """
        Generate HTML for a pricing page.
        
        Args:
            pricing_config: Pricing configuration from calculate()
            product_name: Product name
            
        Returns:
            str: HTML content for pricing page
        """
        model = pricing_config.get('model', 'subscription_monthly')
        tiers = pricing_config.get('tiers', {})
        currency = pricing_config.get('currency', 'USD')
        billing_cycle = pricing_config.get('billing_cycle', 'monthly')
        
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{product_name} - Pricing</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
               max-width: 1200px; margin: 0 auto; padding: 40px 20px; 
               background: #fafafa; }}
        .header {{ text-align: center; margin-bottom: 60px; }}
        .header h1 {{ font-size: 2.5em; color: #1a1a1a; margin-bottom: 10px; }}
        .header p {{ color: #666; font-size: 1.2em; }}
        .pricing-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); 
                        gap: 20px; margin-bottom: 40px; }}
        .pricing-card {{ background: white; border-radius: 12px; padding: 30px; 
                        box-shadow: 0 4px 20px rgba(0,0,0,0.1); 
                        border: 1px solid #e1e1e1; 
                        transition: transform 0.2s, box-shadow 0.2s; }}
        .pricing-card:hover {{ transform: translateY(-5px); box-shadow: 0 8px 30px rgba(0,0,0,0.15); }}
        .pricing-card.recommended {{ border: 2px solid #4f46e5; }}
        .pricing-card h3 {{ font-size: 1.5em; color: #1a1a1a; margin: 0 0 10px 0; }}
        .pricing-card .description {{ color: #666; margin-bottom: 20px; }}
        .pricing-card .price {{ font-size: 2.5em; font-weight: bold; color: #1a1a1a; }}
        .pricing-card .price span {{ font-size: 0.4em; color: #666; font-weight: normal; }}
        .pricing-card .billing {{ color: #666; font-size: 0.9em; margin-bottom: 20px; }}
        .pricing-card .features {{ list-style: none; padding: 0; }}
        .pricing-card .features li {{ padding: 8px 0; border-bottom: 1px solid #eee; }}
        .pricing-card .features li:last-child {{ border-bottom: none; }}
        .pricing-card .features li:before {{ content: "\\2713 "; color: #4f46e5; margin-right: 10px; }}
        .pricing-card .features li.limitation:before {{ content: "\\2717 "; color: #999; }}
        .pricing-card .features li.limitation {{ color: #999; }}
        .pricing-card .cta {{ margin-top: 25px; }}
        .pricing-card .cta button {{ width: 100%; padding: 12px; border: none; 
                                     border-radius: 6px; font-size: 1em; 
                                     cursor: pointer; transition: background 0.2s; }}
        .pricing-card.recommended .cta button {{ background: #4f46e5; color: white; }}
        .pricing-card:not(.recommended) .cta button {{ background: #f3f4f6; color: #374151; }}
        .pricing-card.recommended .badge {{ background: #4f46e5; color: white; 
                                           padding: 4px 12px; border-radius: 20px; 
                                           font-size: 0.8em; display: inline-block; 
                                           margin-bottom: 10px; }}
        .free-badge {{ background: #10b981; color: white; padding: 4px 12px; 
                       border-radius: 20px; font-size: 0.8em; 
                       display: inline-block; margin-bottom: 10px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{product_name}</h1>
        <p>Simple, transparent pricing</p>
    </div>
    
    <div class="pricing-grid">
"""
        
        for tier_name, tier_data in tiers.items():
            price = tier_data.get('price', 0)
            description = tier_data.get('description', '')
            features = tier_data.get('features', [])
            limitations = tier_data.get('limitations', [])
            is_recommended = tier_data.get('recommended', False)
            
            # Format price
            if model == PricingModel.PER_REQUEST.value:
                price_str = f"{currency}{price:.6f}" if price > 0 else "Free"
                price_display = f"{price_str}<span>/request</span>"
            elif model == PricingModel.USAGE_BASED.value:
                price_per_1k = tier_data.get('price_per_1k_tokens', price)
                price_str = f"{currency}{price_per_1k:.4f}" if price_per_1k > 0 else "Free"
                price_display = f"{price_str}<span>/1K tokens</span>"
            else:
                if price == 0:
                    price_display = "Free"
                else:
                    price_display = f"{currency}{price:.2f}<span>/{billing_cycle}</span>"
            
            # Badge
            badge = ''
            if is_recommended:
                badge = '<span class="badge">Recommended</span>'
            elif price == 0:
                badge = '<span class="free-badge">Free</span>'
            
            # Features HTML
            features_html = ''
            for feature in features:
                features_html += f'<li>{feature}</li>'
            for limitation in limitations:
                features_html += f'<li class="limitation">{limitation}</li>'
            
            button_text = "Get Started" if price > 0 else "Sign Up Free"
            
            html += f"""        <div class="pricing-card {'recommended' if is_recommended else ''}">
            {badge}
            <h3>{tier_name.replace('_', ' ').title()}</h3>
            <div class="description">{description}</div>
            <div class="price">{price_display}</div>
            <div class="billing">{tier_data.get('billing', '')}</div>
            <ul class="features">
                {features_html}
            </ul>
            <div class="cta">
                <button onclick="alert('Contact us to subscribe')">{button_text}</button>
            </div>
        </div>
"""
        
        html += """    </div>
</body>
</html>"""
        
        return html


# Convenience functions
def calculate_pricing(project_info: Dict, model: str = None, tier: str = "saas") -> Dict:
    """Quick access to pricing calculation."""
    return PricingCalculator().calculate(project_info, model, tier)


def recommend_pricing_model(project_info: Dict) -> str:
    """Quick access to pricing model recommendation."""
    return PricingCalculator().recommend_pricing_model(project_info)
