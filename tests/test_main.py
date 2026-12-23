import datetime
import json
import os
import time
from email.utils import formatdate
from types import SimpleNamespace

import pytest
import requests
from google.genai import errors

import main

SECTION = {"name": "Technology", "stories": 2, "max_age_hours": 30, "focus": "tech.", "feeds": {"A": "https://a/", "B": "https://b/"}}


def article(n, source="A"):
    return {"source": source, "title": f"T{n}", "text": f"body {n}", "link": f"https://a/{n}", "published": 0}


def feed(*items):
    body = "".join(
        f"<item><title>{t}</title><link>{link}</link><description>{d}</description>"
        + (f"<pubDate>{formatdate(when)}</pubDate>" if when else "") + "</item>"
        for t, link, d, when in items)
    return f'<rss version="2.0"><channel><title>x</title>{body}</channel></rss>'.encode()


def serve(monkeypatch, content, status=200):
    def get(url, **kwargs):
        response = requests.Response()
        response.status_code, response._content = status, content
        return response
    monkeypatch.setattr(main.requests, "get", get)


class FakeClient:
    """Plays back a list of answers: a dict is a model reply, an exception is raised."""
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []
        self.models = self

    def generate_content(self, model, contents, config=None):
        self.calls.append(model)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return SimpleNamespace(text=answer if isinstance(answer, str) else json.dumps(answer))


def api_error(code, message="problem"):
    return errors.APIError(code, {"error": {"code": code, "message": message, "status": "X"}})


def reply(*id_lists):
    return {"stories": [{"headline": f"Unique{i} headline{i} number{i}", "summary": "S.", "article_ids": ids, "photo_subjects": []} for i, ids in enumerate(id_lists)]}


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(main.time, "sleep", lambda s: None)


def test_only_fresh_dated_web_stories_are_kept(monkeypatch):
    now = time.time()
    serve(monkeypatch, feed(
        ("Fresh", "https://a/1", "&lt;p&gt;Hello &amp;amp; bye&lt;/p&gt;", now - 3600),
        ("Old", "https://a/2", "x", now - 40 * 3600),
        ("Undated", "https://a/3", "x", None),
        ("Bad link", "javascript:alert(1)", "x", now)))
    articles, problem = main.fetch_feed("A", "https://a/", 30)
    assert [a["title"] for a in articles] == ["Fresh"]
    assert articles[0]["text"] == "Hello & bye"
    assert problem is None


@pytest.mark.parametrize("content,status,expected", [
    (b"gone", 404, "error 404"),
    (b"<html>not a feed</html>", 200, "no stories"),
    (feed(("Old", "https://a/1", "x", 1_600_000_000)), 200, "last 30 hours"),
    (feed(("Undated", "https://a/1", "x", None)), 200, "no story dates"),
])
def test_broken_feeds_are_reported(monkeypatch, content, status, expected):
    serve(monkeypatch, content, status)
    articles, problem = main.fetch_feed("A", "https://a/", 30)
    assert articles == [] and expected in problem


def test_links_come_from_the_feeds_and_unsourced_stories_are_dropped():
    client = FakeClient(reply([1, 99], [42], [2]))
    stories = main.summarize(client, ["m"], SECTION, [article(1), article(2, "B")])
    assert [s["sources"] for s in stories] == [
        [{"name": "A", "url": "https://a/1"}], [{"name": "B", "url": "https://a/2"}]]


def test_sentences_with_numbers_the_articles_lack_are_removed():
    source = {**article(1), "text": "The club was fined 80,000 pounds over the 2023 final."}
    keep = "The club was fined £80,000. The case began at the 2023 final."
    assert main.drop_unsupported_numbers(keep + " It follows a 2021 incident.", [source], 2026) == keep


def test_repeats_across_sections_are_noted_by_headline_or_link():
    def section(name, headline, link):
        return {"id": name, "stories": [{"headline": headline, "sources": [{"url": link}]}]}
    sections = [section("world", "Congress passes chip export limits", "https://a/1"),
                section("business", "Chip export limits passed by Congress", "https://b/1"),
                section("technology", "Something else entirely", "https://b/1"),
                section("football", "Villa beat Chelsea", "https://c/1")]
    main.mark_repeats(sections)
    assert [s["stories"][0]["repeats"] for s in sections] == [[], ["world"], ["business"], []]


def test_a_busy_model_is_skipped_at_once_and_tried_last_from_then_on():
    client = FakeClient(api_error(503), reply([1]), reply([1]))
    models = ["busy", "spare"]
    assert main.summarize(client, models, SECTION, [article(1)])
    assert main.summarize(client, models, SECTION, [article(1)])
    assert client.calls == ["busy", "spare", "spare"]


def test_goes_around_again_when_no_model_answers():
    client = FakeClient(api_error(503), TimeoutError(), "not json", reply([1]))
    assert main.summarize(client, ["first", "second"], SECTION, [article(1)])
    assert len(client.calls) == 4


@pytest.mark.parametrize("error", [api_error(400, "API key not valid."), api_error(403)])
def test_rejected_key_stops_at_once(error):
    client = FakeClient(error)
    with pytest.raises(main.KeyRejected):
        main.summarize(client, ["first", "second"], SECTION, [article(1)])


def test_ai_failure_shows_agency_headlines_with_a_note(monkeypatch):
    monkeypatch.setattr(main, "fetch_section", lambda s: ([article(1), article(2), article(3, "B")], []))
    result = main.build_section(FakeClient(*[api_error(404)] * main.AI_ROUNDS), ["m"], SECTION)
    assert [s["headline"] for s in result["stories"]] == ["T1", "T3"]
    assert "AI summary failed" in result["note"]


def test_page_escapes_text_and_lists_missing_feeds():
    page = main.render([{
        "name": "Technology", "note": None, "problems": ["Wired answered with error 500"],
        "stories": [{"headline": "<script>alert(1)</script>", "summary": "s", "sources": [{"name": "A", "url": "https://a/1"}]}],
    }], datetime.datetime(2026, 12, 22, 6, 5, tzinfo=datetime.timezone.utc))
    assert "<script>alert(1)" not in page
    assert "Tuesday, December 22, 2026" in page
    assert "Wired answered with error 500" in page


def test_nothing_collected_keeps_the_last_page(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(main, "fetch_section", lambda s: ([], ["A returned no stories"]))
    monkeypatch.setattr(main, "fetch_rates", lambda wanted: None)
    monkeypatch.setattr(main, "save", lambda *a: pytest.fail("page was overwritten"))
    with pytest.raises(SystemExit):
        main.build(main.load_config())


def test_archive_cleanup_only_removes_old_editions(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "ARCHIVE_DIR", str(tmp_path))
    for name in ("brief_2026-11-01.html", "brief_2026-12-20.html", "notes.txt"):
        (tmp_path / name).write_text("x")
    main.cleanup_old_archives(datetime.date(2026, 12, 22))
    assert sorted(os.listdir(tmp_path)) == ["brief_2026-12-20.html", "notes.txt"]


def test_config_is_complete():
    config = main.load_config()
    assert config["timezone"] and config["models"] and config["checkers"]
    for section in config["sections"]:
        assert set(section) - {"rates"} == set(SECTION)
        assert all(url.startswith("https://") for url in section["feeds"].values())


def wiki(mime="image/jpeg", props=None, image="A_b.jpg", wikidata=None, kind="Q5", known_by="P569", artist="<a href='x'>Jo</a>"):
    page = {"title": "Oscar Piastri", "pageprops": {"wikibase_item": "Q1", **(props or {})}}
    if image:
        page["pageimage"] = image

    def info(mime):
        return [{"mime": mime, "thumburl": "https://upload/a.jpg", "descriptionurl": "https://commons/A", "extmetadata": {
            "Artist": {"value": artist}, "LicenseShortName": {"value": "CC BY 4.0"},
            "LicenseUrl": {"value": "https://cc/by"}}}]

    def answer(url, params=None):
        if url == main.WIKIDATA_API:
            claims = {"P18": [{"mainsnak": {"datavalue": {"value": wikidata}}}]} if wikidata else {}
            claims[known_by] = [{}]
            claims["P31"] = [{"mainsnak": {"datavalue": {"value": {"id": kind}}}}]
            return {"entities": {"Q1": {"claims": claims}}}
        if url == main.WIKIPEDIA_API:
            return {"query": {"redirects": [{"from": "O Piastri", "to": "Oscar Piastri"}], "pages": [page]}}
        return {"query": {"pages": [{"title": "File:A b.jpg", "imageinfo": info(mime)},
                                    {"title": "File:Office.jpg", "imageinfo": info("image/jpeg")}]}}
    return answer


def test_a_logo_is_replaced_by_the_wikidata_photo(monkeypatch):
    monkeypatch.setattr(main, "get_json", wiki(mime="image/svg+xml", wikidata="Office.jpg"))
    assert "Oscar Piastri" in main.find_photos(["Oscar Piastri"])


@pytest.mark.parametrize("subject,expected", [
    ("Oscar Piastri", True), ("McLaren", True), ("McLaren F.C.", True), ("Lando Norris", False), ("Stock exchange", False), ("Max Verstappen", False)])
def test_photo_subject_must_be_named_early_with_the_same_capitals(subject, expected):
    story = {"headline": "Piastri talks to the Dhaka Stock Exchange", "summary": "The McLaren driver spoke. Max Verstappen did not."}
    assert main.is_named_in(subject, story) is expected


def test_repeats_are_dropped():
    covered = ["Selim Barkat Elected New Chairman of Dhaka Stock Exchange", "14 Banks and Financial Institutions Hit by Cyberattacks"]
    assert main.is_repeat("Bangladesh Bank Reports Cyberattacks on Twelve Banks and Financial Institutions", covered)
    assert not main.is_repeat("Dhaka Stock Exchange Targets $200 Billion Market Capitalisation by 2031", covered)


def test_a_thin_section_is_tried_on_the_next_model():
    section = {**SECTION, "stories": 3}
    client = FakeClient(reply([1]), reply([1], [1]))
    assert len(main.summarize(client, ["lazy", "better"], section, [article(1)])) == 2


def test_photo_has_credit_and_licence(monkeypatch):
    monkeypatch.setattr(main, "get_json", wiki())
    photo = main.find_photos(["O Piastri"])["O Piastri"]
    assert (photo["subject"], photo["author"], photo["license"]) == ("Oscar Piastri", "Jo", "CC BY 4.0")


@pytest.mark.parametrize("answer", [wiki(mime="image/svg+xml"), wiki(props={"disambiguation": ""}), wiki(image=None),
                                    wiki(kind="Q6256"), wiki(known_by="P279")])
def test_logos_ambiguous_titles_missing_pictures_and_countries_and_general_ideas_are_refused(monkeypatch, answer):
    monkeypatch.setattr(main, "get_json", answer)
    assert main.find_photos(["Oscar Piastri"]) == {}


def test_photos_need_a_named_subject_and_are_not_repeated(monkeypatch):
    monkeypatch.setattr(main, "find_photos", lambda subjects: {s: {"page": s} for s in subjects})
    stories = [{"headline": "Piastri wins", "summary": "Oscar Piastri won.", "photo_subjects": [s, "Oscar Piastri"]}
               for s in ("Lando Norris", "Max Verstappen")]
    main.add_photos([{"stories": stories}])
    assert [s["photo"] for s in stories] == [{"page": "Oscar Piastri"}, None]


def test_a_photo_service_failure_leaves_the_story_without_a_photo(monkeypatch):
    def fail(url, params=None):
        raise requests.ConnectionError()
    monkeypatch.setattr(main, "get_json", fail)
    stories = [{"headline": "Oscar Piastri wins", "summary": "", "photo_subjects": ["Oscar Piastri"]}]
    main.add_photos([{"stories": stories}])
    assert stories[0]["photo"] is None
    assert main.fetch_rates({"to": "BDT", "from": ["USD"]}) is None


def test_a_doubled_photographer_name_is_written_once(monkeypatch):
    monkeypatch.setattr(main, "get_json", wiki(artist="<b>Unknown author</b><i>Unknown author</i>"))
    assert main.find_photos(["Oscar Piastri"])["Oscar Piastri"]["author"] == "Unknown author"


def test_rates_are_taka_per_foreign_unit(monkeypatch):
    monkeypatch.setattr(main, "get_json", lambda url: {
        "time_last_update_unix": 1797897751, "rates": {"USD": 1, "BDT": 125.0, "EUR": 0.8, "SAR": 3.75}})
    rates = main.fetch_rates({"to": "BDT", "from": ["USD", "EUR", "SAR"]})
    assert [r["value"] for r in rates["list"]] == ["125.00", "156.25", "33.33"]
    assert rates["date"] == "22 December 2026"


def test_bangla_digits_count_as_the_same_number():
    source = {**article(1), "text": "২০২৪ সালে ১,২৫০ জন"}
    text = "In 2024 there were 1,250 people."
    assert main.drop_unsupported_numbers(text, [source], 2026) == text


def test_running_out_of_time_stops_asking_the_ai():
    client = FakeClient()
    with pytest.raises(main.SummaryFailed):
        main.summarize(client, ["m"], SECTION, [article(1)], deadline=0)
    assert client.calls == []


def test_bangla_thousands_and_lakhs_in_words_are_understood():
    assert "19843" in main.numbers_in("এইচআইভি শনাক্ত ১৯ হাজার ৮৪৩ জন")
    assert "250000" in main.numbers_in("২ লাখ ৫০ হাজার টাকা")


def drafts(*headlines):
    return [{"headline": h, "summary": "Old text.", "articles": [article(1)], "sources": []} for h in headlines]


def checked(number, headline, summary="New text.", supported=True, mistakes="x"):
    return {"number": number, "mistakes": mistakes, "headline": headline, "summary": summary, "supported": supported}


def test_the_check_corrects_and_removes_stories():
    client = FakeClient(api_error(503), {"stories": [
        checked(1, "Right"), checked(2, "Two", supported=False), checked(3, "Three", "It was in 2025."),
        checked(4, "Four", "The bank's governor Ahsan Mansur spoke."), checked(9, "No such story")]})
    stories = drafts("Wrong", "Two", "Three", "Four", "Fine")
    main.check_stories(client, ["busy", "spare"], stories)
    assert [s["headline"] for s in stories if s.get("removed")] == ["Two"]
    assert (stories[0]["headline"], stories[0]["summary"]) == ("Right", "New text.")
    assert all(s["summary"] == "Old text." for s in stories[1:])  # corrections may not bring in new facts


def test_stories_are_checked_in_batches(monkeypatch):
    monkeypatch.setattr(main, "CHECK_BATCH", 2)
    client, stories = FakeClient({"stories": []}, {"stories": [checked(1, "Right")]}), drafts("One", "Two", "Wrong")
    main.check_stories(client, ["m"], stories)
    assert [s["headline"] for s in stories] == ["One", "Two", "Right"]


def test_the_first_stories_are_tried_again_until_a_model_takes_them(monkeypatch):
    monkeypatch.setattr(main, "CHECK_BATCH", 1)
    client = FakeClient(*[api_error(429)] * 6, {"stories": [checked(1, "First right")]}, {"stories": []})
    stories = drafts("First", "Second")
    main.check_stories(client, ["a", "b"], stories)
    assert [s["headline"] for s in stories] == ["First right", "Second"]


def test_stories_stay_when_nobody_can_check_them():
    stories = drafts("One")
    main.check_stories(FakeClient(*[api_error(429)] * main.CHECK_FAILURES), ["first", "second"], stories)
    main.check_stories(FakeClient(), ["first"], stories, deadline=0)
    assert stories == drafts("One")


def test_text_with_bangla_letters_is_removed():
    assert main.drop_unsupported_numbers("Shops burned in Uজিরপুর. Can Çelik and José spoke.", [article(1)], 2026) == "Can Çelik and José spoke."


@pytest.mark.parametrize("text, expected", [
    ("One. Two referenced child [&#8230;]", "One."), ("One. Two [...]", "One."), ("Only half a sentence...", "Only half a sentence"),
    ("One. Two.", "One. Two."), ("A. " + "b" * 2000, "A.")])
def test_a_cut_off_sentence_is_left_out(text, expected):
    assert main.entry_text({"summary": text}) == expected


def test_an_invented_money_range_is_removed():
    source = {**article(1), "text": "Shares worth $2 billion. Deposits reached $13 billion, and the pledge could top $20 billion."}
    text = "Musk gave shares. Deposits reached $13 billion to $20 billion. Reports vary between $13 billion and $20 billion."
    assert main.drop_unsupported_numbers(text, [source], 2026) == "Musk gave shares."
    assert main.drop_unsupported_numbers("It costs $13 to $20 billion.", [{**source, "text": "Cost: $13 billion to $20 billion"}], 2026)


PAGE = "<html><body><article>" + "<p>The council met on Monday and approved the new bridge over the river.</p>" * 5 + "</article></body></html>"


@pytest.mark.parametrize("robots, status, page, fuller", [
    ("", 200, PAGE, True), ("", 404, PAGE, True), ("", 403, PAGE, False),
    ("User-agent: Google-Extended\nDisallow: /", 200, PAGE, False), ("User-agent: *\nDisallow: /", 200, PAGE, False),
    ("", 200, PAGE + '<script>{"isAccessibleForFree": false}</script>', False)])
def test_pages_are_read_only_where_the_site_allows_it(monkeypatch, robots, status, page, fuller):
    def get(url, **kwargs):
        response = requests.Response()
        is_robots = url.endswith("/robots.txt")
        response.status_code, response._content = (status, robots.encode()) if is_robots else (200, page.encode())
        return response
    monkeypatch.setattr(main.requests, "get", get)
    a = article(1)
    main.read_articles([a])
    assert ("approved the new bridge" in a["text"]) == fuller


def test_stories_are_rewritten_from_fuller_articles(monkeypatch):
    monkeypatch.setattr(main, "read_articles", lambda articles: articles[0].update(full=True, text="Only 40 people came."))
    stories = drafts("One", "Two")
    client = FakeClient(api_error(503), {"stories": []}, {"stories": [{"number": 1, "headline": "Better", "summary": "Only 40 people came."}]})
    main.rewrite_stories(client, ["busy", "lazy", "spare"], stories)
    assert [(s["headline"], s["summary"]) for s in stories] == [("Better", "Only 40 people came."), ("Two", "Old text.")]


def test_a_story_uses_few_reports():
    story = main.Story(headline="H", summary="S.", article_ids=[1, 2, 3, 4, 5], photo_subjects=[])
    result = main.attach_sources([story], [article(n, f"S{n}") for n in range(1, 6)], 1)
    assert [s["name"] for s in result[0]["sources"]] == ["S1", "S2", "S3"]


def test_south_asian_number_groups_are_written_the_international_way():
    source = {**article(1), "text": "১,৩৪,৩৪০ ডলার"}
    assert main.drop_unsupported_numbers("They cost 1,34,340 dollars, not 1,250,000.", [{**source, "title": "1250000"}], 2026) == "They cost 134,340 dollars, not 1,250,000."
