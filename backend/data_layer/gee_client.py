import os
from datetime import date, timedelta

import ee
from google.oauth2 import service_account
from core.config import settings


class EarthEngineUnavailableError(RuntimeError):
    """Raised when Earth Engine is not ready to serve satellite requests."""


class NoSatelliteImageryError(RuntimeError):
    """Raised when a requested date window has no usable satellite images."""

# Track whether Earth Engine was initialized successfully
ee_initialized = False

try:
    if settings.GOOGLE_APPLICATION_CREDENTIALS:
        credentials = service_account.Credentials.from_service_account_file(
            settings.GOOGLE_APPLICATION_CREDENTIALS,
            scopes=["https://www.googleapis.com/auth/earthengine"],
        )
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = settings.GOOGLE_APPLICATION_CREDENTIALS
        ee.Initialize(credentials=credentials, project=settings.EE_PROJECT_ID)
    else:
        ee.Initialize(project=settings.EE_PROJECT_ID)
    ee_initialized = True
    print("Earth Engine initialized successfully.")
except Exception as e:
    print(f"Warning: Earth Engine not initialized: {e}")
    print("The server will start, but satellite data endpoints require authentication.")
    print("Run 'earthengine authenticate' in your terminal to enable full functionality.")

def mask_s2_clouds(image):
    """
    Applies cloud masking to Sentinel-2 imagery using the QA60 band.
    """
    qa = image.select('QA60')

    # Bits 10 and 11 are clouds and cirrus, respectively.
    cloud_bit_mask = 1 << 10
    cirrus_bit_mask = 1 << 11

    # Both flags should be set to zero, indicating clear conditions.
    mask = qa.bitwiseAnd(cloud_bit_mask).eq(0) \
        .And(qa.bitwiseAnd(cirrus_bit_mask).eq(0))

    return image.updateMask(mask).divide(10000)


_IMAGE_SEARCH_OPTIONS = (
    (30, 20),
    (30, 40),
    (30, 60),
    (30, 80),
    (60, 80),
    (90, 80),
    (180, 80),
)


def _find_period_composite(dataset, start_date: str, roi, max_window_days: int):
    seen_options: set[tuple[int, int]] = set()
    latest_count = 0
    latest_window_days = 0
    latest_cloud_limit = 0

    for window_days, cloud_limit in _IMAGE_SEARCH_OPTIONS:
        window_days = min(window_days, max_window_days)
        option = (window_days, cloud_limit)
        if window_days <= 0 or option in seen_options:
            continue
        seen_options.add(option)
        latest_window_days = window_days
        latest_cloud_limit = cloud_limit

        start = ee.Date(start_date)
        end = start.advance(window_days, "day")
        collection = (
            dataset.filterDate(start, end)
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", cloud_limit))
        )
        latest_count = collection.size().getInfo()
        if latest_count:
            image = collection.median().clip(roi)
            return image, {
                "start": start_date,
                "end_exclusive": (date.fromisoformat(start_date) + timedelta(days=window_days)).isoformat(),
                "window_days": window_days,
                "cloud_cover_limit_percent": cloud_limit,
                "image_count": latest_count,
            }

    raise NoSatelliteImageryError(
        f"No Sentinel-2 images were found for the window starting {start_date} "
        f"within {latest_window_days} days using the cloud-cover limit "
        f"of {latest_cloud_limit}%. Try another date range or a nearby location."
    )


def fetch_satellite_images(latitude: float, longitude: float, time_t1: str, time_t2: str, buffer_meters: int = 5000):
    """
    Fetches cloud-masked Sentinel-2 imagery for two distinct time periods around a specific coordinate.
    """
    if not ee_initialized:
        raise EarthEngineUnavailableError(
            "Google Earth Engine is not authenticated. "
            "Please run 'earthengine authenticate' in your terminal first."
        )

    # Define the Region of Interest (ROI)
    point = ee.Geometry.Point([longitude, latitude])
    roi = point.buffer(buffer_meters)

    # Load the Sentinel-2 Surface Reflectance collection
    dataset = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(roi)
        .map(mask_s2_clouds)
    )

    days_between_periods = (date.fromisoformat(time_t2) - date.fromisoformat(time_t1)).days
    t1_max_window = min(180, max(30, days_between_periods))
    image_t1, metadata_t1 = _find_period_composite(dataset, time_t1, roi, t1_max_window)
    image_t2, metadata_t2 = _find_period_composite(dataset, time_t2, roi, 180)

    return {
        "t1": image_t1,
        "t2": image_t2,
        "roi": roi,
        "imagery_metadata": {"t1": metadata_t1, "t2": metadata_t2},
    }

def get_image_thumbnail(image, roi):
    """Generates a visual RGB thumbnail URL for the frontend rendering."""
    if not ee_initialized:
        return None
    try:
        # Visualize True Color surface reflectance (B4=Red, B3=Green, B2=Blue)
        vis_params = {
            'bands': ['B4', 'B3', 'B2'],
            'min': 0,
            'max': 0.3,
            'region': roi,
            'dimensions': 600,
            'format': 'jpg'
        }
        return image.getThumbURL(vis_params)
    except Exception as e:
        print(f"Failed to generate thumbnail: {e}")
        return None
