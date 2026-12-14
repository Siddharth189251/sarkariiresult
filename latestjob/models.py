from django.db import models
from tinymce.models import HTMLField
from django.utils import timezone

# Create your models here. 
class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.slug

class Job(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    title = models.CharField(max_length=200, help_text="Short Name")
    slug = models.SlugField(unique=True, max_length=200)  # URL (e.g. upsssc-exam-2024)

    # --- Detail Page Content ---
    name_of_post = models.CharField(max_length=500)  # Page ke upar ka bada title
    post_date = models.CharField(max_length=500)
    short_information = models.TextField()
    advertisement_name = models.CharField(max_length=100, blank=True)

    # Tables Data
    important_dates = models.TextField()
    application_fee = models.TextField()
    total_vacancy = models.CharField(max_length=100, blank=True)
    age_limit = models.TextField()
    eligibility = models.TextField(null=True, blank=True)
    vacancy_details = models.TextField(verbose_name="Vacancy Details Table",blank=True)
    mode_of_selection = models.TextField(blank=True)

    # --- Actual Download Links (Jo Detail Page ke button mein lagenge) ---
    apply_link = models.TextField(verbose_name="Important Link",blank=False)

    def __str__(self):
        return self.title


class LatestJob(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE) # Parent Job se connect
    title = models.CharField(max_length=500) # Home page par dikhne wala naam
    post_date = models.CharField(max_length=500) # Sorting ke liye

    def __str__(self): return self.title

# 4. ADMIT CARD SECTION (Home Page Display Only)
class AdmitCard(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, null=True, blank=True)
    admission = models.ForeignKey('Admission', on_delete=models.CASCADE, null=True, blank=True)
    title = models.CharField(max_length=500) # e.g. "SSC CGL Admit Card"
    post_date = models.CharField(max_length=500)
    
    @property
    def parent_item(self):
        return self.admission if self.admission else self.job
        
    def __str__(self): return self.title

# 5. RESULT SECTION (Home Page Display Only)
class Result(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, null=True, blank=True)
    admission = models.ForeignKey('Admission', on_delete=models.CASCADE, null=True, blank=True)
    title = models.CharField(max_length=500) # e.g. "SSC CGL Final Result"
    post_date = models.CharField(max_length=500)
    
    @property
    def parent_item(self):
        return self.admission if self.admission else self.job
        
    def __str__(self): return self.title

# 6. ANSWER KEY SECTION
class AnswerKey(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, null=True, blank=True)
    admission = models.ForeignKey('Admission', on_delete=models.CASCADE, null=True, blank=True)
    title = models.CharField(max_length=500)
    post_date = models.CharField(max_length=500)
    
    @property
    def parent_item(self):
        return self.admission if self.admission else self.job
        
    def __str__(self): return self.title


class Admission(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    title = models.CharField(max_length=200, help_text="Short Name")
    slug = models.SlugField(unique=True, max_length=200)

    # --- Detail Page Content ---
    name_of_post = models.CharField(max_length=500)
    post_date = models.CharField(max_length=500)
    short_information = models.TextField()
    advertisement_name = models.CharField(max_length=100, blank=True)

    # Tables Data
    important_dates = models.TextField()
    application_fee = models.TextField()
    total_vacancy = models.CharField(max_length=100, blank=True)
    age_limit = models.TextField()
    eligibility = models.TextField(null=True, blank=True)
    vacancy_details = models.TextField(verbose_name="Vacancy Details Table",blank=True)
    mode_of_selection = models.TextField(blank=True)

    # --- Actual Download Links (Jo Detail Page ke button mein lagenge) ---
    apply_link = models.TextField(verbose_name="Important Link",blank=False)

    def __str__(self):
        return self.title

class LatestAdmission(models.Model):
    admission = models.ForeignKey(Admission, on_delete=models.CASCADE)
    title = models.CharField(max_length=500)
    post_date = models.CharField(max_length=500)
    def __str__(self): return self.title

class SyllabusCertificate(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    title = models.CharField(max_length=200, help_text="Short Name")
    slug = models.SlugField(unique=True, max_length=200)

    # --- Detail Page Content ---
    name_of_post = models.CharField(max_length=500)
    post_date = models.CharField(max_length=500)
    short_information = models.TextField()
    advertisement_name = models.CharField(max_length=100, blank=True)

    # Tables Data
    important_dates = models.TextField()
    application_fee = models.TextField()
    total_vacancy = models.CharField(max_length=100, blank=True)
    age_limit = models.TextField()
    eligibility = models.TextField(null=True, blank=True)
    vacancy_details = models.TextField(verbose_name="Vacancy Details Table",blank=True)
    mode_of_selection = models.TextField(blank=True)

    # --- Actual Download Links (Jo Detail Page ke button mein lagenge) ---
    apply_link = models.TextField(verbose_name="Important Link",blank=False)

    def __str__(self):
        return self.title

class Syllabus(models.Model):
    syllabus_certificate = models.ForeignKey(SyllabusCertificate, on_delete=models.CASCADE)
    title = models.CharField(max_length=500)
    post_date = models.CharField(max_length=500)
    def __str__(self): return self.title

class Certificate(models.Model):
    syllabus_certificate = models.ForeignKey(SyllabusCertificate, on_delete=models.CASCADE)
    title = models.CharField(max_length=500)
    post_date = models.CharField(max_length=500)
    def __str__(self): return self.title

class ExamCalendar(models.Model):
    syllabus_certificate = models.ForeignKey(SyllabusCertificate, on_delete=models.CASCADE)
    title = models.CharField(max_length=500)
    post_date = models.CharField(max_length=500)
    def __str__(self): return self.title

class Important(models.Model):
    syllabus_certificate = models.ForeignKey(SyllabusCertificate, on_delete=models.CASCADE)
    title = models.CharField(max_length=500)
    post_date = models.CharField(max_length=500)
    def __str__(self): return self.title
