import logging
from smtplib import SMTPException

from django.conf import settings
from django.core.mail import BadHeaderError, send_mail
from django.http import HttpResponse
from django.shortcuts import redirect, render

from .forms import ContactForm

logger = logging.getLogger(__name__)


def emailView(request):
    if request.method == 'GET':
        form = ContactForm()
    else:
        form = ContactForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data['name']
            subject = form.cleaned_data['subject']
            from_email = form.cleaned_data['from_email']
            message = form.cleaned_data['message']
            full_message = f'From: {name} <{from_email}>\n\n{message}'
            sender = getattr(settings, 'DEFAULT_FROM_EMAIL', '') or 'noreply@hotfood.local'
            recipient = getattr(settings, 'CONTACT_RECIPIENT_EMAIL', '') or 'admin@hotfood.local'
            try:
                send_mail(subject, full_message, sender, [recipient])
            except BadHeaderError:
                return HttpResponse('Invalid header found.')
            except (SMTPException, OSError):
                logger.warning(
                    'Failed to send contact form email from %s',
                    from_email,
                    exc_info=True,
                )
            return redirect('contact:success')
    return render(request, 'contact/email.html', {'form': form})


def successView(request):
    return render(request, 'contact/success.html')
