"""AutoCrop - automatic document cropping for photos (jpg/png)."""

from .core import auto_crop, AutoCropError, NoDocumentFoundError

__version__ = "1.0.0"
__all__ = ["auto_crop", "AutoCropError", "NoDocumentFoundError"]
