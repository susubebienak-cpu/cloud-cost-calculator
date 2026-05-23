# Cloud Cost Calculator

Estimate AWS, GCP, and Azure costs from infrastructure configuration files.

## Features

- **Multi-Cloud Support** - AWS, GCP, and Azure pricing
- **Configuration Parsing** - JSON and Terraform file support
- **Cost Breakdown** - Detailed cost analysis by resource type
- **Free Tier Detection** - Automatic free tier discount calculation
- **Optimization Recommendations** - AI-powered cost savings suggestions
- **Provider Comparison** - Compare costs across cloud providers
- **JSON Reports** - Export estimates for further analysis

## Installation

No external dependencies required - pure Python implementation.

```bash
# Just copy the files to your project
cp calculator.py optimizer.py your_project/
```

## Quick Start

### 1. Create Configuration File

Create `infrastructure.json`:

```json
{
  "provider": "aws",
  "resources": [
    {
      "name": "web-server",
      "type": "ec2.t3.micro",
      "quantity": 2,
      "unit": "instance"
    },
    {
      "name": "app-storage",
      "type": "s3.standard",
      "quantity": 100,
      "unit": "GB"
    },
    {
      "name": "api-functions",
      "type": "lambda",
      "quantity": 5000000,
      "unit": "request"
    }
  ]
}
```

### 2. Calculate Costs

```bash
python calculator.py infrastructure.json
```

## Supported Resources

### AWS

| Resource | Type | Unit | Price | Free Tier |
|----------|------|------|-------|-----------|
| EC2 t3.micro | `ec2.t3.micro` | hour | $0.0104 | 750 hours |
| EC2 t3.small | `ec2.t3.small` | hour | $0.0208 | - |
| Lambda | `lambda` | request | $0.0000002 | 1M requests |
| S3 Standard | `s3.standard` | GB | $0.023 | 5 GB |
| RDS t3.micro | `rds.db.t3.micro` | hour | $0.017 | 750 hours |
| Data Transfer | `data-transfer-out` | GB | $0.09 | 100 GB |

### GCP

| Resource | Type | Unit | Price | Free Tier |
|----------|------|------|-------|-----------|
| E2 Micro | `compute.e2-micro` | hour | $0.0084 | 730 hours |
| Cloud Functions | `cloud-functions` | request | $0.0000004 | 2M requests |
| Cloud Storage | `cloud-storage.standard` | GB | $0.020 | 5 GB |
| Network Egress | `network-egress` | GB | $0.12 | 1 GB |

### Azure

| Resource | Type | Unit | Price | Free Tier |
|----------|------|------|-------|-----------|
| VM B1S | `vm.b1s` | hour | $0.0104 | 750 hours |
| Functions | `functions` | request | $0.0000002 | 1M requests |
| Blob Storage | `blob.standard` | GB | $0.0184 | 5 GB |
| Bandwidth | `bandwidth-out` | GB | $0.087 | 15 GB |

## Usage Examples

### Basic Cost Estimation

```bash
# Estimate costs from JSON config
python calculator.py infrastructure.json

# Specify provider explicitly
python calculator.py infrastructure.json --provider aws

# Custom hours per month
python calculator.py infrastructure.json --hours 720

# Export JSON report
python calculator.py infrastructure.json --json report.json
```

### Terraform Support

```bash
# Parse Terraform configuration
python calculator.py main.tf --format terraform
```

### Cost Optimization

```bash
# Get optimization recommendations
python optimizer.py optimize infrastructure.json

# Compare costs across providers
python optimizer.py compare infrastructure.json
```

## Configuration Format

### JSON Configuration

```json
{
  "provider": "aws",
  "resources": [
    {
      "name": "resource-name",
      "type": "resource-type",
      "quantity": 100,
      "unit": "GB",
      "region": "us-east-1",
      "metadata": {
        "environment": "production"
      }
    }
  ]
}
```

### Terraform Configuration

```hcl
provider "aws" {
  region = "us-east-1"
}

resource "aws_instance" "web" {
  ami           = "ami-12345678"
  instance_type = "t3.micro"
  count         = 2
}

resource "aws_s3_bucket" "storage" {
  bucket = "my-app-storage"
}
```

## Output Example

```
================================================================================
CLOUD COST ESTIMATE - AWS
================================================================================

Resource                       Type                 Quantity        Cost           
--------------------------------------------------------------------------------
web-server                     ec2.t3.micro         1460.00 hour    $15.18         
  └─ Free tier discount: -$7.80
app-storage                    s3.standard          100.00 GB       $2.30          
  └─ Free tier discount: -$0.12
api-functions                  lambda               5000000.00 req  $0.80          
  └─ Free tier discount: -$0.20
--------------------------------------------------------------------------------

Cost Breakdown by Resource Type:
  ec2.t3.micro                   $     15.18
  s3.standard                    $      2.30
  lambda                         $      0.80

================================================================================
TOTAL MONTHLY COST: $18.28
ANNUAL COST: $219.36
================================================================================
```

## Optimization Recommendations

```bash
python optimizer.py optimize infrastructure.json
```

Output:
```
================================================================================
COST OPTIMIZATION RECOMMENDATIONS
================================================================================

1. 🔴 web-server
   Current cost: $15.18/month
   Optimized cost: $10.63/month
   Potential savings: $4.55/month ($54.60/year)
   Recommendation: Consider downsizing ec2.t3.micro if CPU/memory usage is low

2. 🟡 app-storage
   Current cost: $2.30/month
   Optimized cost: $1.15/month
   Potential savings: $1.15/month ($13.80/year)
   Recommendation: Consider using infrequent access or archive storage class

================================================================================
TOTAL POTENTIAL SAVINGS: $5.70/month ($68.40/year)
================================================================================
```

## Provider Comparison

```bash
python optimizer.py compare infrastructure.json
```

Output:
```
================================================================================
CLOUD PROVIDER COST COMPARISON
================================================================================

gcp             $     16.50/month  ($     198.00/year)
aws             $     18.28/month  ($     219.36/year)
azure           $     19.12/month  ($     229.44/year)

Potential savings by choosing GCP: $2.62/month (13.7%)
================================================================================
```

## Use Cases

### Startup Budget Planning
Estimate infrastructure costs before deployment:
```bash
python calculator.py startup-infra.json --json budget.json
```

### Multi-Cloud Strategy
Compare costs across providers:
```bash
python optimizer.py compare production.json
```

### Cost Optimization
Find savings opportunities:
```bash
python optimizer.py optimize current-infra.json
```

### CI/CD Integration
Validate infrastructure costs in pipelines:
```bash
python calculator.py terraform/main.tf --format terraform --json cost-report.json
```

## Advanced Features

### Custom Pricing

Extend the pricing database:

```python
from calculator import PricingDatabase, PricingRule

# Add custom pricing
PricingDatabase.AWS_PRICING["custom.resource"] = PricingRule(
    resource_type="custom.resource",
    unit="hour",
    price_per_unit=0.05,
    free_tier=100
)
```

### Programmatic Usage

```python
from calculator import CostCalculator, CloudProvider, Resource

# Create calculator
calculator = CostCalculator(CloudProvider.AWS)

# Add resources
calculator.add_resource(Resource(
    name="web-server",
    resource_type="ec2.t3.micro",
    quantity=2,
    unit="instance"
))

# Calculate costs
calculator.calculate()
total = calculator.get_total_cost()
print(f"Total: ${total:.2f}/month")
```

## Best Practices

1. **Use free tier** - Maximize free tier usage for development/testing
2. **Right-size instances** - Don't over-provision compute resources
3. **Use reserved instances** - Save up to 75% with 1-3 year commitments
4. **Optimize storage** - Use appropriate storage classes (Standard, IA, Glacier)
5. **Monitor data transfer** - Use CDN to reduce egress costs
6. **Tag resources** - Track costs by project, environment, team

## Limitations

- Pricing data is approximate and may not reflect latest changes
- Reserved instance and spot pricing not included
- Regional pricing variations not fully supported
- Requires manual updates for new resource types

## Roadmap

- [ ] Real-time pricing API integration
- [ ] Reserved instance calculations
- [ ] Spot instance pricing
- [ ] Regional pricing support
- [ ] Cost anomaly detection
- [ ] Budget alerts
- [ ] Historical cost tracking

## License

MIT License - Free for commercial and personal use

## Built with MiMo V2.5

Powered by MiMo V2.5 - AI-powered development assistant
