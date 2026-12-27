"""Global Solar Atlas, used only to check the energy model from outside."""

from solarsight.errors import SourceError
from solarsight.sources.http import JsonClient

SOURCE = "Global Solar Atlas"
URL = "https://api.globalsolaratlas.info/data/lta"


def fetch_yield(client: JsonClient, latitude: float, longitude: float) -> dict[str, float]:
    """Long-term yearly means: `PVOUT_csi` in kWh per kWp, `GHI` and `GTI_opta` in kWh per m2."""
    answer = client.get(SOURCE, URL, {"loc": f"{latitude},{longitude}"})
    try:
        data = answer["annual"]["data"]
        return {key: float(data[key]) for key in ("PVOUT_csi", "GHI", "GTI_opta", "OPTA")}
    except (KeyError, TypeError, ValueError) as error:
        raise SourceError(SOURCE, "the answer has no yearly data for this place") from error
