from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from apps.events.models import Invitatie
from .models import BudgetCategory, BudgetItem
from .forms import BudgetCurrencyForm, BudgetItemForm, BudgetCategoryForm
from .services import BudgetService

@login_required
def budget_summary(request):
    # Helper rapid pentru a lua invitatia curenta
    inv_id = request.GET.get("inv")
    qs = Invitatie.objects.filter(owner=request.user)
    invitation = get_object_or_404(qs, pk=inv_id) if inv_id else qs.first()
    
    if not invitation:
        return redirect('events:create')

    # Logica Formular Moneda
    if request.method == "POST" and "currency" in request.POST:
        c_form = BudgetCurrencyForm(request.POST, instance=invitation)
        if c_form.is_valid():
            c_form.save()
            return redirect(request.get_full_path())
    else:
        c_form = BudgetCurrencyForm(instance=invitation)

    BudgetService.ensure_default_categories(invitation)
    
    context = {
        "invitation": invitation,
        "kpis": BudgetService.get_summary(invitation),
        "categories": BudgetService.get_categories(invitation),
        "currency_form": c_form,
        "sidebar_active": "budget"
    }
    return render(request, "dashboard/budget/summary.html", context)

# ... (Aici ar urma view-urile pentru Item Create/Edit/Delete care sunt similare cu originalul
#      dar folosind namespace-ul 'finance' la redirect)