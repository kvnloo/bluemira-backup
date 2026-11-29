# SPDX-FileCopyrightText: 2026-present Bluemira contributors
#
# SPDX-License-Identifier: LGPL-2.1-or-later

"""Compatibility with the ordinary STEP output on develop."""

import pytest

from bluemira.codes import _geometryapi as cadapi
from bluemira.geometry.face import BluemiraFace
from bluemira.geometry.tools import extrude_shape, make_polygon, save_as_STP, save_cad


def unit_box():
    wire = make_polygon([(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], closed=True)
    return extrude_shape(BluemiraFace(wire), (0, 1, 0))


@pytest.mark.skipif(cadapi._BACKEND != "cadquery", reason="CadQuery STEP sharing")
@pytest.mark.parametrize("method", ["legacy", "unnamed", "named"])
@pytest.mark.parametrize("pair", ["duplicate", "own_face"])
def test_cadquery_shared_step(tmp_path, method, pair):
    from OCP.IFSelect import IFSelect_RetDone  # noqa: PLC0415
    from OCP.STEPControl import STEPControl_Reader  # noqa: PLC0415
    from cadquery import Shape  # noqa: PLC0415

    box = unit_box()
    shapes = [box, box if pair == "duplicate" else box.faces[0]]
    filename = str(tmp_path / f"{method}-{pair}.stp")
    if method == "legacy":
        save_as_STP(shapes, filename)
    elif method == "unnamed":
        save_cad(shapes, filename)
    else:
        save_cad(shapes, filename, names=["first", "second"])

    reader = STEPControl_Reader()
    assert reader.ReadFile(filename) == IFSelect_RetDone
    assert reader.TransferRoots() > 0
    result = Shape.cast(reader.OneShape())
    assert (len(result.Solids()), len(result.Faces())) == (1, 6)


@pytest.mark.skipif(cadapi._BACKEND != "freecad", reason="FreeCAD legacy STEP sharing")
@pytest.mark.parametrize("pair", ["duplicate", "own_face"])
def test_freecad_shared_step(tmp_path, pair):
    import Part  # noqa: PLC0415

    box = unit_box()
    shapes = [box, box if pair == "duplicate" else box.faces[0]]
    filename = str(tmp_path / f"legacy-{pair}.stp")
    save_as_STP(shapes, filename)
    result = Part.read(filename)
    expected = (2, 12) if pair == "duplicate" else (1, 7)
    assert (len(result.Solids), len(result.Faces)) == expected
