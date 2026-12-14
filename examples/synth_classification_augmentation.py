"""Generate a small labelled multispectral dataset for few-shot classification."""
from terraforge.synth import SynthEngine, generate_classification_augmentation, save_dataset

engine = SynthEngine(noise_std=0.004, cloud_probability=0.03)
dataset = generate_classification_augmentation(
    samples_per_class=50,
    patch_size=32,
    seed=2026,
    engine=engine,
)
save_dataset(dataset, "artifacts/synth_classification_demo.npz")
print("images:", dataset.images.shape)
print("labels:", dataset.labels.shape)
print("bands:", dataset.band_names)
print("class counts:", {int(k): int(v) for k, v in zip(*__import__("numpy").unique(dataset.labels, return_counts=True))})
