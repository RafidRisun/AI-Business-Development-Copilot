import pytest
from pydantic import ValidationError

from app.core.settings import Settings
from app.prospects.schemas import Profile, Website


@pytest.mark.parametrize(
    "website",
    [
        "http://user:pass@example.org",
        "ftp://a.example",
        "localhost",
        "shop..example",
        "-bad.example",
        "127.0.0.1",
        "foo.example:99999",
        "x.example\\@bad.example",
    ],
)
def test_invalid_website(website):
    with pytest.raises(ValidationError):
        Website(website=website)


def test_idna_and_subdomain():
    assert (
        Website(website="www.Shop.Bücher.example./catalog").website
        == "shop.xn--bcher-kva.example"
    )


@pytest.mark.parametrize(
    "bad", [{"regions": [1]}, {"buyer_role": " "}, {"use_cases": ["qa", "qa"]}]
)
def test_profile_is_strict(bad):
    with pytest.raises(ValidationError):
        Profile(**bad)


@pytest.mark.parametrize(
    "bad",
    [
        {"app_env": "production"},
        {"operator_token": "short"},
        {"allow_dense_fallback": True},
        {"database_url": "postgresql://postgres@db/db"},
    ],
)
def test_settings_fail_closed(bad):
    with pytest.raises(ValidationError):
        Settings(**bad)
