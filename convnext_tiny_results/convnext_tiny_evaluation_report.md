# Cow Disease Classifier — ConvNeXt-Tiny Evaluation Report

**Generated:** 2026-11-26 14:25:31  
**Model Architecture:** ConvNeXt-Tiny (`torchvision.models.convnext_tiny`, ImageNet pretrained)  
**Dataset Root:** `/kaggle/input/datasets/ammad786/cow-disease-dataset/dataset`  
**Train Samples:** 850 | **Validation Samples:** 214 | **Classes:** foot_mouth, healthy, lumpy_skin, mastitis  
**Hyperparameters:** Image Size=224x224, Batch Size=32, Epochs=10, LR=0.0001, Optimizer=AdamW(wd=0.01), Scheduler=StepLR(step=4, gamma=0.1)  
**Training Time:** 14.5 min | **Best Validation Accuracy:** 0.8925

## 1. Overall Validation Metrics (ConvNeXt-Tiny)

| Metric | Value |
| --- | --- |
| Accuracy | 0.8925 |
| Balanced Accuracy | 0.8924 |
| Macro ROC-AUC (OvR) | 0.9771 |
| Weighted ROC-AUC (OvR) | 0.9783 |
| Matthews Corr Coef (MCC) | 0.8551 |
| Cohen's Kappa | 0.8521 |
| Log Loss | 0.3251 |

## 2. Per-Class Detailed Metrics (ConvNeXt-Tiny)

| Class | Support | TP | FP | FN | TN | Precision | Recall (Sensitivity) | Specificity | F1-Score | ROC-AUC | PR-AUC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| foot_mouth | 32 | 28 | 1 | 4 | 181 | 0.9655 | 0.8750 | 0.9945 | 0.9180 | 0.9612 | 0.9440 |
| healthy | 70 | 66 | 16 | 4 | 128 | 0.8049 | 0.9429 | 0.8889 | 0.8684 | 0.9743 | 0.9563 |
| lumpy_skin | 65 | 53 | 3 | 12 | 146 | 0.9464 | 0.8154 | 0.9799 | 0.8760 | 0.9817 | 0.9549 |
| mastitis | 47 | 44 | 3 | 3 | 164 | 0.9362 | 0.9362 | 0.9820 | 0.9362 | 0.9913 | 0.9635 |

## 3. Confusion Matrix — Raw Counts (ConvNeXt-Tiny)

| index | Pred: foot_mouth | Pred: healthy | Pred: lumpy_skin | Pred: mastitis |
| --- | --- | --- | --- | --- |
| Actual: foot_mouth | 28 | 2 | 0 | 2 |
| Actual: healthy | 0 | 66 | 3 | 1 |
| Actual: lumpy_skin | 1 | 11 | 53 | 0 |
| Actual: mastitis | 0 | 3 | 0 | 44 |

## 4. Classification Report (ConvNeXt-Tiny)

```text
              precision    recall  f1-score   support

  foot_mouth     0.9655    0.8750    0.9180        32
     healthy     0.8049    0.9429    0.8684        70
  lumpy_skin     0.9464    0.8154    0.8760        65
    mastitis     0.9362    0.9362    0.9362        47

    accuracy                         0.8925       214
   macro avg     0.9132    0.8924    0.8997       214
weighted avg     0.9007    0.8925    0.8930       214
```

## 5. Visualizations (ConvNeXt-Tiny)

### Training Curves
![ConvNeXt-Tiny Training Curves](convnext_tiny_training_curves.png)

### Confusion Matrices
![ConvNeXt-Tiny Confusion Matrices](convnext_tiny_confusion_matrices.png)

### ROC & Precision-Recall Curves
![ConvNeXt-Tiny ROC and PR Curves](convnext_tiny_roc_pr_curves.png)

### Per-Class Metrics Comparison
![ConvNeXt-Tiny Per-Class Bar Chart](convnext_tiny_per_class_bar_chart.png)

### Top Misclassified Samples
![ConvNeXt-Tiny Misclassified Samples](convnext_tiny_misclassified_samples.png)

## 6. Misclassified Images — Full List & Paths (ConvNeXt-Tiny)

**Total Misclassified:** 23 / 214 (10.75%)

| Rank | True | Pred | Confidence (%) | Image Path |
| --- | --- | --- | --- | --- |
| 1 | foot_mouth | mastitis | 99.1200 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/1-day-vesicle-cow-teat_jpg.rf.802157c0b510d8df573c435b035817ee.jpg |
| 2 | healthy | lumpy_skin | 98.0500 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_524.png |
| 3 | lumpy_skin | healthy | 95.9400 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_272.png |
| 4 | lumpy_skin | healthy | 94.2000 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_255.png |
| 5 | foot_mouth | healthy | 94.1400 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/images (8).jpg |
| 6 | lumpy_skin | healthy | 93.8200 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_251.png |
| 7 | mastitis | healthy | 93.1700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/Screenshot-2024-09-14-170422_png.rf.4c698bae1ffdbc478760b60d39886294.jpg |
| 8 | lumpy_skin | healthy | 89.2900 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_11.png |
| 9 | healthy | lumpy_skin | 79.9000 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_582.png |
| 10 | foot_mouth | mastitis | 75.0100 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/Diseased-udder-15_jpg.rf.e912e3fe87bfa1bd8507bbbe7c811323.jpg |
| 11 | lumpy_skin | healthy | 69.3000 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_239.png |
| 12 | healthy | mastitis | 68.3700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Non-diseased-udder-39_jpg.rf.c39f2d488ef758e0df2ec1f8eec51960.jpg |
| 13 | healthy | lumpy_skin | 67.5300 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_475.png |
| 14 | lumpy_skin | healthy | 64.7800 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_314.png |
| 15 | lumpy_skin | healthy | 55.7700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_238.png |
| 16 | foot_mouth | healthy | 50.7500 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/Diseased-udder-14_jpg.rf.116bd36af548ead111ea19197ccf76a4.jpg |
| 17 | mastitis | healthy | 49.2400 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/Screenshot-2024-09-14-174308_png.rf.979ff639917e50ccdb89e60f2c20467b.jpg |
| 18 | lumpy_skin | healthy | 46.4100 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_306.png |
| 19 | lumpy_skin | healthy | 45.7800 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_4.png |
| 20 | lumpy_skin | foot_mouth | 45.0200 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_10.png |
| 21 | lumpy_skin | healthy | 42.1800 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_241.png |
| 22 | lumpy_skin | healthy | 37.8500 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_229.png |
| 23 | mastitis | healthy | 35.2900 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/Screenshot-2024-09-14-180125_png.rf.930edb74c990c3a5ad22535f76d7deca.jpg |
