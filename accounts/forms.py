from django import forms
from django.contrib.auth import get_user_model, password_validation
from django.conf import settings
from datetime import date
import re
from .models import Profile

User = get_user_model()


# Comprehensive country list with flags and country codes (ALL countries)
# Format: (country_code, flag_emoji, country_name, phone_code)
COUNTRY_DATA = [
    ('', '', 'Select Country', ''),
    ('AF', '🇦🇫', 'Afghanistan', '+93'),
    ('AL', '🇦🇱', 'Albania', '+355'),
    ('DZ', '🇩🇿', 'Algeria', '+213'),
    ('AS', '🇦🇸', 'American Samoa', '+1'),
    ('AD', '🇦🇩', 'Andorra', '+376'),
    ('AO', '🇦🇴', 'Angola', '+244'),
    ('AI', '🇦🇮', 'Anguilla', '+1'),
    ('AG', '🇦🇬', 'Antigua and Barbuda', '+1'),
    ('AR', '🇦🇷', 'Argentina', '+54'),
    ('AM', '🇦🇲', 'Armenia', '+374'),
    ('AW', '🇦🇼', 'Aruba', '+297'),
    ('AU', '🇦🇺', 'Australia', '+61'),
    ('AT', '🇦🇹', 'Austria', '+43'),
    ('AZ', '🇦🇿', 'Azerbaijan', '+994'),
    ('BS', '🇧🇸', 'Bahamas', '+1'),
    ('BH', '🇧🇭', 'Bahrain', '+973'),
    ('BD', '🇧🇩', 'Bangladesh', '+880'),
    ('BB', '🇧🇧', 'Barbados', '+1'),
    ('BY', '🇧🇾', 'Belarus', '+375'),
    ('BE', '🇧🇪', 'Belgium', '+32'),
    ('BZ', '🇧🇿', 'Belize', '+501'),
    ('BJ', '🇧🇯', 'Benin', '+229'),
    ('BM', '🇧🇲', 'Bermuda', '+1'),
    ('BT', '🇧🇹', 'Bhutan', '+975'),
    ('BO', '🇧🇴', 'Bolivia', '+591'),
    ('BA', '🇧🇦', 'Bosnia and Herzegovina', '+387'),
    ('BW', '🇧🇼', 'Botswana', '+267'),
    ('BR', '🇧🇷', 'Brazil', '+55'),
    ('VG', '🇻🇬', 'British Virgin Islands', '+1'),
    ('BN', '🇧🇳', 'Brunei', '+673'),
    ('BG', '🇧🇬', 'Bulgaria', '+359'),
    ('BF', '🇧🇫', 'Burkina Faso', '+226'),
    ('BI', '🇧🇮', 'Burundi', '+257'),
    ('KH', '🇰🇭', 'Cambodia', '+855'),
    ('CM', '🇨🇲', 'Cameroon', '+237'),
    ('CA', '🇨🇦', 'Canada', '+1'),
    ('CV', '🇨🇻', 'Cape Verde', '+238'),
    ('KY', '🇰🇾', 'Cayman Islands', '+1'),
    ('CF', '🇨🇫', 'Central African Republic', '+236'),
    ('TD', '🇹🇩', 'Chad', '+235'),
    ('CL', '🇨🇱', 'Chile', '+56'),
    ('CN', '🇨🇳', 'China', '+86'),
    ('CO', '🇨🇴', 'Colombia', '+57'),
    ('KM', '🇰🇲', 'Comoros', '+269'),
    ('CG', '🇨🇬', 'Congo', '+242'),
    ('CD', '🇨🇩', 'Congo (DRC)', '+243'),
    ('CK', '🇨🇰', 'Cook Islands', '+682'),
    ('CR', '🇨🇷', 'Costa Rica', '+506'),
    ('CI', '🇨🇮', "Côte d'Ivoire", '+225'),
    ('HR', '🇭🇷', 'Croatia', '+385'),
    ('CU', '🇨🇺', 'Cuba', '+53'),
    ('CW', '🇨🇼', 'Curaçao', '+599'),
    ('CY', '🇨🇾', 'Cyprus', '+357'),
    ('CZ', '🇨🇿', 'Czech Republic', '+420'),
    ('DK', '🇩🇰', 'Denmark', '+45'),
    ('DJ', '🇩🇯', 'Djibouti', '+253'),
    ('DM', '🇩🇲', 'Dominica', '+1'),
    ('DO', '🇩🇴', 'Dominican Republic', '+1'),
    ('EC', '🇪🇨', 'Ecuador', '+593'),
    ('EG', '🇪🇬', 'Egypt', '+20'),
    ('SV', '🇸🇻', 'El Salvador', '+503'),
    ('GQ', '🇬🇶', 'Equatorial Guinea', '+240'),
    ('ER', '🇪🇷', 'Eritrea', '+291'),
    ('EE', '🇪🇪', 'Estonia', '+372'),
    ('SZ', '🇸🇿', 'Eswatini', '+268'),
    ('ET', '🇪🇹', 'Ethiopia', '+251'),
    ('FK', '🇫🇰', 'Falkland Islands', '+500'),
    ('FO', '🇫🇴', 'Faroe Islands', '+298'),
    ('FJ', '🇫🇯', 'Fiji', '+679'),
    ('FI', '🇫🇮', 'Finland', '+358'),
    ('FR', '🇫🇷', 'France', '+33'),
    ('GF', '🇬🇫', 'French Guiana', '+594'),
    ('PF', '🇵🇫', 'French Polynesia', '+689'),
    ('GA', '🇬🇦', 'Gabon', '+241'),
    ('GM', '🇬🇲', 'Gambia', '+220'),
    ('GE', '🇬🇪', 'Georgia', '+995'),
    ('DE', '🇩🇪', 'Germany', '+49'),
    ('GH', '🇬🇭', 'Ghana', '+233'),
    ('GI', '🇬🇮', 'Gibraltar', '+350'),
    ('GR', '🇬🇷', 'Greece', '+30'),
    ('GL', '🇬🇱', 'Greenland', '+299'),
    ('GD', '🇬🇩', 'Grenada', '+1'),
    ('GP', '🇬🇵', 'Guadeloupe', '+590'),
    ('GU', '🇬🇺', 'Guam', '+1'),
    ('GT', '🇬🇹', 'Guatemala', '+502'),
    ('GG', '🇬🇬', 'Guernsey', '+44'),
    ('GN', '🇬🇳', 'Guinea', '+224'),
    ('GW', '🇬🇼', 'Guinea-Bissau', '+245'),
    ('GY', '🇬🇾', 'Guyana', '+592'),
    ('HT', '🇭🇹', 'Haiti', '+509'),
    ('HN', '🇭🇳', 'Honduras', '+504'),
    ('HK', '🇭🇰', 'Hong Kong', '+852'),
    ('HU', '🇭🇺', 'Hungary', '+36'),
    ('IS', '🇮🇸', 'Iceland', '+354'),
    ('IN', '🇮🇳', 'India', '+91'),
    ('ID', '🇮🇩', 'Indonesia', '+62'),
    ('IR', '🇮🇷', 'Iran', '+98'),
    ('IQ', '🇮🇶', 'Iraq', '+964'),
    ('IE', '🇮🇪', 'Ireland', '+353'),
    ('IM', '🇮🇲', 'Isle of Man', '+44'),
    ('IL', '🇮🇱', 'Israel', '+972'),
    ('IT', '🇮🇹', 'Italy', '+39'),
    ('JM', '🇯🇲', 'Jamaica', '+1'),
    ('JP', '🇯🇵', 'Japan', '+81'),
    ('JE', '🇯🇪', 'Jersey', '+44'),
    ('JO', '🇯🇴', 'Jordan', '+962'),
    ('KZ', '🇰🇿', 'Kazakhstan', '+7'),
    ('KE', '🇰🇪', 'Kenya', '+254'),
    ('KI', '🇰🇮', 'Kiribati', '+686'),
    ('XK', '🇽🇰', 'Kosovo', '+383'),
    ('KW', '🇰🇼', 'Kuwait', '+965'),
    ('KG', '🇰🇬', 'Kyrgyzstan', '+996'),
    ('LA', '🇱🇦', 'Laos', '+856'),
    ('LV', '🇱🇻', 'Latvia', '+371'),
    ('LB', '🇱🇧', 'Lebanon', '+961'),
    ('LS', '🇱🇸', 'Lesotho', '+266'),
    ('LR', '🇱🇷', 'Liberia', '+231'),
    ('LY', '🇱🇾', 'Libya', '+218'),
    ('LI', '🇱🇮', 'Liechtenstein', '+423'),
    ('LT', '🇱🇹', 'Lithuania', '+370'),
    ('LU', '🇱🇺', 'Luxembourg', '+352'),
    ('MO', '🇲🇴', 'Macau', '+853'),
    ('MG', '🇲🇬', 'Madagascar', '+261'),
    ('MW', '🇲🇼', 'Malawi', '+265'),
    ('MY', '🇲🇾', 'Malaysia', '+60'),
    ('MV', '🇲🇻', 'Maldives', '+960'),
    ('ML', '🇲🇱', 'Mali', '+223'),
    ('MT', '🇲🇹', 'Malta', '+356'),
    ('MH', '🇲🇭', 'Marshall Islands', '+692'),
    ('MQ', '🇲🇶', 'Martinique', '+596'),
    ('MR', '🇲🇷', 'Mauritania', '+222'),
    ('MU', '🇲🇺', 'Mauritius', '+230'),
    ('YT', '🇾🇹', 'Mayotte', '+262'),
    ('MX', '🇲🇽', 'Mexico', '+52'),
    ('FM', '🇫🇲', 'Micronesia', '+691'),
    ('MD', '🇲🇩', 'Moldova', '+373'),
    ('MC', '🇲🇨', 'Monaco', '+377'),
    ('MN', '🇲🇳', 'Mongolia', '+976'),
    ('ME', '🇲🇪', 'Montenegro', '+382'),
    ('MS', '🇲🇸', 'Montserrat', '+1'),
    ('MA', '🇲🇦', 'Morocco', '+212'),
    ('MZ', '🇲🇿', 'Mozambique', '+258'),
    ('MM', '🇲🇲', 'Myanmar', '+95'),
    ('NA', '🇳🇦', 'Namibia', '+264'),
    ('NR', '🇳🇷', 'Nauru', '+674'),
    ('NP', '🇳🇵', 'Nepal', '+977'),
    ('NL', '🇳🇱', 'Netherlands', '+31'),
    ('NC', '🇳🇨', 'New Caledonia', '+687'),
    ('NZ', '🇳🇿', 'New Zealand', '+64'),
    ('NI', '🇳🇮', 'Nicaragua', '+505'),
    ('NE', '🇳🇪', 'Niger', '+227'),
    ('NG', '🇳🇬', 'Nigeria', '+234'),
    ('NU', '🇳🇺', 'Niue', '+683'),
    ('NF', '🇳🇫', 'Norfolk Island', '+672'),
    ('KP', '🇰🇵', 'North Korea', '+850'),
    ('MK', '🇲🇰', 'North Macedonia', '+389'),
    ('MP', '🇲🇵', 'Northern Mariana Islands', '+1'),
    ('NO', '🇳🇴', 'Norway', '+47'),
    ('OM', '🇴🇲', 'Oman', '+968'),
    ('PK', '🇵🇰', 'Pakistan', '+92'),
    ('PW', '🇵🇼', 'Palau', '+680'),
    ('PS', '🇵🇸', 'Palestine', '+970'),
    ('PA', '🇵🇦', 'Panama', '+507'),
    ('PG', '🇵🇬', 'Papua New Guinea', '+675'),
    ('PY', '🇵🇾', 'Paraguay', '+595'),
    ('PE', '🇵🇪', 'Peru', '+51'),
    ('PH', '🇵🇭', 'Philippines', '+63'),
    ('PN', '🇵🇳', 'Pitcairn', '+872'),
    ('PL', '🇵🇱', 'Poland', '+54'),
    ('PT', '🇵🇹', 'Portugal', '+351'),
    ('PR', '🇵🇷', 'Puerto Rico', '+1'),
    ('QA', '🇶🇦', 'Qatar', '+974'),
    ('RE', '🇷🇪', 'Réunion', '+262'),
    ('RO', '🇷🇴', 'Romania', '+40'),
    ('RU', '🇷🇺', 'Russia', '+7'),
    ('RW', '🇷🇼', 'Rwanda', '+250'),
    ('BL', '🇧🇱', 'Saint Barthélemy', '+590'),
    ('SH', '🇸🇭', 'Saint Helena', '+290'),
    ('KN', '🇰🇳', 'Saint Kitts and Nevis', '+1'),
    ('LC', '🇱🇨', 'Saint Lucia', '+1'),
    ('MF', '🇲🇫', 'Saint Martin', '+590'),
    ('PM', '🇵🇲', 'Saint Pierre and Miquelon', '+508'),
    ('VC', '🇻🇨', 'Saint Vincent and the Grenadines', '+1'),
    ('WS', '🇼🇸', 'Samoa', '+685'),
    ('SM', '🇸🇲', 'San Marino', '+378'),
    ('ST', '🇸🇹', 'São Tomé and Príncipe', '+239'),
    ('SA', '🇸🇦', 'Saudi Arabia', '+966'),
    ('SN', '🇸🇳', 'Senegal', '+221'),
    ('RS', '🇷🇸', 'Serbia', '+381'),
    ('SC', '🇸🇨', 'Seychelles', '+248'),
    ('SL', '🇸🇱', 'Sierra Leone', '+232'),
    ('SG', '🇸🇬', 'Singapore', '+65'),
    ('SX', '🇸🇽', 'Sint Maarten', '+1'),
    ('SK', '🇸🇰', 'Slovakia', '+421'),
    ('SI', '🇸🇮', 'Slovenia', '+386'),
    ('SB', '🇸🇧', 'Solomon Islands', '+686'),
    ('SO', '🇸🇴', 'Somalia', '+252'),
    ('ZA', '🇿🇦', 'South Africa', '+27'),
    ('KR', '🇰🇷', 'South Korea', '+82'),
    ('SS', '🇸🇸', 'South Sudan', '+211'),
    ('ES', '🇪🇸', 'Spain', '+34'),
    ('LK', '🇱🇰', 'Sri Lanka', '+94'),
    ('SD', '🇸🇩', 'Sudan', '+249'),
    ('SR', '🇸🇷', 'Suriname', '+597'),
    ('SJ', '🇸🇯', 'Svalbard and Jan Mayen', '+47'),
    ('SE', '🇸🇪', 'Sweden', '+46'),
    ('CH', '🇨🇭', 'Switzerland', '+41'),
    ('SY', '🇸🇾', 'Syria', '+963'),
    ('TW', '🇹🇼', 'Taiwan', '+886'),
    ('TJ', '🇹🇯', 'Tajikistan', '+992'),
    ('TZ', '🇹🇿', 'Tanzania', '+255'),
    ('TH', '🇹🇭', 'Thailand', '+66'),
    ('TL', '🇹🇱', 'Timor-Leste', '+670'),
    ('TG', '🇹🇬', 'Togo', '+228'),
    ('TK', '🇹🇰', 'Tokelau', '+690'),
    ('TO', '🇹🇴', 'Tonga', '+676'),
    ('TT', '🇹🇹', 'Trinidad and Tobago', '+1'),
    ('TN', '🇹🇳', 'Tunisia', '+216'),
    ('TR', '🇹🇷', 'Turkey', '+90'),
    ('TM', '🇹🇲', 'Turkmenistan', '+993'),
    ('TC', '🇹🇨', 'Turks and Caicos Islands', '+1'),
    ('TV', '🇹🇻', 'Tuvalu', '+688'),
    ('UG', '🇺🇬', 'Uganda', '+256'),
    ('UA', '🇺🇦', 'Ukraine', '+380'),
    ('AE', '🇦🇪', 'United Arab Emirates', '+971'),
    ('GB', '🇬🇧', 'United Kingdom', '+44'),
    ('US', '🇺🇸', 'United States', '+1'),
    ('UY', '🇺🇾', 'Uruguay', '+598'),
    ('UZ', '🇺🇿', 'Uzbekistan', '+998'),
    ('VU', '🇻🇺', 'Vanuatu', '+680'),
    ('VA', '🇻🇦', 'Vatican City', '+39'),
    ('VE', '🇻🇪', 'Venezuela', '+58'),
    ('VN', '🇻🇳', 'Vietnam', '+84'),
    ('VI', '🇻🇮', 'Virgin Islands (US)', '+1'),
    ('WF', '🇼🇫', 'Wallis and Futuna', '+689'),
    ('EH', '🇪🇭', 'Western Sahara', '+212'),
    ('YE', '🇾🇪', 'Yemen', '+967'),
    ('ZM', '🇿🇲', 'Zambia', '+260'),
    ('ZW', '🇿🇼', 'Zimbabwe', '+263'),
]

# Create choices tuple for Django form
COUNTRY_CHOICES = [(code, f"{flag} {name} {phone_code}") for code, flag, name, phone_code in COUNTRY_DATA]


def get_country_info(country_code):
    """Get country info by code."""
    for code, flag, name, phone_code in COUNTRY_DATA:
        if code == country_code:
            return {'flag': flag, 'name': name, 'phone_code': phone_code}
    return None


def get_reserved_usernames():
    """
    Flexible reserved username list.
    - Core defaults to protect branding and common system words.
    - Project owner can extend/override via settings.ACCOUNT_RESERVED_USERNAMES.
    """
    default_reserved = {
        # System/admin paths
        "admin", "root", "support", "help", "contact",
        "api", "static", "media", "staff", "system",
        "mososi", "live", "channel", "channels",
        "login", "register", "signup", "logout",
        "profile", "edit", "settings", "search", "explore",
        # URL paths that must be reserved
        "health", "sitemap", "robots", "sitemap.xml", "robots.txt",
        # Django system paths
        "accounts", "password-reset", "password_change",
        # Feed paths
        "feed", "normal", "business", "learn", "live",
        # App paths
        "chat", "notifications", "connection", "interactions",
        "moderation", "explore", "search_app",
    }
    extra = set(getattr(settings, "ACCOUNT_RESERVED_USERNAMES", []))
    return {u.lower() for u in (default_reserved | extra)}


class RegistrationStep1Form(forms.Form):
    """
    Step 1: Basic identity.
    """
    first_name = forms.CharField(
        max_length=50,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "auth-form-control",
            "placeholder": "Enter your first name",
            "autocomplete": "given-name"
        }),
    )
    last_name = forms.CharField(
        max_length=50,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "auth-form-control",
            "placeholder": "Enter your last name",
            "autocomplete": "family-name"
        }),
    )
    # Birth date broken into separate dropdowns (like Google) for better UX
    birth_day = forms.ChoiceField(
        required=True,
        choices=[('', 'Day')] + [(str(i), str(i)) for i in range(1, 32)],
        widget=forms.Select(attrs={"class": "auth-form-select"}),
    )
    birth_month = forms.ChoiceField(
        required=True,
        choices=[
            ('', 'Month'),
            ('1', 'January'),
            ('2', 'February'),
            ('3', 'March'),
            ('4', 'April'),
            ('5', 'May'),
            ('6', 'June'),
            ('7', 'July'),
            ('8', 'August'),
            ('9', 'September'),
            ('10', 'October'),
            ('11', 'November'),
            ('12', 'December'),
        ],
        widget=forms.Select(attrs={"class": "auth-form-select"}),
    )
    birth_year = forms.ChoiceField(
        required=True,
        choices=[('', 'Year')] + [(str(i), str(i)) for i in range(date.today().year - 13, date.today().year - 120, -1)],
        widget=forms.Select(attrs={"class": "auth-form-select"}),
    )
    country = forms.ChoiceField(
        choices=COUNTRY_CHOICES,
        required=True,
        widget=forms.Select(attrs={"class": "auth-form-select"}),
    )
    country_code = forms.CharField(
        max_length=5,
        required=True,
        widget=forms.HiddenInput(),  # Will be set by JavaScript from country selection
    )
    phone_number = forms.CharField(
        max_length=15,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "auth-form-control",
            "placeholder": "Enter your phone number",
            "type": "tel",
            "autocomplete": "tel"
        }),
    )

    def clean_first_name(self):
        value = self.cleaned_data["first_name"].strip()
        if not value:
            raise forms.ValidationError("Please enter your first name.")
        if len(value) < 2:
            raise forms.ValidationError("First name must be at least 2 characters.")
        if not re.match(r"^[a-zA-Z\s'-]+$", value):
            raise forms.ValidationError("First name can only contain letters, spaces, hyphens, and apostrophes.")
        return value

    def clean_last_name(self):
        value = self.cleaned_data["last_name"].strip()
        if not value:
            raise forms.ValidationError("Please enter your last name.")
        if len(value) < 2:
            raise forms.ValidationError("Last name must be at least 2 characters.")
        if not re.match(r"^[a-zA-Z\s'-]+$", value):
            raise forms.ValidationError("Last name can only contain letters, spaces, hyphens, and apostrophes.")
        return value

    def clean(self):
        cleaned = super().clean()
        
        # Combine birth date fields into a single date
        birth_day = cleaned.get("birth_day")
        birth_month = cleaned.get("birth_month")
        birth_year = cleaned.get("birth_year")
        
        # Validate all date fields are filled
        if not birth_day:
            self.add_error("birth_day", "Please select a day.")
        if not birth_month:
            self.add_error("birth_month", "Please select a month.")
        if not birth_year:
            self.add_error("birth_year", "Please select a year.")
        
        # If all fields present, validate the complete date
        if birth_day and birth_month and birth_year:
            try:
                birth_date = date(int(birth_year), int(birth_month), int(birth_day))
                cleaned["birth_date"] = birth_date
                
                # Validate age
                min_age = getattr(settings, "MINIMUM_REGISTRATION_AGE", 13)
                today = date.today()
                age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
                
                if age < min_age:
                    raise forms.ValidationError(
                        f"You must be at least {min_age} years old to register."
                    )
                
                # Check if birth date is not in the future
                if birth_date > today:
                    raise forms.ValidationError("Birth date cannot be in the future.")
                
                # Check if birth date is not too far in the past
                if birth_date.year < today.year - 120:
                    raise forms.ValidationError("Please enter a valid birth date.")
                    
            except ValueError:
                raise forms.ValidationError("Please enter a valid date.")
        
        return cleaned

    def clean_country(self):
        country = self.cleaned_data.get("country")
        if not country or country == '':
            raise forms.ValidationError("Please select your country.")
        return country
    
    def clean_phone_number(self):
        import re
        phone_number = self.cleaned_data.get("phone_number", "").strip()
        # Remove any non-digit characters
        cleaned = re.sub(r'\D', '', phone_number)
        if not cleaned or len(cleaned) < 7 or len(cleaned) > 15:
            raise forms.ValidationError("Phone number must be 7-15 digits.")
        return cleaned
    
    def clean_country_code(self):
        country_code = self.cleaned_data.get("country_code", "").strip()
        if not country_code:
            # Try to get from country selection
            country = self.cleaned_data.get("country")
            if country:
                country_info = get_country_info(country)
                if country_info:
                    country_code = country_info.get('phone_code', '')
        
        if not country_code or not country_code.startswith('+'):
            raise forms.ValidationError("Please select a valid country.")
        return country_code
    
    def clean(self):
        cleaned = super().clean()
        country_code = cleaned.get("country_code", "").strip()
        phone_number = cleaned.get("phone_number", "").strip()
        
        if country_code and phone_number:
            full_phone = f"{country_code}{phone_number}"
            
            # Check uniqueness
            from .models import Profile
            if Profile.objects.filter(phone=full_phone).exists():
                self.add_error("phone_number", "This phone number is already registered.")
            
            # Also check unique constraint
            if Profile.objects.filter(
                country_code=country_code,
                phone_number=phone_number
            ).exists():
                self.add_error("phone_number", "This phone number is already registered.")
            
            cleaned['full_phone'] = full_phone
        
        return cleaned


class RegistrationStep2Form(forms.Form):
    """
    Step 2: Account credentials.
    """
    username = forms.CharField(
        max_length=30,
        required=True,
        help_text="3–30 characters. Letters, numbers, dot, dash, underscore. No spaces.",
        widget=forms.TextInput(attrs={
            "class": "auth-form-control",
            "placeholder": "Choose a username",
            "autocomplete": "username"
        }),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            "class": "auth-form-control",
            "placeholder": "you@example.com",
            "autocomplete": "email"
        }),
    )
    password1 = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "auth-form-control",
            "placeholder": "Create a strong password",
            "autocomplete": "new-password"
        }),
    )
    password2 = forms.CharField(
        label="Confirm password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "auth-form-control",
            "placeholder": "Confirm your password",
            "autocomplete": "new-password"
        }),
    )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if " " in username:
            raise forms.ValidationError("Username cannot contain spaces.")

        if not re.match(r"^[a-zA-Z0-9._-]{3,30}$", username):
            raise forms.ValidationError(
                "Use 3–30 characters: letters, numbers, dot, dash, underscore only."
            )

        # Reserved usernames
        reserved = get_reserved_usernames()
        if username.lower() in reserved:
            raise forms.ValidationError("This username is reserved. Please choose another.")

        # Case-insensitive uniqueness
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("That username is already taken.")

        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("This email is already in use.")
        return email

    def clean(self):
        cleaned = super().clean()
        password1 = cleaned.get("password1")
        password2 = cleaned.get("password2")

        if password1 and password2 and password1 != password2:
            self.add_error("password2", "Passwords do not match.")

        # Run Django's password validators
        if password1:
            try:
                password_validation.validate_password(password1)
            except forms.ValidationError as e:
                self.add_error("password1", e)

        return cleaned


def create_user_and_profile(step1_data: dict, step2_data: dict, phone_obj=None):
    """
    Helper to create User + Profile atomically from step data.
    """
    user = User.objects.create_user(
        username=step2_data["username"],
        email=step2_data["email"],
        password=step2_data["password1"],
        first_name=step1_data["first_name"],
        last_name=step1_data["last_name"],
    )

    # Get country name from code
    country_code = step1_data["country"]
    country_info = get_country_info(country_code)
    country_name = country_info['name'] if country_info else country_code
    
    # Get phone number data
    full_phone = step1_data.get('full_phone', '')
    phone_country_code = step1_data.get('country_code', '')
    phone_number = step1_data.get('phone_number', '')

    Profile.objects.create(
        user=user,
        birth_date=step1_data["birth_date"],
        country=country_name,  # Store full country name
        location=country_name,  # Also store in location for backward compat
        phone=full_phone if full_phone else None,
        country_code=phone_country_code if phone_country_code else None,
        phone_number=phone_number if phone_number else None,
        phone_verified=False,  # Will be verified later via OTP
        allow_contact_discovery=True,  # Default to allowing discovery
    )

    return user

