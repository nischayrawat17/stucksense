import numpy as np

from stucksense.env.grid import Grid

# tiny.map        cols 0123
#   row 0          .@..
#   row 1          .T.G
#   row 2          S..@


def test_parse_dimensions_and_blocked():
    g = Grid.from_file("maps/test/tiny.map")
    assert (g.height, g.width) == (3, 4)
    assert (~g.free).sum() == 3
    assert g.free[2, 0] and g.free[1, 3]  # 'S' and 'G' count as free


def test_neighbors_corner_edge_blocked():
    g = Grid.from_file("maps/test/room5.map")
    assert set(g.neighbors[g.index(0, 0)]) == {g.index(1, 0), g.index(0, 1)}
    assert set(g.neighbors[g.index(0, 2)]) == {g.index(0, 1), g.index(0, 3), g.index(1, 2)}
    assert len(g.neighbors[g.index(2, 2)]) == 4
    t = Grid.from_file("maps/test/tiny.map")
    assert t.neighbors[t.index(0, 1)] == ()  # blocked cell has none
    assert set(t.neighbors[t.index(0, 0)]) == {t.index(1, 0)}  # (0,1) blocked


def test_index_roundtrip():
    g = Grid.from_file("maps/test/room5.map")
    assert g.coords(g.index(3, 4)) == (3, 4)


def test_bfs_room_by_hand():
    g = Grid.from_file("maps/test/room5.map")
    d = g.dist(g.index(2, 2)).reshape(5, 5)
    expected = np.array(
        [
            [4, 3, 2, 3, 4],
            [3, 2, 1, 2, 3],
            [2, 1, 0, 1, 2],
            [3, 2, 1, 2, 3],
            [4, 3, 2, 3, 4],
        ]
    )
    np.testing.assert_array_equal(d, expected)
    assert g.dist(g.index(2, 2)) is g.dist(g.index(2, 2))  # cached


def test_bfs_detour_and_unreachable():
    t = Grid.from_file("maps/test/tiny.map")
    d = t.dist(t.index(0, 0)).reshape(3, 4)
    # (0,2) must go around the T: (0,2)->(1,2)->(2,2)->(2,1)->(2,0)->(1,0)->(0,0)
    assert d[0, 2] == 6
    assert d[0, 1] == t.unreachable  # blocked


def test_largest_component():
    free = np.array([[1, 0, 1], [1, 0, 1], [1, 0, 0]], dtype=bool)
    g = Grid(free)
    assert list(g.largest_component()) == [0, 3, 6]


def test_warehouse_loads():
    g = Grid.from_file("maps/warehouse-10-20-10-2-1.map")
    assert (g.height, g.width) == (63, 161)
    assert len(g.largest_component()) == g.free.sum()  # warehouse is one region
