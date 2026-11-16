"""
Formularele aplicației, pe funcționalități (core/forms/<funcționalitate>.py).
Totul e re-exportat aici: `from core.forms import InvitatieForm` funcționează ca înainte.
"""

from .buget import BudgetCategoryForm, BudgetCurrencyForm, BudgetItemForm  # noqa: F401
from .cont import AccountPasswordChangeForm, LoginEmailForm, ProfileInfoForm, SignupForm  # noqa: F401
from .invitatie import TIME_RE, InvitatieForm  # noqa: F401
