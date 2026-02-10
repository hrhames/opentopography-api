import logging
from pathlib import Path
from typing import Union, Tuple, Dict, Any, Mapping

from requests import Session
from requests.adapters import HTTPAdapter
from shapely.geometry.base import BaseGeometry
from urllib3 import Retry

from src.opentopography_api._bounds import BoundingBox
from src.opentopography_api._exceptions import NoDataResponseException
from src.opentopography_api._guards import guard_against_no_data_response


OPENTOPO_GLOBALDEM_URL = "https://portal.opentopography.org/API/globaldem"

BoundsLike = Union[
    BaseGeometry,
    Tuple[float, float, float, float],
    Dict[str, Any]
]


def _parse_bounds(obj: BoundsLike) -> BoundingBox:
    """ Takes a BoundsLike object, runs validation and convert it to a bounding box."""
    if isinstance(obj, BaseGeometry):
        return BoundingBox.from_geometry(obj)
    if isinstance(obj, Mapping) or isinstance(obj, dict):
        return BoundingBox.from_geojson(obj)
    if isinstance(obj, (list, tuple)) and len(obj) == 4:
        return BoundingBox(obj[0], obj[1], obj[2], obj[3])
    raise TypeError(
        "Unsupported bounds input. Provide a Shapely geometry, GeoJSON dict, "
        "or a 4-value bbox: (west, south, east, north)."
    )


class OpenTopographyAPI:
    """
    Args:
        api_baseurl: OpenTopography API URI base
        api_key: OpenTopography API key
    """
    def __init__(self,
                 api_key: str,
                 api_baseurl: str = OPENTOPO_GLOBALDEM_URL):
        self._session = Session()
        retry = Retry(
            total=5,
            connect=5,
            read=5,
            status=5,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry)
        self._session.mount("https://", adapter)
        self._baseurl = api_baseurl
        self._api_key = api_key
        self._logger = logging.getLogger(__name__)

    def _download_data(self, endpoint: str, params: Dict[str, Any], output_path: str) -> Path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = output_path.with_suffix(output_path.suffix + ".part")
        try:
            with self._session.get(
                    f"{self._baseurl}/{endpoint}",
                    params=params,
                    timeout=35,
                    stream=True,
            ) as resp:
                resp.raise_for_status()
                guard_against_no_data_response(resp)

                bytes_written = 0
                with open(tmp_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 1024):
                        if not chunk:
                            continue
                        f.write(chunk)
                        bytes_written += len(chunk)

                if bytes_written == 0:
                    raise NoDataResponseException("No DEM data found for requested geometry.")

            tmp_path.replace(output_path)
            self._logger.debug("Downloaded DEM to %s", output_path)
            return output_path
        except NoDataResponseException:
            # keep logs clean for an expected condition
            self._logger.info("OpenTopography returned no data for parameters=%s", params)
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise
        except Exception:
            self._logger.exception("Could not download DEM from OpenTopography.")
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise

    def download_global_dem(self,
                            bounds: BoundsLike,
                            dem_type: str, output_filepath: Path | str):
        """
        Download DEM data from the globaldem endpoint.
        See https://portal.opentopography.org/apidocs/#/Public/getGlobalDem
        for available dem_type values.

        Args:
            bounds: Spatial bounds in **WGS84 (EPSG:4326)** using **lon/lat** order.
            Accepts a Shapely geometry, GeoJSON (Feature/Geometry/FeatureCollection),
            or a bbox tuple/list: (west, south, east, north) where values are degrees.

            dem_type: DEM dataset identifier.

                Must be one of the values listed at:
                https://portal.opentopography.org/apidocs/#/Public/getGlobalDem

                Examples: "SRTMGL1", "SRTMGL3", "COP30", ...
            output_filepath: Output GeoTIFF path.


        Returns:

        """
        west, south, east, north = _parse_bounds(bounds)
        params = {
            "demtype": dem_type,
            "west": west,
            "south": south,
            "east": east,
            "north": north,
            "outputFormat": "GTiff",
            "API_Key": self._api_key,
        }

        return self._download_data(endpoint="globaldem", params=params, output_path=output_filepath)

    def download_usgs_dem(self, bounds: BoundsLike, dataset_name: str, output_filepath: Path | str):
        """
           Download DEM data from the usgsdem endpoint.
           See https://portal.opentopography.org/apidocs/#/Public/getGlobalDem
           for available dem_type values.

           Args:
               bounds: Spatial bounds in **WGS84 (EPSG:4326)** using **lon/lat** order.
               Accepts a Shapely geometry, GeoJSON (Feature/Geometry/FeatureCollection),
               or a bbox tuple/list: (west, south, east, north) where values are degrees.

               dataset_name: DEM dataset identifier.

                   Must be one of the values listed at:
                   https://portal.opentopography.org/apidocs/#/Public/getUsgsDem

                   Accepted values: "USGS1m", "USGS10m", "USGS30m"

               output_filepath: Output GeoTIFF path.


           Returns:

           """
        west, south, east, north = _parse_bounds(bounds)
        params = {
            "datasetName": dataset_name,
            "west": west,
            "south": south,
            "east": east,
            "north": north,
            "outputFormat": "GTiff",
            "API_Key": self._api_key,
        }
        return self._download_data(endpoint="usgsdem", params=params, output_path=output_filepath)

    def search_catalog(self, bounds: BoundsLike, product_format:str = None, detailed_output: bool = False, include_federated: bool = True) -> Dict[str, Any]:
        """
        Search the OpenTopography catalog for datasets that cover the requested area.
        See https://portal.opentopography.org/apidocs/#/Public/getOtCatalog
        for available values for productFormat options.

        Args:
        bounds: Spatial bounds in **WGS84 (EPSG:4326)** using **lon/lat** order.
        Accepts a Shapely geometry, GeoJSON (Feature/Geometry/FeatureCollection),
        or a bbox tuple/list: (west, south, east, north) where values are degrees.

        product_format: Optional product format.
        detailed_output: Optional flag to return more detailed metadata. Defaults to False.
        include_federated: Optional flag to include federated products. Defaults to True.

        Must be one of the values listed at:
        See https://portal.opentopography.org/apidocs/#/Public/getOtCatalog

        Accepted values: "PointCloud", "Raster"


        Returns:

        """
        west, south, east, north = _parse_bounds(bounds)
        params = {
            "west": west,
            "south": south,
            "east": east,
            "north": north,
            "outputFormat": "json",
            "detail": detailed_output,
            "include_federated": include_federated,
            "API_Key": self._api_key,
        }
        if product_format is not None:
            params["productFormat"] = product_format

        with self._session.get(
                f"{self._baseurl}/otCatalog",
                params=params,
                timeout=35,
                stream=True,
        ) as resp:
            resp.raise_for_status()
            guard_against_no_data_response(resp)
            return resp.json()
