# Add New Plant Species

Add new species to the classifier without forgetting old ones.

## How it works

Original 1081 species use the FC layer (softmax). New species use discriminative prototypes with cosine similarity and per-species thresholds. The backbone is frozen so old predictions stay identical.

Training uses hard negative mining - finds the most confusable species in the feature cache and learns to distinguish from them.

## Adding a new species

1. Put images in `new_species/your_species_name/` (50-100 images recommended)
2. Run `python add_species.py`
3. Test with `python ../../test_prediction.py`
4. If happy, run `python accept_model.py`

Training flags:
- `--accepted` (default) - builds on production model
- `--original` - starts fresh from base PlantNet model
- `--experimental` - continues from latest experimental

Test flags:
- no flag - tests experimental model
- `--accepted` - tests production model
- `--original` - tests base model

## Model files

- `resnet50_original.tar` - base PlantNet model (never modify)
- `resnet50_accepted.tar` - production model with accepted species
- `resnet50_experimental.tar` - output from training, test before accepting

## Feature cache

Three cache files mirror the checkpoints:

- `features_original.pt` - base 1081 species (download from Google Drive shared document for now)
- `features_accepted.pt` - created when you accept (includes new species)
- `features_experimental.pt` - created during training

When you train, the base cache gets copied to experimental and new species features are added. When you accept, experimental cache becomes accepted.

This way if you reset to original, the cache stays in sync (no orphan species).
