"""Offline checks for surfaces inspected at arm's length. Run after workshop.py."""

import json
import unittest
from collections import Counter

import geo as g
from craft import china_plate, goblet, washstand
from rooms import kitchen
from grounds import gate_arch
from house import front_steps, stair


def watertight(test, faces):
    edges = Counter()
    volume = 0
    for points in faces:
        ring = [tuple(round(c, 6) for c in p) for p in points]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            test.assertNotEqual(a, b)
            edges[a, b] += 1
        for a, b in zip(points[1:], points[2:]):
            normal = g.cross(a, b)
            volume += sum(x * y for x, y in zip(points[0], normal)) / 6.0
    test.assertGreater(len(edges), 0)
    test.assertGreater(volume, 0)
    # Every edge also appears in the opposite direction, including the inside of a lip.
    for (a, b), n in edges.items():
        test.assertEqual(n, edges[b, a], (a, b))


class Approach(unittest.TestCase):
    def test_rail(self):
        with g.local(name="GateTest"):
            gate_arch([(-.3, 1.92), (0, 2.03), (.3, 1.97)])
            watertight(self, [f[0] for f in g.zones[g.zone]["iron"]])

    def test_porch(self):
        with g.local(name="StepsTest"):
            front_steps(0, 0, 1, 3.89)
            mats = g.zones[g.zone]
            watertight(self, [f[0] for f in mats["ivory"]])
            for points, normals, *_ in mats["brick"]:
                self.assertLess(normals[0][1], .5, "brick face competes with the stone slab")
            self.assertGreaterEqual(min(p[2] for f in mats["ivory"] for p in f[0]), 0.)

    def test_stair(self):
        stair()
        seen = set()
        for surfaces in g.zones["Stair"].values():
            for points, *_ in surfaces:
                key = tuple(sorted(tuple(round(v, 6) for v in p) for p in points))
                self.assertNotIn(key, seen, "duplicate staircase face")
                seen.add(key)


class Vessels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open("tools/cache/props.json") as file:
            g.library = json.load(file)

    def test_turned(self):
        for builder in (china_plate, goblet, washstand):
            with self.subTest(asset=builder.__name__), g.local(name=builder.__name__):
                builder(0, 0, 0)
                for mat, faces in g.zones[g.zone].items():
                    with self.subTest(material=mat):
                        watertight(self, [f[0] for f in faces])

    def test_kitchen_sink(self):
        kitchen()
        watertight(self, [f[0] for f in g.zones["Kitchen"]["porcelain"]])

    def test_workshop(self):
        for name in ("vase", "tub"):
            with self.subTest(asset=name):
                watertight(self, [f[1] for f in g.library[name] if f[0] == "porcelain"])

    def test_bevels(self):
        with g.local(name="counter"):
            g.box("oak", 0, 0, 0, 2, 0.12, 1)
            watertight(self, [f[0] for f in g.zones[g.zone]["oak"]])


if __name__ == "__main__":
    unittest.main()
