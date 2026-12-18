"""Photo uploads. Every photo is redrawn before it is saved, so no hidden data (location, phone, time) is kept."""

import io
import uuid

from django import forms
from django.core.files.base import ContentFile
from django.db import models, transaction
from PIL import Image, ImageCms, ImageOps

MAX_SIDE = 1800
MAX_MEGABYTES = 15
MAX_PIXELS = 50_000_000  # A photo from a good phone has about 50 million. More can fill the server's memory.
# The real kind of file, read from its contents. The name of a file can say anything.
KINDS = {"JPEG", "PNG", "WEBP"}


def clean_photo(file):
    """Returns a new WebP file made from the pixels only, turned the right way up and not too large."""
    file.seek(0)
    with Image.open(file) as photo:
        profile = photo.info.get("icc_profile")
        photo = ImageOps.exif_transpose(photo)
        if profile and photo.mode == "RGB":
            # iPhone photos use wider colours. Without this they look dull once the profile is gone.
            try:
                source = ImageCms.ImageCmsProfile(io.BytesIO(profile))
                photo = ImageCms.profileToProfile(photo, source, ImageCms.createProfile("sRGB"))
            except ImageCms.PyCMSError:
                pass
        photo = photo.convert("RGB")
    photo.thumbnail((MAX_SIDE, MAX_SIDE))
    # An empty picture has no hidden data. Only the pixels go into it.
    plain = Image.new("RGB", photo.size)
    plain.paste(photo)
    output = io.BytesIO()
    plain.save(output, "WEBP", quality=82)
    # The old file name may hold a customer's name or address, so it is not kept either.
    return ContentFile(output.getvalue(), name=f"{uuid.uuid4().hex}.webp")


class PhotoFormField(forms.ImageField):
    """Accepts only real JPG, PNG and WebP photos that can be read to the end."""

    default_error_messages = {
        "invalid_image": "Upload a JPG, PNG or WebP photo. This file is not one, or it is damaged.",
    }

    def to_python(self, data):
        if data and data.size > MAX_MEGABYTES * 1024 * 1024:
            raise forms.ValidationError(f"This photo is too large. Please use one under {MAX_MEGABYTES} MB.")
        file = super().to_python(data)
        if file is None:
            return None
        image = file.image
        if image.format not in KINDS:
            raise forms.ValidationError(self.error_messages["invalid_image"], code="invalid_image")
        if image.width * image.height > MAX_PIXELS:
            raise forms.ValidationError("This photo has too many pixels. Please make it smaller first.")
        try:
            file.seek(0)
            with Image.open(file) as photo:
                photo.load()  # A file that ends too early is found here, not later when it is saved
        except Exception as error:
            raise forms.ValidationError(self.error_messages["invalid_image"], code="invalid_image") from error
        file.seek(0)
        return file


class PhotoField(models.ImageField):
    """An ImageField that cleans new photos, and deletes files that are no longer used."""

    def formfield(self, **kwargs):
        return super().formfield(**{"form_class": PhotoFormField, **kwargs})

    def contribute_to_class(self, cls, name, **kwargs):
        super().contribute_to_class(cls, name, **kwargs)
        if not cls._meta.abstract:
            models.signals.post_delete.connect(self.after_delete, sender=cls)

    def after_delete(self, instance, **kwargs):
        self.remove_later(getattr(instance, self.attname).name)

    def pre_save(self, instance, add):
        file = getattr(instance, self.attname)
        new = file and not file._committed
        old = None
        if not add:
            old = type(instance)._base_manager.filter(pk=instance.pk).values_list(self.attname, flat=True).first()
        if new:
            setattr(instance, self.attname, clean_photo(file))
        saved = super().pre_save(instance, add)
        if old and old != saved.name:
            self.remove_later(old)
        return saved

    def remove_later(self, name):
        if name:
            transaction.on_commit(lambda: self.storage.delete(name))
