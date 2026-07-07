from visualization.globe import COASTLINE_SHP_PATH, _read_polyline_shapefile


def test_versioned_coastline_dataset_is_available():
    assert COASTLINE_SHP_PATH.exists()


def test_versioned_coastline_dataset_loads_outlines():
    outlines = _read_polyline_shapefile(COASTLINE_SHP_PATH)

    assert len(outlines) > 0
    assert all(len(outline) >= 2 for outline in outlines)
