# Sports Body Fat Prediction

## Project Overview

This project explores machine learning techniques for predicting athletes' body fat percentage using basic physical and body composition features.

The main objectives are to compare different feature selection strategies, evaluate model performance through cross-validation, and analyze prediction errors on an independent test set.

**Note:** This is an educational and exploratory project based on a small synthetic dataset. The results are not scientifically validated and should not be used for real-world athlete assessment.

## Dataset

The dataset contains 10 synthetic athlete records with the following features:

- Age
- Weight
- Height
- Muscle Mass
- BMI (calculated from height and weight)

**Target variable:** Body Fat Percentage

## Methodology

1. Data preparation and BMI calculation
2. Train-test split (80% training, 20% testing)
3. Four-fold cross-validation on the training set
4. Comparison of three modeling approaches:
   - Baseline Model: All features
   - Feature Selection Model
   - Two-Feature Model: Height and Muscle Mass
5. Feature stability analysis
6. Final evaluation on the independent test set
7. Residual analysis and visualization

A Pipeline-based approach was used to prevent data leakage during cross-validation.

## Model Evaluation

### Cross-Validation Results

| Model | Mean MAE | Std |
|---|---:|---:|
| Baseline (All Features) | 1.10125 | 0.565899 |
| Feature Selection | 1.03875 | 0.399756 |
| Two-Feature Model | 0.94000 | 0.302386 |

The Two-Feature Model achieved the lowest mean MAE and standard deviation among the evaluated approaches.

### Feature Stability

| Feature | Selection Frequency |
|---|---:|
| Age | 0% |
| Weight | 50% |
| Height | 100% |
| Muscle Mass | 100% |
| BMI | 0% |

Height and muscle mass were selected consistently across all four cross-validation folds.

### Feature Importance

| Feature | Importance |
|---|---:|
| Height | 0.387111 |
| Muscle Mass | 0.320846 |
| Weight | 0.165941 |
| BMI | 0.087582 |
| Age | 0.038519 |

## Final Test Results

The final model was evaluated on two unseen test samples.

| Athlete | Actual | Predicted | Absolute Error |
|---|---:|---:|---:|
| I | 12.00 | 13.60 | 1.60 |
| B | 16.00 | 18.06 | 2.06 |

**Final Test MAE: 1.83**

Both test predictions were higher than the actual values. However, the test set is too small to draw conclusions about general prediction bias.

## Visualizations

### Feature Importance

![Feature Importance](images/body-fat-prediction-plot_1.png)

### Residual Analysis

![Residual Analysis](images/body-fat-prediction-plot_2.png)

### Actual vs Predicted

![Actual vs Predicted](images/body-fat-prediction-plot_3.png)

## Project Structure

```text
sports-ai-advisor/
│
├── day14_sports_project_final.py
├── README.md
├── requirements-day14.txt
│
└── images/
    ├── body-fat-prediction-plot_1.png
    ├── body-fat-prediction-plot_2.png
    └── body-fat-prediction-plot_3.png
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/ZahraSportAI/sports-ai-advisor.git
cd sports-ai-advisor
```

### 2. Install dependencies

```bash
pip install -r requirements-day14.txt
```

### 3. Run the project

```bash
python day14_sports_project_final.py
```

## Limitations

- The dataset contains only 10 synthetic samples.
- The test set contains only two observations.
- Model performance may change substantially with different data.
- Feature importance does not establish causal relationships.
- The results are not suitable for clinical, diagnostic, or real-world sports decisions.

## Technologies

- Python
- Pandas
- NumPy
- Matplotlib
- Scikit-learn

## Author

**Zahra Ahmadi**

Sports Physiology | Machine Learning | Sports Data Analysis
