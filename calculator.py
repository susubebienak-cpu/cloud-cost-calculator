"""
Cloud Cost Calculator - Estimate AWS/GCP/Azure costs from configuration
"""
import json
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from enum import Enum


class CloudProvider(Enum):
    """Supported cloud providers"""
    AWS = "aws"
    GCP = "gcp"
    AZURE = "azure"


@dataclass
class PricingRule:
    """Pricing rule for a resource"""
    resource_type: str
    unit: str  # hour, GB, request, etc.
    price_per_unit: float
    minimum_charge: float = 0.0
    free_tier: float = 0.0


@dataclass
class Resource:
    """Cloud resource configuration"""
    name: str
    resource_type: str
    quantity: float
    unit: str
    region: str = "us-east-1"
    metadata: Dict = field(default_factory=dict)


@dataclass
class CostEstimate:
    """Cost estimate for a resource"""
    resource_name: str
    resource_type: str
    quantity: float
    unit: str
    price_per_unit: float
    subtotal: float
    free_tier_discount: float = 0.0
    total: float = 0.0
    
    def __post_init__(self):
        self.total = max(0, self.subtotal - self.free_tier_discount)


class PricingDatabase:
    """Database of cloud pricing"""
    
    AWS_PRICING = {
        # Compute
        "ec2.t3.micro": PricingRule("ec2.t3.micro", "hour", 0.0104, free_tier=750),
        "ec2.t3.small": PricingRule("ec2.t3.small", "hour", 0.0208),
        "ec2.t3.medium": PricingRule("ec2.t3.medium", "hour", 0.0416),
        "ec2.t3.large": PricingRule("ec2.t3.large", "hour", 0.0832),
        "lambda": PricingRule("lambda", "request", 0.0000002, free_tier=1000000),
        
        # Storage
        "s3.standard": PricingRule("s3.standard", "GB", 0.023, free_tier=5),
        "ebs.gp3": PricingRule("ebs.gp3", "GB", 0.08),
        "rds.db.t3.micro": PricingRule("rds.db.t3.micro", "hour", 0.017, free_tier=750),
        
        # Network
        "data-transfer-out": PricingRule("data-transfer-out", "GB", 0.09, free_tier=100),
        "cloudfront": PricingRule("cloudfront", "GB", 0.085, free_tier=50),
    }
    
    GCP_PRICING = {
        # Compute
        "compute.e2-micro": PricingRule("compute.e2-micro", "hour", 0.0084, free_tier=730),
        "compute.e2-small": PricingRule("compute.e2-small", "hour", 0.0168),
        "compute.e2-medium": PricingRule("compute.e2-medium", "hour", 0.0336),
        "cloud-functions": PricingRule("cloud-functions", "request", 0.0000004, free_tier=2000000),
        
        # Storage
        "cloud-storage.standard": PricingRule("cloud-storage.standard", "GB", 0.020, free_tier=5),
        "persistent-disk.standard": PricingRule("persistent-disk.standard", "GB", 0.04),
        
        # Network
        "network-egress": PricingRule("network-egress", "GB", 0.12, free_tier=1),
    }
    
    AZURE_PRICING = {
        # Compute
        "vm.b1s": PricingRule("vm.b1s", "hour", 0.0104, free_tier=750),
        "vm.b2s": PricingRule("vm.b2s", "hour", 0.0416),
        "functions": PricingRule("functions", "request", 0.0000002, free_tier=1000000),
        
        # Storage
        "blob.standard": PricingRule("blob.standard", "GB", 0.0184, free_tier=5),
        "disk.standard": PricingRule("disk.standard", "GB", 0.05),
        
        # Network
        "bandwidth-out": PricingRule("bandwidth-out", "GB", 0.087, free_tier=15),
    }
    
    @classmethod
    def get_pricing(cls, provider: CloudProvider, resource_type: str) -> Optional[PricingRule]:
        """Get pricing rule for a resource"""
        if provider == CloudProvider.AWS:
            return cls.AWS_PRICING.get(resource_type)
        elif provider == CloudProvider.GCP:
            return cls.GCP_PRICING.get(resource_type)
        elif provider == CloudProvider.AZURE:
            return cls.AZURE_PRICING.get(resource_type)
        return None


class CostCalculator:
    """Calculate cloud costs"""
    
    def __init__(self, provider: CloudProvider, hours_per_month: int = 730):
        self.provider = provider
        self.hours_per_month = hours_per_month
        self.resources: List[Resource] = []
        self.estimates: List[CostEstimate] = []
    
    def add_resource(self, resource: Resource):
        """Add a resource to calculate"""
        self.resources.append(resource)
    
    def calculate(self) -> List[CostEstimate]:
        """Calculate costs for all resources"""
        self.estimates = []
        
        for resource in self.resources:
            estimate = self._calculate_resource(resource)
            if estimate:
                self.estimates.append(estimate)
        
        return self.estimates
    
    def _calculate_resource(self, resource: Resource) -> Optional[CostEstimate]:
        """Calculate cost for a single resource"""
        pricing = PricingDatabase.get_pricing(self.provider, resource.resource_type)
        
        if not pricing:
            print(f"Warning: No pricing found for {resource.resource_type}")
            return None
        
        # Calculate usage
        if pricing.unit == "hour":
            usage = resource.quantity * self.hours_per_month
        else:
            usage = resource.quantity
        
        # Apply free tier
        billable_usage = max(0, usage - pricing.free_tier)
        free_tier_discount = min(usage, pricing.free_tier) * pricing.price_per_unit
        
        # Calculate cost
        subtotal = usage * pricing.price_per_unit
        
        return CostEstimate(
            resource_name=resource.name,
            resource_type=resource.resource_type,
            quantity=usage,
            unit=pricing.unit,
            price_per_unit=pricing.price_per_unit,
            subtotal=subtotal,
            free_tier_discount=free_tier_discount
        )
    
    def get_total_cost(self) -> float:
        """Get total monthly cost"""
        return sum(e.total for e in self.estimates)
    
    def get_breakdown(self) -> Dict[str, float]:
        """Get cost breakdown by resource type"""
        breakdown = {}
        for estimate in self.estimates:
            resource_type = estimate.resource_type
            if resource_type not in breakdown:
                breakdown[resource_type] = 0
            breakdown[resource_type] += estimate.total
        return breakdown


class ConfigParser:
    """Parse configuration files"""
    
    @staticmethod
    def from_json(config_path: str) -> tuple:
        """Parse JSON configuration"""
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        provider = CloudProvider(config.get('provider', 'aws'))
        resources = []
        
        for res_config in config.get('resources', []):
            resource = Resource(
                name=res_config['name'],
                resource_type=res_config['type'],
                quantity=res_config['quantity'],
                unit=res_config.get('unit', 'count'),
                region=res_config.get('region', 'us-east-1'),
                metadata=res_config.get('metadata', {})
            )
            resources.append(resource)
        
        return provider, resources
    
    @staticmethod
    def from_terraform(tf_path: str) -> tuple:
        """Parse Terraform configuration (simplified)"""
        # This is a simplified parser - real implementation would use HCL parser
        resources = []
        provider = CloudProvider.AWS
        
        with open(tf_path, 'r') as f:
            content = f.read()
        
        # Simple regex-based parsing (for demo purposes)
        import re
        
        # Find provider
        provider_match = re.search(r'provider\s+"(\w+)"', content)
        if provider_match:
            provider = CloudProvider(provider_match.group(1))
        
        # Find resources (very simplified)
        resource_pattern = r'resource\s+"([^"]+)"\s+"([^"]+)"'
        for match in re.finditer(resource_pattern, content):
            resource_type = match.group(1)
            resource_name = match.group(2)
            
            # Map Terraform resource types to our pricing types
            mapped_type = ConfigParser._map_terraform_type(resource_type, provider)
            
            if mapped_type:
                resources.append(Resource(
                    name=resource_name,
                    resource_type=mapped_type,
                    quantity=1,
                    unit="count"
                ))
        
        return provider, resources
    
    @staticmethod
    def _map_terraform_type(tf_type: str, provider: CloudProvider) -> Optional[str]:
        """Map Terraform resource type to pricing type"""
        mappings = {
            CloudProvider.AWS: {
                "aws_instance": "ec2.t3.micro",
                "aws_lambda_function": "lambda",
                "aws_s3_bucket": "s3.standard",
                "aws_db_instance": "rds.db.t3.micro",
            },
            CloudProvider.GCP: {
                "google_compute_instance": "compute.e2-micro",
                "google_cloudfunctions_function": "cloud-functions",
                "google_storage_bucket": "cloud-storage.standard",
            },
            CloudProvider.AZURE: {
                "azurerm_virtual_machine": "vm.b1s",
                "azurerm_function_app": "functions",
                "azurerm_storage_account": "blob.standard",
            }
        }
        
        return mappings.get(provider, {}).get(tf_type)


class ReportGenerator:
    """Generate cost reports"""
    
    @staticmethod
    def print_report(calculator: CostCalculator):
        """Print cost report to console"""
        print("\n" + "="*80)
        print(f"CLOUD COST ESTIMATE - {calculator.provider.value.upper()}")
        print("="*80 + "\n")
        
        if not calculator.estimates:
            print("No resources to estimate")
            return
        
        # Resource details
        print(f"{'Resource':<30} {'Type':<20} {'Quantity':<15} {'Cost':<15}")
        print("-"*80)
        
        for estimate in calculator.estimates:
            quantity_str = f"{estimate.quantity:.2f} {estimate.unit}"
            cost_str = f"${estimate.total:.2f}"
            
            print(f"{estimate.resource_name:<30} {estimate.resource_type:<20} "
                  f"{quantity_str:<15} {cost_str:<15}")
            
            if estimate.free_tier_discount > 0:
                print(f"  └─ Free tier discount: -${estimate.free_tier_discount:.2f}")
        
        print("-"*80)
        
        # Breakdown
        breakdown = calculator.get_breakdown()
        if breakdown:
            print("\nCost Breakdown by Resource Type:")
            for resource_type, cost in sorted(breakdown.items(), key=lambda x: x[1], reverse=True):
                print(f"  {resource_type:<30} ${cost:>10.2f}")
        
        # Total
        total = calculator.get_total_cost()
        print("\n" + "="*80)
        print(f"TOTAL MONTHLY COST: ${total:.2f}")
        print(f"ANNUAL COST: ${total * 12:.2f}")
        print("="*80 + "\n")
    
    @staticmethod
    def generate_json(calculator: CostCalculator, output_path: str):
        """Generate JSON report"""
        report = {
            'provider': calculator.provider.value,
            'hours_per_month': calculator.hours_per_month,
            'total_monthly_cost': calculator.get_total_cost(),
            'total_annual_cost': calculator.get_total_cost() * 12,
            'breakdown': calculator.get_breakdown(),
            'resources': [
                {
                    'name': e.resource_name,
                    'type': e.resource_type,
                    'quantity': e.quantity,
                    'unit': e.unit,
                    'price_per_unit': e.price_per_unit,
                    'subtotal': e.subtotal,
                    'free_tier_discount': e.free_tier_discount,
                    'total': e.total
                }
                for e in calculator.estimates
            ]
        }
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"✓ JSON report saved to: {output_path}")


def main():
    """CLI entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Cloud Cost Calculator")
    parser.add_argument('config', help='Configuration file (JSON or Terraform)')
    parser.add_argument('--provider', choices=['aws', 'gcp', 'azure'], 
                       help='Cloud provider (auto-detected from config)')
    parser.add_argument('--hours', type=int, default=730,
                       help='Hours per month (default: 730)')
    parser.add_argument('--json', help='Output JSON report path')
    parser.add_argument('--format', choices=['json', 'terraform'], default='json',
                       help='Config file format')
    
    args = parser.parse_args()
    
    # Parse configuration
    if args.format == 'json':
        provider, resources = ConfigParser.from_json(args.config)
    else:
        provider, resources = ConfigParser.from_terraform(args.config)
    
    # Override provider if specified
    if args.provider:
        provider = CloudProvider(args.provider)
    
    # Calculate costs
    calculator = CostCalculator(provider, args.hours)
    for resource in resources:
        calculator.add_resource(resource)
    
    calculator.calculate()
    
    # Generate reports
    ReportGenerator.print_report(calculator)
    
    if args.json:
        ReportGenerator.generate_json(calculator, args.json)


if __name__ == "__main__":
    main()
