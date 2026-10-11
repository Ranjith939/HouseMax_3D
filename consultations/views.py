from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from django_ratelimit.decorators import ratelimit

from .forms import ConsultationForm


@require_http_methods(["GET", "POST"])
@ratelimit(key="ip", rate="5/h", method="POST", block=True)
def submit(request):
    """Consultation form, rendered inside the home-page dialog via HTMX (or standalone)."""
    initial = {}
    if request.user.is_authenticated:
        initial = {"name": request.user.get_full_name(), "email": request.user.email, "phone": request.user.phone}
    form = ConsultationForm(request.POST or None, initial=initial)
    if request.method == "POST":
        if form.is_spam():
            return render(request, "consultations/_thanks.html")
        if form.is_valid():
            consultation = form.save(commit=False)
            consultation.user = request.user if request.user.is_authenticated else None
            consultation.save()
            return render(request, "consultations/_thanks.html")
        status = 422
    else:
        status = 200
    template = "consultations/_form.html" if request.headers.get("HX-Request") else "consultations/form.html"
    return render(request, template, {"form": form}, status=status)


CONTACT_PREFILL = {"design": "design", "consultation": "consultation", "order": "order", "product": "product"}


@require_http_methods(["GET", "POST"])
@ratelimit(key="ip", rate="5/h", method="POST", block=True)
def contact(request):
    """Contact form. A success message is only shown after the enquiry has been saved."""
    import logging

    from django.conf import settings
    from django.core.mail import mail_managers

    from .forms import EnquiryForm

    initial = {}
    if request.user.is_authenticated:
        initial = {"name": request.user.get_full_name(), "email": request.user.email, "phone": request.user.phone}
    if request.GET.get("enquiry") in CONTACT_PREFILL:
        initial["enquiry_type"] = CONTACT_PREFILL[request.GET["enquiry"]]
    if request.GET.get("project"):
        initial["reference"] = request.GET["project"][:120]
    form = EnquiryForm(request.POST or None, initial=initial)
    sent, status = False, 200
    if request.method == "POST":
        if form.is_spam():
            sent = True  # pretend success to bots; nothing is stored
        elif form.is_valid():
            enquiry = form.save(commit=False)
            enquiry.user = request.user if request.user.is_authenticated else None
            enquiry.save()
            sent = True
            try:
                mail_managers(f"[HOUSEMAX] {enquiry.get_enquiry_type_display()}: {enquiry.subject}",
                              f"From {enquiry.name} <{enquiry.email}> {enquiry.phone}\n\n{enquiry.message}",
                              fail_silently=False)
            except Exception:  # noqa: BLE001 - the enquiry is saved; staff also see it in /admin/enquiries
                logging.getLogger(__name__).exception("Could not email enquiry %s", enquiry.pk)
        else:
            status = 422
    context = {"form": form, "sent": sent, "contact": settings.CONTACT_DETAILS}
    template = "consultations/_contact_form.html" if request.headers.get("HX-Request") else "consultations/contact.html"
    return render(request, template, context, status=status)
