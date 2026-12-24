#!/usr/bin/env python3
"""검색 API 새 제한(2027-01-25 16:00 KST 적용) 대응 점검. 실제 API는 부르지 않는다.

실행: python -m unittest discover -s scripts -p 'test_*.py'
"""
import contextlib, csv, datetime, io, os, pathlib, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import calibrate
import find_published
import index_check
import keyword_research as kr
import naver_api
import questions
import score_v2
import topic_scan

KST = datetime.timezone(datetime.timedelta(hours=9))


class Server:
    """새 제한을 어기면 실패하는 가짜 검색 API. matches는 실제 결과 수, total은 200에서 잘린다."""

    def __init__(self, matches=30000, link=lambda i: f'https://blog.naver.com/other/{i}', new=True):
        self.matches, self.link, self.new, self.calls = matches, link, new, []

    def __call__(self, method, uri, query=None, body=None, n=1):
        self.calls.append((uri, dict(query)))
        display, start, sort = query['display'], query['start'], query['sort']
        if self.new:
            assert display <= 20, f'display {display}'
            assert start <= 181, f'start {start}'
            assert sort != 'date', 'sort=date'
        now = datetime.datetime.now(KST)
        items = [{'link': self.link(i), 'title': f'당뇨 증상 질문 {i} 있나요', 'description': '당뇨',
                  'postdate': now.strftime('%Y%m%d'),
                  'pubDate': now.astimezone(datetime.timezone.utc).strftime('%a, %d %b %Y %H:%M:%S +0000')}
                 for i in range(start, min(start + display, self.matches + 1))]
        return {'total': min(self.matches, 200) if self.new else self.matches, 'items': items}


@contextlib.contextmanager
def api(server, spec='new'):
    with mock.patch.dict(os.environ, {'HUB_SPEC': spec}), mock.patch.object(naver_api, 'hub_request', server):
        yield server


class Spec(unittest.TestCase):
    def test_limits_switch_at_the_announced_time(self):
        with mock.patch.dict(os.environ, {'HUB_SPEC': ''}):
            before = naver_api.hub_spec(datetime.datetime(2027, 1, 25, 15, 59, tzinfo=KST))
            after = naver_api.hub_spec(datetime.datetime(2027, 1, 25, 16, 0, tzinfo=KST))
        self.assertEqual((before['display'], before['start_max'], before['total_cap'], before['date_sort']),
                         (100, 1000, None, True))
        self.assertEqual((after['display'], after['start_max'], after['total_cap'], after['date_sort']),
                         (20, 181, 200, False))

    def test_new_limits_page_in_twenties_up_to_200(self):
        with api(Server()) as s:
            res = naver_api.hub_search('/search/v1/blog', '당뇨', want=1000)
        self.assertEqual([q['start'] for _, q in s.calls], list(range(1, 182, 20)))
        self.assertEqual(len(res['items']), 200)

    def test_old_limits_still_take_one_call_for_100(self):
        with api(Server(new=False), 'old') as s:
            res = naver_api.hub_search('/search/v1/blog', '당뇨', want=100)
        self.assertEqual((len(s.calls), len(res['items']), res['total']), (1, 100, 30000))

    def test_paging_stops_when_results_run_out(self):
        with api(Server(matches=30)) as s:
            naver_api.hub_search('/search/v1/blog', '당뇨', want=200)
        self.assertEqual(len(s.calls), 2)


class Research(unittest.TestCase):
    def test_capped_document_count_is_left_blank(self):
        with api(Server()) as s:
            docs, recent, rank, url, month = kr.competition('당뇨')
            news = kr.news7('당뇨')
        self.assertEqual((docs, recent, month, news), ('', '', '', ''))
        self.assertTrue(all(u.endswith('blog') for u, _ in s.calls))

    def test_small_document_count_is_kept(self):
        with api(Server(matches=150)):
            docs = kr.competition('당뇨')[0]
        self.assertEqual(docs, 150)

    def test_main_writes_and_prints_unmeasured_values_as_blank(self):
        row = {'keyword': '당뇨', 'total': 10000, 'bid': 500, 'value': 5.0, 'clicks': ''}
        got = {'rows': {'당뇨': row}, 'fresh': [], 'top': [], 'today': '2027-02-01'}
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as d, api(Server()), \
                mock.patch.object(kr, 'OUT', pathlib.Path(d) / 'k.csv'), \
                mock.patch.object(kr.kv, 'collect', lambda *a, **k: got), \
                mock.patch.object(kr.kv, 'save', lambda *a, **k: None), \
                mock.patch.object(sys, 'argv', ['x', '당뇨', '--no-trend']), contextlib.redirect_stdout(out):
            kr.main()
            saved = list(csv.DictReader(kr.OUT.open(encoding='utf-8-sig')))[0]
        for col in ('docs', 'saturation', 'grade', 'recent7', 'naver_month', 'golden', 'news7'):
            self.assertEqual(saved[col], '', col)
        line = next(ln for ln in out.getvalue().splitlines() if '당뇨' in ln and '10,000' in ln)   # 수준 밖이면 앞에 ✕가 붙는다
        self.assertEqual(line.split()[-1], '-')   # 뉴스7일: 모르는 값을 0으로 보이지 않는다


class Trends(unittest.TestCase):
    ERROR = 'API HUB 오류 400 (/search-trend/v1/search): {"error":{"errorCode":500,"message":"검색 트렌드 API 호출 오류"}}'

    def server(self, failures):
        data = [{'period': f'2026-{m:02d}-01', 'ratio': m} for m in range(1, 13)]
        left = [failures]

        def call(method, uri, query=None, body=None, n=1):
            if left[0]:
                left[0] -= 1
                sys.exit(self.ERROR)
            return {'results': [{'title': g['groupName'], 'data': data} for g in body['keywordGroups']]}
        return call

    def test_temporary_trend_error_is_retried(self):
        with api(self.server(1)), mock.patch.object(kr.time, 'sleep'), contextlib.redirect_stdout(io.StringIO()):
            self.assertNotEqual(kr.trends(['당뇨'])['당뇨'][0], '')

    def test_lasting_trend_error_leaves_blanks_and_keeps_the_run(self):
        with api(self.server(99)), mock.patch.object(kr.time, 'sleep'), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(kr.trends(['당뇨']), {})


class Others(unittest.TestCase):
    def test_find_published_stays_inside_new_limits(self):
        with api(Server()) as s:
            find_published.search_blog('당뇨 증상')
        self.assertEqual(len(s.calls), 10)

    def test_index_check_says_unknown_when_results_are_capped(self):
        with api(Server()):
            status, _, total = index_check.check('999', '당뇨 증상')
        self.assertEqual((status, total), ('?', 200))

    def test_index_check_says_missing_when_all_results_were_seen(self):
        with api(Server(matches=50)):
            status = index_check.check('999999', '당뇨 증상')[0]
        self.assertEqual(status, 'N')

    def test_questions_use_relevance_sort(self):
        with api(Server()):
            self.assertTrue(questions.collect('당뇨', 5))

    def test_topic_scan_uses_relevance_sort(self):
        with api(Server()):
            self.assertEqual(len(topic_scan.scan('당뇨', 7, 3, set())), 3)


class Scoring(unittest.TestCase):
    def test_unmeasured_values_reuse_the_last_measurement_or_the_median(self):
        history = [
            {'keyword': '가', 'naver_month': '100', 'saturation': '2.0'},
            {'keyword': '나', 'naver_month': '300', 'saturation': '6.0'},
            {'keyword': '가', 'naver_month': '', 'saturation': ''},
            {'keyword': '다', 'naver_month': '', 'saturation': ''},
        ]
        rows = score_v2.fill_missing(history)
        self.assertEqual((rows['가']['naver_month'], rows['가']['saturation'], rows['가']['_mark']), ('100', '2.0', '*'))
        self.assertEqual((float(rows['다']['naver_month']), float(rows['다']['saturation']), rows['다']['_mark']),
                         (200.0, 4.0, '~'))
        self.assertEqual(rows['나']['_mark'], '')

    def test_calibration_reports_skip_blank_monthly_posts(self):
        snaps = [{'date': '2027-02-10', 'time': '전일', 'title_head': f'글{i}', 'views': str(10 * i)} for i in range(6)]
        cal = [{'views_key': f'글{i}', 'published': '2027-02-01', 'bid': str(100 + i), 'total': str(1000 + i),
                'monthly_posts': '' if i == 0 else str(i), 'golden': '' if i == 0 else str(i),
                'intent': '증상', 'keyword': f'k{i}'} for i in range(6)]
        fake = lambda p: snaps if 'views_snapshots' in p else cal
        out = io.StringIO()
        args = mock.Mock(date=None, time=None)
        params = score_v2.json.load(open(score_v2.ROOT / 'index/score_params.json', encoding='utf-8'))
        with mock.patch.object(score_v2, 'read', fake), mock.patch.object(calibrate, 'read', fake), \
                mock.patch.object(sys, 'argv', ['x']), contextlib.redirect_stdout(out):
            score_v2.fit(params, {}, args, 2)
            calibrate.main()
        self.assertIn('월발행 1.0', out.getvalue())


if __name__ == '__main__':
    unittest.main()
