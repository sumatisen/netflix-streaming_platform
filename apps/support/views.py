from django.contrib import messages
from django.shortcuts import redirect, render

from .forms import SupportInquiryForm


def help_center_view(request):
    initial = {}
    if request.user.is_authenticated:
        initial = {"name": request.user.get_full_name() or request.user.username, "email": request.user.email}

    form = SupportInquiryForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        inquiry = form.save(commit=False)
        if request.user.is_authenticated:
            inquiry.user = request.user
        inquiry.save()
        messages.success(request, "Support request logged. Our team will respond via email.")
        return redirect("support:help")

    topics = [
        "Account & Sign-In",
        "Playback & Streaming Quality",
        "Profiles & Kids Controls",
        "Billing & Subscriptions",
    ]
    return render(request, "support/help.html", {"form": form, "topics": topics})
