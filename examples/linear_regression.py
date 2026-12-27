"""Linear regression practice with fictional study hours and grades.

Install: python -m pip install scikit-learn
Run: python examples/linear_regression.py
"""

from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split


def main():
    # Each row contains one feature: hours studied.
    hours = [[1], [2], [3], [4], [5], [6], [7], [8], [9], [10]]
    grades = [52, 56, 63, 65, 71, 74, 80, 83, 89, 94]

    train_x, test_x, train_y, test_y = train_test_split(
        hours, grades, test_size=0.3, random_state=42
    )
    model = LinearRegression()
    model.fit(train_x, train_y)
    predictions = model.predict(test_x)

    print(f"Mean absolute error: {mean_absolute_error(test_y, predictions):.2f}")
    print(f"Estimated grade for 5 study hours: {model.predict([[5]])[0]:.1f}")


if __name__ == "__main__":
    main()
