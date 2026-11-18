
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

User = get_user_model()


class PatientRegistrationForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            "placeholder": "Enter your first name",
        })
    )

    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            "placeholder": "Enter your last name",
        })
    )

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            "placeholder": "Enter your email",
        })
    )

    contact_number = forms.CharField(
        max_length=20,
        required=True,
        widget=forms.TextInput(attrs={
            "placeholder": "Enter your contact number",
        })
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "first_name",
            "last_name",
            "email",
            "contact_number",
            "password1",
            "password2",
        )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "This email is already registered."
            )

        return email

    def save(self, commit=True):
        user = super().save(commit=False)

        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]
        user.contact_number = self.cleaned_data["contact_number"]

        if hasattr(user, "role"):
            user.role = "PATIENT"

        if commit:
            user.save()

        return user


class ProfileUpdateForm(forms.ModelForm):

    class Meta:
        model = User
        fields = (
            "first_name",
            "last_name",
            "email",
            "contact_number",
        )

        widgets = {
            "first_name": forms.TextInput(attrs={
                "class": "form-input",
            }),
            "last_name": forms.TextInput(attrs={
                "class": "form-input",
            }),
            "email": forms.EmailInput(attrs={
                "class": "form-input",
            }),
            "contact_number": forms.TextInput(attrs={
                "class": "form-input",
            }),
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(
            email__iexact=email
        ).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(
                "This email is already being used."
            )

        return email
