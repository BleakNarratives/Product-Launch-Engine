# Product Launch Engine
*Automated deployment and monetization pipeline for RootBase projects*

## Overview

The Product Launch Engine is a reusable framework that enables rapid deployment of any RootBase project as a monetizable SaaS/PaaS product. It integrates with the existing payment_system, OutcLaw patterns, and Fly.io deployment infrastructure.

## Features

- **Auto-discovery** of project capabilities
- **One-click deployment** to Fly.io, Railway, or similar PaaS
- **Automatic pricing** configuration based on project type
- **Payment integration** with existing payment_system
- **Landing page generation** from project metadata
- **Analytics tracking** for usage and revenue
- **Health monitoring** out of the box

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Product Launch Engine                      │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐   │
│  │  Discovery   │  │  Packaging   │  │   Deployment      │   │
│  │  Module     │  │  Module      │  │   Module         │   │
│  └──────────────┘  └──────────────┘  └──────────────────┘   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐   │
│  │  Pricing     │  │  Payment     │  │   Monitoring      │   │
│  │  Calculator  │  │  Integrator  │  │   & Analytics     │   │
│  └──────────────┘  └──────────────┘  └──────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Existing Infrastructure                      │
├─────────────────────────────────────────────────────────────┤
│  • OutcLaw (Patterns & Examples)                            │
│  • Payment System (Stripe, Crypto, Licenses)                │
│  • Vertical AI Boardroom (High-value reference)              │
│  • Integration Bus (Multi-agent coordination)               │
│  • Fly.io / Railway.app (Deployment targets)                 │
└─────────────────────────────────────────────────────────────┘
```

## Directory Structure

```
Product-Launch-Engine/
├── README.md                    # This file
├── engine/
│   ├── __init__.py              # Core engine module
│   ├── discovery.py             # Project capability discovery
│   ├── packager.py              # Docker/Fly.io packaging
│   ├── deployer.py              # Deployment orchestration
│   ├── pricing.py               # Pricing calculator
│   ├── payment_integration.py   # Payment system integration
│   ├── landing_page.py          # Auto-generated landing pages
│   └── monitor.py               # Health monitoring
├── configs/
│   └── templates/               # Configuration templates
├── products/                   # Launched products registry
│   └── <product_name>/
│       ├── config.yaml          # Product configuration
│       ├── deployment.log       # Deployment history
│       └── metrics.json         # Usage metrics
├── scripts/
│   ├── launch.py                # Main launch script
│   ├── validate.py              # Pre-launch validation
│   └── cleanup.py               # Cleanup/decommission
└── tests/
    ├── test_discovery.py        # Discovery tests
    ├── test_packaging.py        # Packaging tests
    └── test_deployment.py       # Deployment tests
```

## Quick Start

### Prerequisites

```bash
# Ensure integration bus is available
cd /home/bleaknarratives/RootBase
python3 -c "from integration_bus import MessageBus; print('Bus OK')"

# Install dependencies
pip install pyyaml jinja2 docker requests
```

### Launch a Product

```bash
# Navigate to the product directory
cd /home/bleaknarratives/The-Werkz/Product-Launch-Engine

# Launch a project (e.g., OutcLaw)
python3 scripts/launch.py \
    --project /home/bleaknarratives/The-Werkz/OutcLaw \
    --name outclaw-saas \
    --target fly.io \
    --tier saas

# Or use the convenience wrapper
./launch_product.sh OutcLaw fly.io saas
```

## Configuration

### Product Configuration File (`config.yaml`)

```yaml
# Product identity
name: "OutcLaw Legal Audit"
description: "AI-powered legal document citation extraction and analysis"
version: "1.0.0"
author: "BleakNarratives"

# Deployment
target: "fly.io"
region: "ord"
memory: "1gb"
cpu: "1"

# Pricing
pricing_model: "subscription"
tiers:
  - name: "free"
    price: 0
    limits:
      requests: 10
      period: "day"
  - name: "pro"
    price: 150
    period: "month"
    limits:
      requests: 1000
      period: "month"
  - name: "enterprise"
    price: 500
    period: "month"
    limits:
      requests: 10000
      period: "month"

# Payment
payment_gateway: "stripe_and_crypto"
stripe_keys:
  publishable: "pk_test_..."
  secret: "sk_test_..."

# Integrations
telegram_bot: "outclaw_bot"
slack_webhook: null

# Monitoring
health_check: "/health"
metrics_port: 9090
```

## Modules

### 1. Discovery Module (`discovery.py`)

Auto-discovers project capabilities:
- Entry points (CLI, Flask, FastAPI)
- Dependencies (requirements.txt, pyproject.toml)
- Configuration needs (environment variables)
- Data storage requirements
- External API integrations

### 2. Packaging Module (`packager.py`)

Generates deployment artifacts:
- Dockerfile (from templates)
- docker-compose.yml
- fly.toml / railway.json
- Kubernetes manifests (optional)
- GitHub Actions workflows

### 3. Deployer Module (`deployer.py`)

Handles deployment lifecycle:
- Build and push Docker images
- Provision infrastructure
- Configure networking
- Set up monitoring
- Rollback on failure

### 4. Pricing Calculator (`pricing.py`)

Determines optimal pricing:
- Analyzes project complexity
- Compares with market rates
- Suggests tiered pricing
- Calculates ROI projections

### 5. Payment Integration (`payment_integration.py`)

Connects to existing payment_system:
- Generates license keys
- Validates payments
- Handles webhooks
- Manages subscriptions

### 6. Landing Page Generator (`landing_page.py`)

Creates marketing pages:
- From project README
- With pricing tables
- Payment buttons
- Demo scheduling

### 7. Monitor (`monitor.py`)

Tracks health and usage:
- Uptime monitoring
- Error tracking
- Usage analytics
- Revenue reporting

## Integration with Agent Twoie

Agent Twoie can use this engine to:

1. **Auto-launch** new projects:
   ```python
   from product_launch_engine import LaunchEngine
   
   engine = LaunchEngine()
   
   # Launch a discovered project
   result = engine.launch(
       project_path="/path/to/project",
       product_name="MyProduct",
       target="fly.io"
   )
   ```

2. **Generate deployment configs:**
   ```python
   config = engine.generate_config(
       project_path="/path/to/project",
       tier="saas",
       pricing_model="subscription"
   )
   ```

3. **Validate before launch:**
   ```python
   issues = engine.validate(
       project_path="/path/to/project"
   )
   if issues:
       print("Fix these before launch:", issues)
   ```

## Integration with Pytch

Pytch can use this engine for:

1. **Market analysis:**
   ```python
   from product_launch_engine.pricing import analyze_market
   
   analysis = analyze_market(
       product_type="legal_saas",
       target_audience="small_law_firms"
   )
   print(analysis.recommended_pricing)
   ```

2. **Value proposition generation:**
   ```python
   from product_launch_engine.marketing import generate_value_prop
   
   value_prop = generate_value_prop(
       project_path="/path/to/project"
   )
   ```

3. **Pitch deck creation:**
   ```python
   from product_launch_engine.marketing import create_pitch_deck
   
   deck = create_pitch_deck(
       product_config="config.yaml"
   )
   deck.save("pitch_deck.pdf")
   ```

## Templates

### Dockerfile Templates

The engine includes templates optimized for different project types:

- **python-flask**: Standard Flask web apps
- **python-fastapi**: FastAPI services
- **python-cli**: CLI tools with web API wrapper
- **python-streamlit**: Streamlit data apps
- **python-worker**: Background workers/queues

### fly.toml Templates

Pre-configured for different use cases:

- **web-service**: HTTP services with scaling
- **worker**: Background processing
- **scheduled**: Cron-like jobs

## Deployment Targets

### Supported Platforms

| Platform | Status | Notes |
|----------|--------|-------|
| Fly.io | ✅ Full Support | Recommended, free tier available |
| Railway.app | ✅ Full Support | Easy deployment |
| Render.com | ✅ Full Support | Good free tier |
| Heroku | ⚠️ Partial | Legacy support |
| AWS ECS | 📋 Planned | Requires AWS credentials |
| GCP Run | 📋 Planned | Requires GCP credentials |

### Platform-Specific Configs

Each platform has optimized configurations:

**Fly.io:**
- Automatic scaling
- Postgres addons
- Redis addons
- Zero-downtime deploys

**Railway.app:**
- Simple configuration
- Built-in monitoring
- Easy database setup

## Examples

### Example 1: Launch OutcLaw as SaaS

```bash
python3 scripts/launch.py \
    --project /home/bleaknarratives/The-Werkz/OutcLaw \
    --name outclaw-legal \
    --target fly.io \
    --tier saas \
    --pricing subscription \
    --payment stripe_and_crypto
```

### Example 2: Launch Vertical AI as API

```bash
python3 scripts/launch.py \
    --project /home/bleaknarratives/The-Werkz/Official-Vertical-AI-Boardroom \
    --name vertical-ai-api \
    --target fly.io \
    --tier api \
    --pricing per_request \
    --price 50
```

### Example 3: Validate Project Before Launch

```bash
python3 scripts/validate.py \
    --project /home/bleaknarratives/Whorl \
    --strict
```

## Error Handling

The engine provides comprehensive error handling:

- **Pre-flight checks**: Validates before any changes
- **Rollback capability**: Reverts on deployment failure
- **Detailed logging**: All actions logged for debugging
- **Notification system**: Alerts via Telegram/Slack on issues

## Security

- Never stores sensitive data in configs
- Uses environment variables for secrets
- Supports .env files with .gitignore
- Validates all generated configurations
- Scans for vulnerabilities before deployment

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `python3 -m pytest tests/`
5. Submit a pull request

## License

MIT License - Same as RootBase projects

## References

- [OutcLaw](https://github.com/bleaknarratives/OutcLaw) - Reference implementation
- [Payment System](/home/bleaknarratives/payment_system) - Billing infrastructure
- [Integration Bus](/home/bleaknarratives/RootBase/integration_bus.py) - Multi-agent coordination
- [Fly.io Docs](https://fly.io/docs) - Deployment target
