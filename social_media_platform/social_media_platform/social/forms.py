from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.files.uploadedfile import UploadedFile

from .models import Comment, Post, Profile

User = get_user_model()
MAX_IMAGE_MB = 5


def style_fields(form):
    """Give every text-like widget the shared .input class."""
    for field in form.fields.values():
        if isinstance(field.widget, (forms.CheckboxInput, forms.FileInput)):
            continue
        field.widget.attrs["class"] = (field.widget.attrs.get("class", "") + " input").strip()


def check_image_size(image):
    if isinstance(image, UploadedFile) and image.size > MAX_IMAGE_MB * 1024 * 1024:
        raise forms.ValidationError(f"Image must be {MAX_IMAGE_MB} MB or smaller.")
    return image


class RegisterForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("first_name", "last_name", "username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
        self.fields["email"].required = True
        self.fields["first_name"].widget.attrs["placeholder"] = "Priya"
        self.fields["last_name"].widget.attrs["placeholder"] = "Reddy"
        self.fields["username"].widget.attrs["placeholder"] = "priya_reddy"
        self.fields["email"].widget.attrs["placeholder"] = "you@example.com"
        self.fields["username"].help_text = "Letters, digits and @/./+/-/_ only."
        self.fields["password1"].help_text = "At least 8 characters."
        self.fields["password2"].help_text = ""
        style_fields(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs["placeholder"] = "Your username"
        self.fields["password"].widget.attrs["placeholder"] = "Your password"
        style_fields(self)


class PostForm(forms.ModelForm):
    remove_image = forms.BooleanField(required=False, label="Remove photo")

    class Meta:
        model = Post
        fields = ["content", "image"]
        widgets = {
            "content": forms.Textarea(attrs={"rows": 4, "placeholder": "What's on your mind?", "class": "input"}),
            "image": forms.FileInput(attrs={"accept": "image/*", "class": "sr-only", "data-image-input": ""}),
        }

    def clean_image(self):
        return check_image_size(self.cleaned_data.get("image"))

    def clean(self):
        cleaned = super().clean()
        content = (cleaned.get("content") or "").strip()
        cleaned["content"] = content
        image = cleaned.get("image")
        new_upload = isinstance(image, UploadedFile)
        has_image = new_upload or (bool(image) and not cleaned.get("remove_image"))
        if not content and not has_image:
            raise forms.ValidationError("Write something or add a photo before posting.")
        return cleaned

    def save(self, commit=True):
        post = super().save(commit=False)
        if self.cleaned_data.get("remove_image") and not isinstance(self.cleaned_data.get("image"), UploadedFile):
            post.image.delete(save=False)
        if commit:
            post.save()
        return post


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["text"]
        widgets = {"text": forms.Textarea(attrs={"rows": 1, "placeholder": "Add a comment…", "class": "input"})}


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["email"].required = True
        style_fields(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Another account already uses this email.")
        return email


class ProfileForm(forms.ModelForm):
    remove_avatar = forms.BooleanField(required=False, label="Remove current photo")
    remove_cover = forms.BooleanField(required=False, label="Remove current cover")

    class Meta:
        model = Profile
        fields = ["bio", "location", "website", "avatar", "cover"]
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 3, "placeholder": "Tell people a little about yourself"}),
            "location": forms.TextInput(attrs={"placeholder": "City, Country"}),
            "website": forms.URLInput(attrs={"placeholder": "https://your-site.com"}),
            "avatar": forms.FileInput(attrs={"accept": "image/*", "class": "sr-only", "data-preview-bg": "#avatarPreview"}),
            "cover": forms.FileInput(attrs={"accept": "image/*", "class": "sr-only", "data-preview-bg": "#coverPreview"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style_fields(self)

    def clean_avatar(self):
        return check_image_size(self.cleaned_data.get("avatar"))

    def clean_cover(self):
        return check_image_size(self.cleaned_data.get("cover"))

    def save(self, commit=True):
        profile = super().save(commit=False)
        for name in ("avatar", "cover"):
            if self.cleaned_data.get(f"remove_{name}") and not isinstance(self.cleaned_data.get(name), UploadedFile):
                getattr(profile, name).delete(save=False)
        if commit:
            profile.save()
        return profile
