"""Real-World Example: User Order Processing.

Demonstrates a realistic scenario combining DI, Result types, and scopes.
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
# Configuration (SINGLETON)
# ============================================================================


class AppConfig:
    """Application configuration (shared across the app)."""

    def __init__(self):
        self.tax_rate = 0.1
        self.min_order_amount = 10.0
        self.max_items_per_order = 100
        print('[Config] Initialized (SINGLETON)')


# ============================================================================
# Data Access Layer (TRANSIENT)
# ============================================================================


class ProductRepository:
    """Product data access (new instance per resolution)."""

    def __init__(self):
        self.products = {
            'P001': {'id': 'P001', 'name': 'Laptop', 'price': 999.99},
            'P002': {'id': 'P002', 'name': 'Mouse', 'price': 29.99},
            'P003': {'id': 'P003', 'name': 'Keyboard', 'price': 79.99},
        }
        print('[ProductRepo] Created (TRANSIENT)')

    def find_by_id(self, product_id: str) -> Result[str, dict]:
        """Find product by ID."""
        product = self.products.get(product_id)
        if product:
            return Success(product)
        return Failure(f'Product {product_id} not found')


class OrderRepository:
    """Order data access (new instance per resolution)."""

    def __init__(self):
        self.orders = {}
        self.next_id = 1
        print('[OrderRepo] Created (TRANSIENT)')

    def save(self, order: dict) -> Result[str, dict]:
        """Save order to database."""
        order_id = f'ORD{self.next_id:04d}'
        self.next_id += 1
        order['id'] = order_id
        self.orders[order_id] = order
        return Success(order)


# ============================================================================
# Business Logic Layer
# ============================================================================


class PricingService:
    """Calculate prices with tax."""

    def __init__(self, config: Inject[AppConfig]):
        self.config = config
        print('[PricingService] Created')

    def calculate_total(self, subtotal: float) -> float:
        """Calculate total with tax."""
        return subtotal * (1 + self.config.tax_rate)


class OrderValidationService:
    """Validate order business rules."""

    def __init__(self, config: Inject[AppConfig]):
        self.config = config
        print('[OrderValidation] Created')

    def validate_items(self, items: List[dict]) -> Result[str, bool]:
        """Validate order items."""
        if not items:
            return Failure('Order must have at least one item')
        if len(items) > self.config.max_items_per_order:
            return Failure(f'Order cannot exceed {self.config.max_items_per_order} items')
        return Success(True)

    def validate_amount(self, amount: float) -> Result[str, bool]:
        """Validate order amount."""
        if amount < self.config.min_order_amount:
            return Failure(f'Minimum order amount is ${self.config.min_order_amount}')
        return Success(True)


class OrderService:
    """Main order processing service."""

    def __init__(
        self,
        product_repo: Inject[ProductRepository],
        order_repo: Inject[OrderRepository],
        pricing: Inject[PricingService],
        validation: Inject[OrderValidationService],
    ):
        self.product_repo = product_repo
        self.order_repo = order_repo
        self.pricing = pricing
        self.validation = validation
        print('[OrderService] Created')

    def create_order(self, customer_id: str, items: List[dict]) -> Result[str, dict]:
        """Create and process an order."""
        # Step 1: Validate items count
        validation_result = self.validation.validate_items(items)
        if validation_result.is_failure():
            return Failure(validation_result.error)

        # Step 2: Resolve products and calculate subtotal
        order_items = []
        subtotal = 0.0

        for item in items:
            product_result = self.product_repo.find_by_id(item['product_id'])
            if product_result.is_failure():
                return Failure(product_result.error)

            product = product_result.unwrap()
            quantity = item['quantity']
            line_total = product['price'] * quantity

            order_items.append(
                {
                    'product_id': product['id'],
                    'name': product['name'],
                    'price': product['price'],
                    'quantity': quantity,
                    'total': line_total,
                }
            )
            subtotal += line_total

        # Step 3: Validate amount
        amount_validation = self.validation.validate_amount(subtotal)
        if amount_validation.is_failure():
            return Failure(amount_validation.error)

        # Step 4: Calculate total with tax
        total = self.pricing.calculate_total(subtotal)

        # Step 5: Save order
        order = {
            'customer_id': customer_id,
            'items': order_items,
            'subtotal': subtotal,
            'tax': total - subtotal,
            'total': total,
        }

        return self.order_repo.save(order)


# ============================================================================
# Examples
# ============================================================================


def example_successful_order():
    """Demonstrate successful order processing."""

    print('=' * 70)
    print('Example 1: Successful Order')
    print('=' * 70)
    print()

    injector = Injector()
    injector.register(AppConfig, scope=Scope.SINGLETON)
    injector.register(ProductRepository, scope=Scope.TRANSIENT)
    injector.register(OrderRepository, scope=Scope.TRANSIENT)
    injector.register(PricingService)
    injector.register(OrderValidationService)
    injector.register(OrderService)

    print('Creating order service...')
    order_service = injector.resolve(OrderService)
    print()

    items = [
        {'product_id': 'P001', 'quantity': 1},
        {'product_id': 'P002', 'quantity': 2},
    ]

    print('Processing order...')
    result = order_service.create_order('CUST001', items)

    if result.is_success():
        order = result.unwrap()
        print(f'[OK] Order created: {order["id"]}')
        print(f'  Customer: {order["customer_id"]}')
        print(f'  Items: {len(order["items"])}')
        print(f'  Subtotal: ${order["subtotal"]:.2f}')
        print(f'  Tax: ${order["tax"]:.2f}')
        print(f'  Total: ${order["total"]:.2f}')
    else:
        print(f'[ERR] Order failed: {result.error}')
    print()


def example_validation_errors():
    """Demonstrate validation error handling."""

    print('=' * 70)
    print('Example 2: Validation Errors')
    print('=' * 70)
    print()

    injector = Injector()
    injector.register(AppConfig, scope=Scope.SINGLETON)
    injector.register(ProductRepository, scope=Scope.TRANSIENT)
    injector.register(OrderRepository, scope=Scope.TRANSIENT)
    injector.register(PricingService)
    injector.register(OrderValidationService)
    injector.register(OrderService)

    order_service = injector.resolve(OrderService)

    # Test case 1: Empty items
    print('Case 1: Empty order')
    result = order_service.create_order('CUST001', [])
    if result.is_failure():
        print(f'[ERR] Error: {result.error}')
    print()

    # Test case 2: Invalid product
    print('Case 2: Invalid product ID')
    result = order_service.create_order('CUST001', [{'product_id': 'P999', 'quantity': 1}])
    if result.is_failure():
        print(f'[ERR] Error: {result.error}')
    print()

    # Test case 3: Amount too low
    print('Case 3: Order amount too low')
    result = order_service.create_order('CUST001', [{'product_id': 'P002', 'quantity': 1}])
    if result.is_failure():
        print(f'[ERR] Error: {result.error}')
    else:
        order = result.unwrap()
        print(f'[OK] Order created: {order["id"]} (total: ${order["total"]:.2f})')
    print()


def example_singleton_vs_transient():
    """Demonstrate SINGLETON vs TRANSIENT behavior."""

    print('=' * 70)
    print('Example 3: SINGLETON vs TRANSIENT Scopes')
    print('=' * 70)
    print()

    injector = Injector()
    injector.register(AppConfig, scope=Scope.SINGLETON)
    injector.register(ProductRepository, scope=Scope.TRANSIENT)

    print('Resolving AppConfig (SINGLETON) twice:')
    config1 = injector.resolve(AppConfig)
    config2 = injector.resolve(AppConfig)
    print(f'  Same instance? {config1 is config2}')
    print()

    print('Resolving ProductRepository (TRANSIENT) twice:')
    repo1 = injector.resolve(ProductRepository)
    repo2 = injector.resolve(ProductRepository)
    print(f'  Same instance? {repo1 is repo2}')
    print()


# ============================================================================
# Main
# ============================================================================


def main():
    """Run all real-world examples."""
    print()
    print('+' + '=' * 68 + '+')
    print('|' + ' ' * 18 + 'Real-World Example' + ' ' * 31 + '|')
    print('|' + ' ' * 18 + 'Order Processing' + ' ' * 33 + '|')
    print('+' + '=' * 68 + '+')
    print()

    example_successful_order()
    example_validation_errors()
    example_singleton_vs_transient()

    print('=' * 70)
    print('Key Takeaways:')
    print('=' * 70)
    print('1. DI enables clean separation of concerns')
    print('2. Result type makes error handling explicit')
    print('3. SINGLETON for shared state (config, cache)')
    print('4. TRANSIENT for stateful services (repositories)')
    print('5. Services compose naturally through constructor injection')
    print('=' * 70)


if __name__ == '__main__':
    main()
