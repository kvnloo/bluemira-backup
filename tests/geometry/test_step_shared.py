# SPDX-FileCopyrightText: 2021-present M. Coleman, J. Cook, F. Franza
# SPDX-FileCopyrightText: 2021-present I.A. Maione, S. McIntosh
# SPDX-FileCopyrightText: 2021-present J. Morris, D. Short
#
# SPDX-License-Identifier: LGPL-2.1-or-later

import pytest

import bluemira.codes._geometryapi as cadapi
from bluemira.geometry.compound import BluemiraCompound
from bluemira.geometry.face import BluemiraFace
from bluemira.geometry.tools import (
    extrude_shape,
    make_compound,
    make_polygon,
    save_as_STP,
)

pytestmark = pytest.mark.skipif(
    cadapi._BACKEND != "freecad", reason="FreeCAD legacy STEP compound semantics"
)


@pytest.fixture
def box():
    square = make_polygon([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], closed=True)
    return extrude_shape(BluemiraFace(square), (0, 0, 1))


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("solid-and-own-face", (1, 7)),
        ("same-solid-twice", (2, 12)),
        ("nested-repeated-solid", (2, 12)),
        ("disjoint-solids", (2, 12)),
        ("nested-solids-sharing-face", (2, 12)),
    ],
)
def test_save_as_step_shared_topology(tmp_path, box, case, expected):
    match case:
        case "solid-and-own-face":
            shapes = [box, box.faces[0]]
        case "same-solid-twice":
            shapes = [box, box]
        case "nested-repeated-solid":
            shapes = [BluemiraCompound([make_compound([box, box])])]
        case "disjoint-solids":
            shapes = [box, box.deepcopy()]
            shapes[1].translate((4, 0, 0))
        case "nested-solids-sharing-face":
            neighbour = cadapi.Part.makeBox(1, 1, 1, cadapi.apiVector(1, 0, 0))
            joined, ancestry = box.shape.generalFuse([neighbour])
            (left,), (right,) = ancestry
            assert any(a.isSame(b) for a in left.Faces for b in right.Faces)
            shapes = [BluemiraCompound([BluemiraCompound._create(joined)])]

    filename = str(tmp_path / "shared.stp")
    save_as_STP(shapes, filename)

    # Public import_cad does not read all occurrences in this legacy STEP output.
    result = cadapi.Part.read(filename)
    assert result.isValid()
    assert (len(result.Solids), len(result.Faces)) == expected
