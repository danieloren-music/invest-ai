from app.services.news_scanner import _safe_article_url


def test_news_links_must_be_https_and_have_no_credentials():
    assert _safe_article_url("https://finance.example.com/story")
    assert not _safe_article_url("javascript:alert(1)")
    assert not _safe_article_url("http://finance.example.com/story")
    assert not _safe_article_url("https://user:password@finance.example.com/story")
    assert not _safe_article_url("https://finance.example.com:8443/story")
