import logging

import geojson

from typing import NamedTuple, Dict, Any

from shapely.geometry.base import BaseGeometry
from shapely.geometry.geo import shape

from src.opentopography_api._guards import validate_box

logger = logging.getLogger(__name__)

class BoundingBox(NamedTuple):
    """A geographic bounding box.
    All values should be in decimal degrees (EPSG:4326).

    Attributes:
        west: Western longitude (min x).
        south: Southern latitude (min y).
        east: Eastern longitude (max x).
        north: Northern latitude (max y).
    """

    west: float
    south: float
    east: float
    north: float

    def __post_init__(self):
        validate_box(self.west, self.south, self.east, self.north)

    @classmethod
    def from_string(cls, value: str) -> "BoundingBox":
        """Parse bounding box from string.

        Format: "west,south,east,north"
        """
        parts = [float(p) for p in value.split(",")]
        if len(parts) != 4:
            raise ValueError("Expected 'west,south,east,north'")

        return cls(*parts)

    @classmethod
    def from_geometry(cls, geom: BaseGeometry) -> "BoundingBox":
        """ Create BoundingBox from shapely geometry."""
        west, south, east, north = geom.bounds
        validate_box(west, south, east, north)
        return cls(west, south, east, north)

    @classmethod
    def from_geojson(cls, obj: Dict[str, Any]) -> "BoundingBox":
        geometry = geojson.loads(obj)
        if not geometry.is_valid:
            logger.error('Invalid GeoJSON')
            logger.error(geometry.errors)
            raise ValueError("GeoJSON is invalid.")
        return cls.from_geometry(shape(obj))