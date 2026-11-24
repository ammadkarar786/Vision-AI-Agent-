# Cow Disease Classifier — Evaluation Report

**Generated:** 2026-11-22 14:02:20  
**Model:** ResNet18 (Transfer Learning)  
**Image Size:** 224x224 | **Batch Size:** 32 | **Epochs:** 10 | **LR:** 0.001  
**Train Samples:** 850 | **Validation Samples:** 214

## 1. Overall Validation Metrics

| Metric | Value |
| --- | --- |
| Accuracy | 0.8458 |
| Balanced Accuracy | 0.8318 |
| Macro ROC-AUC (OvR) | 0.9662 |
| Weighted ROC-AUC (OvR) | 0.9654 |
| Matthews Corr Coef (MCC) | 0.7885 |
| Cohen's Kappa | 0.7870 |
| Log Loss | 0.4534 |

## 2. Per-Class Detailed Metrics

| Class | Support | TP | FP | FN | TN | Precision | Recall (Sensitivity) | Specificity | F1-Score | ROC-AUC | PR-AUC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| foot_mouth | 32 | 24 | 2 | 8 | 180 | 0.9231 | 0.7500 | 0.9890 | 0.8276 | 0.9581 | 0.9047 |
| healthy | 70 | 62 | 17 | 8 | 127 | 0.7848 | 0.8857 | 0.8819 | 0.8322 | 0.9568 | 0.9226 |
| lumpy_skin | 65 | 56 | 8 | 9 | 141 | 0.8750 | 0.8615 | 0.9463 | 0.8682 | 0.9628 | 0.9283 |
| mastitis | 47 | 39 | 6 | 8 | 161 | 0.8667 | 0.8298 | 0.9641 | 0.8478 | 0.9869 | 0.9532 |

## 3. Confusion Matrix (Raw Counts)

| index | Pred: foot_mouth | Pred: healthy | Pred: lumpy_skin | Pred: mastitis |
| --- | --- | --- | --- | --- |
| Actual: foot_mouth | 24 | 4 | 1 | 3 |
| Actual: healthy | 0 | 62 | 5 | 3 |
| Actual: lumpy_skin | 0 | 9 | 56 | 0 |
| Actual: mastitis | 2 | 4 | 2 | 39 |

## 4. Classification Report

```text
              precision    recall  f1-score   support

  foot_mouth     0.9231    0.7500    0.8276        32
     healthy     0.7848    0.8857    0.8322        70
  lumpy_skin     0.8750    0.8615    0.8682        65
    mastitis     0.8667    0.8298    0.8478        47

    accuracy                         0.8458       214
   macro avg     0.8624    0.8318    0.8440       214
weighted avg     0.8509    0.8458    0.8459       214
```

## 5. Visualizations

### Training Curves
![Training Curves](training_curves.png)

### Confusion Matrices
![Confusion Matrices](confusion_matrices.png)

### ROC & Precision-Recall Curves
![ROC and PR Curves](roc_pr_curves.png)

### Per-Class Metrics Comparison
![Per-Class Bar Chart](per_class_bar_chart.png)

### Top Misclassified Samples
![Misclassified Samples](misclassified_samples.png)

## 6. Misclassified Images (Full List & Paths)

**Total Misclassified:** 33 / 214 (15.42%)

| Rank | True | Pred | Confidence (%) | Image Path |
| --- | --- | --- | --- | --- |
| 1 | lumpy_skin | healthy | 99.6100 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_272.png |
| 2 | lumpy_skin | healthy | 99.4000 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_314.png |
| 3 | healthy | lumpy_skin | 98.9300 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_524.png |
| 4 | lumpy_skin | healthy | 98.4700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_251.png |
| 5 | healthy | lumpy_skin | 98.3300 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_480.png |
| 6 | foot_mouth | mastitis | 96.5700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/1-day-vesicle-cow-teat_jpg.rf.802157c0b510d8df573c435b035817ee.jpg |
| 7 | mastitis | healthy | 95.2400 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/Screenshot-2024-09-14-174308_png.rf.979ff639917e50ccdb89e60f2c20467b.jpg |
| 8 | foot_mouth | healthy | 92.4600 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/images (8).jpg |
| 9 | foot_mouth | healthy | 92.2400 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/download (7).jpg |
| 10 | healthy | lumpy_skin | 90.7800 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_582.png |
| 11 | lumpy_skin | healthy | 88.6700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_148.png |
| 12 | mastitis | healthy | 87.5300 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/Screenshot-2024-09-14-170422_png.rf.4c698bae1ffdbc478760b60d39886294.jpg |
| 13 | foot_mouth | healthy | 84.5000 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/Diseased-udder-14_jpg.rf.116bd36af548ead111ea19197ccf76a4.jpg |
| 14 | healthy | mastitis | 80.8700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Non-diseased-udder-39_jpg.rf.c39f2d488ef758e0df2ec1f8eec51960.jpg |
| 15 | mastitis | lumpy_skin | 80.5800 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/Picture30-400x284.jpg |
| 16 | foot_mouth | healthy | 78.8000 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/Diseased-dental-pad-33_jpg.rf.66b28ceffeff04579b2f67441b6ddb78.jpg |
| 17 | foot_mouth | lumpy_skin | 77.1900 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/images (19).jpg |
| 18 | mastitis | healthy | 75.8300 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/images (16).jpg |
| 19 | lumpy_skin | healthy | 75.0600 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_239.png |
| 20 | lumpy_skin | healthy | 71.9600 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_255.png |
| 21 | healthy | lumpy_skin | 70.1400 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_514.png |
| 22 | mastitis | healthy | 67.9500 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/-2024-09-14-161502_png.rf.55d2937dbc85338cf024e2c5452b556e.jpg |
| 23 | healthy | lumpy_skin | 66.2400 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_475.png |
| 24 | foot_mouth | mastitis | 61.5800 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/images (9).jpg |
| 25 | healthy | mastitis | 61.3700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Non-diseased-udder-1_jpeg.rf.e2924d71d80ec018e87c964be8972c7f.jpg |
| 26 | healthy | mastitis | 60.1600 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Non-diseased-udder-11_jpg.rf.2add2687ca67ddd37700e224108c23fb.jpg |
| 27 | mastitis | foot_mouth | 58.6500 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/Picture30-1-400x284.jpg |
| 28 | mastitis | foot_mouth | 58.5500 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/Screenshot-2024-09-14-180125_png.rf.930edb74c990c3a5ad22535f76d7deca.jpg |
| 29 | lumpy_skin | healthy | 56.2000 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_241.png |
| 30 | lumpy_skin | healthy | 51.0700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_4.png |
| 31 | lumpy_skin | healthy | 47.4800 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_238.png |
| 32 | mastitis | lumpy_skin | 45.2400 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/Screenshot-2024-09-14-161849_png.rf.34afad942350ccef71cfc7c0f3d0c57e.jpg |
| 33 | foot_mouth | mastitis | 42.8000 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/Diseased-udder-15_jpg.rf.e912e3fe87bfa1bd8507bbbe7c811323.jpg |
