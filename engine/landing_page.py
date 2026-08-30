"""
Landing Page Generator Module

Generates marketing landing pages for deployed products.
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime


class LandingPageGenerator:
    """
    Generates HTML landing pages for products.
    
    Features:
    - Responsive design (mobile-friendly)
    - Hero section with call-to-action
    - Features list
    - Pricing table
    - Testimonials (optional)
    - Contact form (optional)
    - SEO metadata
    """
    
    # Color schemes
    COLOR_SCHEMES = {
        'default': {
            'primary': '#4f46e5',
            'secondary': '#7c3aed',
            'background': '#fafafa',
            'text': '#1a1a1a',
            'text_light': '#666666',
            'accent': '#10b981',
            'card_bg': '#ffffff',
            'border': '#e1e1e1',
        },
        'dark': {
            'primary': '#6366f1',
            'secondary': '#8b5cf6',
            'background': '#1a1a1a',
            'text': '#ffffff',
            'text_light': '#9ca3af',
            'accent': '#10b981',
            'card_bg': '#2d2d2d',
            'border': '#404040',
        },
        'minimal': {
            'primary': '#000000',
            'secondary': '#333333',
            'background': '#ffffff',
            'text': '#000000',
            'text_light': '#666666',
            'accent': '#000000',
            'card_bg': '#ffffff',
            'border': '#cccccc',
        },
        'vibrant': {
            'primary': '#ff6b6b',
            'secondary': '#4ecdc4',
            'background': '#f7fff7',
            'text': '#2d3748',
            'text_light': '#718096',
            'accent': '#ffd93d',
            'card_bg': '#ffffff',
            'border': '#e2e8f0',
        },
    }
    
    # Template sections
    SECTION_TEMPLATES = {
        'hero': """        <section class="hero" style="background: linear-gradient(135deg, {primary} 0%, {secondary} 100%); color: white; padding: 80px 20px; text-align: center;">
            <div class="hero-content" style="max-width: 800px; margin: 0 auto;">
                <h1 style="font-size: 3em; margin-bottom: 20px; font-weight: 800;">{product_name}</h1>
                <p class="tagline" style="font-size: 1.3em; margin-bottom: 30px; opacity: 0.9;">{tagline}</p>
                <div class="cta-buttons" style="display: flex; gap: 15px; justify-content: center; flex-wrap: wrap;">
                    <a href="#pricing" class="cta-primary" style="background: white; color: {primary}; padding: 15px 30px; border-radius: 8px; text-decoration: none; font-weight: 600; display: inline-block; transition: transform 0.2s;">
                        Get Started
                    </a>
                    <a href="#features" class="cta-secondary" style="background: transparent; color: white; padding: 15px 30px; border-radius: 8px; text-decoration: none; font-weight: 600; display: inline-block; border: 2px solid rgba(255,255,255,0.3); transition: transform 0.2s;">
                        Learn More
                    </a>
                </div>
            </div>
        </section>""",
        
        'features': """        <section id="features" class="features" style="padding: 80px 20px; background: {background};">
            <div class="section-header" style="text-align: center; margin-bottom: 50px;">
                <h2 style="font-size: 2.2em; color: {text}; margin-bottom: 15px;">Powerful Features</h2>
                <p style="color: {text_light}; font-size: 1.1em;">Everything you need to succeed</p>
            </div>
            <div class="features-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 25px; max-width: 1200px; margin: 0 auto;">
                {features_html}
            </div>
        </section>""",
        
        'pricing': """        <section id="pricing" class="pricing" style="padding: 80px 20px; background: {card_bg};">
            <div class="section-header" style="text-align: center; margin-bottom: 50px;">
                <h2 style="font-size: 2.2em; color: {text}; margin-bottom: 15px;">Simple Pricing</h2>
                <p style="color: {text_light}; font-size: 1.1em;">No hidden fees. No surprises.</p>
            </div>
            <div class="pricing-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 25px; max-width: 1200px; margin: 0 auto;">
                {pricing_html}
            </div>
        </section>""",
        
        'testimonials': """        <section class="testimonials" style="padding: 80px 20px; background: {background};">
            <div class="section-header" style="text-align: center; margin-bottom: 50px;">
                <h2 style="font-size: 2.2em; color: {text}; margin-bottom: 15px;">What Our Users Say</h2>
                <p style="color: {text_light}; font-size: 1.1em;">Don't just take our word for it</p>
            </div>
            <div class="testimonials-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 25px; max-width: 1200px; margin: 0 auto;">
                {testimonials_html}
            </div>
        </section>""",
        
        'contact': """        <section id="contact" class="contact" style="padding: 80px 20px; background: {card_bg};">
            <div class="section-header" style="text-align: center; margin-bottom: 50px;">
                <h2 style="font-size: 2.2em; color: {text}; margin-bottom: 15px;">Get in Touch</h2>
                <p style="color: {text_light}; font-size: 1.1em;">Have questions? We're here to help.</p>
            </div>
            <div class="contact-content" style="max-width: 600px; margin: 0 auto;">
                <form class="contact-form" style="display: grid; gap: 20px;" action="mailto:{email}" method="post" enctype="text/plain">
                    <input type="text" name="name" placeholder="Your Name" style="padding: 15px; border: 1px solid {border}; border-radius: 8px; font-size: 1em;" required>
                    <input type="email" name="email" placeholder="Your Email" style="padding: 15px; border: 1px solid {border}; border-radius: 8px; font-size: 1em;" required>
                    <textarea name="message" placeholder="Your Message" rows="5" style="padding: 15px; border: 1px solid {border}; border-radius: 8px; font-size: 1em;" required></textarea>
                    <button type="submit" class="submit-btn" style="background: {primary}; color: white; padding: 15px 30px; border: none; border-radius: 8px; font-size: 1em; font-weight: 600; cursor: pointer; transition: background 0.2s;">
                        Send Message
                    </button>
                </form>
            </div>
        </section>""",
    }
    
    def __init__(self):
        pass
    
    def generate(self, config: Dict) -> str:
        """
        Generate a complete landing page.
        
        Args:
            config: Deployment configuration
            
        Returns:
            str: Path to generated landing page HTML file
        """
        product_name = config.get('product_name', 'Product')
        description = config.get('description', 'A powerful product that solves your problems')
        tagline = config.get('tagline', description[:100] + '...' if len(description) > 100 else description)
        
        # Get color scheme
        color_scheme_name = config.get('color_scheme', 'default')
        colors = self.COLOR_SCHEMES.get(color_scheme_name, self.COLOR_SCHEMES['default'])
        
        # Get features
        features = config.get('features', [])
        if not features:
            features = [
                'Easy to use',
                'Fast and reliable',
                'Great support',
                'Secure and private',
            ]
        
        # Get pricing
        pricing = config.get('pricing', {})
        pricing_tiers = pricing.get('tiers', {})
        
        # Get testimonials
        testimonials = config.get('testimonials', [])
        
        # Get contact info
        email = config.get('email', 'contact@yourcompany.com')
        
        # Determine which sections to include
        include_testimonials = config.get('include_testimonials', len(testimonials) > 0)
        include_contact = config.get('include_contact', True)
        
        # Generate HTML
        html = self._generate_html(
            product_name=product_name,
            tagline=tagline,
            description=description,
            features=features,
            pricing_tiers=pricing_tiers,
            testimonials=testimonials,
            email=email,
            colors=colors,
            include_testimonials=include_testimonials,
            include_contact=include_contact,
        )
        
        # Save to file
        output_dir = Path(config.get('output_dir', '.'))
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{product_name.lower().replace(' ', '_')}_landing.html"
        output_path.write_text(html)
        
        return str(output_path)
    
    def _generate_html(self, product_name: str, tagline: str, description: str,
                     features: List[str], pricing_tiers: Dict, testimonials: List[Dict],
                     email: str, colors: Dict, include_testimonials: bool, 
                     include_contact: bool) -> str:
        """Generate the complete HTML content."""
        
        # Format features
        features_html = ''
        for i, feature in enumerate(features):
            icon = self._get_feature_icon(i)
            features_html += f"""
                <div class="feature-card" style="background: {colors['card_bg']}; padding: 25px; border-radius: 12px; border: 1px solid {colors['border']};">
                    <div class="feature-icon" style="font-size: 2em; margin-bottom: 15px;">{icon}</div>
                    <h3 style="color: {colors['text']}; margin-bottom: 10px;">{feature}</h3>
                    <p style="color: {colors['text_light']};">Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore.</p>
                </div>
            """
        
        # Format pricing
        pricing_html = self._format_pricing_tiers(pricing_tiers, colors)
        
        # Format testimonials
        testimonials_html = ''
        if include_testimonials:
            for testimonial in testimonials:
                name = testimonial.get('name', 'John Doe')
                role = testimonial.get('role', 'Customer')
                quote = testimonial.get('quote', 'This product changed my life!')
                avatar = testimonial.get('avatar', 'https://via.placeholder.com/60')
                
                testimonials_html += f"""
                <div class="testimonial-card" style="background: {colors['card_bg']}; padding: 25px; border-radius: 12px; border: 1px solid {colors['border']};">
                    <div class="testimonial-content" style="margin-bottom: 20px;">
                        <p style="color: {colors['text']}; font-style: italic; margin: 0; line-height: 1.6;">"{quote}"</p>
                    </div>
                    <div class="testimonial-author" style="display: flex; align-items: center; gap: 15px;">
                        <img src="{avatar}" alt="{name}" style="width: 50px; height: 50px; border-radius: 50%;">
                        <div>
                            <div style="color: {colors['text']}; font-weight: 600;">{name}</div>
                            <div style="color: {colors['text_light']}; font-size: 0.9em;">{role}</div>
                        </div>
                    </div>
                </div>
                """
        
        # Generate sections
        hero_section = self.SECTION_TEMPLATES['hero'].format(
            primary=colors['primary'],
            secondary=colors['secondary'],
            product_name=product_name,
            tagline=tagline
        )
        
        features_section = self.SECTION_TEMPLATES['features'].format(
            background=colors['background'],
            text=colors['text'],
            text_light=colors['text_light'],
            features_html=features_html
        )
        
        pricing_section = self.SECTION_TEMPLATES['pricing'].format(
            card_bg=colors['card_bg'],
            text=colors['text'],
            text_light=colors['text_light'],
            pricing_html=pricing_html
        )
        
        testimonials_section = ''
        if include_testimonials and testimonials:
            testimonials_section = self.SECTION_TEMPLATES['testimonials'].format(
                background=colors['background'],
                text=colors['text'],
                text_light=colors['text_light'],
                testimonials_html=testimonials_html
            )
        
        contact_section = ''
        if include_contact:
            contact_section = self.SECTION_TEMPLATES['contact'].format(
                card_bg=colors['card_bg'],
                text=colors['text'],
                text_light=colors['text_light'],
                border=colors['border'],
                primary=colors['primary'],
                email=email
            )
        
        # Generate CSS
        css = self._generate_css(colors)
        
        # Generate meta tags
        meta_tags = self._generate_meta_tags(product_name, description)
        
        # Combine everything
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    {meta_tags}
    <title>{product_name} - The Future is Here</title>
    <style>
        {css}
    </style>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet">
</head>
<body style="font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 0; color: {colors['text']}; background: {colors['background']};">
    <header style="background: {colors['primary']}; padding: 20px; position: fixed; top: 0; left: 0; right: 0; z-index: 1000; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
        <div style="max-width: 1200px; margin: 0 auto; display: flex; justify-content: space-between; align-items: center;">
            <div class="logo" style="color: white; font-size: 1.3em; font-weight: 800;">{product_name}</div>
            <nav style="display: flex; gap: 30px;">
                <a href="#features" style="color: white; text-decoration: none; font-weight: 500; transition: opacity 0.2s;">Features</a>
                <a href="#pricing" style="color: white; text-decoration: none; font-weight: 500; transition: opacity 0.2s;">Pricing</a>
                <a href="#contact" style="color: white; text-decoration: none; font-weight: 500; transition: opacity 0.2s;">Contact</a>
            </nav>
        </div>
    </header>
    
    <main style="padding-top: 80px;">
        {hero_section}
        {features_section}
        {pricing_section}
        {testimonials_section}
        {contact_section}
    </main>
    
    <footer style="background: {colors['card_bg']}; padding: 40px 20px; text-align: center; border-top: 1px solid {colors['border']};">
        <div style="max-width: 1200px; margin: 0 auto;">
            <div class="footer-content" style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 20px;">
                <div class="footer-logo" style="color: {colors['text']}; font-size: 1.2em; font-weight: 700;">{product_name}</div>
                <div class="footer-links" style="display: flex; gap: 30px; flex-wrap: wrap;">
                    <a href="#" style="color: {colors['text_light']}; text-decoration: none; transition: color 0.2s;">Privacy Policy</a>
                    <a href="#" style="color: {colors['text_light']}; text-decoration: none; transition: color 0.2s;">Terms of Service</a>
                    <a href="#" style="color: {colors['text_light']}; text-decoration: none; transition: color 0.2s;">Documentation</a>
                </div>
            </div>
            <div class="footer-copyright" style="margin-top: 20px; padding-top: 20px; border-top: 1px solid {colors['border']}; color: {colors['text_light']}; font-size: 0.9em;">
                &copy; {datetime.now().year} {product_name}. All rights reserved.
            </div>
        </div>
    </footer>
    
    <script>
        // Simple scroll animations
        window.addEventListener('scroll', () => {{
            const elements = document.querySelectorAll('.feature-card, .pricing-card, .testimonial-card');
            elements.forEach(el => {{
                const rect = el.getBoundingClientRect();
                if (rect.top < window.innerHeight && rect.bottom > 0) {{
                    el.style.opacity = '1';
                    el.style.transform = 'translateY(0)';
                }}
            }});
        }});
        
        // Initialize animations
        document.addEventListener('DOMContentLoaded', () => {{
            const elements = document.querySelectorAll('.feature-card, .pricing-card, .testimonial-card');
            elements.forEach(el => {{
                el.style.opacity = '0';
                el.style.transform = 'translateY(20px)';
                el.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
            }});
        }});
    </script>
</body>
</html>"""
        
        return html
    
    def _format_pricing_tiers(self, pricing_tiers: Dict, colors: Dict) -> str:
        """Format pricing tiers into HTML."""
        html = ''
        
        for tier_name, tier_data in pricing_tiers.items():
            price = tier_data.get('price', 0)
            description = tier_data.get('description', '')
            features = tier_data.get('features', [])
            limitations = tier_data.get('limitations', [])
            is_recommended = tier_data.get('recommended', False)
            
            # Format price
            if price == 0:
                price_display = "Free"
            else:
                price_display = f"${price:.2f}"
            
            # Format billing
            billing = tier_data.get('billing', 'month')
            if billing != 'per_request' and billing != 'usage_based':
                price_display += f" <span style='font-size: 0.6em; color: {colors['text_light']};'>{billing}</span>"
            
            # Features HTML
            features_html = ''
            for feature in features:
                features_html += f'<li style="padding: 8px 0; border-bottom: 1px solid {colors['border']}; display: flex; align-items: center; gap: 10px;"><svg style="width: 18px; height: 18px; color: {colors['accent']};" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd"></path></svg>{feature}</li>'
            for limitation in limitations:
                features_html += f'<li style="padding: 8px 0; border-bottom: 1px solid {colors['border']}; display: flex; align-items: center; gap: 10px; color: {colors['text_light']};"><svg style="width: 18px; height: 18px;" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clip-rule="evenodd"></path></svg>{limitation}</li>'
            
            # Button text
            if price == 0:
                button_text = "Get Started Free"
                button_style = f"background: {colors['accent']}; color: white;"
            else:
                button_text = "Subscribe Now"
                button_style = f"background: {colors['primary']}; color: white;"
            
            if is_recommended:
                border_style = f"border: 2px solid {colors['primary']};"
                badge = f'<div style="background: {colors['primary']}; color: white; padding: 6px 15px; border-radius: 20px; font-size: 0.8em; margin-bottom: 15px; display: inline-block;">Recommended</div>'
            else:
                border_style = f"border: 1px solid {colors['border']};"
                badge = ''
            
            html += f"""
                <div class="pricing-card" style="background: {colors['card_bg']}; padding: 30px; border-radius: 12px; {border_style} transition: transform 0.2s, box-shadow 0.2s; position: relative;">
                    {badge}
                    <h3 style="color: {colors['text']}; margin: 0 0 10px 0; font-size: 1.5em;">{tier_name.replace('_', ' ').title()}</h3>
                    <div class="pricing-description" style="color: {colors['text_light']}; margin-bottom: 20px;">{description}</div>
                    <div class="pricing-price" style="font-size: 2.5em; font-weight: 800; color: {colors['text']}; margin-bottom: 20px;">{price_display}</div>
                    <ul class="pricing-features" style="list-style: none; padding: 0; margin: 0 0 25px 0;">
                        {features_html}
                    </ul>
                    <button class="pricing-cta" style="width: 100%; padding: 15px; border: none; border-radius: 8px; font-size: 1em; font-weight: 600; cursor: pointer; {button_style} transition: background 0.2s;" onclick="alert('Payment integration coming soon!')">
                        {button_text}
                    </button>
                </div>
            """
        
        return html
    
    def _get_feature_icon(self, index: int) -> str:
        """Get an icon for a feature."""
        icons = [
            '⚡', '🎯', '🚀', '🔒', '📊', '💡', '✨', '🌟', '🔥', '💪'
        ]
        return icons[index % len(icons)]
    
    def _generate_css(self, colors: Dict) -> str:
        """Generate CSS for the landing page."""
        return f"""
        * {{
            box-sizing: border-box;
        }}
        
        html {{
            scroll-behavior: smooth;
        }}
        
        body {{
            margin: 0;
            padding: 0;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: {colors['background']};
            color: {colors['text']};
            line-height: 1.6;
        }}
        
        a {{
            color: inherit;
            text-decoration: none;
            transition: color 0.2s;
        }}
        
        a:hover {{
            opacity: 0.8;
        }}
        
        .hero {{
            background: linear-gradient(135deg, {colors['primary']} 0%, {colors['secondary']} 100%);
            color: white;
            padding: 80px 20px;
            text-align: center;
        }}
        
        .hero-content {{
            max-width: 800px;
            margin: 0 auto;
        }}
        
        .hero h1 {{
            font-size: 3em;
            margin-bottom: 20px;
            font-weight: 800;
            line-height: 1.2;
        }}
        
        .hero .tagline {{
            font-size: 1.3em;
            margin-bottom: 30px;
            opacity: 0.9;
        }}
        
        .cta-buttons {{
            display: flex;
            gap: 15px;
            justify-content: center;
            flex-wrap: wrap;
        }}
        
        .cta-primary, .cta-secondary {{
            padding: 15px 30px;
            border-radius: 8px;
            text-decoration: none;
            font-weight: 600;
            display: inline-block;
            transition: transform 0.2s, box-shadow 0.2s;
        }}
        
        .cta-primary {{
            background: white;
            color: {colors['primary']};
        }}
        
        .cta-secondary {{
            background: transparent;
            color: white;
            border: 2px solid rgba(255,255,255,0.3);
        }}
        
        .cta-primary:hover, .cta-secondary:hover {{
            transform: translateY(-2px);
            box-shadow: 0 5px 20px rgba(0,0,0,0.2);
        }}
        
        .section-header {{
            text-align: center;
            margin-bottom: 50px;
        }}
        
        .section-header h2 {{
            font-size: 2.2em;
            color: {colors['text']};
            margin-bottom: 15px;
        }}
        
        .section-header p {{
            color: {colors['text_light']};
            font-size: 1.1em;
        }}
        
        .features-grid, .pricing-grid, .testimonials-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 25px;
            max-width: 1200px;
            margin: 0 auto;
        }}
        
        .feature-card {{
            background: {colors['card_bg']};
            padding: 25px;
            border-radius: 12px;
            border: 1px solid {colors['border']};
            transition: transform 0.2s, box-shadow 0.2s;
        }}
        
        .feature-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }}
        
        .feature-icon {{
            font-size: 2em;
            margin-bottom: 15px;
        }}
        
        .feature-card h3 {{
            color: {colors['text']};
            margin: 0 0 10px 0;
        }}
        
        .feature-card p {{
            color: {colors['text_light']};
            margin: 0;
        }}
        
        .pricing-card {{
            background: {colors['card_bg']};
            padding: 30px;
            border-radius: 12px;
            border: 1px solid {colors['border']};
            transition: transform 0.2s, box-shadow 0.2s;
            position: relative;
        }}
        
        .pricing-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }}
        
        .pricing-card h3 {{
            color: {colors['text']};
            margin: 0 0 10px 0;
            font-size: 1.5em;
        }}
        
        .pricing-description {{
            color: {colors['text_light']};
            margin-bottom: 20px;
        }}
        
        .pricing-price {{
            font-size: 2.5em;
            font-weight: 800;
            color: {colors['text']};
            margin-bottom: 20px;
        }}
        
        .pricing-features {{
            list-style: none;
            padding: 0;
            margin: 0 0 25px 0;
        }}
        
        .pricing-features li {{
            padding: 8px 0;
            border-bottom: 1px solid {colors['border']};
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        
        .pricing-features li:last-child {{
            border-bottom: none;
        }}
        
        .pricing-cta {{
            width: 100%;
            padding: 15px;
            border: none;
            border-radius: 8px;
            font-size: 1em;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.2s;
        }}
        
        .testimonial-card {{
            background: {colors['card_bg']};
            padding: 25px;
            border-radius: 12px;
            border: 1px solid {colors['border']};
            transition: transform 0.2s, box-shadow 0.2s;
        }}
        
        .testimonial-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }}
        
        .testimonial-content {{
            margin-bottom: 20px;
        }}
        
        .testimonial-content p {{
            color: {colors['text']};
            font-style: italic;
            margin: 0;
            line-height: 1.6;
        }}
        
        .testimonial-author {{
            display: flex;
            align-items: center;
            gap: 15px;
        }}
        
        .testimonial-author img {{
            width: 50px;
            height: 50px;
            border-radius: 50%;
        }}
        
        .testimonial-author div {{
            color: {colors['text']};
        }}
        
        .testimonial-author div:first-child {{
            font-weight: 600;
        }}
        
        .testimonial-author div:last-child {{
            color: {colors['text_light']};
            font-size: 0.9em;
        }}
        
        .contact-form {{
            display: grid;
            gap: 20px;
        }}
        
        .contact-form input, .contact-form textarea {{
            padding: 15px;
            border: 1px solid {colors['border']};
            border-radius: 8px;
            font-size: 1em;
            font-family: inherit;
        }}
        
        .contact-form textarea {{
            resize: vertical;
            min-height: 120px;
        }}
        
        .submit-btn {{
            background: {colors['primary']};
            color: white;
            padding: 15px 30px;
            border: none;
            border-radius: 8px;
            font-size: 1em;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.2s;
        }}
        
        .submit-btn:hover {{
            opacity: 0.9;
        }}
        
        .footer-content {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 20px;
        }}
        
        .footer-links {{
            display: flex;
            gap: 30px;
            flex-wrap: wrap;
        }}
        
        .footer-links a {{
            color: {colors['text_light']};
            text-decoration: none;
            transition: color 0.2s;
        }}
        
        .footer-links a:hover {{
            color: {colors['primary']};
        }}
        
        .footer-copyright {{
            margin-top: 20px;
            padding-top: 20px;
            border-top: 1px solid {colors['border']};
            color: {colors['text_light']};
            font-size: 0.9em;
            text-align: center;
        }}
        
        @media (max-width: 768px) {{
            .hero h1 {{
                font-size: 2em;
            }}
            
            .hero .tagline {{
                font-size: 1.1em;
            }}
            
            .cta-buttons {{
                flex-direction: column;
                align-items: center;
            }}
            
            .section-header h2 {{
                font-size: 1.8em;
            }}
            
            .features-grid, .pricing-grid {{
                grid-template-columns: 1fr;
            }}
            
            .footer-content {{
                flex-direction: column;
                text-align: center;
            }}
            
            .footer-links {{
                justify-content: center;
            }}
        }}
        """
    
    def _generate_meta_tags(self, product_name: str, description: str) -> str:
        """Generate meta tags for SEO."""
        return f"""
    <meta name="description" content="{description}">
    <meta name="keywords" content="{product_name}, software, saas, product, solution">
    <meta name="author" content="{product_name}">
    <meta property="og:title" content="{product_name} - The Future is Here">
    <meta property="og:description" content="{description}">
    <meta property="og:type" content="website">
    <meta property="og:image" content="https://{product_name.lower()}.fly.dev/og-image.png">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{product_name}">
    <meta name="twitter:description" content="{description}">
    <meta name="twitter:image" content="https://{product_name.lower()}.fly.dev/twitter-image.png">
    <link rel="canonical" href="https://{product_name.lower()}.fly.dev">
    <meta name="robots" content="index, follow">
    <meta http-equiv="X-UA-Compatible" content="IE=edge">
    """
    
    def generate_simple(self, product_name: str, description: str = '', features: List[str] = None) -> str:
        """
        Generate a simple landing page with minimal configuration.
        
        Args:
            product_name: Product name
            description: Product description
            features: List of features
            
        Returns:
            str: HTML content
        """
        config = {
            'product_name': product_name,
            'description': description,
            'tagline': description[:100] + '...' if len(description) > 100 else description,
            'features': features or [],
            'pricing': {'tiers': {}},
            'color_scheme': 'default',
            'include_testimonials': False,
            'include_contact': False,
        }
        
        return self._generate_html(**config)


# Convenience functions
def generate_landing_page(config: Dict) -> str:
    """Quick access to landing page generation."""
    return LandingPageGenerator().generate(config)


def generate_simple_landing(product_name: str, description: str = '', features: List[str] = None) -> str:
    """Quick access to simple landing page generation."""
    return LandingPageGenerator().generate_simple(product_name, description, features)
