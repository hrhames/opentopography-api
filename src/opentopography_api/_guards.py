from requests import Response

from src.opentopography_api._exceptions import NoDataResponseException


def guard_against_out_of_range_y(value):
    """ Validates latitude value is within acceptable WGS84 range."""
    if value < -90 or value > 90:
        raise ValueError(f"Latitude {value} is out of range.")

def guard_against_out_of_range_x(value):
    """ Validates longitude value is within acceptable WGS84 range."""
    if value < -180 or value > 180:
        raise ValueError(f"Longitude {value} is out of range.")

def guard_against_zero_area(west: float, south: float, east: float, north: float):
    """ Guard against a bounding box with no area, that would return no results.

        Args:
              west: float, min x
              south: float, min y
              east: float, max x
              north: float, min y

        Raises:
             Value error if latitude or longitude values are identical.
    """
    if east == west or north == south:
        raise ValueError(f"Box values produce extent with no area.")


def validate_box(west: float, south: float, east: float, north: float):
    """
    Validates bounding box coordinates against all guards.
    """
    guard_against_zero_area(west, south, east, north)
    guard_against_out_of_range_x(west)
    guard_against_out_of_range_y(south)
    guard_against_out_of_range_x(east)
    guard_against_out_of_range_y(north)

def guard_against_no_data_response(response: Response):
    content_length = response.headers.get("Content-Length")
    if (response.status_code == 204) or (content_length is not None
                                         and content_length.isdigit()
                                         and int(content_length) == 0):
        raise NoDataResponseException("No DEM data found for requested geometry.")