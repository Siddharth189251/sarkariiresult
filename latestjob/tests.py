import json
import re
import xml.etree.ElementTree as ET

from django.test import Client, TestCase, override_settings
from django.urls import reverse

from latestjob.models import (
    Admission,
    AdmitCard,
    AnswerKey,
    Category,
    Certificate,
    ExamCalendar,
    Important,
    Job,
    LatestAdmission,
    LatestJob,
    Result,
    Syllabus,
    SyllabusCertificate,
)
from resultIndia.seo_utils import (
    build_job_detail_context,
    extract_exam_date,
    extract_last_date,
    extract_result_date,
    parse_post_date_iso,
)


def _extract_json_ld_blocks(html_text):
    pattern = re.compile(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        re.DOTALL | re.IGNORECASE,
    )
    return [json.loads(match.strip()) for match in pattern.findall(html_text)]


@override_settings(SITE_URL='https://www.result-india.com')
class TechnicalSeoAuditTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name='Central Govt', slug='central-govt')

        cls.job = Job.objects.create(
            category=cls.category,
            title='SSC CGL 2026',
            slug='ssc-cgl-2026',
            name_of_post='SSC CGL Recruitment 2026 Online Form',
            post_date='April 30, 2026',
            short_information='<p>Staff Selection Commission (SSC) has released the notification for CGL 2026.<script>alert(1)</script></p>',
            advertisement_name='Advt No. 01/2026',
            important_dates=(
                '<ul>'
                '<li>Application Begin : 01/04/2026</li>'
                '<li>Last Date for Apply Online : 25 May 2026</li>'
                '<li>Exam Date Tier I : 14 August 2026</li>'
                '<li>Result Declared : 20 October 2026</li>'
                '</ul>'
            ),
            application_fee='<ul><li>General / OBC : 100/-</li><li>SC / ST / Female : 0/-</li></ul>',
            total_vacancy='17727 Posts',
            age_limit='<ul><li>Minimum Age : 18 Years</li><li>Maximum Age : 32 Years (Post Wise)</li><li>Age relaxation extra as per SSC rules.</li></ul>',
            eligibility='<table><tr><td>Post Name</td><td>Eligibility</td></tr><tr><td>ASO</td><td>Bachelor Degree in any stream</td></tr></table>',
            vacancy_details='<table><tr><td>Category Wise Vacancy</td></tr><tr><td>UR</td><td>SC</td></tr><tr><td>7500</td><td>2500</td></tr></table>',
            mode_of_selection='<ul><li>Tier I CBT</li><li>Tier II CBT</li></ul>',
            apply_link=(
                '<table>'
                '<tr><td>Apply Online</td><td><a href="https://ssc.gov.in/apply">Click Here</a></td></tr>'
                '<tr><td>Bad JS Link</td><td><a href="javascript:alert(1)">Bad</a></td></tr>'
                '</table>'
            ),
        )
        cls.latest_job = LatestJob.objects.create(job=cls.job, title='SSC CGL 2026 Online Form', post_date='April 30, 2026')
        cls.admit_card = AdmitCard.objects.create(job=cls.job, title='SSC CGL Tier I Admit Card 2026', post_date='August 1, 2026')
        cls.result = Result.objects.create(job=cls.job, title='SSC CGL Tier I Result 2026', post_date='October 20, 2026')
        cls.answer_key = AnswerKey.objects.create(job=cls.job, title='SSC CGL Answer Key 2026', post_date='August 25, 2026')

        cls.admission = Admission.objects.create(
            category=cls.category,
            title='CUET UG 2026',
            slug='cuet-ug-2026',
            name_of_post='NTA CUET UG Admission 2026',
            post_date='March 15, 2026',
            short_information='<p>CUET UG admission form details.</p>',
            important_dates='<ul><li>Last Date : 30 March 2026</li></ul>',
            application_fee='<ul><li>General : 1000/-</li></ul>',
            age_limit='<ul><li>No Age Limit</li></ul>',
            apply_link='https://exams.nta.ac.in/CUET-UG/',
        )
        cls.latest_admission = LatestAdmission.objects.create(admission=cls.admission, title='NTA CUET UG 2026', post_date='March 15, 2026')

        cls.syllabus_cert = SyllabusCertificate.objects.create(
            category=cls.category,
            title='SSC CGL Syllabus 2026',
            slug='ssc-cgl-syllabus-2026',
            name_of_post='SSC CGL Syllabus and Exam Pattern 2026',
            post_date='February 10, 2026',
            short_information='<p>Complete syllabus details.</p>',
            important_dates='<ul><li>Exam Date : August 2026</li></ul>',
            application_fee='<ul><li>For All Candidates : 0/-</li></ul>',
            age_limit='<ul><li>Minimum Age : 18 Years</li></ul>',
            apply_link='<table><tr><td>Official Website</td><td><a href="https://ssc.gov.in">Visit</a></td></tr></table>',
        )
        cls.syllabus = Syllabus.objects.create(syllabus_certificate=cls.syllabus_cert, title='SSC CGL Syllabus 2026', post_date='February 10, 2026')
        cls.certificate = Certificate.objects.create(syllabus_certificate=cls.syllabus_cert, title='UGC NET E-Certificate 2026', post_date='February 12, 2026')
        cls.important = Important.objects.create(syllabus_certificate=cls.syllabus_cert, title='SSC OTR Registration 2026', post_date='February 14, 2026')
        cls.exam_calendar = ExamCalendar.objects.create(syllabus_certificate=cls.syllabus_cert, title='SSC Calendar 2026', post_date='January 5, 2026')

        cls.client = Client()

    def test_robots_txt_has_ai_bots_and_consistent_rules(self):
        resp = self.client.get('/robots.txt')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp['Content-Type'], 'text/plain; charset=utf-8')
        body = resp.content.decode('utf-8')
        self.assertLess(len(resp.content), 500 * 1024)
        for bot in (
            'User-agent: Googlebot',
            'User-agent: Google-Extended',
            'User-agent: OAI-SearchBot',
            'User-agent: ChatGPT-User',
            'User-agent: GPTBot',
            'User-agent: PerplexityBot',
            'User-agent: Perplexity-User',
            'User-agent: Claude-SearchBot',
            'User-agent: Claude-User',
            'User-agent: ClaudeBot',
            'User-agent: *',
        ):
            self.assertIn(bot, body)
        self.assertIn('Disallow: /admin/', body)
        self.assertIn('Sitemap: https://www.result-india.com/sitemap.xml', body)
        # CSS and JS must not be blocked
        self.assertNotIn('Disallow: /static/', body)
        self.assertNotIn('Disallow: /*.css', body)
        self.assertNotIn('Disallow: /*.js', body)

    def test_segmented_sitemaps_and_lastmod(self):
        index_resp = self.client.get('/sitemap.xml')
        self.assertEqual(index_resp.status_code, 200)
        self.assertIn('application/xml', index_resp['Content-Type'])
        index_root = ET.fromstring(index_resp.content)
        ns = {'sm': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        sitemap_locs = [el.text for el in index_root.findall('sm:sitemap/sm:loc', ns)]
        self.assertEqual(
            sitemap_locs,
            [
                'https://www.result-india.com/sitemap-pages.xml',
                'https://www.result-india.com/sitemap-jobs.xml',
                'https://www.result-india.com/sitemap-admissions.xml',
                'https://www.result-india.com/sitemap-syllabus.xml',
            ],
        )

        # Verify each segmented sitemap is valid XML, deduplicated, and includes <lastmod>
        all_urls = []
        for path in ('/sitemap-pages.xml', '/sitemap-jobs.xml', '/sitemap-admissions.xml', '/sitemap-syllabus.xml'):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200)
            root = ET.fromstring(resp.content)
            locs = [el.text for el in root.findall('sm:url/sm:loc', ns)]
            all_urls.extend(locs)
            self.assertGreater(len(locs), 0)
            self.assertEqual(len(locs), len(set(locs)))
            if path != '/sitemap-pages.xml':
                lastmods = [el.text for el in root.findall('sm:url/sm:lastmod', ns)]
                self.assertEqual(len(lastmods), len(locs))
                for lm in lastmods:
                    self.assertRegex(lm, r'^\d{4}-\d{2}-\d{2}$')

        self.assertIn('https://www.result-india.com/central-govt/ssc-cgl-2026/', all_urls)
        self.assertIn('https://www.result-india.com/central-govt/cuet-ug-2026/', all_urls)
        self.assertIn('https://www.result-india.com/central-govt/ssc-cgl-syllabus-2026/', all_urls)

    def test_job_detail_ssr_without_js_and_sanitized(self):
        url = reverse('job_detail', args=[self.category.slug, self.job.slug])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')

        # All critical content must appear directly in SSR HTML (not hidden for JS rendering)
        self.assertIn('SSC CGL Recruitment 2026 Online Form', html)
        self.assertIn('Staff Selection Commission (SSC) has released the notification for CGL 2026.', html)
        self.assertIn('25 May 2026', html)
        self.assertIn('100/-', html)
        self.assertIn('18 Years', html)
        self.assertIn('Bachelor Degree in any stream', html)
        self.assertIn('Tier I CBT', html)
        self.assertIn('https://ssc.gov.in/apply', html)

        # XSS payload and javascript: URI must be stripped
        self.assertNotIn('alert(1)', html)
        self.assertNotIn('javascript:', html)

        # Grounded FAQ & JSON-LD checks
        self.assertIn('18 Years', html)
        schemas = _extract_json_ld_blocks(html)
        schema_types = {s['@type'] for s in schemas}
        self.assertEqual(schema_types, {'BreadcrumbList', 'Article', 'FAQPage'})

    def test_admission_and_syllabus_detail_breadcrumbs_and_plain_url_apply_link(self):
        adm_url = reverse('job_detail', args=[self.category.slug, self.admission.slug])
        adm_resp = self.client.get(adm_url)
        self.assertEqual(adm_resp.status_code, 200)
        adm_html = adm_resp.content.decode('utf-8')
        self.assertIn('https://exams.nta.ac.in/CUET-UG/', adm_html)
        schemas = _extract_json_ld_blocks(adm_html)
        breadcrumb = next(s for s in schemas if s['@type'] == 'BreadcrumbList')
        self.assertEqual(breadcrumb['itemListElement'][1]['name'], 'Admissions')

        syl_url = reverse('job_detail', args=[self.category.slug, self.syllabus_cert.slug])
        syl_resp = self.client.get(syl_url)
        self.assertEqual(syl_resp.status_code, 200)
        syl_schemas = _extract_json_ld_blocks(syl_resp.content.decode('utf-8'))
        syl_bc = next(s for s in syl_schemas if s['@type'] == 'BreadcrumbList')
        self.assertEqual(syl_bc['itemListElement'][1]['name'], 'Syllabus & Notices')

    def test_homepage_has_no_broken_hash_links_and_has_mobile_nav(self):
        resp = self.client.get('/')
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertNotIn('href="#"', html)
        self.assertIn('aria-label="Mobile navigation"', html)
        self.assertIn('logo.webp', html)
        self.assertIn('href="/verification/"', html)
        schemas = _extract_json_ld_blocks(html)
        self.assertEqual({s['@type'] for s in schemas}, {'Organization', 'WebSite'})

    def test_listing_pages_have_h1_ssr_badges_and_valid_schema(self):
        routes = (
            'latestjob',
            'admitcard',
            'result',
            'admission',
            'answerkey',
            'syllabus',
            'important',
            'verification',
            'contactus',
            'privacy-policy',
            'terms-and-conditions',
        )
        for name in routes:
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 200, f'{name} failed')
            html = resp.content.decode('utf-8')
            self.assertIn('<h1', html, f'{name} missing <h1>')
            self.assertIn('<main id="main-content"', html, f'{name} missing <main>')
            self.assertNotIn('sarkariresult.com', html.lower(), f'{name} leaked external domain')
            schemas = _extract_json_ld_blocks(html)
            self.assertGreater(len(schemas), 0, f'{name} missing JSON-LD')

        # SSR badges present without JS execution
        self.assertIn('Last Date: 25 May 2026', self.client.get(reverse('latestjob')).content.decode('utf-8'))
        self.assertIn('Exam Date: 14 August 2026', self.client.get(reverse('admitcard')).content.decode('utf-8'))
        self.assertIn('Declared: 20 October 2026', self.client.get(reverse('result')).content.decode('utf-8'))

    def test_canonical_strips_tracking_and_clamps_invalid_page(self):
        resp = self.client.get('/latestjob/?utm_source=google&page=999')
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('<link rel="canonical" href="https://www.result-india.com/latestjob/">', html)
        self.assertNotIn('utm_source', html)

        resp_p1 = self.client.get('/latestjob/?page=1&fbclid=123')
        self.assertIn(
            '<link rel="canonical" href="https://www.result-india.com/latestjob/">',
            resp_p1.content.decode('utf-8'),
        )

    def test_404_returns_404_with_noindex(self):
        resp = self.client.get('/central-govt/non-existent-job-slug/')
        self.assertEqual(resp.status_code, 404)
        html = resp.content.decode('utf-8')
        self.assertIn('noindex, nofollow', html)

    def test_seo_utils_helpers(self):
        self.assertEqual(parse_post_date_iso('April 30, 2026'), '2026-04-30')
        self.assertEqual(parse_post_date_iso('2026-01-05 17:55:21'), '2026-01-05')
        self.assertEqual(parse_post_date_iso('21/08/2016'), '2016-08-21')
        self.assertEqual(extract_last_date('<b>Last Date : 21/08/2016</b>'), 'Last Date: 21/08/2016')
        self.assertEqual(extract_exam_date('<ul><li>Exam Date : 12 March 2026</li></ul>'), 'Exam Date: 12 March 2026')
        self.assertEqual(extract_result_date('', 'April 30, 2026'), 'Declared: April 30, 2026')

        ctx = build_job_detail_context(self.job)
        self.assertEqual(ctx['post_date_iso'], '2026-04-30')
        self.assertEqual(len(ctx['quick_links']), 1)

    def test_dotted_slug_resolves_and_appears_in_sitemap(self):
        dotted_job = Job.objects.create(
            category=self.category,
            title='Navy B.Tech 2026',
            slug='navy-b.tech-2026',
            name_of_post='Indian Navy B.Tech Entry 2026',
            post_date='April 25, 2026',
            short_information='<p>Navy entry.</p>',
            important_dates='<ul><li>Last Date : 10 May 2026</li></ul>',
            application_fee='<ul><li>All : 0/-</li></ul>',
            age_limit='<ul><li>Minimum Age : 17 Years</li></ul>',
            apply_link='https://www.joinindiannavy.gov.in/',
        )
        url = reverse('job_detail', args=[self.category.slug, dotted_job.slug])
        self.assertEqual(url, '/central-govt/navy-b.tech-2026/')
        self.assertEqual(self.client.get(url).status_code, 200)
        sitemap_resp = self.client.get('/sitemap-jobs.xml')
        self.assertEqual(sitemap_resp.status_code, 200)
        self.assertIn('https://www.result-india.com/central-govt/navy-b.tech-2026/', sitemap_resp.content.decode('utf-8'))
