from django import forms
from django.contrib.auth.forms import SetPasswordForm, UserCreationForm
from django.contrib.auth.models import User


def _is_gmail_email(email):
    if not email:
        return False
    domain = email.rsplit('@', 1)[1].lower() if '@' in email else ''
    return domain in {'gmail.com', 'googlemail.com'}


class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="Gmail manzilingizni kiriting")

    class Meta:
        model = User
        fields = ['username', 'email']

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip()
        if not _is_gmail_email(email):
            raise forms.ValidationError('Faqat Gmail yoki Google Mail manzillariga ruxsat beriladi.')
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Bu Gmail manzili allaqachon ro\'yxatdan o\'tgan.')
        return email


class EmailPasswordResetForm(forms.Form):
    email = forms.EmailField(label='Email manzili', required=True)

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip()
        if not _is_gmail_email(email):
            raise forms.ValidationError('Parolni tiklash faqat Gmail manziliga yuboriladi.')
        return email


class EmailLoginForm(forms.Form):
    email = forms.CharField(
        label='Foydalanuvchi nomi yoki Email',
        required=True,
        widget=forms.TextInput(attrs={'placeholder': 'username yoki example@gmail.com'}),
    )
    password = forms.CharField(label='Parol', widget=forms.PasswordInput, strip=False)


class ContestTeamForm(forms.Form):
    team_name = forms.CharField(label='Jamoa nomi', max_length=120)
    members = forms.CharField(
        label='Ishtirokchilar',
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'username1, username2, user@gmail.com'})
    )

    def clean_members(self):
        raw = (self.cleaned_data.get('members') or '').strip()
        if not raw:
            return []
        items = []
        for value in raw.replace(';', ',').split(','):
            item = value.strip()
            if item:
                items.append(item)
        if len(items) < 1:
            raise forms.ValidationError('Kamida bitta qo\'shimcha ishtirokchi kiriting.')
        return items


class GmailSetPasswordForm(SetPasswordForm):
    new_password1 = forms.CharField(
        label='Yangi parol',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'placeholder': 'Yangi parolni kiriting'}),
    )
    new_password2 = forms.CharField(
        label='Yangi parolni tasdiqlash',
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'placeholder': 'Yangi parolni qayta kiriting'}),
    )