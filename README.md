# SitePilot 🚀

**AWS-native, production-grade website cloning system with brand templating, CRM integration, and multilingual conversational onboarding.**

SitePilot is an intelligent agent that crawls websites, applies custom brand templates, integrates with CRMs (HubSpot/Salesforce/Zoho), and runs conversational onboarding journeys with optional voice and avatar capabilities.

## 🏗️ Architecture

- **Infrastructure**: AWS CDK (TypeScript) + optional Terraform
- **Compute**: Lambda functions orchestrated by Step Functions
- **Storage**: S3 (artifacts), DynamoDB (events), optional RDS Postgres
- **AI/ML**: Amazon Bedrock (Claude/Nova) with Guardrails
- **Frontend**: Streamlit on ECS Fargate
- **Edge**: CloudFront + WAF
- **Security**: Secrets Manager, IAM roles, VPC

## 🚀 Quick Start

### Prerequisites

- Node.js 18+
- Python 3.11+
- AWS CLI configured
- CDK v2 installed
- Docker (for ECS deployment)

### 1. Install Dependencies

```bash
# Clone and setup
git clone <your-repo>
cd sitepilot
npm install

# Install CDK dependencies
cd infra/cdk
npm install
cd ../..
```

### 2. Bootstrap CDK

```bash
cd infra/cdk
cdk bootstrap
```

### 3. Deploy Infrastructure

```bash
# Deploy all stacks
cdk deploy --all

# Or deploy specific stacks
cdk deploy SitePilot-NetworkStack
cdk deploy SitePilot-DataStack
cdk deploy SitePilot-IdentityStack
cdk deploy SitePilot-BedrockStack
cdk deploy SitePilot-ComputeStack
cdk deploy SitePilot-EdgeStack
cdk deploy SitePilot-PreviewStack
```

### 4. Configure Secrets

Create the following secrets in AWS Secrets Manager:

```bash
# HubSpot API Key
aws secretsmanager create-secret \
  --name "HubspotApiKey" \
  --description "HubSpot API key for CRM integration" \
  --secret-string "your-hubspot-api-key"

# ElevenLabs API Key (optional)
aws secretsmanager create-secret \
  --name "ElevenLabsKey" \
  --description "ElevenLabs API key for TTS" \
  --secret-string "your-elevenlabs-api-key"

# D-ID API Key (optional)
aws secretsmanager create-secret \
  --name "DidKey" \
  --description "D-ID API key for avatar generation" \
  --secret-string "your-did-api-key"

# Salesforce Token (optional)
aws secretsmanager create-secret \
  --name "SalesforceToken" \
  --description "Salesforce API token" \
  --secret-string "your-salesforce-token"

# Zoho API Key (optional)
aws secretsmanager create-secret \
  --name "ZohoApiKey" \
  --description "Zoho CRM API key" \
  --secret-string "your-zoho-api-key"
```

### 5. Run Streamlit Preview

```bash
# Local development
cd app/streamlit_app
pip install -r requirements.txt
streamlit run app.py

# Or access the deployed ECS service URL from CDK outputs
```

## 📋 Usage Examples

### Basic Website Cloning

```python
# Using the Streamlit interface or direct API call
config = {
    "source_domain": "https://www.plantationsinternational.com",
    "obey_robots": True,
    "depth": 2,
    "template_pack_id": "bb_default_v1",
    "theme": {
        "primary": "#FFD800",
        "secondary": "#111111",
        "font": "Inter"
    },
    "dry_run": False
}
```

### With Conversational Journey

```python
config = {
    "source_domain": "https://example.com",
    "journey": {
        "voice": True,  # ElevenLabs TTS
        "avatar": True, # D-ID avatar
        "questions": [
            "What's your name?",
            "What's your email?",
            "What's your goal?",
            "What's your budget?",
            "What's your timeline?",
            "What's your location?"
        ]
    },
    "locale": "auto",  # IP-based detection
    "crm": {
        "system": "hubspot",
        "secret_name": "HubspotApiKey"
    }
}
```

### Localization Example

```python
# Auto-detect from IP with Spanish fallback
config = {
    "locale": "auto",
    "fallback_locale": "es",
    "supported_locales": ["en", "es", "fr"]
}
```

## 🛠️ Development

### Project Structure

```
sitepilot/
├── infra/cdk/                 # AWS CDK infrastructure
│   ├── bin/app.ts            # CDK app entry point
│   ├── lib/                  # Stack definitions
│   └── package.json
├── app/
│   ├── streamlit_app/        # Streamlit preview UI
│   │   ├── app.py
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   └── agents/
│       ├── sitepilot_core/   # Lambda functions
│       │   ├── crawl_handler.py
│       │   ├── normalize_handler.py
│       │   ├── template_handler.py
│       │   ├── publish_handler.py
│       │   ├── journey_handler.py
│       │   └── crm_handler.py
│       └── tools/            # Utility functions
├── templates/packs/          # Template configurations
│   └── bb_default_v1/
├── configs/
│   ├── guardrails/          # Bedrock Guardrails
│   └── mappings/            # CRM field mappings
└── tests/                   # Test files
```

### Adding New CRM Integration

1. Create mapping file in `configs/mappings/`
2. Add CRM handler logic in `crm_handler.py`
3. Update secret configuration
4. Test with dry_run=true

### Creating Custom Templates

1. Add template pack in `templates/packs/your_template/`
2. Define theme.json with colors, fonts, components
3. Update template_handler.py to support new template
4. Test rendering with Streamlit preview

### Local Testing

```bash
# Test individual Lambda functions
cd app/agents/sitepilot_core
python -m pytest tests/

# Test Streamlit app
cd app/streamlit_app
streamlit run app.py

# Test CDK synthesis
cd infra/cdk
cdk synth
```

## 🔒 Security & Compliance

### Bedrock Guardrails

- PII redaction on inputs/outputs
- Content filtering (hate, violence, etc.)
- Prompt injection protection
- Rate limiting

### Data Protection

- All secrets in AWS Secrets Manager
- S3 encryption at rest
- VPC isolation for compute
- CloudWatch logging and monitoring

### GDPR/Privacy

- Explicit consent collection in forms
- PII redaction in logs
- Data retention policies
- Right to deletion support

## 🚀 Production Deployment

### Environment Variables

```bash
# Required
ARTIFACTS_BUCKET=sitepilot-artifacts-prod
EVENTS_TABLE=sitepilot-events-prod
BEDROCK_GUARDRAIL_ID=grd-sitepilot-prod

# Optional
ENABLE_XRAY_TRACING=true
LOG_LEVEL=INFO
```

### Monitoring

- CloudWatch metrics and alarms
- X-Ray distributed tracing
- Step Functions execution history
- Custom business metrics

### Scaling

- Lambda concurrency limits
- DynamoDB auto-scaling
- CloudFront caching
- ECS auto-scaling for Streamlit

## 🧪 Testing

### Unit Tests

```bash
cd app/agents/sitepilot_core
python -m pytest tests/unit/
```

### Integration Tests

```bash
# Test with dry_run=true
python -m pytest tests/integration/ --dry-run
```

### Load Testing

```bash
# Test Step Functions at scale
python tests/load/test_pipeline.py
```

## 📊 Monitoring & Metrics

### Key Metrics

- Crawl success rate
- Template generation time
- CRM push success rate
- Journey completion rate
- Intent scoring accuracy

### Dashboards

- CloudWatch dashboard for operational metrics
- Business intelligence dashboard for lead analytics
- Cost optimization dashboard

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

- 📧 Email: support@sitepilot.example.com
- 📖 Documentation: https://docs.sitepilot.example.com
- 🐛 Issues: GitHub Issues
- 💬 Community: Discord/Slack

## 🗺️ Roadmap

- [ ] Multi-region deployment
- [ ] Advanced A/B testing
- [ ] Custom AI model fine-tuning
- [ ] Webhook integrations
- [ ] Advanced analytics dashboard
- [ ] Mobile app support
- [ ] API marketplace integration

---

**Built with ❤️ using AWS CDK, Amazon Bedrock, and modern serverless architecture.**
