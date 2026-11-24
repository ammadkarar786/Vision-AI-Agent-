# Cow Disease Classifier — DenseNet-121 Evaluation Report

**Generated:** 2026-11-23 10:21:15  
**Model Architecture:** DenseNet-121 (`torchvision.models.densenet121`, ImageNet pretrained)  
**Dataset Root:** `/kaggle/input/datasets/ammad786/cow-disease-dataset/dataset`  
**Train Samples:** 850 | **Validation Samples:** 214 | **Classes:** foot_mouth, healthy, lumpy_skin, mastitis  
**Hyperparameters:** Image Size=224x224, Batch Size=32, Epochs=10, LR=0.001, Optimizer=Adam, Scheduler=StepLR(step=4, gamma=0.1)  
**Training Time:** 1.8 min | **Best Validation Accuracy:** 0.8785

## 1. Overall Validation Metrics (DenseNet-121)

| Metric | Value |
| --- | --- |
| Accuracy | 0.8785 |
| Balanced Accuracy | 0.8805 |
| Macro ROC-AUC (OvR) | 0.9672 |
| Weighted ROC-AUC (OvR) | 0.9667 |
| Matthews Corr Coef (MCC) | 0.8346 |
| Cohen's Kappa | 0.8338 |
| Log Loss | 0.4036 |

## 2. Per-Class Detailed Metrics (DenseNet-121)

| Class | Support | TP | FP | FN | TN | Precision | Recall (Sensitivity) | Specificity | F1-Score | ROC-AUC | PR-AUC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| foot_mouth | 32 | 27 | 3 | 5 | 179 | 0.9000 | 0.8438 | 0.9835 | 0.8710 | 0.9578 | 0.9047 |
| healthy | 70 | 58 | 7 | 12 | 137 | 0.8923 | 0.8286 | 0.9514 | 0.8593 | 0.9559 | 0.9204 |
| lumpy_skin | 65 | 58 | 9 | 7 | 140 | 0.8657 | 0.8923 | 0.9396 | 0.8788 | 0.9679 | 0.9104 |
| mastitis | 47 | 45 | 7 | 2 | 160 | 0.8654 | 0.9574 | 0.9581 | 0.9091 | 0.9871 | 0.9394 |

## 3. Confusion Matrix — Raw Counts (DenseNet-121)

| index | Pred: foot_mouth | Pred: healthy | Pred: lumpy_skin | Pred: mastitis |
| --- | --- | --- | --- | --- |
| Actual: foot_mouth | 27 | 1 | 2 | 2 |
| Actual: healthy | 0 | 58 | 7 | 5 |
| Actual: lumpy_skin | 2 | 5 | 58 | 0 |
| Actual: mastitis | 1 | 1 | 0 | 45 |

## 4. Classification Report (DenseNet-121)

```text
              precision    recall  f1-score   support

  foot_mouth     0.9000    0.8438    0.8710        32
     healthy     0.8923    0.8286    0.8593        70
  lumpy_skin     0.8657    0.8923    0.8788        65
    mastitis     0.8654    0.9574    0.9091        47

    accuracy                         0.8785       214
   macro avg     0.8808    0.8805    0.8795       214
weighted avg     0.8795    0.8785    0.8779       214
```

## 5. Visualizations (DenseNet-121)

### Training Curves
![DenseNet-121 Training Curves](densenet121_training_curves.png)

### Confusion Matrices
![DenseNet-121 Confusion Matrices](densenet121_confusion_matrices.png)

### ROC & Precision-Recall Curves
![DenseNet-121 ROC and PR Curves](densenet121_roc_pr_curves.png)

### Per-Class Metrics Comparison
![DenseNet-121 Per-Class Bar Chart](densenet121_per_class_bar_chart.png)

### Top Misclassified Samples
![DenseNet-121 Misclassified Samples](densenet121_misclassified_samples.png)

## 6. Misclassified Images — Full List & Paths (DenseNet-121)

**Total Misclassified:** 26 / 214 (12.15%)

| Rank | True | Pred | Confidence (%) | Image Path |
| --- | --- | --- | --- | --- |
| 1 | healthy | lumpy_skin | 99.9300 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_524.png |
| 2 | lumpy_skin | healthy | 99.4800 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_272.png |
| 3 | foot_mouth | mastitis | 99.1900 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/1-day-vesicle-cow-teat_jpg.rf.802157c0b510d8df573c435b035817ee.jpg |
| 4 | healthy | mastitis | 95.9700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Non-diseased-udder-1_jpeg.rf.e2924d71d80ec018e87c964be8972c7f.jpg |
| 5 | healthy | lumpy_skin | 95.5700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_480.png |
| 6 | lumpy_skin | healthy | 91.7300 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_251.png |
| 7 | foot_mouth | healthy | 90.6100 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/download (7).jpg |
| 8 | lumpy_skin | healthy | 88.8200 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_314.png |
| 9 | healthy | mastitis | 88.1900 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Non-diseased-udder-11_jpg.rf.2add2687ca67ddd37700e224108c23fb.jpg |
| 10 | lumpy_skin | healthy | 87.4700 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_255.png |
| 11 | foot_mouth | mastitis | 83.3000 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/Diseased-udder-15_jpg.rf.e912e3fe87bfa1bd8507bbbe7c811323.jpg |
| 12 | healthy | lumpy_skin | 82.5100 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_582.png |
| 13 | foot_mouth | lumpy_skin | 76.1600 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/images (19).jpg |
| 14 | healthy | lumpy_skin | 74.8900 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_475.png |
| 15 | healthy | mastitis | 74.7500 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Non-diseased-udder-14_jpg.rf.495316a6eca2f7fbe871afa3f53a68cc.jpg |
| 16 | foot_mouth | lumpy_skin | 74.4800 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/foot_mouth/images (8).jpg |
| 17 | lumpy_skin | foot_mouth | 73.1200 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_4.png |
| 18 | mastitis | healthy | 70.0600 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/Screenshot-2024-09-14-170422_png.rf.4c698bae1ffdbc478760b60d39886294.jpg |
| 19 | healthy | mastitis | 68.4500 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Non-diseased-udder-39_jpg.rf.c39f2d488ef758e0df2ec1f8eec51960.jpg |
| 20 | healthy | mastitis | 65.4100 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Non-diseased-udder-25_jpg.rf.2ec0da1d4444256f00cc8fcc7e38b296.jpg |
| 21 | healthy | lumpy_skin | 63.2300 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_511.png |
| 22 | lumpy_skin | healthy | 62.4300 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_239.png |
| 23 | healthy | lumpy_skin | 57.7600 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_557.png |
| 24 | mastitis | foot_mouth | 53.3400 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/mastitis/Picture30-1-400x284.jpg |
| 25 | healthy | lumpy_skin | 50.7500 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/healthy/Normal_Skin_526.png |
| 26 | lumpy_skin | foot_mouth | 49.8800 | /kaggle/input/datasets/ammad786/cow-disease-dataset/dataset/val/lumpy_skin/Lumpy_Skin_137.png |
