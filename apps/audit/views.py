from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from apps.catalog.models import Genre, MediaAsset, Title
from apps.subscriptions.models import Subscription
from apps.support.models import SupportInquiry

from .forms import StaffMediaAssetForm, StaffTitleForm
from .models import AuditEvent
from .services import log_audit_event

User = get_user_model()


def _is_staff_or_editor(user) -> bool:
    return user.is_authenticated and (
        user.is_superuser
        or user.is_staff
        or user.groups.filter(name__in=["catalog_editor", "support", "administrator"]).exists()
    )


staff_required = user_passes_test(_is_staff_or_editor)


@login_required
@staff_required
def staff_dashboard_view(request):
    titles_qs = Title.objects.all().order_by("-updated_at")
    paginator = Paginator(titles_qs, 15)
    titles_page = paginator.get_page(request.GET.get("page"))

    inquiries = SupportInquiry.objects.all()[:6]
    recent_audits = AuditEvent.objects.select_related("actor").all()[:8]
    sub_counts = {
        "total_users": User.objects.count(),
        "published_titles": Title.objects.filter(status=Title.STATUS_PUBLISHED).count(),
        "draft_titles": Title.objects.filter(status=Title.STATUS_DRAFT).count(),
        "active_subs": Subscription.objects.filter(status=Subscription.STATUS_ACTIVE).count(),
    }
    return render(
        request,
        "admin_console/dashboard.html",
        {
            "titles_page": titles_page,
            "inquiries": inquiries,
            "recent_audits": recent_audits,
            "stats": sub_counts,
        },
    )


@login_required
@staff_required
def staff_title_edit_view(request, slug: str | None = None):
    instance = get_object_or_404(Title, slug=slug) if slug else None
    form = StaffTitleForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        log_audit_event(
            request.user,
            "title.updated" if instance else "title.created",
            "Title",
            obj.id,
            f"{obj.title} saved with status={obj.status}",
        )
        messages.success(request, f'Saved "{obj.title}" ({obj.get_status_display()}).')
        return redirect("staff:title_edit", slug=obj.slug)

    assets = instance.media_assets.all() if instance else []
    asset_form = StaffMediaAssetForm()
    return render(
        request,
        "admin_console/title_editor.html",
        {"form": form, "title_obj": instance, "assets": assets, "asset_form": asset_form, "genres": Genre.objects.all()},
    )


@login_required
@staff_required
@require_POST
def staff_title_publish_view(request, slug: str):
    title_obj = get_object_or_404(Title, slug=slug)
    new_status = request.POST.get("status", Title.STATUS_PUBLISHED)
    if new_status in dict(Title.STATUS_CHOICES):
        title_obj.status = new_status
        title_obj.save(update_fields=["status", "updated_at"])
        log_audit_event(request.user, "title.status_changed", "Title", title_obj.id, f"Status set to {new_status}")
        messages.success(request, f'Updated "{title_obj.title}" status to {title_obj.get_status_display()}.')
    return redirect("staff:dashboard")


@login_required
@staff_required
@require_POST
def staff_register_asset_view(request, slug: str):
    title_obj = get_object_or_404(Title, slug=slug)
    form = StaffMediaAssetForm(request.POST, request.FILES)
    if form.is_valid():
        asset = form.save(commit=False)
        asset.title = title_obj
        uploaded = form.cleaned_data.get("uploaded_file")
        if uploaded:
            safe_name = f"{slugify(title_obj.slug)}-{Path(uploaded.name).name}"
            dest = Path(settings.MEDIA_ROOT) / "videos" / safe_name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with open(dest, "wb") as fh:
                for chunk in uploaded.chunks():
                    fh.write(chunk)
            asset.storage_key = f"videos/{safe_name}"
        asset.save()
        log_audit_event(
            request.user,
            "media_asset.registered",
            "MediaAsset",
            asset.id,
            f"Registered {asset.asset_type} ({asset.license_type}) for {title_obj.title}",
        )
        messages.success(request, "Media asset registered and provenance logged.")
    else:
        messages.error(request, f"Asset validation error: {form.errors.as_text()}")
    return redirect("staff:title_edit", slug=title_obj.slug)


@login_required
@staff_required
def staff_audit_log_view(request):
    paginator = Paginator(AuditEvent.objects.select_related("actor").all(), 25)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "admin_console/audit_log.html", {"page_obj": page_obj})


@login_required
@staff_required
def staff_support_lookup_view(request):
    q = request.GET.get("q", "").strip()
    users = []
    if q:
        users = list(User.objects.filter(email__icontains=q)[:10])
    inquiries = SupportInquiry.objects.all()[:20]
    return render(request, "admin_console/support_lookup.html", {"query": q, "users": users, "inquiries": inquiries})
