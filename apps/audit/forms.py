from pathlib import Path

from django import forms
from django.core.exceptions import ValidationError

from apps.catalog.models import MediaAsset, Title

ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".m3u8"}


class StaffTitleForm(forms.ModelForm):
    class Meta:
        model = Title
        fields = (
            "title",
            "alternate_title",
            "slug",
            "tagline",
            "description",
            "kind",
            "status",
            "available_from",
            "available_until",
            "release_year",
            "maturity_rating",
            "runtime_minutes",
            "language",
            "poster_image",
            "backdrop_image",
            "is_featured",
        )


class StaffMediaAssetForm(forms.ModelForm):
    uploaded_file = forms.FileField(required=False, help_text="Optional local MP4 upload (max 25MB in dev).")

    class Meta:
        model = MediaAsset
        fields = ("asset_type", "storage_key", "source_url", "quality_label", "duration_seconds", "license_type", "license_notes", "is_active")

    def clean_uploaded_file(self):
        f = self.cleaned_data.get("uploaded_file")
        if not f:
            return f
        ext = Path(f.name).suffix.lower()
        if ext not in ALLOWED_VIDEO_EXTENSIONS:
            raise ValidationError("Only .mp4 or .m3u8 media files are permitted.")
        if f.size > 25 * 1024 * 1024:
            raise ValidationError("Uploaded sample file exceeds 25 MB development upload limit.")
        return f

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("uploaded_file") and not cleaned.get("storage_key") and not cleaned.get("source_url"):
            raise ValidationError("Provide an uploaded MP4, storage key, or licensed URL.")
        return cleaned
