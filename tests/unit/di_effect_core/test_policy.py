"""Tests for policy engine primitives."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.diagnostics.validation import issue
from di_effect_core.policy.context import PolicyContext
from di_effect_core.policy.decorators import policy_rule
from di_effect_core.policy.engine import PolicyEngine
from di_effect_core.policy.expectations import PolicyExpectation
from di_effect_core.policy.expectations import expectation_rules
from di_effect_core.policy.rule import PolicyRule

# ============================================================================
# Tests
# ============================================================================


def test_policy_engine_scope_filtering() -> None:
    def pipeline_rule(ctx: object) -> object:
        return [issue('pipeline')]

    def step_rule(ctx: object) -> object:
        return [issue('step')]

    engine = PolicyEngine(
        [
            PolicyRule(name='pipeline', scopes=('pipeline',), handler=pipeline_rule),
            PolicyRule(name='step', scopes=('step',), handler=step_rule),
        ]
    )

    pipeline_ctx = PolicyContext(data={}, scope='pipeline')
    assert [item.message for item in engine.evaluate(pipeline_ctx)] == ['pipeline']

    step_ctx = PolicyContext(data={}, scope='step')
    assert [item.message for item in engine.evaluate(step_ctx)] == ['step']

    any_ctx = PolicyContext(data={}, scope=None)
    messages = [item.message for item in engine.evaluate(any_ctx)]
    assert 'pipeline' in messages
    assert 'step' in messages


def test_policy_engine_priority_ordering() -> None:
    engine = PolicyEngine()
    engine.register(PolicyRule(name='low', handler=lambda ctx: [issue('low')]), priority=0)
    engine.register(PolicyRule(name='high', handler=lambda ctx: [issue('high')]), priority=10)
    context = PolicyContext(data={}, scope=None)
    assert [item.message for item in engine.evaluate(context)] == ['high', 'low']


def test_policy_context_get_default() -> None:
    context = PolicyContext(data={'a': 1})
    assert context.get('a') == 1
    assert context.get('missing', 3) == 3


def test_policy_rule_applies_and_evaluate() -> None:
    rule = PolicyRule(name='any', scopes=(), handler=lambda ctx: [])
    assert rule.applies('scope') is True
    context = PolicyContext(data={}, scope='other')
    assert rule.evaluate(context) == ()


def test_policy_engine_unregister_clear_and_snapshot() -> None:
    engine = PolicyEngine()
    rule_a = PolicyRule(name='a', handler=lambda ctx: [])
    rule_b = PolicyRule(name='b', handler=lambda ctx: [])
    engine.register(rule_a, priority=10)
    engine.register(rule_b, priority=0)
    snapshot = engine.snapshot()
    assert snapshot[0] == rule_a
    engine.unregister(rule_a)
    assert rule_a not in engine.snapshot()
    engine.clear()
    assert engine.snapshot() == ()


def test_policy_rule_decorator_builds_rule() -> None:
    @policy_rule('demo', scopes=('scope',))
    def handler(ctx: object) -> object:
        return [issue('ok')]

    assert handler.name == 'demo'
    assert handler.scopes == ('scope',)
    assert [item.message for item in handler.evaluate(PolicyContext(data={}, scope='scope'))] == [
        'ok'
    ]


def test_policy_expectation_builds_rule_issue_when_unsatisfied() -> None:
    expectation = PolicyExpectation(
        name='demo.expectation',
        predicate=lambda ctx: bool(ctx.get('ok')),
        message=lambda ctx: 'expected ok flag',
        code='demo.code',
        path=('demo',),
        meta={'source': 'test'},
        level='error',
    )

    [rule] = expectation_rules((expectation,))
    [issue_item] = rule.evaluate(PolicyContext(data={'ok': False}))

    assert rule.name == 'demo.expectation'
    assert issue_item.message == 'expected ok flag'
    assert issue_item.code == 'demo.code'
    assert issue_item.path == ('demo',)
    assert issue_item.meta == {'source': 'test'}
    assert issue_item.level == 'error'
    assert issue_item.key == 'demo.expectation'


def test_policy_expectation_emits_no_issue_when_satisfied() -> None:
    expectation = PolicyExpectation(
        name='demo.expectation',
        predicate=lambda ctx: bool(ctx.get('ok')),
        message=lambda ctx: 'expected ok flag',
    )

    assert expectation.evaluate(PolicyContext(data={'ok': True})) == ()
