from fastapi import Request

from app.ml.predict import FilterHealthPredictor


def get_predictor(request: Request) -> FilterHealthPredictor:
    """The predictor is created once at start-up (see main.py) and shared by all requests."""
    return request.app.state.predictor