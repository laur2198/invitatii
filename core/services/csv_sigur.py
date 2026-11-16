"""Servicii: export CSV protejat împotriva injecției de formule (B64, OWASP „CSV Injection”).

Excel / LibreOffice / Google Sheets execută ca formulă o celulă text care începe cu
= + - @ tab sau CR. Textul liber (nume și mesaje de la invitați, titluri) se prefixează cu
apostrof, ca să fie afișat ca text. Valorile numerice (int, float, Decimal) nu sunt formule și
rămân numere: un sold negativ din buget trebuie să se poată aduna în Excel.
"""
import csv
from decimal import Decimal

PERICULOASE = ("=", "+", "-", "@", "\t", "\r")


def celula_sigura(valoare):
    if isinstance(valoare, bool | int | float | Decimal) or valoare is None:
        return valoare
    text = str(valoare)
    return f"'{text}" if text.startswith(PERICULOASE) else text


class WriterSigur:
    """Ca `csv.writer`, dar fiecare celulă text trece prin `celula_sigura`."""

    def __init__(self, fisier, **optiuni):
        self._writer = csv.writer(fisier, **optiuni)

    def writerow(self, rand):
        return self._writer.writerow([celula_sigura(v) for v in rand])

    def writerows(self, randuri):
        for rand in randuri:
            self.writerow(rand)


def writer(fisier, **optiuni) -> WriterSigur:
    return WriterSigur(fisier, **optiuni)
