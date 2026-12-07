import sys
import unittest

from peat_mos.pmtiles import _hilbert


class _DistanceFromPointCase:
    def __init__(self, order: int, x: int, y: int, expected: int) -> None:
        self.order = order
        self.x = x
        self.y = y
        self.expected = expected


CASES = [
    (
        "order_0_x0_y0",
        _DistanceFromPointCase(order=0, x=0, y=0, expected=0),
    ),
    # The order-2 curve, x across and y up, numbered by distance:
    #
    #   y=3   5───6   9──10
    #         │   │   │   │
    #   y=2   4   7───8  11
    #         │           │
    #   y=1   3───2  13──12
    #             │   │
    #   y=0   0───1  14──15
    #        x=0 x=1 x=2 x=3
    #
    (
        "order_2_x0_y0",
        _DistanceFromPointCase(order=2, x=0, y=0, expected=0),
    ),
    (
        "order_2_x1_y0",
        _DistanceFromPointCase(order=2, x=1, y=0, expected=1),
    ),
    (
        "order_2_x1_y1",
        _DistanceFromPointCase(order=2, x=1, y=1, expected=2),
    ),
    (
        "order_2_x0_y1",
        _DistanceFromPointCase(order=2, x=0, y=1, expected=3),
    ),
    (
        "order_2_x0_y2",
        _DistanceFromPointCase(order=2, x=0, y=2, expected=4),
    ),
    (
        "order_2_x0_y3",
        _DistanceFromPointCase(order=2, x=0, y=3, expected=5),
    ),
    (
        "order_2_x1_y3",
        _DistanceFromPointCase(order=2, x=1, y=3, expected=6),
    ),
    (
        "order_2_x1_y2",
        _DistanceFromPointCase(order=2, x=1, y=2, expected=7),
    ),
    (
        "order_2_x2_y2",
        _DistanceFromPointCase(order=2, x=2, y=2, expected=8),
    ),
    (
        "order_2_x2_y3",
        _DistanceFromPointCase(order=2, x=2, y=3, expected=9),
    ),
    (
        "order_2_x3_y3",
        _DistanceFromPointCase(order=2, x=3, y=3, expected=10),
    ),
    (
        "order_2_x3_y2",
        _DistanceFromPointCase(order=2, x=3, y=2, expected=11),
    ),
    (
        "order_2_x3_y1",
        _DistanceFromPointCase(order=2, x=3, y=1, expected=12),
    ),
    (
        "order_2_x2_y1",
        _DistanceFromPointCase(order=2, x=2, y=1, expected=13),
    ),
    (
        "order_2_x2_y0",
        _DistanceFromPointCase(order=2, x=2, y=0, expected=14),
    ),
    (
        "order_2_x3_y0",
        _DistanceFromPointCase(order=2, x=3, y=0, expected=15),
    ),
    (
        "order_31_xmax_y0",
        _DistanceFromPointCase(
            order=31, x=2**31 - 1, y=0, expected=4611686018427387903
        ),
    ),
]


class TestDistanceFromPoint(unittest.TestCase):
    def test_distance_from_point(self) -> None:
        for case_id, case in CASES:
            with self.subTest(case_id):
                self.assertEqual(
                    _hilbert.distance_from_point(case.order, case.x, case.y),
                    case.expected,
                )


if __name__ == "__main__":
    result = unittest.main()
    sys.exit(0 if result.wasSuccessful() else 1)
