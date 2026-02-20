"""Example 01: Order Processing System.

Complete order processing with validation, pricing, and persistence.

Run: python -m examples.03-real-world.01_order_processing
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Domain Models
# ============================================================================


class Product:
    """Product entity."""

    def __init__(self, id: str, name: str, price: float):
        self.id = id
        self.name = name
        self.price = price


class Order:
    """Order entity."""

    def __init__(self, id: str, items: List[dict], total: float):
        self.id = id
        self.items = items
        self.total = total


# ============================================================================
# Configuration Layer (SINGLETON)
# ============================================================================


class AppConfig:
    """Application configuration."""

    def __init__(self):
        self.tax_rate = 0.08
        self.min_order = 10.0
        print('[Config] Loaded')


# ============================================================================
# Data Layer (TRANSIENT)
# ============================================================================


class ProductRepository:
    """Product repository."""

    def __init__(self):
        self._products = {
            'P001': Product('P001', 'Laptop', 999.99),
            'P002': Product('P002', 'Mouse', 29.99),
            'P003': Product('P003', 'Keyboard', 79.99),
        }

    def find_by_id(self, product_id: str) -> Result[str, Product]:
        """Find product by ID."""
        product = self._products.get(product_id)
        if product:
            return Success(value=product)
        return Failure(error=f'Product {product_id} not found')


class OrderRepository:
    """Order repository."""

    def __init__(self):
        self._orders = {}
        self._next_id = 1

    def save(self, order: Order) -> Result[str, Order]:
        """Save order."""
        self._orders[order.id] = order
        return Success(value=order)

    def generate_id(self) -> str:
        """Generate new order ID."""
        order_id = f'ORD{self._next_id:04d}'
        self._next_id += 1
        return order_id


# ============================================================================
# Service Layer
# ============================================================================


class PricingService:
    """Pricing service with tax calculation."""

    def __init__(self, config: Inject[AppConfig]):
        self.config = config

    def calculate_total(self, subtotal: float) -> float:
        """Calculate total with tax."""
        return subtotal * (1 + self.config.tax_rate)


class ValidationService:
    """Order validation service."""

    def __init__(self, config: Inject[AppConfig]):
        self.config = config

    def validate_order(self, items: List[dict], subtotal: float) -> Result[str, bool]:
        """Validate order."""
        if not items:
            return Failure(error='Order must have at least one item')
        if subtotal < self.config.min_order:
            return Failure(error=f'Minimum order is ${self.config.min_order}')
        return Success(value=True)


class OrderService:
    """Order processing service."""

    def __init__(
        self,
        product_repo: Inject[ProductRepository],
        order_repo: Inject[OrderRepository],
        pricing: Inject[PricingService],
        validation: Inject[ValidationService],
    ):
        self.product_repo = product_repo
        self.order_repo = order_repo
        self.pricing = pricing
        self.validation = validation

    def create_order(self, items: List[dict]) -> Result[str, Order]:
        """Create and process order."""
        # Resolve products
        order_items = []
        subtotal = 0.0

        for item in items:
            product_result = self.product_repo.find_by_id(item['product_id'])
            if product_result.is_failure():
                return Failure(error=product_result.error)

            product = product_result.unwrap()
            quantity = item['quantity']
            line_total = product.price * quantity

            order_items.append(
                {
                    'product_id': product.id,
                    'name': product.name,
                    'price': product.price,
                    'quantity': quantity,
                    'total': line_total,
                }
            )
            subtotal += line_total

        # Validate
        validation_result = self.validation.validate_order(order_items, subtotal)
        if validation_result.is_failure():
            return Failure(error=validation_result.error)

        # Calculate total
        total = self.pricing.calculate_total(subtotal)

        # Save order
        order_id = self.order_repo.generate_id()
        order = Order(id=order_id, items=order_items, total=total)

        return self.order_repo.save(order)


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Run order processing example."""
    print('=' * 70)
    print('Example 01: Order Processing System')
    print('=' * 70)
    print()

    # Setup DI container
    injector = Injector()
    injector.register(AppConfig, scope=Scope.SINGLETON)
    injector.register(ProductRepository, scope=Scope.TRANSIENT)
    injector.register(OrderRepository, scope=Scope.SINGLETON)
    injector.register(PricingService)
    injector.register(ValidationService)
    injector.register(OrderService)

    order_service = injector.resolve(OrderService)
    print()

    # Test case 1: Successful order
    print('Test Case 1: Valid order')
    items = [
        {'product_id': 'P001', 'quantity': 1},
        {'product_id': 'P002', 'quantity': 2},
    ]
    result = order_service.create_order(items)
    if result.is_success():
        order = result.unwrap()
        print(f'  [OK] Order {order.id} created')
        print(f'       Items: {len(order.items)}')
        print(f'       Total: ${order.total:.2f}')
    print()

    # Test case 2: Invalid product
    print('Test Case 2: Invalid product ID')
    items = [{'product_id': 'P999', 'quantity': 1}]
    result = order_service.create_order(items)
    if result.is_failure():
        print(f'  [ERR] {result.error}')
    print()

    # Test case 3: Empty order
    print('Test Case 3: Empty order')
    result = order_service.create_order([])
    if result.is_failure():
        print(f'  [ERR] {result.error}')
    print()

    print('=' * 70)
    print('[OK] Example completed!')
    print('=' * 70)
    print()
    print('Key Takeaways:')
    print('  - Clean separation: Config, Data, Service layers')
    print('  - SINGLETON for shared resources (Config, OrderRepo)')
    print('  - TRANSIENT for stateless/per-operation services')
    print('  - Result type for explicit error handling')
    print('  - DI enables easy testing and flexibility')
    print('=' * 70)


if __name__ == '__main__':
    main()
