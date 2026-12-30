from django.db import models


class Profile(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    name = models.CharField(max_length=80, default="Robert Stark")
    role = models.CharField(max_length=100, default="Python & Django Developer")
    introduction = models.TextField(
        default="I build websites and web applications with Python and Django, "
        "from database design to responsive interfaces."
    )
    about = models.TextField(
        default="I enjoy solving practical problems with code. I work across the "
        "stack, connecting Django models and views to accessible HTML, CSS and "
        "JavaScript. I learn by building projects and improving them step by step."
    )
    email = models.EmailField(default="userjames27@gmail.com")
    github_url = models.URLField(blank=True, default="https://github.com/Sidhartha-73")
    linkedin_url = models.URLField(
        blank=True, default="https://www.linkedin.com/in/priyanshu-gautam-307b71284/"
    )
    photo = models.ImageField(upload_to="profile/", blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(pk=1), name="single_profile")
        ]

    def __str__(self):
        return self.name


class ResumeEntry(models.Model):
    class Section(models.TextChoices):
        EXPERIENCE = "experience", "Experience"
        EDUCATION = "education", "Education"
        CERTIFICATIONS = "certifications", "Certifications"

    section = models.CharField(max_length=20, choices=Section)
    title = models.CharField(max_length=150)
    organization = models.CharField(max_length=150)
    period = models.CharField(max_length=60, blank=True, help_text="For example, 2023 – Present")
    description = models.TextField(blank=True)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["section", "position", "-pk"]
        verbose_name = "résumé entry"
        verbose_name_plural = "résumé entries"

    def __str__(self):
        return f"{self.title} — {self.organization}"


class Skill(models.Model):
    name = models.CharField(max_length=60, unique=True)
    description = models.CharField(max_length=120, blank=True)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "name"]

    def __str__(self):
        return self.name


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=150)
    message = models.TextField()
    notified_at = models.DateTimeField(null=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.subject}"


class Project(models.Model):
    title = models.CharField(max_length=150)
    description = models.TextField()
    technologies = models.CharField(max_length=250)
    image = models.ImageField(
        upload_to="projects/",
        blank=True,
        null=True,
    )
    project_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    live_demo_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
