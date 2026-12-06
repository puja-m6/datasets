## Day 6 - CNN Product Image Classification (Revised)

Day 6 introduces RetailMind's first convolutional neural network (CNN) catalog classifier. The revised increment first prototypes a CNN using Fashion-MNIST, then trains and evaluates a separate classifier using real product images from the Fashion Product Images Small dataset.

### Tools and Dataset

- **Framework:** TensorFlow/Keras
- **Architecture:** Convolutional layers, max pooling, dropout, and dense layers
- **Preprocessing:** Image resizing, pixel normalization, and a TensorFlow data-loading pipeline
- **Augmentation:** Random horizontal flips and small rotations
- **Evaluation:** Test accuracy, confusion matrix, and per-category correct counts

The Fashion-MNIST prototype uses 28 × 28 grayscale clothing images. The real catalog classifier uses 96 × 96 RGB product images with labels taken from `styles.csv` (`masterCategory`).

### Fashion-MNIST Prototype

A small CNN was trained for **2 epochs** to validate the architecture before moving to real catalog images.

| Metric | Result |
|---|---:|
| Epoch 1 training accuracy | 67.43% |
| Epoch 2 training accuracy | 79.91% |
| Prototype test accuracy | **81.95%** |

### Real Product Image Dataset

The revised experiment loaded **931 real product images**. To keep the experiment lightweight, it selected up to 200 available images per category.

| Product category | Images |
|---|---:|
| Apparel | 200 |
| Accessories | 200 |
| Footwear | 200 |
| Personal Care | 200 |
| Free Items | 105 |
| Sporting Goods | 25 |
| Home | 1 |
| **Total** | **931** |

The notebook also displays sample real product photographs to verify the image-loading pipeline.

### Catalog CNN Training and Results

The real-image CNN was trained for **4 epochs** using convolution, pooling, dropout, and dense layers. Image augmentation was applied to the training pipeline.

| Epoch | Training accuracy | Validation accuracy |
|---|---:|---:|
| 1 | 24.73% | 45.45% |
| 2 | 53.09% | 73.80% |
| 3 | 63.98% | 74.87% |
| 4 | 69.35% | 80.21% |

**Final catalog test accuracy: 80.21%.**

This result comes from the small sampled dataset and should not be interpreted as production catalog accuracy.

### Confusion Matrix and Per-Category Findings

The notebook generated and saved a confusion matrix showing which product categories were classified correctly and where errors occurred.

![Day 6 catalog CNN confusion matrix](models/day6_outputs/confusion_matrix.png)

| Category | Correct / Test images | Per-category accuracy |
|---|---:|---:|
| Accessories | 31 / 40 | 77.50% |
| Apparel | 32 / 37 | 86.49% |
| Footwear | 46 / 48 | 95.83% |
| Free Items | 2 / 19 | 10.53% |
| Home | 0 / 0 | Not evaluated |
| Personal Care | 38 / 40 | 95.00% |
| Sporting Goods | 1 / 3 | 33.33% |

**Key observations:**

- Footwear and Personal Care performed best in this test run.
- Free Items had substantial classification difficulty despite contributing 105 images to the sampled dataset.
- Sporting Goods had only three test examples, so its per-category result is unstable.
- Home had only one image in the full sample and no test examples, so its performance could not be evaluated.
- The overall 80.21% accuracy masks substantial differences between categories.

### Saved Artifacts

The completed notebook verified these outputs:

- `models/day6_catalog_classifier.keras` - trained real-product CNN
- `models/day6_catalog_metrics.json` - prototype and catalog accuracy, class labels, and dataset counts
- `models/day6_outputs/confusion_matrix.png` - catalog classification confusion matrix

The final notebook output reported: **Day 6 completed successfully.**

### Connection to Other RetailMind Increments

This revised Day 6 establishes the basic CNN catalog-classification workflow. Later computer-vision increments, including transfer learning, explainability, and visual search, build on the broader image-understanding capabilities introduced here.

Earlier Day 6 model artifacts may still be referenced by later notebooks and should not be deleted without checking those dependencies.

### Business Value

Automatic product-category prediction can reduce manual catalog tagging, improve catalog organization, and provide a foundation for visual product discovery.

### Limitations and Open Blockers

- The dataset is highly imbalanced across categories, ranging from 200 images for several classes to one Home image.
- Some classes have too few test examples for reliable per-category evaluation.
- The notebook uses a small sampled dataset and a basic CNN rather than a production-scale classifier.
- Better class balancing, more labeled images, and later transfer-learning methods may improve generalization.

### Day 6 Conclusion

The revised Day 6 successfully demonstrated CNN classification first on Fashion-MNIST (**81.95% prototype accuracy**) and then on **931 real product images** (**80.21% catalog test accuracy**). The confusion matrix highlighted strong results for Footwear and Personal Care and weaker results for underrepresented or difficult categories. The trained catalog classifier, metrics, and confusion matrix were saved for reuse and documentation.
