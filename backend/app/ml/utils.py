import pandas as pd
from sklearn.metrics import mean_squared_error, r2_score

def evaluate_model(y_test, y_pred):
    mse = mean_squared_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)

    return mse, r2

def load_data(file_path):
    # Load data here
    data = pd.read_csv(file_path)
    X = data.drop('target_column', axis=1)
    y = data['target_column']
    return X, y
