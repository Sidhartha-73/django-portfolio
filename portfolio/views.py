from functools import partial
from mimetypes import guess_type

from django.contrib import messages
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_safe

from .forms import ContactForm
from .models import Profile, Project, ResumeEntry, Skill
from .notifications import notify_owner


def home(request):
    form = ContactForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        message = form.save()
        transaction.on_commit(partial(notify_owner, message), robust=True)
        messages.success(request, "Thank you! Your message has been sent successfully.")
        return redirect(reverse("home", fragment="contact"))

    return render(request, "portfolio/index.html", portfolio_context(form))


def portfolio_context(form):
    return {
        "profile": Profile.objects.first() or Profile(),
        "resume_entries": ResumeEntry.objects.all(),
        "skills": Skill.objects.all(),
        "projects": Project.objects.order_by("-created_at", "-pk"),
        "contact_form": form,
    }


@require_safe
def public_image(request, folder, filename):
    """Serve only published image fields when the host has no media proxy."""
    name = f"{folder}/{filename}"
    content_type, encoding = guess_type(filename)
    if encoding or content_type not in {"image/jpeg", "image/png", "image/gif", "image/webp", "image/avif"}:
        raise Http404
    if folder == "profile":
        profile = Profile.objects.filter(photo=name).first()
        image = profile and profile.photo
    elif folder == "projects":
        project = Project.objects.filter(image=name).first()
        image = project and project.image
    else:
        raise Http404
    if not image:
        raise Http404
    try:
        return FileResponse(image.open("rb"), content_type=content_type)
    except FileNotFoundError as exc:
        raise Http404 from exc
