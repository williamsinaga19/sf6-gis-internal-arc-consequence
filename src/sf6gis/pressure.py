"""Kenaikan tekanan orde-pertama dalam kompartemen tertutup akibat energi busur (modul TERPISAH dari model konsekuensi).

Gas ideal pada volume tetap: dP = (kappa - 1) * dU / V, dengan dU = kp * E_arc (Gorenc dkk. 2018, pers. 2-3:
``kp`` adalah bagian energi busur yang memanaskan gas). Modul ini TIDAK dipakai oleh model konsekuensi utama; ia hanya
dipakai di analisis validasi untuk membaca ``kp`` tersirat dari data uji. Karena ``kp`` tidak bisa diprediksi dari
parameter model ini, mencocokkannya ke data adalah KALIBRASI, bukan validasi.
"""
from __future__ import annotations

from .config import GAMMA_SF6


def delta_p_closed(e_j: float, v_m3: float, kp: float, kappa: float = GAMMA_SF6) -> float:
    """Kenaikan tekanan (Pa) pada volume tertutup v_m3 bila fraksi kp dari e_j (J) memanaskan gas."""
    return (kappa - 1.0) * kp * e_j / v_m3


def implied_kp(delta_p_pa: float, e_j: float, v_m3: float, kappa: float = GAMMA_SF6) -> float:
    """Faktor kp yang diperlukan agar ``delta_p_closed`` sama dengan kenaikan tekanan terukur."""
    return delta_p_pa * v_m3 / ((kappa - 1.0) * e_j)
