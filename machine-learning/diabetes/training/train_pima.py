import joblib
import pandas as pd
import probability
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
import numpy as np
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

columns = [
    "Pregnancies",
    "Glucose",
    "BloodPressure",
    "SkinThickness",
    "Insulin",
    "BMI",
    "DiabetesPedigreeFunction",
    "Age",
    "Outcome"
]

df = pd.read_csv("pima-indians-diabetes.csv", header=None, names=columns)

print(df.head())
print(df.info())

# Separate features and target

X = df.drop("Outcome", axis=1)
y = df["Outcome"]

# Split the dataset

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

missing_zero_cols = [
    "Glucose",
    "BloodPressure",
    "SkinThickness",
    "Insulin",
    "BMI"
]

X_train = X_train.copy()
X_test = X_test.copy()

# Create a preprocessing and training pipeline

X_train[missing_zero_cols] = (
    X_train[missing_zero_cols].replace(0, np.nan)
)

X_test[missing_zero_cols] = (
    X_test[missing_zero_cols].replace(0, np.nan)
)

preprocessing = ColumnTransformer([
    (
        "medical",
        Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler())
        ]),
        missing_zero_cols
    ),
    (
        "other",
        StandardScaler(),
        ["Pregnancies", "DiabetesPedigreeFunction", "Age"]
    )
])

model = Pipeline([
    ("preprocessing", preprocessing),
    ("classifier", LogisticRegression(max_iter=1000))
])

model.fit(X_train, y_train)

# Evaluate the model
predictions = model.predict(X_test)

print("Accuracy:", accuracy_score(y_test, predictions))

print(classification_report(y_test, predictions))

print(confusion_matrix(y_test, predictions))

# Make a prediction
patient = X_test.iloc[[0]]

prediction = model.predict(patient)

probability = model.predict_proba(patient)

print("Predicted class:", prediction[0])

print("Class probabilities:", probability[0])

joblib.dump(model, "diabetes_model.joblib")
print("Model saved successfully!")