from artemis.common.email import (
    UTMMedium,
    UTMSource,
    ZenEmailUTMParameters,
    build_zensearch_url,
)


def test_no_utms_no_additional_params():
    url = build_zensearch_url("/jobs")
    expected_url = "https://zensearch.jobs/jobs"
    assert url == expected_url


def test_with_utms_only():
    utms = ZenEmailUTMParameters(
        source=UTMSource.email,
        medium=UTMMedium.email,
        campaign="digest-email-2025-02-01",
    )
    url = build_zensearch_url("/jobs", utms)
    expected_url = "https://zensearch.jobs/jobs?utm_source=zensearch_email&utm_medium=email&utm_campaign=digest-email-2025-02-01"
    assert url == expected_url


def test_with_additional_params_only():
    url = build_zensearch_url("/jobs", additional_params={"prefs": "open"})
    expected_url = "https://zensearch.jobs/jobs?prefs=open"
    assert url == expected_url


def test_with_utms_and_additional_params():
    utms = ZenEmailUTMParameters(
        source=UTMSource.email,
        medium=UTMMedium.email,
        campaign="digest-email-2025-02-01",
    )
    url = build_zensearch_url("/jobs", utms, {"prefs": "open"})
    expected_url = "https://zensearch.jobs/jobs?utm_source=zensearch_email&utm_medium=email&utm_campaign=digest-email-2025-02-01&prefs=open"
    assert url == expected_url


def test_multiple_additional_params():
    utms = ZenEmailUTMParameters(
        source=UTMSource.email, medium=UTMMedium.email, campaign="welcome-email"
    )
    url = build_zensearch_url("/jobs", utms, {"prefs": "open", "source": "linkedin"})
    expected_url = "https://zensearch.jobs/jobs?utm_source=zensearch_email&utm_medium=email&utm_campaign=welcome-email&prefs=open&source=linkedin"
    assert url == expected_url


def test_no_query_params():
    url = build_zensearch_url("/jobs")
    expected_url = "https://zensearch.jobs/jobs"
    assert url == expected_url


def test_query_param_encoding():
    url = build_zensearch_url("/jobs", additional_params={"search": "web+developer"})
    expected_url = "https://zensearch.jobs/jobs?search=web%2Bdeveloper"
    assert url == expected_url
