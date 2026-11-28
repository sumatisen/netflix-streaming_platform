from django import forms

from .models import ViewerProfile


class ProfileForm(forms.ModelForm):
    class Meta:
        model = ViewerProfile
        fields = (
            "name",
            "avatar_key",
            "preferred_language",
            "maturity_level",
            "is_kids",
            "autoplay_next",
            "autoplay_previews",
            "preferred_subtitles",
            "preferred_audio",
            "reduce_motion",
        )
