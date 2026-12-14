from django.conf import settings
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from latestjob.models import (
    Admission,
    AdmitCard,
    AnswerKey,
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
from .seo_utils import (
    build_job_detail_context,
    extract_exam_date,
    extract_last_date,
    extract_result_date,
    parse_post_date_iso,
)


def _pagination_context(request, page_obj):
    """Build clamped canonical URL, rel=prev/next links, and compact page numbers."""
    base_url = f"{settings.SITE_URL}{request.path}"
    canonical_url = base_url if page_obj.number <= 1 else f"{base_url}?page={page_obj.number}"

    prev_url = ''
    if page_obj.has_previous():
        prev_num = page_obj.previous_page_number()
        prev_url = base_url if prev_num <= 1 else f"{base_url}?page={prev_num}"

    next_url = ''
    if page_obj.has_next():
        next_url = f"{base_url}?page={page_obj.next_page_number()}"

    elided_range = list(
        page_obj.paginator.get_elided_page_range(
            page_obj.number, on_each_side=1, on_ends=1
        )
    )
    return {
        'canonical_url': canonical_url,
        'prev_url': prev_url,
        'next_url': next_url,
        'page_range': elided_range,
        'ellipsis_token': page_obj.paginator.ELLIPSIS,
    }


def _latest_model_lastmod(model_cls):
    dates = [
        parse_post_date_iso(val)
        for val in model_cls.objects.order_by('-id').values_list('post_date', flat=True)[:50]
    ]
    valid = [d for d in dates if d]
    return max(valid) if valid else ''


def _build_model_sitemap_urls(model_cls, seen_locs=None):
    base_url = settings.SITE_URL
    urls = []
    if seen_locs is None:
        seen_locs = set()

    qs = model_cls.objects.select_related('category').only(
        'slug', 'post_date', 'category_id', 'category__slug'
    ).order_by('-id')
    for item in qs:
        loc = f"{base_url}{reverse('job_detail', args=[item.category.slug, item.slug])}"
        if loc in seen_locs:
            continue
        seen_locs.add(loc)
        urls.append({
            'loc': loc,
            'lastmod': parse_post_date_iso(item.post_date),
        })
    return urls


def home(request):
    latest_jobs = LatestJob.objects.select_related('job__category').order_by('-id')[:26]
    admit_cards = AdmitCard.objects.select_related('job__category', 'admission__category').order_by('-id')[:26]
    results = Result.objects.select_related('job__category', 'admission__category').order_by('-id')[:30]
    latest_admissions = LatestAdmission.objects.select_related('admission__category').order_by('-id')[:20]
    syllabuses = Syllabus.objects.select_related('syllabus_certificate__category').order_by('-id')[:20]
    certificates = Certificate.objects.select_related('syllabus_certificate__category').order_by('-id')[:20]
    importants = Important.objects.select_related('syllabus_certificate__category').order_by('-id')[:20]
    exam_calendars = ExamCalendar.objects.select_related('syllabus_certificate__category').order_by('-id')[:20]
    answer_keys = AnswerKey.objects.select_related('job__category', 'admission__category').order_by('-id')[:20]

    context = {
        'latest_jobs': latest_jobs,
        'admit_cards': admit_cards,
        'results': results,
        'latest_admissions': latest_admissions,
        'syllabuses': syllabuses,
        'certificates': certificates,
        'importants': importants,
        'exam_calendars': exam_calendars,
        'answer_keys': answer_keys,
    }
    return render(request, 'website/index.html', context)


def robots_txt(request):
    """Serve search and AI crawler rules with the deployed sitemap index URL."""
    sitemap_url = f"{settings.SITE_URL}{reverse('sitemap')}"
    # Duplicate Allow/Disallow in each named User-agent block so specific blocks
    # never inadvertently override the global policy.
    crawlers = (
        'Googlebot',
        'Google-Extended',
        'GoogleOther',
        'OAI-SearchBot',
        'ChatGPT-User',
        'GPTBot',
        'PerplexityBot',
        'Perplexity-User',
        'Claude-SearchBot',
        'Claude-User',
        'ClaudeBot',
        '*',
    )
    blocks = [
        f"User-agent: {agent}\nAllow: /\nDisallow: /admin/"
        for agent in crawlers
    ]
    content = "\n\n".join(blocks) + f"\n\nSitemap: {sitemap_url}\n"
    response = HttpResponse(content, content_type='text/plain; charset=utf-8')
    response['Cache-Control'] = 'public, max-age=3600'
    return response


def sitemap_index(request):
    """Serve segmented XML sitemap index by content type with freshness dates."""
    base_url = settings.SITE_URL
    job_lastmod = _latest_model_lastmod(Job)
    admission_lastmod = _latest_model_lastmod(Admission)
    syllabus_lastmod = _latest_model_lastmod(SyllabusCertificate)
    latest_overall = max(
        [d for d in (job_lastmod, admission_lastmod, syllabus_lastmod) if d],
        default='',
    )
    sitemaps = [
        {'loc': f"{base_url}{reverse('sitemap_pages')}", 'lastmod': latest_overall},
        {'loc': f"{base_url}{reverse('sitemap_jobs')}", 'lastmod': job_lastmod},
        {'loc': f"{base_url}{reverse('sitemap_admissions')}", 'lastmod': admission_lastmod},
        {'loc': f"{base_url}{reverse('sitemap_syllabus')}", 'lastmod': syllabus_lastmod},
    ]
    response = render(
        request,
        'sitemap_index.xml',
        {'sitemaps': sitemaps},
        content_type='application/xml; charset=utf-8',
    )
    response['Cache-Control'] = 'public, max-age=3600'
    return response


def sitemap_pages(request):
    """Serve XML sitemap for core public section and informational pages."""
    base_url = settings.SITE_URL
    latest_job_date = _latest_model_lastmod(Job)
    latest_adm_date = _latest_model_lastmod(Admission)
    latest_syl_date = _latest_model_lastmod(SyllabusCertificate)
    latest_overall = max(
        [d for d in (latest_job_date, latest_adm_date, latest_syl_date) if d],
        default='',
    )
    section_dates = {
        'home': latest_overall,
        'latestjob': latest_job_date,
        'result': latest_job_date,
        'admitcard': latest_job_date,
        'answerkey': latest_job_date,
        'admission': latest_adm_date,
        'syllabus': latest_syl_date,
        'important': latest_syl_date,
        'verification': latest_syl_date,
        'contactus': '',
        'privacy-policy': '',
        'terms-and-conditions': '',
    }
    urls = [
        {'loc': f"{base_url}{reverse(name)}", 'lastmod': lastmod}
        for name, lastmod in section_dates.items()
    ]
    response = render(
        request,
        'sitemap.xml',
        {'urls': urls},
        content_type='application/xml; charset=utf-8',
    )
    response['Cache-Control'] = 'public, max-age=3600'
    return response


def sitemap_jobs(request):
    """Serve XML sitemap for canonical Job detail URLs."""
    urls = _build_model_sitemap_urls(Job)
    response = render(
        request,
        'sitemap.xml',
        {'urls': urls},
        content_type='application/xml; charset=utf-8',
    )
    response['Cache-Control'] = 'public, max-age=3600'
    return response


def sitemap_admissions(request):
    """Serve XML sitemap for canonical Admission detail URLs."""
    seen = {
        f"{settings.SITE_URL}{reverse('job_detail', args=[c_slug, slug])}"
        for c_slug, slug in Job.objects.select_related('category').values_list('category__slug', 'slug')
    }
    urls = _build_model_sitemap_urls(Admission, seen_locs=seen)
    response = render(
        request,
        'sitemap.xml',
        {'urls': urls},
        content_type='application/xml; charset=utf-8',
    )
    response['Cache-Control'] = 'public, max-age=3600'
    return response


def sitemap_syllabus(request):
    """Serve XML sitemap for canonical SyllabusCertificate detail URLs."""
    seen = {
        f"{settings.SITE_URL}{reverse('job_detail', args=[c_slug, slug])}"
        for c_slug, slug in Job.objects.select_related('category').values_list('category__slug', 'slug')
    }
    seen.update(
        f"{settings.SITE_URL}{reverse('job_detail', args=[c_slug, slug])}"
        for c_slug, slug in Admission.objects.select_related('category').values_list('category__slug', 'slug')
    )
    urls = _build_model_sitemap_urls(SyllabusCertificate, seen_locs=seen)
    response = render(
        request,
        'sitemap.xml',
        {'urls': urls},
        content_type='application/xml; charset=utf-8',
    )
    response['Cache-Control'] = 'public, max-age=3600'
    return response


def job_detail(request, cat_slug, job_slug):
    section_name = 'Latest Jobs'
    section_url = reverse('latestjob')
    try:
        job = Job.objects.select_related('category').get(slug=job_slug, category__slug=cat_slug)
    except Job.DoesNotExist:
        try:
            job = Admission.objects.select_related('category').get(slug=job_slug, category__slug=cat_slug)
            section_name = 'Admissions'
            section_url = reverse('admission')
        except Admission.DoesNotExist:
            job = get_object_or_404(
                SyllabusCertificate.objects.select_related('category'),
                slug=job_slug,
                category__slug=cat_slug,
            )
            section_name = 'Syllabus & Notices'
            section_url = reverse('syllabus')

    seo_detail = build_job_detail_context(job)
    return render(
        request,
        'website/job_details.html',
        {
            'job': job,
            'seo_detail': seo_detail,
            'section_name': section_name,
            'section_url': section_url,
        },
    )


def admission(request):
    return _listing_page(
        request,
        LatestAdmission.objects.select_related('admission__category').order_by('-id'),
        {
            'page_title': 'Latest Admissions',
            'page_description': 'Browse the latest admission forms, counselling updates and university notices on Result-India.',
            'page_icon': 'school',
            'listing_type': 'admission',
            'empty_message': 'Admission updates abhi available nahi hain.',
            'search_placeholder': 'Search admissions (e.g. CUET, NEET, University)...',
        },
    )


def admitcard(request):
    all_cards = AdmitCard.objects.select_related('job__category', 'admission__category').order_by('-id')
    paginator = Paginator(all_cards, 70)
    page_obj = paginator.get_page(request.GET.get('page'))
    for item in page_obj.object_list:
        parent = item.parent_item
        item.ssr_badge = extract_exam_date(parent.important_dates if parent else '')

    context = {'page_obj': page_obj}
    context.update(_pagination_context(request, page_obj))
    return render(request, 'website/admitcard.html', context)


def answerkey(request):
    return _listing_page(
        request,
        AnswerKey.objects.select_related('job__category', 'admission__category').order_by('-id'),
        {
            'page_title': 'Latest Answer Keys',
            'page_description': 'Find the latest recruitment answer keys, question papers and objection notices on Result-India.',
            'page_icon': 'vpn_key',
            'listing_type': 'answerkey',
            'empty_message': 'Answer key updates abhi available nahi hain.',
            'search_placeholder': 'Search answer keys (e.g. SSC, Railway, Police)...',
        },
    )


def contactus(request):
    return render(request, 'website/contactus.html')


def important(request):
    return _listing_page(
        request,
        Important.objects.select_related('syllabus_certificate__category').order_by('-id'),
        {
            'page_title': 'Important Updates',
            'page_description': 'Browse important government exam notices and essential updates on Result-India.',
            'page_icon': 'campaign',
            'listing_type': 'important',
            'empty_message': 'Important updates abhi available nahi hain.',
            'search_placeholder': 'Search important updates (e.g. Notice, Exam, SSC)...',
        },
    )


def latestjobs(request):
    all_data = LatestJob.objects.select_related('job__category').order_by('-id')
    paginator = Paginator(all_data, 70)
    page_obj = paginator.get_page(request.GET.get('page'))
    for item in page_obj.object_list:
        item.ssr_badge = extract_last_date(item.job.important_dates if item.job else '')

    context = {'page_obj': page_obj}
    context.update(_pagination_context(request, page_obj))
    return render(request, 'website/latestjob.html', context)


def privacy_policy(request):
    return render(request, 'website/privacy-policy.html')


def terms_and_conditions(request):
    return render(request, 'website/terms-and-conditions.html')


def result(request):
    all_result = Result.objects.select_related('job__category', 'admission__category').order_by('-id')
    paginator = Paginator(all_result, 70)
    page_obj = paginator.get_page(request.GET.get('page'))
    for item in page_obj.object_list:
        parent = item.parent_item
        item.ssr_badge = extract_result_date(
            parent.important_dates if parent else '',
            item.post_date,
        )

    context = {'page_obj': page_obj}
    context.update(_pagination_context(request, page_obj))
    return render(request, 'website/result.html', context)


def syllabus(request):
    return _listing_page(
        request,
        Syllabus.objects.select_related('syllabus_certificate__category').order_by('-id'),
        {
            'page_title': 'Latest Syllabus',
            'page_description': 'Browse the latest exam syllabus and preparation resources on Result-India.',
            'page_icon': 'menu_book',
            'listing_type': 'syllabus',
            'empty_message': 'Syllabus updates abhi available nahi hain.',
            'search_placeholder': 'Search syllabus (e.g. SSC, UPSC, Railway)...',
        },
    )


def verification(request):
    return _listing_page(
        request,
        Certificate.objects.select_related('syllabus_certificate__category').order_by('-id'),
        {
            'page_title': 'Certificate Verification',
            'page_description': 'Check certificate verification links, PAN, Aadhaar, voter, and scholarship verification notices on Result-India.',
            'page_icon': 'verified_user',
            'listing_type': 'verification',
            'empty_message': 'Certificate verification updates abhi available nahi hain.',
            'search_placeholder': 'Search certificate verification (e.g. NET, PET, PAN, Aadhaar)...',
        },
    )


def _listing_page(request, queryset, page_context):
    """Render the shared, searchable listing layout used by content-update pages."""
    paginator = Paginator(queryset, 70)
    page_obj = paginator.get_page(request.GET.get('page'))
    page_context['page_obj'] = page_obj
    page_context.update(_pagination_context(request, page_obj))
    return render(request, 'website/listing_page.html', page_context)
