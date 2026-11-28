# Cow Disease Classifier — EfficientNetV2-S Evaluation Report

**Generated:** 2026-11-26 14:57:46  
**Model Architecture:** EfficientNetV2-S (`torchvision.models.efficientnet_v2_s`, ImageNet pretrained)  
**Dataset Root:** `/kaggle/input/datasets/ammad786/cow-disease-dataset/dataset`  
**Train Samples:** 850 | **Validation Samples:** 214 | **Classes:** foot_mouth, healthy, lumpy_skin, mastitis  
**Hyperparameters:** Image Size=224x224, Batch Size=32, Epochs=10, LR=0.0003, Optimizer=AdamW(wd=0.01), Scheduler=StepLR(step=4, gamma=0.1)  
**Training Time:** 1.9 min | **Best Validation Accuracy:** 0.9019

## 1. Overall Validation Metrics (EfficientNetV2-S)

| Metric | Value |
| --- | --- |
| Accuracy | 0.9019 |
| Balanced Accuracy | 0.8899 |
| Macro ROC-AUC (OvR) | 0.9730 |
| Weighted ROC-AUC (OvR) | 0.9741 |
| Matthews Corr Coef (MCC) | 0.8659 |
| Cohen's Kappa | 0.8647 |
| Log Loss | 0.4162 |

## 2. Per-Class Detailed Metrics (EfficientNetV2-S)

| Class | Support | TP | FP | FN | TN | Precision | Recall (Sensitivity) | Specificity | F1-Score | ROC-AUC | PR-AUC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| foot_mouth | 32 | 25 | 0 | 7 | 182 | 1.0000 | 0.7812 | 1.0000 | 0.8772 | 0.9555 | 0.8926 |
| healthy | 70 | 65 | 11 | 5 | 133 | 0.8553 | 0.9286 | 0.9236 | 0.8904 | 0.9712 | 0.9537 |
| lumpy_skin | 65 | 58 | 6 | 7 | 143 | 0.9062 | 0.8923 | 0.9597 | 0.8992 | 0.9738 | 0.9371 |
| mastitis | 47 | 45 | 4 | 2 | 163 | 0.9184 | 0.9574 | 0.9760 | 0.9375 | 0.9915 | 0.9604 |

## 3. Confusion Matrix — Raw Counts (EfficientNetV2-S)

| index | Pred: foot_mouth | Pred: healthy | Pred: lumpy_skin | Pred: mastitis |
| --- | --- | --- | --- | --- |
| Actual: foot_mouth | 25 | 2 | 1 | 4 |
| Actual: healthy | 0 | 65 | 5 | 0 |
| Actual: lumpy_skin | 0 | 7 | 58 | 0 |
| Actual: mastitis | 0 | 2 | 0 | 45 |

## 4. Classification Report (EfficientNetV2-S)

```text
              precision    recall  f1-score   support

  foot_mouth     1.0000    0.7812    0.8772        32
     healthy     0.8553    0.9286    0.8904        70
  lumpy_skin     0.9062    0.8923    0.8992        65
    mastitis     0.9184    0.9574    0.9375        47

    accuracy                         0.9019       214
   macro avg     0.9200    0.8899    0.9011       214
weighted avg     0.9063    0.9019    0.9015       214
```

## 5. Visualizations (EfficientNetV2-S)

### Training Curves
![EfficientNetV2-S Training Curves](efficientnet_v2_s_training_curves.png)

### Confusion Matrices
![EfficientNetV2-S Confusion Matrices](efficientnet_v2_s_confusion_matrices.png)

### ROC & Precision-Recall Curves
![EfficientNetV2-S ROC and PR Curves](efficientnet_v2_s_roc_pr_curves.png)

### Per-Class Metrics Comparison
![EfficientNetV2-S Per-Class Bar Chart](efficientnet_v2_s_per_class_bar_chart.png)

### Top Misclassified Samples
![EfficientNetV2-S Misclassified Samples](efficientnet_v2_s_misclassified_samples.png)

## 6. Misclassified Images — Full List & Paths (EfficientNetV2-S)

**Total Misclassified:** 21 / 214 (9.81%)

| Rank | True | Pred | Confidence (%) | Image Path |
| --- | --- | --- | --- | --- |
| 1 | healthy | lumpy_skin | 99.8400 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_475.png |
| 2 | foot_mouth | mastitis | 99.6600 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/1-day-vesicle-cow-teat_jpg.rf.802157c0b510d8df573c435b035817ee.jpg |
| 3 | healthy | lumpy_skin | 99.3300 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_524.png |
| 4 | foot_mouth | mastitis | 98.7900 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/Diseased-udder-8_jpg.rf.c18fb6ab3657a2967d6ef0bfc6806008.jpg |
| 5 | lumpy_skin | healthy | 98.5900 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_306.png |
| 6 | foot_mouth | healthy | 98.1900 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/images (8).jpg |
| 7 | lumpy_skin | healthy | 97.7500 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_229.png |
| 8 | foot_mouth | mastitis | 97.6800 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/Diseased-udder-15_jpg.rf.e912e3fe87bfa1bd8507bbbe7c811323.jpg |
| 9 | foot_mouth | healthy | 97.5500 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/Diseased-udder-14_jpg.rf.116bd36af548ead111ea19197ccf76a4.jpg |
| 10 | foot_mouth | lumpy_skin | 97.3100 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/images (19).jpg |
| 11 | lumpy_skin | healthy | 97.1900 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_239.png |
| 12 | lumpy_skin | healthy | 95.9700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_255.png |
| 13 | lumpy_skin | healthy | 95.5000 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_251.png |
| 14 | healthy | lumpy_skin | 94.3800 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_582.png |
| 15 | mastitis | healthy | 85.6300 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/Screenshot-2024-09-14-170422_png.rf.4c698bae1ffdbc478760b60d39886294.jpg |
| 16 | lumpy_skin | healthy | 73.4100 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_4.png |
| 17 | foot_mouth | mastitis | 70.1700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/Diseased-udder-7_jpg.rf.88af43655adcb02ecdfcb22334d0049c.jpg |
| 18 | healthy | lumpy_skin | 66.1900 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_514.png |
| 19 | lumpy_skin | healthy | 60.1100 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_241.png |
| 20 | mastitis | healthy | 56.6600 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/Screenshot-2024-09-14-174308_png.rf.979ff639917e50ccdb89e60f2c20467b.jpg |
| 21 | healthy | lumpy_skin | 52.6700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_480.png |
