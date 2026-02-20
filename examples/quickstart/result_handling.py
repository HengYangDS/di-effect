"""
Example 3: Result Type for Error Handling

This example demonstrates the Result type for explicit error handling:
- Ok(value) for success cases
- Err(error) for failure cases
- Pattern matching and method chaining
- Avoiding exceptions for control flow
"""

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure as Err
from di_effect_core.result.outcomes import Success as Ok

# ============================================================================
# Basic Result Usage
# ============================================================================


def divide(a: int, b: int) -> Result[str, float]:
    """
    Divide two numbers.

    Returns:
        Ok(result) if successful
        Err(message) if division by zero
    """
    if b == 0:
        return Err('Division by zero')
    return Ok(a / b)


def example_basic_result():
    """Demonstrate basic Result usage."""

    print('\n' + '=' * 70)
    print('Example: Basic Result Usage')
    print('=' * 70)
    print()

    # Success case
    print('Success case: divide(10, 2)')
    result = divide(10, 2)
    print(f'  Result: {result}')
    print(f'  Is Ok: {result.is_success()}')
    print(f'  Is Err: {result.is_failure()}')
    if result.is_success():
        print(f'  Value: {result.unwrap()}')
    print()

    # Error case
    print('Error case: divide(10, 0)')
    result = divide(10, 0)
    print(f'  Result: {result}')
    print(f'  Is Ok: {result.is_success()}')
    print(f'  Is Err: {result.is_failure()}')
    if result.is_failure():
        print(f'  Error: {result.error}')
    print()


# ============================================================================
# Result Checking with .is_success() / .is_failure()
# ============================================================================


def example_pattern_matching():
    """Demonstrate checking Result with .is_success() and .is_failure()."""

    print('=' * 70)
    print('Example: Result Checking')
    print('=' * 70)
    print()

    results = [
        divide(10, 2),
        divide(20, 4),
        divide(10, 0),
    ]

    for i, result in enumerate(results, 1):
        print(f'Result {i}:')
        if result.is_success():
            print(f'  [OK] Success: {result.unwrap()}')
        else:
            print(f'  [ERR] Error: {result.error}')
    print()


# ============================================================================
# Result Chaining
# ============================================================================


def parse_int(s: str) -> Result[str, int]:
    """Parse string to int."""
    try:
        return Ok(int(s))
    except ValueError:
        return Err(f"Cannot parse '{s}' as integer")


def validate_positive(n: int) -> Result[str, int]:
    """Validate number is positive."""
    if n > 0:
        return Ok(n)
    return Err(f'Number {n} is not positive')


def example_result_chaining():
    """Demonstrate chaining Result operations."""

    print('=' * 70)
    print('Example: Result Chaining')
    print('=' * 70)
    print()

    def process(input_str: str) -> Result[str, int]:
        """Parse and validate in one chain."""
        return (
            parse_int(input_str)
            .flat_map(validate_positive)
            .map(lambda n: n * 2)  # Double the value
        )

    test_inputs = ['10', '0', 'abc', '-5']

    for input_str in test_inputs:
        result = process(input_str)
        print(f"Input: '{input_str}'")
        if result.is_success():
            print(f'  [OK] Result: {result.unwrap()}')
        else:
            print(f'  [ERR] Error: {result.error}')
    print()


# ============================================================================
# Real-World Example: User Registration
# ============================================================================


class User:
    """User model."""

    def __init__(self, username: str, email: str):
        self.username = username
        self.email = email

    def __repr__(self):
        return f"User(username='{self.username}', email='{self.email}')"


def validate_username(username: str) -> Result[str, str]:
    """Validate username."""
    if len(username) < 3:
        return Err('Username too short (min 3 characters)')
    if len(username) > 20:
        return Err('Username too long (max 20 characters)')
    if not username.isalnum():
        return Err('Username must be alphanumeric')
    return Ok(username)


def validate_email(email: str) -> Result[str, str]:
    """Validate email."""
    if '@' not in email:
        return Err('Invalid email: missing @')
    if '.' not in email.split('@')[1]:
        return Err('Invalid email: missing domain extension')
    return Ok(email)


def create_user(username: str, email: str) -> Result[str, User]:
    """
    Create user with validation.

    Returns Ok(user) if all validations pass, Err(message) otherwise.
    """
    # Validate username
    username_result = validate_username(username)
    if username_result.is_failure():
        return Err(username_result.error)

    # Validate email
    email_result = validate_email(email)
    if email_result.is_failure():
        return Err(email_result.error)

    # Create user
    user = User(username_result.unwrap(), email_result.unwrap())
    return Ok(user)


def example_user_registration():
    """Demonstrate real-world Result usage."""

    print('=' * 70)
    print('Example: User Registration (Real-World)')
    print('=' * 70)
    print()

    test_cases = [
        ('john', 'john@example.com'),  # Valid
        ('ab', 'valid@example.com'),  # Username too short
        ('verylongusername123', 'valid@example.com'),  # Username too long
        ('john123', 'invalid-email'),  # Invalid email
        ('alice', 'alice@example.com'),  # Valid
    ]

    for username, email in test_cases:
        print(f"Registering: username='{username}', email='{email}'")
        result = create_user(username, email)

        if result.is_success():
            print(f'  [OK] Success: {result.unwrap()}')
        else:
            print(f'  [ERR] Error: {result.error}')
        print()


# ============================================================================
# Helper Methods
# ============================================================================


def example_helper_methods():
    """Demonstrate Result helper methods."""

    print('=' * 70)
    print('Example: Result Helper Methods')
    print('=' * 70)
    print()

    result_ok = divide(10, 2)
    result_err = divide(10, 0)

    print('Helper Methods on Success:')
    print(f'  .unwrap(): {result_ok.unwrap()}')
    print(f'  .fold(lambda e: 0, lambda v: v): {result_ok.fold(lambda e: 0, lambda v: v)}')
    print(f'  .map(lambda x: x * 2): {result_ok.map(lambda x: x * 2)}')
    print()

    print('Helper Methods on Failure:')
    print(f'  .fold(lambda e: 0, lambda v: v): {result_err.fold(lambda e: 0, lambda v: v)}')
    print(f'  .error: {result_err.error}')
    print(f'  .map(lambda x: x * 2): {result_err.map(lambda x: x * 2)}')  # No-op on Failure
    print()


# ============================================================================
# Main
# ============================================================================


def main():
    """Run all Result examples."""

    print('\n' + '=' * 70)
    print('Example 3: Result Type for Error Handling')
    print('=' * 70)

    example_basic_result()
    example_pattern_matching()
    example_result_chaining()
    example_user_registration()
    example_helper_methods()

    print('=' * 70)
    print('Key Takeaways:')
    print('=' * 70)
    print('1. Result[E, T] makes errors explicit in type signatures')
    print('2. Ok(value) for success, Err(error) for failure')
    print('3. Use .is_success()/.is_failure() to check and .unwrap() to extract')
    print('4. Chain operations with .map() and .flat_map()')
    print('5. Avoid exceptions for expected error cases')
    print('=' * 70)


if __name__ == '__main__':
    main()
