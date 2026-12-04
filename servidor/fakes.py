"""Modelos falsos con la misma interfaz que los reales (tests y servidor local)."""
import numpy as np

from app import COLUMNAS

VALORES = {
    "Gender": ["Boy", "Girl"],
    "Age": ["1-5", "6-10", "11-15", "16-20", "21-25", "26-30"],
    "Education Level": ["School", "College", "University"],
    "Institution Type": ["Government", "Non Government"],
    "IT Student": ["No", "Yes"],
    "Location": ["No", "Yes"],
    "Load-shedding": ["Low", "High"],
    "Financial Condition": ["Poor", "Mid", "Rich"],
    "Internet Type": ["Wifi", "Mobile Data"],
    "Network Type": ["2G", "3G", "4G"],
    "Class Duration": ["0", "1-3", "3-6"],
    "Self Lms": ["No", "Yes"],
    "Device": ["Computer", "Mobile", "Tab"],
}


class FakePerrosGatos:
    def __init__(self, prob_perro=0.9):
        self.prob_perro = prob_perro

    def predict(self, lote):
        assert lote.shape == (1, 100, 100, 3)
        return np.array([[self.prob_perro]])


class FakeCategorizador:
    def transform(self, tabla):
        assert list(tabla.columns) == COLUMNAS
        for c in COLUMNAS:
            if tabla[c].iloc[0] not in VALORES[c]:
                raise ValueError(f"Found unknown categories in column {c}")
        return np.zeros((1, len(COLUMNAS)))


class FakeAdaptabilidad:
    classes_ = np.array([0, 1, 2])

    def predict(self, x):
        return np.array([2])

    def predict_proba(self, x):
        return np.array([[0.2, 0.1, 0.7]])


class FakeCodificadorY:
    _N = {0: "High", 1: "Low", 2: "Moderate"}

    def inverse_transform(self, valores):
        return np.array([self._N[int(v)] for v in valores])
