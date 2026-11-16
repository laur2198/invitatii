"""Servicii: cum se afișează un utilizator.

Username-ul e generat aleator (B18) și nu se arată nicăieri: în locul lui, numele complet sau emailul.
"""


def nume_afisat(user) -> str:
    """Numele complet, altfel emailul; gol pentru user lipsă."""
    if user is None:
        return ""
    return (user.get_full_name() or "").strip() or user.email or ""


def prenume_salut(user) -> str:
    """Prenumele pentru saluturi („Bun venit, Ana!”); gol dacă nu există (salutul rămâne fără nume)."""
    return (getattr(user, "first_name", "") or "").strip()
