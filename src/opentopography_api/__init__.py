# -*- coding: utf-8 -*-
from importlib.metadata import version,

try:
    # Change here if project is renamed and does not equal the package name
    dist_name = "opentopography-api"
    __version__ = get_distribution(dist_name).version
except DistributionNotFound:
    __version__ = "unknown"
finally:
    del get_distribution, DistributionNotFound
