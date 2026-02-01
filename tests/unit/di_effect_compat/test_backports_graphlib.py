import pytest
from graphlib import CycleError
from graphlib import TopologicalSorter


def test_graphlib_import_path_orders_dependencies():
    sorter = TopologicalSorter()
    sorter.add('a', 'b')
    order = list(sorter.static_order())

    assert order.index('b') < order.index('a')


def test_graphlib_import_path_cycle_error():
    sorter = TopologicalSorter()
    sorter.add('a', 'b')
    sorter.add('b', 'a')

    with pytest.raises(CycleError):
        list(sorter.static_order())
