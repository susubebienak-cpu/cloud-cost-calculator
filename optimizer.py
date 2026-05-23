"""
Cost optimization recommendations
"""
from typing import List, Dict
from dataclasses import dataclass
from calculator import CostCalculator, CloudProvider, Resource


@dataclass
class Recommendation:
    """Cost optimization recommendation"""
    resource_name: str
    current_cost: float
    optimized_cost: float
    savings: float
    recommendation: str
    priority: str  # high, medium, low


class CostOptimizer:
    """Generate cost optimization recommendations"""
    
    def __init__(self, calculator: CostCalculator):
        self.calculator = calculator
        self.recommendations: List[Recommendation] = []
    
    def analyze(self) -> List[Recommendation]:
        """Analyze costs and generate recommendations"""
        self.recommendations = []
        
        for estimate in self.calculator.estimates:
            # Check for oversized instances
            if "ec2" in estimate.resource_type or "compute" in estimate.resource_type:
                self._check_instance_size(estimate)
            
            # Check for unused free tier
            if estimate.free_tier_discount == 0 and estimate.total > 0:
                self._check_free_tier_usage(estimate)
            
            # Check for high data transfer costs
            if "transfer" in estimate.resource_type or "bandwidth" in estimate.resource_type:
                self._check_data_transfer(estimate)
            
            # Check for storage optimization
            if "s3" in estimate.resource_type or "storage" in estimate.resource_type:
                self._check_storage_class(estimate)
        
        return sorted(self.recommendations, key=lambda r: r.savings, reverse=True)
    
    def _check_instance_size(self, estimate):
        """Check if instance can be downsized"""
        # Simplified logic - in reality, would need usage metrics
        if estimate.total > 50:  # Arbitrary threshold
            savings = estimate.total * 0.3  # Assume 30% savings
            self.recommendations.append(Recommendation(
                resource_name=estimate.resource_name,
                current_cost=estimate.total,
                optimized_cost=estimate.total - savings,
                savings=savings,
                recommendation=f"Consider downsizing {estimate.resource_type} if CPU/memory usage is low",
                priority="medium"
            ))
    
    def _check_free_tier_usage(self, estimate):
        """Check if free tier is available but not used"""
        # This is a simplified check
        if estimate.total < 10:  # Small cost
            self.recommendations.append(Recommendation(
                resource_name=estimate.resource_name,
                current_cost=estimate.total,
                optimized_cost=0,
                savings=estimate.total,
                recommendation=f"Free tier available for {estimate.resource_type} - consider using it",
                priority="high"
            ))
    
    def _check_data_transfer(self, estimate):
        """Check for high data transfer costs"""
        if estimate.total > 100:
            savings = estimate.total * 0.4
            self.recommendations.append(Recommendation(
                resource_name=estimate.resource_name,
                current_cost=estimate.total,
                optimized_cost=estimate.total - savings,
                savings=savings,
                recommendation="Use CloudFront/CDN to reduce data transfer costs",
                priority="high"
            ))
    
    def _check_storage_class(self, estimate):
        """Check if cheaper storage class can be used"""
        if estimate.total > 20:
            savings = estimate.total * 0.5
            self.recommendations.append(Recommendation(
                resource_name=estimate.resource_name,
                current_cost=estimate.total,
                optimized_cost=estimate.total - savings,
                savings=savings,
                recommendation="Consider using infrequent access or archive storage class",
                priority="medium"
            ))
    
    def print_recommendations(self):
        """Print optimization recommendations"""
        if not self.recommendations:
            print("\n✓ No optimization recommendations - costs are already optimized!\n")
            return
        
        print("\n" + "="*80)
        print("COST OPTIMIZATION RECOMMENDATIONS")
        print("="*80 + "\n")
        
        total_savings = sum(r.savings for r in self.recommendations)
        
        for i, rec in enumerate(self.recommendations, 1):
            priority_icon = {
                "high": "🔴",
                "medium": "🟡",
                "low": "🟢"
            }.get(rec.priority, "⚪")
            
            print(f"{i}. {priority_icon} {rec.resource_name}")
            print(f"   Current cost: ${rec.current_cost:.2f}/month")
            print(f"   Optimized cost: ${rec.optimized_cost:.2f}/month")
            print(f"   Potential savings: ${rec.savings:.2f}/month (${rec.savings * 12:.2f}/year)")
            print(f"   Recommendation: {rec.recommendation}")
            print()
        
        print("="*80)
        print(f"TOTAL POTENTIAL SAVINGS: ${total_savings:.2f}/month (${total_savings * 12:.2f}/year)")
        print("="*80 + "\n")


class CostComparator:
    """Compare costs across cloud providers"""
    
    @staticmethod
    def compare(resources: List[Resource]) -> Dict[str, float]:
        """Compare costs across AWS, GCP, and Azure"""
        results = {}
        
        for provider in CloudProvider:
            calculator = CostCalculator(provider)
            for resource in resources:
                calculator.add_resource(resource)
            calculator.calculate()
            results[provider.value] = calculator.get_total_cost()
        
        return results
    
    @staticmethod
    def print_comparison(results: Dict[str, float]):
        """Print cost comparison"""
        print("\n" + "="*80)
        print("CLOUD PROVIDER COST COMPARISON")
        print("="*80 + "\n")
        
        sorted_results = sorted(results.items(), key=lambda x: x[1])
        
        for provider, cost in sorted_results:
            print(f"{provider.upper():<15} ${cost:>10.2f}/month  (${cost * 12:>10.2f}/year)")
        
        if len(sorted_results) > 1:
            cheapest = sorted_results[0][1]
            most_expensive = sorted_results[-1][1]
            savings = most_expensive - cheapest
            savings_pct = (savings / most_expensive) * 100
            
            print(f"\nPotential savings by choosing {sorted_results[0][0].upper()}: "
                  f"${savings:.2f}/month ({savings_pct:.1f}%)")
        
        print("="*80 + "\n")


def main():
    """CLI for optimization tools"""
    import argparse
    from calculator import ConfigParser
    
    parser = argparse.ArgumentParser(description="Cloud cost optimization")
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Optimize command
    opt_parser = subparsers.add_parser('optimize', help='Get optimization recommendations')
    opt_parser.add_argument('config', help='Configuration file')
    opt_parser.add_argument('--provider', choices=['aws', 'gcp', 'azure'])
    
    # Compare command
    cmp_parser = subparsers.add_parser('compare', help='Compare costs across providers')
    cmp_parser.add_argument('config', help='Configuration file')
    
    args = parser.parse_args()
    
    if args.command == 'optimize':
        provider, resources = ConfigParser.from_json(args.config)
        if args.provider:
            provider = CloudProvider(args.provider)
        
        calculator = CostCalculator(provider)
        for resource in resources:
            calculator.add_resource(resource)
        calculator.calculate()
        
        optimizer = CostOptimizer(calculator)
        optimizer.analyze()
        optimizer.print_recommendations()
    
    elif args.command == 'compare':
        _, resources = ConfigParser.from_json(args.config)
        results = CostComparator.compare(resources)
        CostComparator.print_comparison(results)


if __name__ == "__main__":
    main()
