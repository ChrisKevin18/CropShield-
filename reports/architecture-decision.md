# CropShield AI architecture decision

The [archive intake](dataset-intake.json) confirms four readable ZIP indexes. The winter wheat archive contains 1,081 JPEGs in a single folder with camera filenames and no label table. It is reserved for inspection at the user's direction. Training uses the separately labeled wheat bundle, whose inner archives provide control and nitrogen-deficiency classes and control and leaf-rust classes.

## Selected architecture

Use a crop-specific classifier for each supported crop. The mobile app supplies the crop from the crop profile or asks the farmer to select it. Each classifier returns a condition within that crop and can abstain.

The rice data combines studio-like cut-leaf photos with broader field photos. Maize has a much smaller labeled field collection. Wheat has separate controlled collections for nitrogen deficiency and leaf rust. A crop-identification stage could learn photographic collection differences as crop cues. A unified classifier would also have to balance a much larger rice sample against maize. Crop-specific classifiers let the training comparison focus on within-crop condition prediction and reduce the risk of cross-crop diagnoses. Automatic crop recognition can be reconsidered after collecting an independent field benchmark that represents all three crops.

## Source handling before training

- The Rice ZIP contains 2,769 entries under Original Dataset and 18,536 under Augmented Dataset. Use the originals and train with online augmentation. Pre-generated variants can be related to original photographs despite differences in their perceptual hashes.
- Retain explicit archive exclusions for the broad Rice and Insect folder labels and for Rice Stripes, whose underlying diagnosis is undetermined. The rice leaffolder label can use matching rice source categories.
- The ICAR False Smut samples show panicle disease, and the direct Fall Armyworm folder includes ears and silks. Use the separate leaf-feeding symptom folder for fall armyworm and reserve false smut for future panicle support.
- Combine labeled wheat control examples under Healthy and retain Nitrogen Deficiency and Leaf Rust as separate conditions. Compute fresh duplicate-aware splits across the two collections.
- Bright backgrounds in the rice photos are common. The quality gate assesses the colored foreground when most of the frame is very bright or dark. The processed manifest records the quality and exclusion decisions.

The [mapping](../config/dataset_mapping.json) records the folder-level decisions. Compare MobileNetV2, EfficientNetB0, and ResNet50 within each scope using validation macro F1, with validation loss as the tie-breaker. Evaluate the selected candidate on its held-out test split. Production release requires real OOD data and the remaining promotion checks.
