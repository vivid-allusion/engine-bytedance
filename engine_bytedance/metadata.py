"""Identity constants. Standard library only.

The TUI imports this module, not ``engine.py``, so reading the provider's
display name never pulls in the provider's SDK.
"""

PROVIDER_NAME = "BytePlus"
PROVIDER_HOMEPAGE = "https://www.byteplus.com"
PLATFORM = "bytedance"
API_KEY_ENV_VAR = "ARK_API_KEY"
API_KEY_PATTERN = r".+"
# Where the service can be reached and paid for: BytePlus is the international service, not mainland China.
SERVICE_REGIONS = ("global",)
# Two-letter ISO 3166-1 codes of countries BytePlus refuses; none named in its terms.
REFUSED_COUNTRIES = ()
