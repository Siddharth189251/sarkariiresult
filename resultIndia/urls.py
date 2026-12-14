"""
URL configuration for resultIndia project.
"""
from django.contrib import admin
from django.urls import path, re_path
from . import views

urlpatterns = [
    path('robots.txt', views.robots_txt, name='robots_txt'),
    path('sitemap.xml', views.sitemap_index, name='sitemap'),
    path('sitemap-pages.xml', views.sitemap_pages, name='sitemap_pages'),
    path('sitemap-jobs.xml', views.sitemap_jobs, name='sitemap_jobs'),
    path('sitemap-admissions.xml', views.sitemap_admissions, name='sitemap_admissions'),
    path('sitemap-syllabus.xml', views.sitemap_syllabus, name='sitemap_syllabus'),
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('admission/', views.admission, name='admission'),
    path('admitcard/', views.admitcard, name='admitcard'),
    path('answerkey/', views.answerkey, name='answerkey'),
    path('contactus/', views.contactus, name='contactus'),
    path('important/', views.important, name='important'),
    path('latestjob/', views.latestjobs, name='latestjob'),
    path('privacy-policy/', views.privacy_policy, name='privacy-policy'),
    path('terms-and-conditions/', views.terms_and_conditions, name='terms-and-conditions'),
    path('result/', views.result, name='result'),
    path('syllabus/', views.syllabus, name='syllabus'),
    path('verification/', views.verification, name='verification'),
    re_path(r'^(?P<cat_slug>[-a-zA-Z0-9_]+)/(?P<job_slug>[-a-zA-Z0-9_.]+)/$', views.job_detail, name='job_detail'),
]
