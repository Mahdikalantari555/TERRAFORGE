"""Physics-aware synthetic remote-sensing data generation."""
from .contracts import SensorBand, SensorProfile, SyntheticScene
from .datasets import (ClassificationDataset, export_geotiff,
                       generate_classification_augmentation, load_dataset,
                       save_dataset, split_dataset)
from .physics import CanopyParameters, LUTCanopy, ProSAILCanopy, ReferenceCanopy, build_lookup_table
from .pipeline import SynthEngine
from .spectral import (SpectralCurve, SpectralLibrary, generic_multispectral_profile,
                       sensor_profile_from_csv, sentinel2_nominal_profile,
                       sentinel2_profile_from_xlsx)
from .validation import SceneValidation, validate_scene

__all__ = [
    "CanopyParameters", "ClassificationDataset", "LUTCanopy", "ProSAILCanopy", "ReferenceCanopy",
    "SceneValidation", "SensorBand", "SensorProfile", "SpectralCurve",
    "SpectralLibrary", "SynthEngine", "SyntheticScene", "build_lookup_table",
    "export_geotiff", "generate_classification_augmentation", "generic_multispectral_profile",
    "load_dataset", "save_dataset", "sensor_profile_from_csv",
    "sentinel2_nominal_profile", "sentinel2_profile_from_xlsx", "split_dataset",
    "validate_scene",
]
